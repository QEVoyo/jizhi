# -*- coding: utf-8 -*-
"""小基「查看思路」的框架化整理（2026-12-14 重构）。

旧版只让模型写 2-4 句摘要；新版先选思维框架，再按框架填段，
并强制写出 1-3 条取舍。设计见 `services/reasoning_frameworks.py`。

纯函数：提示词构造、结构化解析、纯文本兜底。
不直接调模型，方便单测。
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from services.reasoning_frameworks import (
    DEFAULT_FRAMEWORK,
    FRAMEWORKS,
    MAX_BOUNDARY,
    MAX_CHIPS,
    MAX_CHIP_CHARS,
    MAX_GIST,
    MAX_ITEMS,
    MAX_ITEM_CHARS,
    MAX_NEXT,
    MAX_ANSWER,
    MAX_STEP_DETAIL,
    MAX_STEPS,
    MAX_STEP_TITLE,
    MAX_TRADEOFFS,
    framework_catalog,
)
from utils.ai_json import extract_object

MAX_SUMMARY = 600
FALLBACK = "这次没有整理出可用的思路，先看答案就好。"

_PROMPT = """你是学习助手小基。学生问了一个问题，你已经给过回答。
现在请先把这个问题放进一个思维框架，再按框架整理“你是怎么想的”，供学生查看思路。

不展示原始思维链；只展示整理后的框架化理由。不编造回答里没有用到的知识、条件或步骤。

【可选框架】
{catalog}

【选择规则】
1. 先判断学生真正要什么：要答案 / 要理解 / 要做决定 / 要执行 / 要陪伴 / 只是闲聊。
2. 只选一个最合适的 framework；识别不了就选 generic。
3. 日常问题、情绪问题不要硬套学术步骤。
4. 必须做取舍：在 frameworks 给出的取舍维度里，选 1-3 个真正影响结论的，
   写清楚选择了什么、为什么、代价是什么。
5. 如果信息不够，confidence 写低，并在 next 里提出一个最关键的澄清问题。

【输出】
只输出一个 JSON 对象，不要 markdown 围栏或额外解释：
{{
  "meta": {{
    "intent": "solve|understand|decide|do|feel|chat",
    "framework": "从上面目录里选一个 id",
    "why": "为什么选这个框架（≤60 字）",
    "confidence": 0.0,
    "alternative": "另一个可能框架 + 一句话理由（可空）"
  }},
  "gist": "一句话总括（≤60 字）",
  "sections": [
    {{"key": "框架里的 key", "items": ["要点"]}},
    {{"key": "框架里的 key", "chips": ["知识点"]}},
    {{"key": "框架里的 key", "steps": [{{"title": "步骤名", "detail": "这一步做什么"}}]}}
  ],
  "tradeoffs": [
    {{"dimension": "取舍维度", "choice": "你选了什么", "why": "为什么", "cost": "代价"}}
  ],
  "boundary": ["什么情况下结论会变"],
  "answer": "最终答案 / 结论（可空）",
  "next": "下一步建议或追问（可空）"
}}

【硬约束】
- sections 只能使用所选框架的段落 key，顺序与目录一致；每段只填一种形态
  （items / chips / steps），不要混填。
- gist ≤60 字；每段 1-3 条，每条 ≤60 字；steps 2-4 步；
- tradeoffs 1-3 条，dimension / choice 必填；
- 不确定的内容写进 boundary，不要写成确定结论。

【学生问题】
{question}

