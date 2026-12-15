"""轨迹投影（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7。事件流是 append-only 账本；
这里把它投影成前端可直接渲染的时间线，保持纯函数、无 IO：
  · 事件 → phase（run / step / model / thinking / tool / context / verify / route）；
  · 每条给一句人话 detail，避免前端重复理解 payload；
  · 汇总按 phase 计数，供筛选 chips 与验收面板使用。

不负责：鉴权、分页、数据库读取（由 routers/agents.py 完成）。
"""
from __future__ import annotations

import json
from typing import Any, Optional

PHASES = ("run", "step", "model", "thinking", "tool", "context",
          "verify", "route", "other")

PHASE_LABELS = {
    "run": "运行",
    "step": "节点",
    "model": "模型",
    "thinking": "思考",
    "tool": "工具",
    "context": "上下文",
    "verify": "验收",
    "route": "路由",
    "other": "其它",
}

TYPE_TO_PHASE = {
    "run/start": "run",
    "run/end": "run",
    "recovery/marked": "run",
    "step/start": "step",
    "step/end": "step",
    "model/call": "model",
    "model/thinking": "thinking",
    "tool/call": "tool",
    "context/assembled": "context",
    "context/compacted": "context",
    "verify/result": "verify",
    "route/decision": "route",
}


def phase_of(event_type: str) -> str:
    return TYPE_TO_PHASE.get(str(event_type or ""), "other")


def _num(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


def _int(value: Any) -> int:
    return int(_num(value))


def _severity(event: dict) -> str:
    """给前端高亮用：error / warn / ok。"""
    p = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    status = str(p.get("status") or "")
    verdict = str(p.get("verdict") or "")
    if status == "failed" or verdict in ("fail", "error"):
        return "error"
    if status in ("cancelled", "skipped") or verdict in ("partial", "aborted"):
        return "warn"
    if p.get("over_budget") or p.get("error"):
        return "warn"
    return "ok"


def _detail(event: dict) -> str:
    """把 payload 压成一行；与网页端 eventText 口径保持一致。"""
    p = event.get("payload") if isinstance(event.get("payload"), dict) else {}
    et = event.get("type") or ""
    if et == "model/thinking":
        preview = str(p.get("preview") or "")
        return preview or f"{_int(p.get('chars'))} 字思考（未留存全文）"
    if et == "model/call":
        tok = f"{_int(p.get('prompt_tokens'))}+{_int(p.get('completion_tokens'))} tok"
        cache = (f" · 缓存命中 {_int(p.get('cache_hit_tokens'))}"
                 if _int(p.get("cache_hit_tokens")) else "")
        cost = f" · ¥{_num(p.get('cost')):.6g}" if _num(p.get("cost")) else ""
        return (f"{p.get('model') or p.get('provider') or ''} · "
                f"{p.get('purpose') or ''} · {tok}{cache}{cost}")
    if et == "tool/call":
        latency = (f" · {_int(p.get('latency_ms'))}ms"
                   if _int(p.get("latency_ms")) else "")
        err = f" · {p.get('error')}" if p.get("error") else ""
        return f"{p.get('tool') or ''} · {p.get('status') or ''}{latency}{err}"
    if et == "context/compacted":
        if p.get("reason") == "llm_summary":
            return (f"上下文摘要：{_int(p.get('source_chars'))} → "
                    f"{_int(p.get('summary_chars'))} 字")
        dropped = p.get("dropped") if isinstance(p.get("dropped"), list) else []
        trimmed = p.get("trimmed") if isinstance(p.get("trimmed"), list) else []
        return f"上下文压缩：丢弃 {len(dropped)} 段，截断 {len(trimmed)} 段"
    if et == "context/assembled":
        dropped = p.get("dropped") if isinstance(p.get("dropped"), list) else []
        extra = f" · 丢弃 {len(dropped)} 段" if dropped else ""
        return (f"上下文 {_int(p.get('total_tokens'))}/"
                f"{p.get('max_tokens') or '?'} tok"
                f"{' · 超预算' if p.get('over_budget') else ''}{extra}")
    if et == "verify/result":
        n = len(p.get("checks") or []) if isinstance(p.get("checks"), list) else 0
        return f"{p.get('verdict') or ''}{f' · {n} 项检查' if n else ''}"
    if et == "step/end":
        latency = (f" · {_int(p.get('latency_ms'))}ms"
                   if _int(p.get("latency_ms")) else "")
        return f"{p.get('status') or ''}{' · 降级' if p.get('degraded') else ''}{latency}"
    if et == "step/start":
        return str(p.get("agent") or "")
    if et == "run/start":
        return f"{p.get('workflow_key') or ''} · {p.get('mode') or ''}"
    if et == "run/end":
        latency = (f" · {_int(p.get('latency_ms'))}ms"
                   if _int(p.get("latency_ms")) else "")
        return f"{p.get('status') or ''}{latency}"
    if et == "recovery/marked":
        return f"{p.get('previous_status') or ''} → {p.get('action') or '已标记'}"
    if et == "route/decision":
        return f"{p.get('policy') or ''} · {p.get('reason') or ''}".strip(" ·")
    if p.get("summary"):
        return str(p["summary"])[:300]
    try:
        raw = json.dumps(p, ensure_ascii=False)
        return raw if len(raw) <= 300 else raw[:300] + "…"
    except Exception:
        return str(p)[:300]


def project_trajectory(events: list, run: Optional[dict] = None,
                       phase: str = "") -> dict:
    """把事件列表投影为时间线。

    `phase` 非空时只返回该 phase 的 items；summary 仍统计全量。
    事件按输入顺序保留（调用方已按 id 升序读取）。
    """
    items: list[dict] = []
    by_phase = {k: 0 for k in PHASES}
    for e in events or []:
        if not isinstance(e, dict):
            continue
        et = str(e.get("type") or "")
        ph = phase_of(et)
        by_phase[ph] = by_phase.get(ph, 0) + 1
        if phase and ph != phase:
            continue
        items.append({
            "id": e.get("id"),
            "at": e.get("created_at"),
            "phase": ph,
            "type": et,
            "node_key": e.get("node_key") or "",
            "agent_key": e.get("agent_key") or "",
            "title": PHASE_LABELS.get(ph, ph),
            "detail": _detail(e),
            "severity": _severity(e),
            "payload": e.get("payload") if isinstance(e.get("payload"), dict) else {},
        })
    summary = {
        "total": len(events or []),
        "returned": len(items),
        "by_phase": by_phase,
        "models": by_phase.get("model", 0),
        "tools": by_phase.get("tool", 0),
        "thinking": by_phase.get("thinking", 0),
        "contexts": by_phase.get("context", 0),
        "verifications": by_phase.get("verify", 0),
        "steps": by_phase.get("step", 0),
    }
    last_id = 0
    for e in reversed(events or []):
        if isinstance(e, dict) and e.get("id") is not None:
            try:
                last_id = int(e.get("id"))
            except (TypeError, ValueError):
                last_id = 0
            break
    run = run or {}
    return {
        "run_id": run.get("id"),
        "status": run.get("status"),
        "workflow_key": run.get("workflow_key"),
        "phase": phase or "all",
        "items": items,
        "summary": summary,
        "last_id": last_id,
    }
