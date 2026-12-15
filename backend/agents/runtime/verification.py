"""验收结论（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7。这里只做两件纯函数的事：
  · `build_verify_event()`：把一次校验节点的输出折叠成 `verify/result` 事件；
  · `build_run_verification()`：把整个 run 的产出折叠成 `agent_runs.verification`。

口径（verdict）：
  pass        检查通过且有产出
  partial     有产出，但仍有未通过/被丢弃项
  fail        有检查项但零产出
  unverified  没有可判定的证据（例如 dry-run、校验输出不完整）
  error       校验过程异常或 run 失败
  aborted     run 被取消

不变量：这里不查库、不调模型；输出必须可 JSON 序列化。
"""
from __future__ import annotations

import json
from typing import Any

VERIFIER_VERSION = 1

_QUESTION_CRITERIA = [
    "题干、答案、解析完整",
    "选择题答案在选项内且选项不重复",
    "语义复核通过（不可用时保留结构校验结果）",
    "不与题库已有题目重复",
]
_PAPER_CRITERIA = [
    "每个分区题量达到下限",
    "题干不重复、题源不重复",
    "整卷题量达到最低要求",
]
_SCRIPT_CRITERIA = [
    "讲评结构与卷面一致",
    "题号与数字能回溯到卷面证据",
]
_ANALYSIS_CRITERIA = [
    "每条错题都有归因条目",
    "归因条目与错题一一对应",
]
_GENERIC_CRITERIA = ["校验输出可判定"]


def _safe(value: Any, limit: int = 60) -> Any:
    """保证可序列化，并把列表/字典截短，避免事件表被单条大证据撑爆。"""
    try:
        raw = json.dumps(value, ensure_ascii=False, default=str)
        data = json.loads(raw)
    except Exception:
        return str(value)[:500]
    return _trim(data, limit)


def _trim(value: Any, limit: int) -> Any:
    if isinstance(value, str):
        return value[:300]
    if isinstance(value, list):
        out = [_trim(v, limit) for v in value[:limit]]
        if len(value) > limit:
            out.append({"truncated": len(value) - limit})
        return out
    if isinstance(value, dict):
        return {str(k)[:80]: _trim(v, limit) for k, v in list(value.items())[:30]}
    return value


def _failed_items(items: Any, limit: int = 12) -> list:
    out = []
    for it in (items or [])[:limit]:
        if not isinstance(it, dict):
            out.append(str(it)[:200])
            continue
        out.append({
            "title": str(it.get("title") or it.get("question_id") or "")[:100],
            "reasons": [str(x)[:160] for x in (it.get("reasons") or [])][:4],
        })
    return out


def _ids(items: Any, key: str = "id", limit: int = 40) -> list:
    out = []
    for it in items or []:
        if not isinstance(it, dict):
            continue
        v = it.get(key)
        if v not in (None, ""):
            out.append(str(v))
        if len(out) >= limit:
            break
    return out


def _verdict_from_counts(passed: int, failed: int) -> str:
    if passed and not failed:
        return "pass"
    if passed:
        return "partial"
    if failed:
        return "fail"
    return "unverified"


