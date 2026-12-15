# -*- coding: utf-8 -*-
"""随堂记录 · 屏幕 + 语音 → 结构化课堂笔记

第一版只做「分析」：前端录下屏幕关键帧与带时间戳的转写，提交到这里，
后端用视觉模型理解幻灯片、再把转写按时间对齐到每一页，最后让 LLM
生成带来源锚点的笔记。

为什么先不做文件级 ASR：
  现有讯飞 iat 是实时流式接口，按 40ms 一帧发送；把 90 分钟音频传进来
  要跑 90 分钟。课堂录音的转写先由前端实时完成（浏览器 SpeechRecognition
  或 App 端 ASR），后端只负责「理解 + 对齐 + 笔记」。
"""
import asyncio
import base64
import json
import re
from datetime import datetime, timezone
from typing import Any, List, Optional

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from agents.llm_client import call_llm, call_llm_vision
from config import settings
from logging_config import logger
from services import doc_ingest
from services.supabase import get_supabase_service_headers
from utils.auth_middleware import get_current_user, verify_user_match
from utils.reputation_gate import ai_quota_gate
from utils.xunfei_client import XunfeiClient

router = APIRouter(prefix="/classroom", tags=["随堂记录"])

MAX_SLIDES = 30
MAX_TRANSCRIPT_SEGMENTS = 800
VISION_CONCURRENCY = 3
# 批量 ASR：60s 16k PCM 约 1.9MB；6MB 给 WAV 容器和重采样留余量。
MAX_ASR_CHUNKS = 12
MAX_ASR_CHUNK_BYTES = 6 * 1024 * 1024
MAX_ASR_TOTAL_BYTES = 24 * 1024 * 1024


class TranscriptSegment(BaseModel):
    start_ms: int = 0
    end_ms: int = 0
    text: str = ""


class SlideFrame(BaseModel):
    ts_ms: int = 0
    image_url: str = ""
    # 可选：前端已知的页面尺寸；不影响理解，只用于兜底。
    width: int = 0
    height: int = 0


class MaterialIn(BaseModel):
    name: str = ""
    kind: str = ""
    text: str = ""


class AnalyzeRequest(BaseModel):
    title: str = ""
    duration_ms: int = 0
    transcript: List[TranscriptSegment] = Field(default_factory=list)
    slides: List[SlideFrame] = Field(default_factory=list)
    materials: List[MaterialIn] = Field(default_factory=list)
    # 用户在笔记上标错的内容；重生成时作为硬约束传给模型。
    flags: List[dict] = Field(default_factory=list)


class KnowledgePointIn(BaseModel):
    name: str
    category: str = ""
    sub_category: str = ""
    subject: str = ""


class QuestionActionReq(BaseModel):
    title: str = ""
    knowledge_points: List[KnowledgePointIn] = Field(default_factory=list)
    count_per_point: int = 1
    difficulty: str = "中等"


class ComicActionReq(BaseModel):
    knowledge_points: List[KnowledgePointIn] = Field(default_factory=list)
    style: str = ""


class LiveSummaryRequest(BaseModel):
    title: str = ""
    transcript: List[TranscriptSegment] = Field(default_factory=list)
    previous_summary: str = ""


class SessionSaveRequest(BaseModel):
    title: str = ""
    duration_ms: int = 0
    transcript: List[dict] = Field(default_factory=list)
    slides: List[dict] = Field(default_factory=list)
    materials: List[dict] = Field(default_factory=list)
    notes: dict = Field(default_factory=dict)
    live_summary: Optional[dict] = None
    thumbnail: str = ""


class SessionDraftRequest(SessionSaveRequest):
    """移动端草稿：比旧保存多课程、来源、术语与纠错字段。"""

    course_id: Optional[str] = None
    course_name: str = ""
    source: str = "app"
    terms: List[dict] = Field(default_factory=list)
    corrections: dict = Field(default_factory=dict)


class SessionPatchRequest(BaseModel):
    """带版本号的增量更新；字段为 None 表示不改。"""

    base_version: int
    title: Optional[str] = None
    duration_ms: Optional[int] = None
    transcript: Optional[List[dict]] = None
    slides: Optional[List[dict]] = None
    materials: Optional[List[dict]] = None
    notes: Optional[dict] = None
    live_summary: Optional[dict] = None
    thumbnail: Optional[str] = None
    course_id: Optional[str] = None
    course_name: Optional[str] = None
    status: Optional[str] = None
    terms: Optional[List[dict]] = None
    corrections: Optional[dict] = None


class ReanalyzeRequest(BaseModel):
    """按修正后的内容重生成；不传的字段用会话里已有的。"""

    title: Optional[str] = None
    duration_ms: Optional[int] = None
    transcript: Optional[List[dict]] = None
    slides: Optional[List[dict]] = None
    materials: Optional[List[dict]] = None
    terms: Optional[List[dict]] = None
    # 标错记录：[{scope, target, reason}]；不传则用会话里保存的 corrections.flags。
    flags: Optional[List[dict]] = None


class SessionRollbackRequest(BaseModel):
    """回滚到某个历史版本：用快照内容生成一个新版本，旧版本不删。"""

    version: int = Field(ge=1)
    base_version: int = Field(ge=1)


class AsrChunkIn(BaseModel):
    """离线补传的一个音频分片；seq 由客户端按时间递增。"""

    seq: int = Field(ge=0)
    audio_base64: str = ""
    format: str = "wav"


class BatchAsrRequest(BaseModel):
    chunks: List[AsrChunkIn] = Field(default_factory=list)
    # 可选：带上会话 id 时校验归属，避免跨用户借用。
    session_id: Optional[str] = None


class SessionCopyRequest(BaseModel):
    """版本冲突时的「另存副本」：复制会话，可带上本地修改。"""

    title: Optional[str] = None
    transcript: Optional[List[dict]] = None
    notes: Optional[dict] = None
    corrections: Optional[dict] = None
    source: Optional[str] = None


def _clean_text(v: Any) -> str:
    return re.sub(r"\s+", " ", str(v or "")).strip()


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


