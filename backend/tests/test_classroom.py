"""随堂记录 · 对齐与笔记结构回归（2026-12-07）

锁住：
  · 转写按幻灯片时间窗分配；第一页前的内容归第一页；
  · 没有幻灯片时合成一页，仍能生成笔记；
  · 模型给的 segment id 会解析成时间锚点，非法 id 被丢弃；
  · 模型输出不可用时走 fallback，不编造内容。

跑：python tests/test_classroom.py
"""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from routers.classroom import (
    _fallback_notes,
    _normalize_notes,
    _parse_json,
    align_slides,
)

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def main():
    print('A. 按幻灯片时间窗对齐')
    transcript = [
        {'start_ms': 0, 'end_ms': 1000, 'text': '课前闲聊'},
        {'start_ms': 2000, 'end_ms': 4000, 'text': '第一页内容'},
        {'start_ms': 6000, 'end_ms': 8000, 'text': '第二页开头'},
        {'start_ms': 9000, 'end_ms': 11000, 'text': '第二页结尾'},
    ]
    slides = [
        {'ts_ms': 1500, 'image_url': 's1'},
        {'ts_ms': 5000, 'image_url': 's2'},
    ]
    out = align_slides(transcript, slides, duration_ms=12000)
    check('两页', len(out) == 2, str(len(out)))
    check('第一页拿到课前+第一页', [s['id'] for s in out[0]['segments']] == [0, 1],
          str(out[0]['segments']))
    check('第二页拿到两段', [s['id'] for s in out[1]['segments']] == [2, 3],
          str(out[1]['segments']))
    check('第二页结束时间到 duration', out[1]['end_ms'] == 12000,
          str(out[1]['end_ms']))

    print('B. 没有幻灯片也能成稿')
    out = align_slides(transcript, [], duration_ms=12000)
    check('合成一页', len(out) == 1, str(len(out)))
    check('全部转写都在这页', len(out[0]['segments']) == 4,
          str(len(out[0]['segments'])))

    print('C. 模型输出收敛 + 锚点校验')
    material = [
        {
            'index': 1,
            'ts_ms': 1500,
            'start_ms': 1500,
            'end_ms': 5000,
            'image_url': 's1',
            'segments': [
                {'id': 0, 'start_ms': 0, 'end_ms': 1000, 'text': '课前闲聊'},
                {'id': 1, 'start_ms': 2000, 'end_ms': 4000, 'text': '第一页内容'},
            ],
        }
    ]
    parsed = {
        'summary': '本课讲三单变化。',
        'outline': ['提纲'],
        'chapters': [
            {'title': '引入', 'start_ms': 0, 'end_ms': 1000, 'summary': '开场'},
            {'title': '', 'start_ms': 0, 'end_ms': 0},
        ],
        'todos': ['复习三单变化'],
        'knowledge_points': [
            {'name': '三单变化', 'category': '英语', 'sub_category': '语法'},
            {'name': '三单变化', 'category': '英语'},
        ],
        'slides': [
            {
                'index': 1,
                'title': '第一页',
                'summary': '总结',
                'points': [
                    {'text': '要点 A', 'segments': [1]},
                    {'text': '要点 B', 'segments': [999]},
                    {'text': '要点 C', 'start_ms': 1500, 'end_ms': 1800},
                ],
                'terms': [{'term': '术语', 'explain': '解释'}],
                'questions': ['问题'],
            },
            {'index': 99, 'title': '越界页', 'points': []},
        ],
    }
    notes = _normalize_notes(parsed, material)
    check('只保留有效页', len(notes['slides']) == 1, str(len(notes['slides'])))
    check('有效 id 解析成锚点',
          notes['slides'][0]['points'][0]['start_ms'] == 2000 and
          notes['slides'][0]['points'][0]['end_ms'] == 4000,
          str(notes['slides'][0]['points'][0]))
    check('非法 id 回落默认锚点',
          notes['slides'][0]['points'][1]['start_ms'] == 1500,
          str(notes['slides'][0]['points'][1]))
    check('输出状态 ok', notes['analysis_status'] == 'ok', notes['analysis_status'])
    check('知识点去重', len(notes['knowledge_points']) == 1,
          str(notes['knowledge_points']))
    check('知识点字段', notes['knowledge_points'][0]['sub_category'] == '语法',
          str(notes['knowledge_points']))
    check('整堂总结', notes['summary'] == '本课讲三单变化。', notes['summary'])
    check('空标题章节被丢弃', len(notes['chapters']) == 1, str(notes['chapters']))
    check('待办', notes['todos'] == ['复习三单变化'], str(notes['todos']))

    print('D. 模型失败时兜底')
    fb = _fallback_notes(material)
    check('fallback 状态', fb['analysis_status'] == 'fallback', fb['analysis_status'])
    check('fallback 有页', len(fb['slides']) == 1, str(len(fb['slides'])))
    check('fallback 标 uncertain',
          all(p['uncertain'] for p in fb['slides'][0]['points']),
          str(fb['slides'][0]['points']))

    print('E. JSON 围栏解析')
    check('围栏可解析', _parse_json('```json\n{"a":1}\n```') == {'a': 1}, '')
    check('废话可解析', _parse_json('结果：{"a":1} 完毕') == {'a': 1}, '')
    check('坏 JSON 返回 None', _parse_json('不是 JSON') is None, '')

    print('F. /classroom/analyze 接口（fake 模型）')
    try:
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from routers import classroom

        app = FastAPI()
        app.include_router(classroom.router)
        app.dependency_overrides[classroom.get_current_user] = lambda: 'u1'
        classroom.verify_user_match = lambda *_args, **_kwargs: None
        classroom.call_llm_vision = lambda *_args, **_kwargs: (
            '{"title":"绪论","text":"课程介绍与目标","formulas":[],"diagram":""}'
        )
        classroom.call_llm = lambda *_args, **_kwargs: (
            '{"outline":["课程目标"],"slides":[{"index":1,"title":"绪论",'
            '"summary":"介绍课程目标","points":[{"text":"课程目标","segments":[0]}],'
            '"terms":[],"questions":["本课目标是什么？"]}]}'
        )
        client = TestClient(app)
        r = client.post('/classroom/analyze?user_id=u1', json={
            'title': '测试课堂',
            'duration_ms': 1000,
            'transcript': [
                {'start_ms': 0, 'end_ms': 1000, 'text': '第一页讲解'},
            ],
            'slides': [
                {'ts_ms': 0, 'image_url': 'data:image/png;base64,AAAA'},
            ],
        })
        body = r.json()
        check('HTTP 200', r.status_code == 200, str(r.status_code))
        check('ok 状态', body.get('analysis_status') == 'ok', str(body))
        check('页面标题', (body.get('slides') or [{}])[0].get('title') == '绪论', str(body))
        check('锚点解析',
              (body.get('slides') or [{}])[0].get('points', [{}])[0].get('start_ms') == 0,
              str(body))

        # 实时纪要：同一个 fake 换成 live-summary 的 JSON 形状
        classroom.call_llm = lambda *_args, **_kwargs: (
            '{"summary":"这一段讲了三单变化。","bullets":["主语是第三人称单数"],'
            '"keywords":["三单变化"]}'
        )
        lr = client.post('/classroom/live-summary?user_id=u1', json={
            'title': '测试课堂',
            'transcript': [
                {'start_ms': 0, 'end_ms': 1000, 'text': '第一页讲三单变化'},
            ],
        })
        lb = lr.json()
        check('实时纪要 HTTP 200', lr.status_code == 200, str(lr.status_code))
        check('实时纪要摘要', lb.get('summary') == '这一段讲了三单变化。', str(lb))
        check('实时纪要要点', lb.get('bullets') == ['主语是第三人称单数'], str(lb))
    except Exception as e:  # noqa: BLE001
        check('接口测试可运行', False, f'{type(e).__name__}: {e}')

    print('G. 课堂后续动作：出题 + 漫画（fake 生成器）')
    try:
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from routers import classroom
        from routers import questions as questions_router
        from services import question_sets, comic_gen

        app = FastAPI()
        app.include_router(classroom.router)
        app.dependency_overrides[classroom.get_current_user] = lambda: 'u1'
        classroom.verify_user_match = lambda *_args, **_kwargs: None

        async def fake_generate(user_id, category, topic, qtype, difficulty, extra,
                                *, persist=True):
            return {'id': f'q-{topic}', 'title': topic, 'question_type': qtype}

        async def fake_set(**kwargs):
            return {'id': 'set-1', 'name': kwargs.get('name'),
                    'question_ids': kwargs.get('question_ids')}

        async def fake_comic(**kwargs):
            return {'books': [{'id': 'book-1', 'status': 'generating'}],
                    'triggered': 1}

        questions_router.generate_question_core = fake_generate
        question_sets.create_set = fake_set
        comic_gen.ensure_comics = fake_comic
        client = TestClient(app)

        qr = client.post('/classroom/actions/questions?user_id=u1', json={
            'title': '三单课',
            'knowledge_points': [
                {'name': '三单变化', 'category': '英语', 'subject': '英语'},
                {'name': '一般现在时', 'category': '英语'},
            ],
            'count_per_point': 1,
        })
        qb = qr.json()
        check('出题 HTTP 200', qr.status_code == 200, str(qr.status_code))
        check('生成 2 道', qb.get('count') == 2, str(qb))
        check('题集带 id', (qb.get('set') or {}).get('id') == 'set-1', str(qb))

        cr = client.post('/classroom/actions/comics?user_id=u1', json={
            'knowledge_points': [{'name': '三单变化', 'subject': '英语'}],
        })
        cb = cr.json()
        check('漫画 HTTP 200', cr.status_code == 200, str(cr.status_code))
        check('漫画返回 book',
              ((cb.get('results') or [{}])[0].get('books') or [{}])[0].get('id') == 'book-1',
              str(cb))
    except Exception as e:  # noqa: BLE001
        check('动作测试可运行', False, f'{type(e).__name__}: {e}')

    print('H. 会话持久化接口（fake Supabase）')
    try:
        import httpx
        from fastapi import FastAPI
        from fastapi.testclient import TestClient
        from routers import classroom

        app = FastAPI()
        app.include_router(classroom.router)
        app.dependency_overrides[classroom.get_current_user] = lambda: 'u1'
        classroom.verify_user_match = lambda *_args, **_kwargs: None

        saved = {}

        async def fake_db(method, path, *, params=None, body=None, prefer=None):
            if method == 'POST':
                saved['body'] = body
                return httpx.Response(201, json=[{'id': 's1', 'title': body.get('title')}])
            if method == 'GET' and path == 'class_sessions':
                if (params or {}).get('id'):
                    return httpx.Response(200, json=[{
                        'id': 's1', 'title': '测试课堂',
                        'notes': {'summary': '总结'},
                    }])
                return httpx.Response(200, json=[{'id': 's1', 'title': '测试课堂'}])
            if method == 'GET':
                return httpx.Response(200, json=[{'id': 's1', 'title': '测试课堂'}])
            if method == 'DELETE':
                return httpx.Response(204)
            return httpx.Response(500)

        classroom._db = fake_db
        client = TestClient(app)
        save = client.post('/classroom/sessions?user_id=u1', json={
            'title': '测试课堂',
            'duration_ms': 1000,
            'transcript': [{'start_ms': 0, 'end_ms': 1000, 'text': '讲了三单'}],
            'slides': [{'index': 1, 'ts_ms': 0, 'title': '第一页', 'image_url': 'data:x'}],
            'materials': [{'name': '课件.pptx', 'kind': 'pptx', 'chars': 100}],
            'notes': {
                'summary': '总结',
                'slides': [{'index': 1, 'title': '第一页', 'image_url': 'data:x'}],
            },
            'thumbnail': 'data:image/jpeg;base64,AAAA',
        })
        sb = save.json()
        check('保存 HTTP 200', save.status_code == 200, str(save.status_code))
        check('保存返回会话', (sb.get('session') or {}).get('id') == 's1', str(sb))
        check('落库去掉页面图',
              'image_url' not in (saved.get('body') or {}).get('notes', {}).get('slides', [{}])[0],
              str(saved.get('body')))
        check('缩略图保留', (saved.get('body') or {}).get('thumbnail', '').startswith('data:image'),
              str(saved.get('body')))

        ls = client.get('/classroom/sessions?user_id=u1')
        check('列表 HTTP 200', ls.status_code == 200, str(ls.status_code))
        check('列表返回', (ls.json().get('items') or [{}])[0].get('id') == 's1', str(ls.json()))

        gs = client.get('/classroom/sessions/s1?user_id=u1')
        check('详情 HTTP 200', gs.status_code == 200, str(gs.status_code))
        check('详情带 notes', (gs.json().get('session') or {}).get('notes', {}).get('summary') == '总结',
              str(gs.json()))

        ds = client.delete('/classroom/sessions/s1?user_id=u1')
        check('删除 HTTP 200', ds.status_code == 200, str(ds.status_code))
    except Exception as e:  # noqa: BLE001
        check('持久化测试可运行', False, f'{type(e).__name__}: {e}')

    print('I. 多设备续接：列表字段、409 与另存副本（fake Supabase）')
    try:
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
                'id': 's1', 'title': '线性代数第 3 讲', 'duration_ms': 5000,
                'version': 3, 'source': 'app', 'course_name': '线性代数',
                'updated_at': '2026-12-13T08:00:00Z',
                'transcript': [{'start_ms': 0, 'end_ms': 1000, 'text': '旧转写'}],
                'slides': [{'index': 1, 'ts_ms': 0, 'title': '第一页',
                            'image_url': 'x'}],
                'materials': [{'name': '课件.pptx', 'kind': 'pptx', 'chars': 10}],
                'notes': {'summary': '旧总结', 'slides': []},
                'terms': [], 'corrections': {},
                'thumbnail': '', 'live_summary': None,
            },
            'list_select': '',
            'copy_body': None,
        }

        async def fake_db(method, path, *, params=None, body=None, prefer=None):
            params = params or {}
            if method == 'GET' and path == 'class_sessions':
                if params.get('id'):
                    return httpx.Response(200, json=[state['row']])
                state['list_select'] = params.get('select', '')
                brief = {
                    k: state['row'].get(k)
                    for k in ('id', 'title', 'duration_ms', 'created_at',
                              'updated_at', 'thumbnail', 'version', 'source',
                              'course_name', 'status')
                }
                return httpx.Response(200, json=[brief])
            if method == 'GET' and path == 'class_session_versions':
                return httpx.Response(200, json=[{'id': 'v2', 'version': 2}])
            if method == 'POST' and path == 'class_sessions':
                state['copy_body'] = body
                new = dict(state['row'])
                new.update(body or {})
                new['id'] = 's2'
                return httpx.Response(201, json=[new])
            if method == 'PATCH' and path == 'class_sessions':
                updated = dict(state['row'])
                updated.update(body or {})
                return httpx.Response(200, json=[updated])
            return httpx.Response(500)

        classroom._db = fake_db
        client = TestClient(app)

        ls = client.get('/classroom/sessions?user_id=u1')
        check('列表 HTTP 200', ls.status_code == 200, str(ls.status_code))
        check('列表带版本/来源/修改时间',
              all(k in state['list_select']
                  for k in ('version', 'source', 'updated_at')),
              state['list_select'])
        first = (ls.json().get('items') or [{}])[0]
        check('列表项含最近修改',
              first.get('updated_at') == '2026-12-13T08:00:00Z', str(first))

        conflict = client.patch('/classroom/sessions/s1?user_id=u1', json={
            'base_version': 2,
            'transcript': [{'start_ms': 0, 'end_ms': 1000, 'text': '本地改动'}],
        })
        check('旧版本 PATCH 409', conflict.status_code == 409,
              str(conflict.status_code))
        check('409 提示当前版本', '3' in str(conflict.json().get('detail')),
              str(conflict.json()))

        cp = client.post('/classroom/sessions/s1/copy?user_id=u1', json={
            'title': '线性代数第 3 讲（副本）',
            'transcript': [{'start_ms': 0, 'end_ms': 1000, 'text': '本地改动'}],
            'corrections': {'transcript_edited': True},
        })
        cb = cp.json()
        check('副本 HTTP 200', cp.status_code == 200, str(cp.status_code))
        check('副本返回新 id', (cb.get('session') or {}).get('id') == 's2', str(cb))
        check('副本使用本地转写',
              (state['copy_body'] or {}).get('transcript', [{}])[0]
              .get('text') == '本地改动', str(state['copy_body']))
        check('副本版本从 1 开始', (state['copy_body'] or {}).get('version') == 1,
              str(state['copy_body']))
        check('副本保留课程与来源',
              (state['copy_body'] or {}).get('course_name') == '线性代数'
              and (state['copy_body'] or {}).get('source') == 'app',
              str(state['copy_body']))
    except Exception as e:  # noqa: BLE001
        check('多设备测试可运行', False, f'{type(e).__name__}: {e}')

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