def build_verify_event(output: Any, *, agent_key: str = "",
                       error: str = "") -> dict:
    """把一次 verifier 输出折叠成统一验收事件。

    兼容三类现有输出：
      · question_gen / quick / semantic：`passed` / `failed` 列表；
      · exam_gen：`question_count` / `sections` / `dropped`；
      · exam_analysis：`analyses` / `dropped`；
      · exam_video：`ok` + `summary`。
    拿不准时返回 unverified，而不是猜一个通过。
    """
    base = {"verifier_version": VERIFIER_VERSION}
    if error:
        return {
            **base,
            "verdict": "error",
            "criteria": _GENERIC_CRITERIA,
            "checks": [{"name": "verifier", "ok": False, "detail": str(error)[:300]}],
            "evidence": {"error": str(error)[:500]},
        }
    if not isinstance(output, dict):
        return {
            **base,
            "verdict": "unverified",
            "criteria": _GENERIC_CRITERIA,
            "checks": [],
            "evidence": {"output": str(output)[:300]},
        }

    passed = output.get("passed")
    failed = output.get("failed")
    if isinstance(passed, list) or isinstance(failed, list):
        p = len(passed or [])
        f = len(failed or [])
        verdict = _verdict_from_counts(p, f)
        checks = [
            {"name": "questions_checked", "ok": p + f > 0, "detail": f"共 {p + f} 道"},
            {"name": "all_passed", "ok": f == 0, "detail": f"通过 {p}，打回 {f}"},
            {"name": "has_output", "ok": p > 0, "detail": f"可落库 {p} 道"},
        ]
        return {
            **base,
            "verdict": verdict,
            "criteria": _QUESTION_CRITERIA,
            "checks": checks,
            "evidence": {
                "round": output.get("round"),
                "passed_ids": _ids(passed),
                "failed": _failed_items(failed),
                "crosscheck": _safe(output.get("crosscheck"), 20),
            },
        }

    if "question_count" in output or "sections" in output:
        total = int(output.get("question_count") or 0)
        dropped = output.get("dropped")
        dropped_n = len(dropped) if isinstance(dropped, list) else int(dropped or 0)
        ok = bool(output.get("ok", total > 0))
        verdict = "pass" if ok and dropped_n == 0 else (
            "partial" if ok or total > 0 else "fail")
        return {
            **base,
            "verdict": verdict,
            "criteria": _PAPER_CRITERIA,
            "checks": [
                {"name": "min_questions", "ok": ok, "detail": f"通过 {total} 题"},
                {"name": "no_drop", "ok": dropped_n == 0,
                 "detail": f"丢弃 {dropped_n} 题"},
            ],
            "evidence": {
                "question_count": total,
                "sections": _safe(output.get("sections"), 20),
                "dropped": _failed_items(dropped) if isinstance(dropped, list) else dropped_n,
            },
        }

    analyses = output.get("analyses")
    if isinstance(analyses, list):
        dropped = output.get("dropped")
        dropped_n = len(dropped) if isinstance(dropped, list) else int(dropped or 0)
        verdict = _verdict_from_counts(len(analyses), dropped_n)
        return {
            **base,
            "verdict": verdict,
            "criteria": _ANALYSIS_CRITERIA,
            "checks": [
                {"name": "analyses", "ok": len(analyses) > 0,
                 "detail": f"核对 {len(analyses)} 条"},
                {"name": "no_drop", "ok": dropped_n == 0,
                 "detail": f"丢弃 {dropped_n} 条"},
            ],
            "evidence": {
                "analyses": len(analyses),
                "dropped": dropped if isinstance(dropped, list) else dropped_n,
            },
        }

    if "ok" in output:
        ok = bool(output.get("ok"))
        return {
            **base,
            "verdict": "pass" if ok else "fail",
            "criteria": _SCRIPT_CRITERIA,
            "checks": [{"name": "script_check", "ok": ok,
                        "detail": str(output.get("summary") or "")[:200]}],
            "evidence": {"summary": str(output.get("summary") or "")[:500]},
        }

    return {
        **base,
        "verdict": "unverified",
        "criteria": _GENERIC_CRITERIA,
        "checks": [],
        "evidence": {"summary": str(output.get("summary") or "")[:300]},
    }


def _criteria_for(workflow_key: str) -> list:
    if workflow_key.startswith("question_gen"):
        return _QUESTION_CRITERIA
    if workflow_key == "exam_gen":
        return _PAPER_CRITERIA
    if workflow_key == "exam_video":
        return _SCRIPT_CRITERIA
    if workflow_key == "exam_analysis":
        return _ANALYSIS_CRITERIA
    return _GENERIC_CRITERIA


