# -*- coding: utf-8 -*-
"""课程资料库 · 生产库冒烟（经 H3 桥）。

危险：会写课程/资料测试数据到生产库；默认不运行。
运行前必须显式设置 JZ_SMOKE_ALLOW=1，并先启动
_devtools/supabase-h3-bridge/bridge.py。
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

from routers import materials

app = FastAPI()
app.include_router(materials.router)
app.dependency_overrides[materials.get_current_user] = lambda: "smoke-user"
materials.verify_user_match = lambda *_a, **_k: None

# 不调真实模型：只验证上传/去重/版本/搜索/关联链路。
materials.call_llm = lambda *_a, **_k: (
    '{"title":"SMOKE-信号与系统第3讲","summary":"讲傅里叶变换与采样定理。",'
    '"tags":["傅里叶","采样"],'
    '"knowledge_points":[{"name":"傅里叶变换","category":"信号"}]}'
)

uid = str(uuid.uuid4())
client = TestClient(app)
course_id = None
material_id = None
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
    print("A. 建课程")
    r = client.post(f"/materials/courses?user_id={uid}", json={
        "name": "SMOKE-信号与系统", "term": "2026 秋", "teacher": "冒烟老师",
    })
    b = r.json()
    course_id = (b.get("course") or {}).get("id")
    check("HTTP 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check("课程 id", bool(course_id), str(b))

    print("B. 上传资料")
    text = "傅里叶变换把时域信号拆成频域。采样定理决定离散化。".encode("utf-8")
    r = client.post(
        f"/materials/upload?user_id={uid}&course_id={course_id}",
        files={"file": ("smoke-lecture.md", text, "text/markdown")},
    )
    b = r.json()
    material_id = (b.get("material") or {}).get("id")
    check("HTTP 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check("资料 id", bool(material_id), str(b))
    check("标题来自 AI", (b.get("material") or {}).get("title") == "SMOKE-信号与系统第3讲", str(b))
    check("version=1", (b.get("material") or {}).get("version") == 1, str(b))

    print("C. 同 hash 去重")
    r = client.post(
        f"/materials/upload?user_id={uid}&course_id={course_id}",
        files={"file": ("smoke-lecture.md", text, "text/markdown")},
    )
    b = r.json()
    check("HTTP 200", r.status_code == 200, str(r.status_code))
    check("duplicate=true", b.get("duplicate") is True, str(b))

    print("D. 同名新内容 → 版本")
    text2 = "傅里叶变换把时域信号拆成频域。采样定理与频谱泄漏。".encode("utf-8")
    r = client.post(
        f"/materials/upload?user_id={uid}&course_id={course_id}",
        files={"file": ("smoke-lecture.md", text2, "text/markdown")},
    )
    b = r.json()
    check("HTTP 200", r.status_code == 200, str(r.status_code) + " " + r.text[:200])
    check("versioned=true", b.get("versioned") is True, str(b))
    check("version=2", (b.get("material") or {}).get("version") == 2, str(b))

    print("E. 搜索 / 详情 / 版本 / 关联")
    r = client.get(f"/materials?user_id={uid}&q=傅里叶")
    check("搜索命中", (r.json().get("total") or 0) == 1, str(r.json()))
    r = client.get(f"/materials/{material_id}?user_id={uid}")
    b = r.json()
    check("详情 200", r.status_code == 200, str(r.status_code))
    check("详情带版本", len(b.get("versions") or []) >= 1, str(b))
    r = client.get(f"/materials/{material_id}/versions?user_id={uid}")
    check("版本列表 200", r.status_code == 200, str(r.status_code))
    check("至少 1 个旧版本", len(r.json().get("items") or []) >= 1, str(r.json()))
    r = client.post(f"/materials/{material_id}/links?user_id={uid}", json={
        "target_type": "class_session", "target_id": "smoke-session", "confidence": 0.9,
    })
    check("关联 200", r.status_code == 200, str(r.status_code))

    print("F. 清理")
    r = client.delete(f"/materials/{material_id}?user_id={uid}")
    check("删资料 200", r.status_code == 200, str(r.status_code))
    material_id = None
    r = client.delete(f"/materials/courses/{course_id}?user_id={uid}")
    check("删课程 200", r.status_code == 200, str(r.status_code))
    course_id = None

    for table, params in [
        ("courses", {"user_id": f"eq.{uid}", "select": "id", "limit": "1"}),
        ("materials", {"user_id": f"eq.{uid}", "select": "id", "limit": "1"}),
        ("material_versions", {"user_id": f"eq.{uid}", "select": "id", "limit": "1"}),
        ("material_links", {"user_id": f"eq.{uid}", "select": "id", "limit": "1"}),
    ]:
        rr = rest(table, params)
        check(f"复查 {table} 0 行", rr.status_code == 200 and rr.json() == [],
              str(rr.status_code) + " " + rr.text[:200])
finally:
    if material_id:
        try:
            client.delete(f"/materials/{material_id}?user_id={uid}")
            print("  (cleanup) 已补删资料")
        except Exception as e:
            print("  (cleanup) 补删资料失败:", e)
    if course_id:
        try:
            client.delete(f"/materials/courses/{course_id}?user_id={uid}")
            print("  (cleanup) 已补删课程")
        except Exception as e:
            print("  (cleanup) 补删课程失败:", e)

print("PASS" if ok else "FAIL")
raise SystemExit(0 if ok else 1)
