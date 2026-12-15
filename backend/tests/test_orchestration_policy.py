"""策略台账 · 读失败与选择边界回归（2026-11-13）

重点不是算分，而是「读不到 ≠ 0 样本」：
  · M4 台账读失败时，/agents/policy 必须带 degraded，前端不能显示成冷启动；
  · 策略选择在台账读失败时必须退回团队模式，理由要如实说明；
  · 题量 >2 仍然强制团队模式（安全边界优先，不需要读台账）。

跑：python tests/test_orchestration_policy.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from services import agent_memory, orchestration_policy

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def patch_reader(values=None, failed=None):
    """values: {workflow_key: dict}；failed: {workflow_key: Exception}"""
    values = values or {}
    failed = failed or {}

    async def fake(user_id, workflow_key):
        if workflow_key in failed:
            raise failed[workflow_key]
        return values.get(workflow_key, {})

    agent_memory.get_strategy_strict = fake


async def main():
    print('A. 两个臂都读得到')
    patch_reader({
        'question_gen': {'runs': 3, 'pass_n': 3, 'pass_sum': 2.7, 'pass_avg': 0.9,
                         'cost_avg': 0.1, 'latency_avg': 5000},
        'question_gen_quick': {'runs': 2, 'pass_n': 2, 'pass_sum': 1.2, 'pass_avg': 0.6,
                               'cost_avg': 0.01, 'latency_avg': 1000},
    })
    d = await orchestration_policy.policy_overview('u1')
    check('degraded=false', d['degraded'] is False)
    check('两个臂都在', len(d['arms']) == 2)
    check('样本数=5', d['total_runs'] == 5)
    check('团队通过率 0.9', abs(next(a for a in d['arms'] if a['key'] == 'team')['pass_avg'] - 0.9) < 1e-6)

    print('B. 一个臂读失败')
    patch_reader(
        {'question_gen': {'runs': 1, 'pass_n': 1, 'pass_sum': 1}},
        {'question_gen_quick': agent_memory.MemoryReadError('503')},
    )
    d = await orchestration_policy.policy_overview('u1')
    check('degraded=true', d['degraded'] is True)
    check('failed_arms 指名 quick', d['failed_arms'] == ['quick'])
    check('读到的一臂仍是 1 次', next(a for a in d['arms'] if a['key'] == 'team')['runs'] == 1)

    print('C. 小任务 + 台账读失败 → 团队模式并说明原因')
    patch_reader({}, {'question_gen': agent_memory.MemoryReadError('503'),
                      'question_gen_quick': agent_memory.MemoryReadError('503')})
    pick = await orchestration_policy.choose_policy('u1', {'count': 1})
    check('policy=team', pick['policy'] == 'team')
    check('degraded=true', pick.get('degraded') is True)
    check('理由提到台账', '台账' in pick['reason'], pick['reason'])
    check('没有说冷启动', '冷启动' not in pick['reason'], pick['reason'])

    print('D. 题量 3 → 强制团队，不需要读台账')
    patch_reader({}, {'question_gen': agent_memory.MemoryReadError('503'),
                      'question_gen_quick': agent_memory.MemoryReadError('503')})
    pick = await orchestration_policy.choose_policy('u1', {'count': 3})
    check('forced=true', pick['forced'] is True)
    check('degraded=false', pick.get('degraded') is False)
    check('理由提到安全边界', '安全边界' in pick['reason'], pick['reason'])

    print('E. 冷启动（读得到但为空）')
    patch_reader({})
    pick = await orchestration_policy.choose_policy('u1', {'count': 1})
    check('policy=team', pick['policy'] == 'team')
    check('degraded=false', pick.get('degraded') is False)
    check('理由提到冷启动', '冷启动' in pick['reason'], pick['reason'])

    print('F. 小任务按历史分数选快速')
    patch_reader({
        'question_gen': {'runs': 4, 'pass_n': 4, 'pass_sum': 2.4, 'cost_avg': 0.2,
                         'latency_avg': 9000},
        'question_gen_quick': {'runs': 4, 'pass_n': 4, 'pass_sum': 3.6, 'cost_avg': 0.01,
                               'latency_avg': 1000},
    })
    pick = await orchestration_policy.choose_policy('u1', {'count': 1})
    check('policy=quick', pick['policy'] == 'quick', pick['reason'])
    check('reason 可解释', '分数' in pick['reason'], pick['reason'])

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(asyncio.run(main()))
