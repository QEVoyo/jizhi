# -*- coding: utf-8 -*-
"""生成流程书插图：现有图标风格板、方向二/五流程图、资产流水线。"""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "figures")
ICONS = "D:/jizhi-app/assets/icons/sidebar"
os.makedirs(OUT, exist_ok=True)

FONT = "C:/Windows/Fonts/msyh.ttc"
FONT_B = "C:/Windows/Fonts/msyhbd.ttc"
BG = (11, 16, 32)
CARD = (22, 35, 60)
LINE = (42, 59, 85)
TEXT = (234, 241, 251)
TEXT2 = (169, 187, 212)
TEAL = (30, 140, 134)
BLUE = (47, 91, 234)
GOLD = (232, 162, 58)
ORANGE = (249, 115, 22)
CREAM = (243, 231, 207)


def font(size, bold=False):
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def glow(img, cx, cy, r, color, alpha):
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=color + (alpha,))
    return Image.alpha_composite(img.convert("RGBA"), overlay)


def base_canvas(w, h):
    img = Image.new("RGBA", (w, h), BG + (255,))
    img = glow(img, 200, 160, 420, BLUE, 44)
    img = glow(img, 1300, 180, 460, TEAL, 36)
    img = glow(img, 800, 760, 520, (124, 58, 237), 28)
    return img


def rounded(d, box, r=24, fill=CARD, outline=LINE, width=2):
    d.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def center_text(d, box, lines, f, fill=TEXT, gap=6):
    x0, y0, x1, y1 = box
    heights = []
    for line in lines:
        bb = d.textbbox((0, 0), line, font=f)
        heights.append(bb[3] - bb[1])
    total = sum(heights) + gap * (len(lines) - 1)
    y = (y0 + y1 - total) / 2
    for line, hgt in zip(lines, heights):
        bb = d.textbbox((0, 0), line, font=f)
        w = bb[2] - bb[0]
        d.text(((x0 + x1 - w) / 2, y - bb[1]), line, font=f, fill=fill)
        y += hgt + gap


def arrow(d, x1, y1, x2, y2, color=(120, 140, 170), w=5):
    d.line([x1, y1, x2, y2], fill=color, width=w)
    if abs(x2 - x1) >= abs(y2 - y1):
        s = 1 if x2 > x1 else -1
        d.polygon([(x2, y2), (x2 - 14 * s, y2 - 9), (x2 - 14 * s, y2 + 9)], fill=color)
    else:
        s = 1 if y2 > y1 else -1
        d.polygon([(x2, y2), (x2 - 9, y2 - 14 * s), (x2 + 9, y2 - 14 * s)], fill=color)


# ---------------------------------------------------------------- 风格板
def style_board():
    W, H = 1600, 900
    img = base_canvas(W, H)
    d = ImageDraw.Draw(img)
    d.text((80, 56), "现有 3D 图标风格基线", font=font(46, True), fill=TEXT)
    d.text((82, 120), "基智 App / Web 侧边栏与功能磁贴共用 · 新图标以此为基准",
           font=font(24), fill=TEXT2)

    items = [
        ("home.png", "首页"),
        ("resource-lib.png", "资源库"),
        ("community.png", "社区"),
        ("evaluation.png", "评估中心"),
        ("career.png", "学程"),
        ("agent-center.png", "智能体中心"),
    ]
    card_w, card_h, gap = 220, 270, 30
    x = (W - (card_w * 6 + gap * 5)) / 2
    y = 190
    for fn, label in items:
        rounded(d, [x, y, x + card_w, y + card_h], r=26)
        icon = Image.open(os.path.join(ICONS, fn)).convert("RGBA")
        icon = icon.resize((170, 170), Image.LANCZOS)
        img.alpha_composite(icon, (int(x + (card_w - 170) / 2), int(y + 18)))
        center_text(d, [x, y + 196, x + card_w, y + 246], [label], font(22, True), TEXT)
        x += card_w + gap

    d.text((80, 540), "色板", font=font(28, True), fill=TEXT)
    palette = [
        ("奶油", "#F3E7CF", CREAM),
        ("宝蓝", "#2F5BEA", BLUE),
        ("青绿", "#1E8C86", TEAL),
        ("金色", "#E8A23A", GOLD),
        ("橙", "#F97316", ORANGE),
        ("深墨", "#0B1020", (30, 40, 60)),
    ]
    x = 80
    for name, hexv, color in palette:
        d.rounded_rectangle([x, 590, x + 120, 710], radius=18, fill=color,
                            outline=LINE, width=2)
        d.text((x, 720), name, font=font(20, True), fill=TEXT)
        d.text((x, 748), hexv, font=font(17), fill=TEXT2)
        x += 160

    d.text((80, 800), "规格：200×200 RGBA · 透明底 · 等距 3D 黏土 · 左上主光 · 8–12% 留白 · 无文字",
           font=font(22), fill=TEXT)
    d.text((80, 836), "新图标：同一材质、同一光向、同一色板；先生成 2 个样稿确认，再批量生成与抠图。",
           font=font(22), fill=TEXT2)
    img.convert("RGB").save(os.path.join(OUT, "style_board.png"), quality=95)
    print("style_board.png")


