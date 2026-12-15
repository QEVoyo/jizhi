"""维度宇宙 AI 洞见 · 流式提示词回归（2026-12-06）

锁住：
  · 提示词带上平均掌握度 / 擅长 / 需加强 / 错题 / 题集 / 活跃 / 连续；
  · 明确要求「只输出正文」，不要求 JSON（流式时才能直接显示）；
  · 空数据也有兜底文案，不会把 None 拼进提示词。

跑：python tests/test_profile_insight_prompt.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from routers.evaluation import _build_profile_insight_prompt

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 正常数据')
    prompt = _build_profile_insight_prompt(
        avg=68,
        top3=['时态综合', '非谓语'],
        weak3=['三单变化', '被动语态'],
        mistake_total=7,
        conquered_rate=43,
        set_count=3,
        active_days=40,
        current_streak=3,
    )
    check('平均掌握度', '68%' in prompt)
    check('擅长', '时态综合、非谓语' in prompt)
    check('需加强', '三单变化、被动语态' in prompt)
    check('错题与攻克率', '错题 7 道，攻克率 43%' in prompt)
    check('题集数', '已生成题集 3 个' in prompt)
    check('活跃与连续', '近 90 天活跃 40 天，当前连续 3 天' in prompt)
    check('只输出正文', '只输出正文' in prompt)
    check('不要 JSON', '不要 JSON' in prompt)

    print('B. 空数据兜底')
    prompt = _build_profile_insight_prompt(
        avg=0,
        top3=[],
        weak3=[],
        mistake_total=0,
        conquered_rate=0,
        set_count=0,
        active_days=0,
        current_streak=0,
    )
    check('擅长兜底', '擅长 暂无' in prompt)
    check('需加强兜底', '需加强 暂无' in prompt)
    check('没有 None', 'None' not in prompt)

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
