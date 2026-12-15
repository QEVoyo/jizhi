# -*- coding: utf-8 -*-
"""两条学习闭环与视频推送链路图。数值均取自代码实测。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

C_AI = "#4C8DFF"      # 资源库链
C_PLAN = "#8B5CF6"    # 学科计划链
C_DATA = "#0EA5E9"    # 数据/评估
C_TUNE = "#F59E0B"    # 磨合
C_OK = "#10B981"      # 完成/就绪
C_LINE = "#5A6B87"


def rbox(ax, x, y, w, h, text, color, fs=8.6, fc=None, lw=1.2):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                 boxstyle="round,pad=0.35,rounding_size=1.0",
                 linewidth=lw, edgecolor=color, facecolor=fc or color + "1C"))
    ax.text(x + w / 2, y + h / 2, text, fontsize=fs, ha="center",
            va="center", color="#16202F", linespacing=1.6)


def arrow(ax, p1, p2, color=C_LINE, lw=1.4, rad=0.0, style="-|>", ms=12):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=ms,
                 color=color, lw=lw,
                 connectionstyle=f"arc3,rad={rad}"))


def fig_loop():
    """图 2-1 两条学习闭环与数据回流"""
    fig, ax = plt.subplots(figsize=(8.4, 6.0))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    # ---------- 上半：两条链 ----------
    ax.text(24, 97.5, "闭环一  资源库链（题目全部由 AI 生成）", fontsize=9.2,
            color=C_AI, fontweight="bold", ha="center", va="top")
    ax.text(76, 97.5, "闭环二  学科计划链（本地题库）", fontsize=9.2,
            color=C_PLAN, fontweight="bold", ha="center", va="top")

    # 资源库链
    rbox(ax, 4, 86, 40, 8.5, "① 定向出题\n按薄弱知识点 AI 生成", C_AI)
    rbox(ax, 4, 74, 40, 8.5, "② 做题\n+ 知识点视频即时推送", C_AI)
    rbox(ax, 4, 62, 40, 8.5, "③ AI 反馈\n逐题批改 · 掌握度评分 · 错题本", C_AI)
    for y in (86, 74):
        arrow(ax, (24, y), (24, y - 3.5))

    # 学科计划链
    rbox(ax, 56, 86, 40, 8.5, "① 诊断摸底\nAI 批改 → 生成三阶段计划", C_PLAN)
    rbox(ax, 56, 74, 40, 8.5, "② 每日任务\n学习内容 + 题目（去重分配）", C_PLAN)
    rbox(ax, 56, 62, 40, 8.5, "③ 做题\n+ 知识点视频即时推送", C_PLAN)
    for y in (86, 74):
        arrow(ax, (76, y), (76, y - 3.5))

    # ---------- 中部：合流到数据底座 ----------
    arrow(ax, (24, 62), (42, 54.5), C_AI)
    arrow(ax, (76, 62), (58, 54.5), C_PLAN)
    rbox(ax, 22, 44.5, 56, 10, "数据底座\n作答记录 · 掌握度（EWMA／模型评分）· 错题 · 计划完成度",
         C_DATA, 8.4)
    ax.text(50, 41.6, "两条链写的是同一套表，因此数据可以合流", fontsize=7.6,
            color="#7A8699", ha="center")

    # ---------- 下部：评估 → 再规划 ----------
    arrow(ax, (50, 44.5), (50, 38))
    rbox(ax, 22, 28, 56, 10, "评估中心 → 评估表\n全平台数据聚合 + LLM 诊断：优势／短板／归因／行动建议",
         C_DATA, 8.4)
    arrow(ax, (50, 28), (50, 21.5))
    rbox(ax, 22, 12, 56, 9.5, "磨合引擎\n6 条规则按行为数据自动调参 · 冷却期 · 自动托管",
         C_TUNE, 8.4)

    # ---------- 回流 ----------
    arrow(ax, (22, 16.7), (2.5, 16.7), C_TUNE)
    ax.add_patch(FancyArrowPatch((2.5, 16.7), (2.5, 90.2), arrowstyle="-",
                 color=C_TUNE, lw=1.4))
    arrow(ax, (2.5, 90.2), (4, 90.2), C_TUNE)
    arrow(ax, (2.5, 78.2), (4, 78.2), C_TUNE)
    ax.text(2.5, 52, "评估表可一键生成计划\n（薄弱项→关键词，评级→难度）",
            fontsize=7.6, color="#B45309", rotation=90, ha="center",
            va="center", linespacing=1.6)

    # 右侧回流到学科计划链
    arrow(ax, (78, 16.7), (97.5, 16.7), C_TUNE)
    ax.add_patch(FancyArrowPatch((97.5, 16.7), (97.5, 90.2), arrowstyle="-",
                 color=C_TUNE, lw=1.4))
    arrow(ax, (97.5, 90.2), (96, 90.2), C_TUNE)
    ax.text(97.5, 50, "调参后的任务量／难度\n回流到下一轮计划",
            fontsize=7.6, color="#B45309", rotation=90, ha="center",
            va="center", linespacing=1.6)

    ax.text(50, 5.5, "每绕一圈：作答数据更多 → 掌握度更准 → 诊断更贴人 → 计划与推送更合适",
            fontsize=8.6, color="#0F766E", ha="center", fontweight="bold")

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_loop.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_three_loops():
    """图 2-1 三个闭环与数据回流"""
    C_LEARN = "#4C8DFF"
    C_GAME = "#8B5CF6"
    C_AGENT = "#10B981"

    fig, ax = plt.subplots(figsize=(8.6, 6.2))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    rows = [
        (74, "学习闭环", "学得准", C_LEARN,
         ["诊断 / 选题", "做题", "批改 · 掌握度", "评估", "更准的内容"]),
        (42, "游戏化闭环", "学得久", C_GAME,
         ["学程任务", "《龙之城堡》\n（Demo）", "知识竞技", "积分 / 成就", "回流学程"]),
        (10, "智能体闭环", "教得准", C_AGENT,
         ["信号", "编排", "验证", "反馈", "记忆与调参", "下一次 run"]),
    ]

    for y, name, sub, color, boxes in rows:
        # 左侧环名
        ax.add_patch(FancyBboxPatch(
            (1.5, y + 0.6), 13.5, 10.8,
            boxstyle="round,pad=0.35,rounding_size=1.0",
            linewidth=1.2, edgecolor=color, facecolor=color + "1C"))
        ax.text(8.25, y + 7.8, name, fontsize=8.4, color=color,
                fontweight="bold", ha="center", va="center")
        ax.text(8.25, y + 4.0, sub, fontsize=7.6, color="#6B778C",
                ha="center", va="center")

        x0, x1 = 19.0, 97.0
        gap = 1.4
        w = (x1 - x0 - gap * (len(boxes) - 1)) / len(boxes)
        centers = []
        for i, text in enumerate(boxes):
            x = x0 + i * (w + gap)
            rbox(ax, x, y + 0.6, w, 10.8, text, color,
                 fs=7.4 if len(boxes) > 5 else 7.9, lw=1.1)
            centers.append(x + w / 2)
            if i:
                arrow(ax, (x - gap, y + 6.0), (x, y + 6.0), color, lw=1.2, ms=10)

        # 回流箭头：最后一个盒子 → 下方 → 第一个盒子
        yb = y - 2.6
        ax.add_patch(FancyArrowPatch(
            (centers[-1], y + 0.6), (centers[-1], yb),
            arrowstyle="-", color=color, lw=1.2))
        ax.add_patch(FancyArrowPatch(
            (centers[-1], yb), (centers[0], yb),
            arrowstyle="-", color=color, lw=1.2))
        arrow(ax, (centers[0], yb), (centers[0], y + 0.6), color, lw=1.2, ms=10)
        ax.text((centers[0] + centers[-1]) / 2, yb - 1.3, "回流 / 进入下一轮",
                fontsize=6.8, color="#7A8699", ha="center",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.2))

    ax.text(50, 3.0,
            "三环咬合：学习闭环提供内容与数据；游戏化闭环提供留存与动机；"
            "智能体闭环提供验证与调参",
            fontsize=8.4, color="#0F766E", ha="center", fontweight="bold")

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_three_loops.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_push():
    """图 2-2 做完一道题之后的视频推送链路"""
    fig, ax = plt.subplots(figsize=(8.4, 4.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis("off")

    rbox(ax, 2, 86, 28, 11, "作答提交\n拿到该题的知识点", C_AI, 8.6)
    arrow(ax, (30, 91.5), (36, 91.5))
    rbox(ax, 36, 86, 38, 11, "按知识点检索视频库\nknowledge_key\n= subject : sha1(知识点)[:12]",
         C_AI, 7.8, lw=1.4)

    # 检索之后分叉：命中 / 未命中
    ax.add_patch(FancyArrowPatch((55, 86), (55, 81), arrowstyle="-",
                 color=C_LINE, lw=1.4))
    ax.add_patch(FancyArrowPatch((30, 81), (80, 81), arrowstyle="-",
                 color=C_LINE, lw=1.4))
    arrow(ax, (30, 81), (30, 75))
    arrow(ax, (80, 81), (80, 75))
    ax.text(41, 82.8, "命中：直接复用", fontsize=7.8, color=C_OK,
            ha="center", fontweight="bold")
    ax.text(68, 82.8, "未命中：排产生成", fontsize=7.8, color="#B45309",
            ha="center", fontweight="bold")

    rbox(ax, 3, 62, 54, 13, "零生成成本\n全站同一知识点共用一条，不重复生产",
         C_OK, 8.2)
    rbox(ax, 59, 62, 38, 13, "12 讲解角度 × 6 叙事风格\n× 6 画面模板 × 3 音色",
         C_PLAN, 7.8)
    ax.text(78, 57.0, "实测从排产到就绪 37 秒", fontsize=7.8, color="#0F766E",
            ha="center", fontweight="bold")

    # 两条支路汇合到推送
    arrow(ax, (24, 62), (44, 51.5), C_OK)
    arrow(ax, (78, 62), (58, 51.5), C_PLAN)
    rbox(ax, 20, 40, 60, 11.5,
         "推送到「我的视频库 → 推送」\n记 user_video_pushes（谁 · 因何 · 被推过什么）",
         C_DATA, 8.0)
    ax.text(53, 35.6, "同一人同一条只推一次，重复触发不刷屏", fontsize=7.4,
            color="#7A8699", ha="left")

    # 相关题
    arrow(ax, (50, 40), (50, 31))
    rbox(ax, 4, 17, 92, 14,
         "同时按知识点检索相关题 → 分层打分排序 → 适配度 ≥ 90 才展示\n"
         "120 精确哈希 ｜ 100 名称全等 ｜ 80 互相包含 ｜ 60 题干命中 ｜ +15 同考纲加成",
         C_PLAN, 7.6)

    ax.text(50, 8, "做完题的那一刻给出「为什么错」的讲解 —— 这才是技术讲解，而不是事后补课",
            fontsize=8.4, color="#0F766E", ha="center", fontweight="bold")

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_push.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


if __name__ == "__main__":
    print("OK", fig_loop())
    print("OK", fig_push())
