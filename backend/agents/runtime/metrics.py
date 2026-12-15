"""运行指标聚合（2026-12-02）。

纯函数，供 `store.get_metrics()` 使用：
  · `summarize_verification()`：从 agent_runs.verification 算验收通过率；
  · `summarize_model_calls()`：从 model/call 事件 payload 算缓存命中率、
    reasoning tokens 与模型调用数。

不负责 IO；事件表未建/查询失败时调用方传空列表，指标自然为 None/0。
"""
from __future__ import annotations

from typing import Any

_VERDICTS = ("pass", "partial", "fail", "error", "aborted", "unverified")


def summarize_verification(runs: list) -> dict:
    verdicts = []
    for run in runs or []:
        if not isinstance(run, dict):
            continue
        ver = run.get("verification")
        if not isinstance(ver, dict):
            continue
        verdict = str(ver.get("verdict") or "")
        if verdict in _VERDICTS:
            verdicts.append(verdict)
    total = len(verdicts)
    if not total:
        return {"verified_runs": 0, "verification_pass_rate": None}
    passed = sum(1 for v in verdicts if v == "pass")
    return {
        "verified_runs": total,
        "verification_pass_rate": round(passed / total * 100, 1),
    }


def _int(value: Any) -> int:
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def summarize_steps(rows: list) -> dict:
    """从 agent_run_steps 汇总节点数、降级率与失败/跳过数。"""
    total = degraded = failed = skipped = 0
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        total += 1
        if row.get("degraded") is True:
            degraded += 1
        status = str(row.get("status") or "")
        if status == "failed":
            failed += 1
        elif status == "skipped":
            skipped += 1
    return {
        "steps_total": total,
        "degraded_steps": degraded,
        "degraded_rate": round(degraded / total * 100, 1) if total else None,
        "failed_steps": failed,
        "skipped_steps": skipped,
    }


def summarize_model_calls(rows: list) -> dict:
    """rows 可以是 PostgREST 行（含 payload）或直接 payload dict。"""
    calls = 0
    hit = miss = reasoning = 0
    cost = 0.0
    for row in rows or []:
        if not isinstance(row, dict):
            continue
        p = row.get("payload") if isinstance(row.get("payload"), dict) else row
        if not isinstance(p, dict):
            continue
        calls += 1
        hit += _int(p.get("cache_hit_tokens"))
        miss += _int(p.get("cache_miss_tokens"))
        reasoning += _int(p.get("reasoning_tokens"))
        cost += _float(p.get("cost"))
    cache_total = hit + miss
    return {
        "model_calls": calls,
        "cache_hit_tokens": hit,
        "cache_miss_tokens": miss,
        "cache_hit_rate": (round(hit / cache_total * 100, 1)
                           if cache_total else None),
        "reasoning_tokens": reasoning,
        "model_cost": round(cost, 6),
    }
