"""副作用幂等键（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.7「幂等」。

用途：重试/断点续跑/分叉会重新执行节点；落库这类写操作必须有稳定键，
避免同一道题写两次。键**不含 run_id**，否则新 run 会算成新键、拦不住重复。

口径：
  sha1(user_id | 归一化题干 | 归一化题型 | 归一化知识点)[:32]

归一化会去掉空白与常见中英文标点，并统一题型别名（choice/选择题）。
纯函数，无 IO；查询与落库由 `runners.run_persist` / `routers/questions.py` 完成。
"""
from __future__ import annotations

import hashlib
import re

_PUNCT = re.compile(
    r"[\s，。！？；：、,.!?;:'\"“”‘’（）()\[\]【】{}<>《》·…—\-_/\\|]+")
_TYPE_ALIASES = {
    "choice": "选择题",
    "judge": "判断题",
    "fill": "填空题",
    "programming": "编程题",
    "coding": "编程题",
    "calculation": "计算题",
    "essay": "简答题",
}


def normalize_text(value) -> str:
    return _PUNCT.sub("", str(value or "").strip().lower())


def normalize_type(value) -> str:
    raw = str(value or "").strip().lower()
    return _TYPE_ALIASES.get(raw, normalize_text(raw))


def effect_key(user_id: str, question: dict, topic_fallback: str = "") -> str:
    """返回一道题的稳定去重键；题干为空时返回空串（不参与去重）。"""
    q = question if isinstance(question, dict) else {}
    title = normalize_text(q.get("title"))
    if not title:
        return ""
    qtype = normalize_type(q.get("question_type") or q.get("type"))
    topic = normalize_text(
        q.get("normalized_topic") or q.get("topic") or topic_fallback)
    raw = f"{user_id}|{title}|{qtype}|{topic}"
    return hashlib.sha1(raw.encode("utf-8", "ignore")).hexdigest()[:32]
