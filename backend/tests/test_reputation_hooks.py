"""
信誉值挂接点 · 回归测试（2026-10-15）

信誉值本身算得对是一回事，**挂到业务流程上挂得对**是另一回事。
这个文件锁的是挂接处的性质：

  [A] ★★ fail-closed 陷阱：check_content_safety 在「审核服务挂了」时也返回
      False（这是它的安全策略，刻意的）。如果挂接处不区分这两种 False，
      **模型 API 抖一下，全站用户的信誉分一起掉** —— 而且这件事在测试环境
      永远不会暴露，只在生产出一次事故。
  [B] 真违规时才扣分 + 记事件，且两者都要留痕
  [C] 冒充身份扣分，且扣分失败不改变 403 的鉴权结果
  [D] 举报处置 → 分档映射正确，且同一条举报不重复扣

跑：python tests/test_reputation_hooks.py
"""
import asyncio
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

logging.disable(logging.CRITICAL)

from utils import sensitive_words as sw
from utils import reputation as rep
from utils import security_log as sl
from utils import auth_middleware as am

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


async def main():
    # ── 打桩：把三件外部依赖都拦住 ──
    penalties = []      # 收到的扣分请求
    events = []         # 收到的安全事件

    async def fake_apply_delta(user_id, code, **kw):
        penalties.append({"user_id": user_id, "code": code, **kw})
        return {"delta": -3, "score_before": 100, "score_after": 97}

    async def fake_record_event(event_type, **kw):
        events.append({"event_type": event_type, **kw})

    orig_apply, orig_record = rep.apply_delta, sl.record_event
    rep.apply_delta = fake_apply_delta
    sl.record_event = fake_record_event

    try:
        print("\n[A] ★★ 审核服务不可用时**绝不能**扣分")
        penalties.clear(); events.clear()

        # 模拟审核服务挂掉：check_content_safety 内部异常 → 返回 (False, SERVICE_UNAVAILABLE)
        orig_check = sw.check_content_safety

        def fake_unavailable(text):
            return False, sw.SERVICE_UNAVAILABLE

        sw.check_content_safety = fake_unavailable
        safe, reason = await sw.check_and_penalize("随便什么内容", "u-1", field="topic")
        check("仍然拒绝内容（fail-closed 不变）", safe is False)
        check("★ 但**没有**扣分", len(penalties) == 0,
              f"实际扣了 {len(penalties)} 次：{penalties}")
        check("★ 也**没有**记安全事件", len(events) == 0,
              f"实际记了 {len(events)} 条：{events}")

        print("\n[A2] 灵敏度：真违规时，同一路径**必须**扣分（证明上面测的是分支不是空跑）")
        penalties.clear(); events.clear()

        def fake_violation(text):
            return False, "包含政治敏感内容"

        sw.check_content_safety = fake_violation
        safe, reason = await sw.check_and_penalize("违规内容", "u-1", field="topic",
                                                   endpoint="/questions/generate")
        check("拒绝内容", safe is False)
        check("★ 确实扣了分", len(penalties) == 1, f"实际={penalties}")
        check("用的是 content.banned_word 规则",
              penalties and penalties[0]["code"] == "content.banned_word",
              f"实际={penalties}")
        check("扣的是提交内容的那个用户", penalties and penalties[0]["user_id"] == "u-1")
        check("记了安全事件", len(events) == 1, f"实际={events}")
        check("事件类型是 content.banned_word",
              events and events[0]["event_type"] == sl.EVENT_BANNED_WORD, f"实际={events}")
        check("事件里带了端点（供后台聚合）",
              events and events[0].get("endpoint") == "/questions/generate", f"实际={events}")
        check("事件里带了字段名", events and events[0]["detail"].get("field") == "topic",
              f"实际={events}")

        print("\n[A3] 正常内容不扣分")
        penalties.clear(); events.clear()

        def fake_safe(text):
            return True, ""

        sw.check_content_safety = fake_safe
        safe, _ = await sw.check_and_penalize("怎么学 Python", "u-1", field="topic")
        check("放行", safe is True)
        check("不扣分", len(penalties) == 0)
        check("不记事件", len(events) == 0)

        print("\n[A4] 未登录时（user_id 为空）不扣分，但仍然拦内容")
        penalties.clear()
        sw.check_content_safety = fake_violation
        safe, _ = await sw.check_and_penalize("违规内容", None, field="topic")
        check("仍然拦下", safe is False)
        check("没有 user_id 就不扣分（没什么可扣）", len(penalties) == 0, f"实际={penalties}")

        sw.check_content_safety = orig_check

        print("\n[B] 扣分/记事件失败不能影响内容拦截结果")
        penalties.clear(); events.clear()

        async def boom(*a, **kw):
            raise RuntimeError("模拟 Supabase 不可达")

        rep.apply_delta = boom
        sl.record_event = boom
        sw.check_content_safety = fake_violation
        raised = None
        try:
            safe, _ = await sw.check_and_penalize("违规内容", "u-1", field="topic")
        except Exception as e:
            raised = e
        check("扣分和记事件都炸了，函数仍然不抛", raised is None, f"抛了 {raised!r}")
        check("内容依然被拦下", safe is False)
        rep.apply_delta = fake_apply_delta
        sl.record_event = fake_record_event
        sw.check_content_safety = orig_check

        print("\n[C] 冒充身份：扣分 + 403，且扣分失败不改变鉴权结果")
        penalties.clear(); events.clear()
        raised = None
        try:
            await am.verify_user_match_logged("victim", "attacker", None, "video.like")
        except Exception as e:
            raised = e
        check("抛 403", getattr(raised, "status_code", None) == 403, f"实际={raised!r}")
        check("扣了分", len(penalties) == 1, f"实际={penalties}")
        check("用的是 access.impersonation",
              penalties and penalties[0]["code"] == "access.impersonation", f"实际={penalties}")
        check("扣的是 token 持有者（冒充者）",
              penalties and penalties[0]["user_id"] == "attacker", f"实际={penalties}")
        check("记了冒充事件", any(e["event_type"] == sl.EVENT_IMPERSONATION for e in events),
              f"实际={events}")

        penalties.clear()
        rep.apply_delta = boom
        raised = None
        try:
            await am.verify_user_match_logged("victim", "attacker", None, "video.like")
        except Exception as e:
            raised = e
        check("★ 扣分炸了仍然只抛 403（不是 500）", getattr(raised, "status_code", None) == 403,
              f"实际={raised!r}")
        rep.apply_delta = fake_apply_delta

        print("\n[D] 举报处置 → 信誉联动")
        from routers import admin as admin_mod

        code_map = {"warn": "sanction.warn", "delete_content": "report.upheld",
                    "mute": "sanction.mute", "ban": "sanction.ban"}
        for action, code in code_map.items():
            penalties.clear(); events.clear()
            await admin_mod._apply_reputation_for_report(action, "author-1", "reporter-1", "rep-1")
            codes = {p["code"] for p in penalties}
            check(f"{action} → 扣 {code}（被举报人）", code in codes, f"实际={codes}")
            check(f"{action} → 给举报人加 report.accepted", "report.accepted" in codes,
                  f"实际={codes}")
            check(f"{action} → 用了来源去重",
                  all(p.get("dedup_by_source") for p in penalties), f"实际={penalties}")

        print("\n[D2] dismiss / mark 不扣分（举报不成立）")
        for action in ("dismiss", "mark"):
            penalties.clear()
            await admin_mod._apply_reputation_for_report(action, "author-1", "reporter-1", "rep-2")
            check(f"{action} → 没有任何扣分", len(penalties) == 0, f"实际={penalties}")

        print("\n[D3] 自己举报自己时不给加分（避免刷分）")
        penalties.clear()
        await admin_mod._apply_reputation_for_report("ban", "same-id", "same-id", "rep-3")
        codes = [p["code"] for p in penalties]
        check("只扣分不加分", codes == ["sanction.ban"], f"实际={codes}")

        print("\n[D4] 无被举报人时不崩（历史数据缺 target_author_id）")
        penalties.clear()
        raised = None
        try:
            await admin_mod._apply_reputation_for_report("mute", None, "reporter-1", "rep-4")
        except Exception as e:
            raised = e
        check("不抛异常", raised is None, f"抛了 {raised!r}")
        check("举报人仍然拿到加分",
              [p["code"] for p in penalties] == ["report.accepted"], f"实际={penalties}")

        print("\n[D5] 信誉联动失败不影响处置结果")
        rep.apply_delta = boom
        raised = None
        try:
            await admin_mod._apply_reputation_for_report("ban", "author-1", "reporter-1", "rep-5")
        except Exception as e:
            raised = e
        check("不抛异常（管理员看到的仍然应是「已封禁」）", raised is None, f"抛了 {raised!r}")
        rep.apply_delta = fake_apply_delta

    finally:
        rep.apply_delta = orig_apply
        sl.record_event = orig_record

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    asyncio.run(main())
