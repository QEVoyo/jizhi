# -*- coding: utf-8 -*-
"""生成《基智 · 多端能力对比》PDF（网页版 / 桌面 App / 手机 App）。

口径：2026-12-09 的代码与文档现状。三端共用同一后端与账号体系，
差异集中在运行环境、输入方式、桌面/移动专有能力与验证状态。
"""
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.abspath(os.path.join(HERE, "..", "基智多端能力对比.pdf"))
FONTS = "C:/Windows/Fonts"
DATE = "2026-12-09"

pdfmetrics.registerFont(TTFont("Song", f"{FONTS}/simsun.ttc", subfontIndex=0))
pdfmetrics.registerFont(TTFont("Hei", f"{FONTS}/simhei.ttf"))
pdfmetrics.registerFont(TTFont("Fang", f"{FONTS}/simfang.ttf"))

INK = colors.HexColor("#1F2937")
MUTED = colors.HexColor("#5B6678")
BRAND = colors.HexColor("#2563EB")
LINE = colors.HexColor("#D7DEEA")
HEAD_BG = colors.HexColor("#EEF3FB")
GOOD = colors.HexColor("#047857")
PART = colors.HexColor("#B45309")
BAD = colors.HexColor("#B91C1C")
NA = colors.HexColor("#6B7280")

ST = {
    "title": ParagraphStyle("title", fontName="Hei", fontSize=26, leading=36,
                            alignment=TA_CENTER, textColor=INK, spaceAfter=10),
    "subtitle": ParagraphStyle("subtitle", fontName="Song", fontSize=13,
                               leading=22, alignment=TA_CENTER,
                               textColor=MUTED, spaceAfter=4),
    "h1": ParagraphStyle("h1", fontName="Hei", fontSize=16, leading=24,
                         textColor=INK, spaceBefore=14, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Hei", fontSize=13, leading=20,
                         textColor=BRAND, spaceBefore=10, spaceAfter=5),
    "body": ParagraphStyle("body", fontName="Song", fontSize=10.5, leading=18,
                           textColor=INK, alignment=TA_LEFT, spaceAfter=6),
    "bullet": ParagraphStyle("bullet", fontName="Song", fontSize=10.5,
                             leading=18, textColor=INK, leftIndent=14,
                             bulletIndent=4, spaceAfter=3,
                             alignment=TA_LEFT),
    "small": ParagraphStyle("small", fontName="Song", fontSize=9,
                            leading=14, textColor=MUTED, spaceAfter=4),
    "th": ParagraphStyle("th", fontName="Hei", fontSize=9.5, leading=14,
                         textColor=colors.white, alignment=TA_CENTER),
    "td": ParagraphStyle("td", fontName="Song", fontSize=9, leading=14,
                         textColor=INK, alignment=TA_LEFT),
    "tdc": ParagraphStyle("tdc", fontName="Song", fontSize=9, leading=14,
                          textColor=INK, alignment=TA_CENTER),
}


def p(text, style="body"):
    return Paragraph(text, ST[style])


def bullet(text):
    return Paragraph(text, ST["bullet"], bulletText="·")


def status(text, tone):
    color = {"good": GOOD, "part": PART, "bad": BAD, "na": NA}[tone]
    return Paragraph(
        f'<font color="#{color.hexval()[2:]}">{text}</font>',
        ST["tdc"],
    )


def cell(text):
    return Paragraph(text, ST["td"])


