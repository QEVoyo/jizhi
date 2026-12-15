"""运行事件流（append-only）。

2026-12-02 新增。设计思想参考公开的 Agent Harness 实践，但实现、命名与数据结构
均为本项目自研；不依赖任何第三方 Agent 框架。

约束（与 `store.py` 同一套底线）：
  · 只追加，不更新、不删除；
  · 写失败只记日志，绝不让编排因为「轨迹没记上」而失败；
  · 没有绑定 run 时是 no-op，普通业务调用零副作用；
  · 事件表未建 / RLS 拒绝 / 未配置 Supabase 时自动降级为内存缓冲，
    进程内仍可测试与排查。

用法：
    token = events.bind_run(run_id)
    events.emit_nowait("run/start", {"workflow_key": "question_gen"})
    ...
    events.unbind(token)

    # 收尾或测试
    await events.flush(timeout=2.0)
"""
from __future__ import annotations

import asyncio
import contextvars
import hashlib
import json
import os
import time
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Optional

import httpx

from config import settings
from logging_config import logger

_RUN_ID: contextvars.ContextVar[Optional[str]] = contextvars.ContextVar(
    "agent_event_run_id", default=None)

_QUEUE: Optional[asyncio.Queue] = None
_WORKER: Optional[asyncio.Task] = None
_LOOP: Optional[asyncio.AbstractEventLoop] = None
_SINK: Optional[Callable[[list[dict]], Awaitable[None]]] = None
_DISABLED = False
_DISABLED_REASON = ""
_MAX_QUEUE = 2000
_BATCH = 50
_FLUSH_INTERVAL = 0.5
_MAX_STR = 4000


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def bind_run(run_id: str):
    """绑定当前上下文到一次 run；子任务会继承同一个 run_id。"""
    global _LOOP
    try:
        _LOOP = asyncio.get_running_loop()
    except RuntimeError:
        pass
    return _RUN_ID.set(run_id or None)


def unbind(token) -> None:
    try:
        _RUN_ID.reset(token)
    except (ValueError, RuntimeError):
        # 已在别的上下文里重置过，忽略
        pass


def current_run_id() -> Optional[str]:
    return _RUN_ID.get()


def emit_nowait(event_type: str, payload: Any = None, *,
                node_key: str = "", agent_key: str = "",
                run_id: str = "") -> bool:
    """非阻塞追加一条事件。返回是否入队。"""
    global _LOOP
    if _DISABLED:
        return False
    rid = run_id or _RUN_ID.get()
    if not rid:
        return False
    try:
        _LOOP = asyncio.get_running_loop()
    except RuntimeError:
        return False
    return _enqueue(_event(rid, event_type, payload, node_key, agent_key))


def emit_threadsafe(event_type: str, payload: Any = None, *,
                    node_key: str = "", agent_key: str = "",
                    run_id: str = "") -> bool:
    """从同步线程（如 asyncio.to_thread 里的 LLM 客户端）追加事件。

    不直接碰 asyncio.Queue（它不是线程安全的），而是把入队动作
    call_soon_threadsafe 回主事件循环。
    """
    if _DISABLED:
        return False
    rid = run_id or _RUN_ID.get()
    if not rid:
        return False
    loop = _LOOP
    if loop is None or loop.is_closed():
        return False
    event = _event(rid, event_type, payload, node_key, agent_key)
    try:
        loop.call_soon_threadsafe(_enqueue, event)
    except RuntimeError:
        return False
    return True


def emit_context_compacted(manifest: dict, *, agent_key: str = "",
                           purpose: str = "", node_key: str = "",
                           run_id: str = "", reason: str = "quota_or_budget",
                           extra: Optional[dict] = None) -> bool:
    """记录一次上下文裁剪（2026-12-02）。

    当前各接入点都不需要二次摘要调用，先把「配额截断 / 预算丢弃」记成
    `context/compacted`，让轨迹能解释上下文为什么变短。等长历史接入
    assembler 后，再把摘要器结果按同一事件类型追加。
    """
    manifest = manifest if isinstance(manifest, dict) else {}
    dropped = manifest.get("dropped") or []
    sections = manifest.get("sections") or []
    trimmed = [
        {"name": s.get("name"), "tokens": s.get("tokens"),
         "quota": s.get("quota")}
        for s in sections
        if isinstance(s, dict) and s.get("trimmed") and s.get("kept")
    ]
    if not dropped and not trimmed:
        return False
    return emit_nowait("context/compacted", {
        "agent_key": agent_key,
        "purpose": purpose,
        "reason": reason,
        "dropped": dropped,
        "trimmed": trimmed,
        "total_tokens": manifest.get("total_tokens"),
        "max_tokens": manifest.get("max_tokens"),
        **(extra or {}),
    }, node_key=node_key, agent_key=agent_key, run_id=run_id)


def emit_thinking(provider: str, model: str, purpose: str, text: str,
                  *, aborted: bool = False, run_id: str = "") -> bool:
    """记录一次模型思考（reasoning_content）。

    默认只落 preview（前 500 字）+ hash + 字数；全文需 env
    `AGENT_THINKING_FULL=1` 才落库，避免把大段推理和潜在隐私默认写入事件表。
    """
    if not text:
        return False
    full = text if os.getenv("AGENT_THINKING_FULL", "0") == "1" else ""
    return emit_threadsafe("model/thinking", {
        "provider": provider,
        "model": model or "",
        "purpose": purpose or "",
        "chars": len(text),
        "hash": hashlib.sha1(text.encode("utf-8", "ignore")).hexdigest()[:12],
        "preview": text[:500],
        "reasoning": full,
        "aborted": bool(aborted),
    }, run_id=run_id)


