"""结构化过题 payload 落库 · 回归测试（2026-12-06）

锁住：
  · 正常路径：xiaoji_messages insert 带 payload
    （type=step_eval / 4 steps / answer / knowledge_points）；
  · 旧库没有 payload 列（insert 被拒）→ 回退纯文本再插一次，聊天不受影响；
  · 全程 fake 模型与 fake HTTP，不消耗额度、不连真实数据库。

跑：python tests/test_eval_steps_payload.py
"""
import asyncio
import io
import json
import os
import sys
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

import routers.community.xiaoji as xj

MODEL_RAW = json.dumps({
    "read": {"summary": "看清题意", "content": "主语是 He，考三单变化"},
    "solve": {"summary": "看主语", "content": "第三人称单数动词加 s"},
    "verify": {"summary": "代回", "content": "He goes 正确"},
    "explain": {"summary": "收束", "content": "一般现在时三单用 goes"},
    "answer": "B",
    "knowledge_points": ["三单变化"],
    "reply": "关键看主语是不是第三人称单数。",
}, ensure_ascii=False)

QUESTION = {
    "title": "三单变化测试题",
    "question_content": "He ___ to school every day. A. go  B. goes",
    "question_type": "choice",
    "difficulty_score": 3,
    "answer": "B",
    "explanation": "主语 He 是第三人称单数。",
}

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class _Resp:
    def __init__(self, status_code=200, data=None):
        self.status_code = status_code
        self._data = data

    def json(self):
        return self._data


class _FakeClient:
    """只记录 POST，不联网；GET profiles 返回空列表。"""

    posts = []
    fail_payload_once = False

    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, url, headers=None, params=None):
        return _Resp(200, [])

    async def post(self, url, headers=None, json=None):
        body = dict(json or {})
        _FakeClient.posts.append(body)
        if _FakeClient.fail_payload_once and "payload" in body:
            _FakeClient.fail_payload_once = False
            return _Resp(400, {"message": "column payload does not exist"})
        return _Resp(201, None)


def run_case(fail_payload_once=False):
    _FakeClient.posts = []
    _FakeClient.fail_payload_once = fail_payload_once
    with mock.patch.object(xj, "call_qwen", lambda *a, **kw: MODEL_RAW), \
            mock.patch.object(xj.httpx, "AsyncClient", _FakeClient):
        out = asyncio.run(xj.xiaoji_evaluate_question_steps(
            user_id="u-test",
            data={"question": QUESTION},
            current_user="u-test",
        ))
    return out, list(_FakeClient.posts)


def main():
    print('A. 正常路径：payload 随消息落库')
    out, posts = run_case()
    check('四步齐全', [s['title'] for s in out['steps']] ==
          ['读取题目', '做题中', '验证答案', '整理解析'], str(out['steps']))
    check('只插一条助手消息', len(posts) == 1, str(len(posts)))
    if posts:
        body = posts[0]
        payload = body.get('payload') or {}
        check('insert 带 payload', bool(payload), str(body.keys()))
        check('payload 类型', payload.get('type') == 'step_eval', str(payload.get('type')))
        check('payload 四步', len(payload.get('steps') or []) == 4,
              str(len(payload.get('steps') or [])))
        check('payload 答案', payload.get('answer') == 'B', str(payload.get('answer')))
        check('payload 知识点', payload.get('knowledge_points') == ['三单变化'],
              str(payload.get('knowledge_points')))
        check('消息文本 = reply', body.get('content') == out['reply'], str(body.get('content')))
        check('kind/is_evaluation', body.get('kind') == 'evaluate'
              and body.get('is_evaluation') is True, str(body))

    print('B. 旧库无 payload 列：回退纯文本')
    out, posts = run_case(fail_payload_once=True)
    check('插了两次', len(posts) == 2, str(len(posts)))
    if len(posts) == 2:
        check('第一次带 payload', 'payload' in posts[0], str(posts[0].keys()))
        check('回退不带 payload', 'payload' not in posts[1], str(posts[1].keys()))
        check('两次文本一致', posts[0].get('content') == posts[1].get('content') == out['reply'],
              str(posts))

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