def make_table(rows, widths, header=True):
    data = []
    for i, row in enumerate(rows):
        r = []
        for j, item in enumerate(row):
            if isinstance(item, str):
                r.append(Paragraph(item, ST["th"] if (header and i == 0) else ST["td"]))
            else:
                r.append(item)
        data.append(r)
    table = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("GRID", (0, 0), (-1, -1), 0.4, LINE),
    ]
    if header:
        style += [
            ("BACKGROUND", (0, 0), (-1, 0), BRAND),
            ("BACKGROUND", (0, 1), (-1, -1), colors.white),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, HEAD_BG]),
        ]
    table.setStyle(TableStyle(style))
    return table


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(LINE)
    canvas.setLineWidth(0.5)
    canvas.line(2.2 * cm, 1.45 * cm, A4[0] - 2.2 * cm, 1.45 * cm)
    canvas.setFont("Song", 8.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(2.2 * cm, 1.0 * cm, "基智 · 多端能力对比")
    canvas.drawRightString(A4[0] - 2.2 * cm, 1.0 * cm, f"第 {doc.page} 页")
    canvas.restoreState()


def build():
    story = []
    story += [
        Spacer(1, 3.2 * cm),
        p("基智 · 多端能力对比", "title"),
        p("网页版 / 桌面 App / 手机 App", "subtitle"),
        Spacer(1, 0.5 * cm),
        p(f"版本：{DATE} · 依据当前代码与文档整理", "small"),
        Spacer(1, 1.2 * cm),
        p("说明：三端共用同一后端与账号体系，学习数据互通。"
          "本文件只对比「运行形态与能力差异」，不展开具体功能操作。"
          "标注「未验证」表示代码已具备但本轮未在真实设备上验证。", "small"),
        PageBreak(),
    ]

    story += [
        p("一、总览矩阵", "h1"),
        p("状态口径：完整 = 该端可直接完成；部分 = 能力受限或依赖环境；"
          "无 = 该端未提供；未验证 = 代码具备但未在真机/真实环境验证。", "small"),
    ]

    rows = [
        ["能力", "网页版", "桌面 App", "手机 App"],
        [cell("账号登录 / 注册 / 首次引导"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("小基文本对话 / 行动卡 / 代码沙箱"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("识图（上传图片）"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("语音输入 ASR"), cell("浏览器语音识别"), cell("后端连续 ASR"), cell("后端连续 ASR")],
        [cell("TTS 播报 / 逐句朗读"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("语音通话"), status("完整", "good"), status("完整", "good"), status("未验证", "na")],
        [cell("视频分析（抽帧）"), cell("浏览器上传抽帧"), cell("media_kit 抽帧"), status("未验证", "na")],
        [cell("随堂记录 · 屏幕录制"), status("完整", "good"), status("无", "bad"), status("无", "bad")],
        [cell("随堂记录 · 麦克风 + 连续转写"), cell("浏览器识别"), cell("后端 ASR"), cell("后端 ASR")],
        [cell("随堂记录 · 实时纪要"), status("完整", "good"), status("无", "bad"), status("无", "bad")],
        [cell("随堂记录 · 幻灯片 / 板书"), cell("屏幕抽帧"), cell("拍照 / 选图"), cell("拍照 / 选图")],
        [cell("随堂记录 · 本课资料"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("笔记生成 / 逐段改错 / 重新生成"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("课程资料库"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("小组项目空间"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("资源库 / 做题 / 套卷 / 学程 / 评估"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("社区 / 私聊 / 发图 / 表情"), status("完整", "good"), status("完整", "good"), status("完整", "good")],
        [cell("管理后台"), cell("完整宽表"), cell("移动化重排"), cell("移动化重排")],
        [cell("桌宠 / 快捷键 / 窗口控制"), status("无", "bad"), status("完整", "good"), status("无", "bad")],
        [cell("全局拖拽上传"), status("完整", "good"), status("完整", "good"), status("无", "bad")],
        [cell("本地缓存 / 离线模式"), status("无", "bad"), status("完整", "good"), status("完整", "good")],
        [cell("PDF 导出（学情报告 / 评估表）"), cell("浏览器打印"), status("完整", "good"), cell("可用，存应用目录")],
        [cell("重命名（长按 / 双击）"), status("未做", "na"), status("完整", "good"), status("完整", "good")],
        [cell("更新方式"), cell("线上部署即时生效"), cell("检查更新下载 zip"), cell("重新安装 APK")],
    ]
    story.append(make_table(rows, [5.9 * cm, 3.0 * cm, 3.0 * cm, 3.0 * cm]))
    story.append(Spacer(1, 0.3 * cm))
    story.append(p("注：手机端「语音通话 / 视频分析」代码已具备，"
                   "本轮只在桌面与 Android 基础模块上做过验证；"
                   "原生相机、后台/锁屏录音、多设备续接尚未接入。", "small"))
    story.append(Spacer(1, 0.3 * cm))

    story += [
        p("二、技术栈与交付形态", "h1"),
        p("三端共用 FastAPI 后端、Supabase 数据与同一套业务接口；"
          "差异主要在客户端技术栈、打包与更新方式。", "body"),
    ]
    tech = [
        ["项目", "网页版", "桌面 App", "手机 App"],
        [cell("技术栈"), cell("Vue 3 + Vite"), cell("Flutter 3.47 / Dart 3.13"), cell("Flutter 3.47 / Dart 3.13")],
        [cell("运行环境"), cell("现代浏览器"), cell("Windows x64"), cell("Android arm64（iOS 未构建）")],
        [cell("安装方式"), cell("无需安装"), cell("下载 zip / 安装包"), cell("侧载 APK")],
        [cell("更新方式"), cell("部署即生效"), cell("设置 → 检查更新"), cell("重新安装 APK")],
        [cell("输入方式"), cell("键鼠 / 触屏"), cell("键鼠 + 麦克风"), cell("触屏 + 麦克风")],
        [cell("文件能力"), cell("浏览器沙箱"), cell("文件框 / 拖拽 / PDF 保存"), cell("系统文件选择器")],
        [cell("本地存储"), cell("浏览器缓存"), cell("本地缓存 + 偏好"), cell("本地缓存 + 偏好")],
    ]
    story.append(make_table(tech, [3.0 * cm, 3.8 * cm, 4.1 * cm, 4.1 * cm]))
    story += [
        p("三、账号与导航", "h1"),
        p("账号：三端同一 Supabase 账号体系，邮箱注册/登录，管理员另走管理员登录；"
          "三端均无游客模式（公开协议、帮助等页面除外）。", "body"),
        bullet("网页版：左侧导航 + 顶栏；管理后台为宽表页面。"),
        bullet("桌面 App：首页左缘半椭圆轮盘 + 中间小基 + 右侧栏；"
               "顶栏含纯净模式、全局搜索（Ctrl+K）、消息与设置。"),
        bullet("手机 App：首页左右边缘键（左轮盘 / 右侧栏），"
               "全部功能收进小基面板；竖屏长按、横屏按桌面双击逻辑。"),
        p("四、小基对话", "h1"),
        p("三端共用 /community/xiaoji 系列接口：流式闲聊、计划/评估/题目卡、"
          "代码沙箱、查看思路、发送题目与题集、识图、视频分析、语音通话。"
          "差异在语音与视频的采集方式：", "body"),
        bullet("网页版：浏览器语音识别；屏幕/摄像头能力取决于浏览器授权。"),
        bullet("桌面 App：麦克风 PCM16 16k → /xiaoji/asr-ws；TTS 逐句播报；"
               "media_kit 抽帧做视频分析；原视频可留存 Supabase。"),
        bullet("手机 App：与桌面同一套 ASR/TTS/通话链路；视频分析依赖 "
               "media_kit Android 实现，本轮未真机验证。"),
        p("五、随堂记录（三端差异最大）", "h1"),
        p("网页版以「屏幕录制」为核心：getDisplayMedia 录屏 + 麦克风 + "
          "浏览器语音识别，按画面变化抽帧成幻灯片，录制中每 120 秒生成实时纪要，"
          "课后逐页笔记；也可以只分析本课资料、不录屏。", "body"),
        p("桌面 / 手机 App 以「麦克风 + 拍照」为核心：连续 ASR、"
          "拍照或选图作为幻灯片/板书、上传本课资料，停止后保存草稿，"
          "在笔记页改错并生成。App 没有屏幕录制与实时纪要，"
          "这是移动端场景下的有意取舍。", "body"),
        bullet("三端共有：本课资料（PPT/PDF/Word/Excel/文本/图片，≤20MB、≤5 份）、"
               "笔记生成、逐段改错、重新生成、会话版本与历史。"),
        bullet("网页版独有：屏幕录制、屏幕抽帧、录制中实时纪要、视频抽帧。"),
        bullet("移动端独有：本课资料正文随会话带到笔记页、离线查看已缓存笔记；"
               "采集页与笔记页均可补加资料。"),
        p("六、社区、后台与桌面/移动专有", "h1"),
        bullet("社区：三端均有动态、好友、排行、私聊、发图、表情包、用户主页；"
               "私聊 WS 目前是单 worker 进程内连接表。"),
        bullet("管理后台：网页版是完整宽表；App 按手机操作重排为工作台 + "
               "用户 / 待办 / 公告 / 日志 / 题库 / 安全 / 视频 / 系统 / 计划等页，"
               "系统设置修改与图片公告仍建议网页端。"),
        bullet("桌面专有：桌宠、17 个动作的全局快捷键、拖拽上传、"
               "窗口控制、PDF 导出保存框。"),
        bullet("手机专有：触屏边缘键与小基面板、长按重命名、"
               "横屏按桌面布局；无桌宠、快捷键与拖拽。"),
        PageBreak(),
        p("七、离线与数据", "h1"),
        p("App 按账号把课堂列表/详情、课程与资料、小组项目各 Tab、考纲列表"
          "缓存到本机；列表先读缓存再刷网络，断网时回退缓存并在页头下方"
          "显示「离线模式 · 显示上次登录的数据」。缓存单条 ≤4MB、"
          "最多 240 个文件，按最近使用时间淘汰；网页版不做本地离线缓存。", "body"),
        p("八、验证状态与建议", "h1"),
        bullet("网页版：npm run build 通过；生产 API 321 条路径，"
               "课堂 v2 / 课程资料 / 小组项目已上线。"),
        bullet("桌面 App：Windows Release 构建通过；本轮在桌面逐页核对页头、"
               "卡片、轮盘与重命名。"),
        bullet("手机 App：Android arm64 已装机（iQOO Z11 Turbo / Android 16）；"
               "课程资料、小组项目、随堂记录、本课资料生成与重命名已真机验证；"
               "iOS 未构建。"),
        p("建议：日常长时段学习与桌面效率用桌面 App；随身录音、拍照与碎片学习"
          "用手机 App；课堂投屏、宽表后台与需要屏幕录制时用网页版。"
          "三端数据同源，可交替使用。", "body"),
        Spacer(1, 0.4 * cm),
        p(f"文件生成：{DATE} · project1/docs/client_matrix/gen_pdf.py", "small"),
    ]

    doc = BaseDocTemplate(
        OUT,
        pagesize=A4,
        leftMargin=2.2 * cm,
        rightMargin=2.2 * cm,
        topMargin=2.0 * cm,
        bottomMargin=1.8 * cm,
        title="基智 · 多端能力对比",
        author="基智项目组",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height,
                  id="main")
    doc.addPageTemplates([
        PageTemplate(id="main", frames=[frame], onPage=on_page),
    ])
    doc.build(story)
    print(f"OK: {OUT}")


if __name__ == "__main__":
    build()
