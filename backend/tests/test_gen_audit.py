"""AI 生成审计 · 埋点回归测试（2026-10-16）

守的是一整类问题：**调用次数统计漏记或者重复记**。
这两种错误都不会报错，只会让后台那个数字悄悄偏掉 —— 而偏掉的统计
比没有统计更危险（本项目反复吃过的亏）。

  [A] record_soon：同步入口在有/无事件循环两种情况下都要能落库
  [B] handled_by_caller：走安全网关的调用**不能**被记两遍
  [C] note_ok / note_fail 记的字段对不对（耗时、输出长度、错误摘要）
  [D] 7 个客户端函数的埋点接线：
      成功记 ok、抛异常记 provider_error 后**照常上抛**、流式跑完才记、
      消费方中途断开也要记（模型那边已经烧过 token）
  [E] 埋点永远不能改变调用方看到的行为 —— 连审计自己炸了也不能

跑：python tests/test_gen_audit.py
"""
import asyncio
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + str(detail)) if detail and not cond else ''}")


from utils import gen_audit as A  # noqa: E402


class Recorder:
    """假的落库端 —— 把所有 record 调用收集起来。"""

    def __init__(self):
        self.rows = []

    async def __call__(self, **kw):
        self.rows.append(kw)
        return True

    def last(self):
        return self.rows[-1] if self.rows else None

    def by_status(self, status):
        return [r for r in self.rows if r.get("status") == status]


# ── 假的 OpenAI ──────────────────────────────────────────────────────────
class _Obj:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def _chunk(text):
    return _Obj(choices=[_Obj(delta=_Obj(content=text))])


def _empty_chunk():
    """流末尾那个 choices 为空的 usage 块（千问实测会发）。"""
    return _Obj(choices=[])


def _resp(text):
    return _Obj(choices=[_Obj(message=_Obj(content=text))])


def fake_openai(mode, exc=None, text="你好"):
    """造一个假的 OpenAI 类。mode: ok / raise / stream / stream_raise"""
    class _Completions:
        def create(self, **kw):
            if exc is not None:
                raise exc
            if kw.get("stream"):
                def gen():
                    yield _chunk(text)
                    yield _empty_chunk()      # 必须被跳过，不能把流打断
                    yield _chunk("世界")
                return gen()
            return _resp(text)

    class _Chat:
        completions = _Completions()

    class FakeOpenAI:
        def __init__(self, **kw):
            self.chat = _Chat()

    return FakeOpenAI


