"""
全局限流中间件 · 回归测试（2026-10-15）

中间件是唯一一个能在这几件事上出错的地方，每一条都值钱：

  [A] 拦得住 / 放得过 —— 最基本的
  [B] ★ 未验签的 token 不能拿到 user 档
      这是本文件最要紧的一组。如果中间件「解出 sub 就用」，
      攻击者随便签个 token 把 sub 填成受害者的 id，疯狂请求，
      **受害者的额度会被烧光，而攻击者自己不承担任何代价**。
      比不限流更糟：它把限流变成了打人的工具。
  [C] ★ 429 必须带 CORS 头
      中间件注册顺序写反的话，429 在 CORS 外面发出，浏览器只会报一个
      语焉不详的 CORS 错误 —— 用户和排查的人都看不出是限流。
      这一组**实测**验证顺序，而不是靠读 Starlette 源码推断。
  [D] 事件采样：被刷时不能让自己的取证能力被打掉
  [E] skip 路径（/health 等）不限

跑：python tests/test_security_middleware.py
"""
import asyncio
import json
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

import jwt as pyjwt
from config import settings
from utils import security_middleware as sm
from utils.rate_limit import limiter

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


# ── 假下游 app：收到请求就回 200，正文固定 ──
async def ok_app(scope, receive, send):
    body = b'{"ok":true}'
    await send({"type": "http.response.start", "status": 200,
                "headers": [(b"content-type", b"application/json"),
                            (b"content-length", str(len(body)).encode())]})
    await send({"type": "http.response.body", "body": body})


def make_scope(path, method="GET", headers=None, peer="127.0.0.1"):
    return {
        "type": "http", "http_version": "1.1", "method": method, "path": path,
        "raw_path": path.encode(), "query_string": b"", "scheme": "http",
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": (peer, 51234) if peer else None,
        "server": ("testserver", 80),
    }


async def call_mw(scope):
    mw = sm.SecurityMiddleware(ok_app)
    sent = []

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(msg):
        sent.append(msg)

    await mw(scope, receive, send)
    start = next((m for m in sent if m["type"] == "http.response.start"), None)
    body = next((m for m in sent if m["type"] == "http.response.body"), None)
    return start, body


def headers_of(start_msg):
    return {k.decode().lower(): v.decode() for k, v in start_msg.get("headers", [])}


# 测试规则。⚠️ 两个维度必须用**两条不同的规则**分开测：
#   _check() 是「user 档过了还要再过 IP 档」（两道都查），
#   如果一条规则里两个值都很小，先咬的永远是小的那个，另一个根本测不到。
#   （第一版就是这么写错的：ip=2 / user=3，结果全程只看得到 IP 档。）
TEST_IP = sm.Rule("/t-ip", ip_limit=2, user_limit=1000, window=60, label="测试IP档")
TEST_USER = sm.Rule("/t-user", ip_limit=1000, user_limit=3, window=60, label="测试用户档")


