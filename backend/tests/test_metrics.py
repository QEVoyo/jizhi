"""运行指标聚合 · 纯函数测试（2026-12-02）

锁住：
  · 验收通过率只统计带 verdict 的 run；
  · 缓存命中率 = hit/(hit+miss)，无缓存字段时为 None；
  · reasoning tokens / 模型调用数 / 成本汇总；
  · 空输入与脏数据不抛错。

跑：python tests/test_metrics.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.metrics import (summarize_model_calls, summarize_steps,
                                    summarize_verification)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 验收通过率')
    runs = [
        {"id": "a", "verification": {"verdict": "pass"}},
        {"id": "b", "verification": {"verdict": "partial"}},
        {"id": "c", "verification": {"verdict": "fail"}},
        {"id": "d", "verification": {"verdict": "error"}},
        {"id": "e", "verification": {}},
        {"id": "f", "verification": "not-a-dict"},
        {"id": "g"},
    ]
    v = summarize_verification(runs)
    check('统计 4 个 verdict', v["verified_runs"] == 4, str(v))
    check('通过率 25%', v["verification_pass_rate"] == 25.0, str(v))
    empty = summarize_verification([])
    check('空输入', empty == {"verified_runs": 0,
                              "verification_pass_rate": None}, str(empty))

    print('B. 模型调用汇总')
    rows = [
        {"payload": {"cache_hit_tokens": 600, "cache_miss_tokens": 400,
                     "reasoning_tokens": 200, "cost": 0.001}},
        {"payload": {"cache_hit_tokens": 300, "cache_miss_tokens": 700,
                     "reasoning_tokens": 0, "cost": 0.002}},
        {"cache_hit_tokens": 100, "cache_miss_tokens": 0, "cost": 0.003},
    ]
    m = summarize_model_calls(rows)
    check('调用数 3', m["model_calls"] == 3, str(m))
    check('缓存命中 token', m["cache_hit_tokens"] == 1000, str(m))
    check('缓存未命中 token', m["cache_miss_tokens"] == 1100, str(m))
    check('命中率 47.6%', m["cache_hit_rate"] == 47.6, str(m))
    check('reasoning tokens', m["reasoning_tokens"] == 200, str(m))
    check('成本汇总', m["model_cost"] == 0.006, str(m))

    no_cache = summarize_model_calls([{"payload": {"cost": 0.1}}])
    check('没有缓存字段时命中率为 None',
          no_cache["cache_hit_rate"] is None, str(no_cache))
    check('空输入', summarize_model_calls([]) == {
        "model_calls": 0, "cache_hit_tokens": 0, "cache_miss_tokens": 0,
        "cache_hit_rate": None, "reasoning_tokens": 0, "model_cost": 0.0,
    })
    dirty = summarize_model_calls([None, "x", {"payload": {"cache_hit_tokens": "bad"}}])
    check('脏数据不抛错', dirty["model_calls"] == 1, str(dirty))

    print('C. 节点降级')
    steps = [
        {"status": "completed", "degraded": True},
        {"status": "completed", "degraded": False},
        {"status": "failed", "degraded": False},
        {"status": "skipped", "degraded": False},
        None,
    ]
    s = summarize_steps(steps)
    check('节点数 4', s["steps_total"] == 4, str(s))
    check('降级 1 / 25%', s["degraded_steps"] == 1
          and s["degraded_rate"] == 25.0, str(s))
    check('失败/跳过计数',
          s["failed_steps"] == 1 and s["skipped_steps"] == 1, str(s))
    empty_steps = summarize_steps([])
    check('空输入降级率为 None',
          empty_steps["degraded_rate"] is None
          and empty_steps["steps_total"] == 0, str(empty_steps))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
