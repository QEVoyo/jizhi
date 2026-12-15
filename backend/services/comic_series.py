"""考纲漫画书 · 书 / 章 / 节（2026-11-24 新建）

层级：考纲=书 → 维度=章 → 题库小节=节（最小生成/阅读单位）。
- 建书：生成目录 + 封面，自动排队序章（章 0，含 1 节）。
- 章节：第一节点首次生成时，补一张章级底图（模糊后做阅读背景）。
- 知识点：只允许走 narrator caption（旁白），角色对白只服务故事/情绪。
- 旧 `comic_books` 保持「单篇知识漫画」兼容，不影响本模块。
"""
from __future__ import annotations

import asyncio
import io
import json
import re
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from agents.qwen_client import call_qwen
from config import settings
from local_question_bank import get_bank
from logging_config import logger
from services import comic_gen as cg
from services.supabase import db

# ============================================================
# 考纲与目录
# ============================================================

_SYLLABI_FILE = Path(__file__).parent.parent / "data" / "syllabi.json"
SYLLABI: List[Dict[str, Any]] = []
SYLLABI_BY_ID: Dict[str, Dict[str, Any]] = {}
try:
    with open(_SYLLABI_FILE, "r", encoding="utf-8") as f:
        SYLLABI = json.load(f)
    SYLLABI_BY_ID = {s["id"]: s for s in SYLLABI}
except Exception as exc:  # pragma: no cover - 数据文件缺失时不影响其他模块
    logger.warning(f"⚠️ 考纲漫画：读取 syllabi.json 失败: {exc}")

PROLOGUE_PAGES = 4
SECTION_PAGES = 5
MAX_SECTIONS_PER_CHAPTER = 8


def _now() -> str:
    return cg._now()


def _kp_one_line(explanation: Any) -> str:
    text = str(explanation or "").replace("\n", " ").strip()
    text = re.sub(r"^解析[:：]\s*", "", text)
    return text[:80]


def _chapter_specs(syllabus: Dict[str, Any]) -> List[Dict[str, Any]]:
    """按考纲维度 + 题库 sub_category 搭目录骨架（不花费 LLM）。"""
    bank = get_bank(syllabus.get("id", "")) or {}
    questions = bank.get("questions") or []
    chapters: List[Dict[str, Any]] = []
    for ci, dim in enumerate(syllabus.get("dimensions") or [], 1):
        dim_name = str(dim.get("name") or dim.get("category") or f"第{ci}章")
        category = str(dim.get("category") or "")
        subset = [q for q in questions if str(q.get("category") or "") == category]
        groups: Dict[str, List[Dict[str, Any]]] = {}
        for q in subset:
            sub = str(q.get("sub_category") or q.get("kp_name") or "基础").strip() or "基础"
            groups.setdefault(sub, []).append(q)
        sections: List[Dict[str, Any]] = []
        for sub, items in groups.items():
            kps: List[Dict[str, str]] = []
            seen = set()
            for q in items:
                name = str(q.get("kp_name") or q.get("sub_category") or "").strip()
                if not name or name in seen:
                    continue
                seen.add(name)
                kps.append({
                    "key": str(q.get("kp_id") or name)[:80],
                    "name": name[:60],
                    "one_line": _kp_one_line(q.get("explanation")),
                })
                if len(kps) >= 4:
                    break
            if not kps:
                kps = [{"key": sub[:80], "name": sub[:60], "one_line": ""}]
            sections.append({
                "title": sub[:30],
                "summary": f"围绕「{sub}」展开：{kps[0]['name']}",
                "story_goal": "",
                "knowledge_points": kps,
            })
        if not sections:
            sections = [{
                "title": dim_name[:30],
                "summary": f"{dim_name}的入门与常见考点",
                "story_goal": "",
                "knowledge_points": [{"key": dim_name[:80], "name": dim_name[:60], "one_line": ""}],
            }]
        sections = sections[:MAX_SECTIONS_PER_CHAPTER]
        for si, section in enumerate(sections, 1):
            section["no"] = si
        chapters.append({
            "no": ci,
            "dimension": dim_name[:30],
            "category": category,
            "sections": sections,
        })
    return chapters