【你的回答】
{answer}
"""

_PREFIX = re.compile(
    r"^\s*(?:查看)?(?:思路|回答思路|摘要|分析思路)\s*[:：]\s*", re.I)
_FENCE = re.compile(r"^```[a-zA-Z0-9_-]*\s*|\s*```$")
_WS = re.compile(r"\s+")


def _clean(value: Any, limit: int) -> str:
    s = _WS.sub(" ", str(value or "")).strip()
    if len(s) > limit:
        s = s[:limit].rstrip()
    return s


def build_prompt(question: str, answer: str) -> str:
    q = (question or "").strip()[:1000] or "（学生没有留下文字问题）"
    a = (answer or "").strip()[:4000]
    return _PROMPT.format(
        catalog=framework_catalog(),
        question=q,
        answer=a,
    )


def _as_list(value: Any) -> List[Any]:
    return value if isinstance(value, list) else []


def _normalize_items(raw: Any) -> List[str]:
    out = []
    for item in _as_list(raw)[:MAX_ITEMS * 2]:
        s = _clean(item, MAX_ITEM_CHARS)
        if s:
            out.append(s)
        if len(out) >= MAX_ITEMS:
            break
    return out


def _normalize_chips(raw: Any) -> List[str]:
    out = []
    for item in _as_list(raw)[:MAX_CHIPS * 2]:
        s = _clean(item, MAX_CHIP_CHARS)
        if s:
            out.append(s)
        if len(out) >= MAX_CHIPS:
            break
    return out


def _normalize_steps(raw: Any) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for item in _as_list(raw)[:MAX_STEPS * 2]:
        if isinstance(item, dict):
            title = _clean(item.get("title"), MAX_STEP_TITLE)
            detail = _clean(item.get("detail"), MAX_STEP_DETAIL)
        else:
            title, detail = "", _clean(item, MAX_STEP_DETAIL)
        if not title and not detail:
            continue
        if not title:
            title = f"步骤 {len(out) + 1}"
        out.append({"title": title, "detail": detail})
        if len(out) >= MAX_STEPS:
            break
    return out


def _normalize_section(spec: tuple, raw: Any) -> Optional[dict]:
    key, title, kind = spec
    if not isinstance(raw, dict):
        return None
    base = {"key": key, "title": title, "kind": kind}
    if kind == "items":
        items = _normalize_items(raw.get("items"))
        if not items:
            return None
        base["items"] = items
    elif kind == "chips":
        chips = _normalize_chips(raw.get("chips") or raw.get("items"))
        if not chips:
            return None
        base["chips"] = chips
    else:  # steps
        steps = _normalize_steps(raw.get("steps"))
        if not steps:
            return None
        base["steps"] = steps
    return base


def _normalize_tradeoffs(raw: Any) -> List[Dict[str, str]]:
    out: List[Dict[str, str]] = []
    for item in _as_list(raw)[:MAX_TRADEOFFS * 2]:
        if not isinstance(item, dict):
            continue
        dimension = _clean(item.get("dimension"), 40)
        choice = _clean(item.get("choice"), 60)
        if not dimension or not choice:
            continue
        out.append({
            "dimension": dimension,
            "choice": choice,
            "why": _clean(item.get("why"), 100),
            "cost": _clean(item.get("cost"), 80),
        })
        if len(out) >= MAX_TRADEOFFS:
            break
    return out


def _fallback_summary(obj: dict) -> str:
    """结构化结果缺 gist 时，从第一段第一条里找一句话。"""
    for section in _as_list(obj.get("sections")):
        if not isinstance(section, dict):
            continue
        for field in ("items", "chips"):
            for item in _as_list(section.get(field)):
                s = _clean(item, MAX_GIST)
                if s:
                    return s
    return ""


def parse_structured(raw: str) -> Optional[dict]:
    """把模型输出解析成稳定的框架结构；不合法返回 None（调用方走纯文本兜底）。"""
    try:
        obj = extract_object(raw or "")
    except Exception:
        return None
    if not isinstance(obj, dict):
        return None

    meta_in = obj.get("meta") if isinstance(obj.get("meta"), dict) else {}
    framework = _clean(meta_in.get("framework"), 30)
    if framework not in FRAMEWORKS:
        framework = DEFAULT_FRAMEWORK
    fw = FRAMEWORKS[framework]

    raw_sections = {}
    for section in _as_list(obj.get("sections")):
        if isinstance(section, dict):
            key = _clean(section.get("key"), 30)
            if key and key not in raw_sections:
                raw_sections[key] = section

    sections = []
    for spec in fw["sections"]:
        section = _normalize_section(spec, raw_sections.get(spec[0]))
        if section:
            sections.append(section)
    if len(sections) < 2:
        return None

    tradeoffs = _normalize_tradeoffs(obj.get("tradeoffs"))
    if not tradeoffs:
        return None

    gist = _clean(obj.get("gist"), MAX_GIST)
    if not gist:
        gist = _fallback_summary(obj)[:MAX_GIST]

    try:
        confidence = float(meta_in.get("confidence") or 0.5)
    except (TypeError, ValueError):
        confidence = 0.5
    confidence = max(0.0, min(1.0, confidence))

    boundary = []
    for item in _as_list(obj.get("boundary"))[:MAX_BOUNDARY * 2]:
        s = _clean(item, 100)
        if s:
            boundary.append(s)
        if len(boundary) >= MAX_BOUNDARY:
            break

    return {
        "meta": {
            "intent": _clean(meta_in.get("intent"), 20),
            "framework": framework,
            "framework_name": fw["name"],
            "why": _clean(meta_in.get("why"), 80),
            "confidence": confidence,
            "alternative": _clean(meta_in.get("alternative"), 100),
        },
        "gist": gist,
        "sections": sections,
        "tradeoffs": tradeoffs,
        "boundary": boundary,
        "answer": _clean(obj.get("answer"), MAX_ANSWER),
        "next": _clean(obj.get("next"), MAX_NEXT),
    }


def structured_summary(structured: dict) -> str:
    gist = _clean(structured.get("gist"), MAX_SUMMARY)
    if gist:
        return gist
    answer = _clean(structured.get("answer"), MAX_SUMMARY)
    if answer:
        return answer
    return _fallback_summary(structured)[:MAX_SUMMARY] or FALLBACK


def clean_summary(text: str) -> str:
    """纯文本兜底：保留旧版行为；JSON 输出只取 gist / 首条，不把大括号丢给用户。"""
    s = (text or "").strip()
    s = _FENCE.sub("", s).strip()
    s = _PREFIX.sub("", s).strip()
    s = re.sub(r"\n{3,}", "\n\n", s)
    if not s:
        return FALLBACK

    if s.startswith("{"):
        try:
            obj = extract_object(s)
        except Exception:
            return FALLBACK
        gist = _clean(obj.get("gist"), MAX_SUMMARY)
        if not gist:
            gist = _fallback_summary(obj)[:MAX_SUMMARY]
        return gist or FALLBACK

    if len(s) > MAX_SUMMARY:
        s = s[:MAX_SUMMARY].rstrip() + "…"
    return s
