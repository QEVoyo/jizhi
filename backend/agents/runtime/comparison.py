"""同源运行对比（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7「分叉」。
把原 run、retry、断点续跑、分叉压成一张可比较的摘要表：
状态、验收结论、成本、token、耗时、耗时、置信度与最终消息。

纯函数，无 IO；家族发现（retry_of 链）由 store/routers 完成。
"""
from __future__ import annotations

from typing import Any


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _float(value: Any) -> float:
    try:
        return round(float(value or 0.0), 6)
    except (TypeError, ValueError):
        return 0.0


def summarize_run(run: dict, current_id: str = "") -> dict:
    """把一行 agent_runs 压成对比摘要；缺字段按空值处理。"""
    run = run if isinstance(run, dict) else {}
    ver = run.get("verification")
    ver = ver if isinstance(ver, dict) else {}
    output = run.get("output")
    output = output if isinstance(output, dict) else {}
    rid = str(run.get("id") or "")
    message = str(output.get("message") or output.get("summary") or "")
    if len(message) > 200:
        message = message[:200] + "…"
    return {
        "id": rid,
        "title": str(run.get("title") or run.get("workflow_key") or "")[:200],
        "workflow_key": str(run.get("workflow_key") or ""),
        "status": str(run.get("status") or ""),
        "created_at": str(run.get("created_at") or ""),
        "finished_at": str(run.get("finished_at") or ""),
        "latency_ms": _int(run.get("latency_ms")),
        "llm_calls": _int(run.get("llm_calls")),
        "tokens": _int(run.get("tokens")),
        "cost": _float(run.get("cost")),
        "confidence": (None if run.get("confidence") is None
                       else _float(run.get("confidence"))),
        "verdict": str(ver.get("verdict") or ""),
        "message": message,
        "retry_of": str(run.get("retry_of") or ""),
        "is_current": bool(current_id) and rid == str(current_id),
    }


def build_comparison(runs: list, current_id: str = "") -> dict:
    """按创建时间升序输出同源运行列表；当前 run 标 is_current。

    同时计算相对当前 run 的差值（成本、耗时、tokens、验收是否变化），
    供前端标「多花/少花 / 变快/变慢 / 验收变化」。
    """
    items = [
        summarize_run(r, current_id)
        for r in (runs or [])
        if isinstance(r, dict) and r.get("id")
    ]
    items.sort(key=lambda x: (x.get("created_at") or "", x.get("id") or ""))
    current = next((i for i in items if i["is_current"]), None)
    for item in items:
        if current is None:
            item["delta_cost"] = 0.0
            item["delta_latency_ms"] = 0
            item["delta_tokens"] = 0
            item["verdict_changed"] = False
            continue
        item["delta_cost"] = round(item["cost"] - current["cost"], 6)
        item["delta_latency_ms"] = item["latency_ms"] - current["latency_ms"]
        item["delta_tokens"] = item["tokens"] - current["tokens"]
        item["verdict_changed"] = bool(
            item["verdict"] and current["verdict"]
            and item["verdict"] != current["verdict"])
    return {
        "current_id": str(current_id or ""),
        "items": items,
        "total": len(items),
    }
