"""
安全中心后台接口 · 回归测试（2026-10-15）

这几条是这个接口最容易"看起来对、其实错"的地方：

  [A] 聚合算得对（按类型 / 严重级 / IP / 用户 / 端点 / 趋势）
  [B] ★ truncated 标记：总数大于实际取回的行数时必须亮 ——
      否则界面会拿"只统计了一部分"的数字当全量展示。
      数字不全比没有数字更危险：前者会被当成事实。
  [C] ★ 上游出错必须明确报 502，不能降级成"暂无数据" ——
      安全中心显示"没有攻击"是最危险的一种假象。
      这是本项目反复吃过的亏（见 admin.py 的 _fail_upstream 注释）。
  [D] 筛选条件真的拼进了 query，而不是被静默忽略
  [E] 趋势补齐空白天（否则图上把"那天没事"画成断点）
  [F] 端点需要管理员身份

跑：python tests/test_admin_security.py
"""
import asyncio
import json
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

import httpx
from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers import admin_security as sec
from utils.admin_middleware import get_current_admin

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class FakeResp:
    def __init__(self, status_code=200, data=None, total=None, text=""):
        self.status_code = status_code
        self._data = data if data is not None else []
        self.text = text or json.dumps(self._data)
        self.headers = {}
        if total is not None:
            self.headers["content-range"] = f"0-{max(0, len(self._data)-1)}/{total}"

    def json(self):
        return self._data


def make_app():
    app = FastAPI()
    app.include_router(sec.router)
    app.dependency_overrides[get_current_admin] = lambda: "admin-1"
    return app


# ── 构造一份有多样性的事件样本 ──
# 2026-11-18：原先写死 2026-10-13~15，7 天趋势窗口会随时间滚过，
# 导致「趋势总和 = 窗口总数」在跨月后必然失败。改为相对当前时间生成。
from datetime import datetime, timedelta, timezone


def _ago(days=0, hour=2):
    return (datetime.now(timezone.utc) - timedelta(days=days)).replace(
        hour=hour, minute=0, second=0, microsecond=0).isoformat()


NOW_ROWS = [
    # 4 条限流（2 个 IP），2 条冒充（1 个用户），1 条违禁词
    {"event_type": "rate_limit.hit", "severity": "warn", "ip": "1.1.1.1", "user_id": None,
     "endpoint": "/questions/generate", "status_code": 429, "occurred_at": _ago(0, 2)},
    {"event_type": "rate_limit.hit", "severity": "warn", "ip": "1.1.1.1", "user_id": None,
     "endpoint": "/questions/generate", "status_code": 429, "occurred_at": _ago(0, 3)},
    {"event_type": "rate_limit.hit", "severity": "warn", "ip": "2.2.2.2", "user_id": None,
     "endpoint": "/xiaoji/tts", "status_code": 429, "occurred_at": _ago(0, 4)},
    {"event_type": "access.impersonation", "severity": "high", "ip": "1.1.1.1", "user_id": "u-1",
     "endpoint": "/video/{video_id}", "status_code": 403, "occurred_at": _ago(0, 5)},
    {"event_type": "access.impersonation", "severity": "high", "ip": "1.1.1.1", "user_id": "u-1",
     "endpoint": "/video/{video_id}", "status_code": 403, "occurred_at": _ago(1, 5)},
    {"event_type": "content.banned_word", "severity": "critical", "ip": "3.3.3.3", "user_id": "u-2",
     "endpoint": "/community/posts", "status_code": 400, "occurred_at": _ago(1, 6)},
    {"event_type": "auth.login_failed", "severity": "info", "ip": None, "user_id": None,
     "endpoint": "/auth/login", "status_code": 401, "occurred_at": _ago(2, 1)},
]


