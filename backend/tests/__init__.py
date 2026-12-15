"""
后端回归测试。跑法（没有 runner，逐文件跑）：

    cd project1/backend
    ../../.venv/Scripts/python.exe tests/test_xxx.py

每个文件自带 PASS/FAIL 汇总，失败时退出码非 0。

⚠️⚠️ 写测试前先看这条：**打了真外部服务的地方必须打桩。**
    测试跑的是生产代码、用的是生产 .env —— 没打桩就会真的调用模型、
    真的写生产库。已经栽过一次：

      · utils/gen_audit.record   不打桩 → 每次跑就往生产库的
                                 ai_generation_audit 写测试数据，
                                 把后台「AI 调用次数」灌水。
                                 涉及 agents/llm_client.py、
                                 agents/qwen_client.py 的一切调用。
                                 打桩写法见 test_safety_gateway.py /
                                 test_stream_guard.py。
      · utils/safety_gateway._call_provider  同上，不打桩会真的打模型。

    通用做法（模块顶部，别等到出错才加）：

        from utils import gen_audit as _ga
        async def _stub(**kw): return True
        _ga.record = _stub

    判断标准很简单：**这段代码在生产上会不会产生副作用？会，就打桩。**
"""
