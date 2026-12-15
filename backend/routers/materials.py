# -*- coding: utf-8 -*-
"""课程资料库（方向二）· 课程 / 资料 / 版本 / 关联。

MVP 边界：
  · 资料上传复用 doc_ingest，只存正文文本，不存原文件；
  · 同名同课程的新文件按「版本」处理，旧内容写 material_versions；
  · 搜索先用 Postgres 全量拉取 + Python 过滤（资料量小），
    不引入向量库；语义检索 / RAG 留到后续。
"""
import asyncio
import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any, List, Optional

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from agents.llm_client import call_llm
from config import settings
from logging_config import logger
from services import doc_ingest
from services.supabase import get_supabase_service_headers
from utils.auth_middleware import get_current_user, verify_user_match

router = APIRouter(prefix="/materials", tags=["课程资料库"])

MAX_TEXT = 200_000
MAX_FILE_MB = 20


class CourseIn(BaseModel):
    name: str
    term: str = ""
    teacher: str = ""
    color: str = ""
    icon: str = ""


class CoursePatch(BaseModel):
    name: Optional[str] = None
    term: Optional[str] = None
    teacher: Optional[str] = None
    color: Optional[str] = None
    icon: Optional[str] = None
    status: Optional[str] = None


class LinkIn(BaseModel):
    target_type: str
    target_id: str
    confidence: float = 1.0
    confirmed: bool = True


def _clean(v: Any, limit: int = 0) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s[:limit] if limit else s


def _json_list(v: Any) -> List[dict]:
    if isinstance(v, list):
        return [x for x in v if isinstance(x, dict)]
    return []


def _parse_json(text: str) -> Optional[dict]:
    if not text:
        return None
    t = text.strip()
    if t.startswith("```"):
        t = re.sub(r"^```[a-zA-Z]*\s*", "", t)
        t = re.sub(r"\s*```$", "", t)
    m = re.search(r"\{[\s\S]*\}", t)
    if not m:
        return None
    try:
        v = json.loads(m.group())
        return v if isinstance(v, dict) else None
    except Exception:
        return None


async def _db(
    method: str,
    path: str,
    *,
    params: Optional[dict] = None,
    body: Any = None,
    prefer: Optional[str] = None,
) -> httpx.Response:
    headers = get_supabase_service_headers()
    if prefer:
        headers["Prefer"] = prefer
    async with httpx.AsyncClient(timeout=30.0) as client:
        return await client.request(
            method,
            f"{settings.SUPABASE_URL}/rest/v1/{path}",
            headers=headers,
            params=params,
            json=body,
        )


def _missing(res: httpx.Response) -> bool:
    text = (res.text or "").lower()
    return (
        res.status_code == 404
        or "pgrst205" in text
        or "42703" in text
        or ("does not exist" in text)
        or (res.status_code == 400 and ("column" in text or "relation" in text))
    )


def _hint() -> str:
    return "课程资料表不存在，请先在 Supabase 执行 backend/sql/course_materials.sql"


def _fail(label: str, res: httpx.Response):
    if _missing(res):
        raise HTTPException(status_code=503, detail=_hint())
    raise HTTPException(status_code=502, detail=f"{label}失败：{res.status_code}")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _material_brief(row: dict) -> dict:
    return {
        "id": row.get("id"),
        "course_id": row.get("course_id"),
        "title": row.get("title") or "",
        "kind": row.get("kind") or "",
        "mime": row.get("mime") or "",
        "size": row.get("size") or 0,
        "hash": row.get("hash") or "",
        "status": row.get("status") or "ready",
        "summary": row.get("summary") or "",
        "tags": row.get("tags") or [],
        "knowledge_points": row.get("knowledge_points") or [],
        "version": row.get("version") or 1,
        "created_at": row.get("created_at"),
        "updated_at": row.get("updated_at"),
    }


