"""
安全包网关 · 回归测试（2026-10-15）

网关是 40 处 AI 调用的共同入口，所以它的每条性质都会乘以 40。
重点锁三组：

  [A] ★ 入闸只查**用户可控的文本**，不查整个 prompt ——
      做错这一条，网关会天天误报，然后在 40 个调用处被逐个绕过，
      那还不如不做
  [B] ★ 出闸：空输出 / 太短 / JSON 抠不出来，都必须**抛**而不是返回 None
      （返回 None 会让"模型挂了"和"模型答了个空"在业务层长得一模一样）
  [C] 失败记录不能把一次失败的生成变成异常

外加 fail-open 的边界：配额系统挂了要放行，审核服务挂了也要放行。

跑：python tests/test_safety_gateway.py
"""
import asyncio
import io
import logging
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

logging.disable(logging.CRITICAL)

from utils import safety_gateway as gw
from utils import sensitive_words as sw
from utils.ai_json import JSONExtractError

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


async def main():
    calls = []
    events = []

    # ── 打桩 ──
    async def fake_call(provider, messages, temperature, model):
        calls.append({"provider": provider, "messages": messages,
                      "temperature": temperature, "model": model})
        return _NEXT_REPLY[0]

    _NEXT_REPLY = ["默认回复"]

    async def fake_record(event_type, **kw):
        events.append({"event_type": event_type, **kw})

    orig_call = gw._call_provider
    gw._call_provider = fake_call
    from utils import security_log as sl
    orig_record = sl.record_event
    sl.record_event = fake_record
    orig_check = sw.check_content_safety

    # 配额也打桩：默认放行
    from utils import reputation as rep
    orig_consume = rep.consume_ai_quota

    async def quota_ok(user_id, kind="generate"):
        return True, -1

    rep.consume_ai_quota = quota_ok

    # ⚠️ 审计必须打桩。gen_audit.record 打的是**真库**（生产 Supabase）——
    #    不打桩的话每跑一次本文件就往 ai_generation_audit 写十几行测试数据，
    #    而且表还没建时每次要等一个 5 秒超时。
    from utils import gen_audit as ga
    audits = []

    async def fake_audit(**kw):
        audits.append(kw)
        return True

    orig_audit = ga.record
    ga.record = fake_audit

    try:
        print("\n[A] ★ 入闸只查用户可控的文本")
        calls.clear(); events.clear()
        sw.check_content_safety = lambda t: (True, "")
        await gw.generate(
            purpose="question_gen",
            messages=[{"role": "system", "content": "你是出题助手，注意政治敏感内容"},
                      {"role": "user", "content": "给我出一道二分查找的题"}],
            input_texts={"topic": "二分查找"},
        )
        check("正常生成成功", len(calls) == 1, f"实际={len(calls)}")
        check("★ system prompt 没有被送审",
              all(c[0] != "你是出题助手，注意政治敏感内容" for c in [calls[0]["messages"][0]["content"]]),
              "system prompt 进了审核 —— 那会天天误报")
        check("没有产生失败事件", len(events) == 0, f"实际={events}")

        print("\n[A2] 用户文本命中 → 拒绝生成（且**根本不调模型**）")
        calls.clear(); events.clear()
        sw.check_content_safety = lambda t: (False, "包含政治敏感内容")
        raised = None
        try:
            await gw.generate(
                purpose="question_gen",
                messages=[{"role": "user", "content": "x"}],
                input_texts={"topic": "违规内容"},
            )
        except gw.InputBlocked as e:
            raised = e
        check("抛 InputBlocked", isinstance(raised, gw.InputBlocked), f"实际={raised!r}")
        check("★ 压根没调用模型（省下一次 LLM 调用）", len(calls) == 0, f"实际={len(calls)}")
        check("异常里带字段名", getattr(raised, "field", "") == "topic", f"实际={raised.field if raised else None}")

        print("\n[A3] ★ 审核服务不可用时**放行**（与发帖入口的 fail-closed 方向相反）")
        calls.clear()
        sw.check_content_safety = lambda t: (False, sw.SERVICE_UNAVAILABLE)
        raised = None
        try:
            await gw.generate(purpose="question_gen",
                              messages=[{"role": "user", "content": "x"}],
                              input_texts={"topic": "随便"})
        except Exception as e:
            raised = e
        check("放行（不抛）", raised is None, f"抛了 {raised!r}")
        check("确实调用了模型", len(calls) == 1, f"实际={len(calls)}")

        print("\n[B] ★ 出闸：坏输出必须抛，不能返回 None")
        sw.check_content_safety = orig_check
        for label, reply, kwargs, exc in [
            ("空输出", "", {}, gw.OutputBlocked),
            ("纯空白", "   \n  ", {}, gw.OutputBlocked),
            ("太短", "短", {"min_length": 10}, gw.OutputBlocked),
            ("要 JSON 但不是", "我不知道", {"expect_json": True}, gw.OutputBlocked),
        ]:
            _NEXT_REPLY[0] = reply
            raised = None
            try:
                await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}], **kwargs)
            except Exception as e:
                raised = e
            check(f"{label} → 抛 {exc.__name__}",
                  isinstance(raised, exc), f"实际={type(raised).__name__ if raised else 'None（没抛）'}")

        print("\n[B2] 正常输出原样返回")
        _NEXT_REPLY[0] = "这是一段足够长的正常回复内容"
        got = await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}])
        check("返回字符串", got == "这是一段足够长的正常回复内容", f"实际={got!r}")

        _NEXT_REPLY[0] = '```json\n{"ok": true, "n": 1,}\n```'
        got = await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}],
                                expect_json=True)
        check("JSON 围栏+尾逗号也能解出 dict", got == {"ok": True, "n": 1}, f"实际={got!r}")

        _NEXT_REPLY[0] = '{"questions": [1, 2]}'
        got = await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}],
                                expect_json=True, json_prefer="array")
        check("要 array 时自动拆包", got == [1, 2], f"实际={got!r}")

        print("\n[B3] on_fail='none' 时返回 None（给有降级方案的调用方）")
        _NEXT_REPLY[0] = ""
        got = await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}],
                                on_fail="none")
        check("空输出返回 None 而不是抛", got is None, f"实际={got!r}")
        # 但默认必须是抛 —— 否则"懒得处理失败"会一路静默到用户面前
        raised = None
        try:
            await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}])
        except gw.OutputBlocked:
            raised = "OutputBlocked"
        check("★ 默认（不传 on_fail）仍然抛", raised == "OutputBlocked", f"实际={raised}")

        print("\n[C] 失败记录不能把一次失败的生成变成异常")
        _NEXT_REPLY[0] = ""
        events.clear()

        async def boom(*a, **kw):
            raise RuntimeError("模拟安全事件库不可达")

        sl.record_event = boom
        raised = None
        try:
            await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}])
        except gw.OutputBlocked as e:
            raised = e
        except Exception as e:
            raised = e
        check("记事件炸了，抛的仍是 OutputBlocked（不是 RuntimeError）",
              isinstance(raised, gw.OutputBlocked), f"实际={raised!r}")
        sl.record_event = fake_record

        print("\n[D] 模型调用失败")
        events.clear()

        async def provider_boom(*a, **kw):
            raise TimeoutError("模拟模型超时")

        gw._call_provider = provider_boom
        raised = None
        try:
            await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}])
        except Exception as e:
            raised = e
        check("抛 GatewayError（不是原始 TimeoutError）",
              isinstance(raised, gw.GatewayError), f"实际={type(raised).__name__}")
        check("带了原因", "TimeoutError" in str(raised) or "超时" in str(raised), f"实际={raised}")
        gw._call_provider = fake_call

        print("\n[E] 配额：用完 → 拒绝；系统故障 → 放行")
        async def quota_full(user_id, kind="generate"):
            return False, 0

        async def quota_boom(user_id, kind="generate"):
            raise RuntimeError("配额库不可达")

        _NEXT_REPLY[0] = "正常内容"
        rep.consume_ai_quota = quota_full
        calls.clear()
        raised = None
        try:
            await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}],
                              user_id="u-1")
        except gw.GatewayError as e:
            raised = e
        check("配额用完 → 抛 GatewayError", isinstance(raised, gw.GatewayError), f"实际={raised!r}")
        check("没有调用模型", len(calls) == 0, f"实际={len(calls)}")

        rep.consume_ai_quota = quota_boom
        calls.clear()
        raised = None
        try:
            await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}],
                              user_id="u-1")
        except Exception as e:
            raised = e
        check("★ 配额系统故障 → 放行（不挡住生成）", raised is None, f"抛了 {raised!r}")
        check("确实调用了模型", len(calls) == 1, f"实际={len(calls)}")

        print("\n[F] provider 路由")
        calls.clear()
        _NEXT_REPLY[0] = "ok"
        await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}], provider="qwen")
        check("qwen → 走 qwen 分支", calls[-1]["provider"] == "qwen")
        await gw.generate(purpose="t", messages=[{"role": "user", "content": "x"}])
        check("默认 → deepseek 分支", calls[-1]["provider"] == "deepseek")

        print("\n[G] ★ 生成审计：每个出口都要留一条，成功也留")
        # 「生成审计」那个后台页面只有这一个数据来源。少记一个出口，
        # 那一类失败就会在页面上凭空消失 —— 而"看起来没有失败"是最危险的假象。

        async def one(**kw):
            """跑一次生成，返回这次产生的审计行（没有则 None）。"""
            audits.clear()
            try:
                await gw.generate(**kw)
            except Exception:
                pass
            return audits[-1] if audits else None

        sw.check_content_safety = lambda t: (True, "")
        rep.consume_ai_quota = quota_ok
        _NEXT_REPLY[0] = "正常输出"

        a = await one(purpose="p_ok", messages=[{"role": "user", "content": "x"}], user_id="u-1")
        check("成功 → status=ok", a and a["status"] == "ok", f"实际={a}")
        check("成功也记 latency", a and a["latency_ms"] is not None, f"实际={a}")
        check("成功记输出长度", a and a["output_chars"] == len("正常输出"), f"实际={a}")

        sw.check_content_safety = lambda t: (False, "命中违禁词")
        a = await one(purpose="p_block", messages=[{"role": "user", "content": "x"}],
                      input_texts={"topic": "坏词"}, user_id="u-1")
        check("入闸拦下 → status=blocked_input", a and a["status"] == "blocked_input", f"实际={a}")
        check("入闸拦下**不记** latency（没调模型）",
              a and a["latency_ms"] is None, f"实际={a}")
        check("入闸拦下记了用户可控文本长度",
              a and a["input_chars"] == len("坏词"), f"实际={a}")

        sw.check_content_safety = lambda t: (True, "")
        _NEXT_REPLY[0] = ""
        a = await one(purpose="p_empty", messages=[{"role": "user", "content": "x"}])
        check("空输出 → status=empty_output", a and a["status"] == "empty_output", f"实际={a}")

        _NEXT_REPLY[0] = "短"
        a = await one(purpose="p_short", messages=[{"role": "user", "content": "x"}], min_length=50)
        check("太短 → status=too_short", a and a["status"] == "too_short", f"实际={a}")

        _NEXT_REPLY[0] = "这不是 JSON"
        a = await one(purpose="p_json", messages=[{"role": "user", "content": "x"}], expect_json=True)
        check("JSON 抠不出 → status=json_parse_failed",
              a and a["status"] == "json_parse_failed", f"实际={a}")

        # provider 抛异常
        async def boom(provider, messages, temperature, model):
            raise RuntimeError("上游 502")

        _orig = gw._call_provider
        gw._call_provider = boom
        try:
            a = await one(purpose="p_err", messages=[{"role": "user", "content": "x"}])
        finally:
            gw._call_provider = _orig
        check("模型调用失败 → status=provider_error",
              a and a["status"] == "provider_error", f"实际={a}")

        # 配额用尽
        async def quota_no(user_id, kind="generate"):
            return False, 0

        rep.consume_ai_quota = quota_no
        a = await one(purpose="p_quota", messages=[{"role": "user", "content": "x"}], user_id="u-1")
        check("配额用尽 → status=quota_denied", a and a["status"] == "quota_denied", f"实际={a}")
        rep.consume_ai_quota = quota_ok

        # 灵敏度：上面每条断言都用了同一个 one()，万一是"读到了上一次的残留"
        # 而不是"本次调用写的"，那些断言就会张冠李戴地全绿。
        # purpose 每条都不一样，用它证明取到的确实是本次那一行。
        audits.clear()
        await gw.generate(purpose="p_isolate_A", messages=[{"role": "user", "content": "x"}])
        p1 = audits[-1]["purpose"]
        audits.clear()
        await gw.generate(purpose="p_isolate_B", messages=[{"role": "user", "content": "x"}])
        p2 = audits[-1]["purpose"]
        check("（灵敏度）审计行跟着本次 purpose 走",
              (p1, p2) == ("p_isolate_A", "p_isolate_B"), f"实际={(p1, p2)}")
        check("（灵敏度）一次生成只写一条审计",
              len(audits) == 1, f"实际={len(audits)} 条")

    finally:
        gw._call_provider = orig_call
        sl.record_event = orig_record
        sw.check_content_safety = orig_check
        rep.consume_ai_quota = orig_consume
        ga.record = orig_audit

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    asyncio.run(main())
