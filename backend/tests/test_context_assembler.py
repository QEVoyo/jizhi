"""上下文装配器 · 回归测试（2026-12-02）

锁住：
  · token 估算对中文/英文的单调性；
  · 段顺序、manifest 与 hash 稳定；
  · 单段 quota 截断；
  · 全局预算先丢低优先级可选段，必需段不丢；
  · 空输入不抛错。

跑：python tests/test_context_assembler.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.context import ContextSection, assemble, estimate_tokens

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. token 估算')
    check('空文本为 0', estimate_tokens("") == 0)
    zh = "中" * 100
    en = "a" * 100
    check('中文约 1 字 1 token', 95 <= estimate_tokens(zh) <= 105,
          str(estimate_tokens(zh)))
    check('英文比中文省 token', estimate_tokens(en) < estimate_tokens(zh),
          f"{estimate_tokens(en)} vs {estimate_tokens(zh)}")

    print('B. 顺序、manifest 与 hash')
    pack = assemble([
        ContextSection("system", "SYSTEM-RULES", priority=0, required=True),
        ContextSection("task", "TASK-INPUT", priority=1, required=True),
        ContextSection("memory", "MEMORY-PACK", priority=5),
    ], max_tokens=10000)
    check('顺序保持', pack.text.startswith("SYSTEM-RULES")
          and "TASK-INPUT" in pack.text and "MEMORY-PACK" in pack.text)
    names = [s["name"] for s in pack.manifest["sections"]]
    check('manifest 段顺序', names == ["system", "task", "memory"], str(names))
    check('全部保留', all(s["kept"] for s in pack.manifest["sections"]))
    h1 = pack.manifest["sections"][0]["hash"]
    pack2 = assemble([
        ContextSection("system", "SYSTEM-RULES", priority=0, required=True),
    ], max_tokens=10000)
    check('hash 稳定', h1 == pack2.manifest["sections"][0]["hash"])

    print('C. 单段 quota 截断')
    pack = assemble([
        ContextSection("memory", "M" * 400, quota=50),
    ], max_tokens=1000)
    mem = pack.manifest["sections"][0]
    check('标记 trimmed', mem["trimmed"] is True)
    check('token 不超 quota', mem["tokens"] <= 50, str(mem["tokens"]))
    check('保留截断标记', "truncated" in pack.text)

    print('D. 全局预算先丢低优先级可选段')
    pack = assemble([
        ContextSection("system", "S" * 30, priority=0, required=True),
        ContextSection("task", "T" * 30, priority=1, required=True),
        ContextSection("memory", "M" * 1200, priority=9),
    ], max_tokens=100, output_reserve=0.0)
    check('memory 被丢', not pack.manifest["sections"][2]["kept"])
    check('system/task 保留', pack.manifest["sections"][0]["kept"]
          and pack.manifest["sections"][1]["kept"])
    check('文本不含 memory', "M" * 20 not in pack.text)
    check('dropped 记录', any(d["name"] == "memory" for d in pack.dropped),
          str(pack.dropped))
    check('总 token 控制在预算内', pack.total_tokens <= 100, str(pack.total_tokens))

    print('E. 必需段不整段丢弃')
    pack = assemble([
        ContextSection("system", "S" * 200, priority=0, required=True),
        ContextSection("task", "T" * 200, priority=1, required=True),
    ], max_tokens=100, output_reserve=0.0)
    check('必需段仍保留', all(s["kept"] for s in pack.manifest["sections"]))
    check('有截断', any(s["trimmed"] for s in pack.manifest["sections"]))

    print('F. 空输入')
    pack = assemble([], max_tokens=1000)
    check('空文本', pack.text == "" and pack.total_tokens == 0)

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