def _fallback_outline(syllabus: Dict[str, Any], chapters: List[Dict[str, Any]]) -> Dict[str, Any]:
    name = syllabus.get("name") or syllabus.get("id") or "考纲"
    intro = str(syllabus.get("intro") or syllabus.get("description") or "")[:160]
    return {
        "title": f"{name}漫画书"[:16],
        "subtitle": "小基的考纲远征"[:20],
        "synopsis": intro or f"和小基一起把{name}的考纲走一遍。",
        "story_goal": f"走完{name}的考纲地图，把每一章的考点变成故事",
        "prologue": {
            "title": "序章 · 出发",
            "summary": f"小基拿到{name}的考纲地图，决定一章一章走完。",
            "story_goal": "建立目标，认识同伴，拿到地图",
            "art_theme": "清晨的教室与摊开的考纲地图",
        },
        "chapters": [
            {
                "no": c["no"],
                "dimension": c["dimension"],
                "title": f"第{c['no']}章 · {c['dimension']}"[:16],
                "summary": f"进入{c['dimension']}，把这一维度的考点串成故事。",
                "story_goal": f"理解{c['dimension']}的核心考点",
                "art_theme": c["dimension"][:20],
                "sections": [
                    {
                        "no": s["no"],
                        "title": s["title"],
                        "summary": s["summary"],
                        "story_goal": f"讲清「{s['title']}」",
                        "knowledge_points": s["knowledge_points"],
                    }
                    for s in c["sections"]
                ],
            }
            for c in chapters
        ],
    }


def _outline_prompt(syllabus: Dict[str, Any], chapters: List[Dict[str, Any]]) -> str:
    compact = {
        "syllabus": syllabus.get("name"),
        "intro": syllabus.get("intro") or syllabus.get("description"),
        "chapters": [
            {
                "no": c["no"],
                "dimension": c["dimension"],
                "sections": [
                    {
                        "no": s["no"],
                        "title": s["title"],
                        "knowledge_points": [k["name"] for k in s["knowledge_points"]],
                    }
                    for s in c["sections"]
                ],
            }
            for c in chapters
        ],
    }
    return f"""你是漫画编剧 + 教研策划。根据下面的考纲和已定目录，写一本「考纲漫画书」的包装与分节目录。

考纲：{syllabus.get('name')}
简介：{syllabus.get('intro') or syllabus.get('description') or ''}
适用：{syllabus.get('suitable_for') or ''}

已定结构（章/节/知识点数量和顺序不能改，不要增删）：
{json.dumps(compact, ensure_ascii=False, indent=2)}

要求：
1. 书名 ≤16 字，副标题 ≤20 字，简介 ≤80 字；故事目标 ≤60 字。
2. 主角固定为小基/小知/知老师；全书有一个贯穿目标。
3. 序章：标题、≤80 字梗概、故事目标、视觉母题（≤20 字，不能是文字）。
4. 每章：标题（≤16 字）、≤80 字梗概、故事目标、视觉母题（≤20 字，不能是文字）。
   章标题要有冒险感，但必须让人看出对应维度（如「词汇森林」）。
5. 每节：标题（≤16 字）、≤80 字梗概、故事目标。
   节的 title 可以改成故事化标题，但 summary 必须围绕给定的知识点。
6. 知识点只作为「旁白讲解」素材，不要让角色在故事里念课本。
7. 严格只输出 JSON，不要 markdown、不要解释。

输出 schema：
{{
  "title": "…", "subtitle": "…", "synopsis": "…", "story_goal": "…",
  "prologue": {{"title": "…", "summary": "…", "story_goal": "…", "art_theme": "…"}},
  "chapters": [
    {{"no": 1, "title": "…", "summary": "…", "story_goal": "…", "art_theme": "…",
      "sections": [{{"no": 1, "title": "…", "summary": "…", "story_goal": "…"}}]}}
  ]
}}"""


async def _call_outline(prompt: str) -> Dict[str, Any]:
    raw = await asyncio.to_thread(
        call_qwen,
        [{"role": "system", "content": "你是资深漫画编剧和教研策划。只输出 JSON。"},
         {"role": "user", "content": prompt}],
        temperature=0.75,
        model=settings.COMIC_SCRIPT_MODEL,
        purpose="comic_series_outline",
    )
    return cg._extract_json(raw)


