# -*- coding: utf-8 -*-
"""用 ReportLab 直接产出通用技术报告 PDF。

不走 Word —— 本机 Word 的 PDF 导出会挂死（不可见对话框），
ReportLab 的输出是确定性的，且排版完全可控。

报告本身与任何比赛无关：封面、页眉、编号、输出文件名全部来自
`profiles/*.json`。默认使用 `profiles/default.json`（通用版）；
需要投某个比赛时，另写一个 profile 再传入 `--profile`，正文数据源不变。

模板格式要求：
    宋体；目录标题二号粗体；一级标题三号粗体；二级标题四号粗体；
    三级标题小四粗体；正文小四；单倍行距；
    A4 纵向；页边距上下 2.5cm、左右 3cm；页眉页脚 1.5cm。
"""
import argparse
import json
import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (BaseDocTemplate, Frame, Image, KeepTogether,
                                NextPageTemplate, PageBreak, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)
from reportlab.platypus.flowables import HRFlowable, CondPageBreak
from reportlab.platypus.tableofcontents import TableOfContents

import process_content as C

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = "C:/Windows/Fonts"
PROFILE = {}


def load_profile(path):
    """读取封面/页眉/输出配置；路径字段相对 report/ 目录。"""
    with open(path, encoding="utf-8") as f:
        p = json.load(f)
    p.setdefault("header", f"{C.TITLE} · 技术报告")
    p.setdefault("header_logo", "")
    p.setdefault("header_year_prefix", False)
    p.setdefault("cover_lines", [])
    p.setdefault("info_lines", [])
    p.setdefault("date", C.DATE)
    p.setdefault("brief_title", "项目简介")
    p.setdefault("doc_title", f"{C.TITLE} 技术报告")
    p.setdefault("doc_author", "")
    p.setdefault("doc_subject", "技术报告")
    p.setdefault("output", "../技术报告.pdf")
    return p

# ---------------------------------------------------------------- 避头尾
# ReportLab 的 CJK 换行「逐字可断」，会把句号、逗号、右引号甩到行首。
# 中文排版不允许这样。这里挂到换行函数上做「标点悬挂」：
# 行首若是收尾标点，就把它并回上一行行尾（标点悬出正文区，
# 正是中文排版的标准做法，右边距 3cm 足够容纳）。
import reportlab.platypus.paragraph as _para

NO_LINE_START = set("。，、；：？！）】》」』”’〉·…～%‰℃,.;:?!)]}")

_orig_wordSplit = _para.wordSplit


def _kinsoku_wordSplit(text, maxWidths, fontName, fontSize):
    lines = _orig_wordSplit(text, maxWidths, fontName, fontSize)
    out = []
    for sp, seg in lines:
        if out and seg and seg[0] in NO_LINE_START:
            while seg and seg[0] in NO_LINE_START:
                psp, pt = out[-1]
                out[-1] = (psp, pt + seg[0])
                seg = seg[1:]
            if not seg:
                continue
        out.append((sp, seg))
    return out


_para.wordSplit = _kinsoku_wordSplit

# ---------------------------------------------------------------- 字体
# 注意：不要用 C:/Windows/Fonts/simsunb.ttf。那个文件虽然叫「宋体粗体」，
# 但它的 cmap 里查不到「基」等常用汉字（60447 个字形却缺常用字），
# 用它会整行渲染成豆腐块。改用「宋体 + 描边」合成粗体 —— 这正是
# Word 自己渲染「宋体加粗」的做法，字形完全一致。
pdfmetrics.registerFont(TTFont("Song", f"{FONTS}/simsun.ttc", subfontIndex=0))
# 封面用黑体、封面信息行用仿宋 —— 与模板一致（正文仍是宋体）
pdfmetrics.registerFont(TTFont("Hei", f"{FONTS}/simhei.ttf"))
pdfmetrics.registerFont(TTFont("Fang", f"{FONTS}/simfang.ttf"))


class BoldP(Paragraph):
    """合成粗体段落：以描边方式重绘字形，得到真正的宋体加粗。"""

    def draw(self):
        c = self.canv
        c.setStrokeColor(colors.black)
        c.setLineWidth(0.45)
        c._code.append("2 Tr")          # PDF 文本渲染模式 2 = 填充 + 描边
        Paragraph.draw(self)
        c._code.append("0 Tr")
        c.setLineWidth(0.5)

SZ_2, SZ_3, SZ_4, SZ_X4, SZ_5 = 22, 16, 14, 12, 9

# ---------------------------------------------------------------- 样式
LEAD = 1.32          # 单倍行距（中文约 1.3 倍字号）

S = {}
BOLD_STYLES = set()


