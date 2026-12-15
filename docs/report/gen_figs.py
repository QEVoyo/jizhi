# -*- coding: utf-8 -*-
"""生成技术方案所需插图。所有数值均取自项目实测记录。"""
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

FONT = "C:/Windows/Fonts/simhei.ttf"
plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")
os.makedirs(OUT, exist_ok=True)

# 统一配色（深色底 + 蓝紫主色，与产品视觉一致）
C_BG = "#0F1626"
C_BOX = "#1C2740"
C_LINE = "#3A4A6B"
C_TXT = "#E8EDF7"
C_ACC = "#4C8DFF"
C_ACC2 = "#8B5CF6"
C_OK = "#34D399"
C_WARN = "#FBBF24"


def _fig(w, h):
    fig = plt.figure(figsize=(w, h), facecolor="white")
    return fig


def fig_architecture():
    """图 2-1 系统总体架构"""
    fig, ax = plt.subplots(figsize=(8.2, 5.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 62)
    ax.axis("off")

    def band(y, h, label, color, sub=""):
        ax.add_patch(FancyBboxPatch((3, y), 94, h,
                     boxstyle="round,pad=0.4,rounding_size=1.2",
                     linewidth=1.1, edgecolor=color, facecolor=color + "14"))
        ax.text(5.2, y + h - 1.9, label, fontsize=10.5, color=color,
                fontweight="bold", va="top")
        if sub:
            ax.text(98, y + h - 1.9, sub, fontsize=8, color="#8892A6",
                    va="top", ha="right")

    def box(x, y, w, h, text, color=C_ACC, fs=8.6, fc=None):
        ax.add_patch(FancyBboxPatch((x, y), w, h,
                     boxstyle="round,pad=0.3,rounding_size=0.8",
                     linewidth=1.0, edgecolor=color,
                     facecolor=fc or (color + "26")))
        ax.text(x + w / 2, y + h / 2, text, fontsize=fs, color="#1A2233",
                ha="center", va="center", linespacing=1.5)

    # 1 终端层
    band(52, 9, "终端层", C_ACC, "四端同源 · 复用同一后端")
    box(6, 53.4, 20, 5.2, "Web 端\nVue 3 + Vite + Pinia")
    box(28, 53.4, 20, 5.2, "微信小程序\nuni-app 3.0")
    box(50, 53.4, 20, 5.2, "桌面端\nTauri v2 壳 + 桌宠")
    box(72, 53.4, 22, 5.2, "手机端\nFlutter（建设中）", color="#8892A6")

    # 2 接入层
    band(43.5, 7, "接入层", C_ACC2)
    box(6, 44.7, 26, 4.4, "自签 JWT 双模认证\n（在线校验 + 离线降级）", C_ACC2, 8.2)
    box(34, 44.7, 26, 4.4, "三级角色 + 审计日志\n速率限制 / 敏感词过滤", C_ACC2, 8.2)
    box(62, 44.7, 32, 4.4, "CORS 白名单\n（含 Tauri 本地源）", C_ACC2, 8.2)

    # 3 服务层
    band(31, 11, "服务层", "#0EA5E9", "294 个 API 端点")
    svc = ["学科计划\nsubject_plan", "认证\nauth", "管理后台\nadmin",
           "AI 对话\nchat", "视频库\nvideo", "真题套卷\nexam_papers",
           "智能体中心\nagent-center"]
    for i, s in enumerate(svc):
        box(5.5 + i * 13.4, 32.4, 12.2, 6.2, s, "#0EA5E9", 8.0)

    # 4 AI 能力层
    band(17.5, 12, "AI 能力层", C_ACC2, "本方案核心算法所在层")
    ai = ["四智能体\n意图路由", "EWMA\n掌握度追踪", "六规则\n磨合引擎",
          "编程题\n自校验质检闸", "分镜脚本\n+ TTS 视频生成", "协同增益\n聚合分析"]
    for i, s in enumerate(ai):
        box(5.5 + i * 15.6, 18.9, 14.4, 6.6, s, C_ACC2, 8.2)

    # 5 数据与基础设施层
    band(4, 12, "数据与基础设施层", C_OK)
    box(6, 5.4, 24, 6.0, "Supabase\nPostgreSQL + PostgREST + RLS\n30+ 张业务表", C_OK, 8.0)
    box(32, 5.4, 22, 6.0, "本地 JSON 题库\n17 考纲 · 19,338 题\n启动全量加载", C_OK, 8.0)
    box(56, 5.4, 18, 6.0, "Redis + arq\n异步任务队列\n（不静默降级）", C_OK, 8.0)
    box(76, 5.4, 18, 6.0, "对象存储\n视频音轨\n公共桶", C_OK, 8.0)

    # 纵向箭头
    for x in (50, 16, 84):
        ax.add_patch(FancyArrowPatch((x, 52.9), (x, 51.2), arrowstyle="-|>",
                     mutation_scale=11, color=C_LINE, lw=1.1))
        ax.add_patch(FancyArrowPatch((x, 43.4), (x, 42.3), arrowstyle="-|>",
                     mutation_scale=11, color=C_LINE, lw=1.1))
        ax.add_patch(FancyArrowPatch((x, 30.9), (x, 29.8), arrowstyle="-|>",
                     mutation_scale=11, color=C_LINE, lw=1.1))
        ax.add_patch(FancyArrowPatch((x, 17.4), (x, 16.3), arrowstyle="-|>",
                     mutation_scale=11, color=C_LINE, lw=1.1))

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_arch.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_quality_gate():
    """图 2-2 编程题自校验质检闸 + 通过率对比"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.4, 4.0),
                                   gridspec_kw={"width_ratios": [2.05, 1]})

    # 左：流程
    ax1.set_xlim(0, 100)
    ax1.set_ylim(0, 100)
    ax1.axis("off")

    def blk(x, y, w, h, t, c, fs=8.6):
        ax1.add_patch(FancyBboxPatch((x, y), w, h,
                      boxstyle="round,pad=0.5,rounding_size=1.6",
                      linewidth=1.2, edgecolor=c, facecolor=c + "1F"))
        ax1.text(x + w / 2, y + h / 2, t, fontsize=fs, ha="center",
                 va="center", color="#1A2233", linespacing=1.5)

    def arr(x1, y1, x2, y2, c="#5A6B87", style="-|>", rad=0.0):
        ax1.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                      mutation_scale=12, color=c, lw=1.3,
                      connectionstyle=f"arc3,rad={rad}"))

    blk(3, 84, 37, 13, "① 大模型生成题目\n+ schema 校验", C_ACC)
    arr(21.5, 84, 21.5, 77)
    blk(3, 64, 37, 13, "② 敏感词过滤\ncheck_content_safety", C_ACC)
    arr(21.5, 64, 21.5, 57)
    blk(3, 44, 37, 13, "③ 真跑参考答案\n逐条执行测试用例", C_ACC2)
    arr(40, 50.5, 62, 56.5)

    blk(62, 50, 35, 13, "④ 与参考解\n完全一致？", C_ACC2, 9)

    # 是 → 放行
    arr(79.5, 50, 79.5, 41)
    blk(62, 28, 35, 13, "⑤ 落库\nquestions 表", C_OK, 9)

    # 不一致 → 回修（走两列之间的空隙回到 ①）
    ax1.add_patch(FancyArrowPatch((62, 60), (40, 86), arrowstyle="-|>",
                  mutation_scale=12, color=C_WARN, lw=1.4,
                  connectionstyle="arc3,rad=0.28"))
    ax1.text(51.5, 70, "不一致\n≤2 轮回修", fontsize=8.2, color="#B45309",
             ha="center", va="center", linespacing=1.6)

    # 2 轮仍不过
    arr(79.5, 63, 79.5, 74, "#DC2626")
    blk(62, 74, 35, 13, "仍不过：HTTP 502\n如实报错，不落库", "#DC2626", 8.6)

    ax1.text(50, 8, "落库题测试用例通过率 76% → 100%（15/15）\n"
                    "单题生成耗时 6s → 9s：+3s 换取零错误题入库",
             fontsize=8.8, ha="center", color="#334155", linespacing=1.7)

    # 右：对比条
    cats = ["改造前", "改造后"]
    vals = [76, 100]
    bars = ax2.bar(cats, vals, width=0.5,
                   color=["#94A3B8", C_OK], edgecolor="white", linewidth=1.2)
    for b, v in zip(bars, vals):
        ax2.text(b.get_x() + b.get_width() / 2, v + 2.5, f"{v}%",
                 ha="center", fontsize=13, fontweight="bold", color="#1A2233")
    ax2.set_ylim(0, 118)
    ax2.set_ylabel("落库题用例通过率", fontsize=9.5)
    ax2.set_title("质检闸效果（实测 15 条编程题）", fontsize=10, pad=10)
    ax2.tick_params(labelsize=9.5)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.grid(axis="y", alpha=0.25, linestyle="--")
    ax2.set_axisbelow(True)

    fig.tight_layout(pad=0.8)
    p = os.path.join(OUT, "fig_gate.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_ewma():
    """图 2-3 EWMA 掌握度收敛行为仿真（依据文档公式计算）"""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.4, 3.6))

    # 场景 A：前 3 题错，之后连续答对
    seq_a = [0, 0, 0] + [1] * 12
    s, hist_a = None, []
    for c in seq_a:
        if s is None:
            s = 70.0 if c else 30.0
        else:
            s = round(s * 0.7 + (100 if c else 0) * 0.3, 1)
        hist_a.append(s)

    # 场景 B：交替答对答错（不稳定掌握）
    seq_b = [1, 0] * 8
    s, hist_b = None, []
    for c in seq_b:
        if s is None:
            s = 70.0 if c else 30.0
        else:
            s = round(s * 0.7 + (100 if c else 0) * 0.3, 1)
        hist_b.append(s)

    # 场景 C：简单平均做对照（同样序列 A）
    avg, hist_c = 0, []
    for i, c in enumerate(seq_a):
        avg = (avg * i + (100 if c else 0)) / (i + 1)
        hist_c.append(avg)

    x = np.arange(1, len(seq_a) + 1)
    ax1.plot(x, hist_a, "-o", ms=4.5, lw=2.0, color=C_ACC, label="EWMA（本方案）")
    ax1.plot(x, hist_c, "--s", ms=4.0, lw=1.6, color="#94A3B8", label="简单平均（对照）")
    ax1.axhline(60, color="#CBD5E1", lw=1.0, ls=":")
    ax1.axhline(80, color="#CBD5E1", lw=1.0, ls=":")
    ax1.text(len(x), 61.5, "及格档 60", fontsize=7.6, color="#64748B", ha="right")
    ax1.text(len(x), 81.5, "熟练档 80", fontsize=7.6, color="#64748B", ha="right")
    ax1.axvspan(0.5, 3.5, color="#FEE2E2", alpha=0.55, zorder=0)
    ax1.text(2, 12, "连续答错", fontsize=8, color="#B91C1C", ha="center")
    ax1.set_xlabel("答题序号", fontsize=9)
    ax1.set_ylabel("掌握度分数", fontsize=9)
    ax1.set_title("场景 A：先错 3 题，后连续答对 12 题", fontsize=9.8, pad=8)
    ax1.legend(fontsize=8.2, loc="lower right", framealpha=0.9)
    ax1.set_ylim(0, 105)
    ax1.grid(alpha=0.22, linestyle="--")
    ax1.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax1.spines[s_].set_visible(False)

    xb = np.arange(1, len(seq_b) + 1)
    ax2.plot(xb, hist_b, "-o", ms=4.5, lw=2.0, color=C_ACC2)
    ax2.axhline(60, color="#CBD5E1", lw=1.0, ls=":")
    ax2.axhline(80, color="#CBD5E1", lw=1.0, ls=":")
    ax2.set_xlabel("答题序号", fontsize=9)
    ax2.set_ylabel("掌握度分数", fontsize=9)
    ax2.set_title("场景 B：对错交替（未稳定掌握）", fontsize=9.8, pad=8)
    ax2.set_ylim(0, 105)
    ax2.grid(alpha=0.22, linestyle="--")
    ax2.set_axisbelow(True)
    for s_ in ("top", "right"):
        ax2.spines[s_].set_visible(False)

    fig.tight_layout(pad=0.9)
    p = os.path.join(OUT, "fig_ewma.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_pipeline():
    """图 2-4 知识点视频生成流水线（实测 37 秒）"""
    fig, ax = plt.subplots(figsize=(8.4, 2.6))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 40)
    ax.axis("off")

    steps = [
        ("用户答题\n触发排产", C_ACC),
        ("入队 arq\nRedis 队列", C_ACC),
        ("worker 取任务\n（常驻进程）", C_ACC2),
        ("qwen-turbo\n生成分镜脚本", C_ACC2),
        ("口播质检\n≥240 字", C_WARN),
        ("千问 TTS\n合成音轨", C_ACC2),
        ("上传对象存储\n状态置 ready", C_OK),
    ]
    w, gap = 12.4, 1.6
    for i, (t, c) in enumerate(steps):
        x = 1.5 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 21), w, 14,
                     boxstyle="round,pad=0.4,rounding_size=1.2",
                     linewidth=1.2, edgecolor=c, facecolor=c + "1F"))
        ax.text(x + w / 2, 28, t, fontsize=8.2, ha="center", va="center",
                linespacing=1.6)
        if i < len(steps) - 1:
            ax.add_patch(FancyArrowPatch((x + w, 28), (x + w + gap, 28),
                         arrowstyle="-|>", mutation_scale=11,
                         color="#5A6B87", lw=1.3))

    # 时间轴
    ax.add_patch(FancyArrowPatch((1.5, 12), (98.5, 12), arrowstyle="-|>",
                 mutation_scale=13, color="#334155", lw=1.4))
    ax.text(1.5, 7, "t = 0s", fontsize=9, color="#334155", ha="left")
    ax.text(98.5, 7, "t = 37s（实测：入队 → 视频就绪）", fontsize=9,
            color="#0F766E", ha="right", fontweight="bold")
    ax.plot([1.5], [12], "o", color="#334155", ms=6)
    ax.plot([98.5], [12], "o", color=C_OK, ms=7)
    ax.text(50, 16, "单条视频时长 53.2 秒 · 端到端 37 秒",
            fontsize=8.6, color="#64748B", ha="center")

    ax.text(50, 1.5, "修复前：worker 未常驻 + arq 注册名不匹配（任务被静默丢弃）→ 视频行永久停留在 generating",
            fontsize=8.2, color="#B91C1C", ha="center")

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_pipeline.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_relevance():
    """图 2-5 知识点相关度分层打分权重"""
    fig, ax = plt.subplots(figsize=(7.0, 3.3))
    labels = ["精确哈希\n（sha1(kp_id) 比对）", "知识点名全等", "名称互相包含",
              "题干/标题命中", "同考纲加成"]
    vals = [120, 100, 80, 60, 15]
    colors = [C_ACC, C_ACC, "#60A5FA", "#93C5FD", C_OK]
    bars = ax.barh(range(len(vals)), vals, color=colors, height=0.6,
                   edgecolor="white", linewidth=1.0)
    for i, (b, v) in enumerate(zip(bars, vals)):
        ax.text(v + 2.5, i, str(v), va="center", fontsize=10,
                fontweight="bold", color="#1A2233")
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels, fontsize=8.8)
    ax.invert_yaxis()
    ax.set_xlim(0, 142)
    ax.set_xlabel("相关度得分", fontsize=9.5)
    ax.set_title("分层加权设计：同考纲加成取 15，确保「跨库精确」(100) 仍高于「本库模糊」(最高 80+15=95)",
                 fontsize=8.6, pad=10)
    ax.grid(axis="x", alpha=0.22, linestyle="--")
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

    fig.tight_layout(pad=0.6)
    p = os.path.join(OUT, "fig_relevance.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


def fig_scale():
    """图 4-1 系统规模指标"""
    fig, ax = plt.subplots(figsize=(8.4, 2.9))
    ax.axis("off")
    items = [
        ("17", "个考纲", C_ACC),
        ("19,338", "道题库题目", C_ACC),
        ("12", "套真题卷", C_ACC),
        ("294", "个 API 端点", C_ACC2),
        ("30+", "张业务数据表", C_ACC2),
        ("4", "端交付", C_ACC2),
        ("25", "个可改键动作", C_OK),
        ("10", "类消息通知", C_OK),
    ]
    w, gap = 10.9, 1.3
    for i, (num, lab, c) in enumerate(items):
        x = 1.0 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, 1), w, 15,
                     boxstyle="round,pad=0.35,rounding_size=1.0",
                     linewidth=1.1, edgecolor=c, facecolor=c + "16"))
        ax.text(x + w / 2, 10.6, num, fontsize=15, fontweight="bold",
                ha="center", va="center", color=c)
        ax.text(x + w / 2, 4.6, lab, fontsize=8.4, ha="center",
                va="center", color="#334155")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 17)

    fig.tight_layout(pad=0.3)
    p = os.path.join(OUT, "fig_scale.png")
    fig.savefig(p, dpi=190, facecolor="white")
    plt.close(fig)
    return p


if __name__ == "__main__":
    for f in (fig_architecture, fig_quality_gate, fig_ewma,
              fig_pipeline, fig_relevance, fig_scale):
        print("OK", f())
