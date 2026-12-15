# -*- coding: utf-8 -*-
"""分享链接：用户主动把题目 / 漫画 / 视频 / 题集 / 课堂笔记摘要发到外部。

设计见 `docs/app_share_design.md`。核心约束：

  · 只有登录用户主动调用 `POST /share/links` 才会创建公开链接；
  · 公开链接 = 随机 token，不暴露 user_id、邮箱、掌握度等私有字段；
  · 默认 30 天过期，可撤销；过期 / 撤销统一返回 404，不泄露原因；
  · 公开页由后端代理读取内容，客户端不直连 `share_links` 表。

表未执行时，创建 / 列表接口返回 503 并指向 `backend/sql/share_links.sql`。
"""
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from config import settings
from logging_config import logger
from services.supabase import db
from utils.auth_middleware import get_current_user, verify_user_match

router = APIRouter(prefix="/share", tags=["分享"])

SHARE_TYPES = {
    "question",
    "comic_book",
    "comic_section",
    "video",
    "question_set",
    "classroom_note",
}

DEFAULT_TTL_DAYS = 30
MAX_TTL_DAYS = 365


class ShareCreateReq(BaseModel):
    type: str
    target_id: str
    ttl_days: int = DEFAULT_TTL_DAYS


# ============================================================
# 小工具
# ============================================================
def _now() -> datetime:
    return datetime.now(timezone.utc)


def _iso(dt: datetime) -> str:
    return dt.isoformat()


def _parse_dt(raw: Any) -> Optional[datetime]:
    if not raw:
        return None
    text = str(raw).replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def _share_url(token: str) -> str:
    base = (settings.FRONTEND_URL or "").strip().rstrip("/")
    # 生产漏配 / 本地开发时都指向线上公开页：分享链接必须能被好友打开。
    if not base or "localhost" in base or "127.0.0.1" in base:
        base = "https://www.jizhi-learn.com"
    return f"{base}/s/{token}"


def _api_base() -> str:
    base = (settings.BACKEND_EXTERNAL_URL or "").strip().rstrip("/")
    # 生产环境若漏配 BACKEND_EXTERNAL_URL，下载链接不能指向 localhost。
    if not base or "localhost" in base or "127.0.0.1" in base:
        base = "https://api.jizhi-learn.com"
    return base


def _rows(resp) -> List[Dict[str, Any]]:
    if resp.status_code >= 300:
        return []
    try:
        data = resp.json()
    except Exception:
        return []
    if isinstance(data, list):
        return [r for r in data if isinstance(r, dict)]
    if isinstance(data, dict):
        return [data]
    return []


def _table_missing(resp) -> bool:
    text = (resp.text or "").lower()
    return (
        resp.status_code in (404, 503)
        or "pgrst205" in text
        or "42p01" in text
        or "does not exist" in text
    )


def _raise_share_db(resp) -> None:
    if _table_missing(resp):
        raise HTTPException(
            status_code=503,
            detail="分享表不存在：请先在 Supabase SQL Editor 执行 backend/sql/share_links.sql",
        )
    logger.warning(f"[share] 分享表读写失败 {resp.status_code}: {resp.text[:200]}")
    raise HTTPException(status_code=502, detail="分享服务暂不可用，请稍后再试")


def _active(row: Dict[str, Any]) -> bool:
    if row.get("revoked_at"):
        return False
    expires = _parse_dt(row.get("expires_at"))
    if expires is not None and expires <= _now():
        return False
    return True


def _valid_target_id(value: str) -> str:
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status_code=400, detail="分享对象 id 不合法")


async def _fetch_one(table: str, row_id: str) -> Optional[Dict[str, Any]]:
    rows = _rows(
        await db.select(
            table, eq={"id": row_id}, select="*", limit=1, use_service_role=True
        )
    )
    return rows[0] if rows else None


async def _fetch_questions(ids: List[str]) -> List[Dict[str, Any]]:
    clean = [str(i) for i in ids if i][:60]
    if not clean:
        return []
    rows = _rows(
        await db.select(
            "questions",
            in_={"id": clean},
            select="*",
            use_service_role=True,
        )
    )
    order = {qid: index for index, qid in enumerate(clean)}
    rows.sort(key=lambda r: order.get(str(r.get("id")), 999))
    return rows


# ============================================================
# 内容读取与脱敏
# ============================================================
def _sanitize_question(row: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": row.get("id"),
        "question_type": row.get("question_type") or "choice",
        "title": row.get("title") or row.get("question_content") or "",
        "content": row.get("content"),
        "options": row.get("options"),
        "answer": row.get("answer"),
        "explanation": row.get("explanation"),
        "category": row.get("category") or "",
        "topic": row.get("topic") or row.get("normalized_topic") or "",
        "difficulty_score": row.get("difficulty_score"),
    }