def mk(text, style):
    """按样式选普通段落或合成粗体段落。"""
    cls = BoldP if style.name in BOLD_STYLES else Paragraph
    return cls(text, style)


S["body"] = ParagraphStyle(
    "body", fontName="Song", fontSize=SZ_X4, leading=SZ_X4 * LEAD,
    firstLineIndent=SZ_X4 * 2, alignment=TA_JUSTIFY, spaceAfter=6,
    wordWrap="CJK", textColor=colors.HexColor("#1A2233"))
S["bullet"] = ParagraphStyle(
    "bullet", parent=S["body"], firstLineIndent=0, leftIndent=SZ_X4 * 1.6,
    bulletIndent=SZ_X4 * 0.4, spaceAfter=4)
S["h1"] = ParagraphStyle(
    "h1", fontName="Hei", fontSize=SZ_3, leading=SZ_3 * LEAD,
    spaceBefore=16, spaceAfter=6, wordWrap="CJK",
    textColor=colors.HexColor("#1F3A5F"))
S["h2"] = ParagraphStyle(
    "h2", fontName="Hei", fontSize=SZ_4, leading=SZ_4 * LEAD,
    spaceBefore=12, spaceAfter=6, wordWrap="CJK",
    textColor=colors.HexColor("#2A6F7E"))
S["h3"] = ParagraphStyle(
    "h3", fontName="Hei", fontSize=SZ_X4, leading=SZ_X4 * LEAD,
    spaceBefore=9, spaceAfter=4, wordWrap="CJK",
    textColor=colors.HexColor("#3A4A5E"))
S["caption"] = ParagraphStyle(
    "caption", fontName="Song", fontSize=SZ_5, leading=SZ_5 * 1.5,
    alignment=TA_CENTER, textColor=colors.HexColor("#40454F"),
    spaceBefore=3, spaceAfter=11, wordWrap="CJK")
S["code"] = ParagraphStyle(
    "code", fontName="Song", fontSize=SZ_5, leading=SZ_5 * 1.45,
    wordWrap="CJK", textColor=colors.HexColor("#1A2233"))
S["tcell"] = ParagraphStyle(
    "tcell", fontName="Song", fontSize=9.0, leading=9.0 * 1.32,
    wordWrap="CJK")
S["thead"] = ParagraphStyle(
    "thead", parent=S["tcell"], fontName="Hei", alignment=TA_CENTER,
    textColor=colors.white)
# 封面：标题黑体 22 / 20 / 18pt 居中；信息行仿宋 16pt，左缩进 116pt（照模板）
S["cov22"] = ParagraphStyle("cov22", fontName="Hei", fontSize=30,
                            leading=30 * 1.45, alignment=TA_LEFT, wordWrap="CJK",
                            textColor=colors.white)
S["cov20"] = ParagraphStyle("cov20", fontName="Hei", fontSize=19,
                            leading=19 * 1.55, alignment=TA_LEFT, wordWrap="CJK",
                            textColor=colors.white)
S["cov18"] = ParagraphStyle("cov18", fontName="Hei", fontSize=13,
                            leading=13 * 1.55, alignment=TA_LEFT, wordWrap="CJK",
                            textColor=colors.HexColor("#BFD7EA"))
S["cov_info"] = ParagraphStyle("cov_info", fontName="Song", fontSize=11.5,
                               leading=11.5 * 2.0, leftIndent=0, wordWrap="CJK",
                               textColor=colors.HexColor("#DCE6F2"))
S["toctitle"] = ParagraphStyle(
    "toctitle", fontName="Hei", fontSize=SZ_2, leading=SZ_2 * 1.6,
    alignment=TA_CENTER, spaceAfter=18, wordWrap="CJK")
S["toc1"] = ParagraphStyle(
    "toc1", fontName="Song", fontSize=11, leading=11 * 1.5,
    wordWrap="CJK")
S["toc2"] = ParagraphStyle(
    "toc2", fontName="Song", fontSize=10, leading=10 * 1.45,
    leftIndent=10 * 2, wordWrap="CJK")
S["toc3"] = ParagraphStyle(
    "toc3", fontName="Song", fontSize=11, leading=11 * 1.7,
    leftIndent=11 * 4, wordWrap="CJK")


# ---------------------------------------------------------------- 文档模板
class Report(BaseDocTemplate):
    """带目录页码回填的文档模板。"""

    def afterFlowable(self, flowable):
        if not isinstance(flowable, Paragraph):
            return
        name = flowable.style.name
        if name in ("h1", "h2"):
            level = int(name[1]) - 1
            self.notify("TOCEntry", (level, flowable.getPlainText(), self.page))


