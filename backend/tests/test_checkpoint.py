"""检查点续跑 · 回归测试（2026-12-02）

锁住：
  · 断点节点直接视为 done，不重跑，也不触发模型/工具；
  · 续跑节点补 skipped step 与 step/end 事件；
  · 每完成一个节点写 checkpoint.done_nodes；
  · 断点输出缺失时不跳过（回退为重跑该节点）；
  · `_checkpoint_resume` 只取 completed 且 output 为 dict 的 step。

跑：python tests/test_checkpoint.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime import dag, events, store
from agents.runtime.models import Node, RunContext, Workflow
from agents.runtime import runners

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class Harness:
    def __init__(self):
        self.steps = []
        self.checkpoints = []
        self.messages = []
        self.ran = []
        self._add_step = store.add_step
        self._update_step = store.update_step
        self._add_message = store.add_message
        self._update_run = store.update_run

    def install(self):
        async def add_step(run_id, node_key, agent_key="", status="running",
                           input_data=None, **extra):
            self.steps.append({
                "run_id": run_id, "node_key": node_key, "agent_key": agent_key,
                "status": status, "input": input_data,
            })
            return f"step-{len(self.steps)}"

        async def update_step(step_id, **fields):
            for s in self.steps:
                if step_id == f"step-{self.steps.index(s) + 1}":
                    s.update(fields)
                    return True
            return False

        async def add_message(*args, **kwargs):
            self.messages.append((args, kwargs))
            return True

        async def update_run(run_id, **fields):
            if "checkpoint" in fields:
                self.checkpoints.append(fields["checkpoint"])
            return True

        store.add_step = add_step
        store.update_step = update_step
        store.add_message = add_message
        store.update_run = update_run

    def restore(self):
        store.add_step = self._add_step
        store.update_step = self._update_step
        store.add_message = self._add_message
        store.update_run = self._update_run


def make_workflow():
    return Workflow(
        key="test_checkpoint", name="续跑测试", description="",
        nodes=(
            Node("a", tool="test.ok", timeout_s=5),
            Node("b", tool="test.ok", deps=("a",), timeout_s=5),
        ),
        final_key="b",
    )


async def main_async():
    h = Harness()
    h.install()
    original_runner = runners.TOOL_RUNNERS.get("test.ok")

    async def fake_tool(ctx, node):
        h.ran.append(node.key)
        return {"summary": f"ran {node.key}", "value": node.key}

    runners.TOOL_RUNNERS["test.ok"] = fake_tool
    got = []

    async def sink(batch):
        got.extend(batch)

    events.reset_for_tests()
    events.set_sink(sink)

    try:
        print('A. 断点节点跳过，剩余节点继续')
        ctx = RunContext(
            run_id="run-resume", user_id="u1", workflow_key="test_checkpoint",
            input={}, resume_done={"a"}, resume_state={"a": {"value": "a"}},
        )
        result = await execute_workflow(ctx)
        check('状态 completed', result["status"] == "completed", str(result))
        check('只跑了 b', h.ran == ["b"], str(h.ran))
        check('输出来自 b', result["output"]["value"] == "b", str(result["output"]))
        check('a 保留断点输出', ctx.state["a"]["value"] == "a", str(ctx.state))

        print('B. 断点 step 与检查点')
        a_step = next((s for s in h.steps if s["node_key"] == "a"), None)
        check('a 有 skipped step', a_step is not None
              and a_step["status"] == "skipped", str(a_step))
        check('a step 带断点输出', (a_step or {}).get("output", {}).get("value") == "a",
              str(a_step))
        b_step = next((s for s in h.steps if s["node_key"] == "b"), None)
        check('b 正常完成', b_step is not None
              and b_step["status"] == "completed", str(b_step))
        check('checkpoint 含 a/b', bool(h.checkpoints)
              and h.checkpoints[-1]["done_nodes"] == ["a", "b"],
              str(h.checkpoints))
        check('checkpoint 带 workflow 与时间',
              h.checkpoints[-1].get("workflow_key") == "test_checkpoint"
              and bool(h.checkpoints[-1].get("updated_at")),
              str(h.checkpoints[-1]))

        await events.flush(2.0)
        start = [e for e in got if e["type"] == "run/start"]
        check('run/start 带断点节点',
              bool(start) and start[0]["payload"].get("resumed_nodes") == ["a"],
              str(start))
        resumed = [e for e in got if e["type"] == "step/end"
                   and e["payload"].get("resumed")]
        check('断点 step/end 事件', len(resumed) == 1
              and resumed[0]["node_key"] == "a", str(resumed))

        print('C. 断点输出缺失时重跑')
        h2 = Harness()
        h2.install()
        h2.ran = h.ran
        h.ran.clear()
        ctx2 = RunContext(
            run_id="run-resume-2", user_id="u1", workflow_key="test_checkpoint",
            input={}, resume_done={"a"}, resume_state={},
        )
        result2 = await execute_workflow(ctx2)
        check('a 没有输出 → 重跑', h.ran == ["a", "b"], str(h.ran))
        check('仍然完成', result2["status"] == "completed")
        h2.restore()
    finally:
        if original_runner is None:
            runners.TOOL_RUNNERS.pop("test.ok", None)
        else:
            runners.TOOL_RUNNERS["test.ok"] = original_runner

    print('D. _checkpoint_resume 还原规则')
    from routers.agents import _checkpoint_resume
    original_get_steps = store.get_steps

    async def fake_get_steps(run_id):
        return [
            {"node_key": "a", "status": "completed", "output": {"v": 1}},
            {"node_key": "b", "status": "failed", "output": {"v": 2}},
            {"node_key": "c", "status": "completed", "output": {"v": 3}},
            {"node_key": "d", "status": "completed", "output": "not-a-dict"},
        ]

    store.get_steps = fake_get_steps
    try:
        resume = await _checkpoint_resume({
            "id": "r1",
            "checkpoint": {"done_nodes": ["a", "b", "d"]},
        })
        check('只取 completed + dict + 在断点内',
              resume["done_nodes"] == ["a"] and resume["state"] == {"a": {"v": 1}},
              str(resume))
        fallback = await _checkpoint_resume({"id": "r2", "checkpoint": {}})
        check('没有 checkpoint 回退到全部 completed step',
              fallback["done_nodes"] == ["a", "c"]
              and fallback["state"] == {"a": {"v": 1}, "c": {"v": 3}},
              str(fallback))
        bad = await _checkpoint_resume({
            "id": "r3", "checkpoint": {"done_nodes": ["x"]}})
        check('没有匹配 step 返回空', bad == {}, str(bad))
        as_str = await _checkpoint_resume({
            "id": "r4", "checkpoint": '{"done_nodes": ["a"]}'})
        check('字符串 checkpoint 兼容',
              as_str["done_nodes"] == ["a"], str(as_str))
        mismatch = await _checkpoint_resume({
            "id": "r5", "workflow_key": "question_gen_quick",
            "checkpoint": {"workflow_key": "question_gen",
                           "done_nodes": ["a"]}})
        check('workflow 不匹配不续跑', mismatch == {}, str(mismatch))
        matched = await _checkpoint_resume({
            "id": "r6", "workflow_key": "question_gen",
            "checkpoint": {"workflow_key": "question_gen",
                           "done_nodes": ["a"]}})
        check('workflow 匹配可续跑',
              matched["done_nodes"] == ["a"], str(matched))
    finally:
        store.get_steps = original_get_steps

    h.restore()
    events.reset_for_tests()
    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


async def execute_workflow(ctx):
    return await dag.execute(make_workflow(), ctx)


def main():
    return asyncio.run(main_async())


if __name__ == '__main__':
    raise SystemExit(main())
