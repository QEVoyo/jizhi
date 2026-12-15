"""查看思路路由：结构化返回与纯文本兜底（2026-12-14）。

跑：python tests/test_reasoning_route.py
不连模型 / Supabase：fake call_qwen + fake 配额。
"""
import io
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routers.community import xiaoji
    from utils import reputation_gate

    async def fake_consume(_uid, *, kind='generate'):
        return True, -1

    reputation_gate.consume_ai_quota = fake_consume

    state = {'raw': ''}

    def fake_qwen(messages, temperature=0.7, model=None, purpose='unknown'):
        return state['raw']

    xiaoji.call_qwen = fake_qwen

    app = FastAPI()
    app.include_router(xiaoji.router)
    app.dependency_overrides[xiaoji.get_current_user] = lambda: 'u1'
    client = TestClient(app)

    structured = {
        'meta': {
            'intent': 'solve',
            'framework': 'problem_solving',
            'why': '有明确求解目标',
            'confidence': 0.9,
        },
        'gist': '先配方看顶点。',
        'sections': [
            {'key': 'read', 'items': ['求最小值']},
            {'key': 'concept', 'chips': ['配方法']},
            {'key': 'steps', 'steps': [{'title': '配方', 'detail': 'f(x)=(x-2)^2-1'}]},
            {'key': 'verify', 'items': ['代 x=2']},
        ],
        'tradeoffs': [
            {'dimension': '通法 vs 巧解', 'choice': '通法', 'why': '学方法'},
        ],
        'answer': '-1',
    }

    print('A. 结构化返回')
    state['raw'] = '```json\n' + json.dumps(structured, ensure_ascii=False) + '\n```'
    r = client.post('/community/xiaoji/reasoning-summary', json={
        'question': '求最小值', 'answer': '先配方。',
    })
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('summary 取 gist', b.get('summary') == '先配方看顶点。', str(b))
    st = b.get('structured') or {}
    check('structured 非空', bool(st), str(b))
    check('框架名', (st.get('meta') or {}).get('framework_name') == '解题框架',
          str(st.get('meta')))
    check('段落 4 段', len(st.get('sections') or []) == 4, str(st.get('sections')))
    check('取舍 1 条', len(st.get('tradeoffs') or []) == 1, str(st.get('tradeoffs')))

    print('B. 模型不按 JSON 输出 → 纯文本兜底')
    state['raw'] = '先看主语，再判断时态。'
    r = client.post('/community/xiaoji/reasoning-summary', json={
        'question': '三单怎么判断？', 'answer': '看主语。',
    })
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('summary 保留文本', b.get('summary') == '先看主语，再判断时态。', str(b))
    check('structured 为 null', b.get('structured') is None, str(b))

    print('C. 缺回答 400')
    r = client.post('/community/xiaoji/reasoning-summary', json={
        'question': 'q', 'answer': '',
    })
    check('空回答 400', r.status_code == 400, str(r.status_code))

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
