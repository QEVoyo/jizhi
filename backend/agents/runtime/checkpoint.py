"""检查点与分叉 · 纯函数（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7。
  · `downstream_nodes()`：目标节点及其所有传递依赖它的节点；
  · `filter_fork_resume()`：分叉时保留「不在目标下游」的断点节点，
    让目标节点及其下游重新执行，其余分支沿用原 run 的输出。

不负责 IO；`routers/agents.py` 负责读 step、建 run、起执行器。
"""
from __future__ import annotations


def downstream_nodes(workflow, target: str) -> set[str]:
    """返回 target 及所有（传递）依赖 target 的节点 key。

    target 不存在时返回空集合；DAG 本身无环由 Workflow.validate 保证。
    """
    keys = {n.key for n in workflow.nodes}
    if target not in keys:
        return set()
    out = {target}
    changed = True
    while changed:
        changed = False
        for n in workflow.nodes:
            if n.key in out:
                continue
            if any(dep in out for dep in n.deps):
                out.add(n.key)
                changed = True
    return out


def filter_fork_resume(resume: dict, workflow, until_node: str) -> dict:
    """保留断点里不在 `until_node` 下游的节点。

    返回 `{done_nodes, state}`；`until_node` 不存在时抛 ValueError。
    没有可复用节点时返回空结构（调用方按整轮执行处理）。
    """
    keys = {n.key for n in workflow.nodes}
    if until_node not in keys:
        raise ValueError(f"工作流没有节点: {until_node}")
    state_in = resume.get("state") if isinstance(resume, dict) else {}
    state_in = state_in if isinstance(state_in, dict) else {}
    downstream = downstream_nodes(workflow, until_node)
    keep = [k for k in (resume.get("done_nodes") or [])
            if k in state_in and k not in downstream]
    return {"done_nodes": keep, "state": {k: state_in[k] for k in keep}}
