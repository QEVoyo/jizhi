"""上下文装配器（2026-12-02）。

设计见 `project1/docs/agent_harness_design.md` 4.2。纯函数、无 IO：
  · 分段（system / profile / task / memory / evidence / history / tool_results / state）；
  · 按段配额与全局 token 预算裁剪；
  · 输出可直接拼进模型的消息文本 + 可审计的 manifest（段名/token/hash/丢弃原因）。

估算口径是保守的字符启发式（中文约 1 字 1 token，英文约 4 字符 1 token），
不引入 tiktoken 等额外依赖；预算按「宁可低估窗口、不可超窗」使用。

不负责：
  · 具体提示词内容（由各 runner 提供）；
  · LLM 调用；
  · 事件落库（调用方拿到 manifest 后自行 emit `context/assembled`）。
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ContextSection:
    name: str
    text: str = ""
    priority: int = 100          # 越小越先保留
    quota: Optional[int] = None  # 本段 token 上限；None = 只受全局预算约束
    required: bool = False       # 必需段永不整段丢弃


@dataclass
class ContextPack:
    text: str
    manifest: dict
    total_tokens: int
    max_tokens: int
    dropped: list[dict] = field(default_factory=list)


def estimate_tokens(text: str) -> int:
    """保守估算 token 数；空文本为 0。"""
    if not text:
        return 0
    cjk = 0
    for ch in text:
        if "一" <= ch <= "鿿" or "㐀" <= ch <= "䶿":
            cjk += 1
    other = max(0, len(text) - cjk)
    # 英文/代码约 3.5 字符 1 token；向上取整，避免低估
    return int(cjk + (other / 3.5) + 0.999)


def _trim_to_tokens(text: str, limit: int) -> str:
    """按估算 token 截断；保留尾部标记，尽量不切断太多。"""
    if limit <= 0:
        return ""
    if estimate_tokens(text) <= limit:
        return text
    marker = "\n…(truncated)"
    body_limit = max(0, limit - estimate_tokens(marker))
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if estimate_tokens(text[:mid]) <= body_limit:
            lo = mid
        else:
            hi = mid - 1
    keep = max(0, lo - 8)
    return text[:keep].rstrip() + marker


def _hash(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8", "ignore")).hexdigest()[:12]


def assemble(sections: list[ContextSection], *,
             max_tokens: int = 8000,
             output_reserve: float = 0.15) -> ContextPack:
    """按优先级与预算装配上下文。

    - 先按每段 `quota` 截断；
    - 再做全局预算：从最低优先级（priority 最大）的非必需段开始整段丢弃/截断；
    - `required=True` 的段永远保留（超预算时 manifest 标 over_budget）。
    """
    max_tokens = max(64, int(max_tokens))
    reserve = int(max_tokens * max(0.0, min(0.5, output_reserve)))
    budget = max(32, max_tokens - reserve)

    work: list[dict] = []
    for s in sections:
        text = s.text or ""
        tokens = estimate_tokens(text)
        trimmed = False
        if s.quota is not None and tokens > s.quota:
            text = _trim_to_tokens(text, s.quota)
            tokens = estimate_tokens(text)
            trimmed = True
        work.append({
            "section": s, "text": text, "tokens": tokens,
            "trimmed": trimmed, "kept": True, "drop_reason": "",
        })

    total = sum(w["tokens"] for w in work)
    dropped: list[dict] = []

    if total > budget:
        # 低优先级先丢：priority 越大越先丢；required 只截不丢。
        for w in sorted(work, key=lambda x: (
                x["section"].required, -x["section"].priority)):
            if total <= budget:
                break
            sec = w["section"]
            if not w["kept"]:
                continue
            if sec.required:
                # 必需段：截到剩余预算（至少保留一点）
                remain = max(1, budget - (total - w["tokens"]))
                new_text = _trim_to_tokens(w["text"], remain)
                new_tokens = estimate_tokens(new_text)
                if new_tokens < w["tokens"]:
                    w["text"] = new_text
                    total -= w["tokens"] - new_tokens
                    w["tokens"] = new_tokens
                    w["trimmed"] = True
                    dropped.append({
                        "name": sec.name, "reason": "over_budget_trimmed",
                        "kept": new_tokens,
                    })
                continue
            # 可选段：先尝试整段丢弃
            w["kept"] = False
            w["drop_reason"] = "budget"
            total -= w["tokens"]
            dropped.append({
                "name": sec.name, "reason": "budget",
                "dropped_tokens": w["tokens"],
            })

    manifest_sections = []
    for w in work:
        sec = w["section"]
        manifest_sections.append({
            "name": sec.name,
            "tokens": w["tokens"],
            "chars": len(w["text"]),
            "hash": _hash(w["text"]),
            "kept": w["kept"],
            "trimmed": w["trimmed"],
            "required": sec.required,
            "quota": sec.quota,
        })

    text = "\n\n".join(w["text"] for w in work if w["kept"] and w["text"])
    return ContextPack(
        text=text,
        manifest={
            "max_tokens": max_tokens,
            "budget": budget,
            "output_reserve": reserve,
            "total_tokens": total,
            "over_budget": total > budget,
            "sections": manifest_sections,
            "dropped": dropped,
        },
        total_tokens=total,
        max_tokens=max_tokens,
        dropped=dropped,
    )
