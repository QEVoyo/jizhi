# -*- coding: utf-8 -*-
"""把《项目白皮书》Markdown 转成排版好的 HTML，供 Chrome 打印成 PDF。

链：
    project1/docs/项目白皮书.md
      → python project1/docs/whitepaper/build_html.py
      → _whitepaper.html
      → node project1/docs/whitepaper/print_pdf.mjs
      → project1/docs/项目白皮书.pdf

不要手改 PDF；改内容只改 Markdown，然后重跑这两步。
"""
import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
DOCS = HERE.parent
SRC = DOCS / "项目白皮书.md"
OUT = HERE / "_whitepaper.html"

text = SRC.read_text(encoding="utf-8")
md = markdown.Markdown(
    extensions=["tables", "sane_lists", "toc", "fenced_code"],
    extension_configs={"toc": {"toc_depth": "2-3", "permalink": False}},
)
body = md.convert(text)
toc = md.toc


def _classify_table(html: str, marker: str, cls: str) -> str:
    """给包含指定表头的表格加 class，用于单独设列宽/分页。"""
    pattern = re.compile(
        r"<table>((?:(?!</table>).)*?" + re.escape(marker) +
        r"(?:(?!</table>).)*?)</table>", re.S)
    return pattern.sub(
        lambda m: f'<table class="{cls}">' + m.group(1) + "</table>",
        html, count=1)


body = _classify_table(body, "<th>工作流</th>", "workflow-table")
body = _classify_table(body, "<th>层</th>", "arch-table")
body = _classify_table(body, "<th>赛题要求</th>", "futurecup-table")
body = _classify_table(body, "<th>赛题指出的问题</th>", "challenge-table")
body = _classify_table(body, "<th>版本</th>", "revision-table")

# 白皮书源文件在 docs/ 下，图片路径写 whitepaper/figures/...
# 生成的 HTML 在 whitepaper/ 下，需去掉一层前缀。
body = body.replace('src="whitepaper/figures/', 'src="figures/')

# 封面：把 Markdown 顶部的元信息引用块换成结构化信息卡
cover_meta = """
<div class="cover-meta">
  <div><span>版本</span>v1.3 · 2026-11-20</div>
  <div><span>赛事</span>第五届「未来杯」创新大赛 · 赛题一 Agent 编排创新应用</div>
  <div><span>项目</span>基智Harness · 基智-多智能体学习平台（Jizhi Learn）</div>
  <div><span>团队</span>KFC</div>
  <div><span>关键词</span>三环自进化编排 · 可信生成 · 动态调度 · 学习闭环</div>
  <div><span>说明</span>产品与运行数据来自真实记录；商业与阶段规划标注为规划/待验证</div>
</div>
<div class="cover-note">本白皮书用于未来杯赛题一的项目阐述、方案展示与合作交流，不构成收入或效果承诺。</div>
"""
body = re.sub(r"<blockquote>.*?</blockquote>", cover_meta, body, count=1, flags=re.S)
body = body.replace(
    "<h1",
    '<div class="cover-kicker">未来杯 · 赛题一 · Agent 编排创新应用</div>\n<h1',
    1,
)
# 封面标题单独排版：主标题 + 副标题，避免长标题折行折在「· 项目」处
body = re.sub(
    r"<h1[^>]*>.*?</h1>",
    '<h1 class="cover-title">基智Harness'
    '<span>基智多智能体学习平台 · 项目白皮书</span></h1>',
    body, count=1, flags=re.S,
)

# 封面之后插入目录页；附录前也分页
body = body.replace(
    "<hr />",
    '<div class="page-break"></div>\n'
    '<div class="toc-title">目录</div>\n' + toc,
    1,
)

# 只给「摘要 / 一、项目概述 / 附录」强制分页；其余章节连续排版，
# 避免表格跨页后在章末留下整页空白。
for prefix in ("摘要", "一、项目概述", "附录"):
    body = re.sub(
        r"(<h2[^>]*>\s*" + re.escape(prefix) + r")",
        r'<div class="page-break"></div>\1',
        body, count=1,
    )