def align_slides(
    transcript: List[dict],
    slides: List[dict],
    duration_ms: int = 0,
) -> List[dict]:
    """把转写按时间窗口分配到幻灯片。

    纯函数，便于测试。规则：
      · 幻灯片按 ts_ms 升序；
      · 第 i 页窗口 = [ts_i, ts_{i+1})，最后一页到 duration_ms（未知则到无穷）；
      · 与窗口有交集的转写整段归入该页（不做句内切分，避免破坏语义）；
      · 第一页之前的内容归第一页；没有幻灯片时合成一页。
    """
    segs = sorted(
        [s for s in transcript if _clean_text(s.get("text"))],
        key=lambda s: int(s.get("start_ms") or 0),
    )
    frames = sorted(
        [s for s in slides if s.get("image_url")],
        key=lambda s: int(s.get("ts_ms") or 0),
    )

    if not frames:
        total = int(duration_ms or (segs[-1].get("end_ms") if segs else 0) or 0)
        return [{
            "index": 1,
            "ts_ms": 0,
            "start_ms": 0,
            "end_ms": total,
            "image_url": "",
            "segments": [
                {
                    "id": i,
                    "start_ms": int(s.get("start_ms") or 0),
                    "end_ms": int(s.get("end_ms") or 0),
                    "text": _clean_text(s.get("text")),
                }
                for i, s in enumerate(segs)
            ],
        }]

    out = []
    for i, f in enumerate(frames):
        start = int(f.get("ts_ms") or 0)
        end = int(frames[i + 1].get("ts_ms") or 0) if i + 1 < len(frames) else int(duration_ms or 0)
        assigned = []
        for j, s in enumerate(segs):
            ss = int(s.get("start_ms") or 0)
            se = int(s.get("end_ms") or ss)
            if i == 0 and se <= start:
                assigned.append((j, s))
            elif se > start and (end <= 0 or ss < end):
                assigned.append((j, s))
        out.append({
            "index": i + 1,
            "ts_ms": start,
            "start_ms": start,
            "end_ms": end if end > 0 else start,
            "image_url": f.get("image_url") or "",
            "segments": [
                {
                    "id": j,
                    "start_ms": int(s.get("start_ms") or 0),
                    "end_ms": int(s.get("end_ms") or 0),
                    "text": _clean_text(s.get("text")),
                }
                for j, s in assigned
            ],
        })
    return out