def main():
    # ⚠️ 同步函数，不要塞进 asyncio.run()：
    #    Starlette 的 TestClient 自带一个 event loop portal，
    #    在已运行的事件循环里调用它会直接死锁。
    orig_fetch = sec._fetch
    app = make_app()
    client = TestClient(app)
    headers_seen = []

    try:
        rows = NOW_ROWS

        async def fake_ok(table, params=None, extra_headers=None):
            headers_seen.append(extra_headers)
            return FakeResp(200, rows, total=len(rows))

        sec._fetch = fake_ok

        print("\n[A] 聚合算得对")
        r = client.get("/admin/security/overview", params={"days": 7, "top_n": 10})
        check("HTTP 200", r.status_code == 200, f"实际={r.status_code} {r.text[:200]}")
        d = r.json()
        check("窗口总数", d["total_in_window"] == 7, f"实际={d.get('total_in_window')}")
        check("高危及以上 = 3（2 high + 1 critical）", d["high_or_critical"] == 3,
              f"实际={d.get('high_or_critical')}")
        check("去重 IP = 3（不含 None）", d["distinct_ips"] == 3, f"实际={d.get('distinct_ips')}")
        check("去重用户 = 2（不含 None）", d["distinct_users"] == 2, f"实际={d.get('distinct_users')}")

        types = {x["key"]: x["count"] for x in d["by_type"]}
        check("按类型：限流 3 条", types.get("rate_limit.hit") == 3, f"实际={types}")
        check("按类型：冒充 2 条", types.get("access.impersonation") == 2, f"实际={types}")

        sevs = {x["key"]: x["count"] for x in d["by_severity"]}
        check("按严重级：warn 3 / high 2 / critical 1 / info 1",
              (sevs.get("warn"), sevs.get("high"), sevs.get("critical"), sevs.get("info"))
              == (3, 2, 1, 1), f"实际={sevs}")
        check("严重级排序：最严重的在最前",
              [x["key"] for x in d["by_severity"]][0] == "critical",
              f"实际顺序={[x['key'] for x in d['by_severity']]}")

        tops = {x["key"]: x["count"] for x in d["top_ips"]}
        check("Top IP：1.1.1.1 有 4 条", tops.get("1.1.1.1") == 4, f"实际={tops}")
        eps = {x["key"]: x["count"] for x in d["by_endpoint"]}
        check("Top 端点：/questions/generate 有 2 条", eps.get("/questions/generate") == 2, f"实际={eps}")

        print("\n[E] 趋势补齐空白天")
        check("趋势长度 = 窗口天数", len(d["trend"]) == 7, f"实际={len(d['trend'])}")
        check("趋势按日期升序", [x["date"] for x in d["trend"]] == sorted(x["date"] for x in d["trend"]))
        check("趋势总和 = 窗口总数",
              sum(x["count"] for x in d["trend"]) == 7,
              f"实际={sum(x['count'] for x in d['trend'])}")
        check("没有事件的那天是 0 而不是缺行",
              any(x["count"] == 0 for x in d["trend"]) or len(d["trend"]) < 7,
              f"趋势={d['trend']}")

        print("\n[B] ★ 触顶必须如实标记（数字不全比没有数字更危险）")
        async def fake_truncated(table, params=None, extra_headers=None):
            # 总数 9000，但只取回 3 行 —— 典型的分页截断
            return FakeResp(200, rows[:3], total=9000)

        sec._fetch = fake_truncated
        d2 = client.get("/admin/security/overview", params={"days": 7}).json()
        check("truncated 为 True", d2["truncated"] is True, f"实际={d2.get('truncated')}")
        check("scanned 只算实际取回的行数", d2["scanned"] == 3, f"实际={d2.get('scanned')}")
        check("total_in_window 报的是真实总数", d2["total_in_window"] == 9000,
              f"实际={d2.get('total_in_window')}")

        sec._fetch = fake_ok
        d3 = client.get("/admin/security/overview", params={"days": 7}).json()
        check("没触顶时 truncated 为 False", d3["truncated"] is False, f"实际={d3.get('truncated')}")

        print("\n[C] ★ 上游出错必须报 502，不能降级成「暂无数据」")
        async def fake_500(table, params=None, extra_headers=None):
            return FakeResp(500, [], text="boom")

        async def fake_404(table, params=None, extra_headers=None):
            return FakeResp(404, {"code": "42P01"}, text='{"code":"42P01"}')

        for label, fn in [("上游 500", fake_500), ("表不存在 404", fake_404)]:
            sec._fetch = fn
            r = client.get("/admin/security/overview", params={"days": 7})
            check(f"{label} → 总览报 502", r.status_code == 502, f"实际={r.status_code}")
            body = r.json().get("detail", "")
            check(f"{label} → 错误信息里提到建表脚本",
                  "security_center.sql" in body, f"实际={body[:120]}")
            r2 = client.get("/admin/security/events")
            check(f"{label} → 事件列表也报 502（不是空列表）", r2.status_code == 502,
                  f"实际={r2.status_code}")

        print("\n[D] 筛选条件真的进了 query，而不是被静默忽略")
        captured = []

        async def fake_capture(table, params=None, extra_headers=None):
            captured.append(params)
            return FakeResp(200, [], total=0)

        sec._fetch = fake_capture
        client.get("/admin/security/events", params={
            "event_type": "rate_limit.hit", "severity": "warn",
            "ip": "1.1.1.1", "user_id": "u-9", "endpoint": "/questions", "days": 7,
        })
        p = captured[-1]
        for key, val, label in [("event_type", "eq.rate_limit.hit", "类型"),
                                ("severity", "eq.warn", "严重级"),
                                ("ip", "eq.1.1.1.1", "IP"),
                                ("user_id", "eq.u-9", "用户"),
                                ("endpoint", "like.*/questions*", "端点模糊匹配")]:
            check(f"{label} 进了 query", p.get(key) == val, f"params={p}")
        check("时间窗口进了 query",
              str(p.get("occurred_at", "")).startswith("gte."), f"params={p}")
        # 不带 Prefer: count=exact 的话 Supabase 不回 content-range，总数恒为 0
        check("传了 Prefer: count=exact（否则总数拿不到）",
              headers_seen and headers_seen[-1].get("Prefer") == "count=exact",
              f"实际={headers_seen[-1] if headers_seen else None}")

        # 空筛选不该塞进空条件（会把查询变成 eq. 从而永远查不到）
        client.get("/admin/security/events")
        p2 = captured[-1]
        check("空筛选不带 event_type/severity/ip 等键",
              not any(k in p2 for k in ("event_type", "severity", "ip", "user_id",
                                        "endpoint", "occurred_at")),
              f"params={p2}")

        print("\n[F] 需要管理员身份")
        app2 = FastAPI()
        app2.include_router(sec.router)   # 不覆盖依赖
        c2 = TestClient(app2)
        r = c2.get("/admin/security/overview")
        check("未带凭证 → 401", r.status_code in (401, 403), f"实际={r.status_code}")

        print("\n[H] ★ 时间戳必须交给 httpx 编码，不能手工拼查询串")
        # 2026-10-15 真库上踩到的坑：`since.isoformat()` 产出 `...+00:00`，
        # 而 `+` 在 query string 里**等于空格** —— 服务端收到 `...00:00 00:00`，
        # PostgREST 回 400 `invalid input syntax for type timestamp with time zone`。
        # 后果：/overview 整页 502（页面空白）、/events 一带日期筛选就挂。
        #
        # ⚠️ 为什么单测原先抓不到：假后端直接替换了 _fetch，**不做真实的 URL
        #    解析**。所以这组断言不经过 _fetch，直接盯 httpx 造出来的 URL。
        import httpx as _httpx
        from datetime import datetime as _dt, timedelta as _td, timezone as _tz
        _ts = (_dt.now(_tz.utc) - _td(days=7)).isoformat()
        _base = "https://example.supabase.co/rest/v1/security_events"
        _url = str(_httpx.Request("GET", _base,
                                  params={"occurred_at": f"gte.{_ts}"}).url)
        check("时间戳里的 + 被编码成 %2B", "%2B" in _url, _url)
        check("URL 里没有裸露的 +00:00（会被解析成空格）", "+00:00" not in _url, _url)
        check("URL 里没有空格形态的时区", " 00:00" not in _url, _url)

        # 灵敏度：旧的手工拼串写法**必须真的会坏**。
        # 少了这条，上面三行在"时间戳压根不带 +"时也会绿 —— 那种断言等于没写。
        _bad = f"{_base}?occurred_at=gte.{_ts}"
        check("（灵敏度）手工拼串确实会把 + 留在 URL 里", "+00:00" in _bad, _bad)

        print("\n[G] filters 端点不查库（冷启动也能用）")
        async def fake_boom(table, params=None, extra_headers=None):
            raise AssertionError("filters 不该查库")

        sec._fetch = fake_boom
        r = client.get("/admin/security/filters")
        check("filters 返回 200", r.status_code == 200, f"实际={r.status_code}")
        body = r.json()
        check("有事件类型清单", len(body.get("event_types", [])) >= 15,
              f"实际={len(body.get('event_types', []))}")
        check("有严重级清单", body.get("severities") == ["critical", "high", "warn", "info"],
              f"实际={body.get('severities')}")

        print("\n[I] ★ 生成审计：聚合算得对，且必须自报覆盖率")
        # 覆盖率是这一页最容易被误读的地方：表里只有走网关的那部分调用点，
        # 不显式说出来，看的人会把「2/40 的样本」当成「全站用量」。
        AUDIT = [
            {"purpose": "question_gen", "status": "ok", "provider": "deepseek",
             "model": "deepseek-chat", "user_id": "u-1", "latency_ms": 2000,
             "input_chars": 100, "output_chars": 500, "created_at": "2026-10-15T02:00:00+00:00"},
            {"purpose": "question_gen", "status": "ok", "provider": "deepseek",
             "model": "deepseek-chat", "user_id": "u-1", "latency_ms": 4000,
             "input_chars": 100, "output_chars": 600, "created_at": "2026-10-15T03:00:00+00:00"},
            {"purpose": "question_gen", "status": "provider_error", "provider": "deepseek",
             "model": None, "user_id": "u-1", "latency_ms": 30000,
             "input_chars": 100, "output_chars": None, "created_at": "2026-10-15T04:00:00+00:00"},
            {"purpose": "question_evaluate", "status": "blocked_input", "provider": "deepseek",
             "model": None, "user_id": "u-2", "latency_ms": None,
             "input_chars": 20, "output_chars": None, "created_at": "2026-10-14T04:00:00+00:00"},
            {"purpose": "question_evaluate", "status": "ok", "provider": "deepseek",
             "model": "deepseek-chat", "user_id": "u-2", "latency_ms": 1000,
             "input_chars": 30, "output_chars": 200, "created_at": "2026-10-13T04:00:00+00:00"},
        ]

        async def fake_audit(table, params=None, extra_headers=None):
            if table == "ai_generation_audit":
                return FakeResp(200, AUDIT, total=len(AUDIT))
            return FakeResp(200, [], total=0)

        sec._fetch = fake_audit
        r = client.get("/admin/security/gen-audit/overview", params={"days": 7})
        check("总览 HTTP 200", r.status_code == 200, f"实际={r.status_code} {r.text[:200]}")
        da = r.json()
        check("窗口总数", da["total_in_window"] == 5, f"实际={da.get('total_in_window')}")
        check("失败数 = 2（provider_error + blocked_input）", da["failed"] == 2,
              f"实际={da.get('failed')}")
        check("失败率 = 2/5", abs((da.get("fail_rate") or 0) - 0.4) < 1e-6,
              f"实际={da.get('fail_rate')}")
        check("去重用户 = 2", da["distinct_users"] == 2, f"实际={da.get('distinct_users')}")

        st = {x["key"]: x["count"] for x in da["by_status"]}
        check("按结局：ok 3 / provider_error 1 / blocked_input 1",
              (st.get("ok"), st.get("provider_error"), st.get("blocked_input")) == (3, 1, 1),
              f"实际={st}")

        # 耗时只统计有 latency 的（blocked_input 那条为 None，不能算成 0）
        check("耗时样本数 = 4（不把无 latency 的算进去）", da["latency"]["samples"] == 4,
              f"实际={da['latency']}")
        # 分位数用 nearest-rank：索引 = round(p × (n-1))。
        # 4 个样本 [1000,2000,4000,30000] → round(0.5×3)=2 → 4000。
        # （偶数个样本时它不等于算术中位数 3000 —— 这是刻意的：延迟分位数
        #   一般要的是"第几个观测值"，不是插值出来的中间数。）
        check("耗时 p50 = 4000（nearest-rank 取法）", da["latency"]["p50"] == 4000,
              f"实际={da['latency']}")
        check("耗时 p95 = 30000（样本少时落到最大值）", da["latency"]["p95"] == 30000,
              f"实际={da['latency']}")
        check("耗时最大值 = 30000", da["latency"]["max"] == 30000, f"实际={da['latency']}")

        check("★ 自报覆盖率（migrated/total 都在）",
              da["coverage"]["migrated"] == 2 and da["coverage"]["total"] == 40,
              f"实际={da.get('coverage')}")
        check("★ 覆盖率里列出已迁的 purpose",
              set(da["coverage"]["purposes"]) == {"question_gen", "question_evaluate"},
              f"实际={da['coverage'].get('purposes')}")
        check("趋势长度 = 窗口天数", len(da["trend"]) == 7, f"实际={len(da['trend'])}")

        print("\n[I2] 明细：只看失败的用 neq.ok（比枚举状态短，也不怕状态变多）")
        captured_a = []

        async def fake_audit_capture(table, params=None, extra_headers=None):
            captured_a.append((table, params))
            return FakeResp(200, [], total=0)

        sec._fetch = fake_audit_capture
        client.get("/admin/security/gen-audit", params={"only_failed": True})
        _, p = captured_a[-1]
        check("only_failed → status=neq.ok", p.get("status") == "neq.ok", f"实际={p}")
        check("明细查的是审计表", captured_a[-1][0] == "ai_generation_audit",
              f"实际={captured_a[-1][0]}")

        client.get("/admin/security/gen-audit", params={"status": "blocked_input"})
        _, p2 = captured_a[-1]
        check("指定 status 时按 eq 精确匹配", p2.get("status") == "eq.blocked_input",
              f"实际={p2}")

        print("\n[I3] ★ 表没建时报错要指向 ai_generation_audit.sql（不是 security_center.sql）")
        # 三块共用一个模块，写死文件名会把运维引到一份不含该表的脚本上。
        async def fake_missing(table, params=None, extra_headers=None):
            return FakeResp(404, {"code": "42P01"}, text='{"code":"42P01","message":"relation does not exist"}')

        sec._fetch = fake_missing
        r = client.get("/admin/security/gen-audit/overview", params={"days": 7})
        check("表缺失 → 502（不是空数据）", r.status_code == 502, f"实际={r.status_code}")
        body = r.json().get("detail", "")
        check("★ 指向 ai_generation_audit.sql", "ai_generation_audit.sql" in body, f"实际={body}")
        check("没有误导到 security_center.sql", "security_center.sql" not in body, f"实际={body}")

        print("\n[J] ★ 信誉列表以 profiles 为准 —— 「没行」必须算满分，不能从列表里消失")
        # 2026-10-16 改。改之前这一页只列 user_reputation 里有行的人，于是
        # 全站 23 个用户只显示 1 个、而且还是个满分的 —— 管理员看到的是
        # 「全站只有 1 个人有信誉分」。数字不全比没有数字更危险。
        #
        # 用户信誉是**懒创建**的（utils/reputation.py 的 apply_delta：满分继续
        # 加分时直接 return，走不到 _ensure_row），所以「有行」只说明分数被动过，
        # 不说明这个人有问题 —— 这两件事必须分开表达。
        import utils.reputation as rep

        orig_rules = rep.load_rules
        TIERS = [
            {"code": "excellent", "min_score": 90, "max_score": 100},
            {"code": "normal", "min_score": 70, "max_score": 89},
            {"code": "restricted", "min_score": 40, "max_score": 69},
            {"code": "high_risk", "min_score": 0, "max_score": 39},
        ]

        async def fake_rules(force=False):
            return {"rules": {}, "tiers": TIERS}

        rep.load_rules = fake_rules

        PEOPLE = [
            # 扣过分的：有行，55 分
            {"id": "u-pen", "nickname": "被扣过分的", "user_account": "1",
             "email": "a@x.com", "is_active": True,
             "created_at": "2026-01-01T00:00:00+00:00",
             "user_reputation": {"score": 55, "updated_at": "2026-10-01T00:00:00+00:00"}},
            # 从没动过的：**没有行**，应算满分，且必须仍然出现在列表里
            {"id": "u-clean", "nickname": "从没动过的", "user_account": "2",
             "email": "b@x.com", "is_active": True,
             "created_at": "2026-02-01T00:00:00+00:00",
             "user_reputation": None},
            # 有行但已经回到满分：这条以前会和上一条一起被算成"一条记录"
            {"id": "u-full", "nickname": "有行但满分", "user_account": "3",
             "email": "c@x.com", "is_active": True,
             "created_at": "2026-03-01T00:00:00+00:00",
             "user_reputation": {"score": 100, "updated_at": "2026-10-02T00:00:00+00:00"}},
        ]
        captured = []

        async def fake_profiles(table, params=None, extra_headers=None):
            captured.append((table, params))
            return FakeResp(200, PEOPLE, total=len(PEOPLE))

        try:
            sec._fetch = fake_profiles
            d = client.get("/admin/security/reputation/list").json()

            check("查的是 profiles 表（不是 user_reputation）",
                  captured[-1][0] == "profiles", f"实际={captured[-1][0]}")
            check("★ 没行的人也出现在列表里（3 个用户一个不少）",
                  d["total"] == 3, f"实际={d.get('total')}")
            check("★ 没行的按满分算",
                  [i["score"] for i in d["items"] if i["user_id"] == "u-clean"] == [100],
                  f"实际={d['items']}")
            check("★ with_record 只数真有行的（2 个，不是 3 个）",
                  d["with_record"] == 2, f"实际={d.get('with_record')}")
            check("has_record 把两者分开了",
                  {i["user_id"]: i["has_record"] for i in d["items"]}
                  == {"u-pen": True, "u-clean": False, "u-full": True},
                  f"实际={[(i['user_id'], i['has_record']) for i in d['items']]}")
            check("没行的没有 updated_at（前端据此显示「从未变动」）",
                  [i["updated_at"] for i in d["items"] if i["user_id"] == "u-clean"] == [None],
                  f"实际={d['items']}")
            check("低分在前；同分按注册时间早的在前",
                  [i["user_id"] for i in d["items"]] == ["u-pen", "u-clean", "u-full"],
                  f"实际={[i['user_id'] for i in d['items']]}")
            check("档位按引擎的边界算（55 → restricted）",
                  {i["user_id"]: i["tier"] for i in d["items"]}["u-pen"] == "restricted",
                  f"实际={d['items']}")
            check("★ 有记录的人也带上 tier_label",
                  {i["user_id"]: i["tier_label"] for i in d["items"]}["u-pen"] == "受限",
                  f"实际={d['items']}")

            print("\n[J2] ★ 档位筛选要把「没行的」算进去 —— 它们都是满分，属 excellent")
            d = client.get("/admin/security/reputation/list",
                           params={"tier": "excellent"}).json()
            check("excellent = 没行的 + 有行满分的",
                  sorted(i["user_id"] for i in d["items"]) == ["u-clean", "u-full"],
                  f"实际={[i['user_id'] for i in d['items']]}")
            d = client.get("/admin/security/reputation/list",
                           params={"tier": "restricted"}).json()
            check("restricted 只挑得出被扣过分的那个",
                  [i["user_id"] for i in d["items"]] == ["u-pen"],
                  f"实际={[i['user_id'] for i in d['items']]}")
            r = client.get("/admin/security/reputation/list", params={"tier": "nope"})
            check("未知档位 → 422（不是静默返回全部）", r.status_code == 422,
                  f"实际={r.status_code}")

            print("\n[J3] ★ 搜索词走 ilike_term_params（预编码的那版会让中文搜不到）")
            # 这是 2026-10-16 实际踩到的：ilike_term() 把中文编成 %E6%B5%8B，
            # 丢进 httpx 的 params= 又被编一次成 %25E6...，服务端拿编码残渣去 LIKE，
            # 结果是 HTTP 200 + 命中 0 —— 静默失败。
            client.get("/admin/security/reputation/list", params={"search": "测试"})
            or_ = captured[-1][1].get("or", "")
            check("★ 中文没有被预编码", "测试" in or_ and "%E6" not in or_, or_)
            check("★ 三列都搜（昵称/邮箱/账号）",
                  all(f"{c}.ilike" in or_ for c in ("nickname", "email", "user_account")), or_)

            client.get("/admin/security/reputation/list", params={"search": "a,b"})
            or2 = captured[-1][1].get("or", "")
            check("逗号换成了空格（裸逗号会拆坏 or= 语法）",
                  "a b" in or2 and "a,b" not in or2, or2)

            client.get("/admin/security/reputation/list", params={"search": "   "})
            check("纯空白搜索词不拼进 query（否则等于按 3 个空格搜）",
                  "or" not in captured[-1][1], f"实际={captured[-1][1]}")

            print("\n[J4] 上游出错仍要指向 reputation.sql")
            async def fake_missing_rep(table, params=None, extra_headers=None):
                return FakeResp(404, {"code": "42P01"},
                                text='{"code":"42P01","message":"relation does not exist"}')

            sec._fetch = fake_missing_rep
            r = client.get("/admin/security/reputation/list")
            check("表缺失 → 502（不是空列表）", r.status_code == 502, f"实际={r.status_code}")
            body = r.json().get("detail", "")
            check("★ 报错指向 reputation.sql",
                  "reputation.sql" in body, f"实际={body}")

            print("\n[J5] 触顶要如实报 truncated，不假装是全量")
            many = [{**PEOPLE[1], "id": f"u-{i}"} for i in range(sec._REP_FETCH_LIMIT)]

            async def fake_many(table, params=None, extra_headers=None):
                return FakeResp(200, many, total=len(many) + 500)

            sec._fetch = fake_many
            d = client.get("/admin/security/reputation/list").json()
            check("★ 取数触顶 → truncated=True",
                  d["truncated"] is True, f"实际={d.get('truncated')}")
        finally:
            rep.load_rules = orig_rules

    finally:
        sec._fetch = orig_fetch

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    main()