async def _load_content(
    type_: str,
    target_id: str,
    *,
    owner_id: str = "",
    enforce_owner: bool = False,
) -> Tuple[str, Dict[str, Any]]:
    """读取分享对象并脱敏；返回 (标题, 公开内容)。

    `enforce_owner=True` 用于创建分享时校验「只能分享自己的东西」；
    公开读取时传 False，链接本身就是授权，但仍校验对象存在与基本公开性。
    """
    if type_ == "question":
        row = await _fetch_one("questions", target_id)
        if not row:
            raise HTTPException(status_code=404, detail="题目不存在")
        row_owner = str(row.get("user_id") or "")
        if enforce_owner and row_owner and row_owner != owner_id:
            raise HTTPException(status_code=403, detail="只能分享自己的题目")
        content = _sanitize_question(row)
        title = (content.get("title") or content.get("topic") or "基智题目").strip()
        return title[:80] or "基智题目", content

    if type_ == "question_set":
        row = await _fetch_one("question_sets", target_id)
        if not row:
            raise HTTPException(status_code=404, detail="题集不存在")
        if enforce_owner and str(row.get("user_id") or "") != owner_id:
            raise HTTPException(status_code=403, detail="只能分享自己的题集")
        ids = list(row.get("question_ids") or [])
        questions = await _fetch_questions(ids)
        content = {
            "id": row.get("id"),
            "name": row.get("name") or "题集",
            "description": row.get("description") or "",
            "question_count": len(ids),
            "shown_count": len(questions),
            "questions": [_sanitize_question(q) for q in questions],
        }
        return str(content["name"])[:80], content

    if type_ == "comic_book":
        from services import comic_gen

        try:
            book = await comic_gen.get_book(target_id)
        except Exception as exc:  # noqa: BLE001
            logger.warning(f"[share] 读漫画失败: {exc}")
            book = None
        if not book:
            raise HTTPException(status_code=404, detail="漫画不存在")
        content = {
            "id": book.get("id"),
            "title": book.get("title") or book.get("knowledge_name") or "知识漫画",
            "knowledge_name": book.get("knowledge_name") or "",
            "subject": book.get("subject") or "",
            "style": book.get("style") or "",
            "layout": book.get("layout") or "",
            "angle": book.get("angle") or "",
            "status": book.get("status") or "",
            "page_count": book.get("page_count") or 0,
            "cover_url": book.get("cover_url") or "",
            "pages": book.get("pages") or [],
            "knowledge_card": book.get("knowledge_card") or {},
        }
        return str(content["title"])[:80], content

    if type_ == "comic_section":
        from services import comic_series

        data = await comic_series.section_detail(target_id)
        if not data:
            raise HTTPException(status_code=404, detail="漫画节不存在")
        chapter = data.get("chapter") or {}
        series = data.get("series") or {}
        content = {
            "id": data.get("id"),
            "title": data.get("title") or "漫画节",
            "summary": data.get("summary") or "",
            "status": data.get("status") or "",
            "kind": data.get("kind") or "",
            "section_no": data.get("section_no"),
            "page_count": data.get("page_count") or 0,
            "pages": data.get("pages") or [],
            "knowledge_card": data.get("knowledge_card") or {},
            "chapter_title": chapter.get("title") or "",
            "series_title": series.get("title") or "",
            "cover_url": series.get("cover_url") or "",
            "backdrop_url": chapter.get("backdrop_url") or "",
        }
        return str(content["title"])[:80], content

    if type_ == "video":
        row = await _fetch_one("video_library", target_id)
        if not row:
            raise HTTPException(status_code=404, detail="视频不存在")
        row_owner = str(row.get("owner_user_id") or "")
        publish = str(row.get("publish_status") or "public")
        if enforce_owner and row_owner and row_owner != owner_id:
            raise HTTPException(status_code=403, detail="只能分享自己的视频")
        # 非公开视频：链接创建者就是视频主人时允许（主动分享即授权）；
        # 视频主人变了 / 别人的非公开视频仍失效。
        if not enforce_owner and publish not in ("", "public") and row_owner != owner_id:
            raise HTTPException(status_code=404, detail="分享已失效")
        content = {
            "id": row.get("id"),
            "title": row.get("title") or row.get("knowledge_name") or "知识视频",
            "knowledge_name": row.get("knowledge_name") or "",
            "knowledge_key": row.get("knowledge_key") or "",
            "subject": row.get("subject") or "",
            "angle": row.get("angle") or "",
            "template_key": row.get("template_key") or "",
            "status": row.get("status") or "ready",
            "audio_url": row.get("audio_url") or "",
            "audio_duration": row.get("audio_duration") or 0,
            "script": row.get("script") or {},
            "script_text": row.get("script_text") or "",
            "author_name": row.get("author_name") or "基智",
            "author_avatar": row.get("author_avatar") or "",
        }
        return str(content["title"])[:80], content

    if type_ == "classroom_note":
        row = await _fetch_one("class_sessions", target_id)
        if not row:
            raise HTTPException(status_code=404, detail="课堂记录不存在")
        if enforce_owner and str(row.get("user_id") or "") != owner_id:
            raise HTTPException(status_code=403, detail="只能分享自己的课堂笔记")
        notes = row.get("notes")
        if isinstance(notes, str):
            import json

            try:
                notes = json.loads(notes)
            except Exception:
                notes = {}
        notes = notes if isinstance(notes, dict) else {}
        summary = str(notes.get("summary") or "").strip()
        if not summary:
            raise HTTPException(status_code=400, detail="这节课还没有生成笔记摘要")
        content = {
            "id": row.get("id"),
            "title": row.get("title") or "课堂笔记",
            "course_name": row.get("course_name") or "",
            "created_at": row.get("created_at"),
            "summary": summary,
            "outline": notes.get("outline") or [],
            "knowledge_points": notes.get("knowledge_points") or [],
            "todos": notes.get("todos") or [],
            # 明确不返回 transcript / slides / 录音路径 / user_id
        }
        return str(content["title"])[:80], content

    raise HTTPException(status_code=400, detail="不支持的分享类型")


