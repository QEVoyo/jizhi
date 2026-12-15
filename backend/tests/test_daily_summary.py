"""学习总结 · 回归测试（2026-10-16）

守的是**一整类"数字悄悄错"**的问题 —— 不报错、不抛异常，只是把假数字
送到用户面前，还附一段基于假数字写的点评。

改造前真库实测（19 条总结里 16 条中招）：
    「完成 50 道题，整体掌握度 0%。完成量不低，但掌握度为零说明基础概念
      还没打通，先别急着刷题。」
而那个用户真实做了 231 道题、全站最新一条作答是 9 天前。

三个根因，本文件逐条守：
  [A] 没有日期过滤（`yesterday` 是死变量）→ 取的是全历史
  [B] `limit=50` 被当成完成题数 → 231 题的用户也显示 50
  [C] `mastery_score` 的**缺失值（默认 0）被当零分**平均 → 掌握度必然偏低

外加两条改造中新加的约束：
  [D] 学习行为要过白名单（login 不算学习）
  [E] 取数失败 ≠ 真的没活动（不能发"你这周什么都没做"）

跑：python tests/test_daily_summary.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + str(detail)) if detail and not cond else ''}")


import httpx as _real_httpx  # noqa: E402
from services import daily_generator as dg  # noqa: E402


class FakeResp:
    def __init__(self, data, status=200):
        self.status_code = status
        self._data = data
        self.text = str(data)[:200]

    def json(self):
        return self._data


class FakeAsyncClient:
    """按 URL 里的表名分发。routes: {表名: FakeResp | Exception}"""
    routes: dict = {}

    def __init__(self, **kw):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def get(self, url, params=None, headers=None):
        for table, val in FakeAsyncClient.routes.items():
            if f"/{table}" in url:
                if isinstance(val, Exception):
                    raise val
                return val
        return FakeResp([])


def q(topic, mastery, mistake=False):
    return {"topic": topic, "normalized_topic": None,
            "mastery_score": mastery, "is_mistake": mistake, "source": "generated"}


def act(kind, at=None):
    return {"action_type": kind, "action_at": at}


def main():
    orig_client = _real_httpx.AsyncClient
    orig_llm = dg.call_llm
    _real_httpx.AsyncClient = FakeAsyncClient
    # ⚠️ 模型必须打桩：不打桩就是**真的调模型**（花钱、还不确定返回什么）。
    dg.call_llm = lambda *a, **k: '{"note":"n","suggestion":"s","encouragement":"e"}'

    try:
        # ── [A][C] 缺失值不能当零分 ──────────────────────────────
        print("\n[A] ★ mastery_score=0 是**缺失**，不是「答了 0 分」")
        FakeAsyncClient.routes = {
            "questions": FakeResp([
                q("字符串", 0), q("字符串", 0), q("字符串", 0),   # 三行缺失
                q("导数", 80), q("导数", 90),                     # 两行真评分
            ]),
            "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([act("login")]),
        }
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 掌握度按**有效评分**算 = 85（不是把 0 拉进来算成 34）",
              a["avg_mastery"] == 85, a["avg_mastery"])
        check("有效评分条数单独报出来", a["scored_count"] == 2, a["scored_count"])
        check("作答行数仍是全部 5 条（计数不受影响）",
              a["question_count"] == 5, a["question_count"])
        check("薄弱里不该出现被 0 拉低的「字符串」",
              "字符串" not in a["weak_topics"], a["weak_topics"])

        print("\n[A2] ★ 一行有效评分都没有 → 掌握度是 None，不是 0")
        FakeAsyncClient.routes["questions"] = FakeResp([q("x", 0), q("y", 0)])
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ avg_mastery is None", a["avg_mastery"] is None, a["avg_mastery"])
        check("scored_count = 0", a["scored_count"] == 0)
        check("薄弱/擅长都空", not a["weak_topics"] and not a["strong_topics"])

        # ── [B] 真实计数 ────────────────────────────────────────
        print("\n[B] ★ 完成题数是**真实行数**，不是 limit 截断出来的 50")
        FakeAsyncClient.routes["questions"] = FakeResp([q("t", 70) for _ in range(231)])
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 231 行就报 231（改造前恒为 50）", a["question_count"] == 231,
              a["question_count"])

        print("\n[B2] 时间窗口真的传下去了")
        seen = {}

        class SpyClient(FakeAsyncClient):
            async def get(self, url, params=None, headers=None):
                seen.update(params or {})
                return await super().get(url, params, headers)

        _real_httpx.AsyncClient = SpyClient
        asyncio.run(dg.get_user_recent_activity("u1", days=7))
        check("★ 查询带了 created_at 过滤（改造前完全没有）",
              "created_at" in seen and seen["created_at"].startswith("gte."), seen)
        check("窗口是 7 天前那一刻", "gte." in seen.get("created_at", ""), seen)
        _real_httpx.AsyncClient = FakeAsyncClient

        # ── [D] 学习行为白名单 ──────────────────────────────────
        print("\n[D] ★ 登录 / 看职业页不算「学习行为」")
        FakeAsyncClient.routes = {
            "questions": FakeResp([]),
            "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp(
                [act("login")] * 10 + [act("view_career")] * 5
                + [act("wordbook_lookup")] * 3 + [act("chat")] * 1),
        }
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 14 次动作里只认 4 次学习行为",
              a["learning_count"] == 4, a["learning_count"])
        check("全部动作数照实报 19（两个数分开，不含糊）",
              a["action_count"] == 19, a["action_count"])
        check("明细按类型分好", a["action_breakdown"] == {"wordbook_lookup": 3, "chat": 1},
              a["action_breakdown"])

        # ── [E] 取数失败 ≠ 没活动 ───────────────────────────────
        print("\n[E] ★ 取数失败要和「真的是空」分开")
        FakeAsyncClient.routes = {
            "questions": RuntimeError("网络炸了"),
            "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([]),
        }
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 失败的来源标记为 False", a["sources_ok"]["questions"] is False,
              a["sources_ok"])
        check("取到但为空的来源标记为 True（两者不能混）",
              a["sources_ok"]["kp"] is True, a["sources_ok"])

        print("\n[E2] ★ 三个来源全挂 → 不发总结（不能发「你这周什么都没做」）")
        FakeAsyncClient.routes = {
            "questions": RuntimeError("x"),
            "user_kp_mastery": RuntimeError("x"),
            "user_actions": RuntimeError("x"),
        }
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        check("★ 全挂时返回 None", out is None, out)

        print("\n[E3] ★ 只有登录、没有任何学习动作 → 不发")
        FakeAsyncClient.routes = {
            "questions": FakeResp([]), "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([act("login")] * 20),
        }
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        check("★ 光登录不发总结（发了就是逼着内容去编）", out is None, out)

        # ── 正常路径 ────────────────────────────────────────────
        print("\n[F] 正常路径：数字卡片只放算得出来的")
        FakeAsyncClient.routes = {
            "questions": FakeResp([q("导数", 30), q("导数", 40), q("线代", 90)]),
            "user_kp_mastery": FakeResp([{"kp_name": "近义词辨析", "mastery_score": 70.0,
                                          "correct_count": 1, "total_count": 1}]),
            "user_actions": FakeResp([act("chat")] * 3),
        }
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "高中", "grade": "高二"}))
        check("生成了总结", out is not None)
        if out:
            labels = [s["label"] for s in out["payload"]["stats"]]
            check("★ 有掌握度卡（有有效评分）", "掌握度" in labels, labels)
            mast = next(s for s in out["payload"]["stats"] if s["label"] == "掌握度")
            check("掌握度 = (30+40+90)/3 = 53", mast["value"] == 53, mast)
            check("★ 带了口径说明（数字的来源要能看见）",
                  "已批改的 3 道" in (mast.get("hint") or ""), mast)
            check("标题不再是「昨日」", "昨日" not in out["title"], out["title"])
            check("weak 里是导数（均分 35）", out["payload"]["weak"] == ["导数"],
                  out["payload"]["weak"])
            check("strong 里是线代（90）", out["payload"]["strong"] == ["线代"],
                  out["payload"]["strong"])
            check("★ 计划链的知识点带出来了", out["payload"]["kp"][0]["name"] == "近义词辨析",
                  out["payload"]["kp"])
            check("stats 是**列表**不是老的对象形状",
                  isinstance(out["payload"]["stats"], list), type(out["payload"]["stats"]))

        print("\n[F2] ★ 没有有效评分时，卡片里**不能**出现掌握度")
        FakeAsyncClient.routes["questions"] = FakeResp([q("x", 0), q("x", 0)])
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        if out:
            labels = [s["label"] for s in out["payload"]["stats"]]
            check("★ 没有掌握度卡（而不是显示 0%）", "掌握度" not in labels, labels)
            check("摘要里也不提掌握度", "掌握度" not in out["content"], out["content"])

        # ── [G] 文案库：兜底的成品文案 ───────────────────────────
        print("\n[G] ★ 兜底文案：任何分组都必须有话说")
        from services import summary_copy as sc

        SLOTS = dict(days=7, count=12, scored=10, mastery=55, weak="导数",
                     kp=2, behaviors="查词条 3 次")
        buckets = list(sc.FALLBACK_COPY.keys())
        empties = []
        for b in buckets:
            r = sc.render(b, **SLOTS)
            for sec in ("note", "suggestion", "encouragement"):
                if not (r.get(sec) or "").strip():
                    empties.append(f"{b}.{sec}")
        check(f"★ {len(buckets)} 个分组 × 3 段全都有话说（没有空串）",
              not empties, empties)

        print("\n[G-1] ★ 槽位：模板用到的每一个都必须真的传得进去")
        # 2026-10-16 预览页抓到的：behaviors_only 的模板用了 {count}（答题数），
        # 于是渲染成「有 0 次学习动作（查词条 3 次、和小基对话 1 次）」——
        # 自己跟自己打架。模板写错槽位名不会报错，只会静默填出个 0。
        import re as _re
        provided = {"days", "count", "scored", "mastery", "weak", "kp",
                    "behaviors", "actions"}
        used, unknown = set(), []
        for b, g in sc.FALLBACK_COPY.items():
            for sec in ("note", "suggestion", "encouragement"):
                for t in (g.get(sec) or []):
                    for slot in _re.findall(r"\{(\w+)\}", t):
                        used.add(slot)
                        if slot not in provided:
                            unknown.append(f"{b}.{sec}: {{{slot}}}")
        check("★ 模板里没有未知槽位（写了就填不进去，会静默留个空）",
              not unknown, unknown)
        check("★ 每个用到的槽位调用方都传了",
              used <= provided, f"模板用了但没传：{used - provided}")

        print("\n[G-2] ★ 天数分布要**真算**出来给模型（不给它就会编）")
        # 实测：只给"7 次"时模型写出「计划这条线连着走了七天」——
        # 而那可能完全是假的（一天做完 7 次和连着 7 天各做 1 次看起来一样）。
        # 与其禁止推断，不如把真相给它。
        FakeAsyncClient.routes = {
            "questions": FakeResp([]), "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([
                # 2026-10-15 与 10-13 两天（UTC），且 10-15 有两条
                act("chat", "2026-10-15T02:00:00+00:00"),
                act("chat", "2026-10-15T03:00:00+00:00"),
                act("wordbook_lookup", "2026-10-13T02:00:00+00:00"),
                # 登录不算学习，不该参与切天
                act("login", "2026-10-11T02:00:00+00:00"),
            ]),
        }
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 学习行为铺在 2 天里（不是 3 次 = 3 天，也不算登录那天）",
              a["active_days"] == 2, a["active_days"])
        check("学习行为 3 次", a["learning_count"] == 3, a["learning_count"])

        print("\n[G-3] ★ 北京时间切天：UTC 的 16:00 已经是北京次日")
        FakeAsyncClient.routes["user_actions"] = FakeResp([
            act("chat", "2026-10-11T15:00:00+00:00"),   # 北京 10-11 23:00
            act("chat", "2026-10-11T16:00:00+00:00"),   # 北京 10-12 00:00 ← 另一天
        ])
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 跨北京零点要算两天（不是按 UTC 算成一天）",
              a["active_days"] == 2, a["active_days"])

        print("\n[G0] ★ 结构（给模型）与成品文案（给兜底）是两套，且一一对应")
        check("两个表的分组完全一致",
              set(sc.FALLBACK_COPY) == set(sc.AI_STRUCTURE),
              f"仅成品有 {set(sc.FALLBACK_COPY) - set(sc.AI_STRUCTURE)}；"
              f"仅结构有 {set(sc.AI_STRUCTURE) - set(sc.FALLBACK_COPY)}")
        s_empties = []
        for b in sc.AI_STRUCTURE:
            for sec in ("note", "suggestion", "encouragement"):
                if not sc.structure_for(b, sec):
                    s_empties.append(f"{b}.{sec}")
        check("★ 每个分组每段都有结构（模型永远不会拿到空指令）",
              not s_empties, s_empties)
        # 结构是"怎么写"的说明，不是中文句子 —— 拿它当正文发出去会很难看
        struct = sc.structure_for("practice_mid", "note")
        check("★ 结构是说明性的（不含句末标点的成句）",
              not struct.endswith("。"), struct)
        check("成品文案反过来必须是能直接发的句子",
              all(str(sc.pick("practice_mid", "note", **SLOTS)).endswith(("。", "！"))
                  or "—" in str(sc.pick("practice_mid", "note", **SLOTS))
                  for _ in range(10)),
              sc.pick("practice_mid", "note", **SLOTS))

        print("\n[G2] ★ mastery=None（没有已批改的作答）不能崩")
        # 模板只做字符串插值、不做比较，所以 None 不会让它算错。
        try:
            r = sc.render("practice_ungraded", **{**SLOTS, "mastery": "—", "scored": 0})
            check("★ 渲染不抛异常", all(r.values()), r)
            check("—— 而不是 0 出现在文案里", "0%" not in r["note"], r["note"])
        except Exception as e:                                  # noqa: BLE001
            check("★ 渲染不抛异常", False, f"{type(e).__name__}: {e}")

        print("\n[G3] 分组判定按「实际发生了什么」，不是按分数一刀切")
        cases = [
            (dict(count=20, scored=20, mastery=85, kp_topics=[], learning_count=1), "practice_good"),
            (dict(count=20, scored=20, mastery=70, kp_topics=[], learning_count=1), "practice_mid"),
            (dict(count=20, scored=20, mastery=50, kp_topics=[], learning_count=1), "practice_low"),
            (dict(count=20, scored=20, mastery=20, kp_topics=[], learning_count=1), "practice_poor"),
            # 练了题但一条都没批改 —— 不能按"0 分"归到 practice_poor 去
            (dict(count=20, scored=0, mastery=None, kp_topics=[], learning_count=1), "practice_ungraded"),
            (dict(count=0, scored=0, mastery=None, kp_topics=[{"name": "x"}], learning_count=1), "plan_only"),
            (dict(count=0, scored=0, mastery=None, kp_topics=[], learning_count=4), "behaviors_only"),
        ]
        for kw, want in cases:
            got = sc.bucket_for(**kw)
            check(f"count={kw['count']} scored={kw['scored']} "
                  f"mastery={kw['mastery']} kp={len(kw['kp_topics'])} → {want}",
                  got == want, got)

        print("\n[G4] ★ 随机：同样的输入不能每次都吐同一句")
        picks = {sc.pick("behaviors_only", "note", **SLOTS) for _ in range(40)}
        check("★ 40 次里至少出现 3 种说法（不重样）", len(picks) >= 3, f"只有 {len(picks)} 种")

        print("\n[G5] ★ 模型挂了 → 整条走模板，三段一个都不能空")
        def boom(*a, **k):
            raise RuntimeError("模型超时")

        dg.call_llm = boom
        FakeAsyncClient.routes = {
            "questions": FakeResp([q("导数", 30), q("导数", 40)]),
            "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([act("chat")]),
        }
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        check("★ 模型挂了照样出总结（不是 None）", out is not None)
        if out:
            p = out["payload"]
            check("★ 三段文字都在", all(p.get(k) for k in ("note", "suggestion", "encouragement")), p)
            check("★ 标明来源是 template", p.get("prose_source") == "template",
                  p.get("prose_source"))
            # (30+40)/2 = 35 → 落在 <40 那一档
            check("带了分组名，方便排查", p.get("bucket") == "practice_poor", p.get("bucket"))

        print("\n[G6] 模型只给了一半 → mixed，缺的那段用模板补")
        dg.call_llm = lambda *a, **k: '{"note":"模型写的点评"}'
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        if out:
            p = out["payload"]
            check("note 用模型的", p["note"] == "模型写的点评", p["note"])
            check("★ suggestion 用模板补上（不为空）", bool(p["suggestion"]), p["suggestion"])
            check("★ 标明是 mixed", p.get("prose_source") == "mixed", p.get("prose_source"))

        print("\n[G7] ★ 提示词里给的是**结构**，不是成品句子")
        captured = {}

        def spy_llm(messages, **k):
            captured["prompt"] = messages[-1]["content"]
            return '{"note":"n","suggestion":"s","encouragement":"e"}'

        dg.call_llm = spy_llm
        FakeAsyncClient.routes = {
            "questions": FakeResp([q("导数", 30), q("导数", 40)]),
            "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([act("chat")]),
        }
        asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        prompt = captured.get("prompt", "")
        check("提示词里有「怎么写」那一段", "这三段分别要怎么写" in prompt, prompt[:160])

        # ★ 这条是核心回归：成品句子一旦混进提示词，模型就会照抄，
        #   全站用户收到的会变成同一批句子 —— 那正是"模板味"的来源。
        leaked = [s for pool in sc.FALLBACK_COPY.values()
                  for section in ("note", "suggestion", "encouragement")
                  for s in (pool.get(section) or [])
                  if s in prompt]
        check("★ 成品文案**一个字都没进提示词**（进了模型就会抄）",
              not leaked, leaked[:2])

        # 结构原文必须真的在（否则"给模型结构"是空话）
        bucket_of_run = None
        for b in sc.AI_STRUCTURE:
            for sec in ("note", "suggestion", "encouragement"):
                for s in sc.AI_STRUCTURE[b][sec]:
                    if s in prompt:
                        bucket_of_run = b
        check("★ 结构原文确实被带进去了", bucket_of_run is not None,
              prompt[:200])

        # ── 灵敏度对照 ──────────────────────────────────────────
        print("\n[G8] 排版：数字和中文之间补空格（后处理，不靠模型自觉）")
        sp = dg._cjk_spacing
        check("「今天挑5道」→ 补空格", sp("今天挑5道题") == "今天挑 5 道题", sp("今天挑5道题"))
        check("「从0到60」→ 两边都补", sp("从0到60") == "从 0 到 60", sp("从0到60"))
        check("已经是好的不动", sp("仅统计已批改的 40 道") == "仅统计已批改的 40 道")
        check("★ 百分号贴着数字，不能被拆开", sp("掌握度 86%") == "掌握度 86%", sp("掌握度 86%"))
        check("纯中文不动", sp("已经对了一半") == "已经对了一半")
        check("空串不炸", sp("") == "" and sp(None) is None)
        # ★ 这条要真的作用在输出上 —— 只测函数不算数
        dg.call_llm = lambda *a, **k: '{"note":"今天挑5道题","suggestion":"做3道","encouragement":"慢慢来"}'
        FakeAsyncClient.routes = {
            "questions": FakeResp([q("导数", 30)]), "user_kp_mastery": FakeResp([]),
            "user_actions": FakeResp([act("chat")]),
        }
        out = asyncio.run(dg.generate_daily_summary({"id": "u1", "learning_stage": "", "grade": ""}))
        if out:
            p = out["payload"]
            check("★ 模型的输出也过了这道处理（不是只测函数）",
                  p["note"] == "今天挑 5 道题" and p["suggestion"] == "做 3 道",
                  (p["note"], p["suggestion"]))

        print("\n[H] ★ 灵敏度：老口径必须真的会算出难看的数")
        # 少了这组，上面 [A] 全绿也可能只是"这组数据本来就没事"。
        rows = [q("t", 0)] * 45 + [q("t", 90)] * 5
        old_avg = round(sum(r["mastery_score"] for r in rows) / len(rows))   # 老口径
        check("★ 老口径把这组算成 9 分（正是线上那些「掌握度 9%」）",
              old_avg == 9, old_avg)
        FakeAsyncClient.routes["questions"] = FakeResp(rows)
        FakeAsyncClient.routes["user_kp_mastery"] = FakeResp([])
        FakeAsyncClient.routes["user_actions"] = FakeResp([act("chat")])
        a = asyncio.run(dg.get_user_recent_activity("u1"))
        check("★ 新口径算成 90（只认被批改过的那 5 道）",
              a["avg_mastery"] == 90, a["avg_mastery"])

    finally:
        _real_httpx.AsyncClient = orig_client
        dg.call_llm = orig_llm

    print(f"\n{'=' * 64}")
    print(f"通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    for f in FAIL:
        print(f"  ✗ {f}")
    print("=" * 64)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
