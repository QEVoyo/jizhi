"""运行时 JSON 抠取 · 回归测试（2026-11-13）

真实圆桌里规划 Agent 出现过一次 `Expecting ',' delimiter` 的降级发言。
运行时原来用 `re.search + json.loads`，和全仓统一的 `utils.ai_json`
不是一套；这里锁住四类真实脏输出，防止再退回手写实现。

跑：python tests/test_runtime_json.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime.runners import _extract_json

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 普通 JSON')
    d = _extract_json('{"stance": "ok", "points": ["a"]}')
    check('dict 解析', isinstance(d, dict) and d['stance'] == 'ok')

    print('B. markdown 围栏 + 前后废话')
    d = _extract_json('好的，结果如下：\n```json\n{"stance": "降级", "confidence": 0}\n```\n请查收')
    check('围栏/废话', isinstance(d, dict) and d['stance'] == '降级')

    print('C. 尾逗号')
    d = _extract_json('{"a": 1, "b": [1, 2,],}')
    check('尾逗号', d == {"a": 1, "b": [1, 2]}, repr(d))

    print('D. 被截断')
    d = _extract_json('{"stance": "先观察", "points": ["样例 1"')
    check('截断补闭合', isinstance(d, dict) and d.get('stance') == '先观察', repr(d))

    print('E. 字符串里的括号不能骗过解析器')
    d = _extract_json('{"sql": "SELECT * FROM t WHERE x = \'}\'", "ok": true}')
    check('字符串内括号', isinstance(d, dict) and d['ok'] is True, repr(d))

    print('F. 真的抠不出时返回 None，不向调用方抛错')
    check('无效内容 → None', _extract_json('这次没有任何 JSON') is None)

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
