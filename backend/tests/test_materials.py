"""课程资料库（方向二）· 课程 / 上传 / 去重 / 版本 / 搜索 / 关联。

跑：python tests/test_materials.py
不连 Supabase、不调真实模型。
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


def _eq(params, key):
    v = (params or {}).get(key, "")
    return v[3:] if isinstance(v, str) and v.startswith("eq.") else v


def main():
    import httpx
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    from routers import materials

    app = FastAPI()
    app.include_router(materials.router)
    app.dependency_overrides[materials.get_current_user] = lambda: 'u1'
    materials.verify_user_match = lambda *_a, **_k: None

    state = {
        "courses": [],
        "materials": [],
        "versions": [],
        "links": [],
        "missing": False,
        "snapshots": [],
        "seq": 0,
    }

    def nid(prefix):
        state["seq"] += 1
        return f"{prefix}{state['seq']}"

    async def fake_db(method, path, *, params=None, body=None, prefer=None):
        if state["missing"]:
            return httpx.Response(400, text='{"code":"PGRST204","message":"relation does not exist"}')
        if path == "courses":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("c")
                row["status"] = "active"
                state["courses"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                rows = [r for r in state["courses"] if r.get("user_id") == _eq(params, "user_id")]
                return httpx.Response(200, json=rows)
            if method == "PATCH":
                cid = _eq(params, "id")
                for r in state["courses"]:
                    if r["id"] == cid:
                        r.update(body or {})
                        return httpx.Response(200, json=[r])
                return httpx.Response(200, json=[])
            if method == "DELETE":
                cid = _eq(params, "id")
                state["courses"] = [r for r in state["courses"] if r["id"] != cid]
                return httpx.Response(204)
        if path == "materials":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("m")
                row["created_at"] = "2026-12-08T00:00:00Z"
                row["updated_at"] = "2026-12-08T00:00:00Z"
                state["materials"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                rows = list(state["materials"])
                for key in ("user_id", "course_id", "kind", "hash", "id"):
                    want = _eq(params, key)
                    if want:
                        rows = [r for r in rows if str(r.get(key) or "") == want]
                if "title" in (params or {}):
                    want = _eq(params, "title")
                    rows = [r for r in rows if r.get("title") == want]
                return httpx.Response(200, json=rows)
            if method == "PATCH":
                mid = _eq(params, "id")
                for r in state["materials"]:
                    if r["id"] == mid:
                        r.update(body or {})
                        return httpx.Response(200, json=[r])
                return httpx.Response(200, json=[])
            if method == "DELETE":
                mid = _eq(params, "id")
                state["materials"] = [r for r in state["materials"] if r["id"] != mid]
                state["links"] = [r for r in state["links"] if r["material_id"] != mid]
                return httpx.Response(204)
        if path == "material_versions":
            if method == "POST":
                state["snapshots"].append(body)
                return httpx.Response(201)
            if method == "GET":
                mid = _eq(params, "material_id")
                return httpx.Response(200, json=[
                    {"id": f"v{i}", "version": r["version"], "title": r.get("title", "")}
                    for i, r in enumerate(state["snapshots"])
                    if r["material_id"] == mid
                ])
        if path == "material_links":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("l")
                state["links"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                return httpx.Response(200, json=state["links"])
        return httpx.Response(500, text='unexpected')

    class FakeResult:
        filename = "lecture.pdf"
        source_type = "pdf"

        def text_excerpt(self, n=9000):
            return "傅里叶变换把时域信号拆成频域。采样定理决定离散化。"

    async def fake_ingest(data, filename, mime=""):
        return FakeResult()

    materials._db = fake_db
    materials.doc_ingest.check_supported = lambda *_a, **_k: (True, "")
    materials.doc_ingest.ingest = fake_ingest
    materials.call_llm = lambda *_a, **_k: (
        '{"title":"信号与系统第3讲","summary":"讲傅里叶变换与采样定理。",'
        '"tags":["傅里叶","采样"],'
        '"knowledge_points":[{"name":"傅里叶变换","category":"信号"}]}'
    )

    client = TestClient(app)

    print('A. 课程 CRUD')
    r = client.post('/materials/courses?user_id=u1', json={
        "name": "信号与系统", "term": "2026 秋", "teacher": "李老师",
    })
    b = r.json()
    cid = (b.get("course") or {}).get("id")
    check('创建 200', r.status_code == 200, str(r.status_code))
    check('课程 id', cid == 'c1', str(b))
    r = client.get('/materials/courses?user_id=u1')
    check('列表 200', r.status_code == 200, str(r.status_code))
    check('列表 1 门', len(r.json().get('items') or []) == 1, str(r.json()))
    r = client.patch(f'/materials/courses/{cid}?user_id=u1', json={"teacher": "王老师"})
    check('更新 200', r.status_code == 200, str(r.status_code))
    check('教师已改', (r.json().get('course') or {}).get('teacher') == '王老师', str(r.json()))

    print('B. 上传新资料')
    r = client.post(f'/materials/upload?user_id=u1&course_id={cid}',
                    files={"file": ("lecture.pdf", b"%PDF-1.4 fake", "application/pdf")})
    b = r.json()
    mid = (b.get("material") or {}).get("id")
    check('上传 200', r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check('返回 id', bool(mid), str(b))
    check('标题来自 AI', (b.get("material") or {}).get("title") == "信号与系统第3讲", str(b))
    check('摘要来自 AI', "傅里叶" in (b.get("material") or {}).get("summary", ""), str(b))
    check('知识点 1 个', len((b.get("material") or {}).get("knowledge_points") or []) == 1, str(b))
    check('version=1', (b.get("material") or {}).get("version") == 1, str(b))

    print('C. 同 hash 去重')
    r = client.post(f'/materials/upload?user_id=u1&course_id={cid}',
                    files={"file": ("lecture.pdf", b"%PDF-1.4 fake", "application/pdf")})
    b = r.json()
    check('去重 200', r.status_code == 200, str(r.status_code))
    check('duplicate=true', b.get('duplicate') is True, str(b))
    check('不再新建', len(state['materials']) == 1, str(len(state['materials'])))

    print('D. 同名新内容 → 版本')
    r = client.post(f'/materials/upload?user_id=u1&course_id={cid}',
                    files={"file": ("lecture.pdf", b"%PDF-1.4 fake v2", "application/pdf")})
    b = r.json()
    check('新版本 200', r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check('versioned=true', b.get('versioned') is True, str(b))
    check('version=2', (b.get("material") or {}).get("version") == 2, str(b))
    check('旧版本快照 1 条', len(state['snapshots']) == 1, str(state['snapshots']))
    check('快照 version=1', state['snapshots'][0]['version'] == 1, str(state['snapshots']))

    print('E. 搜索')
    r = client.get('/materials?user_id=u1&q=傅里叶')
    b = r.json()
    check('搜索 200', r.status_code == 200, str(r.status_code))
    check('命中 1 条', (b.get('total') or 0) == 1, str(b))
    r = client.get('/materials?user_id=u1&q=不存在的词')
    check('无命中 0 条', (r.json().get('total') or 0) == 0, str(r.json()))

    print('F. 详情 / 版本 / 关联')
    r = client.get(f'/materials/{mid}?user_id=u1')
    b = r.json()
    check('详情 200', r.status_code == 200, str(r.status_code))
    check('详情有摘要', "傅里叶" in (b.get('material') or {}).get('summary', ''), str(b))
    check('详情带版本', len(b.get('versions') or []) >= 1, str(b))
    r = client.post(f'/materials/{mid}/links?user_id=u1', json={
        "target_type": "class_session", "target_id": "s1", "confidence": 0.9,
    })
    check('关联 200', r.status_code == 200, str(r.status_code))
    check('关联返回', (r.json().get('link') or {}).get('target_id') == 's1', str(r.json()))
    r = client.get(f'/materials/{mid}/versions?user_id=u1')
    check('版本列表 200', r.status_code == 200, str(r.status_code))
    r = client.delete(f'/materials/{mid}?user_id=u1')
    check('删除资料 200', r.status_code == 200, str(r.status_code))

    print('G. 表缺失 503')
    state['missing'] = True
    r = client.get('/materials/courses?user_id=u1')
    check('课程 503', r.status_code == 503, str(r.status_code))
    check('提示执行 SQL', 'course_materials.sql' in r.json().get('detail', ''), str(r.json()))

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
