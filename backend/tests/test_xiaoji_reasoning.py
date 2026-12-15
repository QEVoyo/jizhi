"""小基「查看思路」摘要 · 纯函数测试（2026-12-02）

锁住：
  · 提示词包含问题与回答，并对超长输入截断；
  · 摘要清理去掉围栏/前缀/多余空行；
  · 空结果兜底，超长截断。

跑：python tests/test_xiaoji_reasoning.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from services.xiaoji_reasoning import (FALLBACK, MAX_ITEM_CHARS, MAX_SUMMARY,
                                       build_prompt, clean_summary,
                                       parse_structured, structured_summary)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 提示词')
    p = build_prompt('三单变化怎么判断？', '看主语是不是第三人称单数。')
    check('包含问题', '三单变化怎么判断' in p)
    check('包含回答', '看主语是不是第三人称单数' in p)
    check('包含纪律', '不展示原始思维链' in p and '不编造' in p)
    no_q = build_prompt('', '答案')
    check('空问题有兜底', '学生没有留下文字问题' in no_q)
    long = build_prompt('问' * 2000, '答' * 5000)
    check('问题截到 1000', '问' * 1000 in long and '问' * 1001 not in long)
    check('回答截到 4000', '答' * 4000 in long and '答' * 4001 not in long)

    print('B. 摘要清理')
    check('去思路前缀', clean_summary('思路：先看主语，再判断时态。')
          == '先看主语，再判断时态。')
    check('去围栏', clean_summary('```\n先看主语。\n```') == '先看主语。')
    check('压缩空行', clean_summary('第一句。\n\n\n\n第二句。')
          == '第一句。\n\n第二句。')
    check('空结果兜底', clean_summary('   ') == FALLBACK)
    long_s = '思' * 800
    out = clean_summary(long_s)
    check('超长截断加省略号',
          len(out) == MAX_SUMMARY + 1 and out.endswith('…'), str(len(out)))
    check('普通摘要原样保留', clean_summary('先定位考点，再逐步验证。')
          == '先定位考点，再逐步验证。')

    print('C. 框架目录')
    check('提示词含解题框架', 'problem_solving' in p and '解题框架' in p)
    check('提示词含决策框架', 'decision' in p and '决策框架' in p)
    check('提示词含日常/情绪框架', 'everyday' in p and 'emotion' in p)
    check('提示词要求取舍', '取舍' in p and 'cost' in p)
    check('提示词禁止原始思维链', '不展示原始思维链' in p)

    print('D. 结构化解析')
    raw = '''```json
    {
      "meta": {
        "intent": "solve",
        "framework": "problem_solving",
        "why": "有明确求解目标，条件完整",
        "confidence": 0.92,
        "alternative": "concept：如果你只想理解定义"
      },
      "gist": "先配方看顶点，不要直接代端点。",
      "sections": [
        {"key": "read", "items": ["二次函数，定义域全体实数", "求最小值"]},
        {"key": "concept", "chips": ["二次函数顶点式", "配方法"]},
        {"key": "steps", "steps": [
          {"title": "配方", "detail": "f(x) = (x-2)^2 - 1"},
          {"title": "看顶点", "detail": "开口向上，顶点 (2,-1) 就是最小值点"}
        ]},
        {"key": "verify", "items": ["代 x=2 得 -1", "定义域有限时还要比较端点"]}
      ],
      "tradeoffs": [
        {"dimension": "通法 vs 巧解", "choice": "通法",
         "why": "你在学方法", "cost": "步骤稍长"}
      ],
      "boundary": ["定义域有限时，最小值可能在端点"],
      "answer": "-1（x = 2）",
      "next": "要不要再做一道定义域有限的变式？"
    }
    ```'''
    s = parse_structured(raw)
    check('结构化解析成功', s is not None, str(s))
    if s:
        check('框架名由注册表覆盖', s['meta']['framework_name'] == '解题框架',
              str(s['meta']))
        check('保留 why / confidence',
              s['meta']['why'] == '有明确求解目标，条件完整'
              and abs(s['meta']['confidence'] - 0.92) < 0.001, str(s['meta']))
        check('段落顺序固定',
              [x['key'] for x in s['sections']]
              == ['read', 'concept', 'steps', 'verify'], str(s['sections']))
        check('items 段落', s['sections'][0]['items'][0].startswith('二次函数'),
              str(s['sections'][0]))
        check('chips 段落', s['sections'][1]['chips'] == ['二次函数顶点式', '配方法'],
              str(s['sections'][1]))
        check('steps 段落', len(s['sections'][2]['steps']) == 2,
              str(s['sections'][2]))
        check('取舍解析', s['tradeoffs'][0]['choice'] == '通法',
              str(s['tradeoffs']))
        check('边界 / 结论', s['boundary'] and s['answer'] == '-1（x = 2）',
              str(s))
        check('摘要取 gist', structured_summary(s) == '先配方看顶点，不要直接代端点。',
              structured_summary(s))
        check('JSON 兜底摘要不吐大括号',
              clean_summary(raw) == '先配方看顶点，不要直接代端点。',
              clean_summary(raw))

    print('E. 降级与截断')
    unknown = parse_structured('''{
      "meta": {"framework": "not_a_framework", "confidence": "bad"},
      "sections": [
        {"key": "understand", "items": ["我理解你在问 A"]},
        {"key": "judge", "items": ["关键在 B"]},
        {"key": "advice", "items": ["先做 C"]}
      ],
      "tradeoffs": [{"dimension": "先答 vs 先问", "choice": "先答"}]
    }''')
    check('未知框架回退 generic',
          unknown is not None and unknown['meta']['framework'] == 'generic',
          str(unknown['meta'] if unknown else None))
    check('坏 confidence 回 0.5',
          unknown is not None and unknown['meta']['confidence'] == 0.5,
          str(unknown['meta'] if unknown else None))
    check('缺取舍返回 None', parse_structured('''{
      "meta": {"framework": "problem_solving"},
      "sections": [
        {"key": "read", "items": ["a"]},
        {"key": "verify", "items": ["b"]}
      ],
      "tradeoffs": []
    }''') is None)
    check('普通文本不是 JSON 也能解析失败',
          parse_structured('先看主语，再判断时态。') is None)
    long_raw = '''{
      "meta": {"framework": "problem_solving"},
      "sections": [
        {"key": "read", "items": ["%s"]},
        {"key": "verify", "items": ["ok"]}
      ],
      "tradeoffs": [{"dimension": "通法 vs 巧解", "choice": "通法"}]
    }''' % ('长' * 200)
    ls = parse_structured(long_raw)
    check('超长条目截断',
          ls is not None
          and len(ls['sections'][0]['items'][0]) <= MAX_ITEM_CHARS,
          str(len(ls['sections'][0]['items'][0]) if ls else None))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