def build_run_verification(output: Any, status: str,
                           workflow_key: str = "") -> dict:
    """把 run 的最终产出折叠成 `agent_runs.verification`。

    返回 `{}` 表示这个 run 没有可写的验收证据（例如调参圆桌、纯工具 run），
    调用方据此跳过写入，避免给每个 run 都塞一条空结论。
    """
    criteria = _criteria_for(workflow_key)
    base = {"verifier_version": VERIFIER_VERSION, "criteria": criteria}
    if status == "failed":
        return {**base, "verdict": "error", "checks": [],
                "evidence": {"run_status": status}}
    if status == "cancelled":
        return {**base, "verdict": "aborted", "checks": [],
                "evidence": {"run_status": status}}
    if status != "completed" or not isinstance(output, dict):
        return {}

    ver = output.get("verification")
    ver = ver if isinstance(ver, dict) else {}
    raw_dropped = output.get("dropped")
    dropped_n = (len(raw_dropped) if isinstance(raw_dropped, list)
                 else int(raw_dropped or 0) if isinstance(raw_dropped, (int, float))
                 else int(ver.get("dropped") or 0))
    persisted = output.get("persisted")
    if persisted is None:
        persisted = ver.get("persisted")
    has_counts = bool(ver) or "persisted" in output or "first_pass" in output
    if has_counts and persisted is not None:
        p = max(0, int(persisted or 0))
        d = max(0, int(dropped_n or 0))
        deduped = ver.get("deduped")
        if deduped is None:
            raw_deduped = output.get("deduped")
            deduped = (len(raw_deduped) if isinstance(raw_deduped, list)
                       else int(raw_deduped or 0))
        try:
            deduped = max(0, int(deduped or 0))
        except (TypeError, ValueError):
            deduped = 0
        # 已存在的题也算有效产出：幂等去重不是失败。
        verdict = _verdict_from_counts(p + deduped, d)
        return {
            **base,
            "verdict": verdict,
            "checks": [
                {"name": "has_persisted", "ok": p + deduped > 0,
                 "detail": f"新增 {p}，复用已有 {deduped}"},
                {"name": "no_drop", "ok": d == 0, "detail": f"丢弃 {d}"},
                {"name": "first_pass", "ok": True,
                 "detail": f"首轮通过 {ver.get('first_pass', '—')}，"
                           f"修复通过 {ver.get('repaired', '—')}"},
            ],
            "evidence": {
                "persisted": p, "dropped": d, "deduped": deduped,
                "first_pass": ver.get("first_pass"),
                "repaired": ver.get("repaired"),
                "dropped_items": (_failed_items(raw_dropped)
                                  if isinstance(raw_dropped, list) else []),
            },
        }

    qcount = output.get("question_count")
    if isinstance(qcount, int) and ("paper_id" in output or "sections" in output):
        p = max(0, qcount)
        d = max(0, int(dropped_n or 0))
        ok = p > 0
        verdict = "pass" if ok and d == 0 else ("partial" if ok else "fail")
        return {
            **base,
            "verdict": verdict,
            "checks": [
                {"name": "paper_persisted", "ok": ok, "detail": f"{p} 题"},
                {"name": "no_drop", "ok": d == 0, "detail": f"丢弃 {d} 题"},
            ],
            "evidence": {
                "paper_id": output.get("paper_id"),
                "question_count": p,
                "sections": output.get("section_count"),
                "dropped": d,
            },
        }

    analyses = output.get("analyses")
    if isinstance(analyses, list):
        p = len(analyses)
        d = max(0, int(dropped_n or 0))
        return {
            **base,
            "verdict": _verdict_from_counts(p, d),
            "checks": [
                {"name": "analyses", "ok": p > 0, "detail": f"{p} 条"},
                {"name": "no_drop", "ok": d == 0, "detail": f"丢弃 {d} 条"},
            ],
            "evidence": {"analyses": p, "dropped": d,
                         "persisted": output.get("persisted")},
        }

    if "ok" in output:
        ok = bool(output.get("ok"))
        return {
            **base,
            "verdict": "pass" if ok else "fail",
            "checks": [{"name": "ok", "ok": ok,
                        "detail": str(output.get("summary") or "")[:200]}],
            "evidence": {"summary": str(output.get("summary") or "")[:500]},
        }

    return {}
