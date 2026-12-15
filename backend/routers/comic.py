"""漫画库 API（2026-11-23 新建）

知识点 → 竖屏学习漫画：ensure / 列表 / 详情 / 状态 / 浏览 / TTS / 重试。
生成是异步的：ensure 只占位排队，前端轮询 status/library。
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from logging_config import logger
from services import comic_gen, comic_series
from utils.auth_middleware import get_current_user

router = APIRouter(prefix="/comic", tags=["漫画库"])


class EnsureReq(BaseModel):
    knowledge_key: str = ""
    knowledge_name: str
    subject: str = ""
    stage: str = ""
    style: str = ""
    layout: str = ""
    angle: str = ""
    page_count: int = 0
    user_id: str = ""
    goal: int = 1


@router.post("/ensure")
async def ensure(req: EnsureReq):
    """确保知识点有漫画：命中即复用，缺口占位并后台排队。"""
    name = (req.knowledge_name or "").strip()
    if not name and not (req.knowledge_key or "").strip():
        raise HTTPException(status_code=400, detail="请提供知识点名称或 key")
    try:
        return await comic_gen.ensure_comics(
            knowledge_key=req.knowledge_key,
            knowledge_name=name,
            subject=req.subject,
            stage=req.stage,
            style=req.style,
            layout=req.layout,
            angle=req.angle,
            page_count=req.page_count,
            requester_id=req.user_id,
            goal=req.goal,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        logger.warning(f"漫画 ensure 失败: {exc}")
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        logger.warning(f"漫画 ensure 失败: {exc}")
        raise HTTPException(status_code=502, detail="漫画排产失败，请稍后重试")


@router.get("/library")
async def library(
    subject: str = Query(""),
    style: str = Query(""),
    q: str = Query(""),
    sort: str = Query("new", pattern="^(new|hot)$"),
    status: str = Query("", pattern="^(|ready|generating|failed)$"),
    limit: int = Query(60, ge=1, le=120),
):
    items = await comic_gen.list_library(
        subject=subject, style=style, query=q, sort=sort, status=status, limit=limit
    )
    return {"items": items, "total": len(items)}


@router.get("/books/{book_id}")
async def book_detail(book_id: str):
    book = await comic_gen.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="漫画不存在")
    return book


@router.get("/status")
async def status(
    knowledge_key: str = Query(...),
    subject: str = Query(""),
):
    return await comic_gen.get_status(knowledge_key, subject)


@router.post("/books/{book_id}/view")
async def record_view(book_id: str):
    book = await comic_gen.get_book(book_id)
    if not book:
        raise HTTPException(status_code=404, detail="漫画不存在")
    await comic_gen.increment_view(book_id)
    return {"success": True}


@router.post("/books/{book_id}/retry")
async def retry(book_id: str):
    ok = await comic_gen.retry_book(book_id)
    if not ok:
        raise HTTPException(status_code=404, detail="漫画不存在")
    return {"success": True, "status": "generating"}


@router.get("/pools")
async def pools():
    """画风 / 排版 / 角度 / 学科 / 声线池（前端生成弹窗用）。"""
    return comic_gen.pools()


# ============================================================
# 考纲漫画书（2026-11-24）：书 → 章 → 节
# ============================================================

class SeriesEnsureReq(BaseModel):
    syllabus_id: str
    syllabus_name: str = ""
    style: str = ""
    angle: str = ""
    user_id: str = ""


@router.post("/series/ensure")
async def ensure_series(req: SeriesEnsureReq):
    """为一本考纲建漫画书：生成目录 + 封面，并排队序章。"""
    if not (req.syllabus_id or "").strip():
        raise HTTPException(status_code=400, detail="请提供考纲 id")
    try:
        return await comic_series.ensure_series(
            syllabus_id=req.syllabus_id.strip(),
            syllabus_name=req.syllabus_name,
            style=req.style,
            angle=req.angle,
            requester_id=req.user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except RuntimeError as exc:
        logger.warning(f"考纲漫画建书失败: {exc}")
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception as exc:
        logger.warning(f"考纲漫画建书失败: {exc}")
        raise HTTPException(status_code=502, detail="建书失败，请稍后重试")


@router.get("/series")
async def series_library(
    subject: str = Query(""),
    limit: int = Query(60, ge=1, le=120),
):
    items = await comic_series.list_series(subject=subject, limit=limit)
    return {"items": items, "total": len(items)}


@router.get("/series/{series_id}")
async def series_detail(series_id: str):
    data = await comic_series.series_detail(series_id)
    if not data:
        raise HTTPException(status_code=404, detail="这本漫画书不存在")
    return data


@router.post("/series/{series_id}/view")
async def series_view(series_id: str):
    data = await comic_series.series_detail(series_id)
    if not data:
        raise HTTPException(status_code=404, detail="这本漫画书不存在")
    await comic_series.increment_series_view(series_id)
    return {"success": True}


@router.get("/sections/{section_id}")
async def section_detail(section_id: str):
    data = await comic_series.section_detail(section_id)
    if not data:
        raise HTTPException(status_code=404, detail="这一节不存在")
    return data


@router.post("/sections/{section_id}/ensure")
async def section_ensure(section_id: str):
    try:
        row = await comic_series.ensure_section(section_id)
        return {"section": row, "status": row.get("status")}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/sections/{section_id}/retry")
async def section_retry(section_id: str):
    ok = await comic_series.retry_section(section_id)
    if not ok:
        raise HTTPException(status_code=404, detail="这一节不存在")
    return {"success": True, "status": "pending"}


@router.post("/sections/{section_id}/view")
async def section_view(section_id: str):
    data = await comic_series.section_detail(section_id)
    if not data:
        raise HTTPException(status_code=404, detail="这一节不存在")
    await comic_series.increment_series_view(data["series"]["id"])
    return {"success": True}


class TTSReq(BaseModel):
    text: str
    voice_key: str = "warm_female"
    emotion: str = "neutral"
    speed: int = 0


@router.post("/tts")
async def tts(req: TTSReq, current_user: str = Depends(get_current_user)):
    """气泡朗读：按角色的固定声线合成，缓存到 Storage。需登录。"""
    text = (req.text or "").strip()
    if not text:
        raise HTTPException(status_code=400, detail="朗读文本为空")
    if len(text) > 200:
        text = text[:200]
    try:
        url = await comic_gen.tts_for_bubble(
            text, voice_key=req.voice_key, emotion=req.emotion, speed=req.speed
        )
    except Exception as exc:
        logger.warning(f"漫画 TTS 失败: {exc}")
        url = None
    if not url:
        raise HTTPException(status_code=502, detail="语音合成失败，请稍后重试")
    return {"success": True, "audio_url": url}
