"""搜索词编码 · 回归测试（2026-10-15）

守的是一整类问题：**用户搜索词被原样拼进 URL**。

背景（都是真库上实测出来的，不是推演）：

  · `content=ilike.%{search}%` 里的 `%` 通配符原样进了 URL，而 `%he` 不是合法的
    百分号转义 —— Supabase 边缘 worker 直接抛异常（Cloudflare Error 1101 → 500）。
    社区搜索因此**永远显示"没有结果"**，而且被 `!= 200 → 空列表` 吞掉，不报错。

  · 搜索词里的 `+` 在 query string 里**等于空格**，`&` 会截断查询串。
    这跟同一天在 admin_security / subject_plan 上踩到的是同一个坑的另一面
    （那边是时间戳 `...+00:00`）。

所以规矩是两条，本文件两边都测：
  ① 通配符一律用 `*`（PostgREST 自己的写法），**不用 `%`**
  ② 搜索词必须过 ilike_term()

跑：python tests/test_ilike_term.py
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from services.supabase import ilike_term  # noqa: E402

PASS = []
FAIL = []

# 「非法的百分号转义」——就是让 Supabase 边缘 worker 抛 1101 的那个东西。
# ⚠️ 注意不能一律禁止 `%`：quote() 产出的 `%E9%AB%98` 是**合法**转义，必须有。
#    要拒的是「% 后面不跟两个十六进制位」。
BAD_ESCAPE = re.compile(r"%(?![0-9A-Fa-f]{2})")


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


# 每一个都对应一种真实的坏法
NASTY = [
    ("C++",       "+ 在 query string 里等于空格"),
    ("a&b",       "& 会截断查询串"),
    ("100%",      "% 造成非法转义 → 边缘 worker 1101"),
    ("a,b",       ", 会破坏 or= 语法（编码也救不了）"),
    ("f(x)",      "括号同理"),
    ("张三 李四",  "空格 + 非 ASCII"),
    ("a#b",       "# 之后被当成 fragment 丢掉"),
    ("a b+c&d%e", "混在一起"),
]


def main():
    print("=" * 64)
    print("搜索词编码 · 回归测试")
    print("=" * 64)

    print("\n[A] 基础：干净词原样通过")
    check("普通中文按 UTF-8 转义", ilike_term("高数") == "%E9%AB%98%E6%95%B0", ilike_term("高数"))
    check("纯英文不变", ilike_term("math") == "math", ilike_term("math"))
    check("空串返回空串", ilike_term("") == "", repr(ilike_term("")))

    print("\n[B] ★ 输出里不能有非法百分号转义（500 的来源）")
    check("（对照）clean 词里没有非法转义", not BAD_ESCAPE.search(ilike_term("高数")),
          ilike_term("高数"))
    for raw, why in NASTY:
        out = ilike_term(raw)
        check(f"{raw!r} 无非法转义（{why}）", not BAD_ESCAPE.search(out), out)
        check(f"{raw!r} 无裸 +", "+" not in out, out)
        check(f"{raw!r} 无裸 #", "#" not in out, out)
        check(f"{raw!r} 无裸空格", " " not in out, out)

    print("\n[C] ★ or= 语法字符必须替换掉（编码救不了它们）")
    # PostgREST 是先把整个 or 的值解码、再按 , ( ) 切分的，
    # 所以 %2C 解出来照样是分隔符 —— 只能替换成空格。
    check("逗号没了", "," not in ilike_term("a,b"), ilike_term("a,b"))
    check("左括号没了", "(" not in ilike_term("f(x)"), ilike_term("f(x)"))
    check("右括号没了", ")" not in ilike_term("f(x)"), ilike_term("f(x)"))
    # 括号替换成的是**空格**，那个空格随后会被 quote 编成 %20 —— 仍然是干净的
    check("替换出来的空格被编码了", "%20" in ilike_term("f(x)"), ilike_term("f(x)"))

    print("\n[D] 拼成完整 or= 条件后，URL 仍然合法")
    import httpx
    for raw, why in NASTY:
        t = ilike_term(raw)
        url = (f"https://x.supabase.co/rest/v1/posts?select=id&content=ilike.*{t}*"
               f"&or=(title.ilike.*{t}*,topic.ilike.*{t}*)")
        s = str(httpx.Request("GET", url).url)
        query = s.split("?", 1)[-1]
        check(f"{raw!r} 组出来的 URL 无非法转义", not BAD_ESCAPE.search(query), query[-72:])
        check(f"{raw!r} 组出来的 URL 无裸空格", " " not in query, query[-72:])
        check(f"{raw!r} 组出来的 URL 无 fragment", "#" not in s, s[-72:])

    print("\n[E] ★ 灵敏度：不过 ilike_term 的旧写法必须真的会坏")
    # 少了这组，[B][D] 全绿也可能只是"这些词本来就没问题" —— 那种断言等于没写。
    # 旧写法 = f"content=ilike.%{raw}%"，也就是仓库里 2026-10-15 之前的样子。
    for raw, why in NASTY:
        old = f"https://x.supabase.co/rest/v1/posts?content=ilike.%{raw}%"
        s = str(httpx.Request("GET", old).url)
        query = s.split("?", 1)[-1]
        broken = (
            bool(BAD_ESCAPE.search(query))     # 非法转义（% 那个坑）
            or "+" in query                     # + → 空格
            or query.count("&") > 0             # & 截断（这条 URL 本来只有一个参数）
            or "#" in s                         # # 之后全丢
            or "%20" in query and " " in raw    # 空格/中文被编码后仍可能与裸 % 相撞
        )
        check(f"（灵敏度）{raw!r} 旧写法确实会坏（{why}）", broken, s)
        check(f"（灵敏度）{raw!r} 新写法不坏", not BAD_ESCAPE.search(
            "content=ilike.*" + ilike_term(raw) + "*"), ilike_term(raw))

    print("\n[F] ★ 走 httpx params= 的那一半：ilike_term_params()")
    # 2026-10-16 新增。ilike_term() 会 quote() 预编码，那是给**手工拼 URL**的；
    # 丢进 httpx 的 params= 会被再编一次（% → %25），中文直接搜不到 ——
    # 而且是 HTTP 200 的静默失败。信誉列表上实测：搜「测试」命中 0。
    # 规矩变成：预编码的那半用 ilike_term()，params= 这半用 ilike_term_params()。
    from services.supabase import ilike_term_params  # noqa: E402
    import httpx  # noqa: E402

    check("★ 中文不预编码", ilike_term_params("高数") == "高数", ilike_term_params("高数"))
    check("纯英文不变", ilike_term_params("math") == "math", ilike_term_params("math"))
    check("空串返回空串", ilike_term_params("") == "", repr(ilike_term_params("")))
    check("与 ilike_term 确实是两个东西",
          ilike_term_params("高数") != ilike_term("高数"))

    print("\n[F2] 但 ,() 仍然必须换掉 —— 换成空格，不是删掉")
    for raw in ("a,b", "f(x)"):
        out = ilike_term_params(raw)
        check(f"{raw!r} 无裸逗号", "," not in out, out)
        check(f"{raw!r} 无裸括号", "(" not in out and ")" not in out, out)
    check("逗号换成了空格", ilike_term_params("a,b") == "a b", ilike_term_params("a,b"))

    print("\n[F3] ★ 灵敏度：拿 ilike_term() 去喂 params= 必须真的会坏")
    # 少了这组，上面 [F] 全绿也可能只是"本来就没事"。
    #
    # ⚠️ 断言的是**服务端实际收到什么**（把 URL 解回来），不是"URL 里有没有 %25"——
    #    后者会把「用户真的输入了百分号」误判成 bug：`100%` 编成 `%25` 是对的。
    #    真正的区别在这里：坏写法把 `高数` 送成了字面量 `%E9%AB%98%E6%95%B0`，
    #    于是拿编码残渣去 LIKE，永远匹配不到。
    from urllib.parse import parse_qs, urlparse  # noqa: E402

    def server_sees(term):
        u = str(httpx.Request("GET", "https://x.supabase.co/rest/v1/p",
                              params={"or": f"(a.ilike.*{term}*,b.ilike.*{term}*)"}).url)
        return parse_qs(urlparse(u).query)["or"][0]

    for raw in ("高数", "张三 李四", "100%"):
        expect = raw.replace(",", " ").replace("(", " ").replace(")", " ")
        seen_good = server_sees(ilike_term_params(raw))
        seen_bad = server_sees(ilike_term(raw))
        check(f"★ {raw!r} 服务端收到的是用户原话",
              seen_good == f"(a.ilike.*{expect}*,b.ilike.*{expect}*)", seen_good)
        check(f"（灵敏度）{raw!r} 用 ilike_term 收到的是编码残渣",
              seen_bad != seen_good, seen_bad)

    print("\n[F4] 组出来的 URL 本身仍然合法（无裸空格 / 无 fragment）")
    for raw, why in NASTY:
        s = str(httpx.Request("GET", "https://x.supabase.co/rest/v1/p",
                              params={"or": f"(a.ilike.*{ilike_term_params(raw)}*,"
                                            f"b.ilike.*{ilike_term_params(raw)}*)"}).url)
        query = s.split("?", 1)[-1]
        check(f"{raw!r} 无非法转义（{why}）", not BAD_ESCAPE.search(query), query[-72:])
        check(f"{raw!r} 无裸空格", " " not in query, query[-72:])
        check(f"{raw!r} 无 fragment", "#" not in s, s[-72:])

    print(f"\n{'=' * 64}")
    print(f"通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    for f in FAIL:
        print(f"  ✗ {f}")
    print("=" * 64)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
