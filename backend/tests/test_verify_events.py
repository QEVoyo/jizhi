"""验收结论 + 上下文接入 · 回归测试（2026-12-02）

锁住：
  · verify/result 的折叠口径（pass/partial/fail/unverified/error）；
  · agent_runs.verification 的 run 级结论；
  · generator 动态上下文（任务 + 题库证据）的装配与预算；
  · 事件 payload 可 JSON 序列化。

跑：python tests/test_verify_events.py
"""
import asyncio
import io
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime import events
from agents.runtime.models import RunContext
from agents.runtime.runners import _build_generator_context
from agents.runtime.verification import (build_run_verification,
                                         build_verify_event)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 校验事件：题目类输出')
    out = {
        "passed": [{"id": "q1", "title": "题一"}],
        "failed": [{"question_id": "q2", "title": "题二",
                    "reasons": ["答案不在选项里"]}],
        "round": 1,
    }
    ev = build_verify_event(out)
    check('partial 口径', ev["verdict"] == "partial", ev["verdict"])
    check('criteria 已带', len(ev["criteria"]) >= 3)
    check('checks 有通过/打回', any(c["name"] == "all_passed" for c in ev["checks"]))
    check('evidence 保留失败原因',
          ev["evidence"]["failed"][0]["reasons"] == ["答案不在选项里"],
          str(ev["evidence"]))
    check('passed ids', ev["evidence"]["passed_ids"] == ["q1"])

    all_pass = build_verify_event({"passed": [{"id": "a"}, {"id": "b"}], "failed": []})
    check('全过 → pass', all_pass["verdict"] == "pass", all_pass["verdict"])
    all_fail = build_verify_event({"passed": [], "failed": [{"title": "x", "reasons": ["r"]}]})
    check('全打回 → fail', all_fail["verdict"] == "fail", all_fail["verdict"])
    empty = build_verify_event({"passed": [], "failed": []})
    check('空 → unverified', empty["verdict"] == "unverified", empty["verdict"])

    print('B. 校验事件：考卷 / 归因 / 脚本')
    paper = build_verify_event({
        "ok": True, "question_count": 20,
        "sections": [{"name": "听力", "question_count": 10}],
        "dropped": [{"index": 3, "reasons": ["重复"]}],
    })
    check('考卷 partial（有丢弃）', paper["verdict"] == "partial", paper["verdict"])
    check('考卷 criteria', "整卷题量达到最低要求" in paper["criteria"], str(paper["criteria"]))
    analysis = build_verify_event({
        "analyses": [{"index": 0}], "dropped": 0,
    })
    check('归因 pass', analysis["verdict"] == "pass", analysis["verdict"])
    script = build_verify_event({"ok": True, "summary": "脚本校验通过"})
    check('脚本 pass', script["verdict"] == "pass")
    err = build_verify_event(None, error="模型超时")
    check('异常 → error', err["verdict"] == "error" and "模型超时" in err["evidence"]["error"])

    print('C. run 级验收结论')
    q_out = {
        "questions": [{"id": "a"}, {"id": "b"}],
        "dropped": [{"title": "c", "reasons": ["重复"]}],
        "verification": {"first_pass": 1, "repaired": 1, "dropped": 1, "persisted": 2},
    }
    rv = build_run_verification(q_out, "completed", "question_gen")
    check('题目 run partial', rv["verdict"] == "partial", rv["verdict"])
    check('落库/丢弃计数', rv["evidence"]["persisted"] == 2
          and rv["evidence"]["dropped"] == 1, str(rv["evidence"]))
    check('验收版本', rv["verifier_version"] == 1)

    q_clean = build_run_verification(
        {"questions": [{"id": "a"}], "dropped": [],
         "verification": {"first_pass": 1, "repaired": 0, "dropped": 0, "persisted": 1}},
        "completed", "question_gen_quick")
    check('干净 run → pass', q_clean["verdict"] == "pass", q_clean["verdict"])
    q_fail = build_run_verification(
        {"questions": [], "dropped": [{"title": "x"}],
         "verification": {"persisted": 0, "dropped": 1}},
        "completed", "question_gen")
    check('零产出 → fail', q_fail["verdict"] == "fail", q_fail["verdict"])

    all_dedup = build_run_verification(
        {"questions": [], "dropped": [],
         "verification": {"persisted": 0, "dropped": 0, "deduped": 2}},
        "completed", "question_gen")
    check('全幂等 → pass', all_dedup["verdict"] == "pass", all_dedup["verdict"])
    check('evidence 带 deduped',
          all_dedup["evidence"]["deduped"] == 2, str(all_dedup["evidence"]))
    check('检查项写新增/复用',
          "复用已有 2" in all_dedup["checks"][0]["detail"],
          str(all_dedup["checks"]))

    paper_run = build_run_verification(
        {"paper_id": "sim_1", "question_count": 20, "section_count": 4, "dropped": 0},
        "completed", "exam_gen")
    check('考卷 run pass', paper_run["verdict"] == "pass", paper_run["verdict"])
    check('考卷证据', paper_run["evidence"]["question_count"] == 20)

    check('失败 run → error',
          build_run_verification({}, "failed", "question_gen")["verdict"] == "error")
    check('无关 run → 不写', build_run_verification({"message": "圆桌"}, "completed",
                                                  "tuning_debate") == {})

    print('D. generator 动态上下文')
    ctx = RunContext(run_id="run-ctx", user_id="u1", workflow_key="question_gen",
                     input={"topic": "三单变化"})
    ctx.state["retrieve"] = {"items": [
        {"title": "题库·三单变化", "source": "question_bank"},
        {"title": "上传资料摘要", "source": "upload"},
    ]}
    pack = _build_generator_context(
        ctx, {"focus": "考三单变化", "success_criteria": "答案唯一"}, "别出原题")
    names = [s["name"] for s in pack.manifest["sections"]]
    check('两段上下文', names == ["task", "evidence"], str(names))
    check('任务段带重点/标准/补充',
          "考三单变化" in pack.text and "答案唯一" in pack.text and "别出原题" in pack.text)
    check('只收题库证据', "题库·三单变化" in pack.text and "上传资料摘要" not in pack.text,
          pack.text)

    huge = "补" * 3000
    pack2 = _build_generator_context(ctx, {"focus": "x"}, huge)
    task = pack2.manifest["sections"][0]
    check('任务段 quota 截断', task["trimmed"] is True and task["tokens"] <= 400,
          str(task))

    print('E. 事件可序列化并可入队')
    got = []

    async def sink(batch):
        got.extend(batch)

    async def run_events_check():
        events.reset_for_tests()
        events.set_sink(sink)
        token = events.bind_run("run-verify")
        events.emit_nowait("verify/result", build_verify_event(
            {"passed": [{"id": "a"}], "failed": []}),
            node_key="verify", agent_key="verifier")
        events.unbind(token)
        await events.flush(2.0)
        events.reset_for_tests()

    asyncio.run(run_events_check())
    check('入库一条 verify/result', len(got) == 1
          and got[0]["type"] == "verify/result", str(got))
    if got:
        check('payload 可 JSON 序列化',
              json.dumps(got[0]["payload"], ensure_ascii=False) != "")
        check('verdict 带进 payload', got[0]["payload"]["verdict"] == "pass")

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
