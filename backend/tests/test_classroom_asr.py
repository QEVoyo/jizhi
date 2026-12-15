"""批量 ASR：分片顺序、失败隔离与参数上限。

跑：python tests/test_classroom_asr.py
不连讯飞、不连 Supabase；fake XunfeiClient + fake 配额。
"""
import base64
import io
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def b64(text: str) -> str:
    return base64.b64encode(text.encode('utf-8')).decode('ascii')


def main():
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routers import classroom
    from utils import reputation_gate

    async def fake_consume(_uid, *, kind='generate'):
        return True, -1

    reputation_gate.consume_ai_quota = fake_consume

    class FakeXunfei:
        def speech_to_text(self, audio, fmt='wav', purpose='unknown'):
            text = audio.decode('utf-8')
            # 故意让靠前的分片更慢，验证结果仍按 seq 排序。
            if text == 'seg0':
                time.sleep(0.05)
            elif text == 'seg1':
                time.sleep(0.01)
            if text == 'bad':
                return None
            return text

    classroom.XunfeiClient = FakeXunfei
    classroom.verify_user_match = lambda *_a, **_k: None

    app = FastAPI()
    app.include_router(classroom.router)
    app.dependency_overrides[classroom.get_current_user] = lambda: 'u1'
    client = TestClient(app)

    print('A. 乱序分片按 seq 返回')
    r = client.post('/classroom/asr?user_id=u1', json={
        'chunks': [
            {'seq': 2, 'audio_base64': b64('seg2')},
            {'seq': 0, 'audio_base64': b64('seg0')},
            {'seq': 1, 'audio_base64': b64('seg1')},
        ],
    })
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    seqs = [x['seq'] for x in b.get('items') or []]
    check('分片顺序 0/1/2', seqs == [0, 1, 2], str(seqs))
    check('文本顺序正确',
          [x['text'] for x in b.get('items') or []] == ['seg0', 'seg1', 'seg2'],
          str(b))
    check('合并文本按顺序', b.get('text') == 'seg0\nseg1\nseg2', str(b))
    check('全部成功计数', b.get('ok') == 3 and b.get('failed') == 0, str(b))

    print('B. 重复 seq 只转一次')
    r = client.post('/classroom/asr?user_id=u1', json={
        'chunks': [
            {'seq': 0, 'audio_base64': b64('first')},
            {'seq': 0, 'audio_base64': b64('second')},
        ],
    })
    b = r.json()
    check('只返回一项', len(b.get('items') or []) == 1, str(b))
    check('保留第一个', (b.get('items') or [{}])[0].get('text') == 'first', str(b))

    print('C. 单个分片失败不影响其它')
    r = client.post('/classroom/asr?user_id=u1', json={
        'chunks': [
            {'seq': 0, 'audio_base64': b64('ok')},
            {'seq': 1, 'audio_base64': '!!!not-base64!!!'},
            {'seq': 2, 'audio_base64': b64('bad')},
            {'seq': 3, 'audio_base64': b64('ok3')},
        ],
    })
    b = r.json()
    items = {x['seq']: x for x in (b.get('items') or [])}
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('成功 2 项', b.get('ok') == 2 and b.get('failed') == 2, str(b))
    check('坏编码报错', '编码' in items.get(1, {}).get('error', ''), str(items))
    check('识别失败报错', items.get(2, {}).get('error') == '识别失败', str(items))
    check('合并文本只含成功项', b.get('text') == 'ok\nok3', str(b))

    print('D. 参数上限')
    r = client.post('/classroom/asr?user_id=u1', json={'chunks': []})
    check('空分片 400', r.status_code == 400, str(r.status_code))
    r = client.post('/classroom/asr?user_id=u1', json={
        'chunks': [{'seq': i, 'audio_base64': b64('x')} for i in range(13)],
    })
    check('超过 12 片 400', r.status_code == 400, str(r.status_code))
    r = client.post('/classroom/asr?user_id=u1', json={
        'chunks': [{'seq': 0, 'audio_base64': b64('x'), 'format': 'mp3'}],
    })
    b = r.json()
    check('不支持的格式报错',
          '只支持' in (b.get('items') or [{}])[0].get('error', ''), str(b))

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