# ---------------------------------------------------------------- 线性流程
def flow(title, subtitle, steps, outfile, box_fill=(22, 35, 60)):
    W, H = 1600, 470
    img = base_canvas(W, H)
    d = ImageDraw.Draw(img)
    d.text((70, 44), title, font=font(36, True), fill=TEXT)
    d.text((72, 100), subtitle, font=font(21), fill=TEXT2)

    bw, bh, gap = 235, 150, 18
    x0, y = 70, 190
    positions = []
    for i, (head, sub, color) in enumerate(steps):
        x = x0 + i * (bw + gap)
        positions.append(x)
        rounded(d, [x, y, x + bw, y + bh], r=22, fill=box_fill)
        d.rounded_rectangle([x + 16, y + 20, x + 26, y + bh - 20], radius=5, fill=color)
        d.text((x + 40, y + 20), head, font=font(22, True), fill=TEXT)
        for j, line in enumerate(sub.split("\n")):
            d.text((x + 40, y + 68 + j * 23), line, font=font(15), fill=TEXT2)
    for i in range(5):
        arrow(d, positions[i] + bw + 4, y + bh / 2,
              positions[i + 1] - 4, y + bh / 2)

    img.convert("RGB").save(os.path.join(OUT, outfile), quality=95)
    print(outfile)


# ---------------------------------------------------------------- 资产流水线
def pipeline():
    W, H = 1600, 560
    img = base_canvas(W, H)
    d = ImageDraw.Draw(img)
    d.text((80, 42), "图标与底图生产流水线", font=font(38, True), fill=TEXT)
    d.text((82, 98), "参考现有 3D 图标 → 生成 4 变体 → 选型 → 抠图/校色 → 明暗底 QA → 导出与清单",
           font=font(21), fill=TEXT2)

    steps = [
        ("参考包", "6 个现有图标\n+ 色板 + 光向", BLUE),
        ("提示词", "风格模板\n+ 负面词", TEAL),
        ("生成 4 变体", "1024×1024\n透明/纯色底", GOLD),
        ("选型", "轮廓 / 48px\n可读性", ORANGE),
        ("抠图 / 校色", "rembg 或 PS\n对齐色板", BLUE),
        ("明暗底 QA", "深空 / 浅色\n玻璃底", TEAL),
        ("导出 / 清单", "200×200\nmanifest", GOLD),
    ]
    bw, bh = 330, 118
    xs1 = [80, 455, 830, 1205]
    xs2 = [1205, 830, 455]  # 下排反向，形成蛇形
    pos = []
    for i, (head, sub, color) in enumerate(steps):
        if i < 4:
            x, y = xs1[i], 180
        else:
            x, y = xs2[i - 4], 370
        pos.append((x, y))
        rounded(d, [x, y, x + bw, y + bh], r=22)
        d.rounded_rectangle([x + 16, y + 20, x + 26, y + bh - 20], radius=5, fill=color)
        d.text((x + 42, y + 18), head, font=font(24, True), fill=TEXT)
        for j, line in enumerate(sub.split("\n")):
            d.text((x + 42, y + 58 + j * 24), line, font=font(17), fill=TEXT2)

    for i in range(3):
        x, y = pos[i]
        arrow(d, x + bw + 6, y + bh / 2, xs1[i + 1] - 6, y + bh / 2)
    arrow(d, xs1[3] + bw / 2, 180 + bh + 6, xs2[0] + bw / 2, 370 - 6)
    for i in range(4, 6):
        x, y = pos[i]
        arrow(d, x - 6, y + bh / 2, xs2[i - 3] + bw + 6, y + bh / 2)

    img.convert("RGB").save(os.path.join(OUT, "asset_pipeline.png"), quality=95)
    print("asset_pipeline.png")


if __name__ == "__main__":
    style_board()
    flow(
        "方向二：课程资料库 · 用户流程",
        "从散落资料到可检索、可关联、可继续学习的课程资产",
        [
            ("导入资料", "PPT / PDF\n图片 / 笔记", BLUE),
            ("AI 归类摘要", "课程 / 标签\n知识点", TEAL),
            ("课程资料库", "按课程\n与学期组织", GOLD),
            ("搜索与提问", "全文 / 语义\n带引用回答", ORANGE),
            ("关联课堂题目", "笔记 / 题集\n知识点", BLUE),
            ("版本与继续学", "差异摘要\n出题 / 计划", TEAL),
        ],
        "kh_flow.png",
    )
    flow(
        "方向五：小组项目空间 · 用户流程",
        "从讨论记录到可执行任务、可追溯版本与可提交成果",
        [
            ("创建项目", "课程 / 目标\n周期", BLUE),
            ("邀请成员", "角色 / 权限\n邀请码", TEAL),
            ("共享资料笔记", "课堂 / 文件\n题集", GOLD),
            ("讨论与提炼", "决策 / 待办\n负责人", ORANGE),
            ("任务看板", "待办 / 进行中\n完成", BLUE),
            ("成果与版本", "大纲 / 报告\n引用", TEAL),
        ],
        "ts_flow.png",
    )
    pipeline()
