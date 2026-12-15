# 基智文档地图与更新规程

> 更新日期：2026-12-09 · 本文件是「文档怎么分类、一次改动要动哪些文件」的唯一入口。
> 全部项目文档集中在 **`project1/docs/`**；代码、SQL、子项目 README 仍在各自目录。
> `_docs_backup_20261018/`、`_competition/` 里的旧 PDF、
> `D:\作品集\基智-多智能体学习平台 AIC省赛.zip`、
> `D:\作品集\基智-多智能体学习平台 AIC国赛（预赛）.zip`、
> `D:\作品集\基智-多智能体学习平台 AIC校赛.zip` 都是快照，**不要反向覆盖**。

## 零、目录结构

```text
project1/
├── docs/                          # ← 所有文档都在这里
│   ├── README.md                  # 本文件：文档地图 + 更新规程
│   ├── CHANGELOG.md               # 面向使用者的更新日志
│   ├── SYSTEM_MANUAL.md           # A 主文档
│   ├── PROJECT_SUMMARY.md
│   ├── PROJECT_LOG.md
│   ├── WORKFLOW_STANDARD.md
│   ├── XIAOJI_PAGE_AGENT_DESIGN.md    # B 专题设计
│   ├── message_center_design.md
│   ├── AGENT_ORCHESTRATION_DESIGN.md
│   ├── agent_center_design.md
│   ├── learning_materials_design.md   # 学习资料：本地库/AI 归类/动态合并/迁移
│   ├── agent_project_collaboration_design.md # 项目协作：AI 拆解/派发/审核/汇总
│   ├── comic_library_design.md        # 漫画库 v0.2：考纲书/章/节、旁白、底图
│   ├── app_feedback_design.md         # App 信息弹窗 + 触感马达系统设计
│   ├── app_share_design.md            # App 分享到外部 + 公开分享页 + 下载安装
│   ├── offline_first_design.md        # App 全局离线优先：缓存分层/预热/写队列/加载体验
│   ├── AGENT_AUDIT.md
│   ├── 技术报告.pdf               # C 对外材料（通用版构建产物）
│   ├── report/                    # 技术报告构建链（与比赛无关）
│   │   ├── content.py             # 正文唯一数据源
│   │   ├── gen_pdf.py             # ReportLab 生成器（支持 --profile）
│   │   ├── figures/               # 技术报告插图
│   │   └── profiles/default.json  # 通用封面/页眉（比赛 profile 放 _competition/profiles/）
│   ├── 答辩口稿与预测问题.md      # C 对外材料（源）
│   ├── 答辩口稿与预测问题.pdf      # C 对外材料（构建产物）
│   ├── 项目白皮书.md              # C 对外材料（源：背景/方案/成效/商业/团队）
│   ├── 项目白皮书.pdf              # C 对外材料（构建产物）
│   ├── whitepaper/                # 白皮书 PDF 构建链
│   │   ├── build_html.py          # Markdown → HTML（封面/目录/分页/表格样式）
│   │   ├── print_pdf.mjs          # Chrome headless → A4 PDF
│   │   └── figures/               # 六层架构图、三环自进化图
│   ├── competition_process/       # 本赛题流程设计（PDF 源 + 可执行清单）
│   │   ├── process_content.py     # 流程书正文
│   │   ├── chapter10_11.py        # 方向二/五扩展设计 + 视觉资产规范
│   │   ├── gen_process_pdf.py     # ReportLab 生成器
│   │   ├── make_figures.py        # 风格板、流程图、资产流水线
│   │   ├── figures/               # 上述插图
│   │   ├── profiles/process.json  # 封面/页眉/输出
│   │   └── backlog.json           # 56 项任务、依赖、验收、自动化/人工
│   ├── 基智_AI赋能学习生产力_流程设计.pdf
│   ├── 基智多端能力对比.pdf        # C 对外材料（网页版 / 桌面 App / 手机 App）
│   ├── client_matrix/             # 多端对比构建链
│   │   └── gen_pdf.py             # ReportLab 生成器
│   └── logs/                      # 每日流水
├── backend/
├── frontend/
└── *.sql
```