# ============================================================
# 创建 / 管理
# ============================================================
@router.post("/links")
async def create_link(
    req: ShareCreateReq,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    type_ = (req.type or "").strip()
    if type_ not in SHARE_TYPES:
        raise HTTPException(status_code=400, detail="不支持的分享类型")
    target_id = _valid_target_id(req.target_id)
    ttl = max(1, min(int(req.ttl_days or DEFAULT_TTL_DAYS), MAX_TTL_DAYS))
    title, _content = await _load_content(
        type_, target_id, owner_id=user_id, enforce_owner=True
    )
    token = secrets.token_urlsafe(32)
    row = {
        "id": str(uuid.uuid4()),
        "token": token,
        "type": type_,
        "target_id": target_id,
        "owner_id": user_id,
        "title": title,
        "expires_at": _iso(_now() + timedelta(days=ttl)),
        "view_count": 0,
        "created_at": _iso(_now()),
    }
    resp = await db.insert("share_links", row, use_service_role=True)
    if resp.status_code >= 300:
        _raise_share_db(resp)
    return {
        "success": True,
        "id": row["id"],
        "token": token,
        "url": _share_url(token),
        "title": title,
        "expires_at": row["expires_at"],
    }


@router.get("/links")
async def list_links(
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    resp = await db.select(
        "share_links",
        eq={"owner_id": user_id},
        select="id,token,type,target_id,title,expires_at,revoked_at,view_count,created_at",
        order="created_at.desc",
        limit=100,
        use_service_role=True,
    )
    if resp.status_code >= 300:
        _raise_share_db(resp)
    items = []
    for row in _rows(resp):
        items.append(
            {
                "id": row.get("id"),
                "token": row.get("token"),
                "type": row.get("type"),
                "title": row.get("title") or "",
                "url": _share_url(str(row.get("token") or "")),
                "active": _active(row),
                "expires_at": row.get("expires_at"),
                "view_count": row.get("view_count") or 0,
                "created_at": row.get("created_at"),
            }
        )
    return {"items": items}


@router.delete("/links/{link_id}")
async def revoke_link(
    link_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    rows = _rows(
        await db.select(
            "share_links",
            eq={"id": link_id, "owner_id": user_id},
            select="id",
            limit=1,
            use_service_role=True,
        )
    )
    if not rows:
        raise HTTPException(status_code=404, detail="分享不存在")
    resp = await db.update(
        "share_links",
        eq={"id": link_id, "owner_id": user_id},
        data={"revoked_at": _iso(_now())},
        use_service_role=True,
    )
    if resp.status_code >= 300:
        _raise_share_db(resp)
    return {"success": True}


# ============================================================
# 公开读取
# ============================================================
@router.get("/{token}")
async def public_share(token: str):
    if not token or len(token) < 20 or len(token) > 120:
        raise HTTPException(status_code=404, detail="分享已失效")
    resp = await db.select(
        "share_links",
        eq={"token": token},
        select="*",
        limit=1,
        use_service_role=True,
    )
    if resp.status_code >= 300:
        _raise_share_db(resp)
    rows = _rows(resp)
    if not rows or not _active(rows[0]):
        raise HTTPException(status_code=404, detail="分享已失效")
    row = rows[0]
    title, content = await _load_content(
        str(row.get("type") or ""),
        str(row.get("target_id") or ""),
        owner_id=str(row.get("owner_id") or ""),
        enforce_owner=False,
    )
    return {
        "type": row.get("type"),
        "title": row.get("title") or title,
        "content": content,
        "created_at": row.get("created_at"),
        "expires_at": row.get("expires_at"),
        "app": {
            "android": f"{_api_base()}/download/JIZHI-android.apk",
            "windows": f"{_api_base()}/download/JIZHI-app.zip",
        },
    }


@router.post("/{token}/view")
async def record_view(token: str):
    rows = _rows(
        await db.select(
            "share_links",
            eq={"token": token},
            select="id,view_count,expires_at,revoked_at",
            limit=1,
            use_service_role=True,
        )
    )
    if not rows or not _active(rows[0]):
        raise HTTPException(status_code=404, detail="分享已失效")
    row = rows[0]
    try:
        await db.update(
            "share_links",
            eq={"id": row["id"]},
            data={"view_count": int(row.get("view_count") or 0) + 1},
            use_service_role=True,
        )
    except Exception as exc:  # noqa: BLE001
        # 计数失败不影响阅读
        logger.info(f"[share] 浏览计数失败: {exc}")
    return {"success": True}
