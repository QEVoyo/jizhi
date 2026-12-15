"""轨迹投影 · 回归测试（2026-12-02）

锁住：
  · 事件类型到 phase 的映射；
  · 时间线顺序与一句人话 detail；
  · summary 计数与 phase 筛选；
  · last_id 取最后一条事件。

跑：python tests/test_trajectory.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.trajectory import (PHASES, phase_of, project_trajectory)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


EVENTS = [
    {"id": 1, "type": "run/start", "payload": {"workflow_key": "question_gen", "mode": "auto"},
     "created_at": "2026-12-02T10:00:00Z"},
    {"id": 2, "type": "step/start", "node_key": "plan", "agent_key": "planner",
     "payload": {"agent": "planner"}, "created_at": "2026-12-02T10:00:00Z"},
    {"id": 3, "type": "context/assembled", "node_key": "plan", "agent_key": "planner",
     "payload": {"total_tokens": 120, "max_tokens": 8000,
                 "dropped": [{"name": "memory"}]}, "created_at": "2026-12-02T10:00:01Z"},
    {"id": 4, "type": "model/call", "node_key": "plan", "agent_key": "planner",
     "payload": {"model": "qwen-flash", "purpose": "plan", "prompt_tokens": 100,
                 "completion_tokens": 20, "cache_hit_tokens": 60, "cost": 0.001},
     "created_at": "2026-12-02T10:00:02Z"},
    {"id": 5, "type": "model/thinking", "node_key": "plan", "agent_key": "planner",
     "payload": {"preview": "先拆知识点", "chars": 6}, "created_at": "2026-12-02T10:00:02Z"},
    {"id": 6, "type": "tool/call", "node_key": "retrieve", "agent_key": "retriever",
     "payload": {"tool": "bank.search", "status": "completed", "latency_ms": 9},
     "created_at": "2026-12-02T10:00:03Z"},
    {"id": 7, "type": "verify/result", "node_key": "verify", "agent_key": "verifier",
     "payload": {"verdict": "partial", "checks": [{"name": "all_passed", "ok": False}]},
     "created_at": "2026-12-02T10:00:04Z"},
    {"id": 8, "type": "run/end", "payload": {"status": "completed", "latency_ms": 5000},
     "created_at": "2026-12-02T10:00:05Z"},
]

RUN = {"id": "run-1", "status": "completed", "workflow_key": "question_gen"}


def main():
    print('A. phase 映射')
    pairs = {
        "run/start": "run", "step/end": "step", "model/call": "model",
        "model/thinking": "thinking", "tool/call": "tool",
        "context/assembled": "context", "verify/result": "verify",
        "route/decision": "route", "something/else": "other",
    }
    for et, ph in pairs.items():
        check(f'{et} → {ph}', phase_of(et) == ph, phase_of(et))

    print('B. 时间线投影')
    data = project_trajectory(EVENTS, RUN)
    check('run 元信息', data["run_id"] == "run-1" and data["status"] == "completed"
          and data["workflow_key"] == "question_gen")
    check('顺序保持', [i["id"] for i in data["items"]] == list(range(1, 9)),
          str([i["id"] for i in data["items"]]))
    check('phase 正确', [i["phase"] for i in data["items"]] ==
          ["run", "step", "context", "model", "thinking", "tool", "verify", "run"],
          str([i["phase"] for i in data["items"]]))
    check('标题可读', data["items"][3]["title"] == "模型")
    check('last_id', data["last_id"] == 8, str(data["last_id"]))

    print('C. detail 口径')
    by_id = {i["id"]: i["detail"] for i in data["items"]}
    check('thinking 用预览', by_id[5] == "先拆知识点", by_id[5])
    check('model 带 token/缓存/成本',
          "100+20 tok" in by_id[4] and "缓存命中 60" in by_id[4] and "¥" in by_id[4],
          by_id[4])
    check('tool 带状态/耗时', "bank.search" in by_id[6] and "9ms" in by_id[6], by_id[6])
    check('context 带丢弃段数', "丢弃 1 段" in by_id[3], by_id[3])
    check('verify 带 verdict/检查数', by_id[7] == "partial · 1 项检查", by_id[7])
    check('run/end 带状态/耗时', "completed" in by_id[8] and "5000ms" in by_id[8], by_id[8])

    sev = {i["id"]: i["severity"] for i in data["items"]}
    check('模型调用 ok', sev[4] == "ok", sev[4])
    check('partial 验收 warn', sev[7] == "warn", sev[7])
    failed = project_trajectory([
        {"id": 1, "type": "step/end", "payload": {"status": "failed"}},
        {"id": 2, "type": "verify/result", "payload": {"verdict": "error"}},
        {"id": 3, "type": "context/assembled", "payload": {"over_budget": True}},
        {"id": 4, "type": "step/end", "payload": {"status": "cancelled"}},
    ])
    sev2 = [i["severity"] for i in failed["items"]]
    check('失败/异常/超预算/取消 高亮',
          sev2 == ["error", "error", "warn", "warn"], str(sev2))

    comp = project_trajectory([{
        "id": 1, "type": "context/compacted",
        "payload": {"dropped": [{"name": "memory"}],
                    "trimmed": [{"name": "task"}, {"name": "evidence"}]},
    }])
    check('压缩事件 phase=context', comp["items"][0]["phase"] == "context")
    check('压缩事件 detail',
          comp["items"][0]["detail"] == "上下文压缩：丢弃 1 段，截断 2 段",
          comp["items"][0]["detail"])
    llm = project_trajectory([{
        "id": 2, "type": "context/compacted",
        "payload": {"reason": "llm_summary", "source_chars": 1200,
                    "summary_chars": 280},
    }])
    check('LLM 摘要 detail',
          llm["items"][0]["detail"] == "上下文摘要：1200 → 280 字",
          llm["items"][0]["detail"])

    print('D. summary 与 phase 筛选')
    s = data["summary"]
    check('总数', s["total"] == 8 and s["returned"] == 8, str(s))
    check('模型/工具/思考/上下文/验收计数',
          (s["models"], s["tools"], s["thinking"], s["contexts"], s["verifications"])
          == (1, 1, 1, 1, 1), str(s))
    check('run 计数 2', s["by_phase"]["run"] == 2, str(s["by_phase"]))
    check('step 计数 1', s["by_phase"]["step"] == 1, str(s["by_phase"]))

    only_verify = project_trajectory(EVENTS, RUN, "verify")
    check('筛选只留验收', len(only_verify["items"]) == 1
          and only_verify["items"][0]["type"] == "verify/result",
          str(only_verify["items"]))
    check('筛选后 summary 仍是全量', only_verify["summary"]["total"] == 8)
    check('筛选返回数', only_verify["summary"]["returned"] == 1)

    empty = project_trajectory([], None)
    check('空事件不抛错', empty["items"] == [] and empty["last_id"] == 0)
    check('phase 集合稳定', set(empty["summary"]["by_phase"]) == set(PHASES))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