CSS = r"""
@page { size: A4; }
* { box-sizing: border-box; }
html, body {
  margin: 0; padding: 0;
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
  font-size: 10.2pt; line-height: 1.68; color: #1f2328;
  -webkit-print-color-adjust: exact; print-color-adjust: exact;
}
h1 {
  font-size: 27pt; line-height: 1.3; text-align: center;
  color: #1a5fd0; margin: 10mm 0 6pt; letter-spacing: 1px;
}
.cover-title {
  font-size: 30pt; line-height: 1.35; margin: 8mm 0 4pt;
}
.cover-title span {
  display: block; font-size: 15pt; line-height: 1.6;
  color: #374151; font-weight: 500; letter-spacing: 1.5px;
  margin-top: 7pt;
}
.cover-kicker {
  text-align: center; color: #409eff; font-size: 11pt;
  letter-spacing: 2px; margin-top: 26mm;
}
.cover-meta {
  width: 84%; margin: 16mm auto 0;
  background: #f8faff; border: 0.5pt solid #e3e9f5; border-radius: 8pt;
  padding: 14pt 18pt; font-size: 10pt; line-height: 1.8;
}
.cover-meta div { margin: 3pt 0; }
.cover-meta span {
  display: inline-block; width: 18mm;
  color: #6b7280; font-weight: 700;
}
.cover-note {
  text-align: center; color: #8c8fa7; font-size: 9.5pt;
  margin-top: 18mm; line-height: 1.7;
}
h2 {
  font-size: 16pt; color: #1a5fd0; border-bottom: 1.5pt solid #cfe0ff;
  padding-bottom: 4pt; margin: 18pt 0 8pt;
  page-break-after: avoid; break-after: avoid;
}
h3 {
  font-size: 12.5pt; color: #111827; margin: 13pt 0 4pt;
  page-break-after: avoid; break-after: avoid;
}
h4 { font-size: 11pt; margin: 10pt 0 3pt; page-break-after: avoid; }
p { margin: 0 0 6pt; text-align: justify; }
ul, ol { margin: 3pt 0 8pt 18pt; padding: 0; }
li { margin: 2pt 0; }
strong { color: #111827; }
img {
  display: block; max-width: 100%; height: auto;
  margin: 10pt auto 4pt; border-radius: 4pt;
  page-break-inside: avoid; break-inside: avoid;
}
p.caption {
  text-align: center; font-size: 9pt; color: #6b7280;
  margin: 0 0 12pt; line-height: 1.5;
}
blockquote {
  background: #f5f8ff; border-left: 3pt solid #409eff;
  padding: 7pt 11pt; margin: 8pt 0; color: #374151;
}
blockquote p { margin: 2pt 0; }
table {
  width: 100%; border-collapse: collapse; margin: 7pt 0 11pt;
  font-size: 8.7pt; page-break-inside: auto;
}
thead { display: table-header-group; }
th, td {
  border: 0.5pt solid #cbd5e1; padding: 3.5pt 5pt;
  vertical-align: top; overflow-wrap: anywhere;
}
th { background: #eef4ff; color: #111827; font-weight: 700; }
tr { page-break-inside: avoid; break-inside: avoid; }
.workflow-table { table-layout: fixed; page-break-inside: avoid; break-inside: avoid; }
.workflow-table th:nth-child(1) { width: 23%; }
.workflow-table th:nth-child(2) { width: 9%; }
.workflow-table th:nth-child(3) { width: 47%; }
.workflow-table th:nth-child(4) { width: 21%; }
.arch-table { table-layout: fixed; page-break-inside: avoid; break-inside: avoid; }
.arch-table th:nth-child(1) { width: 14%; }
.arch-table th:nth-child(2) { width: 86%; }
.futurecup-table { table-layout: fixed; }
.futurecup-table th:nth-child(1) { width: 14%; }
.futurecup-table th:nth-child(2) { width: 32%; }
.futurecup-table th:nth-child(3) { width: 40%; }
.futurecup-table th:nth-child(4) { width: 14%; }
.challenge-table { page-break-inside: avoid; break-inside: avoid; }
.revision-table { table-layout: fixed; }
.revision-table th:nth-child(1) { width: 9%; }
.revision-table th:nth-child(2) { width: 16%; }
.revision-table th:nth-child(3) { width: 75%; }
pre {
  background: #f6f8fb; border: 0.5pt solid #e3e9f5; border-radius: 4pt;
  padding: 8pt 10pt; margin: 8pt 0 11pt;
  white-space: pre; overflow: hidden; max-width: 100%;
  font-family: Consolas, "Courier New", monospace;
  font-size: 7.6pt; line-height: 1.4;
}
code {
  font-family: Consolas, "Courier New", monospace;
  background: #f3f4f6; padding: 1pt 3pt; border-radius: 2pt;
  font-size: 8.8pt;
}
pre code { background: none; padding: 0; font-size: inherit; }
hr { border: none; border-top: 0.5pt solid #e5e9f2; margin: 10pt 0; }
a { color: #1a5fd0; text-decoration: none; }
.page-break { page-break-before: always; break-before: page; height: 0; }
.toc { background: #f8faff; border: 0.5pt solid #e3e9f5; border-radius: 6pt;
       padding: 8pt 12pt; margin: 5pt 0 10pt; font-size: 8.8pt; }
.toc-title { font-size: 14pt; color: #1a5fd0; font-weight: 700; margin: 8pt 0 5pt; }
.toc ul { list-style: none; margin: 0; padding: 0; }
.toc li { margin: 1.3pt 0; }
.toc ul ul { margin-left: 12pt; font-size: 8.3pt; color: #4b5563; }
.toc a { color: #1a5fd0; }
ul li::marker { color: #409eff; }
"""

html = f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8" />
<title>基智Harness · 项目白皮书</title>
<style>{CSS}</style>
</head>
<body>
{body}
</body>
</html>
"""
OUT.write_text(html, encoding="utf-8")
print("OK ->", OUT)
print("HTML chars", len(html))
