"""运行事件流 · 回归测试（2026-12-02）

锁住四件事：
  · 没有绑定 run 时是 no-op；
  · 绑定后按顺序入队，run_id / node_key / agent_key 正确；
  · 子任务继承 run 上下文；
  · 超长 payload 截断，sink 失败不把异常抛给调用方。

跑：python tests/test_run_events.py
"""
import asyncio
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from agents.runtime import events

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


async def main_async():
    got = []

    async def sink(batch):
        got.extend(batch)

    events.reset_for_tests()
    events.set_sink(sink)

    print('A. 没有绑定 run 时是 no-op')
    ok = events.emit_nowait("run/start", {})
    check('未绑定不入队', ok is False)
    await events.flush(0.2)
    check('sink 没收到', got == [], str(got))

    print('B. 绑定 run 后按顺序入队，子任务继承')
    token = events.bind_run('run-1')
    check('current_run_id', events.current_run_id() == 'run-1')
    events.emit_nowait('run/start', {'workflow_key': 'question_gen'})

    async def child():
        events.emit_nowait('step/start', {'node': 'plan'},
                           node_key='plan', agent_key='planner')

    await asyncio.create_task(child())
    events.emit_nowait('step/end', {'status': 'completed'}, node_key='plan')
    await events.flush(2.0)
    check('3 条事件', len(got) == 3, str([e['type'] for e in got]))
    check('顺序正确',
          [e['type'] for e in got] == ['run/start', 'step/start', 'step/end'],
          str([e['type'] for e in got]))
    check('run_id 一致', all(e['run_id'] == 'run-1' for e in got))
    check('node/agent 正确',
          got[1]['node_key'] == 'plan' and got[1]['agent_key'] == 'planner')
    events.unbind(token)
    check('解绑后 current_run_id 为空', events.current_run_id() is None)

    print('C. 长文本与长列表截断')
    got.clear()
    token = events.bind_run('run-2')
    events.emit_nowait('model/call', {
        'text': 'x' * 10000,
        'nested': {'a': list(range(100))},
    })
    events.unbind(token)
    await events.flush(2.0)
    text = got[0]['payload']['text']
    check('长文本截断', len(text) < 10000 and text.endswith('(truncated)'))
    check('长列表截断', len(got[0]['payload']['nested']['a']) <= 51,
          str(len(got[0]['payload']['nested']['a'])))

    print('D. sink 异常不抛给调用方')
    async def bad_sink(batch):
        raise RuntimeError('boom')

    events.set_sink(bad_sink)
    got.clear()
    token = events.bind_run('run-3')
    events.emit_nowait('run/start', {})
    events.unbind(token)
    try:
        await events.flush(2.0)
        check('flush 不抛异常', True)
    except Exception as e:
        check('flush 不抛异常', False, str(e))

    print('E. 模型调用事件（同步线程 → 主循环）')
    from utils import llm_usage

    class Usage:
        prompt_tokens = 1000
        completion_tokens = 500
        prompt_cache_hit_tokens = 600
        prompt_cache_miss_tokens = 400
        reasoning_tokens = 200

    async def sink2(batch):
        got.extend(batch)

    events.set_sink(sink2)
    got.clear()
    token = events.bind_run('run-4')
    utok = llm_usage.start()
    await asyncio.to_thread(
        llm_usage.add, 'deepseek', 'deepseek-flash', Usage())
    usage = llm_usage.stop(utok)
    events.unbind(token)
    await events.flush(2.0)
    model_events = [e for e in got if e['type'] == 'model/call']
    check('model/call 1 条', len(model_events) == 1, str(got))
    if model_events:
        p = model_events[0]['payload']
        check('cache 字段带入事件',
              p['cache_hit_tokens'] == 600 and p['cache_miss_tokens'] == 400,
              str(p))
        check('reasoning tokens 带入事件',
              p['reasoning_tokens'] == 200, str(p))
        check('cost 已计算', p['cost'] > 0, str(p))
    check('usage 汇总 cache',
          usage['cache_hit_tokens'] == 600
          and usage['cache_miss_tokens'] == 400, str(usage))
    check('usage 汇总 reasoning',
          usage['reasoning_tokens'] == 200, str(usage))
    check('usage 明细保留', len(usage['details']) == 1, str(usage))

    print('F. 思考事件默认只存预览')
    got.clear()
    token = events.bind_run('run-5')
    events.emit_thinking('deepseek', 'deepseek-flash', 'plan', '想' * 1200)
    events.unbind(token)
    await events.flush(2.0)
    thought = [e for e in got if e['type'] == 'model/thinking']
    check('model/thinking 1 条', len(thought) == 1, str(got))
    if thought:
        p = thought[0]['payload']
        check('preview 截到 500 字', len(p['preview']) == 500, str(len(p['preview'])))
        check('hash 12 位', len(p['hash']) == 12, str(p['hash']))
        check('默认不落全文', p['reasoning'] == '', str(p['reasoning']))
        check('字数记录', p['chars'] == 1200, str(p['chars']))

    print('G. 上下文压缩事件')
    got.clear()
    token = events.bind_run('run-6')
    ok_empty = events.emit_context_compacted({"dropped": [], "sections": []})
    events.emit_context_compacted({
        "total_tokens": 100, "max_tokens": 8000,
        "dropped": [{"name": "memory", "reason": "budget"}],
        "sections": [
            {"name": "task", "tokens": 50, "quota": 40,
             "trimmed": True, "kept": True},
            {"name": "system", "tokens": 30, "quota": None,
             "trimmed": False, "kept": True},
        ],
    }, agent_key='planner', purpose='plan', node_key='plan')
    events.unbind(token)
    await events.flush(2.0)
    comp = [e for e in got if e['type'] == 'context/compacted']
    check('无裁剪不发事件', ok_empty is False)
    check('有裁剪发 1 条', len(comp) == 1, str(got))
    if comp:
        p = comp[0]['payload']
        check('压缩事件带宽限期/token',
              p['total_tokens'] == 100 and p['max_tokens'] == 8000, str(p))
        check('压缩事件带 dropped/trimmed',
              len(p['dropped']) == 1 and len(p['trimmed']) == 1
              and p['trimmed'][0]['name'] == 'task', str(p))
        check('压缩事件 node/agent',
              comp[0]['node_key'] == 'plan'
              and comp[0]['agent_key'] == 'planner', str(comp[0]))

    await events.shutdown()
    events.reset_for_tests()


def main():
    asyncio.run(main_async())
    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
