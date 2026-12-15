"""LLM 上下文压缩（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.2「压缩」。
当前先接 planner 的长期记忆：超过预算时用廉价模型压成要点，再进入
上下文装配；摘要器失败时回退为原有配额截断，不阻断规划。

纯函数部分：
  · `should_compress()`：按估算 token 判断是否需要摘要；
  · `build_memory_prompt()`：压缩长期记忆的提示词；
  · `clean_summary()`：去围栏/前缀、压缩空行、限长、空结果兜底。
"""
from __future__ import annotations

import re

from .context import estimate_tokens

MEMORY_QUOTA = 600          # 与 planner 的 ContextSection quota 保持一致
MAX_SUMMARY_CHARS = 600
MAX_INPUT_CHARS = 6000

_FENCE = re.compile(r"^```[a-zA-Z0-9_-]*\s*|\s*```$")
_PREFIX = re.compile(r"^\s*(?:要点|摘要|记忆要点)\s*[:：]\s*")


def should_compress(text: str, quota: int = MEMORY_QUOTA) -> bool:
    return bool(text and text.strip()) and estimate_tokens(text) > quota


def build_memory_prompt(text: str) -> str:
    body = (text or "").strip()[:MAX_INPUT_CHARS]
    return f"""请把下面的用户长期记忆压缩成不超过 300 字的要点。

要求：
1. 保留：学习目标、偏好、薄弱点、最近进展；
2. 不编造记忆里没有的内容；
3. 直接输出要点，不要标题、不要 Markdown。

【长期记忆】
{body}
"""


def clean_summary(text: str) -> str:
    s = (text or "").strip()
    s = _FENCE.sub("", s).strip()
    s = _PREFIX.sub("", s).strip()
    s = re.sub(r"\n{3,}", "\n\n", s)
    if len(s) > MAX_SUMMARY_CHARS:
        s = s[:MAX_SUMMARY_CHARS].rstrip() + "…"
    return s
