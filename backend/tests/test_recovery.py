"""孤儿 run 恢复 · 回归测试（2026-12-02）

锁住：
  · 只扫代码化 DAG（不含 file_to_questions）；
  · 心跳宽限期正确换算成 cutoff；
  · CAS 抢到才标记 failed / interrupted，并写 recovery/marked；
  · CAS 失败（期间已被收尾）不重复处理。

跑：python tests/test_recovery.py
"""
import asyncio
import io
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime import events, recovery

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class FakeStore:
    def __init__(self, rows, winners):
        self.rows = rows
        self.winners = set(winners)
        self.cutoff = None
        self.workflows = None
        self.calls = []
        self.limit = None

    async def list_stale_runs(self, cutoff, workflow_keys, limit=50):
        self.cutoff = cutoff
        self.workflows = tuple(workflow_keys)
        self.limit = limit
        return self.rows

    async def update_run_if_status(self, run_id, expected, **fields):
        self.calls.append((run_id, expected, fields))
        return run_id in self.winners


async def main_async():
    got = []

    async def sink(batch):
        got.extend(batch)

    events.reset_for_tests()
    events.set_sink(sink)

    print('A. 只扫 DAG，换算宽限期')
    rows = [
        {"id": "run-a", "workflow_key": "question_gen",
         "heartbeat_at": "2026-12-02T10:00:00+00:00"},
        {"id": "run-b", "workflow_key": "exam_gen", "heartbeat_at": None},
    ]
    fake = FakeStore(rows, winners={"run-a"})
    recovered = await recovery.scan_once(grace_seconds=300, store_module=fake)
    check('不包含上传任务', "file_to_questions" not in fake.workflows,
          str(fake.workflows))
    check('包含题目/考卷工作流',
          "question_gen" in fake.workflows and "exam_gen" in fake.workflows,
          str(fake.workflows))
    cutoff = datetime.fromisoformat(fake.cutoff)
    now = datetime.now(cutoff.tzinfo)
    diff = (now - cutoff).total_seconds()
    check('cutoff ≈ now-300s', 295 <= diff <= 305, str(diff))
    check('limit 透传', fake.limit == 50, str(fake.limit))

    print('B. CAS 成功才标记')
    check('只恢复 run-a', [r["run_id"] for r in recovered] == ["run-a"],
          str(recovered))
    check('两行都尝试 CAS', len(fake.calls) == 2, str(fake.calls))
    check('CAS 失败行未恢复',
          [r["run_id"] for r in recovered] == ["run-a"], str(recovered))
    if fake.calls:
        rid, expected, fields = fake.calls[0]
        check('CAS expected=running', rid == "run-a" and expected == "running")
        check('状态 failed / stage interrupted',
              fields.get("status") == "failed"
              and fields.get("stage") == "interrupted", str(fields))
        check('进度 100 且有完成时间',
              fields.get("progress") == 100 and bool(fields.get("finished_at")),
              str(fields))
        check('错误信息带宽限期', "300s" in (fields.get("error") or ""),
              str(fields.get("error")))

    print('C. recovery/marked 事件')
    await events.flush(2.0)
    mark = [e for e in got if e["type"] == "recovery/marked"]
    check('一条恢复事件', len(mark) == 1, str(got))
    if mark:
        e = mark[0]
        check('run_id 指向被恢复 run', e["run_id"] == "run-a", e["run_id"])
        p = e["payload"]
        check('payload 含前后状态',
              p.get("previous_status") == "running"
              and p.get("action") == "marked_failed", str(p))
        check('payload 含宽限期与 workflow',
              p.get("grace_seconds") == 300
              and p.get("workflow_key") == "question_gen", str(p))

    print('D. CAS 失败不恢复')
    fake2 = FakeStore(rows, winners=set())
    recovered2 = await recovery.scan_once(grace_seconds=120, store_module=fake2)
    check('没有恢复记录', recovered2 == [], str(recovered2))
    check('两次尝试都发出', len(fake2.calls) == 2, str(fake2.calls))
    waiting = [e for e in got if e["type"] == "recovery/marked"]
    check('没有新增事件', len(waiting) == 1, str(waiting))

    events.reset_for_tests()
    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


def main():
    return asyncio.run(main_async())


if __name__ == '__main__':
    raise SystemExit(main())