def main():
    print("=" * 64)
    print("AI 生成审计 · 埋点回归测试")
    print("=" * 64)

    orig_record = A.record

    try:
        # ── [A] record_soon ──────────────────────────────────────────
        print("\n[A] record_soon：同步入口，有/无事件循环两种场景")
        rec = Recorder()
        A.record = rec

        async def in_loop():
            A.record_soon(purpose="t", status=A.STATUS_OK)
            # 有 loop 时走 create_task —— 立刻返回，此时还没写
            immediate = len(rec.rows)
            await asyncio.sleep(0.05)
            return immediate

        immediate = asyncio.run(in_loop())
        check("有 loop 时不阻塞（调用完立刻返回）", immediate == 0, f"实际已写 {immediate} 条")
        check("★ 稍后确实写进去了", len(rec.rows) == 1, f"实际 {len(rec.rows)} 条")

        # 关键场景：asyncio.to_thread 的工作线程里**没有事件循环**
        rec.rows.clear()
        err = []

        def worker():
            try:
                A.record_soon(purpose="t", status=A.STATUS_OK)
            except BaseException as e:      # noqa: BLE001
                err.append(e)

        async def via_to_thread():
            await asyncio.to_thread(worker)

        asyncio.run(via_to_thread())
        check("★ to_thread 工作线程里不抛异常", not err, err)
        check("★ 工作线程里也写进去了（asyncio.run 兜底）", len(rec.rows) == 1,
              f"实际 {len(rec.rows)} 条")

        # ── [B] handled_by_caller ───────────────────────────────────
        print("\n[B] ★ handled_by_caller：走网关的调用不能被记两遍")
        rec.rows.clear()

        async def suppressed():
            with A.handled_by_caller():
                A.note_ok(provider="p", model="m", purpose="t",
                          started=time.perf_counter(), output="x" * 5)
                A.note_fail(provider="p", model="m", purpose="t",
                            started=time.perf_counter(), error=RuntimeError("x"))
            await asyncio.sleep(0.05)

        asyncio.run(suppressed())
        check("★ 屏蔽期间 note_ok / note_fail 都不写", not rec.rows,
              f"实际写了 {len(rec.rows)} 条")

        # 反面对照：不屏蔽时必须写 —— 否则上面可能只是"本来就不写"
        async def not_suppressed():
            A.note_ok(provider="p", model="m", purpose="t",
                      started=time.perf_counter(), output="x" * 5)
            await asyncio.sleep(0.05)

        asyncio.run(not_suppressed())
        check("（对照）不屏蔽时会写", len(rec.rows) == 1, f"实际 {len(rec.rows)} 条")

        print("\n[B2] 屏蔽是**上下文局部**的，不能泄漏到别处")
        async def leak_check():
            with A.handled_by_caller():
                pass
            A.note_ok(provider="p", model="m", purpose="t",
                      started=time.perf_counter(), output="abc")
            await asyncio.sleep(0.05)

        rec.rows.clear()
        asyncio.run(leak_check())
        check("★ 出了 with 就该恢复记录", len(rec.rows) == 1, f"实际 {len(rec.rows)} 条")

        # ── [C] note_ok / note_fail 的字段 ──────────────────────────
        print("\n[C] note_ok / note_fail 记的字段")

        async def field_check():
            t0 = time.perf_counter() - 0.25          # 假装跑了 250ms
            A.note_ok(provider="deepseek", model="m1", purpose="question_gen",
                      started=t0, output="a" * 42)
            A.note_fail(provider="qwen", model="m2", purpose="chat",
                        started=t0, error=ValueError("boom"))
            await asyncio.sleep(0.05)

        rec.rows.clear()
        asyncio.run(field_check())
        check("写了两条", len(rec.rows) == 2, f"实际 {len(rec.rows)}")
        ok_row = rec.by_status(A.STATUS_OK)[0] if rec.by_status(A.STATUS_OK) else {}
        fail_row = rec.by_status(A.STATUS_PROVIDER_ERROR)[0] if rec.by_status(A.STATUS_PROVIDER_ERROR) else {}
        check("ok 条：output_chars = 42", ok_row.get("output_chars") == 42, ok_row)
        check("ok 条：latency 约等于 250ms（>=200）",
              (ok_row.get("latency_ms") or 0) >= 200, ok_row.get("latency_ms"))
        check("ok 条：purpose / provider / model 都在",
              (ok_row.get("purpose"), ok_row.get("provider"), ok_row.get("model"))
              == ("question_gen", "deepseek", "m1"), ok_row)
        check("fail 条：状态是 provider_error", fail_row.get("status") == A.STATUS_PROVIDER_ERROR)
        check("fail 条：detail 里有异常类型和消息",
              "ValueError" in (fail_row.get("detail") or {}).get("error", ""),
              fail_row.get("detail"))

        async def emit_empty():
            A.note_ok(provider="p", model="m", purpose="t",
                      started=time.perf_counter(), output="")
            await asyncio.sleep(0.05)

        rec.rows.clear()
        asyncio.run(emit_empty())
        check("空输出记成 None 而不是 0（0 会被当成「模型返回了空字符串」）",
              rec.rows and rec.rows[0].get("output_chars") is None,
              rec.rows[0] if rec.rows else "一条都没写")

        # ── [D] 客户端接线 ──────────────────────────────────────────
        print("\n[D] 客户端埋点接线（假 OpenAI，不打真模型）")
        import agents.llm_client as L
        import agents.qwen_client as Q

        orig_openai_L, orig_openai_Q = L.OpenAI, Q.OpenAI

        def run_llm(mode, exc=None, consume=None):
            """**同步**函数 —— 客户端本来就是同步的，跟真实调用方式一致。"""
            L.OpenAI = fake_openai(mode, exc)
            rec.rows.clear()
            try:
                if consume == "stream":
                    return list(L.call_llm_stream([{"role": "user", "content": "hi"}],
                                                  purpose="unit_test"))
                return L.call_llm([{"role": "user", "content": "hi"}], purpose="unit_test")
            finally:
                L.OpenAI = orig_openai_L

        try:
            out = asyncio.run(_drive(lambda: run_llm("ok")))
            check("call_llm 正常返回内容", out == "你好", out)
            check("★ call_llm 记了一条 ok",
                  len(rec.by_status(A.STATUS_OK)) == 1,
                  [r.get("status") for r in rec.rows])
            check("★ purpose 透传下去了",
                  rec.by_status(A.STATUS_OK)[0].get("purpose") == "unit_test",
                  rec.last())
            check("provider 记成 deepseek",
                  rec.by_status(A.STATUS_OK)[0].get("provider") == "deepseek")

            print("\n[D2] ★ 失败要记账**并且照常上抛**，不能把异常吞掉")
            rec.rows.clear()
            raised = None
            try:
                asyncio.run(_drive(lambda: run_llm("raise", ValueError("模型挂了"))))
            except BaseException as e:          # noqa: BLE001
                raised = e
            check("★ 异常照常上抛（埋点不改变调用方行为）",
                  isinstance(raised, ValueError), repr(raised))
            check("★ 同时记了一条 provider_error",
                  len(rec.by_status(A.STATUS_PROVIDER_ERROR)) == 1,
                  [r.get("status") for r in rec.rows])

            print("\n[D3] 流式：跑完才记，且要跳过末尾的空 choices 块")
            rec.rows.clear()
            got = asyncio.run(_drive(lambda: run_llm("stream", consume="stream")))
            check("流式产出拼接正确（空 choices 块没打断）", "".join(got) == "你好世界", got)
            check("★ 流式记了一条 ok", len(rec.by_status(A.STATUS_OK)) == 1,
                  [r.get("status") for r in rec.rows])
            check("output_chars = 全文长度 4",
                  rec.by_status(A.STATUS_OK)[0].get("output_chars") == 4,
                  rec.last())

            print("\n[D4] ★ 消费方中途断开也要记（模型那边已经烧过 token）")
            rec.rows.clear()

            async def abandon():
                gen = L.call_llm_stream([{"role": "user", "content": "hi"}],
                                        purpose="unit_test")
                first = next(gen)
                gen.close()          # 模拟用户切页面
                await asyncio.sleep(0.05)
                return first

            L.OpenAI = fake_openai("stream")
            try:
                first = asyncio.run(abandon())
            finally:
                L.OpenAI = orig_openai_L
            check("拿到了第一段", first == "你好", first)
            aborted = rec.by_status(A.STATUS_OK)
            check("★ 提前断开仍然记了一条", len(aborted) == 1,
                  [r.get("status") for r in rec.rows])
            check("★ 并且标了 aborted",
                  bool(aborted) and (aborted[0].get("detail") or {}).get("aborted") is True,
                  aborted[0].get("detail") if aborted else None)

            print("\n[D5] 千问侧同样接线")
            Q.OpenAI = fake_openai("ok", text="千问答")
            rec.rows.clear()
            try:
                q = Q.call_qwen([{"role": "user", "content": "hi"}], purpose="unit_test")
            finally:
                Q.OpenAI = orig_openai_Q
            check("call_qwen 正常返回", q == "千问答", q)
            check("★ 记了一条 ok 且 provider=qwen",
                  len(rec.by_status(A.STATUS_OK)) == 1
                  and rec.by_status(A.STATUS_OK)[0].get("provider") == "qwen",
                  [r.get("provider") for r in rec.rows])

            print("\n[D6] 7 个函数都带 purpose 参数（漏一个就是一条盲区）")
            import inspect
            for fn in (L.call_llm, L.call_llm_stream, L.call_llm_vision, L.call_llm_vision_stream,
                       Q.call_qwen, Q.call_qwen_stream, Q.call_qwen_vision):
                check(f"{fn.__module__.split('.')[-1]}.{fn.__name__} 有 purpose",
                      "purpose" in inspect.signature(fn).parameters)

        finally:
            L.OpenAI, Q.OpenAI = orig_openai_L, orig_openai_Q

        # ── [E] 埋点自己炸了不能影响调用方 ──────────────────────────
        print("\n[E] ★ 审计自身出错绝不能影响生成")

        async def boom(**kw):
            raise RuntimeError("审计后端炸了")

        orig_boom = A.record
        A.record = boom
        try:
            L.OpenAI = fake_openai("ok", text="照常返回")
            try:
                out = L.call_llm([{"role": "user", "content": "hi"}])
                check("★ record 抛异常时 call_llm 照样返回值", out == "照常返回", out)
            except BaseException as e:          # noqa: BLE001
                check("★ record 抛异常时 call_llm 照样返回值", False,
                      f"被带崩了：{type(e).__name__}: {e}")
            finally:
                L.OpenAI = orig_openai_L
        finally:
            A.record = orig_boom

        # ── [F] 覆盖率登记表 ────────────────────────────────────────
        print("\n[F] 入口覆盖率登记表")
        cov = A.entry_point_coverage()
        check("有 migrated / total 两个键", set(cov) == {"migrated", "total"}, cov)
        check("migrated <= total", cov["migrated"] <= cov["total"], cov)
        check("★ 全部入口都已接入（migrated == total）",
              cov["migrated"] == cov["total"], cov)
        check("★ 那个数不是凭空来的 —— 登记表里确实有 7 条",
              cov["total"] == len(A.AI_ENTRY_POINTS) == 7, A.AI_ENTRY_POINTS)
        # 死代码不能登记：登记了会把分母撑大，"已接入 N/M" 看着比实际差。
        check("★ 讯飞 TTS（无人调用的死代码）没有被登记进去",
              not any("xunfei_tts" in k for k in A.AI_ENTRY_POINTS), list(A.AI_ENTRY_POINTS))
        check("语音那三条确实在里面",
              all(k in A.AI_ENTRY_POINTS for k in
                  ("xunfei_asr", "qwen_tts", "qwen_realtime_call")),
              list(A.AI_ENTRY_POINTS))

        # ── [G] 不走 openai SDK 的那三条 ────────────────────────────
        print("\n[G] 语音链路埋点（websocket / 私有协议，agents 那层够不着）")
        import utils.qwen_tts_client as T
        import utils.xunfei_client as X

        print("\n[G1] ★ TTS：没真调服务的失败**不能**记成 AI 调用")
        # 「旁白为空」「websocket-client 没装」这些 return 根本没碰到云端，
        # 记进去就是把调用次数灌水 —— 用一个 called 标志挡住（见那个文件）。
        rec.rows.clear()
        T.get_tts_audio("")                       # 文本为空 → 提前返回
        T.get_tts_audio("😀😀")                   # 去 emoji 后为空 → 提前返回
        asyncio.run(_drain())
        check("★ 空文本 / 全是 emoji：一条都不记", not rec.rows,
              [r.get("detail") for r in rec.rows])

        print("\n[G2] TTS：真的连了服务，成功要记 ok 且带字数")
        import websocket as _wsmod
        orig_conn = _wsmod.create_connection

        class _FakeTTSWs:
            def __init__(self, frames):
                self._frames = list(frames)
            def send(self, *_a, **_k):
                pass
            def settimeout(self, *_a, **_k):
                pass
            def recv(self):
                if self._frames:
                    return self._frames.pop(0)
                raise RuntimeError("closed")
            def close(self):
                pass

        import json as _json
        fin = _json.dumps({"header": {"event": "task-finished"}})
        try:
            _wsmod.create_connection = lambda *a, **k: _FakeTTSWs([b"MP3DATA", fin])
            rec.rows.clear()
            audio = T.get_tts_audio("你好世界", purpose="unit_test")
            asyncio.run(_drain())
            check("拿到音频", audio == b"MP3DATA", audio)
            ok = rec.by_status(A.STATUS_OK)
            check("★ 记了一条 ok", len(ok) == 1, [r.get("status") for r in rec.rows])
            check("★ input_chars = 送去合成的字数 4", ok and ok[0].get("input_chars") == 4,
                  ok[0] if ok else None)
            check("音频字节数进 detail（不与 output_chars 的字符数量纲混用）",
                  ok and (ok[0].get("detail") or {}).get("audio_bytes") == 7,
                  ok[0].get("detail") if ok else None)
            check("provider=qwen / model 是那个 TTS 模型",
                  ok and ok[0].get("provider") == "qwen"
                  and ok[0].get("model") == T.QWEN_TTS_MODEL,
                  ok[0] if ok else None)

            print("\n[G3] TTS：连上了但服务端报错 / 没吐音频")
            _wsmod.create_connection = lambda *a, **k: _FakeTTSWs([fin])   # 一帧音频都没有
            rec.rows.clear()
            out = T.get_tts_audio("你好", purpose="unit_test")
            asyncio.run(_drain())
            check("返回 None", out is None, out)
            check("★ 记为 empty_output（不是 ok，也不是 provider_error）",
                  len(rec.by_status(A.STATUS_EMPTY_OUTPUT)) == 1,
                  [r.get("status") for r in rec.rows])

            print("\n[G4] ★ ASR：参数问题不能记成 AI 调用")
            rec.rows.clear()
            X.XunfeiClient().speech_to_text(b"", "wav")     # 空音频 → 提前返回
            asyncio.run(_drain())
            check("★ 空音频：一条都不记", not rec.rows,
                  [r.get("detail") for r in rec.rows])

            print("\n[G5] ASR：真的连了讯飞，要记 ok 且 provider=xunfei")
            # 假 ws：直接喂一帧识别结果 + status=2 收尾
            # ⚠️ pgs 必须是 "rpl" —— 讯飞的解析只在动态修正的最后一帧
            #    （pgs="rpl"）才把它当成完整文本，缺了它 final_text 一直是空，
            #    调用方拿到 None 却看不出为什么。
            def _asr_frame(text):
                return _json.dumps({
                    "code": 0,
                    "data": {"status": 2, "result": {"pgs": "rpl",
                             "ws": [{"cw": [{"w": ch}]} for ch in text]}},
                })

            class _FakeASRWs:
                def __init__(self):
                    self._frames = [_asr_frame("你好")]
                def send(self, *_a, **_k):
                    pass
                def settimeout(self, *_a, **_k):
                    pass
                def recv(self):
                    if self._frames:
                        return self._frames.pop(0)
                    raise _wsmod.WebSocketTimeoutException("done")
                def close(self):
                    pass

            orig_ws_module = X._ws_module
            X._ws_module = lambda: _wsmod
            _wsmod.create_connection = lambda *a, **k: _FakeASRWs()
            try:
                rec.rows.clear()
                text = X.XunfeiClient().speech_to_text(b"\x00\x01" * 800, "raw",
                                                       purpose="unit_test")
            finally:
                X._ws_module = orig_ws_module
                _wsmod.create_connection = orig_conn
            asyncio.run(_drain())
            check("识别出文本", text == "你好", text)
            ok = rec.by_status(A.STATUS_OK)
            check("★ 记了一条 ok", len(ok) == 1, [r.get("status") for r in rec.rows])
            check("provider=xunfei / model=iat",
                  ok and ok[0].get("provider") == "xunfei" and ok[0].get("model") == "iat",
                  ok[0] if ok else None)
            check("识别出的字数进了 output_chars",
                  ok and ok[0].get("output_chars") == 2, ok[0] if ok else None)

        finally:
            _wsmod.create_connection = orig_conn

    finally:
        A.record = orig_record

    print(f"\n{'=' * 64}")
    print(f"通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    for f in FAIL:
        print(f"  ✗ {f}")
    print("=" * 64)
    return 1 if FAIL else 0


async def _drive(fn):
    """在事件循环里跑一个同步函数（客户端都是同步的）。

    故意用 to_thread —— 和网关调用它们的方式一致，也顺带覆盖
    「工作线程里没有事件循环」那条路径。
    """
    return await asyncio.to_thread(fn)


async def _drain():
    """给 create_task 派出去的审计一点时间。

    在**没有** loop 的同步上下文里 record_soon 走 asyncio.run，是同步写完才返回的；
    这一步是给「恰好在 loop 里调」的情况兜底，空转一下而已。
    """
    await asyncio.sleep(0.05)


if __name__ == "__main__":
    sys.exit(main())
