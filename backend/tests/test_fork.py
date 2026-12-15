"""分叉重跑 · 纯函数回归测试（2026-12-02）

锁住：
  · 下游节点计算（含分支、传递依赖）；
  · 分叉保留目标上游分支，丢弃目标及下游断点；
  · 未知节点报错；没有状态时清理干净。

跑：python tests/test_fork.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.checkpoint import downstream_nodes, filter_fork_resume
from agents.runtime.models import Node, Workflow

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


WF = Workflow(
    key="fork_test", name="分叉测试", description="",
    nodes=(
        Node("a"),
        Node("b", deps=("a",)),
        Node("c", deps=("a",)),
        Node("d", deps=("b",)),
        Node("e", deps=("d", "c")),
    ),
    final_key="e",
)

RESUME = {
    "done_nodes": ["a", "b", "c", "d", "e"],
    "state": {k: {"v": k} for k in ("a", "b", "c", "d", "e")},
}


def main():
    print('A. 下游节点')
    check('a 下游全部', downstream_nodes(WF, "a") == {"a", "b", "c", "d", "e"},
          str(downstream_nodes(WF, "a")))
    check('b 下游 b/d/e', downstream_nodes(WF, "b") == {"b", "d", "e"},
          str(downstream_nodes(WF, "b")))
    check('c 下游 c/e', downstream_nodes(WF, "c") == {"c", "e"},
          str(downstream_nodes(WF, "c")))
    check('d 下游 d/e', downstream_nodes(WF, "d") == {"d", "e"},
          str(downstream_nodes(WF, "d")))
    check('e 下游 e', downstream_nodes(WF, "e") == {"e"},
          str(downstream_nodes(WF, "e")))
    check('未知节点返回空', downstream_nodes(WF, "x") == set())

    print('B. 分叉保留上游分支')
    f_b = filter_fork_resume(RESUME, WF, "b")
    check('从 b 分叉保留 a/c', f_b["done_nodes"] == ["a", "c"],
          str(f_b))
    check('state 只带保留节点',
          f_b["state"] == {"a": {"v": "a"}, "c": {"v": "c"}},
          str(f_b["state"]))
    f_d = filter_fork_resume(RESUME, WF, "d")
    check('从 d 分叉保留 a/b/c', f_d["done_nodes"] == ["a", "b", "c"],
          str(f_d))
    f_e = filter_fork_resume(RESUME, WF, "e")
    check('从 e 分叉保留 a/b/c/d',
          f_e["done_nodes"] == ["a", "b", "c", "d"], str(f_e))
    f_a = filter_fork_resume(RESUME, WF, "a")
    check('从 a 分叉没有可复用', f_a == {"done_nodes": [], "state": {}},
          str(f_a))

    print('C. 边界')
    try:
        filter_fork_resume(RESUME, WF, "nope")
        check('未知节点抛 ValueError', False, '没有抛错')
    except ValueError:
        check('未知节点抛 ValueError', True)
    cleaned = filter_fork_resume(
        {"done_nodes": ["a", "b"], "state": {"a": {"v": 1}}}, WF, "b")
    check('没有 state 的 done 被清理',
          cleaned["done_nodes"] == ["a"], str(cleaned))
    empty = filter_fork_resume({}, WF, "b")
    check('空断点', empty == {"done_nodes": [], "state": {}}, str(empty))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