def _merge_outline(fallback: Dict[str, Any], llm: Dict[str, Any], chapters: List[Dict[str, Any]]) -> Dict[str, Any]:
    """LLM 只提供叙事字段；章/节结构、知识点永远以本地骨架为准。"""
    if not isinstance(llm, dict) or not isinstance(llm.get("chapters"), list):
        return fallback
    out = dict(fallback)
    for key in ("title", "subtitle", "synopsis", "story_goal"):
        if str(llm.get(key) or "").strip():
            out[key] = str(llm[key]).strip()[:160]
    pro = llm.get("prologue") if isinstance(llm.get("prologue"), dict) else {}
    if pro:
        out["prologue"] = {
            "title": str(pro.get("title") or fallback["prologue"]["title"])[:30],
            "summary": str(pro.get("summary") or fallback["prologue"]["summary"])[:160],
            "story_goal": str(pro.get("story_goal") or fallback["prologue"]["story_goal"])[:120],
            "art_theme": str(pro.get("art_theme") or fallback["prologue"]["art_theme"])[:40],
        }
    by_no = {int(c.get("no") or 0): c for c in llm["chapters"] if isinstance(c, dict)}
    merged_chapters = []
    for spec_ch in chapters:
        src = by_no.get(spec_ch["no"]) or {}
        fb = next(c for c in fallback["chapters"] if c["no"] == spec_ch["no"])
        src_sections = {
            int(s.get("no") or 0): s
            for s in (src.get("sections") or [])
            if isinstance(s, dict)
        }
        sections = []
        for spec_sec in spec_ch["sections"]:
            ss = src_sections.get(spec_sec["no"]) or {}
            sections.append({
                "no": spec_sec["no"],
                "title": str(ss.get("title") or spec_sec["title"])[:30],
                "summary": str(ss.get("summary") or spec_sec["summary"])[:160],
                "story_goal": str(ss.get("story_goal") or "")[:120],
                "knowledge_points": spec_sec["knowledge_points"],
            })
        merged_chapters.append({
            "no": spec_ch["no"],
            "dimension": spec_ch["dimension"],
            "title": str(src.get("title") or fb["title"])[:30],
            "summary": str(src.get("summary") or fb["summary"])[:160],
            "story_goal": str(src.get("story_goal") or fb["story_goal"])[:120],
            "art_theme": str(src.get("art_theme") or fb["art_theme"])[:40],
            "sections": sections,
        })
    out["chapters"] = merged_chapters
    return out


async def build_outline(syllabus: Dict[str, Any]) -> Dict[str, Any]:
    chapters = _chapter_specs(syllabus)
    if not chapters:
        raise ValueError("这个考纲还没有维度，暂时不能建漫画书")
    fallback = _fallback_outline(syllabus, chapters)
    try:
        llm = await _call_outline(_outline_prompt(syllabus, chapters))
        return _merge_outline(fallback, llm, chapters)
    except Exception as exc:
        logger.warning(f"⚠️ 考纲漫画目录 LLM 失败，用本地骨架: {exc}")
        return fallback


# ============================================================
# 数据访问
# ============================================================

async def _fetch_one(table: str, row_id: str) -> Optional[Dict[str, Any]]:
    last: Optional[Exception] = None
    for attempt in range(3):
        try:
            resp = await db.select(table, eq={"id": row_id}, select="*", limit=1, use_service_role=True)
            rows = resp.json() if resp.status_code < 300 and isinstance(resp.json(), list) else []
            return rows[0] if rows else None
        except Exception as exc:
            last = exc
            await asyncio.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"读取 {table} 失败: {last}")


async def _update_row(table: str, row_id: str, data: Dict[str, Any]) -> None:
    data = {**data, "updated_at": _now()}
    last: Optional[Exception] = None
    for attempt in range(3):
        try:
            resp = await db.update(table, eq={"id": row_id}, data=data, use_service_role=True)
            if resp.status_code < 300:
                return
            logger.warning(f"{table} 更新失败 {resp.status_code}: {resp.text[:200]}")
        except Exception as exc:
            last = exc
        await asyncio.sleep(1.5 * (attempt + 1))
    logger.warning(f"{table} 更新异常（重试 3 次仍失败）: {last}")


async def _insert(table: str, row: Dict[str, Any]) -> None:
    resp = await db.insert(table, row, use_service_role=True)
    if resp.status_code >= 300:
        raise RuntimeError(f"{table} 写入失败 {resp.status_code}: {resp.text[:200]}")


async def _fetch_chapters(series_id: str) -> List[Dict[str, Any]]:
    resp = await db.select(
        "comic_chapters", eq={"series_id": series_id}, select="*",
        order="chapter_no.asc", limit=30, use_service_role=True,
    )
    return resp.json() if resp.status_code < 300 and isinstance(resp.json(), list) else []


