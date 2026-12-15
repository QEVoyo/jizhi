"""
安全事件记录器 · 回归测试（2026-10-15）

这个模块最要紧的性质不是"能记上"，而是**"记不上也不能出事"** ——
它是被塞在请求主路径里的，一旦它抛异常或变慢，等于给攻击者递了一个
「打得够快就能让全站 500」的武器。

所以本文件重点锁三组：

  [A] 组装正确 —— 从 request 补 ip/method/endpoint/ua；detail 一定要能被 json.dumps
  [B] 端点归一 —— 路径里的 UUID 必须被打码，否则后台的「Top 端点」统计会被打散
  [C] ★ 失败面 —— 落库报错 / 落库超时 / 队列写满，**三种情况下 record_event 都不许抛**，
      而且必须留下计数（本项目反复吃过「静默失败」的亏：没记上和没发生长得一模一样）

[C] 里带灵敏度反例：证明"不抛"不是因为压根没走到写入。

跑：python tests/test_security_log.py
"""
import asyncio
import json
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

from starlette.requests import Request

from utils import security_log as sl

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def make_request(path="/subject-plan/questions/3f2504e0-4f89-11d3-9a0c-0305e82c3301",
                 method="POST", peer="127.0.0.1", headers=None):
    scope = {
        "type": "http", "method": method, "path": path,
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": (peer, 54321) if peer else None,
        "server": ("testserver", 80), "scheme": "http", "query_string": b"",
    }
    return Request(scope)


class FakeInsert:
    """替换 _insert，记录调用次数并模拟各种失败"""

    def __init__(self, mode="ok"):
        self.mode = mode
        self.rows = []

    async def __call__(self, row):
        self.rows.append(row)
        if self.mode == "raise":
            raise RuntimeError("模拟 Supabase 不可达")
        if self.mode == "non200":
            return False
        if self.mode == "slow":
            await asyncio.sleep(10)
        return True


