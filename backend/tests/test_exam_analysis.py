"""交卷解析服务 · 回归测试（2026-11-14）

锁住三件事：
  · 分析项按复合键（section_order_index）过滤，不会写错题；
  · 预算耗尽时保留已分析部分并标 degraded；
  · 汇总按大题统计，不额外花 LLM。

跑：python tests/test_exam_analysis.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from services import exam_analysis

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class Budget:
    def __init__(self, allowed=10):
        self.allowed = allowed
        self.calls = 0

    def can_spend(self, calls=1):
        return self.calls + calls <= self.allowed

    def spend(self, calls=1, cost=0):
        self.calls += calls


WRONG = [
    {"analysis_key": "1_1", "index": 1, "section": "一、单选", "question_type": "choice",
     "stem_snippet": "题干1", "user_answer": "A", "correct_answer": "B", "explanation": "解析1"},
    {"analysis_key": "1_2", "index": 2, "section": "一、单选", "question_type": "choice",
     "stem_snippet": "题干2", "user_answer": "C", "correct_answer": "D", "explanation": "解析2"},
]


def main():
    print('A. normalize 按允许键过滤')
    items = [
        {"index": "1_1", "reason": "概念混淆", "correction": "先看定义", "study_tip": "复习定义"},
        {"index": "9_9", "reason": "不存在的题"},
        {"index": "1_2", "reason": ""},
    ]
    out = exam_analysis.normalize_analyses(items, {"1_1", "1_2"})
    check('只保留 1 条', len(out) == 1, repr(out))
    check('字段归一', out[0]["correction"] == "先看定义")

    print('A2. 模型把复合键写成裸 index 时能映射回去')
    out2 = exam_analysis.normalize_analyses(
        [{"index": "1", "reason": "概念混淆"}],
        {"1_1"}, {"1": "1_1"})
    check('裸 index → 复合键', out2 and out2[0]["index"] == "1_1", repr(out2))

    print('B. 预算耗尽时保留已分析部分')
    original = exam_analysis.build_batch_prompt
    original_batch_size = exam_analysis.BATCH_SIZE
    exam_analysis.BATCH_SIZE = 1

    def fake_prompt(batch):
        return "fake"
    exam_analysis.build_batch_prompt = fake_prompt

    import agents.llm_client as llm
    original_llm = llm.call_llm

    def fake_llm(messages, **kwargs):
        return '[{"index":"1_1","reason":"概念混淆","correction":"先看定义","study_tip":"复习定义"}]'
    llm.call_llm = fake_llm
    try:
        res = asyncio.run(exam_analysis.analyze_wrong_questions(WRONG, Budget(allowed=1)))
    finally:
        llm.call_llm = original_llm
        exam_analysis.build_batch_prompt = original
        exam_analysis.BATCH_SIZE = original_batch_size
    check('有 1 条分析', len(res["analyses"]) == 1, repr(res))
    check('degraded=true', res["degraded"] is True, repr(res))
    check('confidence=0.5', abs(res["confidence"] - 0.5) < 1e-9, repr(res))

    print('C. 汇总按大题统计')
    s = exam_analysis.summarize(WRONG, res["analyses"])
    check('错题 2 道', len(s["weak_sections"]) == 1 and s["weak_sections"][0]["count"] == 2, repr(s))
    check('summary 含大题', "一、单选" in s["summary"], s["summary"])

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