async def _fetch_sections(chapter_id: str, full: bool = False) -> List[Dict[str, Any]]:
    fields = "*" if full else (
        "id,chapter_id,section_no,kind,title,summary,story_goal,knowledge_points,"
        "status,page_count,cover_url,error,updated_at"
    )
    resp = await db.select(
        "comic_sections",
        eq={"chapter_id": chapter_id}, select=fields,
        order="section_no.asc", limit=30, use_service_role=True,
    )
    return resp.json() if resp.status_code < 300 and isinstance(resp.json(), list) else []


async def _refresh_counts(series_id: str, chapter_id: str) -> None:
    sections = await _fetch_sections(chapter_id)
    ready = sum(1 for s in sections if s.get("status") == "ready")
    await _update_row("comic_chapters", chapter_id, {
        "section_count": len(sections), "ready_sections": ready,
    })
    chapters = await _fetch_chapters(series_id)
    total_ready = 0
    total_sections = 0
    for ch in chapters:
        secs = await _fetch_sections(ch["id"])
        total_sections += len(secs)
        total_ready += sum(1 for s in secs if s.get("status") == "ready")
    await _update_row("comic_series", series_id, {
        "chapter_count": len(chapters), "section_count": total_sections,
        "ready_sections": total_ready, "status": "ready",
    })


# ============================================================
# 建书
# ============================================================

def _style_key(style: str) -> str:
    return style if style in cg.STYLES else "jp_school"


def _angle_key(angle: str) -> str:
    return angle if angle in cg.ANGLES else "story"


async def ensure_series(
    syllabus_id: str,
    syllabus_name: str = "",
    style: str = "",
    angle: str = "",
    requester_id: str = "",
) -> Dict[str, Any]:
    syllabus = SYLLABI_BY_ID.get(syllabus_id)
    if not syllabus:
        raise ValueError("未知考纲")
    style = _style_key(style)
    angle = _angle_key(angle)
    resp = await db.select(
        "comic_series",
        eq={"syllabus_id": syllabus_id, "style": style, "angle": angle},
        select="*", limit=1, use_service_role=True,
    )
    existing = resp.json() if resp.status_code < 300 and isinstance(resp.json(), list) else []
    if existing:
        detail = await series_detail(existing[0]["id"])
        return {"series": detail or existing[0], "triggered": 0}

    outline = await build_outline(syllabus)
    series_id = str(uuid.uuid4())
    chapters = outline["chapters"]
    section_count = 1 + sum(len(c.get("sections") or []) for c in chapters)
    requester = requester_id if re.match(r"^[0-9a-fA-F-]{36}$", requester_id or "") else None
    series_row = {
        "id": series_id,
        "syllabus_id": syllabus_id,
        "syllabus_name": syllabus.get("name") or syllabus_name or syllabus_id,
        "subject": syllabus_id,
        "title": outline.get("title") or f"{syllabus.get('name')}漫画书",
        "subtitle": outline.get("subtitle") or "",
        "synopsis": outline.get("synopsis") or "",
        "story_goal": outline.get("story_goal") or "",
        "style": style,
        "angle": angle,
        "status": "ready",
        "outline": outline,
        "chapter_count": 1 + len(chapters),
        "section_count": section_count,
        "ready_sections": 0,
        "model": settings.COMIC_SCRIPT_MODEL,
        "image_model": settings.COMIC_IMAGE_MODEL,
        "requester_id": requester,
        "created_at": _now(),
        "updated_at": _now(),
    }
    await _insert("comic_series", series_row)

    # 序章 = 章 0，下面挂 1 节
    pro = outline.get("prologue") or {}
    pro_chapter_id = str(uuid.uuid4())
    await _insert("comic_chapters", {
        "id": pro_chapter_id,
        "series_id": series_id,
        "chapter_no": 0,
        "kind": "prologue",
        "dimension": "",
        "title": pro.get("title") or "序章",
        "summary": pro.get("summary") or "",
        "story_goal": pro.get("story_goal") or "",
        "art_theme": pro.get("art_theme") or "",
        "section_count": 1,
        "ready_sections": 0,
        "created_at": _now(),
        "updated_at": _now(),
    })
    pro_section_id = str(uuid.uuid4())
    await _insert("comic_sections", {
        "id": pro_section_id,
        "chapter_id": pro_chapter_id,
        "section_no": 0,
        "kind": "prologue",
        "title": pro.get("title") or "序章",
        "summary": pro.get("summary") or "",
        "story_goal": pro.get("story_goal") or "",
        "knowledge_points": [],
        "status": "pending",
        "page_count": PROLOGUE_PAGES,
        "created_at": _now(),
        "updated_at": _now(),
    })

    for ch in chapters:
        chapter_id = str(uuid.uuid4())
        sections = ch.get("sections") or []
        await _insert("comic_chapters", {
            "id": chapter_id,
            "series_id": series_id,
            "chapter_no": ch["no"],
            "kind": "chapter",
            "dimension": ch.get("dimension") or "",
            "title": ch.get("title") or f"第{ch['no']}章",
            "summary": ch.get("summary") or "",
            "story_goal": ch.get("story_goal") or "",
            "art_theme": ch.get("art_theme") or "",
            "section_count": len(sections),
            "ready_sections": 0,
            "created_at": _now(),
            "updated_at": _now(),
        })
        for sec in sections:
            await _insert("comic_sections", {
                "id": str(uuid.uuid4()),
                "chapter_id": chapter_id,
                "section_no": sec["no"],
                "kind": "section",
                "title": sec.get("title") or f"第{sec['no']}节",
                "summary": sec.get("summary") or "",
                "story_goal": sec.get("story_goal") or "",
                "knowledge_points": sec.get("knowledge_points") or [],
                "status": "pending",
                "page_count": SECTION_PAGES,
                "created_at": _now(),
                "updated_at": _now(),
            })

    _enqueue(pro_section_id)
    detail = await series_detail(series_id)
    return {"series": detail or series_row, "triggered": 1}