- 子项目 README（`frontend/README.md`、`_competition/*/README-*.md`）跟着各自项目走，不搬进 docs
- 技术报告的正文源、图表与构建脚本在 `docs/report/`；PDF 默认输出 `docs/技术报告.pdf`
- 比赛专用封面/页眉/编号放在 `_competition/profiles/*.json`，不写进正文数据源
- profile 的 `output` 可以写成比赛要求的文件名；省赛/校赛/国赛提交目录只在用户确认后覆盖
- 新增项目文档一律放 `project1/docs/`，不要再放回 `project1/` 根目录

## 一、文档分层

| 层级 | 文档 | 作用 | 什么时候必须动 |
|---|---|---|---|
| **A. 主文档** | `SYSTEM_MANUAL.md` | 系统说明书：架构、模块、接口、部署、验收 | 任何影响行为/接口/数据模型的改动 |
| | `PROJECT_SUMMARY.md` | 项目总结：给评委/老师看的一页纸版本 | 有用户可见变化或新指标时，在顶部加「更新要点」 |
| | `CHANGELOG.md` | 面向使用者的更新日志（按日期，最新在上） | 任何用户可见变化必须追加一条 |
| | `PROJECT_LOG.md` | 总日志：按时间编号的工程记录 | 每次实质改动追加一条 |
| | `logs/YYYY-MM-DD.md` | 当天流水：做了什么、怎么验证、待办 | 每次工作结束时追加 |
| **B. 专题设计** | `message_center_design.md` | 消息中心/已读语义契约 | 改消息、通知、已读、角标时 |
| | `XIAOJI_PAGE_AGENT_DESIGN.md` | 页面驻扎/小基形态设计 | 改 XiaojiPageHost、桌宠、页面动作时 |
| | `AGENT_ORCHESTRATION_DESIGN.md` | 多智能体编排、DAG、巡检 | 改编排运行时/工作流/记忆时 |
| | `agent_center_design.md` | 智能体中心页面与指标 | 改 Agent Center/调参日记时 |
| | `agent_harness_design.md` | 运行时 Harness 层：事件流、上下文装配、工具管线、验收语义、预设 | 改编排运行时/上下文/工具/成本/轨迹时 |
| | `comic_library_design.md` | 漫画库 v0.2：考纲=书 / 维度=章 / 题库小节=节、知识点旁白、章级模糊底图 | 改漫画库生成链路/页面/声音时 |
| | `app_feedback_design.md` | App 反馈系统：JzNotice 轻提示三层架构、JzHaptics 触感事件/强度/平台策略 | 改 App 轻提示、确认弹窗、触感/马达时 |
| | `app_share_design.md` | App 分享到微信/QQ、公开分享页、下载安装与安全边界 | 改分享入口、公开外链、下载页时 |
| | `offline_first_design.md` | App 全局离线优先：优先级、内存+磁盘缓存、GET 写穿、预热、离线写队列、加载体验 | 改 LocalCache / ApiClient 缓存 / 离线队列 / 预热时 |
| | `AGENT_AUDIT.md` | 智能体审计口径 | 改审计出口/证据链时 |
| **C. 对外材料** | `docs/report/content.py` → `docs/技术报告.pdf` | 通用技术报告（唯一正文源） | 架构/算法/指标/工程实践有新增时 |
| | `competition_process/` → `基智_AI赋能学习生产力_流程设计.pdf` | 本赛题流程设计：现状、目标、阶段、自动化边界、验收与任务清单 | 赛题/流程/范围变化时；改 `process_content.py` 后重跑 `gen_process_pdf.py` |
| | `答辩口稿与预测问题.md` → `.pdf` | 省赛答辩口稿 + 预测问答 | 数字/口径/演示路径变化时 |
| | `项目白皮书.md` → `.pdf` | 面向未来杯赛题一与合作方的项目说明：背景、方案、成效、商业模式、团队与赛题能力对照 | 对外口径、核心指标、商业模式或团队信息变化时；改完重跑 `whitepaper/` 链 |
| | `_competition/赛题一_PPT大纲_三环自进化编排.md` → `_competition/未来杯_赛题一_PPT_20261118/` | 未来杯赛题一 15 页 PPT（按赛事模板生成） | 大纲/模板/口径变化时；重跑 `_competition/build_futurecup_ppt.py` 并重新导出 PDF |
| | `_competition/未来杯_5其他_20261119/` → `D:\作品集\...未来杯\5.其他\` | 未来杯补充材料：在线体验、安装包、Demo、Docker、源码与技术佐证；根目录提交清单 / 可运行代码与在线演示 / 视频录制脚本 | 提交前更新；重跑 `build_docker_futurecup.py` / `assemble_assets.py` / `build_pdfs.py` |
| | 省赛/国赛目录的 PPT / 运行说明 / 源码说明 / 佐证材料 | 提交材料 | 提交前统一更新；改动后先确认再覆盖旧提交件 |
| **D. 工程规程** | `WORKFLOW_STANDARD.md` | 端到端流程、部署顺序、质量闸 | 改流程/部署/SOP 时 |
| | `../../CLAUDE.md`（仓库根目录） | 给 AI/新成员的第一页：文档规则与硬约定 | 改文档规程/构建链时 |
| | `frontend/README.md`、`_competition/jizhi-docker/README-运行说明.md`、`_competition/test-suite/README-测试说明.md` | 各子项目使用说明 | 改构建/运行/测试方式时 |
| **E. 归档** | `_docs_backup_20261018/`、`D:\作品集\...AIC省赛.zip`、`D:\作品集\...AIC国赛（预赛）.zip`、`D:\作品集\...AIC校赛.zip`、`_competition/旧PPT视频备份-*` | 提交快照 | **只读**，不要拿来当最新版 |

## 二、改动类型 → 文档动作

| 改动类型 | 必改 | 视情况改 |
|---|---|---|
| 新功能 / 新接口 / 数据模型 | `SYSTEM_MANUAL`（对应章节 + 6.x API）、`PROJECT_SUMMARY` 顶部要点、`PROJECT_LOG` 新条目、当天 `logs/` | 相关 B 类设计文档；`WORKFLOW_STANDARD` 若新增流程 |
| 性能 / 架构 / 指标 / 实时链路 | `SYSTEM_MANUAL` 5.20–5.22、`PROJECT_SUMMARY`、`PROJECT_LOG`、当天 `logs/` | **技术报告**、**答辩口稿**（有对外数字时必改）；PPT 若已引用旧数字 |
| 页面 / 交互 / 视觉 | `SYSTEM_MANUAL` 7.x 或 5.22、`PROJECT_SUMMARY`、当天 `logs/` | `XIAOJI_PAGE_AGENT_DESIGN`、`message_center_design` |
| 安全 / 部署 / 运维 | `WORKFLOW_STANDARD`、`SYSTEM_MANUAL` 9.x、`PROJECT_LOG`、当天 `logs/` | 运行说明；技术报告安全章节 |
| 只修 bug（行为不变） | `PROJECT_LOG`、当天 `logs/` | 若用户可感知，补 `SYSTEM_MANUAL`；`PROJECT_SUMMARY` 可选 |
| 纯文档/口径修正 | 被改的文档 + `PROJECT_LOG` | 涉及对外口径时同步技术报告/答辩稿 |

## 三、一次改动的标准顺序

1. **写代码 / 改配置**，先跑构建或 `py_compile`。
2. **更新专题设计**（B 类，若改了对应模块）。
3. **更新系统说明书**：找到对应 5.x / 6.x / 7.x 章节，改行为描述；新增 API 加到 6.x。
4. **追加日志**：`PROJECT_LOG.md` 新编号条目 + `logs/YYYY-MM-DD.md`；写清「改了什么、怎么验证、还剩什么」。
5. **更新项目总结**：只有用户可见变化/新指标才在 `PROJECT_SUMMARY.md` 顶部加「更新要点」。
6. **更新更新日志**：用户可见变化在 `CHANGELOG.md` 追加一条；工程细节留在 PROJECT_LOG。
7. **对外材料**：
   - 技术报告：改 `docs/report/content.py` → `cd docs/report && python gen_pdf.py`
   - 比赛包装：`python gen_pdf.py --profile ../../../_competition/profiles/<比赛>.json`
   - 答辩稿：改 `project1/docs/答辩口稿与预测问题.md` → `cd _competition && python build_defense_pdf.py && node test-suite/_print_defense.mjs`
   - 项目白皮书：改 `project1/docs/项目白皮书.md` → `cd project1/docs/whitepaper && python build_html.py && node print_pdf.mjs`
   - **不要手改 PDF**；PDF 只由上面三条链生成
8. **提交件**：省赛目录里的副本只在用户确认后替换；替换前先核对页数/日期/文件名。

## 四、构建链与产物

```bash
# 技术报告（ReportLab，不经过 Word；默认通用版）
cd project1/docs/report
python gen_pdf.py
# → project1/docs/技术报告.pdf

