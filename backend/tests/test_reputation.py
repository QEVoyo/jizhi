"""
信誉值引擎 · 回归测试（2026-10-15）

这个模块被挂在发帖、举报处置、内容审核等**主路径**上，所以最要紧的性质是
「它坏了不能把主流程带坏」。除此之外有四个地方特别容易写错：

  [A] 档位映射：分数落在哪一档，以及**配置漏了区间时不能因此拦人**
  [B] ★ 幂等与节流：once_per_day 真的去重、daily_cap 真的钳住、且**不是靠
      "反正没调用" 通过的**（灵敏度组会证明路径确实走到了）
  [C] ★ 边界：0 分继续扣时必须留下一条 delta=0 的流水 ——
      否则自然恢复的计时器会在持续违规期间照常走
  [D] ★ fail-open：读分数失败时按满分放行。写反了就是"数据库抖一下全站禁言"
  [E] ★ CAS：并发改写要重试，不能丢了更新

跑：python tests/test_reputation.py
"""
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

from utils import reputation as rep

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class FakeResp:
    def __init__(self, status_code=200, data=None, text=""):
        self.status_code = status_code
        self._data = data if data is not None else []
        self.text = text or "[]"

    def json(self):
        return self._data


RULES = {
    "login.daily":       {"code": "login.daily", "kind": "award", "delta": 1,
                          "once_per_day": True, "daily_cap": 1, "label": "每日登录"},
    "rate_limit.abuse":  {"code": "rate_limit.abuse", "kind": "deduct", "delta": -2,
                          "once_per_day": False, "daily_cap": 20, "label": "异常高频"},
    "sanction.mute":     {"code": "sanction.mute", "kind": "deduct", "delta": -15,
                          "once_per_day": False, "daily_cap": None, "label": "被禁言"},
    # 恢复曲线（连续清白天数 → 每日恢复量）
    "recovery.streak_3":  {"code": "recovery.streak_3", "kind": "recovery", "delta": 1,
                           "once_per_day": True, "daily_cap": 1, "min_streak_days": 3},
    "recovery.streak_7":  {"code": "recovery.streak_7", "kind": "recovery", "delta": 2,
                           "once_per_day": True, "daily_cap": 2, "min_streak_days": 7},
    "recovery.streak_14": {"code": "recovery.streak_14", "kind": "recovery", "delta": 3,
                           "once_per_day": True, "daily_cap": 3, "min_streak_days": 14},
    "recovery.streak_30": {"code": "recovery.streak_30", "kind": "recovery", "delta": 5,
                           "once_per_day": True, "daily_cap": 5, "min_streak_days": 30},
}
TIERS = [
    {"code": "excellent", "min_score": 90, "max_score": 100, "ai_daily_quota": -1,
     "content_needs_review": False, "can_publish": True},
    {"code": "normal", "min_score": 70, "max_score": 89, "ai_daily_quota": 100,
     "content_needs_review": False, "can_publish": True},
    {"code": "restricted", "min_score": 40, "max_score": 69, "ai_daily_quota": 10,
     "content_needs_review": True, "can_publish": True},
    {"code": "high_risk", "min_score": 0, "max_score": 39, "ai_daily_quota": 0,
     "content_needs_review": True, "can_publish": False},
]


