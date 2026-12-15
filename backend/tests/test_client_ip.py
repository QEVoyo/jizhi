"""
真实客户端 IP · 回归测试（2026-10-15）

背景：线上拓扑是 客户端 → Nginx(宝塔) → 127.0.0.1:8000 → uvicorn，
所以 `request.client.host` 拿到的**永远是 127.0.0.1**，不是用户。
2026-09-27 踩过：wx-bind 限流写成「5 次/60 秒」，结果全校共用一个桶，
换谁都是第 6 次 429。当天只把 key 改成「IP+账号」绕过去了，根因没动。

这个文件锁住 utils/client_ip.py 的四条性质：

  [1] 经 Nginx 时取 X-Real-IP
  [2] ★ 直连（对端不是回环）时**必须忽略** X-Real-IP —— 否则攻击者绕开 Nginx
      直连 8000 端口，就能自己伪造 IP，限流键和 IP 黑名单全部失效
  [3] ★ XFF 只能取**末段** —— Nginx 用 $proxy_add_x_forwarded_for 追加，
      首段是攻击者自己填的。取首段 = 把限流键交给攻击者
  [4] 取不到时返回 None，**不是 'unknown'** —— 占位串会把所有取不到 IP 的请求
      并成一个桶，正好复现我们要消灭的那个毛病

外加灵敏度反例：把 [3] 的输入喂给「取 XFF[0]」的老写法，它必须真的返回伪造值。
抓不到旧 bug 的断言等于没写。

跑：python tests/test_client_ip.py
"""
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# 被测模块会针对异常输入打警告，那是给生产日志看的；
# 测试里逐条断言即可，别让它淹掉输出。
logging.disable(logging.CRITICAL)

from starlette.requests import Request

from utils.client_ip import get_client_ip, get_peer_ip, get_client_ip_or_unknown

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


def make_request(peer, headers=None):
    """造一个最小可用的 Starlette Request（只填会被读到的字段）"""
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": (peer, 54321) if peer else None,
        "server": ("testserver", 80),
        "scheme": "http",
        "query_string": b"",
    }
    return Request(scope)


# 修复前的老写法，只用于灵敏度对照 —— 故意保持错误，别"顺手修好"
def old_impl_takes_first_xff(request):
    xff = request.headers.get("x-forwarded-for")
    if xff:
        return xff.split(",")[0].strip()
    return request.client.host if request.client else None


def main():
    print("\n[1] 经 Nginx（对端 = 127.0.0.1）→ 取 X-Real-IP")
    req = make_request("127.0.0.1", {"X-Real-IP": "203.0.113.7"})
    check("取到真实 IP", get_client_ip(req) == "203.0.113.7", f"实际={get_client_ip(req)}")

    print("\n[2] ★ 直连后端（对端 = 公网地址）→ 必须忽略伪造的 X-Real-IP")
    req = make_request("198.51.100.9", {"X-Real-IP": "10.0.0.1"})
    got = get_client_ip(req)
    check("忽略伪造头，返回直连对端", got == "198.51.100.9", f"实际={got}")
    check("没有把伪造值放行", got != "10.0.0.1", f"实际={got}")

    print("\n[3] ★ XFF 只取末段（Nginx 追加在末尾的那一段才是真的）")
    # 客户端自带 XFF: 9.9.9.9 → Nginx 追加真实地址 → 库里存的是 "9.9.9.9, 203.0.113.7"
    req = make_request("127.0.0.1", {
        "X-Forwarded-For": "9.9.9.9, 203.0.113.7",
        "X-Real-IP": "203.0.113.7",
    })
    check("优先 X-Real-IP", get_client_ip(req) == "203.0.113.7", f"实际={get_client_ip(req)}")

    # X-Real-IP 缺失时的兜底路径 —— 这是唯一会读到 XFF 的分支
    req = make_request("127.0.0.1", {"X-Forwarded-For": "9.9.9.9, 203.0.113.7"})
    got = get_client_ip(req)
    check("X-Real-IP 缺失时回落取末段", got == "203.0.113.7", f"实际={got}")
    check("没有取到伪造的首段", got != "9.9.9.9", f"实际={got}")

    print("\n[4] ★ 灵敏度：同一份输入喂给「取 XFF[0]」的老写法，必须真的拿到伪造值")
    req = make_request("127.0.0.1", {"X-Forwarded-For": "9.9.9.9, 203.0.113.7"})
    old_got = old_impl_takes_first_xff(req)
    check("老写法确实返回伪造的 9.9.9.9", old_got == "9.9.9.9",
          f"它返回了 {old_got} —— 说明这条测试抓不到取首段这个 bug")
    check("新写法与老写法结果不同", get_client_ip(req) != old_got)

    print("\n[5] 取不到 IP 时返回 None（不是占位串）")
    req = make_request("127.0.0.1", {})  # 经了代理，但一个客户端 IP 头都没有
    check("返回 None", get_client_ip(req) is None, f"实际={get_client_ip(req)!r}")
    check("不是 'unknown'（占位串会聚成一个桶）", get_client_ip(req) != "unknown")

    # 展示用的那个函数才有占位串，且明确标注只给展示用
    check("展示用函数才返回 'unknown'", get_client_ip_or_unknown(req) == "unknown")

    print("\n[6] 归一化与合法性")
    req = make_request("::1", {"X-Real-IP": "::ffff:192.0.2.5"})
    check("IPv4-mapped IPv6 压成 IPv4", get_client_ip(req) == "192.0.2.5", f"实际={get_client_ip(req)}")

    req = make_request("::1", {"X-Real-IP": "2408:8207:1234::1"})
    check("纯 IPv6 原样保留", get_client_ip(req) == "2408:8207:1234::1", f"实际={get_client_ip(req)}")

    for bad, label in [("1.2.3.4, 5.6.7.8", "多值串"),
                       ("evil\nstring", "换行注入"),
                       ("not-an-ip", "非 IP 文本"),
                       ("", "空串")]:
        req = make_request("127.0.0.1", {"X-Real-IP": bad})
        check(f"非法输入被拒（{label}）", get_client_ip(req) is None, f"实际={get_client_ip(req)!r}")

    # 非法 X-Real-IP 不该让整个函数放弃 —— 还有 XFF 末段可以兜底。
    # （Nginx 写的是 $remote_addr，不可能非法；出现非法值说明链路里有人改这个头）
    req = make_request("127.0.0.1", {"X-Real-IP": "not-an-ip",
                                     "X-Forwarded-For": "9.9.9.9, 203.0.113.7"})
    got = get_client_ip(req)
    check("非法 X-Real-IP 时回落到 XFF 末段", got == "203.0.113.7", f"实际={got}")

    print("\n[7] 边界：没有 client 信息时不崩")
    req = make_request(None, {"X-Real-IP": "203.0.113.7"})
    check("peer 为 None 时不抛异常", get_client_ip(req) is None, f"实际={get_client_ip(req)!r}")
    check("get_peer_ip 也返回 None", get_peer_ip(req) is None)

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    main()