# ============================================================
# 查询
# ============================================================

SUMMARY_FIELDS = (
    "id,syllabus_id,syllabus_name,subject,title,subtitle,synopsis,story_goal,"
    "style,angle,status,cover_url,chapter_count,section_count,ready_sections,"
    "views_count,created_at,updated_at,error"
)


async def list_series(subject: str = "", limit: int = 60) -> List[Dict[str, Any]]:
    eq = {"subject": subject} if subject else None
    resp = await db.select(
        "comic_series", eq=eq, select=SUMMARY_FIELDS,
        order="created_at.desc", limit=limit, use_service_role=True,
    )
    return resp.json() if resp.status_code < 300 and isinstance(resp.json(), list) else []


async def series_detail(series_id: str) -> Optional[Dict[str, Any]]:
    series = await _fetch_one("comic_series", series_id)
    if not series:
        return None
    chapters = await _fetch_chapters(series_id)
    out_chapters = []
    for ch in chapters:
        sections = await _fetch_sections(ch["id"])
        out_chapters.append({
            **{k: ch.get(k) for k in (
                "id", "chapter_no", "kind", "dimension", "title", "summary",
                "story_goal", "art_theme", "backdrop_url", "section_count",
                "ready_sections",
            )},
            "sections": sections,
        })
    series["chapters"] = out_chapters
    return series


async def section_detail(section_id: str) -> Optional[Dict[str, Any]]:
    section = await _fetch_one("comic_sections", section_id)
    if not section:
        return None
    chapter = await _fetch_one("comic_chapters", section["chapter_id"])
    if not chapter:
        return None
    series = await _fetch_one("comic_series", chapter["series_id"])
    if not series:
        return None
    return {
        **section,
        "chapter": {k: chapter.get(k) for k in (
            "id", "chapter_no", "kind", "dimension", "title", "summary",
            "story_goal", "art_theme", "backdrop_url", "backdrop_raw_url",
        )},
        "series": {k: series.get(k) for k in (
            "id", "syllabus_id", "syllabus_name", "title", "subtitle",
            "synopsis", "story_goal", "style", "angle", "cover_url",
        )},
    }


async def increment_series_view(series_id: str) -> None:
    row = await _fetch_one("comic_series", series_id)
    if row:
        await _update_row("comic_series", series_id, {
            "views_count": int(row.get("views_count") or 0) + 1,
        })


async def retry_section(section_id: str) -> bool:
    row = await _fetch_one("comic_sections", section_id)
    if not row:
        return False
    if row.get("status") == "ready":
        return True
    await _update_row("comic_sections", section_id, {
        "status": "pending", "attempts": 0, "error": None,
    })
    _enqueue(section_id)
    return True


async def ensure_section(section_id: str) -> Dict[str, Any]:
    row = await _fetch_one("comic_sections", section_id)
    if not row:
        raise ValueError("节不存在")
    if row.get("status") in ("ready", "generating"):
        return row
    await _update_row("comic_sections", section_id, {"status": "pending", "error": None})
    _enqueue(section_id)
    return {**row, "status": "pending"}


# ============================================================
# 生成：封面 / 章底图 / 节脚本 / 节页面
# ============================================================