class World:
    """一个假的后端：内存里的分数 + 流水，支持按需注入故障。"""

    def __init__(self, score=100):
        self.scores = {"u-1": score}
        self.logs = []
        self.fail_mode = None      # None / 'read' / 'write' / 'all'
        self.patch_attempts = 0
        self.miss_once = False
        self._clock = 0            # 递增的时间戳游标，用来模拟"多少天前"

    def days_ago(self, n: int) -> str:
        """造一个 n 天前的时间戳（供 streak 判定用）"""
        from datetime import datetime, timedelta, timezone
        return (datetime.now(timezone.utc) - timedelta(days=n)).isoformat()

    def add_log(self, user_id, code, delta, days_ago=0):
        self.logs.append({
            "user_id": user_id, "reason_code": code, "delta": delta,
            "score_after": 0, "created_at": self.days_ago(days_ago),
        })

    async def __call__(self, method, path, *, params=None, json_body=None, extra_headers=None):
        params = params or {}
        if self.fail_mode == "all":
            raise RuntimeError("模拟 Supabase 不可达")

        if path == "reputation_rules":
            return FakeResp(200, list(RULES.values()))
        if path == "reputation_tiers":
            return FakeResp(200, TIERS)

        if path == "user_reputation":
            if method == "GET":
                if self.fail_mode == "read":
                    return FakeResp(500, [], "boom")
                uid = (params.get("user_id") or "").replace("eq.", "")
                return FakeResp(200, [{"score": self.scores[uid]}] if uid in self.scores else [])
            if method == "POST":
                uid = json_body["user_id"]
                self.scores.setdefault(uid, json_body["score"])
                return FakeResp(201, [])
            if method == "PATCH":
                self.patch_attempts += 1
                if self.fail_mode == "write":
                    return FakeResp(500, [], "boom")
                uid = (params.get("user_id") or "").replace("eq.", "")
                old = int((params.get("score") or "").replace("eq.", ""))
                if self.miss_once:
                    # 模拟"被别人抢先改过"：这一次匹配不到行
                    self.miss_once = False
                    return FakeResp(200, [])
                if self.scores.get(uid) != old:
                    return FakeResp(200, [])      # CAS 没匹配上
                self.scores[uid] = json_body["score"]
                return FakeResp(200, [{"score": json_body["score"]}])

        if path == "user_reputation_logs":
            if method == "GET":
                # 用量查询：支持按 code / delta / 时间 / 排序 / 截断
                code = (params.get("reason_code") or "").replace("eq.", "")
                code_neq = (params.get("reason_code") or "").replace("neq.", "")
                uid = (params.get("user_id") or "").replace("eq.", "")
                out = [l for l in self.logs if l["user_id"] == uid]
                if params.get("reason_code", "").startswith("eq."):
                    out = [l for l in out if l["reason_code"] == code]
                if params.get("reason_code", "").startswith("neq."):
                    out = [l for l in out if l["reason_code"] != code_neq]
                # not.like.recovery.* —— 排除恢复类（前面那个 bug 就是这里暴露的）
                if params.get("reason_code", "").startswith("not.like."):
                    pat = params["reason_code"][len("not.like."):]
                    prefix = pat.rstrip("*")
                    out = [l for l in out if not l["reason_code"].startswith(prefix)]
                if params.get("delta") == "lte.0":
                    out = [l for l in out if l["delta"] <= 0]
                # streak 判定靠 order=created_at.desc + limit=1 拿最近那条，
                # 假后端必须真的排序 + 截断，否则测的就不是真实行为了
                if params.get("order") == "created_at.desc":
                    out = sorted(out, key=lambda l: l.get("created_at") or "", reverse=True)
                if params.get("limit"):
                    out = out[: int(params["limit"])]
                return FakeResp(200, out)
            if method == "POST":
                self.logs.append(dict(json_body))
                return FakeResp(201, [])
        return FakeResp(200, [])


