"""AI 出考卷 / 考卷讲解视频 · 纯函数与 DAG 边界（2026-11-15）。

不调 LLM、不碰 Supabase：只验证蓝图、组卷、校验、落卷格式，
以及讲评证据、规则脚本、事实校验。真实链路另跑体验账号。

跑：python tests/test_exam_gen_video.py
"""
import asyncio
import io
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.models import RunBudget
from services import exam_generate, exam_video

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + str(detail)) if detail and not cond else ''}")


class FakeCtx:
    def __init__(self, input_data, run_id="run-test-1"):
        self.input = input_data
        self.state = {}
        self.budget = RunBudget(max_llm_calls=4, max_cost=0.5, deadline_s=120)
        self.run_id = run_id
        self.user_id = "u-test"
        self.workflow_key = "exam_gen"


def test_options():
    print("A. 选项解析")
    opts = exam_generate._parse_options(["A. launch", "B. initiate", "C.initiate2", "D、start"])
    check("四个选项", len(opts) == 4, opts)
    check("字母键", [o["key"] for o in opts] == ["A", "B", "C", "D"], opts)
    check("去前缀", opts[0]["text"] == "launch", opts[0])
    opts2 = exam_generate._parse_options([{"key": "A", "text": "x"}, {"key": "A", "text": "y"}])
    check("键去重", len(opts2) == 1, opts2)


def test_blueprint():
    print("B. 卷面蓝图（CET-4 题库）")
    syllabus = exam_generate._load_syllabus("cet4")
    check("考纲可读", bool(syllabus), syllabus)
    pool = exam_generate._choice_pool("cet4")
    check("有选择题池", len(pool) > 20, len(pool))
    dims = exam_generate._available_dimensions(syllabus, pool)
    check("可用分区 >= 2", len(dims) >= 2, dims)
    plan = exam_generate._rule_blueprint(dims, 20)
    check("分区 2-4 个", 2 <= len(plan["sections"]) <= 4, plan["sections"])
    check("每区 3-6 题", all(3 <= s["count"] <= 6 for s in plan["sections"]), plan["sections"])
    check("category 来自可用分区", all(s["category"] in {d["category"] for d in dims}
                                     for s in plan["sections"]), plan["sections"])


def test_pipeline_and_persist():
    print("C. DAG 节点：规划(规则) → 取证 → 组卷 → 校验 → 落卷")
    ctx = FakeCtx({"syllabus_id": "cet4", "count": 20, "dry_run": True})
    plan = asyncio.run(exam_generate.plan_node(ctx, None))
    ctx.state["plan"] = plan
    check("蓝图题量 8-25", 8 <= sum(s["count"] for s in plan["sections"]) <= 25,
          sum(s["count"] for s in plan["sections"]))
    retrieved = asyncio.run(exam_generate.retrieve_node(ctx, None))
    ctx.state["retrieve"] = retrieved
    check("取证有题", retrieved["total"] >= 8, retrieved)
    composed = asyncio.run(exam_generate.compose_node(ctx, None))
    ctx.state["compose"] = composed
    paper = ctx.state["_exam_paper"]
    check("组卷题量一致", composed["question_count"] == sum(
        len(s["questions"]) for s in paper["sections"]), composed)
    check("总分 100", paper["total_score"] == 100, paper["total_score"])
    sec_sum = round(sum(s["section_score"] for s in paper["sections"]), 1)
    check("分区总分 100", sec_sum == 100, sec_sum)
    for s in paper["sections"]:
        qsum = round(sum(q["score"] for q in s["questions"]), 1)
        check(f"《{s['name']}》题分加总", qsum == round(s["section_score"], 1),
              (qsum, s["section_score"]))
        check(f"《{s['name']}》答案在选项",
              all(q["answer"] in {o["key"] for o in q["options"]} for q in s["questions"]))

    verified = asyncio.run(exam_generate.verify_node(ctx, None))
    ctx.state["verify"] = verified
    check("校验通过", verified["ok"], verified)
    check("校验后总分仍 100", round(sum(s["section_score"] for s in paper["sections"]), 1) == 100)

    with tempfile.TemporaryDirectory() as td:
        old = exam_generate.EXAM_DIR
        exam_generate.EXAM_DIR = Path(td)
        try:
            persisted = asyncio.run(exam_generate.persist_node(ctx, None))
            path = Path(persisted["path"])
            check("文件已写出", path.exists(), path)
            data = json.loads(path.read_text(encoding="utf-8"))
            check("paper_type=simulation", data.get("paper_type") == "simulation", data.get("paper_type"))
            check("paper_id 前缀", str(data.get("paper_id", "")).startswith("sim_cet4_"), data.get("paper_id"))
            check("sections 非空", len(data.get("sections") or []) >= 2, data.get("sections"))
            check("link 指向做题页", persisted["link"].startswith("/subject-plan/cet4/exam/"), persisted["link"])
            ctx.state["persist"] = persisted
            summary = asyncio.run(exam_generate.summary_node(ctx, None))
            check("汇总带 paper_id", summary.get("paper_id") == persisted["paper_id"], summary)
        finally:
            exam_generate.EXAM_DIR = old