async def main():
    orig_insert = sl._insert

    print("\n[A] 组装：从 request 补齐字段")
    req = make_request(headers={"X-Real-IP": "203.0.113.7", "User-Agent": "pytest/1.0"})
    row = sl.build_event(sl.EVENT_IMPERSONATION, severity=sl.SEVERITY_HIGH,
                         request=req, user_id="u-1", detail={"claimed": "someone-else"})
    check("ip 取到真实 IP", row["ip"] == "203.0.113.7", f"实际={row['ip']}")
    check("method 补齐", row["method"] == "POST")
    check("endpoint 补齐", row["endpoint"] is not None)
    check("ua 补齐", row["user_agent"] == "pytest/1.0")
    check("severity 保留", row["severity"] == "high")
    check("detail 保留", row["detail"]["claimed"] == "someone-else")
    check("整行可 json.dumps", _dumpable(row))

    # 绕过 Nginx 直连时，要在 detail 里留下对端地址供追查。
    # ⚠️ 判据不能用 "peer != ip" —— 直连时那两者本来就相等（方向是反的）。
    req2 = make_request(peer="198.51.100.9", headers={"X-Real-IP": "203.0.113.7"})
    row2 = sl.build_event(sl.EVENT_SUSPICIOUS, request=req2)
    check("非代理直连时 detail 里带 peer_ip", row2["detail"].get("peer_ip") == "198.51.100.9",
          f"实际={row2['detail']}")
    check("非代理直连时标记 via_proxy=False", row2["detail"].get("via_proxy") is False,
          f"实际={row2['detail']}")
    # 正常经 Nginx 时不该出现这两个字段（否则每行都多一坨纯噪音）
    row3 = sl.build_event(sl.EVENT_SUSPICIOUS, request=req)
    check("正常代理时不写 peer_ip", "peer_ip" not in row3["detail"], f"实际={row3['detail']}")
    check("正常代理时不写 via_proxy", "via_proxy" not in row3["detail"], f"实际={row3['detail']}")

    print("\n[A2] detail 一定要能序列化（否则会在后台消费者里才炸）")
    row4 = sl.build_event(sl.EVENT_SUSPICIOUS, detail={
        "obj": object(),
        "long": "x" * 5000,
        "num": 42,
        "none": None,
        "list": [1, 2, 3],
    })
    check("含任意对象仍可 json.dumps", _dumpable(row4))
    check("超长字符串被截断", len(row4["detail"]["long"]) <= sl._DETAIL_STR_MAX,
          f"实际长度={len(row4['detail']['long'])}")
    check("数字原样保留", row4["detail"]["num"] == 42)
    check("键数有上限", len(sl._sanitize_detail({str(i): i for i in range(100)})) <= sl._DETAIL_MAX_KEYS)

    print("\n[A3] 非法输入降级而不是抛")
    row5 = sl.build_event("no.such.type", severity="catastrophic")
    check("未知事件类型不抛", row5["event_type"] == "no.such.type")
    check("未知 severity 降级为 info", row5["severity"] == "info", f"实际={row5['severity']}")

    print("\n[B] 端点归一：路径里的 id 必须打码")
    req_uuid = make_request(path="/subject-plan/questions/3f2504e0-4f89-11d3-9a0c-0305e82c3301")
    ep = sl._normalize_endpoint(req_uuid)
    check("UUID 被替换成 {id}", "{id}" in ep and "3f2504e0" not in ep, f"实际={ep}")

    req_num = make_request(path="/video/lib/1234567/play")
    ep2 = sl._normalize_endpoint(req_num)
    check("长数字被打码", "1234567" not in ep2, f"实际={ep2}")

    req_plain = make_request(path="/health")
    check("普通路径原样保留", sl._normalize_endpoint(req_plain) == "/health")

    print("\n[C] ★ 失败面：三种故障下 record_event 都不许抛")
    for mode, label in [("raise", "落库抛异常"), ("non200", "落库返回非 200")]:
        fake = FakeInsert(mode)
        sl._insert = fake
        before = sl.stats()["write_failed"]
        raised = None
        try:
            await sl.record_event(sl.EVENT_RATE_LIMITED, request=req, detail={"mode": mode})
            await sl.flush(timeout=3.0)
        except Exception as e:
            raised = e
        check(f"{label}：record_event 不抛", raised is None, f"抛了 {raised!r}")
        check(f"{label}：确实走到了写入（灵敏度）", len(fake.rows) == 1,
              f"写入被调用 {len(fake.rows)} 次 —— 为 0 说明断言根本没测到东西")
        check(f"{label}：失败被计数上报", sl.stats()["write_failed"] > before,
              f"write_failed 没涨（{before} → {sl.stats()['write_failed']}）")

    print("\n[C2] ★ 队列写满：丢最旧的、不抛、计数")
    sl._insert = FakeInsert("slow")   # 消费者被卡住，队列才会真的堆满
    sl._queue = asyncio.Queue(maxsize=5)
    sl._consumer = None
    sl._dropped = 0
    raised = None
    try:
        for i in range(20):
            await sl.record_event(sl.EVENT_RATE_LIMITED, request=req, detail={"i": i})
    except Exception as e:
        raised = e
    check("队列写满时不抛", raised is None, f"抛了 {raised!r}")
    check("丢弃被计数", sl.stats()["dropped"] > 0, f"实际={sl.stats()['dropped']}")
    check("队列长度没超过上限", sl.stats()["queued"] <= 5, f"实际={sl.stats()['queued']}")

    sl._insert = orig_insert
    sl._queue = None
    sl._consumer = None


def _dumpable(obj):
    try:
        json.dumps(obj, ensure_ascii=False)
        return True
    except Exception:
        return False


def sync_context_check():
    """真正没有事件循环的上下文（普通函数里）调 record_event_sync"""
    raised = None
    try:
        sl.record_event_sync(sl.EVENT_SUSPICIOUS, detail={"where": "no-loop"})
    except Exception as e:
        raised = e
    check("无事件循环时 record_event_sync 不抛", raised is None, f"抛了 {raised!r}")


if __name__ == "__main__":
    asyncio.run(main())
    print("\n[C3] 无事件循环的同步上下文")
    sync_context_check()

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")