_META_PROMPT = """你是大学课程资料整理助手。根据文件名和正文节选，输出 JSON：
{"title":"资料标题（不要扩展名）","summary":"80-150 字摘要","tags":["标签1","标签2"],"knowledge_points":[{"name":"知识点","category":"学科或章节"}]}
要求：只使用正文里出现的信息；摘要不要编造；知识点 1-8 个；只输出 JSON，不要其他文字。"""


async def _extract_meta(filename: str, text: str) -> dict:
    stem = re.sub(r"\.[a-zA-Z0-9]{1,8}$", "", filename).strip() or filename
    fallback = {
        "title": stem[:160],
        "summary": _clean(text, 220),
        "tags": [],
        "knowledge_points": [],
    }
    if not text:
        return fallback
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你只输出 JSON，不编造。"},
                {"role": "user", "content": _META_PROMPT + "\n\n文件名：" + filename +
                 "\n\n正文节选：\n" + text[:6000]},
            ],
            0.2,
            False,
            "material_meta",
        )
        parsed = _parse_json(raw) or {}
        return {
            "title": _clean(parsed.get("title") or stem, 160),
            "summary": _clean(parsed.get("summary") or fallback["summary"], 600),
            "tags": [str(x)[:40] for x in (parsed.get("tags") or []) if str(x).strip()][:12],
            "knowledge_points": [
                {
                    "name": _clean(x.get("name"), 120),
                    "category": _clean(x.get("category"), 120),
                }
                for x in (parsed.get("knowledge_points") or [])
                if isinstance(x, dict) and _clean(x.get("name"))
            ][:8],
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"[materials] 元数据提取失败 {filename}: {e}")
        return fallback