@router.post("/material")
async def parse_material(
    file: UploadFile = File(...),
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """解析本课资料（PPT/PDF/Word/Excel/文本/图片），返回给前端拼进分析请求。

    只解析、不落盘；正文由前端随 analyze 一起提交。视频不在这里解析：
    课堂视频建议直接走屏幕录制，或前端抽帧后当幻灯片提交。
    """
    verify_user_match(user_id, current_user)
    data = await file.read()
    if len(data) > doc_ingest.MAX_FILE_BYTES:
        raise HTTPException(status_code=413, detail="文件不能超过 20MB")
    filename = file.filename or "资料"
    mime = file.content_type or ""
    ok, message = doc_ingest.check_supported(filename, mime)
    if not ok:
        raise HTTPException(status_code=400, detail=message)
    try:
        result = await doc_ingest.ingest(data, filename, mime)
    except doc_ingest.UnsupportedFile as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:  # noqa: BLE001
        logger.info(f"[classroom] 资料解析失败 {filename}: {e}")
        raise HTTPException(status_code=400, detail="资料解析失败，请换一份文件") from e
    return {
        "filename": result.filename,
        "kind": result.source_type,
        "text": result.text_excerpt(12000),
        "chars": sum(len(c.text or "") for c in result.chunks),
        "warnings": result.warnings[:5],
    }


_VISION_PROMPT = """这是大学课堂录屏中的一页幻灯片或屏幕画面。只做文字与版面识别：
1) 页面标题；2) 按版面顺序整理的正文文字与要点；3) 公式/代码/图表标题（如果有）。
不要描述人物、动作、场景，也不要分析画面里没有的文字。
只输出 JSON，不要任何其他文字：
{"title":"页面标题","text":"按阅读顺序整理的页面文字与要点","formulas":["公式或代码"],"diagram":"图表/图示的简要说明，没有则空字符串"}
不要编造页面里没有的内容；看不清的字段留空。"""


def _ocr_slide(slide: dict) -> dict:
    """视觉理解单页；失败返回空结构，不阻断整堂课。"""
    url = slide.get("image_url") or ""
    if not url:
        return {"title": "", "text": "", "formulas": [], "diagram": ""}
    try:
        raw = call_llm_vision(url, _VISION_PROMPT, temperature=0.2,
                              purpose="classroom_slide")
        parsed = _parse_json(raw) or {}
        return {
            "title": _clean_text(parsed.get("title")),
            "text": _clean_text(parsed.get("text")),
            "formulas": [_clean_text(x) for x in (parsed.get("formulas") or [])
                         if _clean_text(x)][:10],
            "diagram": _clean_text(parsed.get("diagram")),
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"[classroom] 幻灯片理解失败 index={slide.get('index')}: {e}")
        return {"title": "", "text": "", "formulas": [], "diagram": ""}


def _parse_knowledge_points(raw: Any) -> List[dict]:
    out = []
    seen = set()
    for item in (raw or []):
        if isinstance(item, str):
            item = {"name": item}
        if not isinstance(item, dict):
            continue
        name = _clean_text(item.get("name"))
        if not name or name in seen:
            continue
        seen.add(name)
        out.append({
            "name": name,
            "category": _clean_text(item.get("category")),
            "sub_category": _clean_text(item.get("sub_category")),
            "reason": _clean_text(item.get("reason")),
        })
    return out[:8]


def _fallback_notes(material: List[dict]) -> dict:
    """模型不可用时的保守结果：只用已抽取的页面文字与转写，不乱编。"""
    slides = []
    for m in material:
        segs = m.get("segments") or []
        body = _clean_text(m.get("slide_text"))
        points = []
        for s in segs[:6]:
            points.append({
                "text": _clean_text(s.get("text"))[:120],
                "start_ms": int(s.get("start_ms") or 0),
                "end_ms": int(s.get("end_ms") or 0),
                "uncertain": True,
            })
        slides.append({
            "index": m["index"],
            "ts_ms": m.get("ts_ms", 0),
            "title": _clean_text(m.get("slide_title")) or f"第 {m['index']} 页",
            "summary": body[:160],
            "points": points,
            "terms": [],
            "questions": [],
        })
    return {
        "summary": "",
        "outline": [],
        "chapters": [],
        "todos": [],
        "knowledge_points": [],
        "slides": slides,
        "analysis_status": "fallback",
    }


def _normalize_notes(parsed: dict, material: List[dict]) -> dict:
    """把模型输出收敛到前端能直接渲染的结构，并校验来源锚点。"""
    by_index = {m["index"]: m for m in material}
    raw_slides = parsed.get("slides") if isinstance(parsed, dict) else None
    if not isinstance(raw_slides, list):
        return _fallback_notes(material)

    slides = []
    for raw in raw_slides:
        if not isinstance(raw, dict):
            continue
        idx = int(raw.get("index") or 0)
        m = by_index.get(idx)
        if not m:
            continue
        seg_by_id = {s["id"]: s for s in (m.get("segments") or [])}
        points = []
        for p in (raw.get("points") or []):
            if isinstance(p, str):
                p = {"text": p}
            if not isinstance(p, dict):
                continue
            text = _clean_text(p.get("text"))
            if not text:
                continue
            ids = p.get("segments") or p.get("segment_ids") or []
            if not isinstance(ids, list):
                ids = [ids]
            picked = [seg_by_id[int(x)] for x in ids if str(x).isdigit() and int(x) in seg_by_id]
            if picked:
                start = min(int(s.get("start_ms") or 0) for s in picked)
                end = max(int(s.get("end_ms") or start) for s in picked)
            else:
                start = int(p.get("start_ms") or m.get("ts_ms") or 0)
                end = int(p.get("end_ms") or start)
            points.append({
                "text": text,
                "start_ms": start,
                "end_ms": end,
                "uncertain": bool(p.get("uncertain")),
            })
        terms = []
        for t in (raw.get("terms") or []):
            if isinstance(t, str):
                t = {"term": t}
            if not isinstance(t, dict):
                continue
            term = _clean_text(t.get("term"))
            if term:
                terms.append({"term": term,
                              "explain": _clean_text(t.get("explain"))})
        questions = [_clean_text(q) for q in (raw.get("questions") or [])
                     if _clean_text(q)][:5]
        slides.append({
            "index": idx,
            "ts_ms": m.get("ts_ms", 0),
            "title": _clean_text(raw.get("title")) or f"第 {idx} 页",
            "summary": _clean_text(raw.get("summary")),
            "points": points[:12],
            "terms": terms[:12],
            "questions": questions,
        })

    if not slides:
        return _fallback_notes(material)
    outline = [_clean_text(x) for x in (parsed.get("outline") or [])
               if _clean_text(x)][:12]
    chapters = []
    for c in (parsed.get("chapters") or []):
        if not isinstance(c, dict):
            continue
        title = _clean_text(c.get("title"))
        if not title:
            continue
        chapters.append({
            "title": title,
            "start_ms": int(c.get("start_ms") or 0),
            "end_ms": int(c.get("end_ms") or 0),
            "summary": _clean_text(c.get("summary")),
        })
    todos = [_clean_text(x) for x in (parsed.get("todos") or [])
             if _clean_text(x)][:8]
    knowledge_points = _parse_knowledge_points(parsed.get("knowledge_points"))
    if not knowledge_points:
        # 模型没给结构化知识点时，用术语兜底，保证出题/漫画按钮至少有候选。
        for s in slides:
            for t in (s.get("terms") or []):
                name = _clean_text(t.get("term"))
                if name and all(k["name"] != name for k in knowledge_points):
                    knowledge_points.append({
                        "name": name, "category": "", "sub_category": "",
                        "reason": "来自本页术语",
                    })
    return {
        "summary": _clean_text(parsed.get("summary")),
        "outline": outline,
        "chapters": chapters[:12],
        "todos": todos,
        "knowledge_points": knowledge_points[:8],
        "slides": slides,
        "analysis_status": "ok",
    }


_NOTES_PROMPT = """你是课堂笔记助手。材料包括：
- **课堂转写（主材料）**：按幻灯片时间窗分组，带 id、start_ms/end_ms；
- 幻灯片 OCR / 视觉理解文字（辅助材料）：只用于校正专有名词、标题和公式，
  不要用画面内容替代老师的讲解，也不要把画面里没讲的内容写成结论。

请输出整堂课总结、章节、待办，以及每一页的学习笔记。只根据材料，不要补充材料外的事实。
输出 JSON（不要其他文字）：
{
  "summary": "整堂课 3-5 句总结：讲了什么、重点是什么、哪里还没讲清",
  "outline": ["整堂课 3-8 条提纲"],
  "chapters": [
    {"title": "章节名", "start_ms": 0, "end_ms": 0, "summary": "这一节 1-2 句"}
  ],
  "todos": ["课后要复习 / 要做的 1-5 条"],
  "knowledge_points": [
    {"name": "知识点名称", "category": "学科/维度", "sub_category": "子分类", "reason": "来自哪页/哪段"}
  ],
  "slides": [
    {
      "index": 页码,
      "title": "本页标题",
      "summary": "本页 1-3 句总结",
      "points": [
        {"text": "要点", "segments": [引用到的转写片段 id], "uncertain": false}
      ],
      "terms": [{"term": "术语", "explain": "解释"}],
      "questions": ["用于复习的问题"]
    }
  ]
}
要求：
- points 必须能在给出的页面文字、资料或转写里找到依据；不确定的标 uncertain=true；
- segments 只填材料里真实存在的 id；找不到就留空数组；
- knowledge_points 提取 1-8 个可用于出题/生成漫画的知识点，按重要性排序；
- 每页 points 2-6 条、questions 1-3 条；宁可少写，不要编造。"""


_FLAG_SCOPE_LABEL = {
    "summary": "摘要",
    "outline": "提纲",
    "knowledge_points": "知识点",
    "slide": "逐页笔记",
    "terms": "术语",
    "notes": "笔记",
}


def _format_flags(flags: List[dict]) -> str:
    """把用户标错整理成提示词里的硬约束；空记录直接跳过。"""
    lines: List[str] = []
    for f in flags[:20]:
        if not isinstance(f, dict):
            continue
        scope = _clean_text(f.get("scope"))[:20]
        target = _clean_text(f.get("target"))[:200]
        reason = _clean_text(f.get("reason"))[:300]
        if not (target or reason):
            continue
        label = _FLAG_SCOPE_LABEL.get(scope, scope or "笔记")
        line = f"- {label}"
        if target:
            line += f"「{target}」"
        if reason:
            line += f"：{reason}"
        lines.append(line)
    return "\n".join(lines)


async def _analyze_core(body: AnalyzeRequest) -> dict:
    """分析一次随堂记录，返回按页组织、带时间锚点的笔记。"""

    transcript = [s.model_dump() for s in body.transcript[:MAX_TRANSCRIPT_SEGMENTS]]
    slides_all = [s.model_dump() for s in body.slides]
    if len(slides_all) > MAX_SLIDES:
        # 均匀抽样，保留开头和结尾；不要只取前 30 张。
        step = (len(slides_all) - 1) / (MAX_SLIDES - 1)
        slides = [slides_all[round(i * step)] for i in range(MAX_SLIDES)]
    else:
        slides = slides_all
    material = align_slides(transcript, slides, body.duration_ms)

    # 1) 视觉理解（限并发，失败单页降级）
    sem = asyncio.Semaphore(VISION_CONCURRENCY)

    async def _one(m: dict) -> dict:
        async with sem:
            ocr = await asyncio.to_thread(_ocr_slide, m)
        return {**m, "slide_title": ocr["title"],
                "slide_text": " ".join(x for x in [
                    ocr["text"], ocr["diagram"],
                    "；".join(ocr["formulas"]),
                ] if x)}

    material = list(await asyncio.gather(*[_one(m) for m in material]))

    materials_text = "\n\n".join(
        f"[资料：{m.name}]\n{m.text[:4000]}"
        for m in body.materials[:5]
        if _clean_text(m.text)
    )

    if not any(m.get("slide_text") or m.get("segments") for m in material) and not materials_text:
        return {
            "success": True,
            "title": body.title or "随堂记录",
            "outline": [],
            "knowledge_points": [],
            "slides": [],
            "analysis_status": "empty",
        }

    # 只有资料、没有屏幕帧时，把资料正文挂到合成页上：
    # 这样提示词和 fallback 都能把它当“本页内容”，不会生成一页空白。
    if materials_text and len(material) == 1 and not material[0].get("slide_text"):
        material[0]["slide_text"] = materials_text[:6000]

    # 2) 生成笔记；失败走 fallback
    prompt_material = [
        {
            "index": m["index"],
            "ts_ms": m.get("ts_ms", 0),
            "slide_title": m.get("slide_title", ""),
            "slide_text": m.get("slide_text", ""),
            "segments": m.get("segments", []),
        }
        for m in material
    ]
    prompt = _NOTES_PROMPT + "\n\n幻灯片材料：\n" + \
        json.dumps(prompt_material, ensure_ascii=False)
    if materials_text:
        prompt += "\n\n本课附带资料（同样可作为依据）：\n" + materials_text
    flags_text = _format_flags(body.flags)
    if flags_text:
        prompt += (
            "\n\n用户标错（以下内容用户已确认有误；重生成时必须修正，"
            "不要重复同样的错误）：\n" + flags_text
        )
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的课堂笔记助手，只输出 JSON。"},
                {"role": "user", "content": prompt},
            ],
            0.3,
            False,
            "classroom_notes",
        )
        parsed = _parse_json(raw)
        notes = _normalize_notes(parsed or {}, material) if parsed else _fallback_notes(material)
    except Exception as e:  # noqa: BLE001
        logger.info(f"[classroom] 笔记生成失败，走兜底: {e}")
        notes = _fallback_notes(material)

    return {
        "success": True,
        "title": body.title or "随堂记录",
        "duration_ms": body.duration_ms,
        "analysis_status": notes.get("analysis_status", "fallback"),
        "summary": notes.get("summary", ""),
        "outline": notes.get("outline", []),
        "chapters": notes.get("chapters", []),
        "todos": notes.get("todos", []),
        "knowledge_points": notes.get("knowledge_points", []),
        "slides": [
            {
                **n,
                "image_url": next(
                    (m.get("image_url") for m in material if m["index"] == n["index"]),
                    "",
                ),
            }
            for n in notes.get("slides", [])
        ],
    }


