# -*- coding: utf-8 -*-
"""学习资料 · 仅做文本到元数据的 AI 整理（不落库）。

App 端把文件解析成本地文本（解析走 /classroom/material，服务端不存原文件），
再把标题候选、正文节选交给这里生成 AI 标题 / 摘要 / 标签 / 知识点。
文件与资料库都保存在客户端本地；这个接口不写任何表。
"""
import asyncio
import json
import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel

from agents.llm_client import call_llm
from logging_config import logger
from utils.auth_middleware import get_current_user, verify_user_match

router = APIRouter(prefix="/library", tags=["学习资料"])

MAX_TEXT = 8000

_PROMPT = """你是学习资料整理助手。只根据正文节选，输出 JSON：
{"title":"资料标题（中文，不超过 20 字，不要扩展名，不要用文件名）","summary":"80-150 字摘要","overview":"2-3 句话的概述（这份资料讲什么、适合谁）","edit_guide":["修改建议1","修改建议2"],"tags":["标签1","标签2"],"knowledge_points":[{"name":"知识点","category":"学科或章节"}]}
要求：
1. 标题必须根据正文内容概括，不能直接使用文件名或正文第一行原文照抄；
2. 只使用正文里出现的信息，不编造；
3. 知识点 1-8 个，尽量具体（如「集合」「导数」「现在完成时」）；
4. edit_guide 给 2-4 条「这份资料可以怎么改得更好」的简短建议；
5. 只输出 JSON，不要其他文字。"""


class AnalyzeIn(BaseModel):
    text: str = ""
    kind: str = ""


class RewriteIn(BaseModel):
    text: str = ""
    mode: str = "format"


_REWRITE_MODES = {
    "format": "把下面的学习资料整理成结构清晰的 Markdown：补标题层级、分段、列表；不改原意、不编造。只输出整理后的正文。",
    "polish": "润色下面的学习资料：纠正错别字与病句、统一术语、保持原意。只输出润色后的正文。",
    "outline": "为下面的学习资料生成一份提纲：按章节/要点列层级，简明。只输出提纲。",
    "shorten": "把下面的学习资料压缩成要点版：保留关键定义、公式与结论，去重复。只输出精简后的内容。",
}


def _clean(v: Any, limit: int = 0) -> str:
    s = re.sub(r"\s+", " ", str(v or "")).strip()
    return s[:limit] if limit else s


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


def _fallback_title(text: str) -> str:
    """AI 不可用时的标题兜底：首个像标题的行；绝不返回原始文件名。"""
    for line in (text or "").splitlines():
        s = re.sub(r"\s+", " ", line).strip(" #·-—*:：")
        if len(s) >= 4:
            return s[:30]
    return "学习资料"


def _fallback(text: str) -> dict:
    body = _clean(text, 220)
    return {
        "title": _fallback_title(text),
        "summary": body,
        "overview": body,
        "edit_guide": [],
        "tags": [],
        "knowledge_points": [],
        "status": "fallback",
    }


@router.post("/analyze")
async def analyze(
    body: AnalyzeIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    verify_user_match(user_id, current_user)
    text = (body.text or "")[:MAX_TEXT]
    if not text.strip():
        return {
            "title": "待命名资料",
            "summary": "",
            "overview": "",
            "edit_guide": [],
            "tags": [],
            "knowledge_points": [],
            "status": "fallback",
        }
    fallback = _fallback(text)
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你只输出 JSON，不编造。"},
                {"role": "user", "content": _PROMPT + "\n\n正文节选：\n" + text},
            ],
            0.2,
            False,
            "library_meta",
        )
        parsed = _parse_json(raw) or {}
        title = _clean(parsed.get("title"), 30)
        if not title:
            title = fallback["title"]
        return {
            "title": title,
            "summary": _clean(parsed.get("summary") or fallback["summary"], 600),
            "overview": _clean(parsed.get("overview") or fallback["summary"], 600),
            "edit_guide": [
                _clean(x, 160)
                for x in (parsed.get("edit_guide") or [])
                if _clean(x)
            ][:6],
            "tags": [
                _clean(x, 20)
                for x in (parsed.get("tags") or [])
                if _clean(x)
            ][:12],
            "knowledge_points": [
                {
                    "name": _clean(x.get("name"), 60),
                    "category": _clean(x.get("category"), 60),
                }
                for x in (parsed.get("knowledge_points") or [])
                if isinstance(x, dict) and _clean(x.get("name"))
            ][:8],
            "status": "ai",
        }
    except Exception as e:  # noqa: BLE001
        logger.info(f"[library] 元数据生成失败: {e}")
        return fallback


@router.post("/rewrite")
async def rewrite(
    body: RewriteIn,
    user_id: str = Query(...),
    current_user: str = Depends(get_current_user),
):
    """文本资料的简单 AI 整理：改格式 / 润色 / 提纲 / 精简。

    只接受纯文本；PPT / PDF / 图片等复杂格式不走这里。
    """
    verify_user_match(user_id, current_user)
    text = (body.text or "")[:12000]
    if not text.strip():
        return {"text": "", "status": "empty"}
    instruction = _REWRITE_MODES.get(body.mode)
    if instruction is None:
        instruction = _REWRITE_MODES["format"]
    try:
        raw = await asyncio.to_thread(
            call_llm,
            [
                {"role": "system", "content": "你是严谨的学习资料编辑助手，只输出处理后正文。"},
                {
                    "role": "user",
                    "content": instruction + "\n\n正文：\n" + text,
                },
            ],
            0.3,
            False,
            "library_rewrite",
        )
        return {"text": (raw or "").strip(), "status": "ai"}
    except Exception as e:  # noqa: BLE001
        logger.info(f"[library] 文本整理失败: {e}")
        return {"text": text, "status": "fallback"}
