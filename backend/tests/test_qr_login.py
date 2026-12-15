# -*- coding: utf-8 -*-
"""扫码登录接口测试（2026-12-11）。

不连真库：用内存 store 替换 db 的 select/insert/update，
覆盖创建、轮询、手机扫码、确认、消费一次、过期与取消。
"""
from __future__ import annotations

import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers import auth

PASS = 0
FAIL = 0


def check(name, ok, detail=""):
    global PASS, FAIL
    if ok:
        PASS += 1
        print(f"  ✓ {name}")
    else:
        FAIL += 1
        print(f"  ✗ {name}  {detail}")


def _resp(status=200, data=None, text=""):
    if text:
        return httpx.Response(status, text=text)
    return httpx.Response(status, json=data if data is not None else [])


class Store:
    def __init__(self):
        self.rows = {"qr_login_sessions": [], "profiles": []}

    def find(self, table, eq=None):
        rows = list(self.rows.get(table, []))
        eq = eq or {}
        if eq:
            rows = [
                r for r in rows
                if all(str(r.get(k)) == str(v) for k, v in eq.items())
            ]
        return rows


STORE = Store()


async def fake_select(table, *, eq=None, select="*", order=None, limit=None,
                      offset=None, or_=None, in_=None, use_service_role=False):
    return _resp(200, STORE.find(table, eq=eq))


async def fake_insert(table, data, *, use_service_role=False):
    STORE.rows.setdefault(table, []).append(dict(data))
    return _resp(201, [data])


async def fake_update(table, *, eq, data, use_service_role=False):
    for row in STORE.find(table, eq=eq):
        row.update(data)
    return _resp(204, [])


auth.db.select = fake_select
auth.db.insert = fake_insert
auth.db.update = fake_update

USER = "11111111-1111-1111-1111-111111111111"


async def fake_consume(row_id):
    rows = STORE.find("qr_login_sessions", eq={"id": row_id})
    if not rows or rows[0].get("consumed_at"):
        return False
    rows[0]["consumed_at"] = "2026-12-11T12:00:00+00:00"
    return True


auth._qr_consume = fake_consume
STORE.rows["profiles"].append({
    "id": USER,
    "email": "qr@example.com",
    "nickname": "扫码同学",
    "user_account": "12345678",
    "avatar_url": "",
    "is_admin": False,
    "role": "user",
})

app = FastAPI()
app.include_router(auth.router)
app.dependency_overrides[auth.get_current_user] = lambda: USER
client = TestClient(app)


def _create(device="Windows 桌面版"):
    return client.post("/auth/qr-login/create", json={"device_name": device})


print("A. 创建二维码")
r = _create()
body = r.json()
check("创建 200", r.status_code == 200, str(r.status_code) + str(body))
qr_id = body.get("qr_id", "")
poll_token = body.get("poll_token", "")
check("返回 qr_id / poll_token", bool(qr_id) and bool(poll_token), str(body))
check("返回 PNG data URI", str(body.get("qr_image", "")).startswith("data:image/png;base64,"))
check("二维码 URL 带 token", qr_id in str(body.get("qr_url", "")), str(body.get("qr_url")))

print("B. 轮询与手机确认")
p = client.get(f"/auth/qr-login/{qr_id}", params={"poll_token": poll_token})
check("pending 200", p.status_code == 200 and p.json().get("status") == "pending", str(p.json()))
check("错误 poll_token 404",
      client.get(f"/auth/qr-login/{qr_id}", params={"poll_token": "x" * 30}).status_code == 404)
s = client.post(f"/auth/qr-login/{qr_id}/scan")
check("扫码 200 且状态 scanned", s.status_code == 200 and s.json().get("status") == "scanned",
      str(s.status_code) + str(s.json()))
p = client.get(f"/auth/qr-login/{qr_id}", params={"poll_token": poll_token})
check("桌面看到 scanned", p.json().get("status") == "scanned", str(p.json()))
a = client.post(f"/auth/qr-login/{qr_id}/approve")
check("确认 200", a.status_code == 200 and a.json().get("status") == "approved",
      str(a.status_code) + str(a.json()))
p = client.get(f"/auth/qr-login/{qr_id}", params={"poll_token": poll_token})
pb = p.json()
check("approved 返回 token 与用户", pb.get("status") == "approved"
      and bool(pb.get("access_token")) and pb.get("nickname") == "扫码同学", str(pb))
check("token 是自签 JWT", str(pb.get("access_token", "")).count(".") == 2, str(pb.get("access_token"))[:20])
p2 = client.get(f"/auth/qr-login/{qr_id}", params={"poll_token": poll_token})
check("只能消费一次", p2.json().get("status") == "consumed", str(p2.json()))

print("C. 取消与过期")
r = _create("网页版")
b = r.json()
qr2, poll2 = b["qr_id"], b["poll_token"]
check("取消 200", client.post(f"/auth/qr-login/{qr2}/reject").status_code == 200)
check("桌面看到 rejected",
      client.get(f"/auth/qr-login/{qr2}", params={"poll_token": poll2}).json().get("status") == "rejected")
r = _create("网页版")
b = r.json()
qr3, poll3 = b["qr_id"], b["poll_token"]
rows = STORE.find("qr_login_sessions", eq={"qr_id": qr3})
rows[0]["expires_at"] = "2020-01-01T00:00:00+00:00"
check("过期后轮询 expired",
      client.get(f"/auth/qr-login/{qr3}", params={"poll_token": poll3}).json().get("status") == "expired")
check("过期后扫码 410", client.post(f"/auth/qr-login/{qr3}/scan").status_code == 410)
check("过期后确认 410", client.post(f"/auth/qr-login/{qr3}/approve").status_code == 410)

print(f"\nPASS {PASS} / {PASS + FAIL}")
raise SystemExit(0 if FAIL == 0 else 1)
