"""课堂 / 小基 ASR WebSocket：token 鉴权与 AI 配额。

跑：python tests/test_asr_ws_auth.py
不连讯飞、不连 Supabase；只测 accept 之前的拒绝路径。
"""
import io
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
    from routers import xiaoji

    app = FastAPI()
    app.include_router(xiaoji.router)
    client = TestClient(app)

    state = {'uid': None, 'allowed': True, 'calls': 0}

    async def fake_verify(_token):
        return state['uid']

    async def fake_quota(_uid, *, kind='generate'):
        state['calls'] += 1
        return state['allowed'], 0

    xiaoji._verify_ws_token = fake_verify
    xiaoji.consume_ai_quota = fake_quota

    print('A. 无凭证')
    state['uid'] = None
    state['calls'] = 0
    denied = False
    try:
        with client.websocket_connect('/xiaoji/asr-ws?token=') as ws:
            ws.receive_text()
    except Exception:
        denied = True
    check('无 token 拒绝连接', denied)
    check('无 token 不扣配额', state['calls'] == 0, str(state))

    print('B. 配额用完')
    state['uid'] = 'u1'
    state['allowed'] = False
    state['calls'] = 0
    got_error = ''
    with client.websocket_connect('/xiaoji/asr-ws?token=t') as ws:
        msg = ws.receive_json()
        got_error = str(msg.get('error') or '')
    check('配额用完扣一次', state['calls'] == 1, str(state))
    check('返回配额提示', '次数已用完' in got_error, got_error)

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
