# -*- coding: utf-8 -*-
"""随堂记录 v2 · 生产库冒烟（经 H3 桥）。

危险：会写一条测试会话到生产库；默认不运行。
运行前必须显式设置 JZ_SMOKE_ALLOW=1，并先启动
_devtools/supabase-h3-bridge/bridge.py。
"""
import os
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

from routers import classroom

app = FastAPI()
app.include_router(classroom.router)
app.dependency_overrides[classroom.get_current_user] = lambda: "smoke-user"
classroom.verify_user_match = lambda *_a, **_k: None

# 不调真实模型：reanalyze 只验证“读库 + 修正内容 + 返回 analysis”。
classroom.call_llm = lambda *_a, **_k: (
    '{"summary":"冒烟总结","outline":["冒烟"],'
    '"slides":[{"index":1,"title":"冒烟页","summary":"冒烟",'
    '"points":[{"text":"傅里叶变换","segments":[0]}],'
    '"terms":[],"questions":[]}],'
    '"knowledge_points":[{"name":"傅里叶变换"}]}'
)
classroom.call_llm_vision = lambda *_a, **_k: (
    '{"title":"","text":"","formulas":[],"diagram":""}'
)

uid = str(uuid.uuid4())
client = TestClient(app)
created_id = None
ok = True


def check(name, cond, detail=""):
    global ok
    print(("  ✓ " if cond else "  ✗ ") + name + ((" — " + detail) if detail and not cond else ""))
    if not cond:
        ok = False


try:
    print("A. draft")
    r = client.post(f"/classroom/sessions/draft?user_id={uid}", json={
        "title": "SMOKE-随堂记录-v2",
        "duration_ms": 3000,
        "course_name": "冒烟课程",
        "source": "smoke",
        "transcript": [
            {"start_ms": 0, "end_ms": 1000, "text": "福利叶变换"},
            {"start_ms": 1000, "end_ms": 3000, "text": "频域"},
        ],
        "terms": [{"term": "傅里叶变换"}],
    })
    b = r.json()
    created_id = (b.get("session") or {}).get("id")
    check("HTTP 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check("返回 id", bool(created_id), str(b))
    check("version=1", (b.get("session") or {}).get("version") == 1, str(b))
    check("status=draft", (b.get("session") or {}).get("status") == "draft", str(b))

    print("B. patch")
    r2 = client.patch(f"/classroom/sessions/{created_id}?user_id={uid}", json={
        "base_version": 1,
        "title": "SMOKE-修正后",
        "transcript": [
            {"start_ms": 0, "end_ms": 1000, "text": "傅里叶变换"},
            {"start_ms": 1000, "end_ms": 3000, "text": "频域"},
        ],
        "notes": {"summary": "修正后的总结"},
        "terms": [{"term": "傅里叶变换"}],
    })
    b2 = r2.json()
    check("HTTP 200", r2.status_code == 200, str(r2.status_code) + " " + r2.text[:200])
    check("version=2", (b2.get("session") or {}).get("version") == 2, str(b2))
    check("标题已改", (b2.get("session") or {}).get("title") == "SMOKE-修正后", str(b2))

    print("C. 409")
    r3 = client.patch(f"/classroom/sessions/{created_id}?user_id={uid}", json={
        "base_version": 1, "title": "SMOKE-旧版本",
    })
    check("HTTP 409", r3.status_code == 409, str(r3.status_code) + " " + r3.text[:200])

    print("D. versions")
    r4 = client.get(f"/classroom/sessions/{created_id}/versions?user_id={uid}")
    items = r4.json().get("items") or []
    check("HTTP 200", r4.status_code == 200, str(r4.status_code) + " " + r4.text[:200])
    check("至少 1 个快照", len(items) >= 1, str(r4.json()))
    check("快照 version=1", any(i.get("version") == 1 for i in items), str(items))

    print("E. reanalyze")
    r5 = client.post(f"/classroom/sessions/{created_id}/reanalyze?user_id={uid}", json={
        "transcript": [
            {"start_ms": 0, "end_ms": 1000, "text": "傅里叶变换"},
            {"start_ms": 1000, "end_ms": 3000, "text": "频域"},
        ],
        "terms": [{"term": "傅里叶变换"}],
    })
    b5 = r5.json()
    check("HTTP 200", r5.status_code == 200, str(r5.status_code) + " " + r5.text[:200])
    check("返回 analysis", (b5.get("analysis") or {}).get("summary") == "冒烟总结", str(b5))

    print("F. delete + 复查")
    r6 = client.delete(f"/classroom/sessions/{created_id}?user_id={uid}")
    check("删除 HTTP 200", r6.status_code == 200, str(r6.status_code) + " " + r6.text[:200])
    created_id = None

    key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get("SUPABASE_KEY")
    headers = {"apikey": key, "Authorization": f"Bearer {key}"}
    rr = httpx.get(
        "http://127.0.0.1:8787/rest/v1/class_sessions",
        params={"user_id": f"eq.{uid}", "select": "id", "limit": "1"},
        headers=headers, timeout=30,
    )
    check("复查 0 行", rr.status_code == 200 and rr.json() == [], str(rr.status_code) + " " + rr.text[:200])
finally:
    if created_id:
        try:
            client.delete(f"/classroom/sessions/{created_id}?user_id={uid}")
            print("  (cleanup) 已补删测试行")
        except Exception as e:
            print("  (cleanup) 补删失败:", e)

print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
