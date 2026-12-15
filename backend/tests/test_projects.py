"""小组项目空间（方向五 MVP）· 项目 / 成员 / 讨论 / 任务 / 版本。

跑：python tests/test_projects.py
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
    from routers import projects

    app = FastAPI()
    app.include_router(projects.router)
    app.dependency_overrides[projects.get_current_user] = lambda: 'u1'
    projects.verify_user_match = lambda *_a, **_k: None

    state = {
        "projects": [],
        "members": [],
        "items": [],
        "comments": [],
        "tasks": [],
        "versions": [],
        "activity": [],
        "missing": False,
        "seq": 0,
    }

    def nid(prefix):
        state["seq"] += 1
        return f"{prefix}{state['seq']}"

    def filt(rows, params, key):
        want = _eq(params, key)
        if not want:
            return rows
        if want.startswith("in.(") and want.endswith(")"):
            ids = set(want[4:-1].split(","))
            return [r for r in rows if str(r.get(key)) in ids]
        return [r for r in rows if str(r.get(key) or "") == want]

    async def fake_db(method, path, *, params=None, body=None, prefer=None):
        if state["missing"]:
            return httpx.Response(400, text='{"code":"PGRST204","message":"relation does not exist"}')
        if path == "projects":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("p")
                row["status"] = "active"
                row["created_at"] = "2026-12-08T00:00:00Z"
                state["projects"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                rows = filt(state["projects"], params, "id")
                return httpx.Response(200, json=rows)
            if method == "PATCH":
                pid = _eq(params, "id")
                for r in state["projects"]:
                    if r["id"] == pid:
                        r.update(body or {})
                        return httpx.Response(200, json=[r])
                return httpx.Response(200, json=[])
            if method == "DELETE":
                pid = _eq(params, "id")
                state["projects"] = [r for r in state["projects"] if r["id"] != pid]
                return httpx.Response(204)
        if path == "project_members":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("pm")
                state["members"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                rows = filt(state["members"], params, "project_id")
                rows = filt(rows, params, "user_id")
                return httpx.Response(200, json=rows)
        if path == "project_items":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("i")
                state["items"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                return httpx.Response(200, json=filt(state["items"], params, "project_id"))
        if path == "project_comments":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("c")
                state["comments"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                return httpx.Response(200, json=filt(state["comments"], params, "project_id"))
        if path == "project_tasks":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("t")
                state["tasks"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                return httpx.Response(200, json=filt(state["tasks"], params, "project_id"))
            if method == "PATCH":
                tid = _eq(params, "id")
                for r in state["tasks"]:
                    if r["id"] == tid:
                        r.update(body or {})
                        return httpx.Response(200, json=[r])
                return httpx.Response(200, json=[])
        if path == "project_versions":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("v")
                state["versions"].append(row)
                return httpx.Response(201, json=[row])
            if method == "GET":
                return httpx.Response(200, json=filt(state["versions"], params, "project_id"))
        if path == "project_activity":
            if method == "POST":
                row = dict(body)
                row["id"] = nid("a")
                state["activity"].append(row)
                return httpx.Response(201)
            if method == "GET":
                return httpx.Response(200, json=filt(state["activity"], params, "project_id"))
        return httpx.Response(500, text="unexpected")

    projects._db = fake_db
    projects.call_llm = lambda *_a, **_k: (
        '{"summary":"小组确定了选题与分工。",'
        '"decisions":["选题定为信号处理"],'
        '"todos":[{"title":"整理文献","owner":"u2","due":"周五"}],'
        '"open_questions":["实验设备怎么借"]}'
    )
    client = TestClient(app)

    print('A. 创建项目')
    r = client.post('/projects?user_id=u1', json={
        "name": "信号处理课程项目", "course": "信号与系统",
        "goal": "完成课程报告", "start_at": "2026-12-08", "end_at": "2026-12-20",
    })
    b = r.json()
    pid = (b.get("project") or {}).get("id")
    check('创建 200', r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check('项目 id', bool(pid), str(b))
    check('owner 成员已建',
          any(m["project_id"] == pid and m["user_id"] == "u1" and m["role"] == "owner"
              for m in state["members"]), str(state["members"]))

    print('B. 项目列表')
    r = client.get('/projects?user_id=u1')
    check('列表 200', r.status_code == 200, str(r.status_code))
    check('列表 1 个', len(r.json().get('items') or []) == 1, str(r.json()))

    print('C. 成员与权限')
    r = client.post(f'/projects/{pid}/members?user_id=u1',
                    json={"user_id": "u2", "role": "editor"})
    check('加 editor 200', r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    r = client.post(f'/projects/{pid}/members?user_id=u1',
                    json={"user_id": "u3", "role": "viewer"})
    check('加 viewer 200', r.status_code == 200, str(r.status_code))
    r = client.get(f'/projects/{pid}?user_id=u1')
    b = r.json()
    check('详情 200', r.status_code == 200, str(r.status_code))
    check('role=owner', b.get('role') == 'owner', str(b))
    check('成员 3 人', len(b.get('members') or []) == 3, str(b.get('members')))
    r = client.post(f'/projects/{pid}/comments?user_id=u3', json={"content": "viewer 想说话"})
    check('viewer 不能评论 403', r.status_code == 403, str(r.status_code))

    print('D. 共享条目')
    r = client.post(f'/projects/{pid}/items?user_id=u1', json={
        "type": "material", "ref_id": "m1", "title": "参考资料",
        "snapshot": {"title": "信号与系统第3讲"},
    })
    check('条目 200', r.status_code == 200, str(r.status_code))
    r = client.get(f'/projects/{pid}/items?user_id=u1')
    check('条目列表 1 个', len(r.json().get('items') or []) == 1, str(r.json()))

    print('E. 讨论与 AI 提炼')
    r = client.post(f'/projects/{pid}/comments?user_id=u1', json={"content": "选题定为信号处理"})
    check('u1 评论 200', r.status_code == 200, str(r.status_code))
    r = client.post(f'/projects/{pid}/comments?user_id=u2', json={"content": "我负责整理文献"})
    check('u2 评论 200', r.status_code == 200, str(r.status_code))
    r = client.get(f'/projects/{pid}/comments?user_id=u1')
    check('评论 2 条', len(r.json().get('items') or []) == 2, str(r.json()))
    r = client.post(f'/projects/{pid}/ai/summarize?user_id=u1')
    b = r.json()
    check('提炼 200', r.status_code == 200, str(r.status_code))
    check('摘要', b.get('summary') == '小组确定了选题与分工。', str(b))
    check('决策 1 条', len(b.get('decisions') or []) == 1, str(b))
    check('待办 1 条', len(b.get('todos') or []) == 1, str(b))
    check('来源评论数', b.get('source_comment_count') == 2, str(b))

    print('F. 任务看板')
    r = client.post(f'/projects/{pid}/tasks?user_id=u1', json={
        "title": "整理文献", "assignee": "u2", "due_at": "2026-12-12",
    })
    b = r.json()
    tid = (b.get("task") or {}).get("id")
    check('任务 200', r.status_code == 200, str(r.status_code))
    check('默认 todo', (b.get("task") or {}).get("status") == "todo", str(b))
    r = client.patch(f'/projects/{pid}/tasks/{tid}?user_id=u1', json={"status": "done"})
    check('改状态 200', r.status_code == 200, str(r.status_code))
    check('状态 done', (r.json().get("task") or {}).get("status") == "done", str(r.json()))
    r = client.get(f'/projects/{pid}/tasks?user_id=u1')
    check('任务列表 1 个', len(r.json().get('items') or []) == 1, str(r.json()))

    print('G. 成果版本与活动')
    r = client.post(f'/projects/{pid}/versions?user_id=u1', json={
        "title": "报告初稿", "content": "第一节 引言",
    })
    check('版本 200', r.status_code == 200, str(r.status_code))
    r = client.get(f'/projects/{pid}/versions?user_id=u1')
    check('版本列表 1 个', len(r.json().get('items') or []) == 1, str(r.json()))
    r = client.get(f'/projects/{pid}/activity?user_id=u1')
    check('活动 200', r.status_code == 200, str(r.status_code))
    check('活动有记录', len(r.json().get('items') or []) >= 1, str(r.json()))

    print('H. 缺表 503')
    state["missing"] = True
    r = client.get('/projects?user_id=u1')
    check('列表 503', r.status_code == 503, str(r.status_code))
    check('提示执行 SQL', 'projects.sql' in r.json().get('detail', ''), str(r.json()))

    print(f"\nPASS {len(PASS)} / {len(PASS) + len(FAIL)}")
    if FAIL:
        print('FAILED:', FAIL)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
