"""题集创建服务 · 边界回归（2026-11-13）

真实创建路径已在体验账号上跑通（run 收尾自动建题集）；
这里只锁住“没有题就不建空题集”这条边界，避免团队全失败时留下空题集。

跑：python tests/test_question_sets.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from services import question_sets

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 空题目列表不创建题集')
    out = asyncio.run(question_sets.create_set(
        user_id='u1', name='空题集', description=None, question_ids=[]))
    check('返回 None', out is None, repr(out))

    print('B. 全是空 id 也不创建')
    out = asyncio.run(question_sets.create_set(
        user_id='u1', name='空题集', description=None, question_ids=['', None]))
    check('返回 None', out is None, repr(out))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