async def main():
    orig_rules = sm._RULES
    sm._RULES = (TEST_IP, TEST_USER) + orig_rules
    limiter.reset()
    sm._dedup.clear()

    print("\n[A] IP 档：放行与拦截")
    # 必须带 X-Real-IP —— 对端是回环却拿不到客户端地址时，
    # 中间件按设计**跳过 IP 档**（见 client_ip.py：绝不把取不到 IP 的请求并成一个桶）。
    # 不带这个头的话本组测的是"跳过"而不是"拦截"。
    iph = {"X-Real-IP": "203.0.113.7"}
    start, _ = await call_mw(make_scope("/t-ip", headers=iph))
    check("第 1 次放行", start["status"] == 200, f"实际={start['status']}")

    start, _ = await call_mw(make_scope("/t-ip", headers=iph))
    check("第 2 次放行（IP 档 = 2）", start["status"] == 200, f"实际={start['status']}")

    start, body = await call_mw(make_scope("/t-ip", headers=iph))
    check("第 3 次被拦", start["status"] == 429, f"实际={start['status']}")
    hdrs = headers_of(start)
    check("带 Retry-After", "retry-after" in hdrs, f"实际头={hdrs}")
    check("Retry-After 是正整数", hdrs.get("retry-after", "").isdigit()
          and int(hdrs["retry-after"]) >= 1, f"实际={hdrs.get('retry-after')}")
    try:
        payload = json.loads(body["body"])
        check("响应体有 detail", "detail" in payload, f"实际={payload}")
        check("响应体说明命中了哪档", payload.get("scope") == "测试IP档", f"实际={payload}")
    except Exception as e:
        check("响应体是合法 JSON", False, f"{type(e).__name__}: {e}")

    print("\n[A2] 拿不到可信 IP 时跳过 IP 档，而不是聚成一个桶")
    limiter.reset()
    # 不带 X-Real-IP：对端回环 → get_client_ip 返回 None → IP 档应当被跳过
    statuses = []
    for _ in range(6):
        start, _ = await call_mw(make_scope("/t-ip"))
        statuses.append(start["status"])
    check("6 次全放行（没有退化成全局单桶）", statuses == [200] * 6, f"实际={statuses}")

    print("\n[B] ★ 未验签的 token 不能拿到 user 档")
    limiter.reset()
    sm._dedup.clear()

    # 攻击者拿一个别的密钥签的 token，sub 填成受害者。
    # 走 /t-user（user 档 = 3）：**如果中间件「解出 sub 就用」，
    # 第 4 次就会被拦**（受害者的桶被填满了）。
    forged = pyjwt.encode({"sub": "victim-user-id"}, "attacker-guessed-secret",
                          algorithm="HS256")
    hdr_forged = {"Authorization": f"Bearer {forged}", "X-Real-IP": "203.0.113.7"}
    statuses = []
    for _ in range(5):
        start, _ = await call_mw(make_scope("/t-user", headers=hdr_forged))
        statuses.append(start["status"])
    check("★ 伪造 token 全程不受 user 档限制（被当匿名）",
          statuses == [200] * 5, f"实际={statuses}")

    # 反证：受害者的额度一个都没被消耗
    limiter.reset()
    real = pyjwt.encode({"sub": "victim-user-id"}, settings.JWT_SECRET,
                        algorithm=settings.JWT_ALGORITHM)
    hdr_real = {"Authorization": f"Bearer {real}", "X-Real-IP": "198.51.100.1"}
    statuses = []
    for _ in range(4):
        start, _ = await call_mw(make_scope("/t-user", headers=hdr_real))
        statuses.append(start["status"])
    check("★ 真 token 走 user 档（前 3 次放行）",
          statuses[:3] == [200, 200, 200], f"实际={statuses}")
    check("★ 第 4 次被 user 档拦下", statuses[3] == 429, f"实际={statuses}")

    # 灵敏度：证明上面那条不是因为"压根没读 token"
    limiter.reset()
    limiter.hit("mw:u:victim-user-id:测试用户档", 3, 60)
    limiter.hit("mw:u:victim-user-id:测试用户档", 3, 60)
    limiter.hit("mw:u:victim-user-id:测试用户档", 3, 60)
    start, _ = await call_mw(make_scope("/t-user", headers=hdr_real))
    check("（灵敏度）user 桶占满后确实拦得住", start["status"] == 429,
          f"实际={start['status']} —— 说明前面的 200 不是没读 token")
    # 同一时刻伪造 token 仍然不受影响 —— 两相对照才说明"认的是签名不是 sub"
    start, _ = await call_mw(make_scope("/t-user", headers=hdr_forged))
    check("（对照）同一时刻伪造 token 仍然放行", start["status"] == 200,
          f"实际={start['status']} —— 若也是 429 说明它真的在读受害者的桶")

    print("\n[B2] 令牌无效/缺失时一律退回 IP 档，不崩")
    limiter.reset()
    for label, h in [("无 Authorization 头", {}),
                     ("Bearer 后为空", {"Authorization": "Bearer "}),
                     ("不是 JWT 的乱串", {"Authorization": "Bearer not-a-jwt"}),
                     ("Basic 认证", {"Authorization": "Basic abc"})]:
        start, _ = await call_mw(make_scope("/t-user", headers={**h, "X-Real-IP": "192.0.2.9"}))
        check(f"{label} → 正常处理", start["status"] == 200, f"实际={start['status']}")
        limiter.reset()

    print("\n[C] ★ 429 必须带 CORS 头（实测注册顺序）")
    import httpx
    from fastapi import FastAPI
    from fastapi.middleware.cors import CORSMiddleware

    for order, label in [("security_first", "Security 先注册（正确）"),
                         ("cors_first", "CORS 先注册（错误）")]:
        tapp = FastAPI()
        if order == "security_first":
            tapp.add_middleware(sm.SecurityMiddleware)
            tapp.add_middleware(CORSMiddleware, allow_origins=["https://jizhi-learn.com"],
                                allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
        else:
            tapp.add_middleware(CORSMiddleware, allow_origins=["https://jizhi-learn.com"],
                                allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
            tapp.add_middleware(sm.SecurityMiddleware)

        @tapp.get("/t-ip")
        async def _t():
            return {"ok": True}

        limiter.reset()
        transport = httpx.ASGITransport(app=tapp, client=("127.0.0.1", 9999))
        async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
            for _ in range(3):
                r = await c.get("/t-ip", headers={"Origin": "https://jizhi-learn.com",
                                                   "X-Real-IP": "203.0.113.5"})
        has_cors = "access-control-allow-origin" in {k.lower() for k in r.headers}
        if order == "security_first":
            check("★ Security 先注册时，429 带 CORS 头", r.status_code == 429 and has_cors,
                  f"status={r.status_code} cors={has_cors}")
        else:
            check("（对照）反过来注册就没 CORS 头 —— 证明顺序真的重要",
                  r.status_code == 429 and not has_cors,
                  f"status={r.status_code} cors={has_cors} —— 若这里也是 True，说明本组测不出顺序问题")

    print("\n[D] 事件采样：被刷时不让自己的取证能力被打掉")
    limiter.reset()
    sm._dedup.clear()
    emitted = []

    async def fake_record(event_type, **kw):
        emitted.append(kw.get("detail", {}))

    orig_record = sm.record_event
    sm.record_event = fake_record
    try:
        for _ in range(10):
            await call_mw(make_scope("/t-ip", headers={"X-Real-IP": "203.0.113.99"}))
        # 前 2 次放行，后 8 次被拦 —— 8 次里只该记 1 条
        check("10 次请求只产出 1 条事件", len(emitted) == 1,
              f"实际={len(emitted)} 条（全记的话队列会被刷爆）")
        check("事件里带规则名", emitted and emitted[0].get("rule") == "测试IP档",
              f"实际={emitted}")
        check("事件里标了维度是 ip", emitted and emitted[0].get("dimension") == "ip",
              f"实际={emitted}")
    finally:
        sm.record_event = orig_record

    print("\n[E] skip 路径不限流")
    limiter.reset()
    for p in ("/health", "/openapi.json", "/docs"):
        ok = True
        for _ in range(10):
            start, _ = await call_mw(make_scope(p))
            if start["status"] != 200:
                ok = False
                break
        check(f"{p} 连打 10 次都放行", ok)

    print("\n[F] WebSocket / lifespan 直接穿过去，不碰")
    ws_scope = {"type": "websocket", "path": "/t-ip"}
    reached = []

    async def ws_app(scope, receive, send):
        reached.append(scope["type"])

    await sm.SecurityMiddleware(ws_app)(ws_scope, None, None)
    check("websocket 请求透传", reached == ["websocket"], f"实际={reached}")

    sm._RULES = orig_rules
    limiter.reset()

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    asyncio.run(main())