def _fake_record(paper):
    results = []
    n = 0
    for sec in paper.get("sections") or []:
        for q in sec.get("questions") or []:
            n += 1
            wrong = n <= 2
            results.append({
                "section": sec["name"], "section_order": sec["order"],
                "index": q["index"], "question_type": "choice",
                "user_answer": "A" if wrong else q["answer"],
                "correct_answer": q["answer"],
                "is_correct": not wrong,
                "score": 0 if wrong else q["score"],
                "max_score": q["score"],
                "explanation": q.get("explanation"),
                "stem_snippet": q.get("stem", "")[:80],
                "ai_mistake_analysis": "概念混淆" if wrong else "",
            })
    return {
        "total_score": sum(r["score"] for r in results),
        "max_score": paper["total_score"],
        "score_pct": round(sum(r["score"] for r in results) / paper["total_score"] * 100, 1),
        "section_scores": [{"name": s["name"], "score": s["section_score"] - 2,
                            "max_score": s["section_score"]} for s in paper["sections"]],
        "question_results": results,
    }


def test_video_script():
    print("D. 讲评证据 → 规则脚本 → 事实校验")
    check("讲评 load_paper 拒绝路径穿越", exam_video.load_paper("../../etc/passwd") is None)
    from routers.exam_papers import _load_paper
    check("套卷 load_paper 拒绝路径穿越", _load_paper("../../etc/passwd") is None)
    with tempfile.TemporaryDirectory() as td:
        old = exam_generate.EXAM_DIR
        exam_generate.EXAM_DIR = Path(td)
        try:
            ctx = FakeCtx({"syllabus_id": "cet4", "count": 20, "dry_run": True})
            plan = asyncio.run(exam_generate.plan_node(ctx, None))
            ctx.state["plan"] = plan
            ctx.state["retrieve"] = asyncio.run(exam_generate.retrieve_node(ctx, None))
            ctx.state["compose"] = asyncio.run(exam_generate.compose_node(ctx, None))
            ctx.state["verify"] = asyncio.run(exam_generate.verify_node(ctx, None))
            asyncio.run(exam_generate.persist_node(ctx, None))
            # 这里直接从 state 拿卷子，避免依赖 _load_paper 的路径
            paper = ctx.state["_exam_paper"]
            check("讲评卷子存在", bool(paper.get("sections")), paper.get("paper_id"))
        finally:
            exam_generate.EXAM_DIR = old

    record = _fake_record(paper)
    ev = exam_video.build_evidence(paper, record)
    check("证据含错题", len(ev["wrong"]) == 2, len(ev["wrong"]))
    check("证据含作答分数", ev["record"]["score_pct"] is not None, ev["record"])
    check("题号全集", len(ev["all_question_numbers"]) == ev["question_count"], ev["all_question_numbers"])

    outline = exam_video._fallback_outline(ev)
    script = exam_video._fallback_script(ev, outline)
    check("规则脚本 4-6 节", 4 <= len(script["sections"]) <= 6, len(script["sections"]))
    check("口播 >= 400 字", len(script["narration"]) >= 400, len(script["narration"]))
    check("规则脚本过校验", exam_video._script_problems(script, ev) == [],
          exam_video._script_problems(script, ev))

    bad = json.loads(json.dumps(script))
    bad["narration"] += "这套卷子你能提高 37 分。"
    probs = exam_video._script_problems(bad, ev)
    check("编造数字会被打回", any("37" in p for p in probs), probs)

    bad2 = json.loads(json.dumps(script))
    bad2["narration"] += "重点看第99题。"
    probs2 = exam_video._script_problems(bad2, ev)
    check("不存在的题号会被打回", any("99" in p for p in probs2), probs2)


def main():
    test_options()
    test_blueprint()
    test_pipeline_and_persist()
    test_video_script()
    print(f"\nPASS {len(PASS)} / FAIL {len(FAIL)}")
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