def decorate(canv, doc):
    """页眉每页都印（封面也有）；页脚封面不编页码。

    页眉完全由 profile 决定：比赛 profile 可以给 logo 和「2026」年份前缀；
    通用 profile 没有 logo，只印一行文档标题。
    """
    canv.saveState()
    if doc.page == 1:
        # 深色封面：整页底色 + 顶部青色细线 + 底部深色带
        canv.setFillColor(colors.HexColor("#12263A"))
        canv.rect(0, 0, A4[0], A4[1], fill=1, stroke=0)
        canv.setFillColor(colors.HexColor("#2A7F8E"))
        canv.rect(0, A4[1] - 0.45 * cm, A4[0], 0.16 * cm, fill=1, stroke=0)
        canv.setFillColor(colors.HexColor("#1B3550"))
        canv.rect(0, 0, A4[0], 2.6 * cm, fill=1, stroke=0)
        canv.restoreState()
        return

    canv.setFillColor(colors.HexColor("#5A6B80"))

    header_y = A4[1] - 1.5 * cm - 8

    canv.setStrokeColor(colors.black)
    canv.setLineWidth(0.5)
    canv.line(3.0 * cm, header_y - 4, A4[0] - 3.0 * cm, header_y - 4)

    logo_rel = PROFILE.get("header_logo") or ""
    if logo_rel:
        logo = logo_rel if os.path.isabs(logo_rel) else os.path.join(HERE, logo_rel)
        if os.path.exists(logo):
            logo_h = 15.0
            # 官方 AiC 图形宽高比；其它 logo 按原图比例缩放
            from PIL import Image as PILImage
            try:
                iw, ih = PILImage.open(logo).size
                logo_w = logo_h * iw / ih
            except Exception:
                logo_w = logo_h * 500 / 204
            canv.drawImage(logo, 3.0 * cm, header_y - 2, width=logo_w, height=logo_h,
                           mask="auto")

    title = PROFILE.get("header") or f"{C.TITLE} · 技术报告"
    year_prefix = bool(PROFILE.get("header_year_prefix")) and title.startswith("2026")
    if year_prefix:
        # 比赛模板：2026 用 Times，其余中文用宋体
        w_year = pdfmetrics.stringWidth("2026", "Times-Roman", 10.5)
        w_cn = pdfmetrics.stringWidth(title[4:], "Song", 10.5)
        text_x = A4[0] - 3.0 * cm - w_year - w_cn
        canv.setFont("Times-Roman", 10.5)
        canv.drawString(text_x, header_y, "2026")
        canv.setFont("Song", 10.5)
        canv.drawString(text_x + w_year, header_y, title[4:])
    else:
        w = pdfmetrics.stringWidth(title, "Song", 10.5)
        canv.setFont("Song", 10.5)
        canv.drawString(A4[0] - 3.0 * cm - w, header_y, title)

    canv.setStrokeColor(colors.HexColor("#C9D3E0"))
    canv.setLineWidth(0.5)
    canv.line(3.0 * cm, 2.05 * cm, A4[0] - 3.0 * cm, 2.05 * cm)
    canv.setFillColor(colors.HexColor("#5A6B80"))
    canv.setFont("Song", 8.5)
    canv.drawString(3.0 * cm, 1.45 * cm, "基智 · 随堂｜AI 赋能学习生产力流程设计书")
    canv.drawRightString(A4[0] - 3.0 * cm, 1.45 * cm, f"第 {doc.page} 页")
    canv.restoreState()


def footer(canv, doc):
    decorate(canv, doc)


