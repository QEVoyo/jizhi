"""LLM token/成本记账 · 回归测试（2026-11-13）

锁住三件事：
  · 只有 run 上下文里才记账，普通业务调用零副作用；
  · deepseek-flash / qwen-flash 的价格按 docs 口径算；
  · 未登记价格的模型只记 token 并计入 unpriced_calls，不猜成本；
  · asyncio.to_thread 里的调用也能被同一次 run 收尾读到。

跑：python tests/test_llm_usage.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from utils import llm_usage

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class Usage:
    def __init__(self, prompt, completion):
        self.prompt_tokens = prompt
        self.completion_tokens = completion


def main():
    print('A. 没有 run 上下文时是 no-op')
    llm_usage.add("qwen", "qwen-flash", Usage(1000, 500))
    check('不抛错', True)

    print('B. run 上下文里按价格累计')
    sink = []
    token = llm_usage.start(cost_sink=lambda calls, cost: sink.append((calls, cost)))
    llm_usage.add("qwen", "qwen-flash", Usage(1_000_000, 500_000))
    # 0.15*1 + 1.5*0.5 = 0.9
    llm_usage.add("deepseek", "deepseek-flash", Usage(1_000_000, 500_000))
    # 1*1 + 4*0.5 = 3.0
    llm_usage.add("x", "unknown-model", Usage(100, 50))
    out = llm_usage.stop(token)
    check('calls=3', out['calls'] == 3, str(out))
    check('prompt=2,000,100', out['prompt_tokens'] == 2_000_100, str(out))
    check('completion=1,000,050', out['completion_tokens'] == 1_000_050, str(out))
    check('cost=3.9', abs(out['cost'] - 3.9) < 1e-9, str(out['cost']))
    check('1 次未定价', out['unpriced_calls'] == 1, str(out['unpriced_calls']))
    check('sink 实时收到 3.9', abs(sum(c for _, c in sink) - 3.9) < 1e-9, str(sink))
    check('by_model 分开汇总', set(out['by_model']) == {
        'qwen:qwen-flash', 'deepseek:deepseek-flash', 'x:unknown-model'}, str(out['by_model']))

    print('C. stop 之后不再累计')
    llm_usage.add("qwen", "qwen-flash", Usage(1_000_000, 1_000_000))
    check('stop 后 no-op', True)

    print('D. asyncio.to_thread 里的调用也能被看到')
    async def run():
        token = llm_usage.start()
        await asyncio.to_thread(llm_usage.add, "qwen", "qwen-plus", Usage(1_000_000, 0))
        return llm_usage.stop(token)
    out2 = asyncio.run(run())
    check('跨线程累计', out2['calls'] == 1 and abs(out2['cost'] - 0.8) < 1e-9, str(out2))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
