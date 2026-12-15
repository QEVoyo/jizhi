"""孤儿 run 扫描（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7。

问题：API 进程内跑 DAG，进程重启/崩溃后 `agent_runs` 会留下 `status=running`
但实际没有任何执行者的记录，任务中心永久卡在「运行中」。

做法：
  · `_execute_run_body` 在运行期间每 30s 写一次 `heartbeat_at`；
  · 启动时 + 每 60s 扫描一次：`running` 且心跳超过宽限期（默认 300s）的 run
    用 CAS 标成 `failed` + `stage=interrupted`，并写 `recovery/marked` 事件；
  · 只扫代码化 DAG 的 workflow_key，不碰上传任务（上传有自己的 job 状态与恢复）；
  · 事件写入失败只记日志，不影响扫描。
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from logging_config import logger

from . import events, store

# 只恢复代码化 DAG；上传任务（file_to_questions）有独立的 job/单元恢复逻辑。
DAG_WORKFLOWS = (
    "question_gen", "question_gen_quick", "tuning_debate",
    "exam_analysis", "exam_gen", "exam_video",
)

DEFAULT_GRACE_SECONDS = 300
DEFAULT_INTERVAL_SECONDS = 60


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def scan_once(grace_seconds: int = DEFAULT_GRACE_SECONDS,
                    limit: int = 50,
                    store_module: Any = None) -> list[dict]:
    """扫一轮孤儿 run；返回本次真正标记失败的记录。"""
    st = store_module or store
    grace = max(30, int(grace_seconds))
    cutoff = (datetime.now(timezone.utc)
              - timedelta(seconds=grace)).isoformat()
    rows = await st.list_stale_runs(cutoff, DAG_WORKFLOWS, limit=limit)
    recovered: list[dict] = []
    for row in rows or []:
        run_id = str(row.get("id") or "")
        if not run_id:
            continue
        finished = _now()
        ok = await st.update_run_if_status(
            run_id, "running",
            status="failed",
            stage="interrupted",
            progress=100,
            error=f"运行进程中断（心跳超过 {grace}s），已自动标记失败",
            finished_at=finished,
        )
        if not ok:
            # 期间被别的路径收尾/取消/删除，交给它自己的状态。
            continue
        events.emit_nowait("recovery/marked", {
            "previous_status": "running",
            "action": "marked_failed",
            "heartbeat_at": row.get("heartbeat_at"),
            "started_at": row.get("started_at"),
            "grace_seconds": grace,
            "workflow_key": row.get("workflow_key"),
        }, run_id=run_id)
        recovered.append({
            "run_id": run_id,
            "workflow_key": row.get("workflow_key"),
            "heartbeat_at": row.get("heartbeat_at"),
        })
        logger.info("[runtime] 孤儿 run 已标记失败: %s (%s)",
                    run_id[:8], row.get("workflow_key"))
    return recovered


async def start_orphan_scan(interval_seconds: int = DEFAULT_INTERVAL_SECONDS,
                            grace_seconds: int = DEFAULT_GRACE_SECONDS) -> None:
    """启动时先扫一轮，之后按间隔扫描；异常只记日志，不退出循环。"""
    interval = max(15, int(interval_seconds))
    while True:
        try:
            recovered = await scan_once(grace_seconds=grace_seconds)
            if recovered:
                logger.info("[runtime] 本轮恢复 %d 个孤儿 run", len(recovered))
        except asyncio.CancelledError:
            raise
        except Exception as e:                       # noqa: BLE001
            logger.info("[runtime] 孤儿扫描失败（不影响服务）: %s", e)
        await asyncio.sleep(interval)