@router.post("/courses")
async def create_course(
    body: CourseIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    name = _clean(body.name, 120)
    if not name:
        raise HTTPException(status_code=400, detail="课程名不能为空")
    row = {
        "user_id": user_id,
        "name": name,
        "term": _clean(body.term, 40),
        "teacher": _clean(body.teacher, 80),
        "color": _clean(body.color, 20),
        "icon": _clean(body.icon, 40),
    }
    res = await _db("POST", "courses", body=row, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("创建课程", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "course": data}


@router.get("/courses")
async def list_courses(
    user_id: str = Query(...),
    limit: int = Query(50, ge=1, le=200),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "GET", "courses",
        params={
            "user_id": f"eq.{user_id}",
            "status": "eq.active",
            "select": "*",
            "order": "created_at.desc",
            "limit": str(limit),
        },
    )
    if res.status_code not in (200, 206):
        _fail("读取课程", res)
    return {"items": res.json() if res.text else []}


@router.patch("/courses/{course_id}")
async def patch_course(
    course_id: str,
    body: CoursePatch,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    updates: dict = {}
    for k in ("name", "term", "teacher", "color", "icon", "status"):
        v = getattr(body, k)
        if v is not None:
            updates[k] = _clean(v, 120 if k == "name" else 40)
    if not updates:
        raise HTTPException(status_code=400, detail="没有要更新的字段")
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    res = await _db(
        "PATCH", "courses",
        params={"id": f"eq.{course_id}", "user_id": f"eq.{user_id}"},
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        _fail("更新课程", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        raise HTTPException(status_code=404, detail="课程不存在")
    return {"success": True, "course": data}


@router.delete("/courses/{course_id}")
async def delete_course(
    course_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "DELETE", "courses",
        params={"id": f"eq.{course_id}", "user_id": f"eq.{user_id}"},
    )
    if res.status_code not in (200, 204):
        _fail("删除课程", res)
    return {"success": True}


@router.post("/upload")
async def upload_material(
    file: UploadFile = File(...),
    user_id: str = Query(...),
    course_id: Optional[str] = Query(None),
    current_user: str = Depends(get_current_user),
):
    """上传并解析资料；同 hash 去重，同名同课程建版本。"""
    verify_user_match(user_id, current_user)
    data = await file.read()
    if len(data) > MAX_FILE_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"文件不能超过 {MAX_FILE_MB}MB")
    filename = _clean(file.filename or "资料", 160)
    mime = file.content_type or ""
    ok, message = doc_ingest.check_supported(filename, mime)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    try:
        result = await doc_ingest.ingest(data, filename, mime)
    except doc_ingest.UnsupportedFile as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        logger.info(f"[materials] 解析失败 {filename}: {e}")
        raise HTTPException(status_code=400, detail="资料解析失败，请换一份文件") from e

    text = result.text_excerpt(MAX_TEXT)
    digest = _sha256(data)
    cid = (course_id or "").strip() or None

    # 1) 同 hash 去重
    dup = await _db(
        "GET", "materials",
        params={
            "user_id": f"eq.{user_id}",
            "hash": f"eq.{digest}",
            "select": "*",
            "limit": "1",
        },
    )
    if dup.status_code not in (200, 206):
        _fail("查重", dup)
    rows = dup.json() if dup.text else []
    if rows:
        return {"success": True, "duplicate": True, "material": _material_brief(rows[0])}

    meta = await _extract_meta(filename, text)
    now = datetime.now(timezone.utc).isoformat()

    # 2) 同名同课程 → 新版本
    params = {
        "user_id": f"eq.{user_id}",
        "title": f"eq.{meta['title']}",
        "select": "*",
        "order": "version.desc",
        "limit": "1",
    }
    if cid:
        params["course_id"] = f"eq.{cid}"
    old = await _db("GET", "materials", params=params)
    if old.status_code not in (200, 206):
        _fail("查版本", old)
    old_rows = old.json() if old.text else []

    if old_rows:
        prev = old_rows[0]
        version = int(prev.get("version") or 1) + 1
        # 旧版本快照
        snap = {
            "material_id": prev["id"],
            "user_id": user_id,
            "version": int(prev.get("version") or 1),
            "hash": prev.get("hash") or "",
            "title": prev.get("title") or "",
            "summary": prev.get("summary") or "",
            "content_text": prev.get("content_text") or "",
        }
        sr = await _db("POST", "material_versions", body=snap,
                       prefer="return=minimal")
        if sr.status_code not in (200, 201, 204) and not _missing(sr):
            logger.info(f"[materials] 版本快照失败: {sr.status_code} {sr.text[:200]}")
        updates = {
            "kind": result.source_type,
            "mime": mime,
            "size": len(data),
            "hash": digest,
            "status": "ready",
            "summary": meta["summary"],
            "tags": meta["tags"],
            "knowledge_points": meta["knowledge_points"],
            "content_text": text,
            "version": version,
            "updated_at": now,
        }
        ur = await _db(
            "PATCH", "materials",
            params={"id": f"eq.{prev['id']}", "user_id": f"eq.{user_id}"},
            body=updates,
            prefer="return=representation",
        )
        if ur.status_code not in (200, 201):
            _fail("更新资料版本", ur)
        out = ur.json() if ur.text else []
        if isinstance(out, list):
            out = out[0] if out else None
        return {"success": True, "versioned": True, "material": out or {**prev, **updates}}

    # 3) 新建
    row = {
        "user_id": user_id,
        "course_id": cid,
        "title": meta["title"],
        "kind": result.source_type,
        "mime": mime,
        "size": len(data),
        "hash": digest,
        "status": "ready",
        "summary": meta["summary"],
        "tags": meta["tags"],
        "knowledge_points": meta["knowledge_points"],
        "content_text": text,
        "version": 1,
    }
    res = await _db("POST", "materials", body=row, prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("保存资料", res)
    data_out = res.json() if res.text else []
    if isinstance(data_out, list):
        data_out = data_out[0] if data_out else None
    return {"success": True, "material": data_out}


@router.get("")
async def list_materials(
    user_id: str = Query(...),
    course_id: Optional[str] = Query(None),
    kind: Optional[str] = Query(None),
    q: str = Query(""),
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    params = {
        "user_id": f"eq.{user_id}",
        "select": "*",
        "order": "created_at.desc",
        "limit": "200",
    }
    if course_id:
        params["course_id"] = f"eq.{course_id}"
    if kind:
        params["kind"] = f"eq.{kind}"
    res = await _db("GET", "materials", params=params)
    if res.status_code not in (200, 206):
        _fail("读取资料", res)
    rows = res.json() if res.text else []
    query = _clean(q).lower()
    if query:
        rows = [
            r for r in rows
            if query in (r.get("title") or "").lower()
            or query in (r.get("summary") or "").lower()
            or query in (r.get("content_text") or "").lower()
        ]
    total = len(rows)
    page = rows[offset:offset + limit]
    return {"items": [_material_brief(r) for r in page], "total": total}


@router.get("/{material_id}")
async def get_material(
    material_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "GET", "materials",
        params={
            "id": f"eq.{material_id}",
            "user_id": f"eq.{user_id}",
            "select": "*",
            "limit": "1",
        },
    )
    if res.status_code not in (200, 206):
        _fail("读取资料", res)
    rows = res.json() if res.text else []
    if not rows:
        raise HTTPException(status_code=404, detail="资料不存在")
    row = rows[0]
    versions = await _db(
        "GET", "material_versions",
        params={
            "material_id": f"eq.{material_id}",
            "user_id": f"eq.{user_id}",
            "select": "id,version,hash,title,summary,created_at",
            "order": "version.desc",
            "limit": "20",
        },
    )
    links = await _db(
        "GET", "material_links",
        params={
            "material_id": f"eq.{material_id}",
            "user_id": f"eq.{user_id}",
            "select": "*",
            "order": "created_at.desc",
            "limit": "50",
        },
    )
    return {
        "material": {
            **_material_brief(row),
            "content_excerpt": (row.get("content_text") or "")[:8000],
        },
        "versions": versions.json() if versions.status_code in (200, 206) and versions.text else [],
        "links": links.json() if links.status_code in (200, 206) and links.text else [],
    }


@router.delete("/{material_id}")
async def delete_material(
    material_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "DELETE", "materials",
        params={"id": f"eq.{material_id}", "user_id": f"eq.{user_id}"},
    )
    if res.status_code not in (200, 204):
        _fail("删除资料", res)
    return {"success": True}


@router.post("/{material_id}/links")
async def add_link(
    material_id: str,
    body: LinkIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    owns = await _db(
        "GET", "materials",
        params={
            "id": f"eq.{material_id}",
            "user_id": f"eq.{user_id}",
            "select": "id",
            "limit": "1",
        },
    )
    if owns.status_code not in (200, 206):
        _fail("读取资料", owns)
    if not (owns.json() if owns.text else []):
        raise HTTPException(status_code=404, detail="资料不存在")
    if body.target_type not in ("class_session", "question", "knowledge_point", "material"):
        raise HTTPException(status_code=400, detail="不支持的关联类型")
    row = {
        "material_id": material_id,
        "user_id": user_id,
        "target_type": body.target_type,
        "target_id": _clean(body.target_id, 160),
        "confidence": max(0.0, min(1.0, float(body.confidence))),
        "confirmed": bool(body.confirmed),
    }
    if not row["target_id"]:
        raise HTTPException(status_code=400, detail="target_id 不能为空")
    res = await _db("POST", "material_links", body=row,
                    prefer="return=representation")
    if res.status_code not in (200, 201):
        _fail("建立关联", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "link": data}


@router.get("/{material_id}/versions")
async def list_versions(
    material_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "GET", "material_versions",
        params={
            "material_id": f"eq.{material_id}",
            "user_id": f"eq.{user_id}",
            "select": "id,version,hash,title,summary,created_at",
            "order": "version.desc",
            "limit": "50",
        },
    )
    if res.status_code not in (200, 206):
        _fail("读取资料版本", res)
    return {"items": res.json() if res.text else []}