@router.post("/analyze")
async def analyze_class_session(
    body: AnalyzeRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """分析一次随堂记录，返回按页组织、带时间锚点的笔记。"""
    verify_user_match(user_id, current_user)
    return await _analyze_core(body)


@router.post("/asr")
async def batch_asr(
    body: BatchAsrRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
    _quota=Depends(ai_quota_gate("asr")),
):
    """离线补传的批量转写：按 seq 顺序返回，单分片失败不拖垮整批。

    每个分片 ≤60 秒音频（后端按字节上限兜底），并发 2 调讯飞；
    失败分片带 error 返回，客户端可只重试失败项。重复 seq 只取第一个，
    避免前端重试时把同一段转两遍。
    """
    verify_user_match(user_id, current_user)
    if not body.chunks:
        raise HTTPException(status_code=400, detail="没有可识别的音频分片")
    if len(body.chunks) > MAX_ASR_CHUNKS:
        raise HTTPException(
            status_code=400, detail=f"一次最多 {MAX_ASR_CHUNKS} 个分片"
        )
    if body.session_id:
        await _get_session_row(body.session_id, user_id)

    unique: dict = {}
    for chunk in sorted(body.chunks, key=lambda c: c.seq):
        unique.setdefault(chunk.seq, chunk)

    total = 0
    for chunk in unique.values():
        try:
            total += len(base64.b64decode(chunk.audio_base64 or "", validate=True))
        except Exception:
            continue
        if total > MAX_ASR_TOTAL_BYTES:
            raise HTTPException(status_code=400, detail="音频分片总量超过上限")

    client = XunfeiClient()
    sem = asyncio.Semaphore(2)

    async def _one(chunk: AsrChunkIn) -> dict:
        out = {"seq": chunk.seq, "text": "", "error": ""}
        try:
            raw = base64.b64decode(chunk.audio_base64 or "", validate=True)
        except Exception:
            out["error"] = "音频编码无效"
            return out
        if not raw:
            out["error"] = "音频为空"
            return out
        if len(raw) > MAX_ASR_CHUNK_BYTES:
            out["error"] = "分片超过 6MB"
            return out
        fmt = _clean_text(chunk.format)[:8].lower() or "wav"
        if fmt not in ("wav", "raw"):
            out["error"] = "只支持 wav / raw"
            return out
        try:
            async with sem:
                text = await asyncio.to_thread(
                    client.speech_to_text, raw, fmt, "classroom_batch_asr",
                )
            if text is None:
                out["error"] = "识别失败"
            else:
                out["text"] = text
        except Exception as e:  # noqa: BLE001
            logger.info(
                f"[classroom] 批量 ASR 分片 {chunk.seq} 失败: {e}"
            )
            out["error"] = "识别失败"
        return out

    items = sorted(
        await asyncio.gather(*[_one(c) for c in unique.values()]),
        key=lambda x: x["seq"],
    )
    ok = [x for x in items if not x["error"]]
    return {
        "success": bool(ok),
        "items": items,
        "text": "\n".join(x["text"] for x in ok if x["text"]),
        "ok": len(ok),
        "failed": len(items) - len(ok),
    }


def _fmt_ms(ms: int) -> str:
    n = max(0, int(ms or 0)) // 1000
    return f"{n // 60:02d}:{n % 60:02d}"


@router.post("/live-summary")
async def live_summary(
    body: LiveSummaryRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """课中实时纪要：以最近一段转写为主，输出短摘要（每约 2 分钟刷新一次）。"""
    verify_user_match(user_id, current_user)
    segs = [s for s in body.transcript if _clean_text(s.text)][-120:]
    if not segs:
        return {
            "success": True,
            "summary": "",
            "bullets": [],
            "keywords": [],
            "analysis_status": "empty",
        }
    text = "\n".join(
        f"[{_fmt_ms(s.start_ms)}] {_clean_text(s.text)}" for s in segs
    )[:8000]
    prompt = (
        "你是课堂实时纪要助手。下面是最近一段课堂语音转写（可能有识别错误）。"
        "请以转写为主，不要编造；不确定的内容不要写成确定结论。\n"
        "只输出 JSON："
        '{"summary":"2-4 句本段总结","bullets":["3-6 条重点"],'
        '"keywords":["3-8 个专名/术语"]}\n'
    )
    if body.previous_summary:
        prompt += f"\n上一版纪要（用于避免重复，不要照抄）：\n{body.previous_summary[:1200]}\n"
    prompt += f"\n课程：{body.title or '随堂记录'}\n转写：\n{text}"
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的课堂纪要助手，只输出 JSON。"},
                {"role": "user", "content": prompt},
            ],
            0.2,
            False,
            "classroom_live_summary",
        )
        parsed = _parse_json(raw) or {}
        summary = _clean_text(parsed.get("summary"))
        bullets = [_clean_text(x) for x in (parsed.get("bullets") or [])
                   if _clean_text(x)][:6]
        keywords = [_clean_text(x) for x in (parsed.get("keywords") or [])
                    if _clean_text(x)][:8]
        if not summary:
            raise ValueError("empty summary")
        return {
            "success": True,
            "summary": summary,
            "bullets": bullets,
            "keywords": keywords,
            "analysis_status": "ok",
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"[classroom] 实时纪要失败，走兜底: {e}")
        last = [ _clean_text(s.text) for s in segs[-3:] ]
        return {
            "success": True,
            "summary": " ".join(last)[:200],
            "bullets": last,
            "keywords": [],
            "analysis_status": "fallback",
        }