# 需要投某个比赛时：用该比赛的 profile 包装（正文不动）
python gen_pdf.py --profile ../../../_competition/profiles/aic-2026.json
# → 输出路径由 profile 的 output 决定

# 答辩口稿（Markdown → HTML → Chrome headless A4）
cd _competition
python build_defense_pdf.py
node test-suite/_print_defense.mjs
# → project1/docs/答辩口稿与预测问题.pdf

# 多端能力对比（ReportLab）
cd project1/docs/client_matrix
python gen_pdf.py
# → project1/docs/基智多端能力对比.pdf

# 项目白皮书（Markdown → HTML → Chrome headless A4）
cd project1/docs/whitepaper
python build_html.py
node print_pdf.mjs
# → project1/docs/项目白皮书.pdf
```

- 技术报告正文唯一源：`project1/docs/report/content.py`
- 答辩稿唯一源：`project1/docs/答辩口稿与预测问题.md`
- 白皮书唯一源：`project1/docs/项目白皮书.md`
- 2026-12-14 当前产物：技术报告 **53 页**，答辩稿 **22 页**，白皮书 **29 页**
- 报告/答辩里的数字必须能在代码或实测记录里找到；没有实测的毫秒数不要写

## 五、权威版本与命名

- **权威**：`project1/docs/` 下的 Markdown、`project1/docs/report/content.py`、`project1/docs/技术报告.pdf`、`project1/docs/答辩口稿与预测问题.pdf`、`project1/docs/项目白皮书.pdf`
- **快照**：`_docs_backup_20261018/`、`D:\作品集\基智-多智能体学习平台 AIC省赛.zip`、`D:\作品集\基智-多智能体学习平台 AIC国赛（预赛）.zip`、`D:\作品集\基智-多智能体学习平台 AIC校赛.zip`、`_competition/旧PPT视频备份-*`
- 新增设计文档：放 `project1/docs/`，命名 `*_design.md`；不要另起 `*_summary_v2.md` 这类平行版本
- 每日流水：只追加 `logs/YYYY-MM-DD.md`，不要回写旧日期
- 更新要点：统一用 `2026-10-30` 这种绝对日期，不写「今天/最近」

## 六、常见遗漏

- 改了接口但只更新了代码注释，没进 `SYSTEM_MANUAL` 6.x
- 改了性能数字，技术报告/答辩稿还停在旧值
- 只写 `PROJECT_LOG` 没写当天 `logs/`，第二天接不上上下文
- 用户可见变化没写 `CHANGELOG.md`，使用者看不到这次改了什么
- 把 `_docs_backup` 或省赛目录的旧文件当最新版改
- 手改 PDF 导致正文与 `content.py` / Markdown 源不一致