def _blur_backdrop(raw: bytes) -> bytes:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img = ImageOps.fit(img, (1280, 720), Image.LANCZOS)
    img = img.filter(ImageFilter.GaussianBlur(radius=26))
    img = ImageEnhance.Brightness(img).enhance(0.72)
    buf = io.BytesIO()
    img.save(buf, format="WEBP", quality=82, method=4)
    return buf.getvalue()


async def _upload_bytes(path: str, data: bytes, content_type: str = "image/webp") -> str:
    for attempt in range(2):
        try:
            resp = await db.storage_upload(
                settings.COMIC_BUCKET, path, data,
                content_type=content_type, upsert=True, use_service_role=True,
            )
            if resp.status_code < 300:
                return cg._public_url(path)
            logger.warning(f"漫画底图上传失败 {resp.status_code}: {resp.text[:160]}")
        except Exception as exc:
            logger.warning(f"漫画底图上传异常({attempt + 1}/2): {exc}")
        await asyncio.sleep(1.5 * (attempt + 1))
    return cg._data_uri(data, "image/webp")


async def _generate_cover(series: Dict[str, Any]) -> str:
    if series.get("cover_url"):
        return series["cover_url"]
    style = cg._style(series.get("style") or "jp_school")
    prompt = (
        f'{style["prefix"]}。竖版漫画书封面插画，无任何文字、无字母、无 logo、无水印、无签名。'
        f'书名主题：{series.get("title") or ""}；简介：{series.get("synopsis") or ""}；'
        f'故事目标：{series.get("story_goal") or ""}。'
        f'画面：小基（蓝色连帽衫、圆框眼镜、深蓝书包）、小知（白色校服外套、粉色围巾、马尾）、'
        f'知老师（棕色长风衣、圆框眼镜）在考纲世界入口，前景有地图/书本/时钟等象征物；'
        f'构图饱满、有冒险感，留出上方 1/4 作为书名区（不要写字）。'
        f'画面比例 3:4。'
    )
    data = await cg.generate_image(prompt, cg._negative(style), "864x1152")
    payload = cg._to_webp(data)
    url = await _upload_bytes(f'series/{series["id"]}/cover.webp', payload)
    await _update_row("comic_series", series["id"], {"cover_url": url})
    return url


async def _ensure_chapter_backdrop(chapter: Dict[str, Any], series: Dict[str, Any]) -> str:
    if chapter.get("backdrop_url"):
        return chapter["backdrop_url"]
    style = cg._style(series.get("style") or "jp_school")
    prompt = (
        f'{style["prefix"]}。竖屏条漫的章级背景底图，无人物、无文字、无字母、无 logo、无水印、无签名。'
        f'本章视觉主题：{chapter.get("art_theme") or chapter.get("title") or ""}。'
        f'场景要有前景/中景/背景层次（桌面、窗、路灯、书页、时间线等），'
        f'光影明确、氛围统一，适合作为模糊阅读背景；画面比例 16:9。'
    )
    data = await cg.generate_image(prompt, cg._negative(style), "1280x720")
    raw = cg._to_webp(data)
    blurred = _blur_backdrop(data)
    raw_url = await _upload_bytes(f'{chapter["id"]}/backdrop.webp', raw)
    blur_url = await _upload_bytes(f'{chapter["id"]}/backdrop_blur.webp', blurred)
    await _update_row("comic_chapters", chapter["id"], {
        "backdrop_raw_url": raw_url, "backdrop_url": blur_url,
    })
    return blur_url


def _section_plan_text(page_count: int) -> str:
    layouts = cg._page_layouts(cg.AUTO_LAYOUT, page_count)
    beats = cg._page_beats(cg.AUTO_LAYOUT, page_count)
    lines = []
    for i, (lk, beat) in enumerate(zip(layouts, beats), 1):
        lines.append(
            f"- 第 {i} 页：{lk} {cg.LAYOUTS[lk]['name']}（{cg.LAYOUTS[lk]['panels']} 格）"
            f"· 节拍：{cg.BEATS.get(beat, beat)}"
        )
    return "\n".join(lines)