async def main():
    orig_req = rep._req
    world = World(score=100)
    rep._req = world

    try:
        rep.invalidate()
        await rep.load_rules(force=True)

        print("\n[A] 档位映射")
        for score, expect in [(100, "excellent"), (90, "excellent"), (89, "normal"),
                              (70, "normal"), (69, "restricted"), (40, "restricted"),
                              (39, "high_risk"), (0, "high_risk")]:
            t = rep._tier_for(score, TIERS)
            check(f"{score} 分 → {expect}", t["code"] == expect, f"实际={t['code']}")

        print("\n[A2] 档位配置漏了区间时，不能因此拦人")
        t = rep._tier_for(55, [])            # 空配置
        check("空档位表 → 放行（can_publish=True）", t["can_publish"] is True)
        check("空档位表 → 配额不限", t["ai_daily_quota"] == -1)
        check("空档位表 → 不强制先审", t["content_needs_review"] is False)

        print("\n[B] once_per_day 去重")
        # ⚠️ 起点必须低于 100。第一版这里设的是 100，
        #    结果 +1 被上限钳住、返回"已在边界"，看着像去重失败 ——
        #    其实是加分侧的边界逻辑生效。两件事都得能看到，所以这里用一个 95 分的用户。
        world.scores["u-1"] = 95
        world.logs.clear(); rep.invalidate()
        r1 = await rep.apply_delta("u-1", "login.daily")
        check("首次生效", r1 and r1["delta"] == 1, f"实际={r1}")
        check("分数 95 → 96", world.scores["u-1"] == 96, f"实际={world.scores['u-1']}")
        r2 = await rep.apply_delta("u-1", "login.daily")
        check("同日第二次被去重", r2 is None, f"实际={r2}")
        check("被去重时分数不动", world.scores["u-1"] == 96, f"实际={world.scores['u-1']}")

        # 灵敏度：证明"第二次返回 None"确实是去重逻辑，不是路径压根没走
        world.logs.clear()
        r3 = await rep.apply_delta("u-1", "login.daily")
        check("（灵敏度）清掉流水后，同日又能生效一次", r3 is not None,
              "若这里仍是 None，说明断言没测到去重逻辑")
        check("（灵敏度）分数真的又涨了", world.scores["u-1"] == 97, f"实际={world.scores['u-1']}")

        print("\n[B3] 加分的边界：满分时不再加，且**不写流水**")
        # 加分在满分边界写 delta=0 是纯粹的噪音，而且有害：
        # streak_days() 按 `delta <= 0` 判违规，那条流水会把清白计时器掐断。
        # （2026-10-15 真库实测：某账号唯一一条流水就是 login.daily/delta=0，
        #   streak_days 返回 0 而不是 3650。）只有扣分侧需要这条记录。
        world.scores["u-max"] = 100
        world.logs.clear(); rep.invalidate()
        r = await rep.apply_delta("u-max", "login.daily")
        check("满分时返回边界标记", r and r["skipped"] == "已在边界", f"实际={r}")
        check("分数仍是 100", world.scores["u-max"] == 100, f"实际={world.scores['u-max']}")
        check("★ 加分碰边界不留流水", not any(l["user_id"] == "u-max" for l in world.logs),
              f"实际={world.logs}")

        # 灵敏度：同样「分数不动」的场景，换成**扣分**规则就必须留流水。
        # 没有这一条，上面的断言在「边界逻辑整个没走到」时也会绿。
        world.scores["u-max0"] = 0
        world.logs.clear(); rep.invalidate()
        r0 = await rep.apply_delta("u-max0", "sanction.mute")
        check("（灵敏度）扣分碰边界同样返回边界标记",
              r0 and r0["skipped"] == "已在边界", f"实际={r0}")
        check("（灵敏度）扣分碰边界**必须**留 delta=0 流水",
              len([l for l in world.logs if l["user_id"] == "u-max0" and l["delta"] == 0]) == 1,
              f"实际={world.logs}")

        print("\n[B2] daily_cap 钳制")
        world.scores["u-2"] = 100
        world.logs.clear(); rep.invalidate()
        applied = []
        for _ in range(15):                  # delta=-2，cap=20 → 最多扣 20
            r = await rep.apply_delta("u-2", "rate_limit.abuse")
            if r and r["delta"]:
                applied.append(r["delta"])
        total = sum(applied)
        check("累计扣分不超过 cap（20）", abs(total) <= 20, f"实际扣了 {abs(total)}")
        check("确实扣到接近 cap", abs(total) == 20, f"实际={abs(total)}，明细={applied}")
        check("分数 = 100 - cap", world.scores["u-2"] == 80, f"实际={world.scores['u-2']}")

        print("\n[C] ★ 边界：0 分继续扣，必须留一条 delta=0 的流水")
        world.scores["u-3"] = 0
        world.logs.clear(); rep.invalidate()
        r = await rep.apply_delta("u-3", "sanction.mute")
        check("分数不动", world.scores["u-3"] == 0, f"实际={world.scores['u-3']}")
        check("返回 delta=0 且标了边界", r and r["delta"] == 0 and r["skipped"] == "已在边界",
              f"实际={r}")
        boundary_logs = [l for l in world.logs if l["user_id"] == "u-3" and l["delta"] == 0]
        check("★ 留下了 delta=0 的流水（恢复计时器靠它重置）", len(boundary_logs) == 1,
              f"实际={len(boundary_logs)} 条")

        # 这条流水必须能挡住自然恢复
        world.logs.clear()
        await rep.apply_delta("u-3", "sanction.mute")   # 又是一次边界违规
        rec = await rep.apply_recovery("u-3")
        check("★ 边界违规后不能恢复（0 分仍在违规）", rec is None, f"实际={rec}")

        print("\n[C2] 恢复曲线：越清白恢复越快，且不能自锁")
        # 冷却期内不恢复
        world.scores["u-cold"] = 50
        world.logs.clear(); rep.invalidate()
        world.add_log("u-cold", "content.banned_word", -3, days_ago=1)
        rep.invalidate()
        check("刚被扣分 1 天 → 不恢复", await rep.apply_recovery("u-cold") is None)

        # 各档位发多少
        for days, expect_delta, expect_code in [
            (3, 1, "recovery.streak_3"),
            (7, 2, "recovery.streak_7"),
            (14, 3, "recovery.streak_14"),
            (30, 5, "recovery.streak_30"),
        ]:
            uid = f"u-{days}"
            world.scores[uid] = 50
            world.logs = [l for l in world.logs if l["user_id"] != uid]
            world.add_log(uid, "content.banned_word", -3, days_ago=days)
            rep.invalidate()
            r = await rep.apply_recovery(uid)
            check(f"清白 {days} 天 → +{expect_delta}",
                  r and r["delta"] == expect_delta, f"实际={r}")
            check(f"清白 {days} 天走的是 {expect_code}",
                  r and any(l["reason_code"] == expect_code
                            for l in world.logs if l["user_id"] == uid),
                  f"实际流水={[l['reason_code'] for l in world.logs if l['user_id']==uid]}")

        # 只发最高一档，不是每档都发
        uid = "u-30plus"
        world.scores[uid] = 0
        world.logs = [l for l in world.logs if l["user_id"] != uid]
        world.add_log(uid, "content.banned_word", -3, days_ago=40)
        rep.invalidate()
        await rep.apply_recovery(uid)
        codes = [l["reason_code"] for l in world.logs if l["user_id"] == uid]
        recovery_codes = [c for c in codes if c.startswith("recovery.")]
        check("★ 只发最高一档（不是 3/7/14/30 各发一次）",
              recovery_codes == ["recovery.streak_30"], f"实际={recovery_codes}")

        print("\n[C3] ★ 恢复不能自锁：恢复记录不该重置自己的计时器")
        uid = "u-noself"
        world.scores[uid] = 50
        world.logs = [l for l in world.logs if l["user_id"] != uid]
        world.add_log(uid, "content.banned_word", -3, days_ago=8)   # 清白 8 天
        rep.invalidate()
        r1 = await rep.apply_recovery(uid)          # 发 streak_7
        check("第一次恢复成功", r1 and r1["delta"] == 2, f"实际={r1}")
        # 关键：此刻库里**已经有一条恢复流水了**，streak 必须不受它影响
        s = await rep.streak_days(uid)
        check("★ 恢复流水没有重置清白天数（仍是 8 天，不是 0）", s >= 7,
              f"实际 streak={s} —— 若为 0 说明恢复在重置自己的计时器（自锁）")

        print("\n[C4] 清白天数与下一档预告")
        uid = "u-streak"
        world.logs = [l for l in world.logs if l["user_id"] != uid]
        rep.invalidate()
        check("从无违规 → 极大值", await rep.streak_days(uid) >= 3650,
              f"实际={await rep.streak_days(uid)}")
        check("已是最快档 → 预告 0 天", await rep.next_recovery_in_days(uid) == 0)

        world.add_log(uid, "sanction.mute", -15, days_ago=5)
        rep.invalidate()
        check("5 天前被扣 → streak=5", await rep.streak_days(uid) == 5,
              f"实际={await rep.streak_days(uid)}")
        check("5 天 → 还差 2 天到 7 天档", await rep.next_recovery_in_days(uid) == 2,
              f"实际={await rep.next_recovery_in_days(uid)}")

        world.logs = [l for l in world.logs if l["user_id"] != uid]
        world.add_log(uid, "recovery.streak_3", 1, days_ago=1)   # 只有恢复记录
        rep.invalidate()
        check("★ 只有恢复记录时不重置 streak", await rep.streak_days(uid) >= 3650,
              f"实际={await rep.streak_days(uid)}")

        print("\n[D] ★ fail-open：读分数失败 → 按满分放行")
        world.fail_mode = "read"
        rep.invalidate()
        score = await rep.get_score("u-5")
        check("读失败时返回满分（不是 0）", score == 100, f"实际={score}")
        tier = await rep.get_tier("u-6")
        check("读失败时档位是最高档", tier["code"] == "excellent", f"实际={tier['code']}")
        check("读失败时仍然可以发布", tier["can_publish"] is True)
        world.fail_mode = None
        rep.invalidate()

        print("\n[E] ★ CAS：被别人抢先改过时要重试，不能丢更新")
        world.scores["u-7"] = 100
        world.logs.clear(); rep.invalidate()
        world.miss_once = True
        before_attempts = world.patch_attempts
        r = await rep.apply_delta("u-7", "sanction.mute")
        check("第一次 CAS 落空后重试成功", r is not None, f"实际={r}")
        check("分数确实改了", world.scores["u-7"] == 85, f"实际={world.scores['u-7']}")
        check("PATCH 被调了 2 次（说明真的重试了）",
              world.patch_attempts - before_attempts == 2,
              f"实际={world.patch_attempts - before_attempts} 次")

        print("\n[E2] 写失败不能让主流程炸")
        world.fail_mode = "write"
        rep.invalidate()
        raised = None
        try:
            r = await rep.apply_delta("u-7", "sanction.mute")
        except Exception as e:
            raised = e
        check("写失败时 apply_delta 不抛异常", raised is None, f"抛了 {raised!r}")
        check("写失败返回 None（而不是假装成功）", r is None, f"实际={r}")
        world.fail_mode = None

        print("\n[F] 未知规则 code：不静默")
        rep.invalidate()
        # 用前后对比而不是写死的数字 —— 前面几组已经改过 u-1 的分了
        score_before = world.scores["u-1"]
        logs_before = len(world.logs)
        r = await rep.apply_delta("u-1", "no.such.rule")
        check("未知规则返回 None", r is None, f"实际={r}")
        check("分数没变", world.scores["u-1"] == score_before,
              f"{score_before} → {world.scores['u-1']}")
        check("也没留下流水", len(world.logs) == logs_before,
              f"{logs_before} → {len(world.logs)}")

        print("\n[G] 手动改分必须给理由")
        world.scores["u-8"] = 60
        rep.invalidate()
        raised = None
        try:
            await rep.admin_set("u-8", 90, "   ", "admin-1")
        except ValueError:
            raised = "ValueError"
        check("空理由 → 抛 ValueError", raised == "ValueError", f"实际={raised}")

        r = await rep.admin_set("u-8", 90, "申诉成立，恢复", "admin-1")
        check("有理由时成功", r and r["score_after"] == 90, f"实际={r}")
        admin_logs = [l for l in world.logs if l.get("reason_code") == rep.RULE_ADMIN_MANUAL]
        check("留了 admin.manual 流水", len(admin_logs) == 1, f"实际={len(admin_logs)}")
        check("流水里记了 operator_id", admin_logs and admin_logs[0].get("operator_id") == "admin-1",
              f"实际={admin_logs}")

        print("\n[H] 分数永远钳在 0-100")
        world.scores["u-9"] = 5
        rep.invalidate()
        await rep.apply_delta("u-9", "sanction.mute", retries=1)   # -15 → 应该钳到 0
        check("不会变成负数", world.scores["u-9"] == 0, f"实际={world.scores['u-9']}")

        r = await rep.admin_set("u-9", 999, "测试", "admin-1")
        check("手动设 999 被钳到 100", r["score_after"] == 100, f"实际={r}")

    finally:
        rep._req = orig_req
        rep.invalidate()

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    asyncio.run(main())
