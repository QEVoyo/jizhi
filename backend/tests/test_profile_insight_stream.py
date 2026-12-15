"""维度宇宙 AI 洞见 · 流式接口回归（2026-12-06）

锁住：
  · POST /evaluation/profile-insight-stream 能按块返回文本；
  · 取数失败/无数据时仍返回兜底正文，不把异常抛给前端；
  · 不连真实 Supabase / 不调真实模型。

跑：python tests/test_profile_insight_stream.py
"""
import io
import os
import sys
from unittest.mock import AsyncMock, patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from fastapi import FastAPI
from fastapi.testclient import TestClient

import routers.evaluation as evaluation

PASS = []
FAIL = []


def check(name, cond, detail=""):
    (PASS if cond else FAIL).append(name)
    print(f"  {'✓' if cond else '✗'} {name}{('  — ' + detail) if detail and not cond else ''}")


class _Resp:
    status_code = 200

    def json(self):
        return []


class _FakeClient:
    def __init__(self, *args, **kwargs):
        pass

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    async def get(self, *args, **kwargs):
        return _Resp()


def _app():
    app = FastAPI()
    app.include_router(evaluation.router)
    app.dependency_overrides[evaluation.get_current_user] = lambda: "u-test"
    return app


def _post(ov, stream_fn):
    app = _app()
    with patch.object(evaluation, "_build_overview", AsyncMock(return_value=ov)), \
            patch.object(evaluation, "call_llm_stream", stream_fn), \
            patch.object(evaluation.httpx, "AsyncClient", _FakeClient):
        with TestClient(app) as client:
            return client.post(
                "/evaluation/profile-insight-stream",
                json={"user_id": "u-test"},
            )


def main():
    print('A. 正常流式')
    ov = {
        "mastery": {
            "avg_mastery": 68,
            "topic_list": [
                {"topic": "时态综合", "score": 90},
                {"topic": "三单变化", "score": 40},
            ],
            "mistakes": {"total": 7, "conquered_rate": 43},
        },
        "rhythm": {"active_days": 40, "current_streak": 3},
    }

    def stream_ok(messages, temperature=0.7, purpose="unknown"):
        yield "实时"
        yield "洞察"

    res = _post(ov, stream_ok)
    check('状态 200', res.status_code == 200, str(res.status_code))
    check('拼起来是完整文本', res.text == "实时洞察", res.text)

    print('B. 模型失败 → 兜底文本')
    def stream_fail(messages, temperature=0.7, purpose="unknown"):
        yield "开头"
        raise RuntimeError("boom")

    res = _post(ov, stream_fail)
    check('仍 200', res.status_code == 200, str(res.status_code))
    check('保留已出字 + 兜底', "开头" in res.text and "暂时没能生成" in res.text, res.text[:80])

    print('C. 取数失败 → 空数据也能返回')
    res = _post({}, stream_ok)
    check('空数据 200', res.status_code == 200, str(res.status_code))
    check('仍有正文', "实时洞察" in res.text, res.text)

    print(f'\nPASS {len(PASS)} / FAIL {len(FAIL)}')
    return 0 if not FAIL else 1


if __name__ == '__main__':
    raise SystemExit(main())