def _build_section_prompt(section: Dict[str, Any], chapter: Dict[str, Any], series: Dict[str, Any]) -> str:
    page_count = int(section.get("page_count") or SECTION_PAGES)
    style = cg._style(series.get("style") or "jp_school")
    kps = section.get("knowledge_points") or []
    kp_lines = "\n".join(
        f"- {kp.get('name')}：{kp.get('one_line') or '本节要讲清的知识点'}" for kp in kps
    ) or "- 本节是序章/过渡，不展开具体知识点"
    kind_label = "序章" if section.get("kind") == "prologue" else (
        f"第 {chapter.get('chapter_no')} 章 · 第 {section.get('section_no')} 节"
    )
    return f"""你是漫画编剧 + 教研老师，为《{series.get('title')}》写{kind_label}「{section.get('title')}」。

本书目标：{series.get('story_goal') or ''}
本章：{chapter.get('title')}（{chapter.get('summary') or ''}）
本节梗概：{section.get('summary') or ''}
本节故事目标：{section.get('story_goal') or ''}
画风：{style['name']}
{style['prefix']}

本节知识点（只能通过 narrator 旁白讲解，不能塞进角色对白）：
{kp_lines}

固定角色（只能使用这些，id 必须原样使用）：
{cg._cast_line()}

【旁白规则（最高优先）】
1. 每页至少 1 条 narrator caption（旁白），用简洁的教材批注口吻讲本节知识点；每页 1–2 条。
2. 角色对白只服务故事、情绪、冲突和行动，禁止让角色念定义、公式、知识点或课本原句。
3. 旁白可以交代时间/地点/背景；sfx 全书 2–4 个。
4. 知识点必须覆盖本节全部条目，顺序自然；不要新增本节之外的知识点。
5. 故事要能独立成篇：钩子 → 尝试/冲突 → 旁白讲解 → 小例子/行动 → 收束。

【排版与密度】
排版：自动节奏，必须正好 {page_count} 页；逐页计划（不能多也不能少）：
{_section_plan_text(page_count)}
每页气泡约为格数的 1.5–2 倍；每格最多 3 条；每页最多 1 个纯画面格（0 气泡，且必须是 splash/detail）。
每条文字 ≤30 字（硬上限 60）。

【画面】
1. 每个 scene 写 40–70 字：环境 + 人物动作/互动 + 一个关键道具/视觉细节。
2. 每页至少 2 种镜头；全书至少 4 种；关键揭示用 splash；至少 1 个 detail 把抽象概念转成道具/图解。
3. 本章视觉母题：{chapter.get('art_theme') or ''}；至少 3 页出现，且不能是文字或公式。
4. 画面本身绝对不能出现文字——黑板、书本、屏幕、海报一律留空或抽象图形。

【角色一致性（最高优先）】
外观与固定着装由 bible 决定；action 只写动作/表情/走位，禁止换装、脱外套、摘围巾、换发型。

【知识卡】
3 条要点（每条 ≤40 字）+ 2 道单选（每题 4 个选项、answer 0~3、explain ≤60 字），只考本节知识点。

【硬性要求】
1. pages 必须正好 {page_count} 页；每页 panels 必须与逐页计划一致。
2. 每页必须有 beat 字段，值只能是 hook/setup/attempt/explain/detail/example/pitfall/transfer/mnemonic/recap。
3. 严格只输出 JSON，不要 markdown、不要解释、不要注释。
4. 不允许把本节知识点写进角色对白；知识点只允许出现在 speaker=narrator、type=caption 的气泡里。

严格按这个 schema 输出：
{cg._SCRIPT_SCHEMA}"""


def _validate_section_script(script: Dict[str, Any], spec: Dict[str, Any],
                             section: Optional[Dict[str, Any]] = None) -> List[str]:
    errors = cg._validate_script(script, spec, cg.AUTO_LAYOUT)
    # 序章不展开知识点，允许知识卡为空；正节仍按 3 点 + 2 题要求。
    if section and section.get("kind") == "prologue":
        errors = [e for e in errors if not e.startswith("knowledge_card")]
    for i, page in enumerate(script.get("pages") or [], 1):
        captions = [
            b for panel in (page.get("panels") or [])
            for b in (panel.get("bubbles") or [])
            if b.get("type") == "caption" and b.get("speaker") == "narrator"
        ]
        if not captions:
            errors.append(f"第 {i} 页缺少 narrator 旁白讲解")
    return errors