@router.post("/actions/questions")
async def generate_questions_from_session(
    body: QuestionActionReq,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """按随堂记录抽出的知识点，生成知识点级题目并打包成题集。

    复用现有出题链路 `generate_question_core`（会落库）和题集服务，
    不另造一套题库。
    """
    verify_user_match(user_id, current_user)
    # 一次最多 3 个知识点：出题是串行 LLM 调用，5 个容易把请求拖到几分钟。
    kps = [k for k in body.knowledge_points if _clean_text(k.name)][:3]
    if not kps:
        raise HTTPException(status_code=400, detail="没有可用于出题的知识点")

    from routers.questions import generate_question_core
    from services.question_sets import create_set

    count = max(1, min(int(body.count_per_point or 1), 2))
    difficulty = body.difficulty if body.difficulty in ("简单", "中等", "困难") else "中等"
    generated = []
    errors = []
    for kp in kps:
        for i in range(count):
            try:
                q = await generate_question_core(
                    user_id,
                    kp.category or "通用",
                    kp.name,
                    "选择题",
                    difficulty,
                    f"来源：随堂记录《{body.title or '本课'}》；知识点：{kp.name}。"
                    "题目要围绕该知识点，题干尽量联系本课场景。",
                    persist=True,
                )
                if isinstance(q, dict) and q.get("id"):
                    generated.append(q)
            except Exception as e:  # noqa: BLE001
                logger.info(f"[classroom] 出题失败 kp={kp.name}: {e}")
                errors.append({"knowledge_point": kp.name, "error": str(e)[:160]})

    set_row = None
    if generated:
        try:
            set_row = await create_set(
                user_id=user_id,
                name=f"随堂记录 · {body.title or '本课'}",
                description=f"按课堂知识点生成：{'、'.join(k.name for k in kps)}",
                question_ids=[q["id"] for q in generated],
                source="classroom",
                set_type="generated",
            )
        except Exception as e:  # noqa: BLE001
            logger.info(f"[classroom] 题集创建失败: {e}")
            errors.append({"knowledge_point": "题集", "error": "题目已生成，但题集创建失败"})

    return {
        "success": bool(generated),
        "set": set_row,
        "questions": generated,
        "count": len(generated),
        "errors": errors,
    }


@router.post("/actions/comics")
async def generate_comics_from_session(
    body: ComicActionReq,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """按随堂记录的知识点，调用现有漫画库 ensure 排队生成漫画。"""
    verify_user_match(user_id, current_user)
    kps = [k for k in body.knowledge_points if _clean_text(k.name)][:3]
    if not kps:
        raise HTTPException(status_code=400, detail="没有可用于生成漫画的知识点")

    from services import comic_gen

    results = []
    for kp in kps:
        subject = kp.subject or kp.category or ""
        try:
            res = await comic_gen.ensure_comics(
                knowledge_key="",
                knowledge_name=kp.name,
                subject=subject,
                style=body.style or "",
                requester_id=user_id,
                goal=1,
            )
            results.append({
                "knowledge_point": kp.name,
                "subject": subject,
                "books": res.get("books", []),
                "triggered": res.get("triggered", 0),
            })
        except Exception as e:  # noqa: BLE001
            logger.info(f"[classroom] 漫画排产失败 kp={kp.name}: {e}")
            results.append({
                "knowledge_point": kp.name,
                "subject": subject,
                "books": [],
                "triggered": 0,
                "error": str(e)[:200],
            })
    return {"success": True, "results": results}


# ============================================================
# 会话持久化（class_sessions）
# ============================================================

def _strip_note_images(notes: dict) -> dict:
    """笔记落库前去掉逐页幻灯片图，只留文字；缩略图单独存一张。"""
    try:
        n = json.loads(json.dumps(notes or {}))
    except Exception:
        n = {}
    if not isinstance(n, dict):
        return {}
    for s in (n.get("slides") or []):
        if isinstance(s, dict):
            s.pop("image_url", None)
    return n


def _session_slides(slides: List[dict]) -> List[dict]:
    out = []
    for s in slides:
        if not isinstance(s, dict):
            continue
        out.append({
            "index": s.get("index"),
            "ts_ms": int(s.get("ts_ms") or 0),
            "title": _clean_text(s.get("title")),
        })
    return out


def _session_materials(materials: List[dict]) -> List[dict]:
    out = []
    for m in materials:
        if not isinstance(m, dict):
            continue
        out.append({
            "name": _clean_text(m.get("name"))[:160],
            "kind": _clean_text(m.get("kind"))[:20],
            "chars": int(m.get("chars") or 0),
        })
    return out


async def _db(
    method: str,
    path: str,
    *,
    params: Optional[dict] = None,
    body: Optional[dict] = None,
    prefer: Optional[str] = None,
) -> httpx.Response:
    headers = get_supabase_service_headers()
    if prefer:
        headers["Prefer"] = prefer
    async with httpx.AsyncClient(timeout=20.0) as client:
        return await client.request(
            method,
            f"{settings.SUPABASE_URL}/rest/v1/{path}",
            headers=headers,
            params=params,
            json=body,
        )


def _table_missing(res: httpx.Response) -> bool:
    return res.status_code == 404 or "PGRST205" in (res.text or "")


def _session_fail(label: str, res: httpx.Response):
    if _table_missing(res):
        raise HTTPException(
            status_code=503,
            detail="class_sessions 表不存在，请先在 Supabase 执行 "
                   "backend/sql/class_sessions.sql",
        )
    raise HTTPException(status_code=502, detail=f"{label}失败：{res.status_code}")


@router.post("/sessions")
async def save_session(
    body: SessionSaveRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """保存一次随堂记录（会后结果）。表未建时明确 503，不静默丢数据。"""
    verify_user_match(user_id, current_user)
    row = {
        "user_id": user_id,
        "title": _clean_text(body.title)[:120] or "随堂记录",
        "duration_ms": max(0, int(body.duration_ms or 0)),
        "transcript": body.transcript[:1200],
        "slides": _session_slides(body.slides),
        "materials": _session_materials(body.materials),
        "notes": _strip_note_images(body.notes),
        "live_summary": body.live_summary or None,
        "thumbnail": (body.thumbnail or "")[:2_000_000],
    }
    res = await _db("POST", "class_sessions", body=row,
                    prefer="return=representation")
    if res.status_code not in (200, 201):
        _session_fail("保存随堂记录", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "session": data}


@router.get("/sessions")
async def list_sessions(
    user_id: str = Query(...),
    limit: int = Query(20, ge=1, le=100),
    current_user: str = Depends(get_current_user),
):
    """历史随堂记录（只取列表需要的字段，不拉 notes 大字段）。"""
    verify_user_match(user_id, current_user)
    res = await _db(
        "GET", "class_sessions",
        params={
            "user_id": f"eq.{user_id}",
            # P4 多设备：列表要能看出最近修改、来源与版本，不需要拉 notes。
            "select": "id,title,duration_ms,created_at,updated_at,thumbnail,"
                      "version,source,course_name,status",
            "order": "created_at.desc",
            "limit": str(limit),
        },
    )
    if res.status_code not in (200, 206):
        _session_fail("读取随堂记录列表", res)
    return {"items": res.json() if res.text else []}


@router.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "GET", "class_sessions",
        params={
            "id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "select": "*",
            "limit": "1",
        },
    )
    if res.status_code not in (200, 206):
        _session_fail("读取随堂记录", res)
    rows = res.json() if res.text else []
    if not rows:
        raise HTTPException(status_code=404, detail="随堂记录不存在")
    return {"session": rows[0]}


@router.delete("/sessions/{session_id}")
async def delete_session(
    session_id: str,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    res = await _db(
        "DELETE", "class_sessions",
        params={"id": f"eq.{session_id}", "user_id": f"eq.{user_id}"},
    )
    if res.status_code not in (200, 204):
        _session_fail("删除随堂记录", res)
    return {"success": True}

# ---------------------------------------------------------------- 会话 v2
def _v2_missing(res: httpx.Response) -> bool:
    """v2 列 / 版本表不存在时给出明确 503，而不是静默丢数据。"""
    if _table_missing(res):
        return True
    text = (res.text or "").lower()
    return res.status_code in (400, 404) and (
        "pgrst204" in text or "42703" in text or "column" in text
    )


def _v2_sql_hint() -> str:
    return ("class_sessions 缺少 v2 字段或 class_session_versions 表，"
            "请先在 Supabase 执行 backend/sql/class_sessions_v2.sql")


async def _get_session_row(session_id: str, user_id: str) -> dict:
    res = await _db(
        "GET", "class_sessions",
        params={
            "id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "select": "*",
            "limit": "1",
        },
    )
    if res.status_code not in (200, 206):
        _session_fail("读取随堂记录", res)
    rows = res.json() if res.text else []
    if not rows:
        raise HTTPException(status_code=404, detail="随堂记录不存在")
    return rows[0]


async def _snapshot_session(session_id: str, user_id: str, row: dict, version: int) -> bool:
    """保存版本快照；失败只记日志，不阻断主更新。"""
    body = {
        "session_id": session_id,
        "user_id": user_id,
        "version": max(1, int(version or 1)),
        "transcript": row.get("transcript") or [],
        "slides": row.get("slides") or [],
        "notes": row.get("notes") or {},
        "corrections": row.get("corrections") or {},
        "terms": row.get("terms") or [],
    }
    res = await _db("POST", "class_session_versions", body=body,
                    prefer="return=minimal")
    if res.status_code not in (200, 201, 204):
        logger.info(
            f"[classroom] 版本快照失败 session={session_id} "
            f"version={version}: {res.status_code} {res.text[:200]}"
        )
        return False
    return True


@router.post("/sessions/draft")
async def create_session_draft(
    body: SessionDraftRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """创建移动端课堂草稿；v2 列不存在时明确 503。"""
    verify_user_match(user_id, current_user)
    row = {
        "user_id": user_id,
        "title": _clean_text(body.title)[:120] or "随堂记录",
        "duration_ms": max(0, int(body.duration_ms or 0)),
        "transcript": body.transcript[:1200],
        "slides": _session_slides(body.slides),
        "materials": _session_materials(body.materials),
        "notes": _strip_note_images(body.notes),
        "live_summary": body.live_summary or None,
        "thumbnail": (body.thumbnail or "")[:2_000_000],
        "course_id": body.course_id or None,
        "course_name": _clean_text(body.course_name)[:120],
        "status": "draft",
        "version": 1,
        "source": _clean_text(body.source)[:20] or "app",
        "corrections": body.corrections or {},
        "terms": body.terms[:100],
    }
    res = await _db("POST", "class_sessions", body=row,
                    prefer="return=representation")
    if res.status_code not in (200, 201):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        _session_fail("创建随堂草稿", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "session": data}


@router.patch("/sessions/{session_id}")
async def patch_session(
    session_id: str,
    body: SessionPatchRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """带 base_version 的增量更新；冲突返回 409，旧版本写入快照。"""
    verify_user_match(user_id, current_user)
    row = await _get_session_row(session_id, user_id)
    current_version = int(row.get("version") or 1)
    if int(body.base_version) != current_version:
        raise HTTPException(
            status_code=409,
            detail=f"版本冲突：当前版本 {current_version}，请刷新后重试",
        )

    updates: dict = {}
    if body.title is not None:
        updates["title"] = _clean_text(body.title)[:120] or "随堂记录"
    if body.duration_ms is not None:
        updates["duration_ms"] = max(0, int(body.duration_ms or 0))
    if body.transcript is not None:
        updates["transcript"] = body.transcript[:1200]
    if body.slides is not None:
        updates["slides"] = _session_slides(body.slides)
    if body.materials is not None:
        updates["materials"] = _session_materials(body.materials)
    if body.notes is not None:
        updates["notes"] = _strip_note_images(body.notes)
    if body.live_summary is not None:
        updates["live_summary"] = body.live_summary
    if body.thumbnail is not None:
        updates["thumbnail"] = (body.thumbnail or "")[:2_000_000]
    if body.course_id is not None:
        updates["course_id"] = body.course_id or None
    if body.course_name is not None:
        updates["course_name"] = _clean_text(body.course_name)[:120]
    if body.status is not None:
        updates["status"] = _clean_text(body.status)[:20] or "saved"
    if body.terms is not None:
        updates["terms"] = body.terms[:100]
    if body.corrections is not None:
        updates["corrections"] = body.corrections or {}
    updates["version"] = current_version + 1
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()

    await _snapshot_session(session_id, user_id, row, current_version)

    res = await _db(
        "PATCH", "class_sessions",
        params={
            "id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "version": f"eq.{current_version}",
        },
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        if res.status_code in (404, 406):
            raise HTTPException(
                status_code=409,
                detail="版本冲突：会话已被其他设备修改，请刷新后重试",
            )
        _session_fail("更新随堂记录", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        raise HTTPException(status_code=409, detail="版本冲突：没有可返回的会话")
    return {"success": True, "session": data}


@router.get("/sessions/{session_id}/versions")
async def list_session_versions(
    session_id: str,
    user_id: str = Query(...),
    limit: int = Query(20, ge=1, le=100),
    current_user: str = Depends(get_current_user),
):
    """版本列表；先校验会话归属，再读快照。"""
    verify_user_match(user_id, current_user)
    await _get_session_row(session_id, user_id)
    res = await _db(
        "GET", "class_session_versions",
        params={
            "session_id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "select": "id,session_id,version,created_at",
            "order": "version.desc",
            "limit": str(limit),
        },
    )
    if res.status_code not in (200, 206):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        _session_fail("读取版本列表", res)
    return {"items": res.json() if res.text else []}


@router.get("/sessions/{session_id}/versions/{version}")
async def get_session_version(
    session_id: str,
    version: int,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """单个历史版本的内容；用于回看与回滚前预览。"""
    verify_user_match(user_id, current_user)
    await _get_session_row(session_id, user_id)
    res = await _db(
        "GET", "class_session_versions",
        params={
            "session_id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "version": f"eq.{version}",
            "select": "*",
            "limit": "1",
        },
    )
    if res.status_code not in (200, 206):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        _session_fail("读取历史版本", res)
    rows = res.json() if res.text else []
    if not rows:
        raise HTTPException(status_code=404, detail="历史版本不存在")
    return {"version": rows[0]}


@router.post("/sessions/{session_id}/rollback")
async def rollback_session(
    session_id: str,
    body: SessionRollbackRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """回滚到历史版本：先快照当前内容，再用旧内容生成新版本。"""
    verify_user_match(user_id, current_user)
    row = await _get_session_row(session_id, user_id)
    current_version = int(row.get("version") or 1)
    if int(body.base_version) != current_version:
        raise HTTPException(
            status_code=409,
            detail=f"版本冲突：当前版本 {current_version}，请刷新后重试",
        )
    if int(body.version) >= current_version:
        raise HTTPException(status_code=400, detail="只能回滚到更早的版本")

    res = await _db(
        "GET", "class_session_versions",
        params={
            "session_id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "version": f"eq.{body.version}",
            "select": "*",
            "limit": "1",
        },
    )
    if res.status_code not in (200, 206):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        _session_fail("读取历史版本", res)
    rows = res.json() if res.text else []
    if not rows:
        raise HTTPException(status_code=404, detail="历史版本不存在")
    snap = rows[0]

    await _snapshot_session(session_id, user_id, row, current_version)

    notes = snap.get("notes") or {}
    updates = {
        "transcript": snap.get("transcript") or [],
        "slides": snap.get("slides") or [],
        "notes": notes,
        "corrections": snap.get("corrections") or {},
        "terms": snap.get("terms") or [],
        "status": "ready" if notes.get("summary") else (row.get("status") or "saved"),
        "version": current_version + 1,
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    res = await _db(
        "PATCH", "class_sessions",
        params={
            "id": f"eq.{session_id}",
            "user_id": f"eq.{user_id}",
            "version": f"eq.{current_version}",
        },
        body=updates,
        prefer="return=representation",
    )
    if res.status_code not in (200, 201):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        if res.status_code in (404, 406):
            raise HTTPException(
                status_code=409,
                detail="版本冲突：会话已被其他设备修改，请刷新后重试",
            )
        _session_fail("回滚随堂记录", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    if not data:
        raise HTTPException(status_code=409, detail="版本冲突：没有可返回的会话")
    return {
        "success": True,
        "restored_from": body.version,
        "session": data,
    }


@router.post("/sessions/{session_id}/copy")
async def copy_session(
    session_id: str,
    body: SessionCopyRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """把一条会话复制成新记录（版本冲突时的「另存副本」）。

    读取服务端当前行，客户端可只带本地改动（transcript / notes /
    corrections）；不传的字段原样复制，原会话不受影响。
    """
    verify_user_match(user_id, current_user)
    row = await _get_session_row(session_id, user_id)
    original_title = _clean_text(row.get("title") or "随堂记录")[:120] or "随堂记录"
    title = _clean_text(body.title) if body.title is not None else original_title
    if not title:
        title = original_title
    transcript = (
        body.transcript if body.transcript is not None
        else (row.get("transcript") or [])
    )
    new_row = {
        "user_id": user_id,
        "title": title[:120],
        "duration_ms": max(0, int(row.get("duration_ms") or 0)),
        "transcript": transcript[:1200],
        "slides": _session_slides(row.get("slides") or []),
        "materials": _session_materials(row.get("materials") or []),
        "notes": _strip_note_images(
            body.notes if body.notes is not None else (row.get("notes") or {})
        ),
        "live_summary": row.get("live_summary") or None,
        "thumbnail": (row.get("thumbnail") or "")[:2_000_000],
        "course_id": row.get("course_id") or None,
        "course_name": _clean_text(row.get("course_name"))[:120],
        "status": "saved",
        "version": 1,
        "source": _clean_text(body.source or row.get("source") or "app")[:20]
                  or "app",
        "terms": (row.get("terms") or [])[:100],
        "corrections": (
            body.corrections if body.corrections is not None
            else (row.get("corrections") or {})
        ),
    }
    res = await _db("POST", "class_sessions", body=new_row,
                    prefer="return=representation")
    if res.status_code not in (200, 201):
        if _v2_missing(res):
            raise HTTPException(status_code=503, detail=_v2_sql_hint())
        _session_fail("另存随堂记录副本", res)
    data = res.json() if res.text else []
    if isinstance(data, list):
        data = data[0] if data else None
    return {"success": True, "session": data}


@router.post("/sessions/{session_id}/reanalyze")
async def reanalyze_session(
    session_id: str,
    body: ReanalyzeRequest,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """用会话当前内容或客户端修正后的内容重新生成笔记。"""
    verify_user_match(user_id, current_user)
    row = await _get_session_row(session_id, user_id)

    transcript = body.transcript if body.transcript is not None else (row.get("transcript") or [])
    slides = body.slides if body.slides is not None else (row.get("slides") or [])
    materials = body.materials if body.materials is not None else (row.get("materials") or [])
    terms = body.terms if body.terms is not None else (row.get("terms") or [])

    material_objs = [
        MaterialIn(name=_clean_text(m.get("name"))[:160],
                   kind=_clean_text(m.get("kind"))[:20],
                   text=_clean_text(m.get("text"))[:8000])
        for m in materials if isinstance(m, dict)
    ]
    if terms:
        term_text = "、".join(
            _clean_text(t.get("term") or t.get("name"))
            for t in terms if isinstance(t, dict)
        )
        if term_text:
            material_objs.append(MaterialIn(name="课程术语", kind="terms",
                                            text=f"本课术语：{term_text}"))

    flags = body.flags if body.flags is not None else (
        (row.get("corrections") or {}).get("flags") or []
    )
    req = AnalyzeRequest(
        title=body.title if body.title is not None else (row.get("title") or ""),
        duration_ms=(body.duration_ms if body.duration_ms is not None
                     else int(row.get("duration_ms") or 0)),
        transcript=[TranscriptSegment(**s) for s in transcript[:MAX_TRANSCRIPT_SEGMENTS]],
        slides=[SlideFrame(**s) for s in slides[:MAX_SLIDES * 2]],
        materials=material_objs[:5],
        flags=[f for f in flags if isinstance(f, dict)],
    )
    analysis = await _analyze_core(req)
    return {"success": True, "analysis": analysis}

