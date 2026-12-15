"""结构化过题 JSON 解析 · 回归测试（2026-12-02）

锁住：
  · 正常 JSON → 4 步，顺序固定 read/solve/verify/explain；
  · markdown 围栏/前后废话能被 extract_object 吃掉；
  · 解析失败 → 单步原文兜底，答案回落到题目自带答案；
  · 某一步是字符串时也能映射成 summary/content。

跑：python tests/test_eval_steps_parse.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from routers.community.xiaoji import _build_eval_steps

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 正常 JSON')
    raw = '''{
      "read": {"summary": "考三单", "content": "主语是 He"},
      "solve": {"summary": "看主语", "content": "用 goes"},
      "verify": {"summary": "代回", "content": "He goes 正确"},
      "explain": {"summary": "收束", "content": "第三人称单数"},
      "answer": "B",
      "knowledge_points": ["三单变化"],
      "reply": "关键看主语"
    }'''
    out = _build_eval_steps(raw, "A")
    check('四步齐全', [s['key'] for s in out['steps']] ==
          ['read', 'solve', 'verify', 'explain'], str(out['steps']))
    check('答案优先模型', out['answer'] == 'B', out['answer'])
    check('知识点', out['knowledge_points'] == ['三单变化'], str(out['knowledge_points']))
    check('总结', out['reply'] == '关键看主语', out['reply'])

    print('B. markdown 围栏 + 前后废话')
    fenced = '好的，这是结果：\n```json\n' + raw + '\n```\n希望有帮助。'
    out = _build_eval_steps(fenced, "A")
    check('仍解析出四步', len(out['steps']) == 4, str(len(out['steps'])))

    print('C. 解析失败 → 单步兜底')
    out = _build_eval_steps('这不是 JSON', "A")
    check('单步', len(out['steps']) == 1, str(len(out['steps'])))
    check('兜底步是解析', out['steps'][0]['key'] == 'explain', out['steps'][0]['key'])
    check('答案回落', out['answer'] == 'A', out['answer'])
    check('原文保留', '这不是 JSON' in out['steps'][0]['content'],
          out['steps'][0]['content'])

    print('D. 某一步是字符串')
    out = _build_eval_steps('{"read": "先看主语", "reply": ""}', "A")
    check('字符串变 content', out['steps'][0]['content'] == '先看主语',
          str(out['steps']))
    check('空 reply 有默认', out['reply'].startswith('我把这道题'), out['reply'])

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
