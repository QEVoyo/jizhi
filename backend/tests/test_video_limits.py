"""
视频分析限额回归测试（2026-10-17）

只测「拒绝路径」——不碰模型、不写库：
  1. 单次 >40 帧 → 400
  2. 上报时长 >120 秒 → 400
  3. 今日额度已满 → 429
  4. 所有分段识别失败 → 502（不能拿空内容去喂汇总模型）

跑：python tests/test_video_limits.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from fastapi import HTTPException  # noqa: E402

import routers.community.xiaoji as xj  # noqa: E402

FRAME = "data:image/jpeg;base64,AAA"


async def expect_http(coro, status: int):
    try:
        await coro
    except HTTPException as e:
        assert e.status_code == status, f"expected {status}, got {e.status_code}: {e.detail}"
        return e
    raise AssertionError(f"expected HTTP {status}, but call returned normally")


async def main():
    xj.verify_user_match = lambda a, b: None

    # 1) 帧数超过单次上限
    await expect_http(
        xj.xiaoji_video_analyze(
            user_id="test-video-limit-1",
            data={"frames": [FRAME] * (xj.VIDEO_MAX_FRAMES + 1), "duration": 123},
            current_user="test-video-limit-1",
        ),
        400,
    )

    # 2) 上报时长超过 2 分钟
    await expect_http(
        xj.xiaoji_video_analyze(
            user_id="test-video-limit-2",
            data={"frames": [FRAME, FRAME], "duration": xj.VIDEO_MAX_SECONDS + 1},
            current_user="test-video-limit-2",
        ),
        400,
    )

    # 3) 今日额度已满（300 秒）
    async def used_full(_uid):
        return xj.VIDEO_DAILY_SECONDS

    xj._video_used_today = used_full
    await expect_http(
        xj.xiaoji_video_analyze(
            user_id="test-video-limit-3",
            data={"frames": [FRAME], "duration": 3},
            current_user="test-video-limit-3",
        ),
        429,
    )

    # 4) 视觉模型全挂 → 502（而不是返回一段假总结）
    async def used_zero(_uid):
        return 0

    xj._video_used_today = used_zero

    def vision_down(*_a, **_k):
        raise RuntimeError("vision model down")

    # 视频分析现在走有序多图序列，不再是逐帧 call_qwen_vision
    xj.call_qwen_vision_sequence = vision_down
    await expect_http(
        xj.xiaoji_video_analyze(
            user_id="test-video-limit-4",
            data={"frames": [FRAME], "duration": 3},
            current_user="test-video-limit-4",
        ),
        502,
    )

    print(f"OK: {xj.VIDEO_MAX_FRAMES} frames / {xj.VIDEO_MAX_SECONDS}s / {xj.VIDEO_DAILY_SECONDS}s daily / 502 on total vision failure")


if __name__ == "__main__":
    asyncio.run(main())