def _event(rid: str, event_type: str, payload: Any,
           node_key: str, agent_key: str) -> dict:
    return {
        "run_id": rid,
        "type": str(event_type or "")[:80],
        "node_key": str(node_key or "")[:120],
        "agent_key": str(agent_key or "")[:120],
        "payload": _safe_payload(payload),
        "created_at": _now(),
    }


def _enqueue(event: dict) -> bool:
    if _DISABLED:
        return False
    q = _ensure_queue()
    if q is None:
        return False
    try:
        q.put_nowait(event)
    except asyncio.QueueFull:
        logger.info("[runtime] 事件队列已满，丢弃一条 %s", event.get("type"))
        return False
    _ensure_worker()
    return True


async def flush(timeout: float = 2.0) -> None:
    """等待已入队事件写完；超时只记日志。"""
    # 先让 call_soon_threadsafe 排队的回调跑一轮，否则队列可能还是空的。
    await asyncio.sleep(0)
    q = _QUEUE
    if q is None:
        return
    _ensure_worker()
    try:
        await asyncio.wait_for(q.join(), timeout=max(0.05, float(timeout)))
    except asyncio.TimeoutError:
        logger.info("[runtime] 事件 flush 超时（%ss），不影响 run", timeout)
    except Exception as e:
        logger.info("[runtime] 事件 flush 异常（不影响 run）: %s", e)


async def shutdown() -> None:
    """停止后台 writer（测试/应用关闭用）。"""
    global _WORKER
    await flush(1.0)
    worker = _WORKER
    _WORKER = None
    if worker and not worker.done():
        worker.cancel()
        try:
            await worker
        except (asyncio.CancelledError, Exception):
            pass


def set_sink(sink: Optional[Callable[[list[dict]], Awaitable[None]]]) -> None:
    """替换持久化后端（测试注入用）。传 None 恢复 Supabase。"""
    global _SINK
    _SINK = sink


def reset_for_tests() -> None:
    """清空进程内状态；只在测试里用。"""
    global _QUEUE, _WORKER, _LOOP, _SINK, _DISABLED, _DISABLED_REASON
    if _WORKER and not _WORKER.done():
        _WORKER.cancel()
    _QUEUE = None
    _WORKER = None
    _LOOP = None
    _SINK = None
    _DISABLED = False
    _DISABLED_REASON = ""
    _RUN_ID.set(None)


# ============================================================
# 内部
# ============================================================

def _ensure_queue() -> Optional[asyncio.Queue]:
    global _QUEUE
    if _QUEUE is None:
        _QUEUE = asyncio.Queue(maxsize=_MAX_QUEUE)
    return _QUEUE


def _ensure_worker() -> None:
    global _WORKER
    if _QUEUE is None:
        return
    if _WORKER is None or _WORKER.done():
        _WORKER = asyncio.create_task(_flush_loop(), name="agent-event-writer")


async def _flush_loop() -> None:
    while True:
        batch: list[dict] = []
        q = _QUEUE
        if q is None:
            return
        try:
            batch.append(await q.get())
            loop = asyncio.get_running_loop()
            deadline = loop.time() + _FLUSH_INTERVAL
            while len(batch) < _BATCH:
                remaining = deadline - loop.time()
                if remaining <= 0:
                    break
                try:
                    batch.append(await asyncio.wait_for(q.get(), remaining))
                except asyncio.TimeoutError:
                    break
            await _write(batch)
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.info("[runtime] 事件写入失败（不影响 run）: %s", e)
        finally:
            for _ in batch:
                try:
                    q.task_done()
                except ValueError:
                    pass


async def _write(batch: list[dict]) -> None:
    if not batch or _DISABLED:
        return
    if _SINK is not None:
        await _SINK(batch)
        return
    url = (getattr(settings, "SUPABASE_URL", "") or "").rstrip("/")
    key = getattr(settings, "SUPABASE_KEY", "") or ""
    if not url or not key:
        _disable("未配置 Supabase，事件只保留在进程内")
        return
    rows = [{
        "run_id": e["run_id"],
        "type": e["type"],
        "node_key": e["node_key"],
        "agent_key": e["agent_key"],
        "payload": e["payload"],
        "created_at": e["created_at"],
    } for e in batch]
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.post(
            f"{url}/rest/v1/agent_run_events",
            headers={
                "apikey": key,
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
                "Prefer": "return=minimal",
            },
            json=rows,
        )
    if res.status_code in (200, 201, 204):
        return
    if res.status_code in (401, 403, 404):
        _disable(f"HTTP {res.status_code}，agent_run_events 不可用")
        return
    logger.info("[runtime] 事件写入 HTTP %s: %s",
                res.status_code, (res.text or "")[:160])


def _disable(reason: str) -> None:
    global _DISABLED, _DISABLED_REASON
    if _DISABLED:
        return
    _DISABLED = True
    _DISABLED_REASON = reason
    logger.info("[runtime] 运行事件流已降级: %s", reason)


def _safe_payload(value: Any) -> Any:
    """保证可 JSON 序列化，并对超长文本/列表做保守截断。"""
    try:
        raw = json.dumps(value, ensure_ascii=False, default=str)
        data = json.loads(raw)
    except Exception:
        return {"value": str(value)[:_MAX_STR]}
    return _trim(data)


def _trim(value: Any) -> Any:
    if isinstance(value, str):
        if len(value) <= _MAX_STR:
            return value
        return value[:_MAX_STR - 20] + "…(truncated)"
    if isinstance(value, list):
        items = [_trim(v) for v in value[:50]]
        if len(value) > 50:
            items.append({"truncated": len(value) - 50})
        return items
    if isinstance(value, dict):
        return {str(k)[:120]: _trim(v) for k, v in list(value.items())[:80]}
    return value
