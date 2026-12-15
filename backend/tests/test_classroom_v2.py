"""随堂记录会话 v2：草稿 / 版本 / 冲突 / 重生成。

跑：python tests/test_classroom_v2.py
不连 Supabase、不调真实模型；用 fake _db 与 fake LLM。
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
    import httpx
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routers import classroom

    app = FastAPI()
    app.include_router(classroom.router)
    app.dependency_overrides[classroom.get_current_user] = lambda: 'u1'
    classroom.verify_user_match = lambda *_args, **_kwargs: None

    state = {
        'row': {
            'id': 's1',
            'user_id': 'u1',
            'title': '测试课堂',
            'duration_ms': 5000,
            'version': 1,
            'status': 'draft',
            'source': 'app',
            'transcript': [
                {'start_ms': 0, 'end_ms': 2000, 'text': '福利叶变换的定义'},
                {'start_ms': 2000, 'end_ms': 5000, 'text': '频域与时域'},
            ],
            'slides': [],
            'materials': [],
            'notes': {'summary': '旧总结'},
            'terms': [{'term': '傅里叶变换'}],
            'corrections': {},
            'created_at': '2026-12-08T00:00:00Z',
            'updated_at': '2026-12-08T00:00:00Z',
        },
        'created': None,
        'patched': None,
        'snapshots': [],
        'version_list': [{'id': 'v1', 'version': 1}],
        'snapshot_rows': {
            1: {
                'id': 'v1',
                'session_id': 's1',
                'user_id': 'u1',
                'version': 1,
                'transcript': [
                    {'start_ms': 0, 'end_ms': 2000, 'text': '福利叶变换的定义'},
                ],
                'slides': [],
                'notes': {'summary': '旧总结'},
                'corrections': {'transcript_edited': True},
                'terms': [{'term': '福利叶变换'}],
                'created_at': '2026-12-08T00:00:00Z',
            },
            2: {
                'id': 'v2',
                'session_id': 's1',
                'user_id': 'u1',
                'version': 2,
                'transcript': [
                    {'start_ms': 0, 'end_ms': 2000, 'text': '傅里叶变换的定义'},
                ],
                'slides': [],
                'notes': {'summary': '第二版总结'},
                'corrections': {},
                'terms': [{'term': '傅里叶变换'}],
                'created_at': '2026-12-09T00:00:00Z',
            },
        },
        'missing_v2': False,
    }

    async def fake_db(method, path, *, params=None, body=None, prefer=None):
        if method == 'POST' and path == 'class_sessions':
            state['created'] = body
            if state['missing_v2']:
                return httpx.Response(
                    400, text='{"code":"PGRST204","message":"Could not find the course_id column"}'
                )
            row = dict(body)
            row['id'] = 's-new'
            return httpx.Response(201, json=[row])
        if method == 'GET' and path == 'class_sessions':
            return httpx.Response(200, json=[state['row']])
        if method == 'POST' and path == 'class_session_versions':
            state['snapshots'].append(body)
            return httpx.Response(201)
        if method == 'PATCH' and path == 'class_sessions':
            state['patched'] = {'params': params, 'body': body}
            if state['missing_v2']:
                return httpx.Response(
                    400, text='{"code":"PGRST204","message":"Could not find the version column"}'
                )
            updated = dict(state['row'])
            updated.update(body or {})
            updated['id'] = 's1'
            return httpx.Response(200, json=[updated])
        if method == 'GET' and path == 'class_session_versions':
            p = params or {}
            if p.get('select') == '*':
                v = int(str(p.get('version', 'eq.0')).split('.')[-1])
                row = state['snapshot_rows'].get(v)
                return httpx.Response(200, json=[row] if row else [])
            return httpx.Response(200, json=state['version_list'])
        return httpx.Response(500, text='unexpected')

    classroom._db = fake_db
    client = TestClient(app)

    print('A. 创建草稿')
    r = client.post('/classroom/sessions/draft?user_id=u1', json={
        'title': '线性代数第 3 讲',
        'duration_ms': 5000,
        'course_name': '线性代数',
        'source': 'android',
        'transcript': [{'start_ms': 0, 'end_ms': 2000, 'text': '矩阵'}],
        'terms': [{'term': '特征值'}],
        'corrections': {'transcript_edited': True},
    })
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('返回会话 id', (b.get('session') or {}).get('id') == 's-new', str(b))
    check('落库 status=draft', state['created'].get('status') == 'draft', str(state['created']))
    check('落库 version=1', state['created'].get('version') == 1, str(state['created']))
    check('落库 source=android', state['created'].get('source') == 'android', str(state['created']))
    check('落库 terms', state['created'].get('terms') == [{'term': '特征值'}], str(state['created']))

    print('B. 版本冲突')
    r = client.patch('/classroom/sessions/s1?user_id=u1', json={
        'base_version': 9,
        'notes': {'summary': '新总结'},
    })
    check('冲突 409', r.status_code == 409, str(r.status_code))
    check('冲突提示', '版本冲突' in r.json().get('detail', ''), str(r.json()))

    print('C. 正常更新 + 快照')
    r = client.patch('/classroom/sessions/s1?user_id=u1', json={
        'base_version': 1,
        'title': '修正后的课堂',
        'notes': {'summary': '傅里叶变换'},
        'terms': [{'term': '傅里叶变换'}],
        'base_version_typo_guard': True,
    })
    # 上面故意多传一个未知字段，Pydantic 默认忽略，不应报错
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('返回 version=2', (b.get('session') or {}).get('version') == 2, str(b))
    check('PATCH 带版本条件', (state['patched']['params'] or {}).get('version') == 'eq.1',
          str(state['patched']))
    check('PATCH 更新标题', state['patched']['body'].get('title') == '修正后的课堂',
          str(state['patched']))
    check('PATCH 写 version=2', state['patched']['body'].get('version') == 2,
          str(state['patched']))
    check('快照写入旧版本', state['snapshots'][0]['version'] == 1, str(state['snapshots']))
    check('快照保留旧总结', state['snapshots'][0]['notes'].get('summary') == '旧总结',
          str(state['snapshots'][0]))

    print('D. 版本列表')
    r = client.get('/classroom/sessions/s1/versions?user_id=u1')
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('返回版本', (r.json().get('items') or [{}])[0].get('version') == 1, str(r.json()))

    print('E. 重生成（带修正术语）')
    captured = {}

    def fake_llm(messages, *args, **kwargs):
        captured['prompt'] = messages[-1]['content']
        return ('{"summary":"修正后的总结","outline":["傅里叶变换"],'
                '"slides":[{"index":1,"title":"定义","summary":"频域",'
                '"points":[{"text":"傅里叶变换","segments":[0]}],'
                '"terms":[],"questions":[]}],'
                '"knowledge_points":[{"name":"傅里叶变换","category":"数学"}]}')

    classroom.call_llm = fake_llm
    classroom.call_llm_vision = lambda *_a, **_k: '{"title":"","text":"","formulas":[],"diagram":""}'
    r = client.post('/classroom/sessions/s1/reanalyze?user_id=u1', json={
        'transcript': [
            {'start_ms': 0, 'end_ms': 2000, 'text': '傅里叶变换的定义'},
            {'start_ms': 2000, 'end_ms': 5000, 'text': '频域与时域'},
        ],
        'terms': [{'term': '傅里叶变换'}],
    })
    b = r.json()
    check('HTTP 200', r.status_code == 200, str(r.status_code))
    check('返回 analysis', (b.get('analysis') or {}).get('summary') == '修正后的总结', str(b))
    check('提示词带术语', '本课术语：傅里叶变换' in captured.get('prompt', ''), captured.get('prompt', '')[:200])
    check('提示词带修正转写', '傅里叶变换的定义' in captured.get('prompt', ''), captured.get('prompt', '')[:200])

    print('G. 标错重生成')
    r = client.post('/classroom/sessions/s1/reanalyze?user_id=u1', json={
        'transcript': [
            {'start_ms': 0, 'end_ms': 2000, 'text': '傅里叶变换的定义'},
        ],
        'flags': [
            {'scope': 'summary', 'target': '旧总结',
             'reason': '把傅里叶写成了福利叶'},
            {'scope': 'slide', 'target': 'P1 定义',
             'reason': '要点与讲义不符'},
        ],
    })
    check('标错重生成 HTTP 200', r.status_code == 200, str(r.status_code))
    prompt = captured.get('prompt', '')
    check('提示词带标错原因', '把傅里叶写成了福利叶' in prompt, prompt[:300])
    check('提示词带标错范围', '摘要' in prompt and '逐页笔记' in prompt, prompt[:300])
    check('提示词要求修正', '用户标错' in prompt, prompt[:300])

    print('H. 版本详情')
    r = client.get('/classroom/sessions/s1/versions/1?user_id=u1')
    check('版本详情 HTTP 200', r.status_code == 200, str(r.status_code))
    check('版本详情返回旧总结',
          (r.json().get('version') or {}).get('notes', {}).get('summary') == '旧总结',
          str(r.json()))
    r = client.get('/classroom/sessions/s1/versions/99?user_id=u1')
    check('版本不存在 404', r.status_code == 404, str(r.status_code))

    print('I. 回滚')
    state['row']['version'] = 3
    state['row']['notes'] = {'summary': '当前总结'}
    before = len(state['snapshots'])
    r = client.post('/classroom/sessions/s1/rollback?user_id=u1', json={
        'version': 2,
        'base_version': 3,
    })
    b = r.json()
    check('回滚 HTTP 200', r.status_code == 200, str(r.status_code))
    check('回滚返回来源版本', b.get('restored_from') == 2, str(b))
    check('PATCH 带当前版本条件',
          (state['patched']['params'] or {}).get('version') == 'eq.3',
          str(state['patched']))
    check('回滚写入新版本', state['patched']['body'].get('version') == 4,
          str(state['patched']))
    check('回滚恢复旧笔记',
          (state['patched']['body'].get('notes') or {}).get('summary') == '第二版总结',
          str(state['patched']))
    check('回滚恢复旧转写',
          (state['patched']['body'].get('transcript') or [{}])[0].get('text')
          == '傅里叶变换的定义', str(state['patched']))
    check('回滚前快照当前版本',
          len(state['snapshots']) == before + 1
          and state['snapshots'][-1]['version'] == 3,
          str(state['snapshots'][-1:]))
    check('回滚返回会话', (b.get('session') or {}).get('version') == 4, str(b))

    r = client.post('/classroom/sessions/s1/rollback?user_id=u1', json={
        'version': 1,
        'base_version': 1,
    })
    check('回滚版本冲突 409', r.status_code == 409, str(r.status_code))
    r = client.post('/classroom/sessions/s1/rollback?user_id=u1', json={
        'version': 3,
        'base_version': 3,
    })
    check('不能回滚到当前版本', r.status_code == 400, str(r.status_code))
    kept = state['snapshot_rows'].pop(2)
    r = client.post('/classroom/sessions/s1/rollback?user_id=u1', json={
        'version': 2,
        'base_version': 3,
    })
    check('回滚到不存在版本 404', r.status_code == 404, str(r.status_code))
    state['snapshot_rows'][2] = kept

    print('F. 缺 v2 列时明确 503')
    state['row']['version'] = 1
    state['missing_v2'] = True
    r = client.post('/classroom/sessions/draft?user_id=u1', json={'title': 'x'})
    check('草稿 503', r.status_code == 503, str(r.status_code))
    check('草稿提示执行 SQL', 'class_sessions_v2.sql' in r.json().get('detail', ''), str(r.json()))
    r = client.patch('/classroom/sessions/s1?user_id=u1', json={'base_version': 1})
    check('更新 503', r.status_code == 503, str(r.status_code))
    check('更新提示执行 SQL', 'class_sessions_v2.sql' in r.json().get('detail', ''), str(r.json()))

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
