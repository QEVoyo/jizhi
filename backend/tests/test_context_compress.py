"""LLM 上下文压缩 · 纯函数测试（2026-12-02）

锁住：
  · 超过配额才触发摘要；
  · 提示词包含纪律与输入截断；
  · 摘要清理去围栏/前缀/空行，限长与空结果兜底。

跑：python tests/test_context_compress.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.context_compress import (MAX_SUMMARY_CHARS,
                                             build_memory_prompt, clean_summary,
                                             should_compress)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 触发判断')
    check('短记忆不压缩', should_compress('三单变化薄弱', 600) is False)
    check('长记忆触发', should_compress('中' * 700, 600) is True)
    check('空记忆不触发', should_compress('   ', 600) is False)

    print('B. 提示词')
    p = build_memory_prompt('目标：四级\n薄弱：三单变化')
    check('包含纪律', '不编造' in p and '不超过 300 字' in p)
    check('包含记忆', '三单变化' in p)
    long = build_memory_prompt('记' * 7000)
    check('输入截到 6000', '记' * 6000 in long and '记' * 6001 not in long)

    print('C. 摘要清理')
    check('去围栏与前缀',
          clean_summary('```\n要点：先看目标。\n```') == '先看目标。')
    check('压缩空行',
          clean_summary('第一行。\n\n\n\n第二行。') == '第一行。\n\n第二行。')
    check('空结果为空串', clean_summary('  ') == '')
    out = clean_summary('要' * 800)
    check('超长截断', len(out) == MAX_SUMMARY_CHARS + 1
          and out.endswith('…'), str(len(out)))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
