"""幂等去重键 · 回归测试（2026-12-02）

锁住：
  · 归一化（空白/标点/大小写/题型别名）后键稳定；
  · 题干/知识点/用户不同则键不同；
  · run_persist 命中 effect_key 时计入 deduped，不重复落库；
  · 落库时把 effect_key/run_id/node_key 写进 verification。

跑：python tests/test_idempotency.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime import runners
from agents.runtime.idempotency import effect_key, normalize_text
from agents.runtime.models import Node, RunContext

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 归一化')
    check('去空白与标点',
          normalize_text("  三单变化， 是什么？ ") == "三单变化是什么",
          normalize_text("  三单变化， 是什么？ "))
    check('大小写归一', normalize_text("Python  List") == "pythonlist")

    print('B. 键稳定性')
    q1 = {"title": "三单变化：哪句正确？", "question_type": "选择题",
          "normalized_topic": "三单变化"}
    q2 = {"title": " 三单变化 哪句正确 ", "type": "choice",
          "topic": "三单变化"}
    check('空白/标点/别名不影响',
          effect_key("u1", q1) == effect_key("u1", q2),
          f"{effect_key('u1', q1)} vs {effect_key('u1', q2)}")
    check('不同题干不同键',
          effect_key("u1", q1) != effect_key(
              "u1", {**q1, "title": "另一道题"}))
    check('不同知识点不同键',
          effect_key("u1", q1) != effect_key(
              "u1", {**q1, "normalized_topic": "过去式"}))
    check('不同用户不同键', effect_key("u1", q1) != effect_key("u2", q1))
    check('空题干返回空', effect_key("u1", {"title": "  "}) == "")
    check('topic_fallback 生效',
          effect_key("u1", {"title": "题", "question_type": "选择题"},
                     "三单变化")
          == effect_key("u1", {"title": "题", "question_type": "选择题",
                               "topic": "三单变化"}))

    print('C. run_persist 命中幂等键')
    asyncio.run(persist_case())
    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


async def persist_case():
    q1 = {"title": "三单变化：哪句正确？", "question_type": "选择题",
          "topic": "三单变化", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
          "answer": "A", "explanation": "解析"}
    q2 = {"title": "三单变化：哪句错误？", "question_type": "选择题",
          "topic": "三单变化", "options": {"A": "a", "B": "b", "C": "c", "D": "d"},
          "answer": "B", "explanation": "解析"}
    ctx = RunContext(run_id="run-idem", user_id="u1",
                     workflow_key="question_gen", input={"topic": "三单变化"})
    ctx.state["verify"] = {"passed": [q1, q2], "failed": []}
    ctx.state["plan"] = {"topic": "三单变化"}

    existing = {effect_key("u1", q1, "三单变化")}
    saved_calls = []

    async def fake_effect_exists(user_id, key):
        return key in existing

    async def fake_title_exists(user_id, title):
        return False

    async def fake_save(user_id, q, *, origin="", verification=None,
                        topic_fallback=""):
        saved_calls.append({"q": q, "verification": verification})
        return {**q, "id": f"q-{len(saved_calls)}"}

    originals = {
        "effect": runners._question_effect_exists,
        "title": runners._question_title_exists,
    }
    import routers.questions as questions_router
    original_save = questions_router.save_generated_question
    runners._question_effect_exists = fake_effect_exists
    runners._question_title_exists = fake_title_exists
    questions_router.save_generated_question = fake_save
    try:
        out = await runners.run_persist(ctx, Node("persist", tool="bank.persist"))
    finally:
        runners._question_effect_exists = originals["effect"]
        runners._question_title_exists = originals["title"]
        questions_router.save_generated_question = original_save

    check('一道命中幂等', len(out["deduped"]) == 1, str(out["deduped"]))
    check('只落库一道', out["persisted"] == 1 and len(saved_calls) == 1,
          str(out))
    check('summary 带已存在', "已存在 1" in out["summary"], out["summary"])
    check('有效产出计数=落库+幂等',
          out["confidence"] == 1.0, str(out["confidence"]))
    if saved_calls:
        v = saved_calls[0]["verification"] or {}
        check('verification 写 effect_key',
              len(v.get("effect_key") or "") == 32, str(v))
        check('verification 写 run/node',
              v.get("run_id") == "run-idem" and v.get("node_key") == "persist",
              str(v))


if __name__ == '__main__':
    raise SystemExit(main())
