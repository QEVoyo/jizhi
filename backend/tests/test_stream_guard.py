"""
流式输出 · 空 choices 守卫的回归测试（2026-10-11）

背景：两个流式客户端里都写着
    for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content

qwen-flash 从不发空 choices 的块，所以这段一直是对的。
但换模型实测发现：**qwen3.7-flash / qwen3.8-flash 会在流末尾补一个
`choices=[]` 的 usage 块**（qwen3.8-flash 一次回复 23 块，第 23 块就是它）。
取 `choices[0]` 当场 IndexError，整条流断在半截 ——
用户看到的是「说到一半突然没了」，日志里只有一行
`list index out of range`，看不出跟模型有关。

这条测试做三件事：
  1. 有 usage 尾块时，正文必须完整产出、不抛异常
  2. 空 delta / 空 content 的块必须被安静跳过（不能产出空片段）
  3. ★ 证明它不是摆设 —— 同一份输入喂给没有守卫的老写法，必须真的抛
     IndexError。抓不到旧 bug 的断言等于没写。

跑：python tests/test_stream_guard.py
"""
import os
import sys
import types

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

# ⚠️ 审计必须打桩。
#
# 2026-10-16 起 agents/ 的两个客户端每次调用都会写 gen_audit（那是埋点位置）。
# 不打桩的话，**每跑一次本文件就往 ai_generation_audit（生产库）写 5 行**：
# [1][2][3] 各一条 qwen、[4] 两条 deepseek —— 把后台的「AI 调用次数」灌水，
# 而这个数正是那一版要做的功能。当时就是这么发现的：
# 面板上的总数比我记录的多 5，逐文件对账才定位到这里。
#
# 同 test_safety_gateway.py 的 `ga.record = fake_audit`。
from utils import gen_audit as _ga  # noqa: E402


async def _stub_record(**kwargs):
    """只记账不落库 —— 本文件关心的是流式产出，不是审计。"""
    return True


_ga.record = _stub_record

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


# ============================================================
# 假流：复刻 OpenAI 的 chunk 形状（只保留被读到的那几个字段）
# ============================================================
class Delta:
    def __init__(self, content):
        self.content = content


class Choice:
    def __init__(self, content):
        self.delta = Delta(content)


class Chunk:
    """usage 尾块就是 choices=[] 的那种"""

    def __init__(self, content=None, usage_only=False):
        self.choices = [] if usage_only else [Choice(content)]
        self.usage = object() if usage_only else None


def real_stream():
    """qwen3.8-flash 实测形状：若干空 delta → 正文 → 空 choices 的 usage 尾块"""
    return [
        Chunk(""), Chunk(""), Chunk(""),
        Chunk("二分"), Chunk("查找"), Chunk("是一种"),
        Chunk(""), Chunk(""), Chunk(""),
        Chunk(usage_only=True),
    ]


def old_stream():
    """qwen-flash 的形状：没有 usage 尾块"""
    return [Chunk(""), Chunk("你好"), Chunk("呀")]


class FakeCompletions:
    def __init__(self, chunks):
        self._chunks = chunks

    def create(self, **kwargs):
        return iter(self._chunks)


class FakeClient:
    def __init__(self, chunks):
        self.chat = types.SimpleNamespace(completions=FakeCompletions(chunks))


def old_impl(response):
    """修复前逐字照抄的循环 —— 用来证明断言有灵敏度"""
    for chunk in response:
        if chunk.choices[0].delta.content:
            yield chunk.choices[0].delta.content


# ============================================================
def main():
    import agents.qwen_client as qc
    import agents.llm_client as lc

    print("\n[1] qwen_client.call_qwen_stream 带 usage 尾块")
    orig = qc._client
    qc._client = lambda: FakeClient(real_stream())
    try:
        out = "".join(qc.call_qwen_stream([{"role": "user", "content": "x"}]))
        check("不抛异常且正文完整", out == "二分查找是一种", f"实际={out!r}")
    except Exception as e:
        check("不抛异常且正文完整", False, f"{type(e).__name__}: {e}")
    finally:
        qc._client = orig

    print("\n[2] qwen_client.call_qwen_stream 无尾块（老模型形状，不能回归）")
    qc._client = lambda: FakeClient(old_stream())
    try:
        out = "".join(qc.call_qwen_stream([{"role": "user", "content": "x"}]))
        check("原行为不变", out == "你好呀", f"实际={out!r}")
    except Exception as e:
        check("原行为不变", False, f"{type(e).__name__}: {e}")
    finally:
        qc._client = orig

    print("\n[3] 不产出空片段（空 delta 必须被跳过）")
    qc._client = lambda: FakeClient(real_stream())
    try:
        parts = list(qc.call_qwen_stream([{"role": "user", "content": "x"}]))
        check("无空串片段", all(p for p in parts), f"实际={parts!r}")
    except Exception as e:
        check("无空串片段", False, f"{type(e).__name__}: {e}")
    finally:
        qc._client = orig

    print("\n[4] llm_client 的两个流式接口同样守得住")
    for fname in ("call_llm_stream", "call_llm_vision_stream"):
        fn = getattr(lc, fname)
        orig_openai = lc.OpenAI
        lc.OpenAI = lambda *a, **k: FakeClient(real_stream())
        try:
            if fname == "call_llm_stream":
                out = "".join(fn([{"role": "user", "content": "x"}]))
            else:
                out = "".join(fn("data:image/png;base64,AAAA", "描述"))
            check(f"{fname} 不抛异常且正文完整", out == "二分查找是一种", f"实际={out!r}")
        except Exception as e:
            check(f"{fname} 不抛异常且正文完整", False, f"{type(e).__name__}: {e}")
        finally:
            lc.OpenAI = orig_openai

    print("\n[5] ★ 灵敏度：同一份输入喂给修复前的老写法，必须真的炸")
    try:
        list(old_impl(real_stream()))
        check("老写法确实会抛 IndexError", False, "它居然没抛 —— 说明这条测试抓不到这个 bug")
    except IndexError:
        check("老写法确实会抛 IndexError", True)
    except Exception as e:
        check("老写法确实会抛 IndexError", False, f"抛的是 {type(e).__name__}，不是 IndexError")

    print(f"\n{'=' * 46}\n通过 {len(PASS)} 项，失败 {len(FAIL)} 项")
    if FAIL:
        for f in FAIL:
            print(f"  ✗ {f}")
        sys.exit(1)
    print("全部通过")


if __name__ == "__main__":
    main()
