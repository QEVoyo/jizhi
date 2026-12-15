# -*- coding: utf-8 -*-
"""小组项目 · 生产库冒烟（经 H3 桥）。

危险：会写项目/成员/评论/任务/版本测试数据到生产库；默认不运行。
运行前必须显式设置 JZ_SMOKE_ALLOW=1，并先启动
_devtools/supabase-h3-bridge/bridge.py，且已执行 projects.sql。
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
if os.environ.get("JZ_SMOKE_ALLOW") != "1":
    print("SKIP：未设置 JZ_SMOKE_ALLOW=1；生产库冒烟默认不运行")
    raise SystemExit(0)

import uuid

import httpx
from dotenv import load_dotenv

load_dotenv(".env")
os.environ["SUPABASE_URL"] = "http://127.0.0.1:8787"

from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers import projects

app = FastAPI()
app.include_router(projects.router)
app.dependency_overrides[projects.get_current_user] = lambda: "smoke-user"
projects.verify_user_match = lambda *_a, **_k: None

projects.call_llm = lambda *_a, **_k: (
    '{"summary":"小组确定了选题与分工。",'
    '"decisions":["选题定为信号处理"],'
    '"todos":[{"title":"整理文献","owner":"u2","due":"周五"}],'
    '"open_questions":["实验设备怎么借"]}'
)

uid1 = str(uuid.uuid4())
uid2 = str(uuid.uuid4())
client = TestClient(app)
project_id = None
ok = True


def check(name, cond, detail=""):
    global ok
    print(("  ✓ " if cond else "  ✗ ") + name + ((" — " + detail) if detail and not cond else ""))
    if not cond:
        ok = False


def rest(path, params):
    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_KEY")
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    return httpx.get(
        f"http://127.0.0.1:8787/rest/v1/{path}",
        params=params, headers=headers, timeout=30,
    )


try:
    print("A. 建项目 + owner")
    r = client.post(f"/projects?user_id={uid1}", json={
        "name": "SMOKE-信号处理课程项目", "course": "信号与系统",
        "goal": "完成课程报告",
    })
    b = r.json()
    project_id = (b.get("project") or {}).get("id")
    check("HTTP 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check("项目 id", bool(project_id), str(b))

    print("B. 成员 + 权限")
    r = client.post(f"/projects/{project_id}/members?user_id={uid1}",
                    json={"user_id": uid2, "role": "editor"})
    check("加成员 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    r = client.get(f"/projects/{project_id}?user_id={uid1}")
    b = r.json()
    check("详情 200", r.status_code == 200, str(r.status_code))
    check("role=owner", b.get("role") == "owner", str(b))
    check("成员 2 人", len(b.get("members") or []) == 2, str(b.get("members")))

    print("C. 讨论 + AI 提炼")
    r = client.post(f"/projects/{project_id}/comments?user_id={uid1}",
                    json={"content": "选题定为信号处理"})
    check("评论 200", r.status_code == 200, str(r.status_code))
    r = client.post(f"/projects/{project_id}/ai/summarize?user_id={uid1}")
    b = r.json()
    check("提炼 200", r.status_code == 200, str(r.status_code))
    check("摘要", b.get("summary") == "小组确定了选题与分工。", str(b))
    check("决策 1 条", len(b.get("decisions") or []) == 1, str(b))

    print("D. 任务 + 版本 + 活动")
    r = client.post(f"/projects/{project_id}/tasks?user_id={uid1}", json={
        "title": "整理文献", "assignee": uid2,
    })
    b = r.json()
    tid = (b.get("task") or {}).get("id")
    check("任务 200", r.status_code == 200, str(r.status_code))
    r = client.patch(f"/projects/{project_id}/tasks/{tid}?user_id={uid1}",
                     json={"status": "done"})
    check("任务完成 200", r.status_code == 200, str(r.status_code))
    r = client.post(f"/projects/{project_id}/versions?user_id={uid1}", json={
        "title": "报告初稿", "content": "第一节 引言",
    })
    check("版本 200", r.status_code == 200, str(r.status_code))
    r = client.get(f"/projects/{project_id}/activity?user_id={uid1}")
    check("活动有记录", len(r.json().get("items") or []) >= 1, str(r.json()))

    print("E. 清理")
    pid = project_id
    r = client.delete(f"/projects/{pid}?user_id={uid1}")
    check("删项目 200", r.status_code == 200, str(r.status_code))
    project_id = None

    for table, col in [
        ("projects", "id"),
        ("project_members", "project_id"),
        ("project_items", "project_id"),
        ("project_comments", "project_id"),
        ("project_tasks", "project_id"),
        ("project_versions", "project_id"),
        ("project_activity", "project_id"),
    ]:
        rr = rest(table, {col: f"eq.{pid}", "select": "id", "limit": "1"})
        check(f"复查 {table} 0 行", rr.status_code == 200 and rr.json() == [],
              str(rr.status_code) + " " + rr.text[:200])
finally:
    if project_id:
        try:
            client.delete(f"/projects/{project_id}?user_id={uid1}")
            print("  (cleanup) 已补删项目")
        except Exception as e:
            print("  (cleanup) 补删失败:", e)

print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