def make_table(headers, rows, widths):
    data = [[mk(h, S["thead"]) for h in headers]]
    for r in rows:
        data.append([mk(str(c), S["tcell"]) for c in r])
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D3E0")),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1F3A5F")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, colors.HexColor("#F5F8FC")]),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def build_story():
    st = []

    # ---------------- 封面（完全由 profile 驱动）----------------
    st.append(Spacer(1, 2.0 * cm))
    for item in PROFILE.get("cover_lines", []):
        text = (item.get("text") or "").strip()
        style = item.get("style", "cov20")
        if not text:
            st.append(Spacer(1, 0.45 * cm))
        else:
            st.append(Paragraph(text, S.get(style, S["cov20"])))
    st.append(Spacer(1, 2.5 * cm))
    for line in PROFILE.get("info_lines", []):
        st.append(Paragraph(
            f"{line.get('label', '')}：{line.get('value', '')}", S["cov_info"]))
    st.append(Spacer(1, 2.2 * cm))
    st.append(Paragraph(f"日期：{PROFILE.get('date') or C.DATE}", S["cov_info"]))
    st.append(PageBreak())

    # ---------------- 目录 ----------------
    st += [mk("目  录", S["toctitle"])]
    toc = TableOfContents()
    toc.levelStyles = [S["toc1"], S["toc2"], S["toc3"]]
    toc.dotsMinLevel = 0
    st += [toc, PageBreak()]

    # ---------------- 执行摘要 ----------------
    st += [mk(PROFILE.get("brief_title") or "项目简介", S["h1"]),
           Paragraph(C.BRIEF, S["body"])]
    if hasattr(C, "SUMMARY_TABLE"):
        st += [Spacer(1, 10), make_table(*C.SUMMARY_TABLE), Spacer(1, 8)]
    st.append(PageBreak())

    # ---------------- 正文 ----------------
    first_h1 = True
    i = 0
    n = len(C.BLOCKS)
    while i < n:
        blk = C.BLOCKS[i]
        kind = blk[0]
        if kind == "h1":
            if not first_h1:
                st.append(CondPageBreak(5.0 * cm))
            first_h1 = False
            st.append(mk(blk[1], S["h1"]))
            st.append(HRFlowable(width="100%", thickness=1.1,
                                 color=colors.HexColor("#2A7F8E"),
                                 spaceBefore=2, spaceAfter=10))
        elif kind in ("h2", "h3"):
            head = mk(blk[1], S[kind])
            if i + 1 < n and C.BLOCKS[i + 1][0] == "table":
                _, headers, rows, widths = C.BLOCKS[i + 1]
                t = make_table(headers, rows, widths)
                if len(rows) <= 8:
                    st.append(KeepTogether([head, Spacer(1, 4), t, Spacer(1, 10)]))
                else:
                    st += [CondPageBreak(8.0 * cm), head, Spacer(1, 4), t,
                           Spacer(1, 10)]
                i += 2
                continue
            st.append(head)
        elif kind == "p":
            st.append(mk(blk[1], S["body"]))
        elif kind == "b":
            st.append(Paragraph(blk[1], S["bullet"], bulletText="·"))
        elif kind == "code":
            inner = [Paragraph(ln.replace("&", "&amp;").replace("<", "&lt;")
                               .replace(">", "&gt;").replace(" ", "&nbsp;")
                               or "&nbsp;", S["code"]) for ln in blk[1]]
            box = Table([[p] for p in inner], colWidths=[15.0 * cm])
            box.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#F2F4F8")),
                ("BOX", (0, 0), (-1, -1), 0.4, colors.HexColor("#D6DCE7")),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ("TOPPADDING", (0, 0), (-1, -1), 2),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
            ]))
            st += [Spacer(1, 4), box, Spacer(1, 8)]
        elif kind == "img":
            path = os.path.join(HERE, blk[1])
            from PIL import Image as PILImage
            w, h = PILImage.open(path).size
            tw = blk[2] * cm
            im = Image(path, width=tw, height=tw * h / w)
            st.append(KeepTogether([im, mk(blk[3], S["caption"])]))
        elif kind == "table":
            _, headers, rows, widths = blk
            t = make_table(headers, rows, widths)
            if len(rows) <= 8:
                st.append(KeepTogether([Spacer(1, 4), t, Spacer(1, 10)]))
            else:
                st += [Spacer(1, 4), t, Spacer(1, 10)]
        elif kind == "pb":
            st.append(PageBreak())
        i += 1
    return st


def main():
    parser = argparse.ArgumentParser(description="生成通用技术报告 PDF")
    parser.add_argument(
        "--profile",
        default=os.path.join(HERE, "profiles", "process.json"),
        help="封面/页眉/输出配置；路径字段相对 report/ 目录",
    )
    args = parser.parse_args()

    global PROFILE
    PROFILE = load_profile(args.profile)

    out = os.path.abspath(os.path.join(HERE, PROFILE["output"]))
    os.makedirs(os.path.dirname(out), exist_ok=True)

    doc = Report(out, pagesize=A4,
                 topMargin=2.5 * cm, bottomMargin=2.5 * cm,
                 leftMargin=3.0 * cm, rightMargin=3.0 * cm,
                 title=PROFILE["doc_title"],
                 author=PROFILE["doc_author"],
                 subject=PROFILE["doc_subject"])
    frame = Frame(doc.leftMargin, doc.bottomMargin,
                  doc.width, doc.height, id="main")
    doc.addPageTemplates([PageTemplate(id="all", frames=[frame],
                                       onPage=footer)])
    doc.multiBuild(build_story())

    from pypdf import PdfReader
    n = len(PdfReader(out).pages)
    print("PROFILE =", PROFILE.get("key"), "->", args.profile)
    print("OK ->", out)
    print("PAGES =", n)
    print("BYTES =", os.path.getsize(out))
    print("项目简介字数 =", len(C.BRIEF))


if __name__ == "__main__":
    main()
