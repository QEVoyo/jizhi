# -*- coding: utf-8 -*-
"""小基「查看思路」的思维框架注册表（2026-12-14）。

元框架：
  L0 识别（intent / domain / 目标）
  L1 选框架（主框架 + 备选）
  L2 走框架（该框架的段落）
  L3 做取舍（每个关键岔路口选了什么、放弃什么）
  L4 校验输出（边界、不确定性、结论 / 下一步）

框架只描述「要哪几段、必须权衡什么」，不绑定具体学科。
后端负责校验；模型不能自创段落，也不能跳过取舍。
"""
from __future__ import annotations

# 输出硬约束（服务端会再截断一次，提示词里的数字只是给模型的预算）
MAX_GIST = 60
MAX_ITEMS = 3
MAX_ITEM_CHARS = 60
MAX_CHIPS = 5
MAX_CHIP_CHARS = 24
MAX_STEPS = 4
MAX_STEP_TITLE = 12
MAX_STEP_DETAIL = 80
MAX_TRADEOFFS = 3
MAX_BOUNDARY = 2
MAX_ANSWER = 120
MAX_NEXT = 80

# section 三种形态：items（要点）/ chips（知识点）/ steps（编号步骤）
FRAMEWORKS = {
    "problem_solving": {
        "name": "解题框架",
        "when": "有明确求解目标，包含公式、数值或选项",
        "sections": [
            ("read", "审题", "items"),
            ("concept", "用到的知识", "chips"),
            ("steps", "推理", "steps"),
            ("verify", "验证 / 易错", "items"),
        ],
        "tradeoffs": ["通法 vs 巧解", "严谨 vs 直观", "先给答案 vs 先讲过程"],
    },
    "concept": {
        "name": "概念框架",
        "when": "问定义、原理、区别，想要理解而不是算答案",
        "sections": [
            ("definition", "定义", "items"),
            ("intuition", "直观理解", "items"),
            ("example", "例子", "items"),
            ("contrast", "易混 / 对比", "items"),
        ],
        "tradeoffs": ["严谨 vs 易懂", "深度 vs 广度"],
    },
    "language": {
        "name": "语言框架",
        "when": "语法、翻译、写作、用词",
        "sections": [
            ("rule", "规则", "items"),
            ("examples", "例句", "items"),
            ("exceptions", "例外 / 语感", "items"),
        ],
        "tradeoffs": ["规则 vs 语感", "正式 vs 口语"],
    },
    "decision": {
        "name": "决策框架",
        "when": "该不该、选哪个、怎么做计划，需要比较取舍",
        "sections": [
            ("goal", "目标与约束", "items"),
            ("options", "选项", "items"),
            ("compare", "对比", "items"),
            ("advice", "建议", "items"),
        ],
        "tradeoffs": ["短期 vs 长期", "稳妥 vs 成长", "通用建议 vs 个性化"],
    },
    "everyday": {
        "name": "日常框架",
        "when": "生活疑问、操作步骤、常识判断，不需要学术推导",
        "sections": [
            ("answer", "结论", "items"),
            ("basis", "依据", "items"),
            ("conditions", "适用条件", "items"),
        ],
        "tradeoffs": ["直接回答 vs 先澄清", "确定答案 vs 多种可能"],
    },
    "comparison": {
        "name": "比较框架",
        "when": "A 还是 B、哪个更合适，需要多维度对比",
        "sections": [
            ("dimensions", "对比维度", "items"),
            ("weight", "权重 / 场景", "items"),
            ("verdict", "结论", "items"),
        ],
        "tradeoffs": ["性能 vs 成本", "通用 vs 专用"],
    },
    "emotion": {
        "name": "陪伴框架",
        "when": "倾诉、焦虑、求安慰，先回应感受而不是先讲道理",
        "sections": [
            ("heard", "我听到的", "items"),
            ("judge", "我的判断", "items"),
            ("response", "回应策略", "items"),
            ("action", "可选行动", "items"),
        ],
        "tradeoffs": ["共情 vs 建议", "倾听 vs 解决"],
    },
    "fact": {
        "name": "事实框架",
        "when": "查事实、数据、时间、人物，答案相对确定",
        "sections": [
            ("answer", "结论", "items"),
            ("source", "来源 / 时间", "items"),
            ("boundary", "边界", "items"),
        ],
        "tradeoffs": ["快 vs 权威", "简洁 vs 完整"],
    },
    "open": {
        "name": "开放框架",
        "when": "创作、观点、方案，没有唯一答案",
        "sections": [
            ("goal", "目标与受众", "items"),
            ("directions", "方向", "items"),
            ("recommend", "推荐", "items"),
        ],
        "tradeoffs": ["新颖 vs 稳妥", "完整 vs 精简"],
    },
    "generic": {
        "name": "通用框架",
        "when": "识别不了题型，或置信度低，需要先澄清",
        "sections": [
            ("understand", "我理解的问题", "items"),
            ("judge", "我的判断", "items"),
            ("advice", "建议", "items"),
        ],
        "tradeoffs": ["先回答 vs 先追问", "给结论 vs 给选项"],
    },
}

# 顺序用于提示词目录与前端展示；generic 放最后。
FRAMEWORK_ORDER = [
    "problem_solving",
    "concept",
    "language",
    "decision",
    "everyday",
    "comparison",
    "emotion",
    "fact",
    "open",
    "generic",
]

DEFAULT_FRAMEWORK = "generic"


def framework_catalog() -> str:
    """给提示词用的紧凑目录：一行一个框架。"""
    lines = []
    for fid in FRAMEWORK_ORDER:
        fw = FRAMEWORKS[fid]
        secs = " / ".join(
            f"{key}:{title}({kind})" for key, title, kind in fw["sections"]
        )
        lines.append(
            f"- {fid}（{fw['name']}）：{fw['when']}；"
            f"段落：{secs}；取舍维度：{'、'.join(fw['tradeoffs'])}"
        )
    return "\n".join(lines)