async def _generate_section_script(section: Dict[str, Any], chapter: Dict[str, Any],
                                   series: Dict[str, Any]) -> Dict[str, Any]:
    page_count = int(section.get("page_count") or SECTION_PAGES)
    spec = {
        "knowledge_key": section["id"],
        "knowledge_name": section.get("title") or "漫画节",
        "subject": series.get("syllabus_id") or "",
        "page_count": page_count,
    }
    prompt = _build_section_prompt(section, chapter, series)
    script = await cg._call_script(prompt, 0.75)
    script = cg._normalize_script(script, spec, cg.AUTO_LAYOUT)
    errors = _validate_section_script(script, spec, section)
    if errors:
        logger.info(f"🩹 考纲漫画节质检未过，修补一次：{errors[:4]}")
        repair = cg._REPAIR_PROMPT.format(
            errors="\n".join(f"- {e}" for e in errors),
            schema=cg._SCRIPT_SCHEMA,
            previous=json.dumps(script, ensure_ascii=False)[:30000],
        )
        script2 = await cg._call_script(repair, 0.35)
        script2 = cg._normalize_script(script2, spec, cg.AUTO_LAYOUT)
        errors2 = _validate_section_script(script2, spec, section)
        if errors2:
            raise RuntimeError("考纲漫画节两次质检未通过：" + "；".join(errors2[:4]))
        script = script2
    if not script.get("motif"):
        script["motif"] = chapter.get("art_theme") or ""
    return script


async def _generate_section(section_id: str) -> None:
    section = await _fetch_one("comic_sections", section_id)
    if not section or section.get("status") == "ready":
        return
    chapter = await _fetch_one("comic_chapters", section["chapter_id"])
    if not chapter:
        raise RuntimeError("节所属章节不存在")
    series = await _fetch_one("comic_series", chapter["series_id"])
    if not series:
        raise RuntimeError("节所属漫画书不存在")

    await _update_row("comic_sections", section_id, {"status": "generating", "error": None})
    await _ensure_chapter_backdrop(chapter, series)
    if not series.get("cover_url"):
        await _generate_cover(series)

    script = await _generate_section_script(section, chapter, series)
    pages, cover = await cg._generate_pages(
        section_id, script, series.get("style") or "jp_school", cg.AUTO_LAYOUT,
    )
    await _update_row("comic_sections", section_id, {
        "status": "ready",
        "page_count": len(pages),
        "cover_url": cover or chapter.get("backdrop_url"),
        "pages": pages,
        "script": script,
        "knowledge_card": script.get("knowledge_card") or {},
        "model": settings.COMIC_SCRIPT_MODEL,
        "image_model": settings.COMIC_IMAGE_MODEL,
        "error": None,
    })
    await _refresh_counts(series["id"], chapter["id"])
    logger.info(f"✅ 考纲漫画节就绪: {series.get('title')} · {chapter.get('title')} · {section.get('title')}")


# ============================================================
# 队列
# ============================================================

_queue: asyncio.Queue = asyncio.Queue()
_pending: set = set()
_retries: Dict[str, int] = {}


def _enqueue(section_id: str) -> None:
    if section_id in _pending:
        return
    _pending.add(section_id)
    _queue.put_nowait(section_id)


async def _worker_loop(index: int) -> None:
    logger.info(f"📚 考纲漫画 worker[{index}] 启动")
    while True:
        section_id = await _queue.get()
        requeue = False
        try:
            await _generate_section(section_id)
            _retries.pop(section_id, None)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            count = _retries.get(section_id, 0) + 1
            if count <= 1:
                _retries[section_id] = count
                logger.warning(f"⚠️ 考纲漫画节异常，5 秒后重排（{count}/2）: {exc}")
                requeue = True
            else:
                _retries.pop(section_id, None)
                row = await _fetch_one("comic_sections", section_id)
                await _update_row("comic_sections", section_id, {
                    "status": "failed", "error": str(exc)[:500],
                    "attempts": int((row or {}).get("attempts") or 0) + 1,
                })
                logger.error(f"❌ 考纲漫画节生成失败: {exc}")
        finally:
            _pending.discard(section_id)
            _queue.task_done()
            if requeue:
                await asyncio.sleep(5)
                _enqueue(section_id)


def start_series_worker() -> asyncio.Task:
    tasks = [
        asyncio.create_task(_worker_loop(i))
        for i in range(max(1, settings.COMIC_WORKERS))
    ]
    return asyncio.ensure_future(asyncio.gather(*tasks))


async def startup_check() -> None:
    try:
        resp = await db.select("comic_series", select="id", limit=1, use_service_role=True)
        if resp.status_code == 404:
            logger.warning(
                "⚠️ 考纲漫画表不存在：请先在 Supabase SQL Editor 执行 "
                "backend/sql/comic_series_tables.sql"
            )
    except Exception as exc:
        logger.warning(f"⚠️ 考纲漫画自检失败（不影响其他模块）: {exc}")
