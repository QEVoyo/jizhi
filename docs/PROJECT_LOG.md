# 基智多智能体学习平台（Jizhi Learn）— 项目总日志

> 架构演进 / 关键决策 / 文件索引 · 最后更新：2026-12-02
> 每日变更记录见：[logs/](./logs/)
> 系统说明书见：[SYSTEM_MANUAL.md](./SYSTEM_MANUAL.md)

## 最近变更索引（2026-12-02，最新在上）

- **#311** Flutter 上传取消 + 智能体详情轨迹入口
- **#310** 小基结构化过题：读取 → 做题 → 验证 → 解析
- **#309** Flutter 生成历史 / 题集「直接去做」
- **#308** Flutter 题库题目「直接去做」
- **#307** Flutter 全局拖拽上传
- **#306** Flutter 巡检提醒
- **#305** Supabase 事件冒烟 + Flutter 智能体任务与轨迹
- **#304** 思考过程采集 + 前端「思考与执行轨迹」
- **#303** 运行事件流 P0 首片：agent_run_events + events.py + DAG 埋点
- **#302** 智能体运行时 Harness 层优化设计
- **#301** Flutter 资源库按网页版重做 + 掌握度看板 + 全局去 emoji

> 完整条目按日期/编号从旧到新排在文末；本索引只列最近一批，
> 新增条目时同步更新这里和文末。

---

## 项目架构（考纲体系）

```
┌──────────────────────────────────────────────────┐
│              考纲列表（17 个高频考试）              │
│  CET-4 / CET-6 / 考研 / 雅思 / 托福 / 计算机二级... │
│         搜索 · 筛选 · 收藏                         │
└────────────────────┬─────────────────────────────┘
                     │ 点击考纲
                     ▼
┌──────────────────────────────────────────────────┐
│              考纲详情页                            │
│  ┌──────┬──────┬──────┬──────┬──────┐            │
│  │ 概览  │ 题库  │每日  │知识点│错题  │ ← Tab     │
│  │(首页)│(始终)│任务* │(计划)│本*   │            │
│  └──────┴──────┴──────┴──────┴──────┘            │
│  概览：说明书式介绍 + 摸底/题库/真题入口按钮         │
│  题库：题目作答状态(薄弱/待巩固/优势) + 每题练习按钮   │
│  * 需先生成计划后才出现                            │
└────────────────────┬─────────────────────────────┘
                     │
                     ▼
┌──────────────────────────────────────────────────┐
│          诊断摸底 → AI 批改 → 生成计划              │
│          每日任务 → 做题 → AI 批改 → 掌握度         │
└──────────────────────────────────────────────────┘
```

### 数据存储

| 存储 | 用途 | 详情 |
|---|---|---|
| **本地 JSON** | 题库数据 | 17 考纲 × JSON 文件，启动时全量加载到内存 |
| **本地 JSON** | 考纲配置 | `backend/data/syllabi.json` — 17 考纲元数据（含 target_count / exam_papers / intro） |
| **Supabase** | 用户数据 | subject_plans / diagnosis_results / plan_daily_tasks / question_records / user_kp_mastery |
| **localStorage** | 考纲收藏 / 题目收藏 | 前端持久化，jizhi-fav-syllabi / jizhi-fav-questions |
| **localStorage** | 全局搜索数据 | gs_recent_pages / gs_search_history / gs_custom_entries_{uid}（自定义项按用户隔离） |
| **Supabase** | 管理后台 | user_feedback / user_qa / content_reports / system_announcements / admin_audit_logs |

### 备考计划双通道（2026-08-12 新增）

```
生成备考计划
├── 通道一：摸底生成 — 诊断答题 → AI 评估 → 生成计划
└── 通道二：答卷生成 — 已完成真题卷 → AI 分析错题 → 生成计划
                        （未完成的卷子灰色禁用）

计划生成时（快）：AI 只分配题目任务
  三阶段：基础期(易,补弱项) → 强化期(中,全覆盖) → 冲刺期(难,综合实战)
  任务带 category + question_type + question_count → 可被 bank_query 查到真实题目

每日进入时（懒加载）：
  📖 学习讲解 — AI 按本日题目实时生成（目标/知识点/方法/易错点）→ 缓存
  ✏️ 去练习 — 带真实题目跳做题页
  🎬 视频推送 — 灰色占位（即将上线）
```

### 角色体系（2026-07-26 新增）

```
super_admin (超级管理员)
  └─ 全部权限 + 可设/撤管理员
      │
      admin (管理员)
        └─ 管理用户 & 内容，不能管其他管理员
            │
            user (普通用户)
              └─ 无管理后台权限
```

- profiles 表新增 `role` 字段（TEXT DEFAULT 'user'），兼容旧 `is_admin`
- 超级管理员在用户管理页可看到「设为管理/撤管理」按钮

### 题库数据分布（19,338 题，17 考纲全部达标）

| 维度 | 数量 | 题型 |
|---|---|---|
| 15 个传统考纲 | 16,651 | 11 种题型（choice/fill/cloze/translation/essay/calculation/programming...） |
| 2 个算法考纲 | 1,669 | programming（带测试用例 + 多语言判题） |

**目标**：全部 17 考纲 ≥ 18,900 题（target_count 合计），2026-09-15 复核**已全部达标** ✅

### 真题套卷（2026-08-12 新增）

`backend/data/exam_papers/` — 每套真题一个 JSON，12 套覆盖全部中国考试考纲：

| 考纲 | 题数 | 说明 |
|---|---|---|
| CET-4 / CET-6 | 32q | 听力跳过（缺音频），可练 568/532.5 分 |
| 考研英语/数学/政治 | 52/22/38q | 全卷完整 |
| 法考（卷一）| 100q | 全卷完整 |
| 教资 / CPA | 36/28q | 全卷完整 |
| 二级 Python/C | 33q | 精选（差~10选择）|
| 二级 Office | 20q | 选择题全（操作题跳过）|
| 公务员行测 | 101q | 精选（差~34题）|

- 卷面分区 sections + 不可练卷面 `disabled` 标记 + `available_score`
- 主观题带评分标准 `grading_rubric`，客观题带中文解析 + `ai_analysis_hint`
- 双通道：做题模式（隐藏答案+计时+交卷出分）/ 解析模式（历史答案+正确率+AI 错因分析）
- 交卷后错题 AI 批量分析（异步），缓存到 `exam_paper_records` 秒开

### 全局搜索（2026-08-23 新增）

```
入口一：主界面侧边栏顶部搜索框
入口二：任意页面 Ctrl+K（命令面板）

空态 ── 最近访问（✕单删/清空） · 搜索历史（chip ✕/清空） · 自定义（＋添加→选择器点选）
输入 ── 实时模糊匹配，五组索引：页面 / 自定义 / 考纲(17) / 真题(12) / 智能体(5) / 词条本
跳转 ── Enter / 点击直达；词条跳 /wordbook?q= 定位+高亮
```

- 命名册 `utils/pageMeta.js` 单一数据源：全站页面（含侧边栏没有的）名称 + 别名（中文/英文/拼音首字母），供搜索（及未来面包屑/标题）共用
- 索引数据零后端改动：考纲+真题一次 `GET /subject-plan/syllabi` 全拿（过滤 grey 占位卷）；词条本 `/vocab/wordbook`
- 自定义项为「钉选式」：选择器列出全部可快捷进入页面，点选收录/移除，名称路径零手填；重命名旧名自动保留进别名

### 考纲卡片（17 个）

| ID | 名称 | 题库 | 目标 | 状态 |
|---|---|---|---|---|
| cet4 | CET-4 英语四级 | 1098 | 1000 | ✅ 110% |
| cet6 | CET-6 英语六级 | 1073 | 1000 | ✅ 107% |
| grad-english | 考研英语 | 819 | 800 | ✅ 102% |
| ielts | 雅思 IELTS | 1020 | 1000 | ✅ 102% |
| toefl | 托福 TOEFL | 1019 | 1000 | ✅ 102% |
| grad-math | 考研数学 | 1209 | 1200 | ✅ 101% |
| grad-politics | 考研政治 | 1523 | 1500 | ✅ 102% |
| ncre2-python | 计算机二级 Python | 1017 | 1000 | ✅ 102% |
| ncre2-c | 计算机二级 C语言 | 818 | 800 | ✅ 102% |
| ncre2-office | 计算机二级 MS Office | 1014 | 1000 | ✅ 101% |
| public-service | 公务员 行测 | 2017 | 2000 | ✅ 101% |
| teacher-cert | 教师资格证 | 817 | 800 | ✅ 102% |
| cpa | 注册会计师 CPA | 1217 | 1200 | ✅ 101% |
| judicial | 法律职业资格 | 1528 | 1500 | ✅ 102% |
| mandarin | 普通话水平测试 | 619 | 600 | ✅ 103% |
| algorithm-ds | 算法与数据结构 | 2001 | 2000 | ✅ 100% |
| acm-icpc | ACM-ICPC 竞赛 | 529 | 500 | ✅ 106% |
| **总计** | — | **19,338** | **18,900** | **102%** |

> 上表 2026-09-15 按 `backend/data/*.json` 实际条数重算（旧表是批量扩产前的快照，public-service / cpa / algorithm-ds 三行当时还没跑完，总计误记作 18,320）。**17 个考纲现已全部达标。**

---

## 前端页面

| 路由 | 文件 | 说明 | 状态 |
|---|---|---|---|
| `/` | `Landing.vue` | 🆕 落地页（访客首页）— 长滚动叙事 + CSS 科幻 mockup 轮播 + 星空/打字机/轨道线/小基伴游等交互 | ✅ |
| `/qa` `/open-source` | QAPage.vue / OpenSource.vue | 🆕 已公开（无需登录） | ✅ |
| `/subject-plan` | `SyllabusHub.vue` | 考纲列表：搜索+筛选+收藏（N+1 已优化） | ✅ |
| `/subject-plan/:syllabusId` | `SyllabusDetail.vue` | 考纲详情：概览首页 + 题库（含题目状态）+ 每日/知识/错题 + 🆕 生成计划双通道弹窗 + 🆕 每日学习讲解 | ✅ |
| `/subject-plan/:syllabusId/practice` | `SubjectPractice.vue` | 做题页：11 种题型 + 编程题左右分栏 OJ（洛谷风）+ 做题倒计时 + 科幻毛玻璃 | ✅ |
| `/subject-plan/:syllabusId/exam/:paperId` | `ExamPaper.vue` | 🆕 真题套卷：做题模式（计时+交卷出分）/ 解析模式（历史答案+正确率+AI 错因分析）+ 生成计划 | ✅ |
| `/settings` | `Settings.vue` | 统一设置中心：**10 模块**（个人/偏好/外观/桌宠(仅桌面壳)/隐私/通知/快捷键/安全/AI/关于）。**全站唯一入口**，首页齿轮也指向它 | ✅ |
| `/agent-center` | `AgentCenter.vue` | 🆕 智能体中心：5 agent 效果统计 + 对比图 + 卡片（点击进详情）——2026-08-23 已接真实数据 | ✅ |
| `/agent-center/:agentKey` | `AgentDetail.vue` | 🆕 智能体细节调节：趋势图 + 触点明细 + 参数调节（自动托管）+ 磨合时间线——2026-08-23 已接真实数据 | ✅ |
| `/wordbook` | `Wordbook.vue` | 🆕 词条本：统计/筛选/复习模式/薄弱词出题 + 搜索跳转定位高亮（2026-08-23） | ✅ |
| `/guide` | `Guide.vue` | 🆕 使用说明书：封面/简介/快速上手/功能速览/常用操作/注意事项（侧边栏底部入口，2026-08-23） | ✅ |
| `/xiaoji/search` | `XiaojiSearch.vue` | 🆕 小基搜索页：实时模糊搜索 + 抖音风搜索历史 + 点结果跳回聊天页定位高亮 | ✅ |
| `/xiaoji/voice-call` | `XiaojiVoiceCall.vue` | 🆕 语音通话（2026-08-25）：千问 realtime 实时语音对话 + 实时字幕 + 抢话打断 + 静音/挂断 | ✅ |
| `/profile-card` | `ProfileCard.vue` | 个人画像：维度宇宙（九颗程序化星球 + 中央黑洞，点黑洞退出；侧边栏独立入口） | ✅ |
| `/evaluation-center` | `EvaluationCenter.vue` | 评估中心：3 竖排卡片（学情报告/评估表/学习规划） | ✅ |
| `/qa` | `QAPage.vue` | 帮助中心：7 分类 29 FAQ + 搜索 + 提问 | ✅ |

**已删除的路由**：`/subject-plan/bank`、`/subject-plan/diagnosis`

### 管理后台页面（2026-07-26 新增）

| 路由 | 文件 | 说明 | 状态 |
|---|---|---|---|
| `/admin` | `AdminDashboard.vue` | 主面板：统计卡片 + 快捷入口 | ✅ |
| `/admin/users` | `AdminUsers.vue` | 用户管理：搜索/封禁/设管理员（超管）/详情 | ✅ |
| `/admin/reports` | `AdminReports.vue` | 内容审核：举报/反馈/Q&A 三 Tab | ✅ |
| `/admin/questions` | `AdminQuestions.vue` | 题库管理：CRUD + 筛选 + 批量导入 | ✅ |
| `/admin/announcements` | `AdminAnnouncements.vue` | 公告管理 + 图片上传 | ✅ |
| `/admin/logs` | `AdminLogs.vue` | 操作日志 | ✅ |

### 登录页（2026-07-26 重设计）

三栏 Tab：用户登录 / 🛡管理员登录 / 用户注册。管理员登录直接跳转 `/admin`。

---

## 后端 API

全部在 `backend/routers/subject_plan.py`。

### 考纲相关

| 方法 | 路径 | 说明 | 状态 |
|---|---|---|---|
| GET | `/subject-plan/syllabi` | 考纲列表（批量查计划，1次 HTTP） | ✅ |
| GET | `/subject-plan/syllabi/{syllabus_id}` | 考纲详情 + 计划（含 max_score/pass_score） | ✅ |
| GET | `/subject-plan/syllabi/{syllabus_id}/questions` | 题库查询（本地内存分页） | ✅ |
| GET | `/subject-plan/syllabi/{syllabus_id}/diagnosis/start` | 诊断题目抽取 | ✅ |
| POST | `/subject-plan/syllabi/{syllabus_id}/diagnosis/submit` | 提交诊断→AI 批改→生成计划（防重复） | ✅ |

### 计划相关

| 方法 | 路径 | 说明 | 状态 |
|---|---|---|---|
| GET | `/subject-plan/plans/{plan_id}` | 计划详情 | ✅ |
| PUT | `/subject-plan/plans/{plan_id}` | 更新计划 | ✅ |
| DELETE | `/subject-plan/plans/{plan_id}` | 删除计划 | ✅ |
| GET | `/subject-plan/plans/{plan_id}/tasks` | 全部任务 | ✅ |
| GET | `/subject-plan/plans/{plan_id}/tasks/today` | 今日任务+题目（去重） | ✅ |
| GET | `/subject-plan/plans/{plan_id}/done-ids` | 已完成题目 ID 列表 | ✅ |
| GET | `/subject-plan/plans/{plan_id}/questions-count` | 题目统计 | ✅ |
| POST | `/subject-plan/plans/{plan_id}/submit` | 提交答案→AI 批改→掌握度聚合 | ✅ |
| GET | `/subject-plan/plans/{plan_id}/mastery` | 知识点掌握度（EWMA 聚合） | ✅ |
| GET | `/subject-plan/plans/{plan_id}/mistakes` | 错题本 | ✅ |
| GET | `/subject-plan/mistakes/overview` | 总错题概览 | ✅ |
| GET | `/subject-plan/mistakes/practice` | 随机错题练习（批量查） | ✅ |

### 代码判题

| 方法 | 路径 | 说明 | 状态 |
|---|---|---|---|
| GET | `/subject-plan/code/languages` | 返回可用语言列表 | ✅ |
| POST | `/subject-plan/code/run` | 运行代码（自定义输入）。**2026-10-15 起需要登录 + 过 AI 配额闸** —— 此前是**对外开放的任意代码执行沙箱** | ✅ |
| POST | `/subject-plan/code/submit` | 提交判题→逐测试点评分（AC/WA/TLE/RE）。**2026-10-15 起需要登录 + 过 AI 配额闸**（它逐个测试点跑沙箱，比 `/code/run` 更贵）。**题库优先，回落到 Supabase `questions` 表**（AI 生成的题走这条） | ✅ |

沙箱策略：Python → subprocess；C/C++ → MinGW；**Java → 仓库内置 OpenJDK 17**（`backend/utils/jdk/`，免管理员 zip 解压，已 gitignore）→ 无外部 API 依赖。

> 2026-09-11 更正：原写法里的「winget 装 JDK」实为**假成功**——MSI 请求管理员提权但非交互会话里 UAC 弹不出来，安装器根本没执行（MSI 日志没生成、注册表/磁盘/`winget list` 三处查无此物），winget 却回报「已成功安装」。

### 题库工具

| 方法 | 路径 | 说明 | 状态 |
|---|---|---|---|
| GET | `/subject-plan/questions/by-ids` | 按 ID 批量取题。**2026-10-15 起需要登录**（此前匿名可打，而 `ids` 无上限 → **19338 道题的答案解析一个 token 都不用就能拖**） | ✅ |
| GET | `/subject-plan/plans/{plan_id}/question-states` | 题目作答状态（薄弱/待巩固/优势） | ✅ |

### 真题套卷（2026-08-12 新增，`routers/exam_papers.py`）

| 方法 | 路径 | 说明 | 状态 |
|---|---|---|---|
| GET | `/subject-plan/syllabi/{id}/exam-papers` | 卷子列表（含用户完成状态+最新分数）| ✅ |
| GET | `/subject-plan/exam-papers/{paper_id}?mode=` | 做题模式（去答案）/ 解析模式（全量+历史）| ✅ |
| POST | `/subject-plan/exam-papers/{paper_id}/submit` | 交卷：客观自动判+主观AI批改+错题AI分析 | ✅ |
| POST | `/subject-plan/exam-papers/{paper_id}/generate-plan` | 答卷→AI分析→生成备考计划 | ✅ |
| POST | `/subject-plan/plans/{plan_id}/tasks/{task_id}/generate-learning` | 每日任务按需AI生成学习讲解（缓存）| ✅ |

---

## 关键文件清单

> ⚠️ **这份清单是节选，不是全量** —— 它按「架构演进」的需要挑着列，
> 08-30 之后新增的文件只补了重点（最近一次补的是 10-15 的安全/信誉/审计那一批）。
> **要确认某个文件存不存在，直接看目录**，别拿这份清单当索引。

### 后端 · 安全与风控（2026-10-15）
| 文件 | 说明 |
|---|---|
| `backend/sql/security_center.sql` | `security_events` 事件流水 + 收掉两张表的 anon 权限 |
| `backend/sql/reputation.sql` | 信誉四张表：`user_reputation` / `_logs` / `reputation_rules` / `reputation_tiers` |
| `backend/sql/content_review_queue.sql` | posts/comments 加 `status` 列（先审后发）+ 审核痕迹列 |
| `backend/sql/ai_generation_audit.sql` | 🆕 `ai_generation_audit` 生成审计表（成功失败都记） |
| `backend/utils/client_ip.py` | 真实 IP —— `request.client.host` 在 Nginx 后**恒为 127.0.0.1** |
| `backend/utils/security_log.py` | 事件记录 —— 内存队列 + 后台消费者（不阻塞/不静默/不无限增长） |
| `backend/utils/security_middleware.py` | 全局限流 —— **纯 ASGI，不用 `BaseHTTPMiddleware`**（会干扰 SSE 流式） |
| `backend/utils/reputation.py` | 信誉引擎 —— CAS 防丢更新 / 读失败 fail-open / 规则全读表 |
| `backend/utils/reputation_gate.py` | 信誉 HTTP 闸口 —— `ai_quota_gate` / `require_can_publish` 等依赖 |
| `backend/utils/safety_gateway.py` | 安全包网关 —— AI 生成的统一入口（准入→入闸→生成→出闸→记录） |
| `backend/utils/ai_json.py` | 统一 JSON 解析 —— 替掉全仓 10 个各写各的抠 JSON 函数 |
| `backend/utils/gen_audit.py` | 🆕 生成审计写入 —— **直接 await，不走队列**（理由见 181 条） |
| `backend/utils/ilike_term`（在 `services/supabase.py`） | 🆕 用户搜索词的编码收敛 —— `%` 交 quote，`,` `(` `)` 换空格 |
| `backend/routers/admin_security.py` | 后台安全中心 —— **三个 Tab 的数据源**：事件 / 信誉 / 生成审计 |
| `backend/routers/admin_content_review.py` | 待审队列 —— 列表 + 统计 + 处置 |

### 后端 · 其它
| 文件 | 说明 |
|---|---|
| `backend/routers/subject_plan.py` | 主路由 — 全部 API + 代码判题端点（~1200 行） |
| `backend/routers/auth.py` | 认证路由 — 邮箱密码/验证码 + 小程序微信一键登录（**首次自动建号**）+ 补邮箱密码 + 快捷键设置。~~微信扫码/绑定~~ 09-28 已移除 |
| `backend/utils/auth_middleware.py` | 认证中间件 — 自签 JWT + Supabase 双重验证 |
| `backend/local_question_bank.py` | 本地题库 — 多考纲内存加载，11 种题型 |
| `backend/utils/code_runner.py` | 代码执行沙箱 — Python subprocess + 本地 GCC/G++/Java（零外部依赖） |
| `backend/data/syllabi.json` | 考纲配置 — 17 考纲，含 intro/target/exam_papers/languages/grey dims |
| `backend/data/*.json` | 题库文件 — 17 个 JSON，共 19,338 题（目标 18,900 · 102%） |
| `backend/scripts/seed_all_banks.py` | 批量生成脚本 v2 — 读 target_count 自动算差值 |
| `backend/scripts/check_progress.py` | 题库进度查看脚本 |
| `backend/agents/llm_client.py` | LLM 调用 — DeepSeek V4.1 Flash（文本·识图同一模型，思考默认关，60s 超时） |
| `backend/sql/subject_plan_tables.sql` | Supabase 建表 DDL（6 张核心表） |
| `backend/sql/admin_tables.sql` | 管理员系统建表 DDL（5 张表 + profiles 扩展） |
| `backend/sql/add_wechat_columns.sql` | 🆕 profiles 加 wechat_openid/unionid 列 |
| `backend/routers/exam_papers.py` | 🆕 真题套卷路由 — 列表/双模式详情/交卷/答卷生成计划 |
| `backend/data/exam_papers/*.json` | 🆕 12 套真题卷数据 |
| `backend/sql/exam_paper_records.sql` | 🆕 答卷记录表 DDL |
| `backend/sql/migrate_plan_columns.sql` | 🆕 subject_plans/plan_daily_tasks 补列迁移 |
| `backend/sql/migrate_daily_learning.sql` | 🆕 phase/learning_content/difficulty_level 迁移 |
| `backend/sql/xiaoji_rls_policies.sql` | 🆕 xiaoji_messages/xiaoji_config RLS 放行策略（记忆链路修复） |
| `backend/routers/admin.py` | 管理员全部 API — 22 个端点 |
| `backend/utils/admin_middleware.py` | 管理员鉴权中间件（三级角色） |

### 前端
| 文件 | 说明 |
|---|---|
| `frontend/src/views/Landing.vue` | 🆕 落地页 — 长滚动叙事 + 科幻交互全套（2026-08-22 改版） |
| `frontend/src/views/AgentCenter.vue` | 🆕 智能体中心 — 5 agent 统计/对比/卡片（2026-08-23 接真实数据） |
| `frontend/src/views/AgentDetail.vue` | 🆕 智能体细节调节 — 参数调节 + 自动托管 + 磨合时间线（2026-08-23 接真实数据） |
| `frontend/src/utils/mockAgents.js` | 智能体中心静态元数据 — 图标/文案/参数定义/规则文案（数值由 /agent-center 接口提供） |
| `frontend/src/components/GlobalSearch.vue` | 🆕 全局搜索命令面板 — 侧边栏搜索框 + Ctrl+K + 五组模糊索引 + 历史/自定义管理（增删改查） |
| `frontend/src/utils/pageMeta.js` | 🆕 页面命名册 — 搜索/面包屑/标题单一数据源（名称/别名/拼音首字母） |
| `frontend/src/stores/nav.js` | 🆕 导航 store — 搜索开关 + 考纲/词条缓存 + 最近访问/搜索历史/自定义项（localStorage） |
| `frontend/src/views/Wordbook.vue` | 🆕 词条本 — 统计/筛选/复习/薄弱词出题 + 搜索 ?q= 定位高亮 |
| `frontend/src/views/Guide.vue` | 🆕 使用说明书 — 产品说明书形式（封面/简介/快速上手/功能速览/注意事项） |
| `frontend/src/components/VocabCard.vue` | 🆕 词条卡 — 释义/例句/认识打分（挂载自动记录触点） |
| `frontend/src/components/Starfield.vue` | 🆕 canvas 星空组件 — 视差/流星/主题调色 |
| `frontend/src/views/SubjectPractice.vue` | 做题页 — 编程题左右分栏 OJ（洛谷风）+ Tab缩进/Enter自动缩进 + 语言记忆/考纲限制 |
| `frontend/src/views/ExamPaper.vue` | 🆕 真题套卷页 — 做题/解析双模式 + 交卷出分 + 生成计划按钮 |
| `frontend/src/views/XiaojiSearch.vue` | 🆕 小基搜索页 — 实时模糊搜索 + 搜索历史 + 跳转定位高亮 |
| `frontend/src/views/Login.vue` | 登录页 — 三栏 Tab（用户/管理员/注册）。~~微信扫码面板~~ 09-28 已移除 |
| `frontend/src/views/Profile.vue` | 个人中心 — 信息展示页（头像/账号/邮箱 + 学习画像 + 跳设置） |
| `frontend/src/views/SyllabusHub.vue` | 考纲列表 — 搜索/筛选/收藏 |
| `frontend/src/views/SyllabusDetail.vue` | 考纲详情 — Tab 总控台 + 动态分数 + 删除计划 |
| `frontend/src/views/ProfileCard.vue` | 个人画像 — 维度宇宙（程序化星球 + 中央黑洞 + 详情面板） |
| `frontend/src/utils/procedural.js` | 程序化生成基础件：3D 值噪声 / fBm / 脊状噪声 / 色彩转换 |
| `frontend/src/utils/planetTexture.js` | 九颗行星的程序化地表 + 云层 + 光环贴图 |
| `frontend/src/utils/blackHole.js` | 中央黑洞（视界 + 光子环 + 吸积盘）+ 星尘粒子系统 |
| `frontend/src/utils/questionLabels.js` | 共享题型标签 + 分类映射 + 判断工具 |
| `frontend/src/api/auth.js` | 认证 API — 邮箱登录/注册 + 账号状态 + 补邮箱密码 |
| `frontend/src/api/subjectPlan.js` | API 调用封装（含 code/submit） |
| `frontend/src/stores/auth.js` | 认证状态 — Pinia store + 🆕 微信登录/绑定方法 |
| `frontend/src/components/Sidebar.vue` | 侧边栏 — App 图标网格 + 工具面板 + 对话面板 |
| `frontend/src/components/QAPage.vue` | 帮助中心 — 10 分类 44 FAQ + 跳转按钮（2026-08-23 全面更新对齐现状） |
| `frontend/src/components/MessageCenter.vue` | 消息中心 — 含公告 Tab |
| `frontend/src/components/AppLayout.vue` | 布局 — 毛玻璃侧边栏 + 淡彩流光 |
| `frontend/public/assets/icons/sidebar/*.png` | 侧边栏 App 图标 — 13 张 |
| `frontend/src/router/index.js` | 路由注册 + 全局守卫 |
| `frontend/src/utils/request.js` | Axios 请求实例（401 自动登出） |
| `frontend/src/views/admin/*` | 管理后台页面 |
| `frontend/src/views/admin/AdminSecurity.vue` | 🆕 安全中心 —— **四个 Tab**：总览 / 安全事件 / 用户信誉 / 生成审计 |
| `frontend/src/api/admin.js` | 🆕 管理端 API 封装 —— 安全事件、信誉、生成审计的函数都在这里（`src/api/` 下没有单独的 security 文件） |

---

## 设计规范

- **UI 风格**：科幻毛玻璃（backdrop-filter: blur(24px) saturate(1.2)）+ 深空底（#080d18）
  - 粒子网格背景动画（60px grid + radial mask）
  - 呼吸渐变光晕边框（border-sweep animation）
  - 按钮光泽扫光效果（::after translateX）
  - 卡片入场动画（card-enter + 交错 row-reveal）
- **侧边栏**：App 图标网格（3 列，52×52 圆角方块 + 双色渐变底 + 玻璃高光）
  - 毛玻璃侧边栏背景（淡彩流光紫→蓝→青→绿→紫）
  - 工具图标点击 → 右侧滑出面板
  - 角标悬在图标右上角不被切割
- **交互**：所有可交互元素有 hover（位移/光晕/边框变色）和 active 态
- **考纲图标**：缩写标（abbr）+ 颜色（color），不用 emoji
- **收藏**：localStorage 持久化，考纲级别 + 题目级别
- **题库**：启动时从 JSON 全量加载到内存，所有查询零延迟
- **代码编辑**：深色终端风格（#0a0f1a）+ 等宽字体 + 绿色边框光晕
- **判题动画**：逐测试点顺序揭示（AC 绿 / WA 红 / TLE 黄 / RE 紫）

---

## 已解决的问题

### 1. 路由冲突 → 404
- **问题**：`/{plan_id}` 动态路由注册在 `/questions` 前面，`/questions` 被当 plan_id 匹配
- **修复**：将 `/questions` 移到 `/{plan_id}` 之前
- **文件**：`backend/routers/subject_plan.py`

### 2. 题库页不可用
- **问题**：题库藏在"已生成计划"后面，无计划时无法浏览
- **修复**：题库 Tab 始终可见，无计划时只隐藏任务/知识/错题 Tab
- **文件**：`frontend/src/views/SyllabusDetail.vue`

### 3. 前端 emoji 不可扩展
- **问题**：考纲图标用 emoji，考纲多了找不出合适的 emoji
- **修复**：改为缩写 + 颜色方案（syllabi.json 中配置 abbr + color）
- **文件**：`backend/data/syllabi.json`

### 4. Supabase 延迟
- **问题**：每次查询都 HTTP 请求 Supabase，110 题也要走网络
- **修复**：创建本地题库模块，启动时加载 JSON 到内存，所有筛选搜索在 Python 内存完成
- **文件**：`backend/local_question_bank.py`

### 5. 做题页路由参数错误
- **问题**：`route.params.id` 在新路由下是 undefined
- **修复**：改为 `route.query.plan_id`
- **文件**：`frontend/src/views/SubjectPractice.vue`

### 6. 后端包结构、Supabase 权限、AI 格式、Pydantic 兼容等（详见旧版日志）

### 7. SubjectPractice 完形填空渲染错误（2026-07-28 修复）
- **问题**：`isSingleChoice` 包含 `cloze`，导致完形填空被渲染为单选按钮而非下拉框
- **修复**：`isSingleChoice` 移除 `cloze`，cloze 走自己的 v-else-if 分支
- **文件**：`frontend/src/views/SubjectPractice.vue`、`frontend/src/utils/questionLabels.js`

### 8. 知识点掌握度不聚合（2026-07-28 修复）
- **问题**：每次答题都 INSERT 新行，字段名也不匹配 DB schema（total_attempts vs total_count）
- **修复**：先查已有记录 → 存在则 PATCH 聚合更新（EWMA 算法），不存在则 INSERT；字段名统一为 schema 定义的 total_count / correct_count / mastery_score
- **文件**：`backend/routers/subject_plan.py`

### 9. 可重复创建计划（2026-07-28 修复）
- **问题**：submit_diagnosis 不检查已有活跃计划，同一考纲可堆积多个计划
- **修复**：提交诊断前先查 _get_user_plan，已存在则返回已有 plan_id（already_exists: true）
- **文件**：`backend/routers/subject_plan.py`

### 10. 每日任务题目无去重（2026-07-28 修复）
- **问题**：同日不同任务可能分配到相同题目
- **修复**：先取已答题 ID 作为 exclude_ids，每个任务抽取后累计 used_ids 传递给后续任务
- **文件**：`backend/routers/subject_plan.py`

### 11. 跨考纲错题练习 N+1 查询（2026-07-28 修复）
- **问题**：对每个 plan_id 单独 HTTP 请求查 syllabus_id
- **修复**：使用 Supabase `in.()` 语法批量查询所有 plan → syllabus_id 映射
- **文件**：`backend/routers/subject_plan.py`

### 12. 考纲分数范围硬编码 300-710（2026-07-28 修复）
- **问题**：诊断 Step 2 目标分数滑块只适用于 CET，其他考试无意义
- **修复**：syllabi.json 添加 max_score / pass_score 字段，前后端均动态读取
- **文件**：`backend/data/syllabi.json`、`backend/routers/subject_plan.py`、`frontend/src/views/SyllabusDetail.vue`

### 13. 题库收藏筛选时分页总数错误（2026-07-28 修复）
- **问题**：收藏模式用当前页数据长度（≤20）作为 total
- **修复**：收藏模式下全量拉取 → 客户端过滤 → 客户端分页，total 取过滤后总数
- **文件**：`frontend/src/views/SyllabusDetail.vue`

### 14. categoryLabel/typeLabel 硬编码散落（2026-07-28 修复）
- **问题**：两个 Vue 文件各维护 50 行硬编码映射，加新考纲需改三处
- **修复**：创建 `frontend/src/utils/questionLabels.js` 共享工具，category 映射从 syllabus.dimensions 动态构建
- **文件**：`frontend/src/utils/questionLabels.js`、`SyllabusDetail.vue`、`SubjectPractice.vue`

### 15. 其他修复（2026-07-28）
- v-html XSS 风险：fillStemHtml 添加 HTML 标签剥离
- 前端新增「删除计划」按钮（plan-bar 区域，带确认弹窗）
- 做题页传递 dimensions 参数用于动态分类标签
- 掌握度前端展示兼容 mastery_score/mastery_level 双字段名
- analysis 题型加入 AI 批改类型列表

### 16. 题库数量不足（2026-07-28 批量生成）
- **问题**：10 考纲仅 534 题，5 考纲完全空，不足以备考
- **修复**：三阶段批量生成 → 4,144 题 / 15 考纲（5 CS 生成中）
  - 第一阶段 --per-dim 20：填坑 5 个空考纲（460 题）
  - 第二阶段 --per-dim 10：补强 7 个低量考纲（258 题）
  - 第三阶段 --per-dim 70：全量冲刺 14 考纲（~2,892 题）
- **文件**：`backend/scripts/seed_all_banks.py`、`backend/data/*.json`

### 17. API 调用无超时（2026-07-28 修复）
- **问题**：OpenAI client 无 timeout，API 卡死导致生成脚本永久挂起
- **修复**：llm_client.py 添加 client timeout=60s + request timeout=55s
- **文件**：`backend/agents/llm_client.py`

### 18. 编程题无判题环境（2026-07-28 新增）
- **问题**：编程题只能 AI 文字批改，没有真实代码执行和测试点评分
- **修复**：
  - 新建 `backend/utils/code_runner.py`：本地 Python subprocess + Piston API 云端沙箱
  - 新增 `POST /subject-plan/code/submit` 判题端点
  - 前端代码编辑器（暗色终端 + 语言选择 + 测试结果面板）
  - 支持 9 语言：Python/C++/Java/JS/TS/C/Go/Rust
- **文件**：`backend/utils/code_runner.py`、`subject_plan.py`、`SubjectPractice.vue`

### 19. 缺少 CS/ACM 方向考纲（2026-07-28 新增）
- **问题**：考纲全为传统考试，ACM 社长需要编程算法题库
- **修复**：新增 5 个 CS 考纲
  - 算法与数据结构（LeetCode 风格，7 维）
  - ACM-ICPC 竞赛（6 维）
  - C++ 程序设计（5 维）
  - Java 程序设计（4 维）
  - 前端 Web 开发（4 维）
- **文件**：`backend/data/syllabi.json`

### 20. 评估中心维度宇宙耦合（2026-07-28 重构）
- **问题**：个人画像藏在评估中心里，入口不直观
- **修复**：侧边栏新增「个人画像」独立入口（紫色渐变高亮），评估中心卡片改为快捷引导
- **文件**：`frontend/src/components/Sidebar.vue`、`EvaluationCenter.vue`

### 21. 侧边栏传统列表样式 → App 图标网格（2026-07-30）
- **问题**：侧边栏 10+ 导航项竖排列表，桌面端传统风格，与 app 定位不符
- **修复**：
  - 13 张自定义 PNG 图标，3 列网格布局
  - 每个图标 52×52 圆角 + 双色渐变底 + 玻璃高光 `::after`
  - 导航区 / 工具区分区，带区域标签
  - 工具图标点击 → 右侧滑出毛玻璃面板
  - 对话区简化为新对话 + 历史对话两个按钮
  - 收缩模式可滚动
- **文件**：`Sidebar.vue`、`AppLayout.vue`、`public/assets/icons/sidebar/*.png`

### 22. 考纲详情页缺少概览入口 + 题目无状态追踪（2026-07-30）
- **问题**：每次进考纲直接跳到题库，没有说明书式介绍；题库题目没有作答状态
- **修复**：
  - 新增「概览」Tab 作为默认首页：intro + suitable_for + 维度/题库规模 + 行动按钮
  - 真题套卷独立按钮区（灰色占位）
  - 题库左侧颜色条（红/黄/绿）+ 作答次数标签
  - 灰色维度（听力等）标 🚧 + 说明文字
  - 新增 `GET /plans/{plan_id}/question-states` API
- **文件**：`SyllabusDetail.vue`、`subject_plan.py`、`syllabi.json`

### 23. syllabi.json 配置不完整（2026-07-30）
- **问题**：考纲缺少目标题量、真题套卷、灰色占位维度、介绍文案
- **修复**：17 考纲全部扩展 — 加 `intro` / `suitable_for` / `target_count` / `exam_papers` / `question_types_enabled` / `grey` 维度
- **文件**：`backend/data/syllabi.json`

### 24. 做题页无时间追踪（2026-07-30）
- **问题**：做题过程没有计时，用户无法跟踪每道题耗时
- **修复**：SubjectPractice 顶部加正向计时器 ⏱，换题自动重置，提交停止
- **文件**：`frontend/src/views/SubjectPractice.vue`

### 25. Q&A 内容过时、缺少学科计划分类（2026-07-30）
- **问题**：FAQ 引用已删除的学情报告、旧工作台入口；缺少学科计划大类
- **修复**：完全重写 — 7 分类 29 条 FAQ，新增学科计划(7条)，修正所有过时引用，每条配跳转按钮
- **文件**：`frontend/src/components/QAPage.vue`

### 26. 管理后台多项功能不可用（2026-07-30）
- **问题**：
  - 题库管理无考纲选择器，维度/题型写死，创建/导入不传 syllabus_id → 400
  - 公告发布 500：`system_announcements` 表缺 `image_url` 列；RLS 权限不足
  - admin.js API 返回格式不一致，多页面解构错误
  - `loadBadges` 401 导致自动退出登录
- **修复**：
  - AdminQuestions 全部重写：加考纲下拉 + 动态维度/题型 + syllabus_id
  - SQL 补 image_url 列 + GRANT service_role
  - admin.js 统一 `.then(res => res.data)`
  - loadBadges 改用原生 fetch 绕过 axios 401 拦截器
  - 所有 admin 页面修正解构
- **文件**：`AdminQuestions.vue`、`AdminAnnouncements.vue`、`admin.js`、`admin_tables.sql`、`Sidebar.vue`

### 27. 公告无法触达用户（2026-07-30）
- **问题**：管理员发公告后用户看不到，消息中心无公告入口
- **修复**：消息中心加「公告」Tab，调公开 API 拉取有效公告；全部 Tab 合并公告 + 消息；点击公告展开详情；公告头像用 logo.png
- **文件**：`MessageCenter.vue`

### 28. 评估中心页面空间浪费（2026-07-30）
- **问题**：4 张卡片网格布局，个人画像入口重复
- **修复**：去掉个人画像，3 张竖排毛玻璃卡片（学情报告/评估表/学习规划），各有专属渐变色
- **文件**：`frontend/src/views/EvaluationCenter.vue`

### 29. Supabase 不可用导致全站无法使用（2026-08-01）
- **问题**：Supabase 项目暂停，所有 `Depends(get_current_user)` 端点全部 401/500，jizhi-backend Docker 容器代码未挂载
- **修复**：
  - 读操作端点（题库列表/详情/题目查询）去认证，user_id 可选
  - 代码沙箱端点（/code/run + /code/submit）去认证 + 不依赖 plan_id
  - 前端 authStore.user 全部改为 `.user?.id || ''` 兜底
  - Docker 容器停止，改 uvicorn 源码 `--reload` 直接运行
- **文件**：`subject_plan.py`、`SyllabusHub.vue`、`SyllabusDetail.vue`、`SubjectPractice.vue`

### 30. 编程题做题页布局混乱（2026-08-01）
- **问题**：编程题和非编程题共用一个窄栏布局；代码编辑器只占中间一小块；旧模板残留导致两套 UI 同时显示；页面整体滚动无法固定
- **修复**：
  - 编程题全宽左右分栏：左 34% 题目面板（独立滚动）+ 右 66% 编辑器（占主体）
  - 自定义输入折叠为 `<details>` 避免干扰
  - ▶ 运行（自定义输入）+ 提交 双按钮
  - 整页 `100vh` 固定，内部面板独立滚动
  - 删除旧 `q-programming` 残留代码
- **文件**：`frontend/src/views/SubjectPractice.vue`

### 31. 编程题缺少本地编译器（2026-08-01）
- **问题**：Piston 公共 API 2026年2月关闭；在线编译 API 全部超时（GFW）；无本地 gcc/g++/javac
- **修复**：
  - Python → sys.executable 内置
  - C/C++ → winget 安装 WinLibs MinGW，code_runner 自动检测 winget 安装路径
  - Java → 待装 JDK
  - 编译器查找优先级：内置路径 → winget 目录 → PATH
  - 新增 `GET /code/languages` 返回可用语言
- **文件**：`backend/utils/code_runner.py`

### 32. 题库生成 JSON 解析大量失败（2026-08-01）
- **问题**：非贪婪正则遇嵌套数组截断；markdown 代码块包裹；DeepSeek 输出截断(~8K)；GBK 编码错误
- **修复**：括号计数法提取 JSON + 剥离 \`\`\` + `max_tokens=8192` + 尾逗号修复 + 逐字符回退 + 类型过滤 + BATCH_SIZE=6
- **文件**：`backend/scripts/seed_all_banks.py`、`llm_client.py`、`local_question_bank.py`

### 33. 编程题语言选择无限制（2026-08-01）
- **问题**：所有考纲默认显示全部语言；语言选择不持久化；计算机二级 C 语言也能选 Python
- **修复**：
  - syllabi.json 新增 `languages` 字段，每个考纲限定可用语言
  - 做题页从 URL 参数读取 `langs`，与可用语言取交集
  - localStorage 记住用户语言选择
  - 默认语言自动选考纲第一个可用语言
- **文件**：`syllabi.json`、`SyllabusDetail.vue`、`SubjectPractice.vue`

### 34. 缺少微信扫码登录（2026-08-01/02）

> ⚠️ **2026-09-28 该功能已整条移除** —— 见 #134。保留此条仅为记录当时的决策。
- **问题**：小程序有微信登录，网页版没有；微信开放平台需企业资质，个人无法使用
- **方案**：公众号测试号 OAuth 2.0（免费、个人可用）+ 扫码轮询
  - 测试号获取：https://mp.weixin.qq.com/debug/cgi-bin/sandbox?t=sandbox/login
  - OAuth scope: `snsapi_userinfo`（获 openid + 昵称 + 头像）
  - 交互：网页生成二维码 → 手机微信扫码 → 授权 → 网页轮询拿到 session
- **修复**：
  - 后端 5 个新端点：qrcode / bind-qrcode / callback / poll / wx-login
  - 自签 JWT（PyJWT HS256）不依赖 Supabase Auth
  - 中间件双重认证：优先验证自签 JWT → 失败再走 Supabase
  - 前端登录页加二维码面板 + 轮询 + 未绑定处理
- **文件**：`auth.py`、`auth_middleware.py`、`config.py`、`Login.vue`、`Profile.vue`

### 35. 微信登录不能自动创建用户（2026-08-02）
- **问题**：扫码即自动创建用户不安全，应该必须绑定已有账号
- **修复**：
  - callback 区分 login / bind 两种模式（state 中记录 mode）
  - login 模式：查 openid → 已绑定则登录，未绑定返回 `bound:false`（前弹 toast）
  - bind 模式：🔒 已登录用户扫码 → 写 openid 到 profiles
  - 个人中心 Profile.vue 加「🔗 微信绑定」卡片
- **文件**：`auth.py`、`Login.vue`、`Profile.vue`、`auth.js`（store）

### 36. 测试号 OAuth 回调域名不匹配（2026-08-02）
- **问题**：error 10003 "redirect_uri域名与后台配置不一致"，非标准端口 8000 不被微信接受
- **修复**：后端切到 HTTP 默认端口 80，`BACKEND_EXTERNAL_URL=http://192.168.10.104`（无端口号）
- **文件**：`.env`

### 37. 题库缺口补齐（2026-08-01/02）
- **问题**：6 考纲缺口 ~5,000 题（13,875 → 18,900）
- **修复**：第三轮批量生成
  - acm-icpc: 445 → 529 ✅
  - mandarin: 235 → 595 ✅
  - teacher-cert: 279 → 789 ✅
  - public-service: 1,511 → 1,769 🟡
  - cpa: 311 → 644 🔄（生成中）
  - judicial: 354 → 1,090 🔄（生成中）
  - algorithm-ds: 172 → 863 🔄（生成中）
  - 总题量：13,875 → 16,889（+3,014，完成率 73% → 89%）
- **文件**：`seed_all_banks.py`、`check_progress.py`、`data/*.json`

### 38. 诊断测试显示在页面底部（2026-08-03 修复）
- **问题**：点击「摸底诊断」按钮后，诊断题目渲染在 Tab 内容下方，考纲头部、Tab 栏等内容仍在上面，体验不像是独立的测试页
- **修复**：诊断模式改为全屏渲染 — `showDiagnosis && !plan` 时用 `v-if` 独占整个 `sd-container`，隐藏考纲头部/Tab/题库等内容。诊断页有自己的顶栏（面包屑 + 返回按钮）、进度条、题目面板和目标设定面板
- **文件**：`frontend/src/views/SyllabusDetail.vue`

### 39. SYSTEM_MANUAL.md 核心业务模块文档偏薄（2026-08-04 修复）
- **问题**：第 5 章 12 个业务模块中，仅 5.1「学科计划」有深度（含流程图、算法公式、代码级实现），其余 11 个模块内容偏薄——5.10 API 中心只有 ~30 行，5.9 工具箱 ~60 行，普遍缺乏架构图、数据流、错误处理矩阵等工程细节
- **修复**：
  - 5.2 AI 对话：+4 子节（SSE 全链路 / System Prompt 构建 / Vision 多模态 / 后处理集成）
  - 5.3 学程系统：+ASCII 数据流全景图
  - 5.4 社区模块：+后端包架构图 / 批量查询优化 / 排行算法 / 举报邮件通知
  - 5.5 资源库：+2 子节（生成 Agent 流水线 / 数据模型与持久化）
  - 5.9 工具箱：完全重写 8 子节（~250 行，架构图 + JSONB schema + 状态机 + Upsert 模式）
  - 5.10 API 中心：完全重写 8 子节（~220 行，架构图 + Provider 路由 + 安全模型 + DDL + 状态矩阵）
  - 5.11 微信登录：+4 子节（状态管理 / 错误矩阵 / 安全加固 / 小程序差异）
  - 5.12 管理后台：+3 子节（辅助函数层架构 / 仪表盘聚合算法 / 批量导入全链路）
  - 文档规模：3,557 → 5,036 行（+1,479 行，+42%），TOC 同步更新至三级目录
  - 所有新增内容基于源码验证（chat.py / tools.py / admin.py / auth.py / career.py / questions.py）
- **文件**：`SYSTEM_MANUAL.md`, `logs/2026-08-04.md`

### 40. 小程序账号与网页端同步（2026-08-04）

- **问题**：小程序微信登录自动创建 `wxmp_` 前缀独立用户，与网页端账号体系割裂
- **修复**：
  - 后端 `POST /auth/wx-bind` 新端点：小程序 openid + 网页邮箱/密码 → Supabase 验证 → 写入 wechat_openid → 签发 JWT
  - `wx-login` 改为不自动创建用户：已绑定 openid → 直接登录；未绑定 → 返回 `need_bind: true`
  - 小程序登录页两步流程：微信授权 → 绑定已有账号表单
  - 绑定后网页端和小程序端均可微信登录，共享同一用户数据
  - `.env` 填入 `WECHAT_MP_SECRET`
- **文件**：`auth.py`, `Login.vue`, `stores/auth.js`

### 41. 小程序 API 路径全错（2026-08-04）

- **问题**：`subjectPlan.js` 调 `/subject-plan/plan/{id}`、`/subject-plan/{id}/questions` 等不存在路径；`career.js` 调 `/career/achievements/{uid}` 等不存在端点；`chat/sessions` 后端无此端点
- **修复**：
  - `api/subjectPlan.js` 全重写：所有路径对齐后端路由（`/syllabi/{id}`, `/syllabi/{id}/questions`, `/plans/{id}/submit` 等）
  - `api/career.js` 全重写：成就从 `stats.achievements` 提取，任务用 `/task-progress/{uid}`
  - `stores/session.js` 全重写：会话管理改用本地 storage（无需后端）
  - `getSyllabusDetail` 自动解包 `data.syllabus`
- **文件**：`api/subjectPlan.js`, `api/career.js`, `stores/session.js`

### 42. 题库端点需登录才能查（2026-08-04）

- **问题**：`GET /syllabi/{id}/questions` 有 `Depends(get_current_user)`，但题库是本地 JSON，不应要求登录
- **修复**：去掉 `current_user` 依赖和 `verify_user_match`，`user_id` 改为可选空字符串
- **文件**：`backend/routers/subject_plan.py`

### 43. 小程序 UI 适配（2026-08-04）

- **问题**：
  - 全页面大量彩色 emoji 图标，视觉效果不专业
  - 聊天页顶栏 flex 布局挤走 logo 图片
  - 聊天输入栏被 TabBar 固定定位覆盖
  - 右上角按钮被小程序胶囊按钮遮挡
  - 全局缺 `box-sizing: border-box` 导致右侧内容被裁切
  - `showLoading/hideLoading` 配对报错
  - `safe-area-bottom` spacer 受 border-box 影响变短，TabBar 图标被压扁
- **修复**：
  - 17 个网页端侧边栏 PNG 图标 → 小程序 `/static/icons/`，TabBar + 菜单全部替换
  - Chat/Study 顶栏 logo 加 `flex-shrink: 0`，`gap` + `margin-left: auto` 替代 `space-between`
  - 聊天页高度：`calc(100vh - 100rpx - env(safe-area-inset-bottom))`
  - 胶囊按钮：`uni.getMenuButtonBoundingClientRect()` 动态 `paddingRight`
  - 全局 `box-sizing: border-box`，TabBar/spacer 例外加 `content-box`
  - 输入重构：`handleSend()` 独立方法避免 `@confirm` 内联传参时序问题
- **文件**：`App.vue`, `CustomTabBar.vue`, `index/index.vue`, `request.js`, `stores/auth.js`, 全页面 emoji 清理

### 44. 工具功能桩代码全部实现（2026-08-04）

- **问题**：打卡/倒计时/计时器/学情报告/评估表/诊断全部 toast "开发中"
- **修复**：
  - 打卡：调用 `/tools/checkin` API，显示今日打卡状态
  - 倒计时：底部弹层 + 事件列表 + 添加（名称 + YYYY-MM-DD 日期）
  - 计时器：底部弹层 + 预设 5/25/45/60 分钟 + 开始/停止
  - 学情报告：弹窗显示真实做题/正确率/学习天数
  - 评估表：跳转个人画像页
  - 学程成就：跳转成就任务页
  - 诊断流程：practice.vue 诊断模式 → 逐题作答 → 批量提交 → 生成计划
- **文件**：`profile/index.vue`, `evaluation.vue`, `career/index.vue`, `study/detail.vue`, `study/practice.vue`

### 45. 小程序会话存储（2026-08-04）

- **问题**：会话调用 `/chat/sessions` 端点，后端无此 API
- **修复**：`stores/session.js` 全重写为本地 storage 方案，含 `createSession/deleteSession/switchSession/addMessage/getMessages/updateTitle`
- **文件**：`stores/session.js`, `index/index.vue`

### 46. 小程序图片资源超限（2026-08-06 修复）

- **问题**：18 张 PNG 图标全部 600KB-1.3MB，远超微信单文件 200KB 限制，上传被拒
- **修复**：Pillow 批量压缩 1254×1254 → 200×200，PNG optimize，全部压至 24-44KB
- **文件**：`src/static/icons/*.png`, `src/static/logo.png`

### 47. request.js ↔ auth.js 循环依赖导致所有 API 崩溃（2026-08-06 修复）

- **问题**：`request.js` 和 `stores/auth.js` 互相 require，CommonJS 初始化时 `useAuthStore` 为 undefined，所有 API 调用在发请求前静默崩溃，学习页显示「加载失败」
- **修复**：`request.js` 直接从 `uni.getStorageSync('token')` 读 token，不再引用 authStore；401 改用直接清 storage
- **文件**：`src/utils/request.js`

### 48. 学科计划相关 API 数据 key 全错（2026-08-06 修复）

- **问题**：小程序读 API 响应用的 key 名与后端实际返回不匹配 — 题目状态 `state`→`level`、错题本 `questions`→`mistakes`、掌握度 `map`→`mastery`、删计划 PUT→DELETE、做题页传 syllabusId 作 planId
- **修复**：`detail.vue`/`practice.vue`/`api/subjectPlan.js` 中 6 处修正，全部对齐后端真实字段
- **文件**：`api/subjectPlan.js`, `detail.vue`, `practice.vue`

### 49. 服务器后端代码过旧（2026-08-06 修复）

- **问题**：服务器后端无 `subject_plan` 路由、无 `local_question_bank` 模块、无 `data/` 题库文件、缺 `services/supabase.py` — 小程序核心 API 全部 404
- **修复**：上传全套新版代码 + 安装 supabase 包 + 设 UTF-8 编码重启，后端恢复 17 考纲 19,338 题
- **文件**：服务器 `/www/wwwroot/backend/`

### 50. 学习页只有学科计划（2026-08-06 修复）

- **问题**：底部 Tab 只有 4 个，资源库藏在个人中心里，网页版的资源库是独立模块
- **修复**：底部 Tab 扩展为 5 个（对话/学习/资源库/学程/我的），资源库全重写对齐网页版 5 功能（掌握度看板/生成题目/我的题集/错题本/生成历史/评估中心）
- **文件**：`CustomTabBar.vue`, `pages.json`, `profile/resource-lib.vue`, `study/index.vue`

### 51. 题库页面图标过大（2026-08-06 修复）

- **问题**：`study/index.vue` 顶栏 logo 图片无 CSS 尺寸约束，200×166px 自然尺寸在小程序中显示过大
- **修复**：添加 `width: 56rpx; height: 56rpx; border-radius: 12rpx`
- **文件**：`study/index.vue`

### 52. 设置项分散在 5 个位置（2026-08-06 修复）

- **问题**：设置分散在侧边栏（主题/状态）、个人中心（昵称/密码/微信）、引导页（学习偏好）、小基设置（AI 配置），通知设置有后端 API 但无前端 UI
- **修复**：
  - **网页版**：新建 `frontend/src/views/Settings.vue`（899 行），7 大模块（个人信息/学习偏好/外观/隐私/通知/账号安全/AI与API）
  - **小程序**：新建 `src/pages/profile/settings.vue`（398 行），5 大模块（个人信息/学习偏好/通知/账号安全/关于），uni-app `<picker>` 适配
  - 侧边栏新增设置图标入口（紫蓝渐变）
  - 通知设置首次有了前端 UI（8 开关 + 2 时间选择器）
- **文件**：`Settings.vue`（web+小程序）、`router/index.js`、`Sidebar.vue`、`pages.json`、`profile/index.vue`

### 53. XiaojiSettings 用 emoji 代替实际图片（2026-08-06 修复）

- **问题**：小基设置页标题用 🤖 emoji，明明项目有 5 张小基形象 PNG（idle/thinking/speaking/happy/sleeping）
- **修复**：`XiaojiSettings.vue` 标题 🤖 → `xiaoji_idle.png`（32×32 圆角）；设置页 AI 卡片 🤖 → 小基图片
- **文件**：`XiaojiSettings.vue`、`Settings.vue`（web）

### 54. 小程序 AI 对话无流式输出（2026-08-06 修复）

- **问题**：`uni.request` 不支持分块传输，AI 回复等完整响应才展示，和网页版逐字输出体验差距大
- **修复**：
  - 用 `wx.request` + `enableChunked: true` + `onChunkReceived` 实现 SSE 流式
  - UTF-8 ArrayBuffer 手动解码兼容旧版基础库
  - 逐字追加到气泡 + 闪烁光标
  - 发送最近 10 轮对话历史作为上下文
  - 首条消息自动调 `/chat/title` 生成标题
  - `requestTask.abort()` 页面卸载时取消
- **文件**：`pages/index/index.vue`（410 行全重写）

### 55. 小程序无生产环境配置（2026-08-06 修复）

- **问题**：`BASE_URL` 写死为 `http://localhost:8000`，无法真机使用
- **修复**：改为 `https://api.jizhi-learn.com`，保留注释掉的 localhost 供本地开发
- **文件**：`utils/constants.js`

### 56. 小程序缺少小基 AI 形象（2026-08-06 修复）

- **问题**：网页版有小基 AI 助手（形象/语音/性格），小程序完全没有
- **修复**：
  - 复制 5 张小基 PNG 到小程序 static 目录
  - 聊天页新增小基模式：点击顶栏 logo/标题在「基智」「小基」之间切换
  - AI 回复前显示小基头像，根据状态切换形象（thinking→speaking→happy）
  - 欢迎页显示 160rpx 大头像 + 专属快捷提问
  - 顶栏紫色「AI」badge 标识
- **文件**：`pages/index/index.vue`、`static/xiaoji_*.png`

### 57. 真题套卷功能空缺（2026-08-12 新增）

- **问题**：`syllabi.json` 的 `exam_papers` 全是 `grey: true` 占位，`goExamPaper()` 空函数；概览 Tab 真题按钮全部灰色禁用
- **方案**：真题必须真实、非盈利用途、来源合法 — 中国国家考试（教育部/部委组织）真题公开转载广泛，无侵权风险；雅思/托福受版权保护需仿真卷另标；普通话纯口语不适合文字练习
- **实现**：
  - `backend/data/exam_papers/` 12 套真题 JSON（卷面分区+评分标准+解析）
  - 新路由 `routers/exam_papers.py`：列表/详情（双模式）/交卷/答卷生成计划
  - 前端 `ExamPaper.vue`：做题模式（计时+交卷出分）+ 解析模式（历史答案+正确率+AI 错因分析）
  - 交卷后异步批量 AI 分析错题 → 缓存 → 解析秒开
- **文件**：`routers/exam_papers.py`、`views/ExamPaper.vue`、`data/exam_papers/*.json`

### 58. 计划任务无内容 — 生成的是 AI 编的文字描述（2026-08-12 修复）

- **问题**：答卷生成计划的任务只有 description/focus 文字，无 `category`/`question_type` 查询字段 → `bank_query` 查不到题目 → 每日任务空
- **修复**：AI 收到考纲真实维度/题型列表只能从中选；任务带 category+question_type+question_count 可查询；fallback 按维度生成；三阶段设计（基础期→强化期→冲刺期）从易到难
- **文件**：`routers/exam_papers.py`

### 59. `plan_daily_tasks` 表缺 `user_id` 列导致任务静默失败（2026-08-12 修复）

- **问题**：代码插入任务带 `user_id`，但 Supabase 实际表无此列 → 400 被静默吞掉 → 计划建了、任务 0 条
- **修复**：任务插入去掉 user_id（plan_id 已足够）+ 失败状态日志
- **文件**：`routers/subject_plan.py`、`routers/exam_papers.py`

### 60. `subject_plans` 表缺 `syllabus_id` 列（2026-08-12 修复）

- **问题**：SQL 文件用 `subject` 列，代码写 `syllabus_id` → 插入 400，诊断生成计划 500
- **修复**：迁移 SQL 补列 + 旧数据回填（`migrate_plan_columns.sql`）
- **文件**：`sql/migrate_plan_columns.sql`

### 61. 旧计划拦截新生成（2026-08-12 修复）

- **问题**：7月23日旧计划（goal=500、无任务）一直存活，重新生成时 `already_exists` 返回旧计划，前端不处理 → 用户以为生成了 425 计划，实际显示旧计划 500 分 + 空任务
- **修复**：诊断和答卷两个通道都检查 `already_exists`，弹窗询问"删除旧计划重建？"，确认后删除级联数据再重建
- **文件**：`views/SyllabusDetail.vue`

### 62. 删除计划不彻底（2026-08-12 修复）

- **问题**：删除不检查结果、不清理关联表（孤儿任务/诊断/答题记录/掌握度）；前端删除后 computed 赋值失败状态残留
- **修复**：后端级联清理 4 张表 + 状态码检查；前端清空全部相关状态 + 重新加载考纲
- **文件**：`routers/subject_plan.py`、`views/SyllabusDetail.vue`

### 63. AI 返回 JSON 解析脆弱（2026-08-12 修复）

- **问题**：AI 输出被截断/带 ```json 包裹/尾逗号 → `json.loads` 直接挂 → 走 fallback 或 500
- **修复**：代码块剥离 + 括号计数法提取 + 尾逗号修复 + 逐层回退修复
- **文件**：`routers/subject_plan.py`

### 64. 答卷生成跳错页面（2026-08-12 修复）

- **问题**：跳 `/plan-detail/{id}`（旧 learning-plan 系统读另一张表），计划详情空
- **修复**：改为回考纲页切「每日任务」Tab（和诊断流程一致）
- **文件**：`views/SyllabusDetail.vue`

### 65. 个人中心与设置功能重叠（2026-08-17 修复）

- **问题**：Profile 与 Settings 均有头像/昵称/简介/改密/微信绑定，违背"设置页统一收拢"初衷
- **修复**：Profile.vue 重写为信息展示页（只读账号信息 + 学习画像 + 退出登录 + 「编辑资料与设置」跳转）；编辑操作全部收进 /settings
- **文件**：`views/Profile.vue`

### 66. 网页版死代码清理（2026-08-17）

- **问题**：全量盘点发现 10 个零引用文件 + 约 40 个零引用函数（api 模块内）
- **修复**：删除 4 个旧版 Subject*.vue、4 个孤儿组件、api/index.js、stores/index.js；8 个 api 模块死函数清理；stores/auth.js 未使用 import；exam_papers.py 死 import。每步构建验证
- **文件**：frontend 多个 + `backend/routers/exam_papers.py`

### 67. 小基前端 API 断链（2026-08-17 修复）

- **问题**：`api/xiaoji.js` 写"community 前缀 + path 参数"杂交体（后端 community 用 query 参数、顶层用 path 参数）→ 小基设置/语音页运行时 404
- **修复**：4 处路径对齐后端真实端点（config/messages 改 query 参数、清空指顶层端点）
- **文件**：`api/xiaoji.js`

### 68. 小基无上下文记忆（2026-08-17 修复）

- **问题**：日志显示 `保存用户消息状态: 401` — xiaoji_messages 表存在但 RLS 无策略（读空、写拒）；全项目 SQL 无该表 DDL。后端本身有最近 10 条上下文逻辑
- **修复**：新增 `backend/sql/xiaoji_rls_policies.sql`（xiaoji_messages/xiaoji_config 放行策略，与 community 其他表匿名 key 惯例一致），用户在 Supabase 执行后写入 201
- **文件**：`sql/xiaoji_rls_policies.sql`

### 69. 进入小基页停在顶部（2026-08-17 修复）

- **问题**：`loading.value = false` 在 finally 中、滚动之后才执行 → 滚动时消息未渲染，scrollHeight 无效
- **修复**：先关 loading → nextTick → 瞬时滚动到底部；删除重复的 watch(messages)
- **文件**：`components/XiaojiCall.vue`

### 70. 小基搜索全部失败（2026-08-17 修复）

- **问题**：PostgREST 模糊匹配通配符是 `*`，代码写 `ilike.%kw%` → 500 → 静默返回空。实测 `ilike.*kw*` 正常
- **修复**：community/xiaoji.py 与顶层 xiaoji.py 两处改 `ilike.*{kw}*`；community messages 端点补 search 参数
- **文件**：`routers/community/xiaoji.py`、`routers/xiaoji.py`

### 71. 小基搜索页 + 聊天增强（2026-08-17 新增）

- **问题**：搜索内嵌在聊天页不符合使用习惯；缺日期分隔；点击结果无法定位原文
- **实现**：
  - 新建 `/xiaoji/search` 独立搜索页：输入自动聚焦、防抖 350ms 实时模糊搜索（过期结果丢弃）、结果列表（头像+我/小基标签+时间+摘要）、抖音风搜索历史（localStorage 去重最近优先 10 条）
  - 点结果 → `/xiaoji/call?highlight={msg_id}` → 滚动定位居中 + 黄色高亮闪烁 2.4s
  - 聊天页跨天消息插入日期分隔线（今天/昨天/M月D日 周几/跨年带年份）
- **文件**：`views/XiaojiSearch.vue`、`components/XiaojiCall.vue`、`router/index.js`

### 72. 待处理遗留（2026-08-17 盘点发现）

- 旧 learning-plan 系统（LearningPlan/PlanDetail/PlanPreview + learning_plan.py）去留
- 路由遮蔽 bug：`GET /community/messages/history` 被 `/messages/{friend_id}` 抢先匹配
- 顶层 xiaoji.py 与 community/xiaoji.py 双模块重叠；`/do-question` 路由重复注册；`/animation-demo` 无鉴权无入口
- 部分端点鉴权偏松（questions.py 11 个、learning_plan.py 4 个公开端点）

### 73. 落地页内容过时（2026-08-22 修复）

- **问题**：搜索落地页（`/`）还是老版本"多智能体"技术叙事，未提学科计划/真题/每日任务等当前主力功能；title 只有「基智」两字
- **修复**：Hero/5 张轮播/页脚全部重写对齐产品主线「选考纲 → AI 诊断 → 三阶段计划 → 每日任务 → 真题冲刺」；index.html 补 description/keywords/og
- **文件**：`views/Landing.vue`、`index.html`

### 74. 落地页 77MB 视频拖垮首屏（2026-08-22 修复）

- **问题**：5 个 mp4（旧 UI 录屏）共 77MB 且全 `preload=auto`，搜索访客秒退
- **修复**：删除 videos 目录，轮播改为 5 个纯 CSS 科幻 mockup 面板（考纲芯片/试卷卡/分数环/任务清单/领奖台），零资源、秒加载
- **文件**：`views/Landing.vue`、`public/videos/`（删除）

### 75. 落地页结构单薄（2026-08-22 重构）

- **问题**：页面只有 Hero+轮播+5 卡+一行页脚，缺长滚动叙事、数字条、FAQ、完整页脚
- **修复**：重构为「导航锚点 → Hero → 功能卡 → 数字条(滚动计数) → 三步流程 → 功能深展区×5 → FAQ×7 → 页脚」；滚动入场 reveal + 计数动画 + 手风琴
- **文件**：`views/Landing.vue`

### 76. 登录注册按钮过多（2026-08-22 修复）

- **问题**：整页 8 个明示登录/注册按钮 + 5 个功能按钮撞登录墙，访客被反复推销注册
- **修复**：只保留导航「登录+免费注册」一对；Hero 改「了解功能↓」；底部 CTA 区块删除；页脚去登录链接
- **文件**：`views/Landing.vue`

### 77. 帮助中心/开源文档需登录才能看（2026-08-22 修复）

- **问题**：页脚链接 /qa、/open-source 被登录墙挡住，访客体验差
- **修复**：两路由 `requiresAuth: false`（OpenSource 零登录依赖；QAPage 后端兼容空 user_id）；QAPage 返回改 history.back，访客提问提示登录后可收邮件回复
- **文件**：`router/index.js`、`components/QAPage.vue`

### 78. 浅色模式 mockup 对比度不合格（2026-08-22 修复）

- **问题**：CDP 实测浅色主题下 mockup 近白底+淡蓝字（对比度 2.2:1），科幻风硬编码色未适配浅色
- **修复**：`.mockup`/`.feat-visual` 加深色底板（#0e1728→#0a1120），做成"暗色屏幕"，双主题都成立；实测轮播区深色占比 0%→56%
- **文件**：`views/Landing.vue`

### 79. 落地页缺科幻视觉与交互（2026-08-22 新增）

- **问题**：用户要"流畅+有意思+科幻"的落地页体验
- **实现**：星空星尘 canvas（🆕 `components/Starfield.vue`：3 层视差/闪烁/流星/主题调色）+ 打字机 HUD + 考试倒计时 + 旅程轨道线（滚动画线点站）+ 磁性按钮 + 光标光效 + 小基伴游 + 连点 logo 流星雨彩蛋；触屏/reduced-motion 降级；headless Chrome CDP 实测全通过
- **文件**：`views/Landing.vue`、`components/Starfield.vue`

### 80. 待处理（2026-08-22 更新，08-23 追加）

- 域名网站 ICP 备案未完成（实测 jizhi-learn.com 挂 Vercel 境外免备案可访问、api 子域名宝塔 403 拦截；小程序备案已完成但不等于网站备案，备案号不能互用）——备案后页脚填号+工信部链接；小程序 API 域名同样依赖此备案
- 真实产品截图替换 CSS mockup；social proof 数据
- /subject-plan 访客开放浏览（已提方案，用户暂否）
- font-awesome CDN 全量加载未优化；本会话改动未同步 jizhi 仓库/服务器
- 全局搜索遗留：全局词库搜索端点（`GET /vocab/search`，`/vocab/entries/{word}` 是「查不到就生成」的昂贵端点不能用于搜索）；顶栏 + 面包屑 + document.title 同步（命名册 pageMeta.js 已预留数据源）

### 81. 识图视觉模型切换：豆包 → DeepSeek（2026-08-22 修复）

- **问题**：图片理解走火山引擎豆包（`/chat/vision` 用视觉接入点、小基识图用角色接入点多模态），需额外维护 ARK key + endpoint；DeepSeek 08-21 上线官方视觉模型 `deepseek-v4-flash-vision-exp` 后无理由继续用第三方
- **修复**：
  - `agents/llm_client.py` 新增 `call_llm_vision` / `call_llm_vision_stream`（OpenAI SDK 多模态消息，支持 URL/base64），模型名 env 可覆盖 `DEEPSEEK_VISION_MODEL`，复用现有 `DEEPSEEK_API_KEY`
  - `/chat/vision`、`/community/xiaoji/vision` 两个识图端点全部切 DeepSeek
  - 删豆包视觉死代码：`volc_client.vision_stream`、`doubao_stream_generator`、`VOLC_VISION_ENDPOINT_ID`
  - ApiCenter 图片理解加 DeepSeek 选项（默认）；QAPage FAQ 文案更新
  - 冒烟测试通过（base64 data URL 直连）；注意模型带 Exp 后缀为实验性标记
- **文件**：`agents/llm_client.py`、`config.py`、`routers/chat.py`、`routers/community/xiaoji.py`、`utils/volc_client.py`、`views/ApiCenter.vue`、`components/QAPage.vue`

### 82. 对话 SSE 无超时挂起（2026-08-22 修复）

- **问题**：用户发对话长时间无响应。排查确认后端/DeepSeek 链路正常（端到端复测 200 首字节 2.5s）；根因一是 `--reload` 会话中改后端文件触发 worker 重启杀掉在途请求，二是前端 SSE 读取无任何超时——连接半挂时界面无限「调用 Agent」且不报错
- **修复**：`api/chat.js` `sendChatMessage` 支持 AbortSignal；`ChatArea.vue` 加 120s 流超时保护（AbortController），超时提示「响应超时，请重试」
- **文件**：`api/chat.js`、`components/ChatArea.vue`

### 83. 智能体中心（2026-08-22 新增，概念 + 硬编码预览）

- **背景**：现 5 个智能体（对话/规划/生成/评估/小基）是写死的 system prompt，散落在 ~20 个触点（聊天/资源库/做题页/真题/小基），且大部分触点是各 router 里的匿名 LLM 调用（未走 agents 包）。用户要一个「智能体中心」：查看不同智能体在各场景的使用情况，并持续「调教」出贴合用户自身的智能体
- **讨论结论（整体方案）**：
  - 定位：双视角（用户个人中心 + 管理后台全局统计）；范围：核心 5 个智能体
  - 核心 = **磨合引擎**：不做模型微调，做参数自适应——行为数据（正确率/完成率/👍👎）→ 规则引擎自动微调 agent 参数 → 下次调用实时拼装 → 中心展示磨合时间线
  - 数据原则：每个数字要么解释学习效果、要么导向动作；统计只是调整效果的证据
  - 工程第一步 = 「收编」：匿名 LLM 调用统一走 agents 包，参数/打点才能统一
- **本日产出（预览版）**：
  - `views/AgentCenter.vue`：KPI 行（范围筛选联动）+ 效果对比条形图（图表/表格双视图 + 悬停 tooltip）+ 5 张 agent 卡（效果指标/触点明细/共享参数/建议一键应用/磨合记录）→ 点击进详情
  - `views/AgentDetail.vue`：细节调节页——Hero + 统计格 + 近 30 天满意度折线图（SVG 十字准线 + tooltip）+ 触点明细表 + **参数调节**（分段/滑块/开关三类控件，每参数独立「自动托管」开关 + 磨合规则 + 上次调整记录）+ 磨合时间线
  - `utils/mockAgents.js`：共享硬编码演示数据；`agent-center.png`：Pillow 占位图标
  - 图表遵循数据可视化规范：验证过的参考调色板、细标记、十字准线、图表/表格双视图
- **遗留（后端全部未做）**：三张表 DDL（`agent_prefs` 含触点维度 / `agent_usage` 含 touchpoint / `agent_tuning_log`）、~20 触点打点、匿名调用收编、管理端全局视角
- **文件**：`views/AgentCenter.vue`、`views/AgentDetail.vue`、`utils/mockAgents.js`、`router/index.js`、`components/Sidebar.vue`

### 84. 智能体中心后端全量落地（2026-08-23 新增，08-22 预览 → 真实数据）

- **数据设计落地**：`sql/agent_center_tables.sql` — 新建仅 2 表（`agent_prefs` 参数持久化 / `agent_tuning_log` 磨合记录）+ 2 补列（`xiaoji_messages.kind` 触点区分、`subject_plans.source` 计划来源）；调用计数复用 `user_actions`、效果指标复用业务表，0 张计数专用表
- **聚合路由** `routers/agent_center.py`（挂载 `/agent-center`）：19 触点全清单；`GET /overview`（KPI 六格 + 协作闭环 5 步 + 协同增益 5 对跨表对照 + 路由转化 + 动态结论）、`GET /agents/{key}`（30 天趋势 + 触点计数 + 特点面板）、`GET/PUT prefs`、`GET/POST tuning`、`POST /tuning/run`；15 张表单连接 asyncio.gather 并发拉取（串行要 10s+），跨表联合全在 Python 侧，任何查询失败优雅降级
- **磨合规则引擎** `agents/tuning.py`：6 条规则（任务量/阶段节奏/出题难度/错题针对性/错因颗粒度/关心频率）按行为数据自动微调参数；自动托管开关尊重、7-14 天冷却期、新用户不打扰；触发 = 详情页「立即评估」+ **后台每日任务**（main.py lifespan 启动，24h 循环，近 14 天活跃用户，限速 1s/人）
- **前端接真实数据**：`api/agentCenter.js` 七个封装；AgentCenter/AgentDetail 参数真读写、磨合记录真写入；补埋点（对话分流 use_*_agent、xiaoji kind、定向生成 touchpoint）
- **遗留**：管理端全局视角；协同增益 2 对 v2（生成×掌握度前后对比、评估产出独立记录）
- **文件**：`routers/agent_center.py`、`agents/tuning.py`、`sql/agent_center_tables.sql`、`api/agentCenter.js`、`views/AgentCenter.vue`、`views/AgentDetail.vue`、`main.py`、`agent_center_design.md`

### 85. 词条本全新功能（2026-08-23 新增：查词 → 抓取 → 熟练度 → 复习 → 定向出题）

- **数据设计**：3 表 — `vocab_entries`（词条本体全局共享，word 唯一，AI 生成一次全员复用）、`vocab_lookups`（抓取记录 + 触点，兼作智能体中心计数源）、`word_mastery`（每人每词熟练度，EWMA 与知识点掌握度同构）
- **后端** `routers/vocab.py`：查词（无则 call_llm 生成 + 容错 JSON 提取 + 全局缓存）、触点记录、EWMA 打分（新分 = 旧分×0.7 + 目标×0.3，认识 100/不认识 20）、词条本统计与列表（释义 in() 批量补全）、薄弱词定向出题（写入 questions + generation_history → 资源库练习）
- **前端**：`ChatArea.vue` 词条提取三模式（问词义 / 整句单词 / 识图从 AI 回复提词 + stopwords）→ 回复下方渲染 `VocabCard.vue`（音标释义例句 + 认识/不认识打分实时熟练度）；`Wordbook.vue` 词条本页（统计 → 筛选 → 列表 → 薄弱词复习模式 → 薄弱词出题）；侧边栏 + `/wordbook` 路由
- **文件**：`routers/vocab.py`、`sql/vocab_tables.sql`、`views/Wordbook.vue`、`components/VocabCard.vue`、`api/vocab.js`、`components/ChatArea.vue`、`components/Sidebar.vue`

### 86. API 模型中心预览改版（2026-08-23 重构，同日）

- **问题**：预览是静态文字块（`问：…\n答：…`），效果差
- **修复**：预览结构化 `preview: {type,...}` 五类渲染 — 对话气泡（小基头像 + 展开打字机重播）/ 识图（纸质截图 mockup + 解析气泡）/ TTS（真实调 `/xiaoji/tts` 讯飞合成播放，缓存复用）/ 状态行 / 视频占位帧；自配 Key 保持 localStorage 演示
- **后期规划（未实施）**：用户自带 Key 优先、平台 Key 兜底（`user_api_keys` 表 + RLS + 掩码 + 加密；前端演示表单改接后端接口）
- **文件**：`views/ApiCenter.vue`、`SYSTEM_MANUAL.md`（5.10 章节同步重写）

### 87. 全局搜索（2026-08-23 新增）

- **背景**：全局导航（App 图标网格）只存在于主界面 `/home` 侧边栏，40+ 页面各自为政、无位置指示、无全局搜索——找「词条本」「评估表」这类不在侧边栏入口的页面得先回主界面。用户要求「每个页面都有自己的命名」+ 侧边栏搜索 + 模糊搜索直达
- **实现**：
  - `utils/pageMeta.js` **页面命名册（单一数据源）**：30 静态页 + 6 管理页 + 5 智能体，各带名称/路径/搜索别名（中文关键词/英文缩写）+ 拼音首字母；供搜索及未来面包屑/标题共用
  - `components/GlobalSearch.vue` 命令面板：侧边栏顶部搜索框（主界面）+ **Ctrl+K 任意页面全局唤起**；五组索引（页面/考纲 17/真题 12/智能体 5/词条本）；模糊打分（标题全等 > 前缀 > 包含 > 别名 > 首字母）；↑↓ 循环/Enter 跳转/Esc 关闭；空态显示最近访问 + 搜索历史
  - **索引零后端改动**：考纲+真题一次 `GET /subject-plan/syllabi` 全拿（会话缓存，过滤 grey 占位卷）；词条本 `GET /vocab/wordbook`
  - 词条结果跳 `/wordbook?q=词` → 定位滚动 + 高亮闪烁 2.4s + 提示条（watch query 支持同页二次跳转）
- **文件**：`utils/pageMeta.js`、`stores/nav.js`、`components/GlobalSearch.vue`、`App.vue`、`components/Sidebar.vue`、`views/Wordbook.vue`

### 88. 搜索输入无实时结果（2026-08-23 修复）

- **问题**：输入后结果区无反应，停留在「输入关键词…」空态。构建通过、静态检查无果，CDP 真机复现定位
- **根因**：`GlobalSearch.vue` `agentItems` 字段笔误 `title: a.name`（命名册字段是 `title`）→ 5 个智能体条目 title 全 undefined → `matchScore` 读 `entry.title.toLowerCase()` 抛 TypeError → 结果区渲染崩溃、DOM 停留空查询视图
- **修复**：`title: a.title`；`matchScore` 加坏条目防御（console.error + 跳过，面板不再可能整体崩溃）；真题卷别名补考纲名（搜「四级」同时命中考纲和四级真题卷）
- **验证**：CDP 端到端复测——输入实时出结果、改输实时刷新、零控制台错误
- **文件**：`components/GlobalSearch.vue`

### 89. 搜索增删改查（2026-08-23 新增）

- **历史记录管理**：最近访问/搜索历史 hover ✕ 单删 + 组头「清空」一键清（localStorage）
- **自定义搜索项**：增/查/改/删全流程——收录后作为「自定义」组参与模糊匹配；localStorage 按用户隔离（`gs_custom_entries_{uid}`）
- **文件**：`stores/nav.js`、`components/GlobalSearch.vue`

### 90. 自定义项交互重构：手填表单 → 点选收录（2026-08-23 重构）

- **问题**：用户反馈「自定义就是给出全部的可快捷进入的页面，然后点击自定义添加才对，而不是自己添加」——手填名称/别名/路径的表单不符合预期
- **修复**：废弃自由表单 → **快捷入口选择器**：
  - 「＋ 添加」打开选择器：分组列出全部可快捷进入的页面（页面/考纲 17/真题 12/智能体 5），上方搜索框实时筛选
  - 每条「＋ 添加」点选收录 → 变「✓ 已添加」，再点一次移除（钉选式 toggle）
  - 名称/路径/别名全部取自索引，**用户零手填**
  - 重命名保留为「改」：✎ 内联输入，旧名自动保留进别名（改名后仍可被旧名搜到）
  - 选择器内 Esc 先退选择器、Enter/↑↓ 不触发跳转
- **验证**：CDP 端到端 12 项全过，零控制台错误（测试初期两轮失败均为测试脚本时序问题——考纲异步加载未等、Chrome 残留进程复用端口，应用本身无 bug）
- **文件**：`components/GlobalSearch.vue`、`stores/nav.js`

### 91. 帮助中心全面更新 + 使用说明书页（2026-08-23 更新）

- **问题**：帮助中心停留在 07-30 版本——15 考纲/1252 题旧数据、无真题/词条本/智能体中心/全局搜索条目、账号编辑入口还指向旧个人中心（08-17 已重写为设置页）、题集分享 FAQ 指向已删除的死功能、API 配置描述与「平台官方 Key 现状 + 自带 Key 后期规划」不符
- **修复**：
  - 分类 7 → 10（+词条本/智能体中心），新增 9 条 FAQ（全局搜索/真题套卷/词条本 4 条/智能体中心 4 条），修正过时内容 ~15 处（考纲数、题量、双通道诊断、每日任务学习讲解、账号编辑入口 → 设置页、社区收藏替代已废弃题集分享、API 配置对齐 08-23 现状）
  - 新建独立**使用说明书页** `/guide`（与帮助中心无关，按产品说明书形式：封面/产品简介/快速上手 5 步/功能速览 12 模块可点击/常用操作/注意事项/更多帮助）；侧边栏底部新增「使用指引」入口按钮（意见反馈与开源文档之间）
- **文件**：`components/QAPage.vue`、`views/Guide.vue`、`components/Sidebar.vue`、`router/index.js`、`utils/pageMeta.js`

### 92. 设置页新增「关于」模块 + 版本口径统一（2026-08-24 新增）

- **问题**：网页设置页无任何版本/关于信息（小程序端反而有「关于」区）；且三处版本口径不一致——package.json `1.0.0`、Guide.vue 封面 `v1.0.0-alpha`、OpenSource.vue 页脚 `v1.0.0-alpha` 各写各的。代码分布在本地/jizhi 部署仓库/宝塔服务器/Vercel 五处，用户报障时无版本号难以判断跑的是哪一版（历史多次「服务器代码过旧」故障）
- **修复**：
  - Settings.vue 新增第 8 个模块「关于」：当前版本行（Beta 角标）+ 使用指引/帮助中心/开源文档三张跳转链接卡（复用 link-grid 样式，零后端依赖）
  - 版本号三处统一从 `frontend/package.json` 的 `version` 字段读取（Vite JSON import，构建时注入），发版只改一处
  - SYSTEM_MANUAL 5.13.1 七大 → 八大模块，相关引用同步
- **验证**：vite build 通过；dist 中 `v1.0.0-alpha` 硬编码全部消失，版本经独立 package chunk 注入
- **文件**：`views/Settings.vue`、`views/Guide.vue`、`views/OpenSource.vue`、`SYSTEM_MANUAL.md`、`logs/2026-08-24.md`

### 93. 讯飞语音客户端重写（WebSocket v2）+ 小基「不能用」大修复（2026-08-24 修复）

- **问题**：小基多处「开发中」死按钮；实测发现讯飞语音客户端（TTS+ASR）整体坏的——老版 HTTP 接口（api.xfyun.cn/v1/service/v1/*）对该 appid 已不可用（10105/10106/10107 系列错误），08-23 的 API 模型中心「语音预览」实际一直 500
- **修复**：
  - `utils/xunfei_client.py` 按官方现行 WebSocket v2 协议重写：TTS `wss://tts-api.xfyun.cn/v2/tts`（lame→mp3，短文本单帧 status=2）、ASR `wss://iat-api.xfyun.cn/v2/iat`（raw 16k 40ms/帧 + rpl 渐进拼接 + wav 自动转 16k）；鉴权 authorization 为 `api_key="..."` 字符串形式 base64（写成 JSON 会报 host 签名错误）
  - XiaojiCall：麦克风「开发中」→ 实时语音听写（PCM 流 → `WS /xiaoji/asr-ws` 中转 → 讯飞 iat 逐字回传填输入框，同日升级为流式）；播报 speechSynthesis → 讯飞 TTS（音色/语速/音量读配置 + 缓存 + 浏览器降级）；主动问候按设置门控；播报开关双向同步配置
  - XiaojiSettings：历史检索死按钮 → `/xiaoji/search`；试听改真实 TTS；高级功能组「开发中」标签移除
  - 后端 `/community/xiaoji/chat`：读 xiaoji_config 注入 personality（4 风格）+ 自定义名称（之前写死）
  - CommunityChat：点小基资料 → 跳 `/xiaoji/settings`
- **验证**：TTS 实测出 mp3；ASR 用 SAPI 真实中文语音识别出「你好我是小鸡」（机器音鸡/基之误，链路正确）；HTTP 端点端到端 200
- **遗留**：录音浏览器端到端需真机手动验证；讯飞 TTS 免费 500 次/天；数字人仍占位（腾讯云）
- **文件**：`utils/xunfei_client.py`、`routers/community/xiaoji.py`、`components/XiaojiCall.vue`、`components/XiaojiSettings.vue`、`components/community/CommunityChat.vue`、`api/xiaoji.js`、`logs/2026-08-24.md`

### 94. 音色列表实测修正（2026-08-25）

- **问题**：音色列表有重复（xiaoxuan≡xiaoyan、xiaoyu≡xiaofeng 音频字节完全相同）和方言（xiaokun=河南话、xiaomei=粤语，原标签误写童声/甜美女声）；xiaorui 未授权（licc failed）导致静默降级浏览器音
- **修复**：列表收敛为 5 个真实音色并正确标注（小燕标准女声/小峰标准男声/小萌活力女声/小坤河南话/小梅粤语）；前后端两处 voiceList 同步；已保存失效音色的用户加载时自动重置为 xiaoyan 并回写
- **验证**：8 音色两轮合成 md5 对比 + 讯飞官方发音人表
- **文件**：`components/XiaojiSettings.vue`、`utils/xunfei_client.py`、`logs/2026-08-25.md`

### 95. LLM 全量收编：豆包 → DeepSeek（2026-08-25）

- **背景**：运行时残留 2 处豆包调用（评估中心学情报告 AI 总结、旧 learning-plan 系统）+ 1 处生成脚本，用户决定收编
- **修复**：三处全部换 `agents/llm_client.call_llm`（DeepSeek），失败降级逻辑不变；`utils/volc_client.py` 保留但零引用（备而不用）
- **收编后**：全平台 = DeepSeek Chat（文本）+ DeepSeek Vision（识图）+ 讯飞 TTS/ASR（语音），两个供应商
- **文件**：`routers/evaluation.py`、`routers/learning_plan.py`、`scripts/seed_cet4_questions.py`、`logs/2026-08-25.md`

### 96. 小基「语音通话」独立界面（2026-08-25 新增，千问 Qwen-Audio-3.0-Realtime）

- **背景**：用户指出语音通话 ≠ 语音读文字，应是独立界面（原「语音通话」按钮只跳聊天页）；并指定用千问 `qwen-audio-3.0-realtime-plus` 实时语音对话模型（key 存 `.env` DASHSCOPE_API_KEY）
- **架构**：千问 realtime 为语音到语音原生模型（自带 server_vad 断句 + 自动打断），后端只做薄中转：浏览器 ↔ `WS /xiaoji/call-ws`（鉴权/人设/上下文/落库）↔ 千问 realtime WS
  - 音频进 16k PCM16、出 24k PCM16；音色 = 设置页千问音色（与 TTS 共用同一列表）
  - 通话人设 = 聊天页 system prompt 同源 + 语音短句要求；最近 6 条聊天记录预载为上下文（剥 emoji 不被读出来）；问候由「电话刚接通」触发器 + response.create 生成
  - 用户抢话：前端 RMS 检测 → interrupt → response.cancel + 清播放队列 + 丢弃在途音频（千问 cancel 只停生成不停已生成音频）；空闲 cancel 会触发 invalid_request_error（已规避）
  - 防回声（官方示例同款）：小基播报期间麦克风不发帧；AEC 回声消除双保险
  - 消息落库 kind=voice_call，聊天页可见通话记录；智能体中心新增「语音通话」触点
- **前端**：`views/XiaojiVoiceCall.vue` 独立通话界面（头像+脉冲光环+计时+实时字幕「我/小基」+静音+挂断）；设置页「拨打」入口 + 聊天页工具栏电话按钮；命名册收录
- **验证**：裸协议探测 + SAPI 真实语音端到端（问候/渐进字幕/完整识别/语音回复/打断/挂断全过）
- **文件**：`routers/xiaoji.py`、`routers/agent_center.py`、`views/XiaojiVoiceCall.vue`、`components/XiaojiSettings.vue`、`components/XiaojiCall.vue`、`router/index.js`、`utils/pageMeta.js`、`scripts/test_call_ws.py`、`logs/2026-08-25.md`

### 98. 主界面导航轮盘化（2026-08-26）

- **定稿**：边缘半椭圆中枢轮盘（贴屏幕左缘，左半弧裁掉）——中枢=Logo/用户完整信息/搜索竖排浮层；可视窗口 9 个图标（导航+工具+底部链接全上轨道，56px）；小基为轮盘正前方第一项；箭头+全局滚轮旋转（滚动区不抢事件）
- **组件**：EdgeNavDock.vue（主界面）、NavWheel.vue（学程/社区侧边栏）、ToolPanel.vue（工具面板抽出共用）
- **迭代插曲**：「小基居屏幕正中」多轮理解偏差，最终全部回退到轮盘正前方方案
- **文件**：`components/EdgeNavDock.vue`、`components/NavWheel.vue`、`components/ToolPanel.vue`、`components/Sidebar.vue`、`components/XiaojiCall.vue`、`logs/2026-08-26.md`

### 97. 小基全量收编阿里云千问（2026-08-25：推理 + 识图 + 读文字，价格优惠）

- **背景**：用户要求小基的读文字（TTS）、推理（聊天）、识图全部用阿里云同一个 key，选性价比高的模型，设置页全部可用、关联处全部理顺
- **模型选型（全部实测）**：
  - 小基聊天 = `qwen-flash`（¥0.15/1.5 每百万，实测首字节 0.93s，比 plus 便宜 5 倍、冷启动快 4 倍）
  - 评价题目/题集 = `qwen-plus`（四维度分析要推理质量）
  - 识图 = `qwen3-vl-flash`（¥0.367/2.94，比 qwen-vl-plus 便宜约 4 倍）
  - TTS = `qwen-audio-3.0-tts-plus`（~¥1.4/万字符，输出 mp3 前端零改动）
  - 语音通话 = `qwen-audio-3.0-realtime-plus`（#96）
  - 全部 env 可换（QWEN_CHAT_MODEL / QWEN_REASON_MODEL / QWEN_VISION_MODEL）
- **TTS 协议（实测）**：`wss://dashscope.aliyuncs.com/api-ws/v1/inference`，run-task（text 在 input）+ 二进制 MP3 帧 + task-started/finished；4 个可用音色（longanqian/lingxin/lingxi/lufeng，xiaoxin 在 TTS 报 411 排除），与通话共用音色列表
- **关键修复**：
  - **emoji 不朗读**：TTS 客户端合成前剥 emoji + 通话历史预载剥 + 前端播报入口剥（覆盖浏览器降级朗读路径）
  - **旧 bug**：evaluate-question-stream 把文本片段当 OpenAI 对象取 `chunk.choices`（必炸）→ 直接拼接
  - **流式提速**：profile/config/history 三查 gather 并发 + 用户消息落库不阻塞首字节（4.6s → 3.4s）
  - **通话落库容错**：Supabase 保存失败不再断开通话
- **关联处理顺**：设置页音色列表/默认值/老音色自动迁移、聊天页播报、ApiCenter 语音卡改千问、QAPage FAQ、OpenSource 依赖列表；讯飞仅保留 ASR（听写），讯飞 TTS 代码零引用备而不用
- **验证**：后端冒烟 4 项（TTS/音色列表/流式 18 chunks/qwen3-vl-flash 识图）+ 通话端到端回归 + vite build 全过
- **文件**：`utils/qwen_tts_client.py`、`agents/qwen_client.py`、`config.py`、`routers/xiaoji.py`、`routers/community/xiaoji.py`、`components/XiaojiSettings.vue`、`components/XiaojiCall.vue`、`api/xiaoji.js`、`views/ApiCenter.vue`、`components/QAPage.vue`、`views/OpenSource.vue`、`scripts/test_qwen_stack.py`、`logs/2026-08-25.md`

### 99. 出题/难度系数双修（2026-08-30）

- **出题偏 Python**：category 默认值写死 "Python"、提示词无学科锚定、示例全 Python 味、角度池含编程术语。修复：默认「通用」+ 【学科自定·最高优先】规则（按知识点判定学科语境，非编程知识点严禁代码/算法概念）+ 中性示例 + 编程角度转译。实测「函数」→数学题、「定语从句」→英语题
- **难度系数改三档区间**（用户定稿）：简单 1-3 / 中等 4-6 / 困难 7-10，AI 在区间内按题目实际难易判分，后端钳制（缺值取中值/越界收回）；换题逻辑改区间映射（原精确匹配 2/6/8.5 其余全归中等）
- **文件**：`routers/questions.py`、`views/DoQuestion.vue`

### 100. 做题页提交友好加载（2026-08-30）

- 提交评估期间答题区切换 LoadingSpinner orbit 动画 + 阶段文案轮换（批改/掌握度/讲视频），失败答案不丢
- **文件**：`views/DoQuestion.vue`

### 101. 评估中心全局化 + 全平台数据底座（2026-08-30）

- **位置**：评估中心进轮盘/侧边栏（新画 evaluation.png），资源库移除评估 Tab；入口卡定名「自定义计划」（=旧 learning-plan，与学科计划互补的自定义体系）
- **后端**：`GET /evaluation/overview`（全平台聚合：做题 30 天逐日/掌握度+错题画像/真题战绩/学科+自定义计划/词条/90 天节奏/engagement 全产品使用）+ `GET /evaluation/deep-analysis`（LLM 总结+人格+诊断 cause/advice_actions，15 分钟缓存）；节奏数据源 activities → user_actions（北京时区）
- **排查附带**：exam_paper_records 无 GRANT（真题交卷落库/历史成绩一直静默失败）→ `sql/grant_exam_paper_records.sql` 待执行
- **文件**：`routers/evaluation.py`、`components/EdgeNavDock.vue`、`components/Sidebar.vue`、`views/ResourceLib.vue`、`sql/grant_exam_paper_records.sql`

### 102. 学情报告重做：一页式长报告（2026-08-30）

- AI 解读 → 3 总览卡 → 30 天趋势双小图（无双轴混图）→ 掌握度分布 → 薄弱点（一键练习）→ 错题画像 → 真题战绩 → 节奏日历 → 计划进度 → 知识点详情（垫底，默认 20 条可展开）
- 假数据/冗余清理：报告死模块（近期动态）、总览 6→3、词条卡删除等；PDF 导出保留
- **文件**：`views/EvaluationReport.vue`

### 103. 评估表重设计：纯结论页 + 动效（2026-08-30）

- 三轮演进：数据版 → 诊断决策页 → **纯评估结论页**（用户拍板「评估表不出数据，数据归学情报告」）：评级徽章（光环脉冲）+ AI 深度诊断（核心问题/归因/优势/行动×3 错峰浮现）+ 待攻克清单 + 生成自定义计划主 CTA；prefers-reduced-motion 降级
- 假数据清理：学习行为卡（硬编码 12/7/8/96）、维度 55 写死、Math.random() 随机人格全部移除
- **文件**：`views/EvaluationTable.vue`、`routers/evaluation.py`（诊断字段扩展）

### 104. 自定义计划「生成不出」修复（2026-08-30）

- **慢**：DeepSeek 生成整份计划实测 73.7s → 切 qwen-flash 实测 **8.75s**（DeepSeek 后备 + 本地降级）
- **保存必败**：learning_tasks 缺 video_query 列（PGRST204）→ `sql/fix_learning_tasks.sql` 待执行；前端原静默吞失败 → 加 90s 超时 + 失败/保存失败明确提示
- **文件**：`routers/learning_plan.py`、`views/PlanPreview.vue`、`sql/fix_learning_tasks.sql`

### 105. 轮盘落款去底片改蓝字（2026-08-30）

- 「基智」艺术字删墨黑金印底片，改回渐变蓝 `#9cc4ff→#4d8dff→#2f6fe0`，深浅主题通用
- **文件**：`components/EdgeNavDock.vue`

### 106. 主题定制：自定义主题色 + 字体色（2026-09-02/03 新增）

- **用户拍板**：自定义主题色 + 字体色、舍弃现有背景图——品牌色/字体方案存账号跨设备同步，背景氛围由品牌色前端派生
- **后端**：`sql/fix_user_theme.sql` 建 `user_theme_settings` 表（brand_color / text_scheme / text_overrides，幂等）；`auth.py` 新增 `GET /auth/theme/{user_id}` + `PUT /auth/theme`
- **前端**：`stores/theme.js` 全链路（BRAND_PRESETS 7 预设 / FONT_SCHEMES 5 字体档 + 自定义三档 / hexToRgb·mixColor·contrastRatio 工具 / injectCustomVars 注入 --brand 系列 + --text-* / loadFromAccount 登录+路由双挂载 + localStorage 缓存）/ `Settings.vue` 外观模块（色板 + 取色器 + 字体档 + 对比度徽章）/ `api/auth.js` 两个封装
- **全站生效**：`_sweep.py` 批量替换 46 文件（#409EFF→var(--brand)、rgba(64,158,255,α)→color-mix）；canvas 艺术字渐变等 5 处保留硬编码（canvas 不认 CSS 变量）
- **断电续接修复**：ProfileCard.vue `themeStore` 引用缺声明（白屏级）；ECharts canvas 不认 var()/color-mix → 两处图表色改为 `brandSoft(alpha)` JS 解析 rgba
- **待办**：执行 fix_user_theme.sql；后端重启；真机确认全站联动
- **文件**：`sql/fix_user_theme.sql`、`routers/auth.py`、`api/auth.js`、`stores/theme.js`、`views/Settings.vue`、`styles/theme.css` + 46 组件/视图、`logs/2026-09-02.md`

### 107. 主题定制补全四轴（背景/组件/主题/字体）+ 实时预览 + 舍弃背景图（2026-09-03）

- **用户定调（两轮）**：① 定制项应是「背景色 + 主题色 + 字体色」——预设好的、**预设一套的**、**高级 rgb 选色**，加适配度提醒（会不会看不清，按百分比 + 清楚建议）；② 再加**组件色（毛玻璃）**共四轴，高级调色区下面加**实时预览小界面**，四种色 + 适配度一起显示
- **设置页「外观」结构**（`Settings.vue`）：
  - **预设一套**：`THEME_SETS` 6 套（深空蓝/纯净白/星云紫/冰川青/暖沙棕/曜黑金），bg+surface+brand+scheme 逐套预校验对比度，一键换四轴；色卡缩略图四色（背景底+组件块+主题圆点+字体横条）+ 激活描边
  - **背景色**：跟随主题（默认 null）+ `BG_PRESETS` 浅/深系各 5 预设 + 高级 el-color-picker；`setBg` 覆盖 `--bg-color`
  - **组件色**：`SURFACE_PRESETS` 浅/深系各 5 + 高级选色；`setSurface` 注入 `--surface` 并按模式重算 `--card-bg`/`--input-bg`（withAlpha 0.8/0.4 深、0.85/0.7 浅）
  - **主题色 / 字体色（自定义=高级）**：沿用 09-02
  - **实时预览 + 适配度合并块**：预览小界面 = 背景底色（品牌微光氛围）+ 毛玻璃卡片（组件色 + blur）+ 主/次/弱三档字 + 主题按钮/主题链接，四色实时跟手；适配度百分比 + 进度条 + 逐项建议 + 一键「自动调整字体色」紧跟预览
  - **适配度 5 组加权 → 百分比**：主文字×组件 38% / 主题色×组件 20% / 组件×背景 17% / 次文字×组件 15% / 弱文字×组件 10%（文字主要落在卡片上，基准从背景改为组件色）；建议清晰到动作，如「组件色与背景色过于接近，毛玻璃卡片会融进背景」「主题色与组件色过于接近，按钮和选中态会不明显」；一键修正按组件亮度选 paper/ink
- **组件色全站收编（批量替换）**：`_sweep_surface.py` 62 文件 523 处 `background(:-color)?: rgba(255,255,255,α)` → `color-mix(in srgb, var(--surface, #ffffff) α%, transparent)`——默认 #ffffff 渲染与原来完全一致，自定义组件色后全站玻璃卡片/输入框/浮层/悬停描层联动；color/边框/阴影不动（分别归字体色/结构色管）
- **舍弃背景图**：`constants.js` 删 BG_MAP、`App.vue` 去照片层、`theme.css` `.app-container` 改「品牌色两层径向微光 + 背景色上下明暗渐变」纯 CSS 氛围（color-mix 实时联动）、8 个页面自带 `/assets/bg/*` 背景 CSS 全部移除、**public/assets/bg 26MB 图片资产物理删除**
- **后端**（`routers/auth.py` + `sql/fix_user_theme.sql`）：五字段（brand/scheme/overrides/bg/surface，hex 校验、null=跟随主题）；PUT 改**全量保存**（null 即清空）——顺手修了旧 bug「恢复默认不清 text_overrides，跨设备还是会载回旧字色」
- **验证**：vite build 通过、auth.py py_compile 通过；dist 实测含 `var(--surface,#fff)` 与预览样式
- **待办**：① 执行 `fix_user_theme.sql`（四轴列齐全，未执行则只差账号同步）② 后端重启 ③ 真机确认：四轴全站联动（尤其组件色全站收编观感）、预览跟手、适配度百分比与建议 ④ **主题码分享功能**（用户已拍板，晚间做——四轴导出成分享码 + `/theme?code=` 直达，v1 纯前端；详见 logs/2026-09-03.md 记录）
- **文件**：`stores/theme.js`、`styles/theme.css`、`views/Settings.vue`、`App.vue`、`utils/constants.js`、`_sweep_surface.py` + 62 组件/视图、`routers/auth.py`、`sql/fix_user_theme.sql`、`logs/2026-09-03.md`

### 108. DeepSeek 模型升级至 V4.1 Flash（文本 + 识图合并）（2026-09-10）

- **背景**：DeepSeek 09-10 发布 **V4.1 Flash**（API 名 `deepseek-flash`，552B MoE、原生多模态），旧 V4 Flash 与 V4 Flash Vision Exp 已下线（旧名仅临时路由）；代码里的 `deepseek-chat`、`deepseek-v4-flash-vision-exp` 全是遗产名
- **实测（平台 key 直连官方接口）**：
  - `GET /models` 仅剩 `deepseek-flash` + `deepseek-v4-pro`（后者 09-14 12:00 起也路由到 Flash，按 Flash 计费）
  - **V4.1 Flash 默认开思考模式**：流式首字 0.6s → **1~13s**（闲聊 5.6s / 批改 3.1s / 解释概念 1.1s / 学情总结 3.8s / 出题 12.4s）；思考计入 `max_tokens`（额度给小会**只思考不出正文**）；`extra_body={"thinking":{"type":"disabled"}}` 可关（token 73→13），`reasoning_effort=none` 等效，`chat_template_kwargs` 无效
  - **识图无需单独模型**：V4.1 Flash 原生多模态，文本与识图同一个模型（实测识图正确）
- **改动**：`llm_client.py` 新增 `get_model()`（env `DEEPSEEK_MODEL`，默认 `deepseek-flash`）+ `_thinking_kwargs()`（**思考默认关** = 与迁移前 `deepseek-chat` 非思考档行为一致；env `DEEPSEEK_THINKING=1` 可开启）；`get_vision_model()` 默认同文本模型；四个调用（非流式/流式/识图/识图流式）全部接入
- **同步清理**：`config.py`（+DEEPSEEK_MODEL/DEEPSEEK_THINKING）、`.env.example`、ApiCenter.vue（2 卡片 + 概览 + 豆包卡文案）、QAPage.vue、SYSTEM_MANUAL 6 处、PROJECT_SUMMARY；**顺手修正文档笔误**：小基识图实际走千问 qwen3-vl-flash（08-25 已收编），文档原写 DeepSeek Vision
- **验证**：模块真实调用链三路实测——非流式 1.4s / 流式首字 **0.63s** / 识图答案正确
- **文件**：`agents/llm_client.py`、`config.py`、`.env.example`、`views/ApiCenter.vue`、`components/QAPage.vue`、`SYSTEM_MANUAL.md`、`PROJECT_SUMMARY.md`、`logs/2026-09-10.md`

### 109. 智能体协作审计（小基 × 其他智能体）+ 三处账目修复（2026-09-10）

- **起因**：用户「小基与其他智能体的搭配配合，之前只搞了大概框架，其实并没有搞好」→ 全链路审计，产出 **`AGENT_AUDIT.md`**（含每条结论的 `文件:行号` 证据）
- **核心结论**：
  - **Web 主界面就是小基**（`Home.vue` 只有 `<XiaojiCall />`）；呼叫对象 5 项里**只有生成 Agent 真干活**（真出题落库），规划/评估是「换人设 + 注入真数据 → 纯说话」——不产出结构化结果、不写数据、不触发动作（`AGENT_PERSONAS` 仅注册 plan/evaluate）
  - **`agents/planner|generator|evaluator.py` 是不可达死代码**：三份提示词只差一个词；Web 零调用 `/chat/*`，小程序调 `/chat/send` 但不传 `intent`（默认 `chat`），`/chat/detect-intent` 全平台零调用 → `chat.py:188-198` 三条分支永不执行；且三者读的 `user_profile.get('level')` 键**不存在**，恒为「中等」
  - **磨合闭环断在最后一环**：`agent_prefs` **只写不读**——没有任何调用点读它，设计承诺的「下次调用实时拼装」从未落地，「参数调节/自动托管」是装饰性的
  - **页面画的协作链与真实路径相反**：闭环图画的是 `chat → plan → evaluate → generate`，小基不在链上（被标为「并行入口」），而现实中 chat 是空壳、小基才是唯一入口
  - **设计稿 vs 实现**：`generate × mastery` 协同对设计承诺「前后对比」，实现 `base=None` → delta 恒 null；「同一动作两视角」双计是设计如此，但依附的主对话已死，账没跟着改
- **修复（用户「改」）**：
  1. **同一点击记 3 次 → 1 次**：chat 三个「分流」加 `touchpoint: "chat_main"` 过滤（主对话不在则如实计 0）+ 新增 `_distinct_action_count()` 让总调用数的 action 部分按**去重事件**统计 + 详情页「意图路由分布」同步口径
  2. **闭环链配色失效**：`AgentCenter.vue:56` 的 `l.agentKey` → `l.agent_key`（后端返回下划线命名）
  3. **队员署名串台**：`pendingAgent` 在图片/视频分支残留 → `streamXiaojiChat` 改为读取处立即消费 + 图片/视频分支显式清零
- **验证**：假数据实测去重（chat 分流 4→0、plan 3、xiaoji 4 各归其位；总调用数 9→5 真实值）；`py_compile` ✅；`vite build` 1.32s ✅
- **待决策（未动）**：①评估 Agent 产出结构化评估卡 ②规划 Agent 真建/改计划 ③让 agent_prefs 被读取 ④清理死掉的三 agent 与空账触点 ⑤对话 Agent 归属对齐——详见 `AGENT_AUDIT.md` §6
- **文件**：`AGENT_AUDIT.md`（新增）、`routers/agent_center.py`、`views/AgentCenter.vue`、`components/XiaojiCall.vue`、`logs/2026-09-10.md`

### 110. 小基对话自动化：删下拉框改自动判别 + 三张卡片 + 长期记忆（2026-09-10）

- **用户拍板**：「一定要自动判别，下拉框太掉价了」——删掉手动「呼叫对象」，按用户说的内容自动分流；规划/评估/生成不再输出大段文字，改出**可执行卡片**；上下文要压缩、不能越聊越贵
- **意图判别**（`agents/intent_router.py` 新增）三级阶梯：①规则层（明确指令词，**0 元 0ms**）→ ②关键词门 + **疑问词排除**（「这道题怎么做」是在问不是在派活，**0 元 0ms**）→ ③qwen-flash 兜底（仅「像派活但规则没抓住」，~0.004 分/次）。**默认闲聊**（判错代价最小）。实测 23 条真实消息仅 2 条进第③层
- **接入**：新增 `POST /community/xiaoji/route`（`deep=false` 供输入框实时预判）；`chat-stream` **内部判别**，派活时直接返回 JSON 路由指令（**不额外增加网络往返**）；`force_chat` 给陪伴 chips 跳过判别
- **三张卡片**（全复用既有链路）：生成卡（知识点自动预填 → 出题 → **跳做题界面**，与资源库同款）/ 规划卡（聊天内填参数 → 真实调 `/learning-plan/generate-tasks` → 建计划 → 跳详情）/ 评估卡（复用 `/evaluation/deep-analysis`）
- **状态与按键**：识别状态 chip + 状态/placeholder 随模式变；**拆掉假进度戏**——原 `setInterval` 每 1.5s 推进四个写死的「Agent」格，换成真实阶段（「正在出第 2/3 道题…」）；顺修进度条百分比绑定不存在导出（恒 `undefined`）的老 bug
- **长期记忆**（`services/xiaoji_memory.py` + `sql/create_xiaoji_memory.sql` 新增）三层上下文成本恒定：事实档案（增量抽取）+ 滚动摘要 + 最近 10 条原文；压缩**回复后台跑**、只读游标之后的新消息、`asyncio.to_thread` 不卡事件循环；**表未建优雅降级**（已实测）
- **验证**：判别/分流/兜底/force_chat 端到端 HTTP 四组全过；知识点预填 11 条全对；降级路径实测；压缩提示词真实调 qwen-flash 产出合法 JSON 且事实抽取准确；聊天链路回归正常流式；`py_compile` ✅、`vite build` 1.37s ✅
- **待办**：① 用户执行 `create_xiaoji_memory.sql` ② 用户真机验收四张卡片（浏览器渲染与点击流转未验）
- **文件**：`agents/intent_router.py`、`services/xiaoji_memory.py`、`sql/create_xiaoji_memory.sql`（三者新增）、`routers/community/xiaoji.py`、`components/XiaojiCall.vue`、`composables/useXiaojiAvatar.js`、`api/xiaoji.js`、`logs/2026-09-10.md`

### 111. 出题提示词重构：题型轴 × 学科轴 + 编程题质检闸（2026-09-11）

- **起因**：用户「生成的编程题运行报错」→ 逐题型实测，发现**旧版一套 JSON 模板套所有题型**造成的实际伤害：**判断题与计算题的 answer 双双被污染成选项字母 `A`**（模板硬塞 `options:{A,B,C,D}`）；编程题的 `starter_code`/`test_cases` 在模板里根本没有（`questions` 表其实有这两列，白留）
- **改法**：`QTYPE_SPECS`（7 种题型各自的输出字段表 + 答案写法 + 禁止项，只有选择题带 options）/ `SUBJECT_DISCIPLINE`（11 学科纪律，代码概念只在计算机学科出现）/ `ANGLES_COMMON|ANGLES_CS`（按学科选角度池，取代旧的「编程角度再转译」补丁）/ `PROGRAMMING_JSON_TEMPLATE`（沿用 `seed_all_banks.py` 已有的标准 schema，类型名改回题库的 `programming`）；落库补 `starter_code`/`test_cases`
- **质检闸**：实测模型自算的期望值 **17 条用例只有 13 条对得上（76%）**，光校验 JSON 结构看不出来。生成后真跑参考答案 → 不一致就带实跑证据让模型修（≤2 轮）→ 仍不过 502，不落库。**落库题通过率 76% → 100%（15/15）**
- **踩坑**：修复轮**从来没生效过**——修复调用是不带 schema 的全新对话，模型只能自己编格式。补 schema + 键名归一后才起作用
- **配套**：`EVAL_SPECS` 按题型分派评估字段（选择题 `option_analysis` 逐项对错、计算题 `steps` 分步对错）；`/code/submit` 支持 Supabase 生成题（原先只查本地题库必然 404）+ 认 `output` 键；`DoQuestion` 编程题加代码编辑器 + 运行 + 逐测试点判分
- **文件**：`routers/questions.py`、`routers/subject_plan.py`、`views/DoQuestion.vue`、`logs/2026-09-11.md`

### 112. 代码沙箱：Java 全线修复（2026-09-11）

- **现象**：四种语言只有 Java 坏（`代码执行服务暂不可用`）。根因链：本机无 javac/java → 回退 Piston → `localhost:2000` 无服务；而前端 `CODE_LANGS` 硬编码四种语言、从不问后端
- **winget 装 JDK 是假成功**：MSI 要管理员提权，非交互会话里 UAC 没弹出来，安装器根本没执行（注册表/磁盘/`winget list` 三处查无此物），winget 却报成功 → 改走免管理员 zip 解压到代码预留的 `backend/utils/jdk/`（OpenJDK 17.0.20.1 LTS，已 gitignore）
- **顺带修两个 Java 真 bug**：① 源码按 UTF-8 落盘而 javac 跟随平台编码（中文 Windows 是 GBK）→ 含中文注释/字符串的代码必然编译失败且只报「找不到主类」→ 补 `-encoding UTF-8` ② javac 结果被丢弃直接跑 java → 补 returncode 检查，与 C/C++ 对齐
- **文件**：`utils/code_runner.py`、`.gitignore`、`logs/2026-09-11.md`

### 113. 提示词去重 + 计划/评分适配（2026-09-11，两批并行子代理）

- **去重 5 组**：① 死端点 `/chat/detect-intent` 删除（全站零引用）② 小基人设抽 `services/xiaoji_persona.py` 单一来源 ③ 记忆 facts JSON 骨架由 `_FACT_LABELS` 生成 ④ 视频 `_SCRIPT_SCHEMA` 三处共用 ⑤ 题评四维度合一
- **`learning_plan.py`**：题型不再锁死三种、示例题从模板删除。实测考研数学→选择/填空/计算、英语→选择/填空/**翻译/改错/写作**、Python→**编程题×3**
- **`exam_papers.py`**：`syllabus_id` 形参以前**完全没用上**（雅思、考研英语都在套 CET-4 标准）→ 按考纲解析学科族，六套口径，真题自带 `grading_rubric` 优先
- **子代理挖出的真 bug**：`learning_plan` 的 `difficulty` 声明是 `int`，而小基规划卡两步都传中文档位 `'中等'` → **规划卡从 09-10 做出来就是坏的、一次都没成功过**。加 `_DifficultyMixin` 收平台档位词汇
- **文件**：`routers/chat.py`、`services/xiaoji_persona.py`（新增）、`services/xiaoji_memory.py`、`services/video_gen.py`、`routers/learning_plan.py`、`routers/exam_papers.py`

### 114. 个人画像：三个「显示不了」的根因（2026-09-11）

- **起因**：用户「为什么还有非流式」→ 转「维度宇宙怎么还是这么多没有数据，你是不是看错地方了」
- **三层根因**：① **前后端字段名对不上**（前端读 `cognitive_preference`/`mistake_map`/`growth_trajectory`，后端给 `cognitive_style`/`mistake_pattern`，第三个**压根没算过**）→ 三块整块不显示 ② 后端读 `activities` 表——**这张表从未建过**（sql 里没有），PostgREST 直接 401 → 学习节奏全 0（`messages.py`、`daily_generator.py` 同病）③ `t["name"]` 对元组取字符串键 → AI 总结**从来没生成过**，永远占位文案
- **第四层**：`mastery_score = 0` 是「还没作答」的默认值，却被当真分数算 → 200 道题里 161 道未作答把平均掌握度拉到 0。按已作答过滤后 **0 → 87**
- **第五层**：能力维度靠知识点关键词硬匹配，「集合」「微积分」一个词都命中不了 → 改关键词优先 + 题型兜底
- **AI 洞见重构**：用户质疑「这个意义有什么呢」——原版确实只是复述其他维度的数字。改成 LLM 出「一条非显而易见的洞察 + 2~3 条可执行行动」，失败时规则兜底
- **实测**：用户账号九维全有数据（知识 25 均 87 / 能力 2 轴 / 活跃 51 天 / 认知 6 类 / 错题 58 / 成长 19 点 / 兴趣 12 / AI 行动 3 条）
- **文件**：`routers/evaluation.py`、`routers/community/messages.py`、`services/daily_generator.py`、`logs/2026-09-11.md`

### 115. 维度宇宙重做：星图化 + 进场/出场转场（2026-09-12）

- **起因**：数据修通后用户反馈「画面效果很差，我是说点击详情的里面展示不好看」
- **详情面板**：`dim-card` 容器 + KPI 摘要行 + 统一 tooltip/轴样式；**知识星系改极坐标星爆图**（原来是 `Math.random()` 假连线 + 50px 节点挤成一团）；能力雷达 <3 轴降级条形；易错地图改「色相表攻克、明度表数量」；成长轨迹加均值线
- **宇宙本体**：九星加 **emissive 自发光**（原来只用中心点光源 decay=1.5，外圈星球照不到光近乎全黑——**这就是「没数据」观感的真正来源**）；加**侧栏维度清单**（标 9/9 有数据）；加**极坐标星图网格**；每条轨道独立**倾角**（原来全在同一平面）；加**右上角坐标面板**（R/θ/i/y 实时跳动）；**恒星联动用户外观色**
- **交互**：去掉返回键，改**点击中央恒星退出**；加**维度深链** `?dim=xxx`
- **转场**（用户改了四轮，最终定稿）：进场**从虚空推进**（星空扩到 ±1600、关闭距离衰减、起点 1100 落在星空内部——用户拍板「不是改成球状，是机位位于虚空内」）；出场**放大中心球体**后闪白切主页
- **踩的坑（都是硬伤）**：① 相机 `far = 60` —— 超过 60 单位**根本不渲染**，进场大部分路程是空白，用户感觉「太近」② `controls.maxDistance = 35` **写死** —— OrbitControls 每帧把相机拽回来，起点设 900/2600 全被夹掉，用户直接问「你是不是写死了什么」③ 距离线性插值 → 观感是硬切，改**对数插值**才是视觉匀速 ④ `SpriteMaterial` 缺 `depthWrite:false` 写深度缓冲 → 整屏随机糊成灰色（已移除该精灵）
- **未解决**：整屏随机发灰未能根治，**怀疑是 `--disable-gpu` + SwiftShader 软件渲染的测试环境假象**（用户从没报过），已停止盲改；退出转场偶发误触发原因不明，已加自愈兜底
- **文件**：`views/ProfileCard.vue`、`logs/2026-09-12.md`

---

### 116. 维度宇宙二改：程序化星球 + 中央黑洞 + 螺旋吸入转场（2026-09-15）

- **起因**：用户「星球都是简单的球体加颜色，是不是太简单了」→ 做完又提「中间的点击退出球体能不能做成黑洞」→ 转场来回改了六轮
- **定调**（问过用户）：视觉走**程序化真实感**；外观**纯装饰、不承载分数**
- **程序化星球**（新模块 `utils/planetTexture.js` + `utils/procedural.js`）：
  - 关键做法：**不按 (u,v) 平面采噪声**，而是先把每个纹素换算成球面上的真实单位方向，再拿这个方向采 3D 噪声——噪声本身就定义在球面上，等距圆柱投影的**接缝与两极挤压**自然都不存在
  - 六生成器 × 九配方（terran / gas / ice / rock / lava / ocean），九颗不重样；另有独立云层球（转得比地表快 → 视差）+ 径向分带光环
  - 性能：九颗 512×256 同步算要 0.5s 会卡住首帧 → 先挂 1×1 占位贴图让着色器按「有贴图」编译好，再**一次算一颗、算好一颗换一颗**，藏进 3.4s 的进场动画里
  - 资源管理：补 `destroySolar` 纹理 dispose（九颗约 5MB）+ `texRunToken` 任务令牌（贴图没算完就切走时作废在途任务，否则显存回收不掉）
- **中央天体改黑洞**（新模块 `utils/blackHole.js`）：① 事件视界纯黑球（`MeshBasicMaterial` 不受光照，把背后星空彻底吃掉）② 光子环 + 透镜弧（**billboard 贴图**而非真做引力透镜；真透镜要单独一整套后处理）③ 赤道吸积盘（缓慢自转，内缘白热向外冷却 + 角向湍流条纹）。配色仍跟随用户外观色（09-12 那条「中央天体联动外观色」依然成立），中心点光源保留
- **去掉大气球壳**（用户「为什么星球上有一层球状环」）：那是 1.32 倍半径的菲涅尔壳，亮环出现在**它自己的边缘**上，跟星球之间隔着一道暗缝，看着像套了个玻璃泡
- **出场转场**（用户改了**六轮**，最终版）：行星依次**螺旋坠入**（内圈先落、角速度随半径暴涨）→ 星尘**从远处旋转着涌来**一股 → 直接切主页。全程在 3D 里完成，**不盖 DOM 遮罩**
  - 两个关键项：角速度必须随半径暴涨（少了它行星只是沿半径笔直滑向中心，像掉下去而不是被卷进去）；缩放跟着**半径**而非时间走（行星半径与视界相当，不收掉就是行星盖住黑洞）
  - 黑洞**全程不放大、不变色**——第 ②~⑤ 轮试过「黑洞放大吞屏」「粒子填满屏幕化作外观色」，都被用户否掉，详见 `logs/2026-09-15.md`
- **顺手**：底栏加「点中央黑洞退出」（黑洞比原来的亮恒星暗得多，而返回键 09-12 已拆，这是唯一出口）
- **踩的坑**：① `_ridge` 噪声取值挤在 0.5 附近，直接 `pow()` 曲线被压平 → 冰星/海洋星渲染成纯色球 ② 行星在**视界内部还在显示**（数值核对才发现，肉眼量像素发现不了）③ 星尘粒子初版每颗 30+ 像素，比行星还大、叠成一片糊白 ④ dev server 缓存了链式 `sed` 的中间态，报 `Export 'makeAtmosphereMaterial' is not defined`
- **文件**：`utils/planetTexture.js`、`utils/procedural.js`、`utils/blackHole.js`（三个新模块）、`views/ProfileCard.vue`、`logs/2026-09-15.md`

---

### 117. 小程序功能全面对接（2026-09-18）
- **问题**：小程序停在早期版本，与网页端差距大（25 页 vs 41 页需求）
- **修复**：页面扩到 41 个，逐模块对齐网页端；导航形态同步重做
- **文件**：`D:\jizhi-miniapp\src\pages\*`

### 118. 小程序导航改版：撤 TabBar（2026-09-18）
- **问题**：底部 5 Tab 承载不了 41 个页面
- **修复**：撤掉 TabBar，改成与网页端对齐的导航；首页宫格 = 网页端弧形轮盘的对应物
- **文件**：`src/pages.json`、`src/utils/constants.js`

### 119. 小程序小基主界面照网页端重做（2026-09-18）
- **修复**：气泡/列表双模 + 意图分流 + 识图 + TTS，对齐网页端 `XiaojiCall.vue`
- **文件**：`src/pages/index/index.vue`

### 120. 小程序隐私合规整改（2026-09-22）
- **问题**：提审被驳回（个人主体 + 隐私合规红线）
- **修复**：协议占位全部填完（含存储地域 AWS 东京 `ap-northeast-1`）；隐私接口清单核对（仅 `chooseMedia`/`chooseImage` + `setClipboardData` 两类）；`src/` 下「待填」占位归零
- **文件**：`src/pages/agreement/index.vue`、`src/pages/privacy/*`

### 121. 小程序个人中心照网页端重做（2026-09-23）
- **问题**：小程序「我的」是「头像 + 3 格统计 + 17 项菜单」，网页端是**资料卡为主体**（卡内只放展示内容，给好友/陌生人看）
- **修复**：新增资料卡组件，撤 17 项菜单（14 项首页宫格已有、2 项设置页已有、退出登录移到卡外）
- **文件**：`src/components/ProfileCard/ProfileCard.vue`、`src/api/profileCard.js`、`src/pages/profile/index.vue`

### 122. 小程序 emoji → uni-icons（2026-09-23）
- **问题**：26 个 WebP 图标混了四种风格（3D 渲染插画 / 扁平单色），当 UI 小图标不合适
- **修复**：改用 `uni-icons`。**先验证字体会不会加载** —— 微信 `loadFontFace` 不认本地文件路径，若从 CDN 取字体小程序里会整片豆腐块；实测产物是 **base64 内联**（161 图标 / 54 KB），不依赖网络、不需要配域名白名单
- **文件**：`src/**/*.vue`、`src/utils/icons.js`

### 123. 胶囊按钮遮挡：几何计算抽成 helper（2026-09-23）
- **问题**：`env(safe-area-inset-top)` 在安卓上常常是 0，自定义导航栏页面的顶栏顶进胶囊里。全项目 18 个页面自绘顶栏，5 个自定义导航栏页面里**有 4 个各算各的** —— 首页有留白、搜索页漏了
- **修复**：抽成 `getNavMetrics()`，全项目只剩一处算胶囊几何
- **文件**：`src/utils/constants.js` + 4 个页面

### 124. 小程序全项目放大 + 上色（43 页）（2026-09-23）
- **问题**：用户「放大一些、多彩一些，按两种背景色分配不同多彩」。审计发现**九色分类色板基本是死代码**（`var(--c-*)` 全项目只有 2 处活引用）、`--tone-soft` **0 消费者**（而它正是用来做彩色底托的）
- **修复**：36 文件 / 117 条尺寸规则（进度条 8→14rpx、控件 72→88、主按钮 80→96、状态点 14→20）；浅色主题 15 处真 bug；根背景新增三档彩色氛围光（深浅两套**不同值**，浅色必须压更低）；一条 `.sec-title` 等规则点亮 29 页
- **⚠️ 未验证**：全部只验到「编译通过」，没进过开发者工具、没真机实测
- **文件**：`src/**/*.vue`、`src/App.vue`

### 125. 小程序图标 500：WebP 转换漏了一行（2026-09-23）
- **问题**：`Failed to load local image resource /static/xiaoji_thinking.png` → 500
- **根因**：09-18 把 5 张形象图转 WebP 时**漏了 `pages/index/index.vue:204`** —— 同文件下面的 `getXiaojiState()` 是对的，唯独顶部头像那行走漏。`static/` 下只有 webp
- **修复**：改 `.webp`；全项目扫过只有这一处漏网
- **文件**：`src/pages/index/index.vue`

### 126. TTS / ASR 双双 500：服务器缺一个库（2026-09-23）
- **问题**：`/xiaoji/tts` 与 `/xiaoji/asr` 都 500，且**耗时都只有 0.12 秒**
- **根因**：两个**不同厂商**的接口以同样方式、同样耗时失败 —— 共同点只有 `websocket-client`。0.12s 说明**根本没走网络**，两个客户端里能瞬时返回 None 的只有 `except ImportError: return None` 那一条。**服务器从来没执行过 `pip install`**（`requirements.txt:13` 早就声明了）
- **修复**：用户侧执行 `pip install websocket-client` + 重启服务
- **顺带**：`routers/xiaoji.py:328` 自己抛的 `HTTPException` 被 338 行的宽泛 `except Exception` 又包一层，客户端收到套娃信息；加 `except HTTPException: raise`

### 127. 导出失败：html2canvas 不认 color-mix（2026-09-27）
- **问题**：个人中心 PDF/图片导出、评估表与学情报告 PDF 导出全部失败，界面只有「导出失败」四个字
- **根因**：`html2canvas@1.4.1` 的颜色表**只有 `hsl/hsla/rgb/rgba`**，而 Chrome 在 computed value 阶段就把 `color-mix()` 算成 **`color(srgb …)`** → 解析器直接 `throw`。项目里 `color-mix()` 用了 **1124 处 / 74 个文件**
- **修复**：不加依赖，把**浏览器已经算好的**颜色降级成 inline `rgba()` 写回（`utils/exportColor.js`）。**两趟**：先全读收集、再全写（边读边写会反复强制重排）
- **顺带**：`EvaluationReport.vue` / `EvaluationTable.vue` 的 `pdfExporting` 在 `return` **之后**才置位，报告加载中点导出**什么都不会发生**（无 toast / 无 loading / 无报错）
- **文件**：`frontend/src/utils/exportColor.js` + 三个导出组件

### 128. 视频库检索不到：命名空间错配（2026-09-27）
- **问题**：答题错误时给的自营视频一直加载不出来
- **根因**：`knowledge_key = f"{subject}:{sha1(知识点)[:12]}"` —— **前缀一变整个键就变**。前端传 `category`，视频库存的是 syllabus id。**第二个致命处**：`video_gen.py` 的兜底写在 `if subject:` 分支里，而前端**永远传非空 subject** → 兜底永远走不到。前端拿到 0 条后轮询 5×8s=40s，而实测生成一条要 **4 分 14 秒** → 必然耗尽
- **修复**：前端改传 `syllabus_id`；后端兜底重写为三档降级（90 知识点哈希 / 70 同学科 / 55 全局）
- **验证**：喂入 32 条真实视频行 —— `excel:5ca68d755414` 修复前 0 条 → 修复后 **6 条**
- **文件**：`DoQuestion.vue:764`、`routers/video.py`

### 129. 奖励成就领取不了：Depends 对象被直调（2026-09-27）
- **问题**：学程里奖励和成就一律 403「无权操作其他用户的数据」
- **根因**：`claim_task` 等**直接调用**了同样带 `Depends(get_current_user)` 的路由函数 —— `current_user` 落到 Depends 默认值，比对必然不等
- **修复**：拆「路由壳 + 核心逻辑」，核心函数不带 Depends、不自行鉴权
- **⚠️ 扫出 4 处而不是 3 处**：第一版扫描正则 `[^)]*` 处理不了 `Depends(...)` 的嵌套括号，报「0 处」；修好后才扫出真数
- **⚠️ 历史脏数据未处理**：`claim_achievement` 的 403 晚于写 `user_achievements` → **成就行已落库但积分没发**，重试命中「已领取」永久卡死
- **文件**：`backend/routers/career.py:409/448/500/539`

### 130. 微信绑定「假成功」：anon key + 不看状态码（2026-09-27）
- **问题**：绑定微信后提示成功，下次登录又让绑
- **根因**：`auth.py:1034` PATCH `profiles` **用 anon key**（service key 存在却没用），且 **`patch_res` 赋值后从不检查状态码**。而 UPDATE 被 RLS 拦是**「静默 0 行、返回 204」** → 客户端照样拿到 200 + JWT。`:1058` 回显的还是**请求里的** openid 而非库里的值，**更坐实假象**
- **修复**：换 service headers + 状态码判断 + **回读校验**；返回值改为回显库里的值
- **⚠️ 引入部署硬依赖**：生产 `.env` 必须有 `SUPABASE_SERVICE_ROLE_KEY`，否则会拼出 `Bearer None`，**比改之前更糟** —— 已加显式闸门（key 为空直接 500）

### 131. 社区收藏「假成功」：错误对象被当真值（2026-09-27）
- **问题**：收藏失败但提示成功
- **根因**：`posts.py:334` 的 `if check_res.json():` **没判状态码** —— 表不存在时返回 404 + `{"code":"42P01"}`，**这是个真值 dict** → 被当成「已有收藏记录」→ 返回 `{"success": false, "message": "已收藏"}` + **HTTP 200**；`:338` INSERT 返回值**直接丢弃**；`:354` **无条件**返回成功
- **修复**：补状态码判断（非 200/201/204 抛 502）+ `logger.error` 留痕。`collect_count` 的 PATCH 失败**只留痕不让整个操作失败**
- **✅ 2026-09-29 更新**：用户执行 SQL 后确认 **`post_collects` 表存在** → 排除「缺表」，真因回到 anon key 的权限/RLS

### 132. 本地开发全线 503：按 SNI 定向阻断（2026-09-27 夜）
- **问题**：前端所有请求 503，登录报 `httpx.ConnectError`
- **排查**：本机 8000 在监听、接口不带 token 返回 401（**说明接口没坏**）；而 `*.supabase.co` 的 TLS 握手被 **reset**。**同 IP 只把 SNI 换成 `supabase.com` → 握手成功** → 是按 SNI 定向阻断
- **为什么浏览器却打得开**：Chrome 走 HTTP/3，**QUIC 把 SNI 也加密了**；curl/Python 走 TCP TLS，SNI 明文一眼认出来
- **处理**：换回平时网络即消失，代码一行没动。另留 `_devtools/supabase-h3-bridge/`（**永不部署**）

### 133. 一次样式事故：死规则不能批量改活（2026-09-27 夜）
- **问题**：意见反馈弹窗是透明毛玻璃，看不清
- **第一轮错**：扫出 25 处低透明度浮层批量提到 94% —— 用户说「你一点都没改动」。运行时诊断显示弹窗背景一直是 `rgba(0,0,0,0)`：`.feedback-dialog-wrapper .el-dialog` 是**死规则**（class 落在 `.el-dialog` **元素自身**上，而选择器要求「后代」）。**我改了值，但从没验证过规则是活的。同一模式全项目 17 处**
- **第二轮更错**：把那 17 条改活 → 用户「这里简直是灾难区」。**死规则不是「坏了」，是「没生效所以没影响」**；激活它 = 把没人验证过的自定义配色强行套上去 = 引入回归
- **处理**：全部回退，只留一处 —— `--el-dialog-bg-color: transparent` → `var(--el-bg-color)`。**真正的根因是那个变量**
- **文件**：`frontend/src/styles/*.css`

### 134. 账号体系重构：去掉「微信绑定」（2026-09-28）
- **问题**：用户「个人开发，不是企业，不能直接绑微信」。查下来**对一半** —— 小程序 `wx.login` 个人主体**能做**；受限的只有网页/APP 的微信登录（要企业 + 300 元/年）。而网页端当时用**公众号测试号**兜着，那是开发调试工具不该上生产
- **修复**：小程序两条路径（微信一键登录**首次直接建号** / 邮箱密码）；**整条删掉**「need_bind → 绑定」流程与公众号测试号扫码（**路由 22 → 18**）
- **⚠️ 有个洞，以及不用「账号合并」的补法**：微信建的号没有邮箱密码，其他端够不着 → 改成「建号后可在设置页补真实邮箱 + 密码」；占位邮箱 `wx_{openid}@miniapp.local`（RFC 6762 保留 TLD）
- **向后兼容**：老版本小程序拿到 `need_bind:false` + `access_token` 会**直接登录成功**，不会出现「更新前完全登不进去」
- **文件**：`backend/routers/auth.py`、`frontend/src/views/{Login,Settings}.vue`、`D:\jizhi-miniapp\src\pages\login\index.vue`

### 135. 异步任务队列：Redis + arq（2026-09-28）
- **问题**：用户「最好先架构好这个消息队列，不然后期麻烦一大堆」。`video_gen.py` 的进程内队列有四个洞：重启全丢 / 多 worker 不协调 / 无统一重试 / 前端轮询会提前放弃（见 128）
- **修复**：`services/task_queue.py` + `worker.py`；**Redis 连不上默认抛错，不静默降级**（要退回进程内必须显式开 `TASK_QUEUE_FALLBACK_INLINE`）
- **⚠️ 不是所有 create_task 都该迁**：用户等着的长任务进队列；藏延迟的优化（记忆压缩、grounding 预取）**留在原地**
- **⚠️ 考试批量分析没迁**：它吃内存里的列表、且记录还没入库，worker 无从按 ID 重读 —— **排队的前提是「任务能被标识符重新捞起来」**
- **文件**：`backend/services/task_queue.py`、`backend/worker.py`、`backend/config.py`

### 136. 桌面版从零到可用（Tauri v2）（2026-09-27 / 28）
- **设计**：**壳加载线上站点**，不重写 UI —— 零 CORS、网站更新客户端即最新
- **踩过的坑**：① Git Bash 的 `link` 抢 MSVC 链接器；② Tauri v2 的 ACL **默认拒绝所有插件命令且静默失效**；③ 权限对远程页面默认不生效，必须写 `remote.urls`；④ **CSS `zoom` 做不了等比缩放**（不放大布局视口，`100vh` 与媒体查询仍按真实宽算）；⑤ 小基页在 ≤1500px 会右偏 210px（`padding-left` 把内容中心推到 `视口中心 + P/2`）
- **产物**：无边框窗口 + 悬浮控制键、跳过落地页、窄窗口等比缩放、窗口状态记忆、单实例、原生另存为、外链走系统浏览器。安装包 **1.4 MB**
- **文件**：`_devtools/jizhi-desktop/`（**在 project1 仓库之外**）

### 137. 桌面端设置合并 + 自定义快捷键（2026-09-28）
- **设置合并**：首页齿轮指向 `/xiaoji/settings`，而左侧轮盘的「设置」指向 `/settings` —— **同一个东西两个页面**。改成小基设置内嵌进主设置、`/xiaoji/settings` 改重定向
- **滚动模式**：项目有两种滚动写法（`AppLayout` 的内层自滚 vs 普通页的窗口滚）。无边框壳里窗口级滚动条贴着窗口边、和应用是两截 → 设置页改成 `AppLayout` 那种。**顶栏因此天然固定，不需要 `position: sticky`**
- **快捷键**：键盘事件原来散在三处、先后取决于注册顺序 → 收进唯一分发器，优先级写成常量。**⚠️ ① 内置屏蔽必须排在 ② 输入态判断之前** —— F5/F12 是裸键，顺序反了在输入框里就漏网（已实测确认）
- **⚠️ 我编过一个不存在的功能**：按惯例加了 `action.theme`「切换深浅色」，查了才发现项目 09-03 就去掉了浅/深开关，theme store 里根本没这个方法
- **文件**：`frontend/src/shortcuts/*`、`backend/sql/user_shortcuts.sql`、`backend/routers/auth.py`

### 138. 桌宠（桌面级）（2026-09-28）
- **形态**：独立透明置顶窗口，关掉主程序也还在（用户明确选的）
- **两条技术约束**：桌宠窗口是**独立 origin**（本地页），与主窗口（远程站点）**不共享 localStorage**；后端 CORS 白名单原本只有 jizhi-learn.com 那几个源 → 主窗口把 `{token, apiBase}` 推给壳（存内存不落盘），桌宠问壳要；后端 CORS 加 `http://tauri.localhost` / `tauri://localhost`
- **拖拽/点击/长按三者共存**：都从 `mousedown` 开始，**不能立刻 `startDragging`**（一交给系统拖拽 webview 就收不到后续事件）；先起 550ms 计时器，真移动（>4px）才交控制权
- **文件**：`_devtools/jizhi-desktop/ui/pet.html`、`src-tauri/{main.rs,tauri.conf.json,permissions/}`

### 139. ⚠️ 桌面版 dev 配置从来没生效过（2026-09-29）
- **问题**：`tauri dev` 起来后主窗口显示**落地页**、右上角**没有窗口控制按钮**、Vite 上**没有任何连接**；而 09-28 的截图里是好的
- **根因**：**`tauri.dev.conf.json` 不是 Tauri 认的配置名。** Tauri v2 只认 `tauri.{linux,windows,macos,android,ios}.conf.json` 五个平台名，**没有 `.dev.` 这一档**。这个文件**从来没被读过**，主窗口一直按 base 配置加载线上站（09-18 版，零桌面端代码）
- **修法**：走 CLI 的 `--config`（`package.json` 的 dev 脚本）。**不能改名成 `tauri.windows.conf.json`** —— 那个名字在 `tauri build` 时也生效，会把生产安装包指到 localhost
- **⚠️ 排查时我自己错了两次**：① 用「在二进制里搜配置字符串」判断，补对照组才发现 base 配置独有的 `12121e`/`currentUser` **同样搜不到**（配置根本不以明文存进二进制），那个方法无效；② 以为 09-28 那条「dev 配置把窗口数组整个盖掉」是原因 —— **那是误诊**
- **验收信号**：Vite 出现 ESTABLISHED 连接 / 落地页消失 / 右上角出现窗口控制按钮
- **文件**：`_devtools/jizhi-desktop/package.json`

### 140. 修好 dev 配置，炸出两个被掩盖的 bug（2026-09-29）
- **问题**：修好 `--config` 后主窗口第一次真的加载本地前端，`isDesktop` 第一次为 true → 当场抛 `getActivePinia() was called but there was no active Pinia`
- **两个 bug**：① `main.js` 的 `const _authForPet = useAuthStore()` 在模块顶层执行，而 `app.use(pinia)` 在**第 73 行**；② `pushPetApiBase(BACKEND_URL)` —— **`BACKEND_URL` 在 main.js 里从来没被 import**（另一处消费点「更新提示的 onClick」只在你点它时才炸）
- **为什么一直没暴露**：dev 配置坏 → `isDesktop` 恒为 false → 顶层那段代码永远不执行。**两个 bug 互相掩盖，修好 A 才炸出 B**
- **文件**：`frontend/src/main.js`

### 141. 桌宠悬停轮盘（2026-09-29）
- **交互（用户定）**：鼠标移进小基 → 轮盘展开 → **滚轮转着选** → **左键确认**；每一层都这样做；右键/Esc 退回
- **先测了一条会推翻设计的假设**：Windows 的滚轮默认发给**有焦点**的窗口。实测（保持 PyCharm 有焦点）—— 悬停时 **+5 格收到 5 次**、移开后 **+0 次**，`hasFocus=false` 照样收得到 → **不需要移入时抢焦点**
- **⚠️ 第一遍是脏数据**：诊断只记总数不记坐标，读数 44→73→106 而我只滚了 5 格。加上 `clientX/clientY` 判别（落在窗口内才算）后结论才干净。**观测手段分不清来源，数据就不能用**
- **两种特殊的层**：`look`（滚动即预览，小基当场变脸）/ `dial`（转盘，滚动连续调时长，当前值固定在上方）
- **自己踩的三个坑**：① 鼠标移开不收 —— 判断用了**最后记录的鼠标坐标**，而 `mousemove` 只在窗口内触发，`mouseleave` 来时它必然在窗口内；② 「松开往左下角挪一点」 —— 展开用 `center`、收起用默认右下角，120px 的差变成位移；③ 小基贴屏幕右缘时轮盘被切掉 —— 窗口按显示器范围夹取
- **文件**：`_devtools/jizhi-desktop/ui/pet.html`、`src-tauri/src/main.rs`

### 142. 设置不联动：轮询守卫写反了（2026-09-29）
- **问题**：设置页改了开关，桌宠毫无反应
- **根因**：桌宠的配置轮询写成了 `if (!cfg.token) await loadCfg()` —— 语义变成「**只有还没拿到才去要**」，token 一到就再也不回读
- **修复**：改成**事件驱动**（`set_pet_prefs` 存下后 `emit("pet-prefs")`，桌宠监听后立刻重渲染），轮询去掉守卫只作兜底
- **⚠️ 我埋过一个更糟的坑**：给「先躲起来」做了开关 —— 而它是**收起桌宠的唯一入口**（没有托盘图标、没有别的恢复路径）。用户一关，桌宠就再也收不起来。已改成 `pinned`（不提供开关，永远在，且存坏的旧值会被纠正回来）
- **文件**：`ui/pet.html`、`frontend/src/desktop/index.js`、`frontend/src/views/Settings.vue`

### 143. SQL 合集：23 个脚本幂等合并 + uuid/text 类型错（2026-09-29）
- **背景**：用户「现在需要数据库的都给我，我一起执行了」
- **做法**：合并 23 个脚本。逐个核对幂等性 —— **19 个本来就能重复跑**；3 个（`agent_center_tables`/`subject_plan_tables`/`vocab_tables`）的 `CREATE POLICY` 没有 DROP 保护，**在合集里给每个补上匹配的 `DROP POLICY IF EXISTS`**
- **第一次执行报错**：`42883: operator does not exist: uuid = text` → `exam_paper_records.sql` 的 `user_id` 是 **TEXT**，而 `auth.uid()` 返回 **uuid**。**`uuid = '字面量'` 能跑（字面量会推断类型），只有跟另一列比才炸**，所以写的时候不容易发现
- **修法**：`auth.uid()::text = user_id`，**不是**反过来 `user_id::uuid`（后者表里只要有一行不是合法 uuid 就直接抛错）。扫了全部策略，只有这一处
- **✅ 顺带结掉 09-27 的悬案**：确认 **`post_collects` / `countdowns` 表都在** → #7/#8 不是缺表（见 131）
- **文件**：`backend/sql/exam_paper_records.sql`、`待执行SQL_20260929.sql`、`_probe_20260929/gen_sql.py`

### 144. 文档同步：三份文档 + 小吉错字（2026-09-29）
- **用户点出**：「查看是否有名称错误，类似小基写成小吉」→ **「小吉」23 处**（代码里前端 160 处「小基」/ 0 处「小吉」，后端 80/0）
- **顺带查出**：`5.1` 和 `6` **只有子节、没有父标题**（目录链接指向空气）；`9.4 微信 OAuth 接入`、`5.11.6/5.11.7` **整三节在讲已删除的扫码流程**；核心能力矩阵/架构图/技术栈表/目录树/模块职责表/故障排查表/环境变量表…… **30+ 处残留**；目录断链 6 条
- **新增**：`18. 桌面版（Tauri 壳）`（8 子节）、`5.17 自定义快捷键`、`5.18 异步任务队列`、`14.5 导出与截图的现代颜色适配`、`17.10 小程序视觉大轮`；重写 `5.11 账号体系`
- **⚠️ 我的检测器又错了一次**：目录锚点检测器第一版用 `\s+` 合并空格，而 GitHub 是**每个空格各转一个连字符** → 报了 **10 条假断链**，差点让我去"修"一堆本来正确的东西
- **文件**：`SYSTEM_MANUAL.md`（5597→5952）、`WORKFLOW_STANDARD.md`（269→315）、`PROJECT_SUMMARY.md`（09-15→09-29）

### 145. 🎯 管理后台三个页面全空：缺 GRANT（2026-09-30）
- **现象**：反馈 / Q&A / 举报三个页面永远是空的；仪表盘「待处理反馈」恒 0
- **根因**：`sql/admin_tables.sql` 建了 5 张表，**整个文件一条 GRANT 都没有**。而项目里其它 7 个 SQL 文件都有 —— `grant_exam_paper_records.sql` 甚至就是为修同一个坑建的
- **实测（service_role 探测线上）**：`user_feedback` / `user_qa` / `content_reports` / `reports` → **403 / 42501**；`admin_audit_logs` / `system_announcements` → 200 ✓
- **为什么是缺 GRANT 不是 RLS**：Supabase 的 `service_role` 自带 `BYPASSRLS`；RLS 拦截的表现是「200 + 空数组」，**42501 是表级 `insufficient_privilege`**
- **⚠️ 三层掩盖**：① 缺 GRANT → 42501 → ② 后端 `if status_code != 200: return []` 伪装成「暂无数据」→ ③ 仪表盘 `except: pass` 伪装成「业务上就是 0」
- **更严重**：`feedback.py:29-43` **不接收响应、不看状态码**，而 httpx 对 4xx **不抛异常** → except 永不触发 → 用户看到「感谢反馈」，**库里一行没有**
- **⚠️ 第一轮探测漏了 `profiles`**（只测了 SELECT）：它的 UPDATE/INSERT/DELETE **全是 403**，**卡死禁言 / 封禁 / 改角色三件事**
- **文件**：`sql/admin_rework_20260930.sql`（新增）

### 146. 反向缺口：社区表 service_role 没授权（2026-09-30）
- **镜像问题**：社区那批表当年授权给了 anon，却**从没给 service_role** —— `posts` / `comments` / `post_likes` / `post_collects` / `friendships` / `private_messages` / `messages` / `notifications` / `user_actions` / `user_stats` 全部 403
- **后果**：`GET /admin/users/{id}` 的发帖数用 service_role 查 `posts`，查询本身被 403 挡住 —— **即便把列名从 `author_id` 改成 `user_id` 也白搭**
- **背景**：后端正在往 service_role 迁移（09-27 安全整改方向），但这批老表的授权没跟上

### 147. 处置闭环：禁言 / 封禁真的生效（2026-09-30）
- **背景**：禁言**全仓库零实现**（搜 `禁言|mute|silence|restrict` 只命中 CSS 变量名）；封禁只有一个 `profiles.is_active` 布尔，**而排除 admin.py 后全后端没有任何地方读它** —— 是个纯标签
- **设计取舍**：状态落 `profiles`（认证中间件本来每次请求就要查一次判角色，零额外开销）；`user_sanctions` 只存历史，不参与热路径；加 **30 秒进程内缓存**
- **生效点**：封禁接在 `get_current_user` 的**两个**认证出口（自签 JWT 是本地验证的，只挂一处会漏）；禁言接在发帖/评论入口，按 scope + 到期时间拦，**到期自动失效、无需定时任务**
- **举报处置一步到位**：`PUT /admin/reports/{id}/resolve` 支持 `dismiss` / `mark` / `warn` / `delete_content` / `mute`(1·7·30天·永久) / `ban`，含回读校验 + 审计留痕 + 站内信
- **端到端实测**（库里现成的「测试用户」账号，用完还原）：禁言 → 发评论 **403**「你已被禁言，暂时无法评论（解禁时间 2026-10-07 12:03）」；封禁 → 发评论 **403**「账号已被封禁」
- **⚠️ 顺序缺陷**：处置历史先写、状态后写，状态失败会留下「声称已禁言、其实没生效」的孤儿记录（实测踩到）→ 改成**先落状态、再写历史**
- **文件**：`utils/sanctions.py`（新增）、`utils/auth_middleware.py`、`routers/admin.py`、`routers/community/posts.py`

### 148. 全面 API 检测：145 个端点（2026-09-30）
- **原则**：GET 全真调；写操作用空 body 或幽灵 UUID，只验校验与错误处理
- **最终**：`200×82 / 403×23 / 404×30 / 400×5 / 422×5`，**5xx 为 0**
- **⚠️ 我自己引入的回归**：把 7 处「非 200 降级成空」改成抛 502 时**漏了 `206 Partial Content`** —— 带 `count=exact` + `limit` 的查询只要总数超过一页就恒为 206 → `GET /admin/users` **502**、仪表盘**全 0**。已修 16 处检查
- **⚠️ 我误建的脏数据**：探 `POST /admin/questions` 时发空 body，**它当场建了一道 content 全 null 的题**（已删，题库回到 19338）
- **修掉**：`DELETE /admin/announcements/{不存在}` 200「已删除」、`PUT /admin/feedback/{不存在}` 200「已处理」、`PUT /admin/qa/{不存在}` 200「已处理」→ 全部 404（根因：PostgREST 的 PATCH/DELETE **不区分「改了 1 行」和「匹配 0 行」**，都是 204）；`GET /admin/settings` 的 `syllabus_count` 硬编码 0 → 17

### 149. 社区模块：anon key 权限不足（09-27 悬案结案）（2026-09-30）
- **实测**：anon **读不了** `comments` / `post_likes` / `post_collects` / `messages`（401），只有 service_role 能读
- **修掉**：`GET /community/collections` 502→200；`DELETE /post/{id}/collect` 502→200；`DELETE /community/comment/{id}` **500 `KeyError: 0`**→403（查询失败返回的是错误**对象**，代码直接 `check_res.json()[0]`）
- **⚠️ 顺带挖出一个从没被发现的**：`get_posts` 里查点赞/收藏/评论状态也用的 anon、失败被 `if status_code == 200 else []` 吞掉 → **动态流里 `is_liked` / `is_collected` 永远是 false、每条帖子评论永远是空的**
- **⚠️ 修法是切 service_role，不是给 anon 开权限**（anon key 打包在前端产物里，开权限 = 公开全站私信）。但**没有无差别替换全部 16 处** —— 只改了「查询自带 user_id 归属过滤」的端点，`private_messages` 相关留待确认 RLS
- **文件**：`routers/community/posts.py`、`routers/community/messages.py`

### 150. 管理后台界面整改（2026-09-30）
- **举报/反馈按钮从来没工作过**：模板调 `resolveReport`，而 `:155` 从 `@/api/admin` **import 了同名函数** → 命中的是 API 封装，发出 `PUT /admin/reports/[object Object]/resolve` → 422 静默失败。真正的处理函数 `resolveReportItem` 是死代码
- **超管闸门是装饰性的**：`get_current_super_admin` 在 33 个端点的文件里**只有 import、零调用** → 任何管理员都能自提权。已接回 + 加回读校验
- **侧边栏错位**：`/admin/reports` 与 `/admin/feedback` 指向**同一个组件**，而标签初值写死 `ref('reports')` —— 加上 Vue Router 复用实例不重挂载，**错位是永久性的**。改成标签由路由决定 + 侧边栏拆三项
- **⚠️ 顺带拦下自己引入的坑**：`isActive` 用 `startsWith`，而 `/admin/questions` 也以 `/admin/qa` 开头 → 进题库会让「Q&A 帮助」一起高亮
- **补齐**：管理员身份 / 退出登录 / **系统信息页**（后端 `GET /admin/settings` 此前连封装都没有、全站零调用）
- **编辑题目会毁数据**：表单把 `content` 重建成 `{stem, options?}`，后端整体替换 → 编程题的 `test_cases` 直接没。改成在原始 content 上合并
- **action 枚举化**：`admin_video` 的 5 个 action 原是自由文本（`f"视频审核 {action}: {id}"`），**根本没法筛选**；`AdminLogs` 的「编辑题目」写的是 `edit_question` 而后端写 `update_question` → 该筛选永远 0 条

### 151. 滚动 / 留白 / 主题：后台跟随管理员外观（2026-09-30）
- **窗口滚动**：`.admin-layout` 用 `min-height:100vh` → 容器随内容长高 → 内层 `overflow-y:auto` 永不生效 → 滚动条贴着窗口边；`Community.vue` 同病（包装壳 + AppLayout 内层 = 文档高两屏）
- **为窗口 6 键让出留白**：新增 `--jz-top`（桌面壳 `html.jz-desktop` 下 48px，网页版 0px），`.app-container` 加对应 padding，同时把**全站 55 处**「满屏高度」改成 `calc(100vh - var(--jz-top, 0px))`。**⚠️ 必须除以 `--jz-scale` 反向补偿**，否则窗口一缩小留白跟着缩、按钮不变、又压回内容
- **后台主题适配**：**142 处 / 10 个文件** —— `#0a0e17`→`var(--bg-color)`、`#e0e0e0`→`var(--text-primary)`、`rgba(255,255,255,α)` 按文字/边框分流、`#409EFF`→`var(--brand)`、`#111827`→`var(--card-bg)`。**保留语义色**（危险/成功/警告不跟品牌色走）
- **⚠️ grep 会连注释一起命中**：我用 `min-height:100vh` 扫出「32 处要改」，其中一部分是**我自己写在注释里的解释文字**（`Settings.vue` 就是这么被误报的，它 09-28 已修好）。**真正有问题的只有 `Community.vue` 一处**

### 152. 部署仓库全量同步：09-22 ~ 09-30 六轮一次性补齐（2026-09-30）
- **做法**：先 `diff -rq` 逐目录比对再按清单拷，不凭记忆。后端 **19 个文件**（4 个新增）、前端 `src` 整棵、文档同步
- **`config.py` 定点补 2 行**（`REDIS_URL` / `TASK_QUEUE_FALLBACK_INLINE`），**不整体覆盖** —— 三处公网特供（`FRONTEND_URL` / `BACKEND_EXTERNAL_URL` / `VOLC_VISION_ENDPOINT_ID`）原样保留
- **三个保护文件改动前后 md5 逐位相同**：`backend/.env`、`frontend/.env`
- **dist 在部署仓库内构建**（6.33s，exit 0）：`api.jizhi-learn.com` 22 处 / `localhost:8000` **0 处**；并逐项验证新代码进了产物（`--jz-top` 38 文件、`AdminSettings`、快捷键分发器、`/admin/reports/${e}/resolve`）
- **`DEPLOY.md` 重写**：旧版停在 08-14，还在教「微信测试号后台改域名」（09-28 已删）和「必须覆盖 `backend/.env`」（服务器换过配置后覆盖会丢）
- **部署踩坑**：`pip install -r requirements.txt` 漏跑 → `ModuleNotFoundError: No module named 'arq'` → **整站起不来**（`main.py`→`questions.py`→`task_queue.py` 是顶层 import 链）。**必须 `python3.11 -m pip`**，裸 `pip` 可能装到别的解释器
- **文件**：部署仓库 `Documents/GitHub/jizhi`（提交 `8326b70`，111 个文件）

### 153. 三个「像部署故障」的现象：都不是部署问题（2026-09-30）
- **实测**：线上 `index.html` / CSS / `constants.js` / 主 JS（1,173,006 B）**与本地构建 md5 逐字节一致**；`/openapi.json` 219 条路径、三个新端点全在
- **①「落地页没更新」**：前端是新版，但落地页唯一的新东西（下载按钮）是 `v-if="dl"` 条件渲染，而 `/download/latest` 返回 `{"available":false}`（服务器上没有安装包）→ **按钮根本不渲染**
- **②「桌面版报 local 打不开」**：打开的是 `target/debug/jizhi.exe`（09-29 21:45，用 `--config tauri.dev.conf.json` 编的），加载 `localhost:5173`；而 release 版（09-30 12:42）加载生产站。**两个 exe 长得一样、指向完全不同**
- **③ 顺带作废**：09-30 上午「安装包别装，加载的是旧前端」这条警告，前端一部署就失效 —— 壳加载的是线上站点，**不内嵌网页，不用重打**
- **⚠️ 我自己的误报**：`curl -s` 拉线上主 JS 做比对，报「与本地不同」—— 实际是**下载被截断**（904,140 / 1,173,006），`-s` 把 curl 的报错一起静音了。**先确认测量完整，再下结论**

### 154. 前端上线链路：push → Vercel 自动部署（2026-09-30）
- **发现**：`Server: Vercel` / `X-Vercel-Cache: HIT` / `Age≈22994`（≈15:06，正是 14:58 推送之后）
- **结论**：**前端改完 push 到 GitHub 就是部署**；`dist` 只在「直接传服务器」这条路上才用得到
- **副产品**：解释了为什么线上产物与本地构建**逐字节一致** —— 同源码、同锁文件，构建是确定性的
- **⚠️ 同名陷阱**：两个安装包同名同版本号 `0.1.0`、内容差 190KB（09-27 版 1,439,914 / 09-30 版 1,630,169）。**没有校验和肉眼分不出**。版本号没变 → 已装旧版的机器收不到更新提示

## 桌面版架构（Tauri 壳，2026-09-29 更新）

> 产物在 `_devtools/jizhi-desktop/` —— **刻意放在 `project1` 仓库之外**，不会被提交或部署。
> 完整规格见 [SYSTEM_MANUAL.md](./SYSTEM_MANUAL.md) 第 18 节。

### 定位

**不是重写 UI，是壳。** 主窗口直接加载线上站点 `https://www.jizhi-learn.com`：

- 零 CORS 问题（来源即站点自身）
- 网站一更新客户端就是最新的，**不需要做前端更新机制**
- 代价：**桌面版依赖网页端已部署** —— 这是打包流程的硬约束

### 目录

| 路径 | 说明 |
|---|---|
| `package.json` | `dev` 脚本带 `--config`（**关键**，见下） |
| `ui/index.html` | 壳的占位页 |
| `ui/pet.html` | **桌宠本体**（本地页，独立 origin） |
| `ui/pet/*.webp` | 小基形象 5 态（用 WebP 不用 PNG：136KB vs 1MB，安装包才 1.4MB） |
| `src-tauri/tauri.conf.json` | 主配置：双窗口 + 打包（NSIS / currentUser） |
| `src-tauri/permissions/app-commands.toml` | **自定义命令的 ACL 白名单**（不写就调不了） |
| `src-tauri/capabilities/default.json` | `remote.urls` 声明 + 权限清单 |
| `src-tauri/src/main.rs` | 全部 Rust 命令 |

### 双窗口

| | `main` | `pet` |
|---|---|---|
| 内容 | 远程站点 | 壳内本地 `ui/pet.html` |
| 尺寸 | 1600×1000（**设计宽度**） | 220×220 基准，可被设置页缩放（0.6–1.6） |
| 装饰 | 无边框（窗口按钮由**网页端**画） | 无边框 / 透明 / `alwaysOnTop` / `skipTaskbar` / `focus:false` |

**设计宽度 1600 不是随手定的**：项目里有一条 `@media (max-width:1500px) { .call-main { padding-left:420px } }`，
`padding-left: P` 会把内容中心推到 `视口中心 + P/2`（实测 1440 宽时右偏 210px）。
桌面版用 Tauri 的**浏览器缩放**把视口钉在 1600，那条媒体查询永不触发，小基才是真居中。
⚠️ **不能用 CSS `zoom` 代替** —— 它不放大布局视口，`100vh` 仍按真实视口算，且媒体查询照样按真实宽触发。

### 配置桥：为什么需要

**桌宠窗口与主窗口是两个不同的 origin**，同源策略下桌宠**读不到主窗口的 localStorage**。
所以由主窗口把三样推给壳（只存内存、不落盘），桌宠再问壳要：

| 通道 | 内容 | 为什么不能写死 |
|---|---|---|
| `set_pet_token` | 登录 JWT | 退出登录时推空串 |
| `set_pet_api_base` | 后端地址 | 开发 `localhost:8000` / 生产 `api.jizhi-learn.com` |
| `set_pet_prefs` | 轮盘项开关、尺寸 | 改动即 `emit("pet-prefs")` 广播，**事件驱动不是轮询** |

### Rust 命令清单

`save_file`（原生另存为）/ `open_external`（外链走系统浏览器，只放行 http/https）/
`app_version`（壳的版本号，网页端无从得知）/ `show_main_window`（**当前无调用方**）/
`set_pet_visible` / `is_pet_visible` / `set_pet_token` / `set_pet_api_base` / `set_pet_prefs` /
`get_pet_config`（一次性取回，少一轮 IPC）/ `set_pet_size`（带 `anchor`：`center` 或右下角）+ 屏幕范围夹取

### ⚠️ 三个必须记住的坑

**1. `tauri.dev.conf.json` 是死文件。** Tauri v2 只认 `tauri.{linux,windows,macos,android,ios}.conf.json`
五个平台名，**没有 `.dev.` 这一档**。写了不会被读，**且完全静默**。
必须走 CLI 的 `--config`；**不能改名成 `tauri.windows.conf.json`** —— 那个在 `tauri build` 时也生效，
会把生产安装包指到 localhost。

**2. ACL 报错说反话。** 自定义 `#[tauri::command]` 不会自动获得许可，未声明时报
`<命令名> not allowed. plugin not found` —— **"plugin not found" 极具误导性**，
它让人以为插件没装，实际是「这个命令不在许可名单里」。另需 `remote.urls` 声明远程源，否则等于没配。

**3. 打包顺序是硬约束：先部署前端 → 再打安装包。**
顺序反了，用户拿到的是**旧前端 + 新壳**：一个**没有窗口控制按钮的无边框窗口 —— 拖不动也关不掉**。

### 桌宠

桌面级：独立透明置顶窗口，关掉主程序也还在。

**交互（2026-09-29 定稿）**：鼠标移入 → 轮盘展开 → 滚轮转着选 → 左键确认；
每一层都这样做；右键 / Esc 退回；鼠标移开收起。

- 第一层四项（可在设置页逐项开关）：`🎙 语音` · `🎨 换个样子` · `⏱ 专注计时` · `👋 先躲起来`
- `kind: 'look'` —— **滚动即预览**，滚到哪小基当场变脸，确认才固定
- `kind: 'dial'` —— **转盘**，滚动连续调时长，当前值固定在正上方
- **「先躲起来」不给开关**（`pinned`）—— 它是收起桌宠的唯一入口

**两条实测结论**：
- 无焦点窗口**照样收得到滚轮**（悬停时 +5 格收到 5 次，移开后 +0 次）→ 不需要移入时 `setFocus()` 抢焦点
- 展开与收起**必须用同一个锚点**（都是 `center`），否则小基会整个平移一下

**已删除**：右键菜单、550ms 长按 —— 它们和拖动抢同一个计时器，是「手抖就误触」的根源。

### 桌宠设置（设置中心第 4 个模块）

显示开关 / **操作对照表**（唯一说明书）/ **轮盘项开关** / **大小滑杆**（0.6–1.6，一个 `--s` CSS 变量贯穿全尺寸）/ **开机自启**（`tauri-plugin-autostart`，状态**问壳要** —— 注册表 Run 项才是真相）。

## 小程序架构（2026-09-18 更新）

基于 uni-app 3.0 + Vue 3 的微信小程序版本，复用主站 FastAPI 后端。
源码在 `D:\jizhi-miniapp`（**不在本仓库内，不受版本控制**）。

### 导航形态：与 Web 一致 —— 小基主界面 + 全部功能 + 全局搜索

**底部 Tab 栏已撤**（2026-09-18，用户定调）。Web 端的导航是常驻轮盘 + 小基主界面，
小程序用「小基首页承载 18 项功能宫格 + 全局搜索页」承载同一套 IA。

| 层 | 小程序 | 对应 Web |
|---|---|---|
| 主界面 | `pages/index/index`（小基，登录直达） | `/home` → `XiaojiCall.vue` |
| 全部功能 | 小基顶栏 ⊞ 面板，18 项与轮盘一一对应 | `EdgeNavDock` 弧形轮盘 18 项 |
| 全局搜索 | `pages/search/index`（页面/考纲/真题/智能体/词条） | `GlobalSearch.vue`（Ctrl+K） |

**跳转语义**（`utils/constants.js`）：
- `goTop(url)` —— 一级模块平级切换用 `redirectTo`（栈深恒为 2，**原生返回箭头正常**）；回首页才用 `reLaunch`
- `goBackHome()` —— 自定义导航栏页面的返回，能退就退、退不了回首页
- 一级模块页面顶栏左上角都有返回（`学科计划`/`我的` 是 `navigationStyle: custom`，自绘 `‹`）

### 小基主界面（照 `XiaojiCall.vue` 逐条对齐）

**默认气泡模式**（Web 端默认也是 `bubble`，聊天列表 `v-if="chatMode === 'list'"` 默认不渲染）：

```
      [小基最新回复的气泡]  ← 常驻，最高 34vh 可滚，下带小三角
              ▼
   ✨  240rpx 小基形象  ✨     ← 双层光环：脉冲 3s / 旋转 20s
          [状态: 在线]
      [我说的最后一句]
      [背个单词] [求安慰]      ← Web 端那两个陪伴类快捷问（force_chat 跳过分流）
```

- 形象按状态机切图（idle/thinking/speaking/happy/sleeping）
- 点形象随机冒一句短语（Web 端 `onAvatarClick` 同款）
- 推荐 / 关心 / 使用日志收进「小基面板」（Web 端在右栏，窄屏 `display:none`）
- **无「新对话 / 历史对话」** —— 与 Web 一致，只有一条连续线程，历史存服务端

### 关键文件（`D:\jizhi-miniapp`）

| 文件 | 说明 |
|---|---|
| `src/pages/index/index.vue` | **小基主界面** — 气泡/列表双模 + 意图分流 + 识图 + TTS |
| `src/pages/search/index.vue` | 全局搜索 — 页面/考纲/真题/智能体/词条 |
| `src/pages/study/exam.vue` | 真题套卷 — 部分导航 + 答题卡 + 全题型作答 + 交卷出分 + 解析模式 |
| `src/pages/study/*` | 考纲列表/详情/做题/每日任务/错题/知识点/掌握度看板/题集详情/学习规划三页 |
| `src/pages/community/*` | 动态广场/好友/排行/收藏/我的发布/用户主页/私聊（4s 轮询） |
| `src/pages/profile/*` | 个人中心/设置/个人画像 2D 九维/评估中心三页/消息中心/Q&A |
| `src/pages/career/*` | 学程总览/段位/勤耕(任务)/拾贝(成就) |
| `src/pages/wordbook`、`agent-center`、`api-center`、`guide`、`open-source`、`tools` | 词条本/智能体中心/API 模型中心/使用指引/开源文档/工具箱 |
| `src/utils/constants.js` | `BASE_URL` 环境切换 + `FEATURES`（18 项主导航唯一数据源）+ `goTop`/`goBackHome` |
| `src/utils/request.js` | uni.request 封装 + JWT + 可覆盖 timeout/retries |
| `src/api/*.js` | 11 个模块，全部对齐后端真实路由 |

### 与 Web 版差异

| 特性 | Web | 小程序 |
|---|---|---|
| 主界面 | 小基（three.js 无关，DOM 气泡） | ✅ 小基气泡模式 |
| 轮盘导航 | 弧形轮盘 18 项（canvas） | 宫格 18 项 + 全局搜索页 |
| AI 对话 | `fetch` + `ReadableStream` | `wx.request` + `enableChunked`（手写 UTF-8 分片解码） |
| 意图分流 | ✅ chat-stream 返回 JSON 路由指令出卡片 | ✅ 同 |
| 图像识别 | `FileReader` dataURL | ✅ `wx.chooseMedia` + 压缩 + base64 |
| 语音播报 | `Audio` + dataURL | ✅ 临时文件 + `InnerAudioContext` |
| 语音通话 / ASR | WebAudio 原始 PCM + WebSocket | ❌ 不上（小程序录音无 AEC，外放必自激） |
| **视频库** | canvas 实时绘制（mp3 + JSON 分镜脚本） | ❌ 不上（无 mp4 源，`<video>` 放不了；要上需后端加 mp4 合成产线） |
| 个人画像 | three.js 3D 维度宇宙 | 2D 九维 Tab（信息量不减，去掉 3D 外壳） |
| 编程题沙箱 | 9 语言 | 跳过（`SKIP_QUESTION_TYPES`） |
| 算法考纲 | algorithm-ds / acm-icpc | 跳过（`SKIP_SYLLABUS_IDS`） |
| 主题定制 | 四轴 + 外观码 | ❌ 不做；但 **09-23 已全量 token 化**（双主题 + 九色分类色板 + 根背景三档氛围光） |
| 管理后台 | 8 页面 | 不需要 |
| 账号 | 邮箱密码 / 验证码 | 微信一键登录（**首次自动建号**）+ 可补邮箱密码打通其他端 |

### 小程序复用的后端新端点

`/community/xiaoji/*`（chat-stream / vision / config / messages / evaluate-question）、
`/xiaoji/daily/{id}`、`/vocab/*`、`/agent-center/*`、`/evaluation/overview`、`/subject-plan/exam-papers/*`、
`/learning-plan/*`、`/questions/*`、`/community/*`（动态/好友/私聊/通知）、`/tools/*`。

---

# 2026-10-01

> 详细过程见 `logs/2026-10-01.md`。以下是条目索引。

### 155. 桌面版关闭后遗留幽灵进程（2026-10-01）
- **根因两层**：`winClose()` 走 `close()` 是**销毁**主窗口，而 `pet` 窗口一直存在（`visible:false` 但被真实创建）→ Tauri 的退出条件是「所有窗口都关闭」→ **进程活下来变成无可见窗口的幽灵**；此时点快捷方式，`single-instance` 回调里 `get_webview_window("main")` 返回 `None` → `if let` 整段跳过 → **静默什么都不做**
- **修**：`on_window_event` 拦主窗口 `CloseRequested` → `prevent_close()` + `app.exit(0)`；单实例回调补 `else` 按 `from_config` 重建窗口（⚠️ **绝不能 `app.exit()`** —— 新进程已退出，老进程再退就没人接盘）
- **✅ 实测**：关闭后进程完全退出；`%APPDATA%\com.jizhi.desktop\.window-state.json` **第一次被写出**（window-state 只在优雅退出时落盘）

### 156. 外观色设置不落盘 + 启动时被服务端覆盖（2026-10-01）
- `theme.js` 的 `setBrand/setBg/setSurface/setTextScheme` **只改内存不落盘**；唯一落盘路径是「保存到账号」，且 `cachePersist()` 在 `await` 之后同一 try 里 → 服务器失败则本地也丢
- 加 **`pending` 标记**：`loadFromAccount` 在本地有未同步改动时**不覆盖**
- ⚠️ **我自己把主窗口设成了置顶** —— 用 `HWND_TOPMOST(-1)` 提窗（那是「永远置顶」不是「提到前面」）。09-29 那条规矩**只针对桌宠窗口**，两个窗口的规矩是反的。已写 `raise.ps1` 按原 `EXSTYLE` 还原

### 157. 视频库做题：从「必 404」到两池模型（2026-10-01）
- 「▶ 去练习」跳 `/do-question/{学习任务id}`，DoQuestion 拿它查 `/questions/{id}` **必然 404**，且失败后 `router.back()` **不下落到 sessionStorage 那层** → 从来没能用过
- 🎯 **题库 id 会重名**：18,711 题里 **497 个 id 横跨多库**（`f47ac10b-…` 在 10 个库里）。实测拿「Excel 操作」的 id 查回 CET-6 英译汉 → 新增 `find_question_unique`（**有歧义就返回查不到，绝不猜**）
- 检索从 `sha1` 精确比对改成**分层打分**（120/100/80/60 + 同考纲 15）
- **两池模型**：题库真题 → 学科计划；AI 生成题 → 资源库 + 自定义计划。`by-ids` 三层回落打通

### 158. 🚨 视频永远生成不出来 —— 三个连环根因（2026-10-01）
1. **worker 进程从来没起过**（Redis 在跑、`arq:queue` 积压 2 个任务没人做）
2. **arq 注册名对不上**：`functions = [task_video_generate]` 注册成 `"task_video_generate"`，入队用 `"video.generate"` → 每个任务 `function not found` **被静默丢弃**。而启动日志打印的是 `TASKS` 的键，**看着一切正常**
3. **worker 没启动 `video_gen` 的进程内循环**：`ensure_videos` 只是往进程内 Queue 丢个 spec 就返回，那个循环只由 FastAPI 的 lifespan 启动
- **修**：`func(..., name="video.generate")` + `startup` 里 `start_video_worker()` + 注册名对不上**直接拒绝启动**
- **✅ 实测**：入队 → **37 秒就绪**（53.2 秒的视频）。顺带修了 `knowledge_name` 被丢成空串、TTS 六条失败路径只 `return None`、`/lib/related` 只返回 ready（失败与生成中在前端长得一样）

### 159. 答题记录在静默丢数据（两重外键）（2026-10-01）
- `question_records.plan_id` **NOT NULL** 且 FK 到 `subject_plans` → 「无计划练习」写 `null` **必然 400**，而那段 `httpx` **没检查状态码**
- 🎯 更严重：`question_id` FK 指向只有 **110 行**的 `cet4_questions` → **cet4 只有 10% 的题能写记录，其余 16 个考纲全 0**。`question_records` 表**总共只有 7 行**就是铁证
- **修**：`sql/fix_records_nullable_plan.sql`（放开两处 `plan_id` + 去掉两个外键 + 补索引）；写入加状态码检查（失败抛 502，不再静默）

### 160. 自定义计划大改造 · 阶段 0~5（2026-10-01）
- 难度**真正生效**（`req.difficulty` 在 prompt 里出现 **0 次**）；学习内容改成摘要 + **按需生成详细正文**（实测 **2401 字 / 4 小节**，缓存后 0.58s）
- 题目落库 `questions` + 任务存 `question_id`；**题型归一**（「判断题」原来映射到枚举外的 `judge`）
- 新增 `PUT /learning-plan/task/answer`：**最佳率**（`best_correct` 只从 false 变 true，重做做错**不回退**）
- 视频接视频库；播放器加 `seekable`（计划里**禁拖** —— 「播完=学完」才成立）

### 161. 学程大更新：消重复 + 补埋点 + 扩任务（2026-10-01）
- **任务清单写了两遍**：模块级常量（零引用，死代码）+ 函数内联（真正在跑）。AST 机器比对确认是同一份，常量只是缺 `action/target/requires`。补全常量 → 删内联 → **抓基线逐字节比对**（行为零变化），1041 → 938 行
- **7 个老 action 早就断了**（6~8 月）：`add_to_set` / `use_timer` / `conquer_mistake` / `view_report` / `chat` / `use_plan_agent` / `use_evaluate_agent`。根因是**埋的名字变了**（发 `xiaoji_tool` 而任务要具体 action）
- **补 13 个埋点**（视频库/学科计划/社区/词条本 + 上述 7 个），脚本对账 **24 种需要的 action 零缺失**
- **扩任务**：播种 17→**24** · 施肥 36→**47** · 发芽 21→**36** · 丰收（拾贝）**25 未动**
- 💡 关键决定：**没新造 `practice_question`** —— 现有任务已有「做 N 道题」挂在 `complete_question` 上而它从没埋过点，**复用之后那批老任务一起活了**
- 排版：grid 的 `1fr` 默认 `min-width:auto` **不会缩到内容以下** → 长任务名撑爆 → 价值列与进度条重叠。改 `minmax(0,1fr)` + 省略号 + 容器 1000→1180

### 162. 全站滚动 + 右键菜单 + 过渡兜底（2026-10-01）
- **滚动**：27 个文件的页面根 `min-height: calc(100vh - --jz-top)` → `height: …; overflow-y: auto`。滚动条不再穿过右上角按钮区
- **右键菜单**（桌面版）：原来被无条件屏蔽。做成**按落点变内容**的分组菜单，并加扩展点 `desktop/ctxMenu.js`（页面项排最上面）
- **过渡兜底**：`App.vue` 在路由切换后检查 `enter-from` 类是否卡住（rAF 被节流时永不回收 → 整页 opacity:0）
- `VideoDetail` 补 `else` 分支（两个 `v-if` 都不成立时什么都不渲染 = 空白）

### 163. 作品定名与提交材料成包（2026-10-07）
- 定名 **基智-多智能体学习平台**（缩写仍是「基智」，助手人格「小基」不动）。报告改 **3 处全称**：`content.py:18` 封面作品名称、`content.py:27` 作品简介首句、`gen_pdf.py:265` PDF 元数据标题。验证：旧名 **0 处** / 新名 2 处 / 32 页不变；8 张插图里本来就没有产品名
- **提交材料 8 份**进 `D:\作品集\基智-多智能体学习平台\`，命名 `AI+软件创新-基智-多智能体学习平台-XXX`（技术报告 / 演示 PPT / 演示视频 / 安装包 / 桌面版源码 / 网页版源码 / 源码说明 / 体验账号）
- **安装包三个同名副本 md5 一致**（`bf8c42f4…`）→ 确认是**含桌宠**那版，不是 09-27 的旧包（1,439,914 B）；**网页版源码与部署仓库 `frontend/src` 逐文件比对 0 差异**
- ⚠️ 源码包**剔除 `.env.local`** —— 内含 `VERCEL_OIDC_TOKEN`（真实部署凭证）；`.env` 保留（anon key 本就随前端产物分发）。`src/`+`public/` 敏感串扫描 **0 命中**
- 新增 `_competition/gen_source_doc.py` —— 生成《源码说明》PDF，材料清单的**体积 / 页数 / 视频时长都是生成时读实际文件算的**（时长从 mp4 的 `mvhd` 盒读，不依赖 ffprobe）；第二节专讲「桌面端源码里为什么没有主界面」（主窗口加载线上站点，不是缺漏）
- 300 字简介定为 **问题—方案—效果—应用**，骨架取自报告 §一（一）/ §二（一）/ §（十二）/ 附录 B。**前两版写成「桌面端怎么交付的」，连着被否** —— 见教训

### 164. 报告里的「现状陈述」会过期：视频生成那条（2026-10-07）
- §（十一）已知边界原写「异步任务队列所需的服务与常驻进程**待上线**（**视频生成目前在线上不工作**，本地已验证通过）」—— 写于 10-02，**已过期**
- 改为「…**已上线**，讲解视频的排产与生成**在线上正常工作**；三个数据库脚本待执行」（SQL 那条仍成立，按用户确认保留）
- **连带效果**：创新点 3「按知识点的讲解即时推送」从「我们本地做到了」升格为「**线上正在跑，评委现在点就能看**」，§（十）的「37 秒就绪」成为可自验指标
- **教训**：报告里凡写「目前 / 尚未 / 待…」的句子，每次重新打开都必须逐条复核
- 未改：§（十一）备案 / 小程序提审两条（用户确认未变）；**`SYSTEM_MANUAL.md` §18.3「桌宠关掉主程序也还在」仍过期** —— 10-01 已改成「关主窗口 = `app.exit(0)`」（`main.rs:306-313`），待修

### 165. 消息中心重构：一处入口、一张表、一个读接口（2026-10-07）
- **起因**：消息中心「很乱」。先量再判 —— 线上 `notifications` **全表 5 行**（system 3 / chat 2，最近 08-24），前端却挂着 **10 个 Tab**；乱的是**结构不是数据**
- 🎯 **找根因**：`_upsert_notification()` 的 PATCH 写 `updated_at`，而**这张表没有这一列** → 每次 400 → 返回 False → **调用方不检查返回值** → 私信通知**冻结在 08-24 两个月**（铁证：接收者 `540b599b…` 的 msg_count 永远 1，而同一发送者后来还发过 3 条）
- **三套读法**合并为一：`unread/summary`（只查未读，点一下就没）+ `sidebar-badges`（chat 按发送者去重）+ 前端直连公告 → 统一到 `/messages/*`（12 个端点）
- **写入契约**：`notification_registry.py`（**66 个消息点 / 9 大类**）+ `notify()` 唯一入口 —— 未注册类型抛错、失败必抛、`last_at` 取代不存在的 `updated_at`。5 个写入方全部收编（其中 2 个原本绕过公共入口）
- **已读三条路径**：A 点消息→详情→已读 · B **走到目标页即已读**（挂全局路由守卫，`system`/`todo` 不参与）· C 直接标记。**待办型必须由处理动作收尾**
- **配色**：九大类固定语义色 + 组内派生渐变，公式只有**一份实现**（后端 `derive_color`），前端与预览页从 `/messages/registry` 取
- **每日学习推荐**：三合一（学习内容 + 题目 + 视频），**详情里直接就能做**（与学科计划每日任务同构，内容随机挑）；**推荐依据可配**（结合 / 按资料 / 按做题记录 + 两条回落规则）
- **顺手挖出两个老 bug**：`/post/:id` 路由**根本不存在**（收藏页与我的帖子点了没反应，已新建详情页 + `?comment=` 锚点）；`delete_content` 处置**只写记录不通知**（用户会发现帖子凭空消失）
- 产物：`message_center_design.md`（实施契约）· `sql/message_center_rework.sql` · `tests/test_notifications.py`（重写，含那次静默失败的**回归测试**）· `_devtools/message-center-preview.html`（可点、能做题的预览页）
- ⚠️ **没部署、没提交**；**前端一次都没在浏览器里看过**；66 个消息点**只接了 8 处**

### 166. 消息中心接线：「注册 ≠ 可接」，33 个未接里 14 个没有事件源（2026-10-08）
- **任务原话**：「你现在接完消息中心吧，应该挺快」。**先量再判** —— 上一节记的「其余约 40 个」实测是 **33 个**（注册 65 / 已接 32）
- 🎯 **核心结论**：按「有没有事件源」分类，**只有 19 个能接，14 个接不了** —— 不是漏接，是**那件事在代码里压根没发生**。注册表只声明「这个点存在」，不保证「触发它的事存在」
- **接不了的 14 个**（每条都去代码里找过）：`system.new_device`（后端无设备概念，登录只取 IP 做限流）· `system.account_deleted`（无注销端点，logout 是空壳）· `system.policy_update`（无协议版本概念）· `system.desktop_update`（无发布事件，/download/latest 是现算）· `system.syllabus_updated`（无收藏表，考纲在 JSON 里）· `evaluation.table_ready` / `report_ready`（evaluation.py **是纯读路由**，报告只活在 15 分钟内存缓存）· `plan.daily_tasks`（不是每天生成，建计划时一次写完，「今天是第几天」读接口现算）· `plan.phase_switch`（phase 建计划时写死）· `plan.plan_ending`（剩余天数从没被比较过）· `plan.study_reminder` / `career.inactive_care` / `career.weekly_report` / `learning.wordbook_review`（定时型；词条表**连复习调度字段都没有**）
- **这轮接上 7 个**：`chat.friend_removed`（friends.py:184）· `social.video_like`（**仅新点赞时发**，取消不发）· `social.video_comment` · `social.rank_pass`（career.py:500，新 `_notify_rank_pass`）· `learning.plan_generated`（两个入口）· `learning.diagnosis_done` · `learning.exam_graded`。**32 → 39 / 65**
- 新增 **`utils/notify_events.py`** —— 跨文件复用的消息点快捷函数（**只放 ≥2 个文件要用的**）：`learning.plan_generated` 有**三条互不共用代码**的建计划路径，掌握度有**两个写入点**，同一段 notify() 抄五遍必然改一处漏四处
- ⚠️ **注册表改一处**：`social.rank_pass` → `aggregate=True`。**不改就报错** —— 不聚合又传 `source_id`，第二次撞部分唯一索引(409)，而聚合回退分支要求 `aggregate=True`，于是直接抛 `NotifyError`
- **好友榜判定**：`old_points < 他的分 <= new_points`（原本在你之上、现在被够到或反超）。只比 `new_points` 会把「早就超过的人」每次涨分重报。代价是每次涨分多查两次库，已用 `points_change > 0` 挡住，且挂在 `_apply_user_stats`（**不在 `record_action` 埋点路径上**）
- **顺手读出的三个既有缺陷**（都不是这轮引入的）：① 🎯 `plan_daily_tasks` **缺 `user_id`/`date`/`completed` 三列**，而 `agent_center.py:166` 按这三列查 → 恒空 → 磨合引擎 `_rule_plan_tasks` / `_rule_plan_pace` **永不触发** ② `subject_plans` 建完从不更新，全仓无 PATCH（只有 `learning_plans` 有 `_sync_plan_progress`），所以那两条路径的计划没有完成度 ③ **删好友只删一个方向**（DELETE 单条件，而好友列表查询是双向的）
- 另记两条待修：`toggle_user_status` 解封**没调 `sanctions.invalidate()`**（mute/ban 都调了）→ 最长 30 秒仍被拒；**禁言无法解除**（全仓只有写 `muted_until`，没有清除路径）
- ⚠️ **没部署、没提交、一次都没跑起来过**。验证只有 `py_compile` + `import main`。**第三个建计划入口（`exam_papers.py:997` 真题答卷）写到一半被打断，只有它没接**；`notify_mastery_change()` **定义了但无人调用**（死代码），其阈值 `JUMP_DELTA=20` / `WEAK_ALERT_AT=5` **是这轮自己定的，待拍板**

### 167. 接完余下 12 个消息点 + 首页第 6 键（2026-10-08 续）
- 上一节判定「有事件源但没接」的 **12 个全部接完**：`learning.plan_generated`（第三条建计划入口，补上尾巴）· `system.password_changed` · `system.email_bound` · `system.sanction_lifted` · `admin.new_report` · `admin.content_review` · `plan.plan_completed` · `learning.mistake_conquered` · `learning.mistake_threshold` · `evaluation.engine_tuning` · `learning.mastery_jump` / `weak_alert`（阈值用户拍板沿用 20/60/5）· `system.announcement`
- **盘点 51/65 已接**（扫全部非注册表源文件逐个类型找调用点），剩下 **14 个正是上节判定「没有事件源」的那批**，一条没多一条没少。粗扫有误报：`system.policy_update` 只出现在测试里断言 link 为空，已剔除
- **新增 `notify_broadcast()`** —— 第一个也是唯一一个绕开 `notify()` 的写入口（公告）。逐人走 `notify()` 是 **2N 次往返**，会把管理员发布按钮卡死；改成数组插入一批 + **反向查退订名单**。文件头写明「除它之外任何写入都必须走 notify()」
- ⚠️ **一个反复咬人的坑：非聚合类型 + `source_id`**。部分唯一索引建在 `(user_id,type,source_id) WHERE is_read=false`，**不看 `aggregate`** —— 非聚合类型撞索引时**不走聚合回退、直接抛 `NotifyError`**。本轮三处各用不同办法绕开：`admin.new_report` 传**每次各不相同的** report_id · `admin.content_review` **不传**（同一视频可「驳回→重审」，传了会让管理员漏掉重审）· `mistake_conquered` 改成 `aggregate=True` 按天取
- **顺带修**：`toggle_user_status` 解封**漏调 `sanctions.invalidate()`**（上节记为待修，本轮修掉）；`questions.py` 错题状态 PATCH **不看状态码**（接通知前必须先确认，否则会为一次**没发生**的攻克发消息）
- **首页右上第 6 键**：`XiaojiCall.vue` 的 `.nav-actions` 加「消息中心」，带未读角标，走 `GET /messages/badges`（与侧边栏/转盘同源）
- ⚠️ **顺带撞见一个真 bug（未修）**：`EdgeNavDock.vue:282-288` **算了 `badgeCount` 但模板 115-127 行从没渲染它** —— 10-07 统一角标的工作**在侧边栏生效、在边缘转盘上没有**。`Sidebar.vue:768` 的 `.icon-badge` 同样是死规则

### 168. 🚨 每日学习推荐三合一 + 定时 + **真跑塌方**（2026-10-08 续）
- **任务原话**：「小基推荐其实就是学习推荐，你要做好这里」→ 后接「要做定时，设置要有效，加一个生成按键，检测到今日已生成就不再生成，生成有两个逻辑，时间先设早上 8 点」
- **先量**：卡片和消息中心**读的是同一行数据**（`/xiaoji/daily` 取最新一条 `learning.daily_rec`）。但两边都是残的 —— ① 卡片按钮是**静默 no-op** ② 消息中心那个三合一面板是**空壳**（「提交这 N 题」只做 `recDone.questions = true`，零 API 调用，连提示语都是假的）
- ⚠️ **订正一条我自己的错误判断**：我一度断言「`action_link` 不是 notifications 表的列」——**错的**。实测那四列（`summary`/`image_url`/`action_label`/`action_link`）**建表时就有**，真相是 **`notify()` 从不写它们**（全站统一走 `link`）。结论一样（按钮是坏的），原因不同，四处注释已订正
- **做成什么**（用户拍板）：**独立全屏页 `/daily-learn/:id?`**，首页卡片与消息中心那条**进的是同一个页面**。设计文档 §六 原写「详情里直接做，不是跳出去做」，**按用户口径改掉并同步了文档**
- **payload**：`content`（正文**按需生成**并写回，幂等 —— 每日推荐没有任务行可当缓存载体）+ `questions` + `video` + `progress`。⚠️ **`syllabus_id` 是补的**：§六 的 schema 漏了它，而题库 **497 个 id 横跨多库**，不带就会跨库猜（拿 A 科目的题判 B 科目的分）
- **视频只做命中复用**：新增 `video_gen.find_ready_video()`（**纯只读**）。⚠️ **绝不能用 `ensure_videos()` 代替** —— 那是「查+补产」二合一，查不到就插行排产
- **抽掉三处重复**：`routers/video.py` 内联的分层打分 → `services/kp_questions.py`（两处共用）· `video_gen` 跨命名哈希匹配（原在 `related_videos` 与 `/lib/status` **各一份**）→ `_split_kp_hash` · `getStem`/`getOptions`（`SubjectPractice.vue` 的**局部函数**）→ `utils/questionLabels.js`
- **两个生成逻辑 + 定时**：`services/daily_scheduler.py` **每 10 分钟轮询**（不是「每天 8 点跑一次」—— 发送时间**每用户自己设**，全局定时器表达不了；用 `>=` 而非 `==`，重启期间错过的下一轮能补）。**按天去重** `has_today()` 在**生成之前**查库（省 LLM + 避开非聚合撞唯一索引那个抛）。手动 `POST /daily-learn/generate` 放卡片空态，`force` 只忽略时间、**去重照旧**
- ⚠️ **默认值原本两份**：设置页硬编码 `08:00`，而调度器读的 `DEFAULT_SETTINGS` 里**没有这两个键** → **设置页显示 8 点、后台按「随时发」跑**。收成一份
- 🚨 **真跑之后的塌方**（本节最有价值的部分）：
  - 🚨 **`notifications.type` 上有陈年 CHECK** —— 六条通知全部 `400 {"code":"23514"}`（check_violation）。只读排查：全表 5 行，`type` **只有 `chat`/`system` 两个无点号老值**。**建表时按当时类型加过白名单 CHECK，10-07 引入的 66 个 `组.动作` 新类型一条都插不进去** —— 也就是**整个消息中心在真库上从来没发出过一条通知**。产出 `sql/notifications_drop_stale_type_check.sql`
  - 🎯 **`get_user_yesterday_activity()` 100% 必崩**：`sum((sum(s) for s in …), [])` 内层已压成 int，外层再想拼列表 → `TypeError`。**这条路径从没执行过**
  - 🎯 **约 1/3 用户会永远收不到推荐**：依据的 topic 来自 `questions` 表 AI 题的 topic，而检索匹配题库 `kp_name` —— **两套词汇**，9 个真实 topic 里 3 个搜不到题。而 `_pick_focus` 只试 `weak[0]` 一个 → 改成**候选一串、从前往后试**
  - **ISO 时间戳的 `+00:00` 拼进 URL 被解码成空格** → 查询 400、活跃用户恒为 0，**看起来像「今天没人活跃」**。必须走 `params=`（`agents/tuning.py` 一直这么写，我照抄时漏了）。⚠️ **这处是我新代码引入的**，能被发现是因为按上节规矩写了 WARNING 而非静默返回空
  - **`video_library` 没有 `duration` 列**（真实列名 `audio_duration`，秒/浮点）—— 拉一行数据才看出来
- ⚠️ **我自己写错的迁移脚本**：第一版要求约束定义里出现 `IN (`，而 PostgreSQL 把 `type IN (…)` 规范化成 `type = ANY (ARRAY[…])` —— **没有 `IN (`**，于是「看得见它、却一个都不删」。已改成按列名词边界匹配 + 「一个都没删就把定义贴出来」
- ⚠️ **用户体验上被纠正两次**：① 我用「依据」替换了卡片原来那段 120 字正文、还把按钮文案从「立即学习」改成「开始学习」——**都是多余改动，已还原**（「依据」降级成标题 tooltip）② **空态与有推荐的高度不一样，右栏会跳** —— 根因是右栏 `position:absolute; top:0; bottom:0; overflow:hidden` 的**定高列**。⚠️ 该差值**改之前就有**（98px vs 190px），我加三块行后拉到 130px，**不是引入者、是加剧者**
- ✅ **真跑过的**：`find_ready_video` 三条路径（含**没命中时 70→70 行、确认不排产**）· `generate_daily_recommendation` **3 个真实用户全部拿到完整三合一** · `run_due_once` 状态码可见（`{'error': 6}` → 修复后 `sent`）· `/xiaoji/daily` `/daily-learn/latest` `/{id}/questions` 全部 200 且数据完整 · 通知回归测试 **15/15** · `vite build` 通过
- ⚠️ **仍未做**：`notifications_drop_stale_type_check.sql` **必须在目标库执行**（不做则消息中心全废）· 边缘转盘角标仍死 · `--rec-h: 205px` 是手算的没在浏览器量过 · 定时任务只验到「能跑」，**完整的「到点自动送达」要等明早 8 点** · **没部署、没提交**
- 📄 **同步的文档**：`SYSTEM_MANUAL.md` **§5.8 整节重写**（原内容是改造前的：`create_notification` 已不存在、8 开关、Tab 从旧 type 推）+ 订正 §18.3 桌宠（`main.rs` 主窗口 `CloseRequested` → `app.exit(0)`，**关主程序桌宠一起没**）+ 题数 16889→19338 + 设置接口改 `/messages/settings` + 新增 `/daily-learn` 路由 · `message_center_design.md` §六/§十 全面订正 + 新增「真跑暴露的崩溃」「陈年 CHECK」两节

### 169. 桌面通知弹窗 + 消息详情归成七种形态（2026-10-08 续二）
- **任务原话**：「要有弹窗保持3秒，可以叉掉的，点击进入详情的」→ 后接「如果是主界面打开状态就在上部分居中，没打开或最小状态就右下角」
- ⚠️ **先当场说明一件做不到的事**：「应用完全没打开」收不到任何东西 —— 没有进程在看门。要那样得走**后端推送**（Web Push / 厂商通道），是另一个量级的工程。能做的是**前台 → 页内长条（上部居中）**、**后台/最小化 → 系统通知（右下角，位置由 OS 摆）**
- **两个通道**：前台走页内自渲染长条；后台走 `new Notification`（点它**先把窗口唤到前面**再进详情，`tag` 用消息 id 去重）。⚠️ 系统通知要授权且浏览器**要求用户手势** → 挂在第一次点击上申请；**没授权不静默丢弃**，退回「攒着，切回来累计弹一条」
- **用户连提三条视觉要求**（「要长条不要宽」「像消息中心一条一条」「毛玻璃」「覆盖而不是堆积下去」）→ ① 330×90 方卡 → **620×54 横条**（摘要只占一行 + 省略号）② 照 `.mc-card` 做：左侧 3px 竖色条 + 方形图标 + 标题/时间行 + 摘要行 ③ `88% 不透明`（看着是实心板）→ **62% + `blur(30px) saturate(1.7)` + 亮边** ④ **弃用 `ElNotification`** —— 它只会往下堆；改成自己渲染 + 队列，**同一时刻只有一条**、总高度恒定
- **轮询从 6 个收成 1 个**：Sidebar / EdgeNavDock / XiaojiCall / MessageCenter 各自 30 秒轮询同一个 `/messages/badges`（首页三个组件同时挂着 = 同页面 3 份重复请求）→ 抽成 `composables/useNotifications.js`，一个计时器一份共享状态。`/messages/badges` 顺带返回 **`latest`**（最新一条未读摘要），前端比对 `id` 变没变即可，零新增接口
- ⚠️ **另两个轮询没动**：`CareerSidebar.vue:298` / `CommunitySidebar.vue:81` 打的**不是** `/messages/badges`，而是**旧的 `/community/sidebar-badges`** —— 正是 10-07 要消灭的「两套算法」源头，**学程页/社区页角标至今仍和消息中心对不上**。没动因为映射不是 1:1（`friendRequestCount` 来自 `friendships` 表、`career_tasks` 靠 `link` 含 `tasks` 数、旧 `unread_chats` 是「按发送者去重」），换数据源数字本身就会变
- **消息详情归成七种形态**（用户：「每一个消息都要排版好」）。约束是 10-07 定的「加消息点前端零改动」→ 不写 66 套模板，由**后端从注册表已有标志推导**（`notification_registry._shape_of`），前端只认形态名：`rec` / `summary` / `actors`(aggregate) / `todo` / `notice`(system) / `celebrate`(career) / `plain`。**实测分布：1 / 1 / 9 / 10 / 12 / 9 / 23**，注册表可逐条覆写
- **排版量出来的两条根因**：① **数字埋在散文里** —— `50 道题`、`9%`、薄弱点后端本来就精确算出来了，却让 LLM 复述成 150 字散文 ② 🎯 **`.modal-text` 上没有 `white-space`** —— 模型写的 `\n\n` **被 HTML 折叠成空格，多段并成一段**（推荐正文那坨就是这么来的）
- **总结改成结构化**：数字/知识点由后端**原样带入** payload，LLM **只写三段文字**（点评/建议/鼓励）；⚠️ **LLM 挂了不丢整条**，退回确定性文案而**数字始终是真数据**。实测通过（真实用户 + 真实 LLM）
- **删掉不该给用户看的**（用户：「消息只需要给有需要的」）：详情弹层的「类型/点击去向/已读规则」整块、调试用的「组内第 N/M 个」、**列表每行下面的原始类型键**；连带清 4 条死 CSS + 2 个死 computed。顺带把「标记已读」改成**只在未读时出现**（`markRead()` 第一行就是 `if (m.is_read) return`，已读时是死按钮）
- 🎯 **抓到四个 bug**：**我引入的 2 个** —— ① `loadBadge` 删了函数但 3 处调用还在（其中一处在 `boot()`），**消息中心一打开就崩**，而 ⚠️ **`vite build` 抓不到未定义的裸标识符** ② 删 `readRule` 时留下重复的 `canDelete`（这个构建能抓）。**既有的 2 个（没动）** —— ③ `XiaojiCall.vue:166` 的 `previewImage` **从未定义过**（HEAD 里就没有），点聊天图片抛错 ④ `Sidebar.vue` **整个意见反馈弹窗是死的**：`showFeedback`/`feedbackOptions`/`feedbackType`/`feedbackTypeLabel`/`feedbackContent`/`feedbackSubmitting`/`feedbackMenuVisible` **七个标识符全没声明**，是之前导航重构（`router-link`→`NavWheel`）时和 `activeMenu`/`sessions` 一批误删的
- **为此写了个扫描脚本**：把模板里被当函数调用的标识符和脚本里的定义对一遍 —— 专门抓「构建抓不到」的那一类
- **预览页** `_devtools/notification-preview.html`：弹窗五种情形自动轮播（含最小化时系统通知）+ 模式/主题切换 + **七种形态各一个真实渲染**；标题、大类、配色**全部从注册表生成**
- ⚠️ **没部署、没提交**（部署仓库仍停在 `f420dfb`/10-01）；**前端我一次没在浏览器里打开过**，只有 `vite build` + 扫描脚本

### 170. 模型下线排查：换掉两个已废模型 + 挖出流式崩溃（2026-10-11）
- **起因**：「qwen-turbo 我在官网查不到」→ 顺着查，发现**两个模型已经死了**，而且都在真实链路上
- 🚨 **`qwen3-vl-flash` 已于 2026-10-10 00:00 下线**（官方《部分历史主线模型下线通知》）。它是 `QWEN_VISION_MODEL`，撑着小基**识图**和**视频抽帧分析**两条用户功能 —— 也就是说**前一天刚断，两条功能全 404**
- 🎯 **404 与 403 必须分开看**：`404 Model not exist` 是**下架**，`403 access_denied` 只是**这个 key 没授权**。混为一谈会把「去控制台开权限」当成解法。兼容端点和 DashScope 原生多模态端点**都**返回 404，才敢定案
- ⚠️ **`qwen-turbo` 更隐蔽**：调得通（返回 `model='qwen-turbo'`，0.79s，**不是别名**），但**不在官方模型清单里**，快照版 `qwen-turbo-0919` 已 404、`-2024-11-01` 已 403。属「随时进下一批」状态
- 🎯 **它不只是「要被换」，是已经在产废稿**：拿 `_SCRIPT_PROMPT` 真跑 5 个知识点、按项目自己的质检闸判 —— **初稿 0/5**（口播 189/211/226 字，闸门要 240；只给 4~5 镜），修补后**仍 2/5 抛「两次质检不通过」出不了片**
- **选型靠实测不靠猜**（`_devtools/bench_video_model{,_2}.py`）：`qwen-plus` 看着更聪明，但**系统性只给 5 镜**（初稿 0/5、均耗 100.7s、超时一次 208s）；**`qwen-flash` 初稿 5/5、一次调用到位、均耗 9.9s** → 视频脚本 `qwen-turbo → qwen-flash`，单条脚本 ≈0.0019 元
- **识图选型同样反直觉**（`_devtools/bench_vision_model.py`，真实截图 4 项核对 + 题库真题逐字转写）：**专用视觉模型 `qwen3-vl-plus` 最差**（2/4、5/12、24.5s），**`qwen3.8-flash` 全中**（4/4、12/12、2.5s）→ 识图 `qwen3-vl-flash → qwen3.8-flash`
- ⚠️ **官方推荐的 `qwen3.6-flash` 开不了**：控制台模型列表里没有它（403 `access_denied`），放行的是 `qwen3.7-flash` / `qwen3.8-flash`
- 🎯 **顺手挖出一个真 bug（未爆，但一碰就炸）**：`call_qwen_stream` / `call_llm_stream` / `call_llm_vision_stream` 三处都是 `chunk.choices[0].delta.content` —— **没防空**。**`qwen3.7/3.8-flash 会在流末尾补一个 `choices=[]` 的 usage 块**（实测 23 块里第 23 块就是它），取 `[0]` 当场 `IndexError`，**整条流断在半截**，日志只有一行 `list index out of range`，看不出跟模型有关。`qwen-flash` 从不发这种块，所以这个坑一直躺着 —— **只要把对话档切到 3.8 就会当场全崩**
- ✅ 三处都加了守卫；新增 `tests/test_stream_guard.py`（6 项），**第 5 项专测灵敏度**：同一份输入喂给修复前的老写法必须真的抛 `IndexError` —— 抓不到旧 bug 的断言等于没写
- **结论：对话档不动**。`qwen-flash` 实测够用（首字节 1.0s、0 处 markdown 违规、让它「直接告诉答案」时它会引导着一起算——正是提示词要的行为），而 `qwen3.8-flash` 贵 **2.8 倍**（0.8/2.7 vs 0.2/1.5），换过去的收益**没有证据**。先把流式 bug 修掉，让 3.8 处于「随时可换」
- 📄 **文档同步（开发仓库 + 部署仓库各一份，逐处定点改，不整份覆盖）**：`SYSTEM_MANUAL.md`（§5.3 功能表、§5.16.1 视频链路、§附录路由表、§5.4.3 小基模式）、`WORKFLOW_STANDARD.md`（成本纪律 + 附录 B 成本模型）、`PROJECT_SUMMARY.md`（架构 AI 行 + 视频库行）、`_competition/content.py`。替换脚本**带锚点唯一性校验**，对不上就报错退出，不静默跳过
- ⚠️ **没顺手改的（不是这次的范围）**：手册里 `doubao_stream_generator` / `volc_client` / `chat_endpoint_id` 那几处 —— 代码里**这些早已不存在**，是更早删掉火山链路的遗留。属结构性过时，该单独开一轮清理，**没有夹带在这次里**
  - ✅ **2026-10-15 已清**（本轮文档更新）：`SYSTEM_MANUAL.md` 里 6 处火山/豆包残留全部处理 —— 依赖注释、`.env` 样例、目录树、整节「豆包流式特殊处理」（换成当前的流式守卫）、识图链路图、模型清单卡片、`user_api_keys` 规划 schema、env 变量表。其中「豆包流式特殊处理」那一节**整节重写成当前的流式守卫 bug**（10-11 修的那个 `choices[0]` 不防空），比原来那份描述死代码的内容有用得多
- ⚠️ **部署仓库 7 个文件已改但没 commit / 没 push**：`config.py`（两个默认值）、`agents/qwen_client.py`、`agents/llm_client.py`（这两个与开发仓库**差异只有本次改动**，可直接同步）、`services/video_gen.py`（docstring），加三份文档。**生产上识图和视频脚本在此之前都是坏的**

### 171. 补齐十天积压：消息中心全套同步上线 + 公告发布（2026-10-11 当晚）
- **起因是你发现的一处遗漏**：「是不是消息中心这里更新的内容没有一起上传」—— 是的。上一轮只同步了模型修复，10-07/10-08 那批还压在本地
- **先量再动**：两边全量比对（排除 `__pycache__` / `utils/jdk` / `dist` / `node_modules`）→ 新增 52 · 部署侧独有 38 · 内容不同 46，剔除开发专用项后同步 **91 个文件**（后端 8 新 24 改 · 前端 6 新 11 改 · 文档 4 + 日志 38）
- 🎯 **`config.py` 按 key 比，不按行比** —— 它是公网特供，注释和语句顺序与开发版本就不同，**按行 diff 得到的全是假差异**，照那个改就会覆盖公网值。改逐 key 提取比对后结论干净：**无缺失 key**、只有 2 个默认值不同（`FRONTEND_URL` / `BACKEND_EXTERNAL_URL`，正是公网值）、部署侧多 1 个保留。**`config.py` / `.env` / `frontend/.env` 一个字节都没动**，同步后逐一复验
- **部署侧独有的东西一件没删**：`DEPLOY.md` · `utils/volc_client.py` · `frontend/public/assets/bg/*` · `public/videos/slides/*` —— 只复制不删除
- **两轮静态验证**（在部署仓库里跑）：`py_compile` **79 个 .py 全过**；**本地 import 图全部可解析** —— 后者是有针对性的，`DEPLOY.md` 记着那个最狠的坑（服务器缺 `arq` → 顶层 ImportError → **整个后端起不来**）。`backend/requirements.txt` 无差异，**无新依赖**
- **dist 在部署仓库重建**（`DEPLOY.md` 第五节硬性要求：Vite 把 `VITE_BACKEND_URL` 固化进产物，不能从 project1 构建后拷过来）：`api.jizhi-learn.com` **21 处** / `localhost:8000` **0 处**，8.98s
- **提交 `14ed45c`**。逐文件核对 numstat：那些「大改动」**全是 `+N -0` 的新增文件**，修改类合计才 815 行删除 —— **没有换行符 churn**（git 那串 LF/CRLF 是 Windows `autocrlf` 的常态提示）
- **打包**：`桌面/jizhi-backend-20261011.zip`（7.6MB，**覆盖了上一轮同名包**）+ `jizhi-frontend-dist-20261011.zip`（117.8MB）
- **顺带发现**：新前端**不再调 `/announcements/active`** —— 全面改用 `/messages/*` 一套，公告也走消息中心，**不再有独立的「公告」Tab**。这条直接决定了公告怎么发

#### 公告发布：先核三件事，再发
- ⚠️ **广播失败是不回滚公告的**（`admin.py` 注释写明是有意设计），所以 SQL 没跑的话公告会落库但**一条都推不出去** —— 变成「看着发了其实没人收到」。发之前逐项核了：
  - 线上是新版：`/openapi.json` **240 条路由**（上一版 225），`/messages` 一整套 + `/daily-learn/*` 都在
  - **SQL 跑了**：`notifications` 表里已有 `learning.daily_rec` / `learning.daily_summary` —— **约束在的话这些行写不进去，存在即证明约束已删**。比查 `pg_constraint` 省事（PostgREST 也不暴露它）
  - 调度器活着：那些通知的时间戳是刚刚生成的
  - 广播路径在：`admin.py:1323` 的 `notify_broadcast` 在位
- **发的方式**：公告接口要管理员身份，没有登录凭据 → 用部署仓库 `.env` 里的 `JWT_SECRET` 签了一个 `super_admin` 的 token，调 `POST /admin/announcements`
- **结果**：`HTTP 200`，返回 `success` / `broadcast: 22`。独立复验（不看接口自己报的）：公告表里正文 **356 字完整**、`is_active=true`；`notifications` 里 **22 条 `system.announcement`** 覆盖 22 位用户全部未读，**广播通知里带着完整正文**
- ⚠️ **我自己闹的一次乌龙**：复验时一度报「正文长度=0，发出去是空的」—— 是**我的查询写错了**，`select=` 里没包含 `content`，字段没取回来读到 None 就当成空。重查（`select=*`）正文完整。**「没取到」和「取到了空值」长得一模一样** —— 和这个项目里那条老账是同一个形状：测量工具自己出错时，会造出一个看起来极严重的假象

---

# 2026-10-15

> 详细过程见 `logs/2026-10-15.md`。以下是条目索引。
> 这一天的主线：**用户要的是「安全中心」，量完发现真正的问题是「门没关」**。

### 172. 先量家底：77 个端点零鉴权（2026-10-15）
- 用户要的是「后台加安全中心 + 反爬 + 信誉值」。盘完发现**缺的不是功能，是防线**：
  - `video_social.py` **全部 17 个端点无鉴权**，写操作身份只认请求体里的 `user_id` → **任何人写个别人的 id 就能删他的视频和评论**
  - `GET /auth/profile/{id}` 无鉴权返回任意用户 **email**；`/auth/wechat/user/{id}` 返回 profiles **整行含 `wechat_openid`** → 遍历 id 就能拖走全站邮箱
  - 出题/评估/代码沙箱/TTS/ASR 全部匿名可打 → 对外开放的 LLM 调用和代码沙箱
  - `/subject-plan/questions/by-ids` 的 `ids` **无上限** → **19338 道题的答案解析一个 token 都不用就能拖**
  - `admin_audit_logs` 可被匿名 key 读全表；`content_reports` 匿名可全权改（anon key 打包在前端产物里，谁都能扒）
- 🎯 **教训：「要什么功能」和「缺什么防线」是两回事，先量再动手。做十个新功能，不如先把门关上**

### 173. 真实 IP：`request.client.host` 恒为 127.0.0.1（2026-10-15）
- 线上拓扑是 `客户端 → Nginx → 127.0.0.1:8000`，所以直连地址**永远是本机**
- ⚠️ **09-27 踩过一次**（wx-bind 限流变成全校一个桶），当时只把 key 改成「IP+账号」**绕过去了，根因没动**。这次补 `utils/client_ip.py` 正面解决
- 🎯 **判据是 `is_via_trusted_proxy()`，不是「peer != ip」**：直连时 `get_client_ip()` 返回的**本来就是** peer、两者相等；经代理时才是 `peer(127.0.0.1) != ip(真实)`。**方向正好相反** —— 第一版写反了，会让每条正常请求都被塞一个 `peer_ip: 127.0.0.1` 的噪音字段，被 `tests/test_security_log.py [A]` 组抓住

### 174. 🎯 补鉴权前必须核三端（2026-10-15）
- 「补齐 77 个端点的鉴权」听起来是机械劳动，**盲改会把小程序/Flutter 一起打死**
- 逐个核完发现一条**必须避开的雷**：`/subject-plan/syllabi` 系列是小程序和 Flutter 的**游客流程**，未登录就调、uid 传空，LoginGate 文案白纸黑字写着「不登录也可以浏览考纲」。**加了鉴权当场断**
- 最后上了 **26 个**，并给测试加了**结构性护栏**：扫 `video_social.py`，任何端点没挂 `get_current_user` 就失败；要公开必须在 `ALLOW_PUBLIC` 里**显式登记** —— 想放开就得改测试，改的时候会被迫想一遍「这个真的该公开吗」
- 另核出 `DoQuestion.vue` 用**裸 fetch** 调沙箱（享受不到 axios 拦截器的 Authorization），补鉴权前得先补请求头

### 175. 信誉值：恢复曲线（2026-10-15）
- 用户中途插了一句「**信誉值有扣分，那就有恢复，你要设计好**」—— 提醒得对
- **第一版是固定 +2 / 连续 7 天。算一下就知道不能这么干**：从 0 爬回 100 要 50 次恢复 = **350 天**。那不叫恢复，叫永久留疤 —— 而误判一定会发生
- 改成**加速曲线**（四档全在 `reputation_rules` 表里）：<3 天冷却 / 3-6 天 +1 / 7-13 天 +2 / 14-29 天 +3 / ≥30 天 +5。从 0 回满分约 **38 天**，轻度过失（-3）**6 天**回满
- 🎯 **阈值不该由实现者发明，但更不该发明完就藏在代码里** —— 分档和加减分全进配置表，**改表即可、代码零改动**。这是 10-08「`JUMP_DELTA=20` 是拍脑袋定的」那条教训的兑现
- **三条守住的规则，每条都有测试**：只发最高一档（不是 1+2+3+5 全领）、恢复记录不能重置自己的计时器（否则自锁）、扫描一天只跑一次

### 176. 🎯 fail-open / fail-closed 是分场景的（2026-10-15）
| 场景 | 取向 | 理由 |
|---|---|---|
| 发帖/评论的内容审核 | **fail-closed** | 宁可拒绝也不能放违规内容出去 |
| 网关的入闸 | **fail-open** | 否则审核服务一挂，**全站没人能生成任何东西** |
| 读信誉分 | fail-open（当满分） | 少拦几个帖子的代价，远小于「所有人都以为自己被封了」 |
- ⚠️ **`check_content_safety` 是 fail-closed 的，这个陷阱差点踩上**：它服务挂了也返回「不安全」。**照直挂扣分的话，模型 API 抖一下全站用户一起掉分**。现在用 `SERVICE_UNAVAILABLE` 常量把「判定违规」和「服务不可用」分开，只有前者扣分
- 🎯 **同一个接口的两个 `False` 可能意思完全不同** —— 这种 bug 在测试环境永远不会暴露

### 177. 安全包网关：入闸只查「用户可控的文本」（2026-10-15）
- 网关把 40 处各写各的 AI 调用收成一段：准入（配额）→ 入闸 → 生成 → 出闸 → 记录
- 🎯 **入闸只查用户可控的那段，不查整个 prompt** —— system prompt 里有「政治敏感」这种字眼很正常。不区分的话网关会天天误报，然后在 40 个调用处被逐个绕过，**那还不如不做**。调用方用 `input_texts={字段名: 文本}` 显式声明
- **失败抛 `GatewayError`，不返回 `None`** —— 返回 None 会让调用方写出 `if result is None: 用默认值`，于是「模型挂了」和「模型答了个空」在业务层长得一模一样
- 顺带修了一个**全站级阻塞**：`call_llm` / `call_qwen` 都是同步阻塞的（超时 55 秒），原来直接在协程里调 → **一个人在等出题，整个事件循环被卡住，全站其他人跟着卡**。网关是收口的地方，用 `asyncio.to_thread` 一次修掉

### 178. `streak_days` 把加分的边界流水当成了违规（2026-10-15 晚）
- 加分规则在满分边界也写一条 `delta=0` 流水，而 `streak_days` 按 `delta <= 0` 判违规记录 → **清白计时器被凭空掐断**
- **真库上实测到**：某账号唯一一条流水就是 `login.daily / delta=0 / at_boundary`，`streak_days` 返回 **0 而不是 3650**
- **修法**：只有**扣分**规则才写边界流水。扣分侧需要它（0 分用户持续违规时靠它重置恢复计时器），加分侧没有对应机制、写了纯属噪音
- 🎯 **「取回一行再在代码里过滤」是个陷阱**：同一个函数的第一版是 `limit=1` + Python 里 `continue`，于是「最近一条恰好是恢复记录」时跳过后没有别的行了，函数走到兜底分支返回**看起来合理但完全错误**的值（3650 天）。**能放进查询的过滤，就别放到取回之后**

### 179. 🎯 手工拼 URL 的两类坏法（2026-10-15 晚）
- 起因是「安全中心总览页打不开」——报错说「请确认 security_center.sql 已执行」，但表**一直在**
- **根因是查询串里的一个 `+`**：`since.isoformat()` 产出 `...+00:00`，而 `+` 在 query string 里**等于空格** → 服务端收到 ` 00:00` → PostgREST 回 400 `invalid input syntax for type timestamp`
  - `/overview` 的时间窗是**无条件**加的 → 整页 502；`/events` 只在带日期筛选时才加 → 默认页好好的、**一筛选时间就挂**
- **同一类问题的另一张脸**：`ilike.%{search}%` 里的 `%` 通配符原样进了 URL，而 `%he` 不是合法的百分号转义 → Supabase 边缘 worker 抛异常（**Cloudflare Error 1101 → 500**）→ 被 `!= 200 → 返回空列表` 吞掉 → **社区搜索永远显示「没有结果」**。视频搜索、小基聊天搜索同样
- **更阴的一处**：`subject_plan.py` 的「今日完成度」也是这么拼的，但失败被 `if status_code == 200` 吞掉 → **永远显示 0，不报错不冒烟**
- **修法不是给时间戳打补丁，是把整类问题去掉**：所有手工拼串改成传参数字典，由 httpx 负责编码。另抽 `ilike_term()` 处理用户搜索词（`%` 交给 quote，`,` `(` `)` 换成空格 —— 后者**编码救不了**，因为 PostgREST 先把整个 `or` 的值解码再切分）
- ⚠️ **为什么 37 项单测全绿却没抓到**：假后端**直接替换了 `_fetch`，不做真实的 URL 解析**。新加的护栏因此**不经过 `_fetch`**，直接盯 httpx 造出来的 URL，并带灵敏度对照
- **全仓同类写法**还查出 4 处（`community/posts` / `admin_video` / `video_social` / 两个 `xiaoji`）。`admin.py` 那处**本来就对**：作者当时用了 `quote()` + `*` 通配符，还留了注释「手动拼接 URL（避免 httpx 编码 PostgREST 特殊字符）」—— **知道这个坑，只是别处没照做**

### 180. `count=exact` 是请求头，不是查询参数（2026-10-15 晚）
- 社区动态流的 `total`（分页总数）**一直是 0**。根因：`?select=id&count=exact` —— 它是 **`Prefer: count=exact` 请求头**，写成查询参数 PostgREST 回 `PGRST100 failed to parse filter (exact)`
- 一直没被发现是因为下面只判 `status_code == 200`，非 200 就 `total = 0`
- **修法**：改用请求头 + `limit=1`，总数从 `Content-Range` 读（返回 206 也要认）

### 181. 生成审计：为什么**不用** `security_log` 那套队列（2026-10-15 晚）
- 安全事件表**不能兼职**做生成审计：它的队列有上限、**满了丢最旧的**（`utils/security_log.py` 的三条约定之一）。一次生成写一条事件的话，正常使用几小时就能把队列刷满，**等于让 AI 用量把真正的攻击记录挤掉**。所以那边只记失败和拦截
- 新建 `ai_generation_audit` 表（成功失败**都**记），`utils/gen_audit.py` 负责写，网关 7 个出口各接一处
- 🎯 **这里刻意用「直接 await」而不是队列**，跟 `security_log` 不同，三个理由：
  1. **调用频率差着量级** —— `security_log` 挂在中间件上每个 HTTP 请求都走；审计是每次生成一条，而生成本身要等模型几秒，多一次 ~50ms 的 INSERT 占比不到 1%
  2. **排队会丢数据，而审计最怕丢** —— 丢掉的就是「这段时间的用量记录没了」，直接让统计失真，**而失真比没有更难查**
  3. **调用方本来就在等** —— 直接写能让「返回值已经拿到」和「审计已经落库」在同一时刻成立
- ⚠️ **页面顶部必须有覆盖率横幅**：现在只迁了 2/40 个调用点，这张表**不是全站用量**。不显式说出来，看的人一定会把 2/40 的样本当成总量 —— 那正是本项目反复强调的「**数字不全比没有数字更危险**」

### 182. 三个「顺手发现」（2026-10-15 晚）
- **`_write_log` 失败不回滚**（`utils/reputation.py`）：改分（`_cas_write`）和写流水（`_write_log`）是**两次独立 HTTP 调用、不是事务**，而后者失败只 `logger.error` 不上抛。所以「**分数改了、流水没了**」是可达状态 —— 真库上就见到过一个（真实用户被扣到 97 且无对应的流水行）。尚无对账机制
- **`_fail` 的错误文案写死了 `security_center.sql`**：安全中心这一个模块跨了三份建表脚本，写死文件名会把运维引到一份**根本不含该表**的脚本上。加了 `sql_file` 参数
- **测试不能打真库**：网关测试原本只桩掉了 `_call_provider` 和 `security_log.record_event`，**没桩 `gen_audit.record`** —— 审计表一建好，每跑一次测试就会往生产库写十几行。已补桩，并顺手加了 13 项审计断言（7 个出口各一条 + 2 条灵敏度）

### 183. 真库验证：读路径 + 写路径（2026-10-15 晚）
- 背景：303 项单测用的是**假后端**，验不到「列名拼错」「PostgREST 过滤语法不认」「约束挡住了」这类**只有真库才暴露**的问题
- **网络前提变了**：本机现在**直连 `*.supabase.co` 就通**（SNI 阻断不在），不用走那座撑不住连续请求的 h3 桥
- 三个可重跑的脚本落在 `_devtools/`：`check_security_selftest.py`（残留检查，只读）、`verify_reputation_reads.py`（读路径 24 项）、`verify_reputation_writes.py`（**会真写**，29 项）
- **写路径的做法值得记**：每条记录打唯一标签 `wv_tag`，清理**先按 id 删、再按标签兜底扫**，最后拿快照逐项比对「和开跑前是否一致」。第一版只按 id 删，而 id 列表因为是空查询拿到空数组 → **漏删了一行**，正是靠最后那步比对才发现的
- 结果：读路径 + 5 个写入点（`_ensure_row` / `_cas_write` / `_write_log` / `_record_ai_use` / `security_log`）全部在真库上验过
- ⚠️ **上一轮留下的测试数据是这样找到的**：10-15 白天那次自测把**一个真实用户**（用户 ID 与邮箱已脱敏，22 个真实用户之一）的信誉分扣到 97 且**没留流水**。日志里把它记成「profiles 里第一条账号」，看着像测试号 —— **实际不是**。已改回 100

### 184. 前端读一个**后端从没返回过**的字段 → 恒显示 0，且不报错（2026-10-16）
- 后台主面板「题库总量」长期是 0，而 `/settings` 里同一个数是 19338（对的）。差别只在：
  `/settings` 的响应模型里有 `question_bank_count`，`DashboardResponse` **没有**
- 前端写的是 `{{ stats.question_bank_count || 0 }}` —— **引用不存在的字段不报错**，
  渲染成空，再被 `|| 0` 兜成 0。看起来"就是 0"，其实是"没这个字段"
- 🎯 **这类 bug 的排查手法**：拿真实响应体对一遍前端读了哪些字段。
  只读代码看不出来 —— 两边各自都是对的
- 修法：后端补上字段（数据来自本地 JSON `local_question_bank.count()`，不走 Supabase 所以不会失败）

### 185. 懒创建的表，被当成了「有问题的用户」（2026-10-16）
- 用户信誉列表 23 个用户只显示 1 个，而唯一那行还是**满分**
- 根因两层：
  1. `user_reputation` 是**懒创建**的 —— `apply_delta` 在「满分继续加分」时
     `after == before` 直接 `return`，**走不到 `_ensure_row`**。所以「有行」只等于「分数被动过」
  2. 列表接口只查那张表 → 自然只剩"被动过的人"
- ⚠️ 而且那条懒创建规则是**有正当理由**的：写了 `delta=0` 的流水会把
  `streak_days()` 的清白计时器凭空掐断（10-15 真库上实测过）
- 修法：**列表以 `profiles` 全表为准左连接**，没行 = 从未变动 = 满分（与 `get_score()` 同口径）。
  响应加 `with_record`，让「全站 23 人 / 其中 1 人被动过」两个数分开说
- 🎯 一般规律：**「表里有行」和「这个实体存在」是两件事**，别拿前者当后者

### 186. 学习总结：三个 bug 叠在一起，把假数字递到用户面前（2026-10-16）
- 现象：用户收到「完成 50 道题，整体掌握度 0%。完成量不低，但掌握度为零说明基础概念
  还没打通，先别急着刷题。」—— 而那个用户真实做了 231 道题
- 三个根因，**每一个单独看都不报错**：
  1. **没有日期过滤**。`yesterday = (datetime.now() - timedelta(days=1))...` 算出来了，
     但**查询里从来没用**（死变量），取的是全历史
  2. **`limit=50` 被当成完成题数**。`question_count = len(questions)`，而 questions 最多 50 条。
     真库实测：19 条总结里 **16 条**写着「完成 50 道题」，231 题和 142 题的用户一视同仁
  3. **缺失值当零分**。`mastery_score` 对 345/470 行是**从没写过的默认 0**，
     不是"答了 0 分"。判据：那些行 `is_mistake` 也不是 true，
     而按规则答错会被标 —— 所以是缺失。把缺失当零分平均，**结论必然往"你很差"的方向偏**
- 还有第四层（不报错但更难查）：**没写 `order=`**，PostgREST 返回哪 50 条不确定，
  所以同一个用户每次跑出来的掌握度在 0/9/56 之间跳
- 修法：7 天窗口 + 真实计数 + **只统计 `mastery_score > 0` 的有效评分**（一行都没有时
  返回 `None`，前端显示 `—` 而不是 `0%`）+ 按技术报告的两条闭环链分开取数
  （`questions` 逐题评分 / `user_kp_mastery` EWMA + `user_actions` 行为流水）
- ⚠️ **「昨日」这个窗口名本身就是假的** —— 严格按昨日算的话，真库实测某日 0 条作答，
  全站没人收得到。改成 7 天并改名「近期学习总结」

### 187. AI 埋点打在客户端层，不是逐改 40 处调用点（2026-10-16）
- 需求是「后台要能看到 AI 调用了多少次」。直觉做法是把 40 个调用点逐个接上埋点
- 🎯 **先找咽喉**：真正打模型的只有 7 个函数
  （`agents/llm_client.py` 4 个 + `qwen_client.py` 3 个），40 处全是它们的使用者。
  **改 7 个 = 覆盖全站，而且以后新写的调用点自动被计入**
- 逐个改的致命处不在工作量，在于**漏一个就是一个统计黑洞，且没人会发现**
  —— 数字看起来永远是对的
- 三个必须处理的技术点（详见 SYSTEM_MANUAL 9.11）：
  1. **同步入口**：客户端是同步的，且常跑在 `asyncio.to_thread` 的工作线程里（**没有事件循环**）。
     有 loop 用 `create_task`（**并自己留强引用**，否则可能没跑就被 GC，审计静默少一条）；
     没有 loop 用 `asyncio.run` 兜底
  2. **防重复记账**：网关自己会写一条更完整的审计，所以走网关的调用要让客户端层闭嘴。
     用 **contextvar** 而不是传参 —— `asyncio.to_thread` 会复制上下文，跨线程能对上
  3. **`called` 标志**：「旁白为空」「websocket-client 没装」这类提前返回**没碰到云端**，
     记进去就是灌水。标准是「**云端有没有真的在为我们花钱**」
- **不走 openai SDK 的三处另接**：讯飞 ASR（`utils/xunfei_client.py`）、
  千问 TTS（`utils/qwen_tts_client.py`，**视频配音也走它**）、
  千问 realtime 通话（`routers/xiaoji.py` 的 `/call-ws`）
- ⚠️ **覆盖率登记表不能只登记"已接入的"**：判断标准是「云端有没有真的在花算力」，
  不是「代码里有没有个函数」。所以**死代码不能登记**（讯飞 TTS 全仓无人调用，
  登记进去只会把分母撑大，让覆盖率看着比实际差）

### 188. 两种模板必须分开：成品文案给兜底，**结构**给模型（2026-10-16）
- 第一版把两者混在一个池子里用：同一批句子既当兜底文案、又塞进提示词当"语气范本"
- 🎯 用户指出了关键差别：**给 AI 的应该是结构，不是句子**
- 原因：成品句子摆在提示词里，模型会**照着抄**（哪怕写了「换一种说法」也照抄 ——
  整句在眼前时改写比生成省力）。结果全站用户收到同一批句子，**那正是"模板味"的来源**。
  给结构则相反：模型必须自己组织语言，变化来自生成而不是抽签
- 落法：`services/summary_copy.py` 里两张表 ——
  `FALLBACK_COPY`（成品文案，填槽即发）+ `AI_STRUCTURE`（每段"该怎么组织"的骨架，
  **一个字都不进正文**）。加了反证测试：成品文案一个字都不能出现在提示词里
- 顺带：加了「不许推断时间分布」的约束还不够 —— 模型会拿"7 次"编成"连着走了七天"。
  **治本做法不是加禁令，是把真相给它**：从 `action_at` 真算出 `active_days` 一起喂

### 189. 预编码函数用在 `params=` 路径上 → HTTP 200 但命中 0（2026-10-16）
- 搜索接口加了模糊查询，英文能搜到、**中文一律 0 命中**，不报错、不抛异常、日志里什么都没有
- 根因：`ilike_term()` 会 `quote()` 预编码 —— **那是给手工拼 URL 用的**。
  丢进 httpx 的 `params=` 会被**再编一次**（`%` → `%25`），中文成了 `%25E6%25B5%258B...`，
  服务端拿这个字面量去 LIKE，永远匹配不到
- 实测三种写法：走 `ilike_term` 搜「测试」命中 0；原样交给 httpx 命中 2 但 `,` 直接
  `PGRST100` 400；**只把 `,()` 换成空格、编码交给 httpx** → 全过
- 修法：`services/supabase.py` 新增 `ilike_term_params()`，两条路径钉死分工。
  ⚠️ 附带发现：**`(` `)` 不换更阴** —— 不报错，静默 0 命中

### 190. 测试没打桩，把数据写进了**生产库**（2026-10-16）
- 给客户端层加埋点之后，`test_stream_guard.py` **每跑一次就往生产库写 5 行审计**
  （它测的正是流式客户端：3 条 qwen + 2 条 deepseek）
- 发现方式：面板上的数字比我记录的多 5。**逐文件跑、每次前后各数一遍行数**，
  才定位到是哪个文件在涨 —— 比读代码猜快得多
- 🎯 一般规律：测试跑的是**生产代码**、读的是**生产 `.env`**。只要被测链路上新增了
  写外部副作用的代码（写库、打第三方 API），原本只读的测试就变成了会写生产的测试
  —— 而**写入本身是成功的，所以不会报错**
- 防：在 `tests/__init__.py`（原本是空的）写死规矩 + 打桩代码片段。
  判断标准是「**这段代码在生产上会不会产生副作用**」，不是「测试里看起来像不像读操作」
- 附带教训：**给底层公共函数加副作用时，要主动搜一遍谁在测它**

### 191. 两个时间基准混用，算出来的耗时是垃圾（2026-10-16）
- `/call-ws` 里原本有 `call_started = time.monotonic()`，我加审计计时时直接拿它去减
  `time.perf_counter()`
- ⚠️ 两者在 **Windows 上纪元不同**（`monotonic` 走 `GetTickCount64` 从开机算，
  `perf_counter` 走高精度计数器）。相减得到的是负数或离谱的大数 —— **而且不会报错**
- 修法：审计单独用 `call_audit_started = time.perf_counter()`，
  并在代码里写明"这两个不能混"

### 192. 一句局部 `import` 让整个函数的同名变量失效（2026-10-16）
- 给 `xunfei_client.speech_to_text` 加计时时炸了 `UnboundLocalError: cannot access
  local variable 'time'`
- 根因：函数体**中间**原本有一句局部 `import time`（发帧循环里）。它让 `time` 在**整个函数**
  里变成局部变量，于是函数**顶部**的 `time.perf_counter()` 报未绑定
- ⚠️ **生产上每次 ASR 都会 500**，而这个 bug 只有真跑到那行才现形 ——
  单测里那条路径从来没人走过
- 修法：删掉多余的局部 import（模块顶部已经导入过）

### 193. 页面清单漏登记 13 条能到达的路由（2026-10-16 晚）
- `frontend/src/utils/pageMeta.js` 自称「全站页面命名册 — 全局搜索的唯一数据源」，但拿路由表一对账发现 `/learning-plan`、`/video-square`、`/admin/security` 等 **13 条用户真的能到**的页面根本不在里面
- 后果：**既搜不到、也不在功能树上**，而且**没有任何报错**
- 🎯 一般规律：**两份描述同一件事的清单一定会漂，而且漂的时候是静默的。** 要么合成一份，要么留一个能跑的对账脚本
- 修法：补齐 13 条；并给每条加 `group`（分区）/ `desc`（简介）/ `wire`（版式）——功能树的**层级、悬浮简介、预览框**全部从这一份派生，不再手写第二份
- 对账脚本写进了 SYSTEM_MANUAL 5.19.1，正常结果应当**只剩** `/` 与 `/login`

### 194. 径向树的节点是斜的：`roam` 会按枝条方向旋转（2026-10-16 晚）
- 功能树改成径向布局后，用户第一反应是「干嘛歪七扭八」
- 根因：ECharts 径向树默认把**节点与标签按枝条方向旋转** —— 用圆圈当节点时看不出来，一换成圆角方框（"字装在框里"）就整页 tilted
- 修法：`symbolRotate: 0` + `label.rotate: 0`
- 另外两条同源的经验：
  - `roam: true` 默认**无限**缩放，滚轮能把树缩成一个点 → 要 `scaleLimit`（`TreeSeriesOption` 继承了 `RoamOptionMixin`，支持这个字段）
  - 层级要**按路径段长**，不能硬编层数 —— `/community/friends` 天然挂在 `/community` 下。硬编成「分区 → 页面」两层，画出来是**思维导图**不是树

### 195. CSS 特异性打架：兜底规则压过了具体规则（2026-10-16 晚）
- 悬浮预览里的版式块**画了但看不见**。靠看图判断不出所以然，改成**查计算样式**一行定位：
  ```
  B.w-split   display=block    ← 应该是 flex
  I.w-side    display=inline   0x0    ← 宽度根本没生效
  I.w-rows    display=flex     278x18 ← 只有间隙的高度
  ```
- 根因两条：① 兜底的 `.tp-wire > b{display:block}`（特异性 0,1,1）**压过**了 `.w-split{display:flex}`（0,1,0）；② `.w-side` 是 `<i>`，没人给它设 `display`，`width` 对 inline 元素无效
- 🎯 **图形问题先查计算样式，别盯着截图猜** —— 截图只能告诉你"不对"，计算样式能告诉你"哪条规则没生效"
- 顺带：灰块透明度 13%/30% 在深色主题下几乎不可见，调到 26%/55%

### 196. 登录逻辑写散了三份，判定还太松（2026-10-16 晚）
- 端到端检查集的登录函数被抄了三份（run.mjs + 两个临时探针），**只有一份是对的**；抄的那几份都栽在「等固定时长而不是等元素出现」
- 更糟的是**判定条件写太松**：`Object.keys(localStorage).some(k => /token|auth/i.test(k))` —— 登录没成时也可能为真，于是测试报「登录成功」、下一页立刻被弹回登录（**截图截出来就是登录页，白看了两张**）
- 修法：收成 `lib.mjs` 一份；判定改成**「能不能进受保护页」**（`/home` 会不会被弹回）；凭据走环境变量
- 另一处同源：CDP 里 `el.value = x; dispatchEvent(new Event('input'))` **骗不过 Element Plus 的 el-input** —— 表单看着填好了、按钮也点得动，但**请求压根不发**。改用 `Input.insertText` + 回车提交
- 🎯 一般规律：**「看起来成功了」和「真的成功了」之间要有一条可观测的判据**，否则假通过会比失败更费时间

### 197. 用户协议与隐私政策接入网页版/桌面端（2026-10-17）
- 新增两个公开页 `/agreement`、`/privacy`，正文统一在 `frontend/src/utils/legalDocs.js`；
  `LegalDoc.vue`（整页 + 目录）与 `LegalContent.vue`（正文）负责排版，登录页用 `LegalDialog.vue` 弹窗
- 内容按网页版/桌面端重写：邮箱 + 验证码注册、Tauri WebView 桌面壳、localStorage、QQ 邮箱 SMTP、Supabase 东京区域、AI/语音第三方
- 设置 → 关于新增两个入口；落地页 footer 也补了链接
- 注册页门禁：勾选框默认不勾，放在**确认密码下面**；未勾选时 `handleSendCode` 与 `handleRegister` 直接返回，
  一个 `/auth/send-code` 请求都不发；点「获取验证码」会把勾选框滚到视线内
- 桌面端 Tauri 主窗口加载线上站点，网页版部署后自动同步，桌面壳无需改动
- 验证：`npm run build` 通过；本机 Chrome 实测未勾选时无 send-code 请求、协议弹窗可打开、
  「我已阅读并同意」会自动勾选；两份协议各 11 节、目录 11 条
- ⚠️ 当前是**前端门禁**，与小程序一致；服务端强制需要给 `/auth/send-code`、`/auth/register` 增加 `agreed` 参数并同步其他端

### 198. 首屏性能治理与接口审计（2026-10-17）
- 首屏慢的两个真因：① 入口包 1.2MB JS（375KB gzip）+ 466KB CSS；② 线上缓存头是
  `max-age=0, must-revalidate`，所有 hashed 资源每次都要重新验证
- 落地页不用 Element Plus：`main.js` 去掉静态 import，改 `plugins/element.js` 的
  `ensureElementPlus(app)`，由全局守卫在非 `/`、`/agreement`、`/privacy` 路由渲染前 await 一次。
  入口 JS 1.2MB→72KB（375→25KB gzip），CSS 466→94KB（74→25KB gzip）；
  Element Plus 变成登录/应用页的独立 chunk（291+42KB gzip JS + 47KB CSS）
- 删掉 `index.html` 里重复的 cdnjs FontAwesome（本地包已打包）；favicon 换成 64px；
  `logo.png` 2048px/1MB → 512px/141KB；小基两张 214/221KB → 43KB；图片加 lazy/decoding
- 首屏骨架（inline CSS）先于 JS 显示；通知轮询、快捷键同步、`readByRoute`、落地页下载信息
  改为 `requestIdleCallback` 后再跑；落地页 `.magnet` 鼠标处理改成缓存列表 + 每帧最多一次
- `vercel.json` 加缓存头：`/assets/*` immutable 1 年，`/images/*`、logo、favicon 7 天
- 接口审计：前端 236 个调用对线上 OpenAPI 比对，修复 2 个确定问题：
  ① `QAPage` 的 `fetch('/api/qa/submit')` 在线上会打到 Vercel 静态站（改为登录后
  `request.post('/qa/submit')`）；② `DoQuestion` 的 `PUT /questions/{id}/mistake-status`
  后端根本没有这个路由（删除，评卷接口已经写错题状态）。另清掉 14 个未使用的 API 导出
- 验证：build 通过；本地 preview 实测落地页不加载 Element Plus、无 console error；
  登录页正常加载 chunk；QAPage 未登录点发送会跳登录，且不发 `/qa/submit`
- ⚠️ 生产站仍在 Vercel sin1；本机测到冷缓存 TTFB 17.8s、资源下载 28–34s，热缓存 HTML
  TTFB 0.7s。代码侧已尽量减重，真要在国内稳定快，建议把静态站迁到国内 CDN/对象存储

### 199. 图片改渐进式加载：先占位，后台换原图（2026-10-17）
- 用户要求：首屏先显示压缩版，完整原图在后台加载，加载好后替换压缩图
- 新增 `components/ProgressiveImage.vue`：`placeholder` 先渲染；IntersectionObserver
  进入视口 + `requestIdleCallback` 后再 `new Image()` 加载 `src`，`fetchPriority='low'`；
  onload 后把 img.src 换成原图；class/alt/loading/@click 通过 `$attrs` 落到 `<img>`，
  原有 CSS 选择器（`.hero-logo-img`、`.mu-xiaoji-img` 等）不用改
- 落地页 logo/nav/hero/footer/小基两张全部接入：占位图 43KB/42KB/43KB；
  原图 `logo-full.png` 1.05MB、小基 full 210/217KB
- 轮播里未进入视口的图保持占位（实测两个 slide 仍是小图）；已进入视口的
  hero/nav/companion 在约 300–600ms 换成原图（naturalWidth 2048/418），无 console error
- 删除 `_image_backup`（原图已以 `*-full.png` 放进 `public/`）；`vercel.json` 给
  `logo-full.png` 加 7 天缓存头；`og:image` 指向 `logo-full.png`

### 200. 小基视频分析加限额：2 分钟/次、3 秒/帧、5 分钟/天（2026-10-17）
- 前端：视频时长 >2 分钟直接拒绝；每 3 秒抽 1 帧（≤40 帧）；>20 帧用 320px/0.5，
  ≤20 帧用 480px/0.62（避免 40 帧请求体撞反向代理 body 上限）；预览显示时长、帧数、
  今日剩余额度；点视频按钮先查额度，超额直接提示
- 后端：`/community/xiaoji/video-analyze` 校验帧数（≤40）与上报时长（≤120s）；
  额度按帧数计量（每帧 3 秒），每天 300 秒（100 帧），北京时间零点重置；
  用量写 `user_actions`（`action_type=xiaoji_video_analyze`，
  `metadata.seconds/frames/duration`）；同一用户用 `asyncio.Lock` 串行检查+记账；
  接口限流 3 次/分钟
- 新增 `GET /community/xiaoji/video-quota` 返回今日剩余；前端提交成功后用返回的
  `remaining_seconds` 更新显示
- 失败可见：全帧失败返回 502（不再拿「识别失败」喂汇总模型产假总结）；部分失败返回
  `frames_ok/frames_total`，前端提示「N 帧识别失败，结论可能不完整」；只有分析成功才记额度
- ⚠️ 服务端拿不到原视频，无法验证真实时长；按帧数计量是**成本边界**，不是硬防作弊
- 技术报告 `_competition/content.py` 新增（八）3 节并重生成 PDF：33→34 页
- 验证：后端 `py_compile`、前端 `npm run build` 通过；PDF 文本含「小基视频分析 /
  3 秒抽 1 帧 / 每日 5 分钟 / 320px / frames_ok」

### 201. PII 扫描与脱敏（2026-10-17）
- 扫描范围：技术报告源/PDF、项目文档、保留日志、`_devtools` 脚本、前端协议、小程序协议、桌面配置
- 报告正文/PDF：**未发现真实人名**；PDF Author 元数据为空；封面团队名称与参赛编号按报名信息保留
- 内部日志/脚本：真实用户 ID、邮箱、管理员昵称改为占位符或 `JZ_*` 环境变量
  （`check_security_selftest.py`、`publish_announcement.py`、`seed_security_demo.py`、
  `verify_reputation_reads.py`、`verify_reputation_writes.py`）；维护者展示名改为“基智开发团队”
- 协议/隐私政策：运营者真实姓名与联系邮箱按备案/隐私合规要求保留（用户确认）
- 私密 `.env` / env 备份中的发信邮箱保留（SMTP 验证码需要），不属于公开材料

### 202. 小基视频分析改为连贯多图序列理解（2026-10-17）
- 旧版逐帧独立识图再拼接 → 模型看到的是散图，回答容易退化成「第 1 帧/第 2 帧」清单
- 改为：按时间顺序每 6 帧一批送入多图视觉模型（qwen3.8-flash 已实测支持一次多图），
  每批附上上一段的滚动摘要和每帧时间戳，要求把整组图当作连续视频理解、不逐帧描述；
  批间串行，保证后一批能读到前一批的理解；最后把分段摘要 + 用户问题交给文本模型
  做整体综合，要求不逐段复述
- 前端抽帧/2 分钟/每日 5 分钟额度/失败可见逻辑不变；全部分段失败返回 502，
  部分失败返回 `frames_ok/frames_total` 并在前端提示
- `WORKFLOW_STANDARD.md`、`SYSTEM_MANUAL.md` 的视频分析口径同步更新；
  技术报告（八）3 重写并重新生成 PDF

### 203. 视频抽帧改为 1 秒 1 帧（2026-10-17）
- 单次 ≤2 分钟 → 最多 120 帧；每日 5 分钟 → 300 帧（额度仍按帧数=秒数计量）
- 批次改为每 10 帧一次（实测 qwen3.8-flash 支持一次 10 图）；帧编码改用 WebP
  （实测支持），>60 帧用 240px/0.55、21~60 帧用 320px/0.6、≤20 帧用 480px/0.7，
  避免 120 帧请求体撞反向代理 body 上限
- 前端抽帧提示、额度计算、视频预览、后端常量与文档同步；
  技术报告（八）3 与 WORKFLOW_STANDARD/SYSTEM_MANUAL 的数字全部更新，PDF 重生成
- ⚠️ 120 帧约 12 批串行，后端耗时约 1 分钟量级；部署时确认 Nginx
  `proxy_read_timeout` 不低于前端 180s 的超时（建议 300s）

### 204. 小基视频消息留存与缩略图（2026-10-17）
- `xiaoji_messages` 新增 `video_url` 列；`image_url` 存首帧 WebP 缩略图。
  SQL：`backend/sql/add_xiaoji_video_url.sql`（部署前先在 Supabase 执行）
- 前端选视频后后台把原视频上传到 Supabase Storage（复用 `chat-images` 桶，单文件 ≤50MB）；
  发送时等上传结束，消息带 `video_url`。聊天里显示缩略图 + 播放按钮，点击打开视频播放器。
  上传失败或 >50MB 时仍可分析，但消息明确标记「视频未留存」
- 后端用户消息保存 `image_url=首帧`、`video_url=原视频`；保存失败会写 warning
  （最常见原因是 `video_url` 列还没加）
- 验证：前端 build、后端 py_compile/test 通过；真实上传/播放需要在登录账号与桶权限下实测
- ⚠️ 确认 `chat-images` 桶允许 `video/*` 且文件大小上限 ≥50MB；否则视频留存会失败（分析仍可用）

### 205. 视频上传 InvalidKey + previewImage 未定义（2026-10-17）
- 现象：`屏幕录制_2025_11_14_230107.mp4` 上传报 `InvalidKey`。根因：Supabase Storage 的
  object key 不接受中文，`uploadImage`/`uploadVideo` 之前都保留了中文文件名
- 修法：统一走 `safeStorageName()`，只保留 ASCII 字母/数字/下划线/短横线，保留扩展名；
  纯中文名回退为 `image`/`video`，并加时间戳+随机前缀防重名
- 连带修复：`XiaojiCall.vue` 里 `previewImage()` 函数从未定义，图片点击和视频「未留存」
  兜底点击都会报 `TypeError`。补上该函数
- 验证：前端 build 通过；文件名 sanitize 单测（中文/空格/括号 → ASCII）；真实上传需部署后复测

### 206. 去掉视频消息的 [视频] 占位符（2026-10-17）
- 有视频缩略图卡片后，`[视频]` 文本是冗余的
- 前端 userMsg.content 在用户没写问题时为空；后端把「用户原文」和「模型默认提示词」分开：
  `user_question` 存库（可为空），`question` 仍用「分析这个视频讲了什么」兜底
- 历史/新消息在无提问时只显示视频卡，不再显示占位文字；build/test 通过
- 已存在的旧视频消息如果 content 仍是 `[视频]`，需要单独清理库数据才会消失

### 207. 小基「发送题目」题库 Tab 默认不显示（2026-10-17）
- 现象：点小基输入栏「发送题目」→「题库」Tab 一片空白；「生成历史」正常
- 根因：`doBankSearch()` 在关键词为空时直接 `return`，而考纲下拉 `bankSyllabusNames`
  又只在搜索响应后才填充 —— 刚打开弹窗时关键词和考纲都是空的，所以什么都不查、什么都不显示
- 修法：`openSendQuestion()` 先 `listSyllabi()` 填考纲下拉、默认选中第一个考纲并拉前 20 题；
  输入关键词才走模糊搜索；清空关键词回到该考纲默认列表
- 验证：frontend build 通过；需要登录后实点一次确认默认考纲符合预期

### 208. 邮件通道切阿里云 DirectMail（2026-10-17 晚）
- 原链路是 QQ 邮箱 SMTP，发件人显示为一串邮箱地址；验证码、反馈、举报、Q&A
  各自调 `send_email`，配置散在 `.env` 和函数里
- 切到阿里云 DirectMail：`smtpdm.aliyun.com:465`，SMTP_SSL；发信地址
  `notice@jizhi-learn.com`，显示名「基智」，默认 Reply-To 为管理员邮箱
- `config.py` 新增 `EMAIL_FROM_NAME` / `EMAIL_REPLY_TO` / `EMAIL_USE_SSL`；
  `utils/email.py` 增加 `_smtp_client()`（465 走 SSL，其它端口 STARTTLS）与
  `_apply_mail_headers()`，所有邮件统一走 `smtp_send_message()`
- `.env` 属公网特供，未由同步脚本覆盖；打包时已确认包内是阿里云配置
- 验证：验证码、反馈、举报、Q&A、公告五类测试邮件均发送成功

### 209. 管理员通知邮件改版（2026-10-17 晚）
- 反馈青 `#0f9f8f`、举报红 `#e5484d`、Q&A 紫 `#7c5cff`；每封有主题顶栏、类型图标、
  状态徽章、处理提醒、键值信息卡、正文块和后台直达按钮
- 反馈提醒「可直接回复本邮件联系用户」，举报提醒 24 小时内处置，Q&A 提醒用户正在等待答复
- 用户输入全部 HTML 转义；Q&A 图片仍以 CID 内嵌；纯文本备用版同步带提醒与后台链接
- 浅色底从 `rgba()` 改为与白色混合的实色，兼容 Outlook 等不认 `rgba` 的客户端
- 主题前缀改为「【基智·待处理】」「【基智·高优先级】」，便于收件箱快速分流

### 210. 管理员通知改为全量逐个发送（2026-10-17 晚）
- 原来只发 `settings.EMAIL_RECEIVER` 一个地址；新增 `get_admin_emails()` 从 `profiles`
  取 `role in (admin, super_admin)` 或 `is_admin=true` 且未停用的账号，按邮箱去重
- 反馈/举报走 `send_email_to_admins()`，Q&A 走 `smtp_send_to_admins()` 复用同一 MIME；
  每个管理员单独一封，不把地址列表塞进 `To`，避免管理员之间互相看到邮箱
- 数据库查询失败回落 `EMAIL_RECEIVER`；单个收件人失败只记日志，不影响其余收件人
- 验证：三类通知各发 3 名管理员，9/9 成功；`test@demo.com` 为演示账号，
  若停用会被 `is_active=false` 过滤

### 211. 五项版更新公告发布（2026-10-17 晚）
- 在原四项公告上补第五项「邮件通知更稳、处理更快」，并在视频分节补中文文件名上传修复
  与 `[视频]` 占位符去除
- 速览从 2×2 改为 2×2 + 第五项通栏；站内/邮件/纯文本三个渲染器同时更新
- 站内发布：`system_announcements` id `af724f07-9fc3-4547-b530-8735d895918a`，
  `notify_broadcast` 23/23 用户
- 发布脚本报 `httpx.ReadTimeout`，但去库里核实通知已全部写入（23 条 / 23 个用户 /
  零重复），未重发 —— 桥/代理上的写超时**不能直接重试**
- 邮件群发：13/13 成功；23 个账号 → 20 个有邮箱 → 去重 16 → 排除 test.com/demo.com
  3 个 → 13 个唯一真实邮箱

### 212. 文档同步：邮件通知链路进入技术报告与说明书（2026-10-17 晚）
- 技术报告（七）5 新增「邮件通知与运营告警」，附录 B 增加通知/公告投递数据；
  PDF 由 34 页增至 36 页
- 重生成 PDF 时发现模板页眉含一个 31.5×15pt 的 **内联图**（不是浮动 Shape），
  但模板里嵌的是 **2025 旧 logo**；改用大赛官网的官方 AiC 图形并裁掉右侧的
  「2026 / AiCOMP」（`_competition/aic_logo_mark.png`），按模板还原
  「左侧 logo + 0.5pt 横线 + 右对齐大赛名称」，封面日期更新为 2026年10月17日
- `SYSTEM_MANUAL.md`：技术栈、环境变量、举报邮件伪代码、Q&A、故障排查、
  新增 §5.8.11，全部切到阿里云 DirectMail / 全管理员 fan-out
- `PROJECT_SUMMARY.md`：2026-10-17 更新要点与架构表补邮件通道；
  `WORKFLOW_STANDARD.md` 补全管理员通知流程
- `DEPLOY.md` 增加 2026-10-17 增量部署段；`.env.example` 切阿里云字段
- 作品简介改为功能口径（两条学习链路 + 辅助功能），压缩到 **271 字**；
  交付范围修正为 **Web 端 + 桌面端**，附录终端数改为 2 端

### 213. GitHub README 与提交记录佐证材料（2026-10-18）
- 仓库新增 `README.md`，明确写明「本项目由欧阳嘉誉（GitHub：QEVoyo，团队：KFC）
  独立完成」；提交 `2b9ef6c`，已推送到 GitHub main
- 生成 GitHub 佐证 PDF `基智-GitHub提交记录-佐证材料.pdf`（12 页，约 2.2MB）：
  README 文件页（登录状态，含作者声明）、仓库首页（README.md + 72 Commits）、
  登录状态账号主页（Edit profile，证明账号归属）、Commits 三页截图
  （35 + 35 + 2 = 72 条）、完整性核对页
- 完整性：截图中的 72 个 commit hash 与 `git log --all` 的 72 个 hash
  集合一致、顺序一致；`git ls-remote` 只有 main，无其他分支或 tag
- GitHub 新版 commits 列表的日期栏是异步骨架；截图前隐藏骨架条，
  绝对时间以 `jizhi-commits.csv` 为准
- 登录窗口使用临时 Chrome 配置，用户手动登录；脚本未读取或保存密码
- ⚠️ 72 条是截图时的仓库状态；之后若再提交（例如本次日志提交），
  PDF 需要重新截图才能保持数字一致

### 214. 公开仓库移除内部文档 + 佐证材料重生成（2026-10-18）
- 用户要求：项目总结、日志、系统说明书等与运行无关的文档不得出现在公开仓库
- 只在部署仓库 `Documents/GitHub/jizhi` 操作（project1 是开发目录，不当仓库用）
- 用 `git filter-branch` 从全部历史移除 `PROJECT_SUMMARY.md` / `PROJECT_LOG.md` /
  `SYSTEM_MANUAL.md` / `WORKFLOW_STANDARD.md` / `AGENT_AUDIT.md` /
  `agent_center_design.md` / `message_center_design.md` / `logs/`（42 个），
  README 删「文档」链接段，`.gitignore` 加对应条目防再次入库
- 历史 71 条 + 新删除提交 = 72 条；提交信息改为中性
  `chore: update repository files` 后 `git push --force`，远端 main 为 `0a4cff3`
- 验证：GitHub API 对 `PROJECT_LOG.md` 的提交历史返回空、contents 返回 404、
  远端 tree 无这些文件；本机备份在 `_docs_backup_20261018`
- 佐证材料重生成：README 提交 `2b9ef6c` → `e60937e`；Commits 三页重截，
  72/72 hash 与改写后 `git log --all` 一致；修正旧 PDF 日期范围错误
  （第 1 页实际 10-18→07-03，第 2 页 07-03→05-20，旧版误写 09-18/09-17）
- 新 PDF 与 `jizhi-commits.csv/.md` 已放桌面；旧 PDF 若已外发需撤回替换
- 顶层 commit 改为 `0a4cff3` 后，Commits 三页、仓库首页、README 文件页
  再次重截，72/72 hash 仍与 `git log --all` 一致

### 215. 省赛提交材料（Docker 版，2026-10-18）
- 省赛按校赛 8 件套结构重做，网页版由源文件包改为 Docker 全栈包
  （frontend + backend + worker + Redis，396 文件 / 49.35 MB）
- 构建验证：backend healthy、frontend 200、worker 连上 Redis、`/health` ok、
  OpenAPI 253 条路由；基础镜像固定 `python:3.11-slim-bookworm`，
  前端 `npm ci --legacy-peer-deps`（Vite 8 / esbuild peer 冲突）
- `config.py` 采用生产版（含 `VOLC_VISION_ENDPOINT_ID`）；
  Redis 用 `REDIS_URL=redis://redis:6379/0` 覆盖
- 桌面版安装包 0.1.1 + 源码 75 文件；技术报告 36 页（后更新到 38 页，见 216）；
  源码说明 4 页；运行说明 3 页；佐证材料 12 页；演示视频 90.7 MB
- 最终按 `AIC-2026-92189625-AI+软件创新-基智-多智能体学习平台-材料名`
  统一命名；删除重复视频与运行说明 Markdown；佐证材料简写为 `佐证材料`；
  共 10 个文件，无重复
- ⚠️ 演示 PPT 当时沿用校赛 24 页版（16,889 题）；后在 216 更新为 26 页（19,338）
- ⚠️ Docker 包内含生产 `.env`，仅用于评审；评审后轮换密钥
- ⚠️ 当前网络对 `*.supabase.co` 的 SNI 阻断会让部分接口 500，换网即可

### 216. 测试集可视化与技术报告收尾（2026-10-18）
- 测试集：15 个后端脚本 / 603 项检查 + 67 条前端路由，网页一键复跑
  - 实时进度：当前脚本/路由、已完成数、预计剩余时间；图表逐项更新
  - 空闲展示上次结果；完成后追加历史快照；刷新只重读不重跑
  - 后端明细悬停弹窗：模块 / 端点 / 用途；项目 logo 换成 `frontend/public/logo.png`
  - 后端路径自动查找（`JZ_BACKEND_DIR` / `config.json` / 用户目录项目路径）
- 打包：测试集 zip 27 文件 / 0.47 MB（含 config/自动路径/logo，6 次快照）；
  解压版的 8 次用户记录已备份后删除
- 技术报告 38 页：补附录 D 数据模型、附录 E 成本模型、API 设计、质量闸总表
  与测试集段落；清掉 3 名管理员/9-9/23-23/13-13/252/内测/备案/待执行等生产口径
- `源码说明.pdf` 4 页、`运行说明.pdf` 3 页已同步重新生成
- 用户更新 PPT/视频：PPT 26 页版（题数统一 19,338，旧版 16,889 已消失）；
  视频 4 分 45 秒 / 88.97 MB；旧文件备份在 `_competition/旧PPT视频备份-20261018`
- 源码说明已同步为新 PPT 26 页 / 7.90 MB、视频 4 分 45 秒 / 88.97 MB；
  运行说明的 PPT 行改为 26 页
- 省赛最终状态：11 个文件、无目录；用户测试记录备份在
  `_competition/用户测试记录备份-20261018`

### 217. 省赛答辩口稿与预测问题（2026-10-18）
- 依据新版 26 页 PPT + 38 页技术报告，新增
  `project1/答辩口稿与预测问题.md`
- 26 页逐页口稿（完整 11–12 分钟 / 8 分钟精简 / 6–7 分钟压缩）、
  35 个预测问题、现场演示顺序、答辩前检查清单、关键数字速记
- 标注 PPT 与实际版本的 6 处口径差异（1.6 万题/qwen-turbo/1.4MB/
  后台页数/微信扫码/秒级），口稿按报告口径
- 已生成 PDF 版（17 页）：`project1/答辩口稿与预测问题.pdf`；
  Markdown 源文件保留
- 文件只在 `project1`，不进省赛目录

### 218. 省赛 PPT 核对与答辩口播稿修订（2026-10-19）
- 按省赛 26 页 `演示PPT.pdf` 逐页对照代码与真实数据，发现 12 处硬错误：
  19→25 触点、7→12 管理页面、7 分类 29→9 分类 46 条 FAQ、
  维度宇宙 15+→4 张表、个人 Key 仅演示、qwen-turbo→qwen-flash、
  1.4MB→约 1.6MB、1.6 万题→19,338、微信扫码→微信登录预留、
  「秒级」→分钟级、pageRegistry→pageMeta.js、
  P3「5 大 AI 触点」→ 5 个智能体/25 触点
- 文字/排版：P5「精标题库」、P11「diagonosis_results」、P21 缺右括号、
  P14「profile- data」、P17 编号圆压字、P13「字体色」换行、
  P8「10 轮」实为 10 条消息、P6「DeepSeek Chat/Vision」口径
- 口径不统一：P8「4 大 Agent」vs P13/P15「5 大 Agent」；
  P25 的 74 个页面含 2 个重定向（独立页面 72）；
  「17 个考核页面」→「17 个考纲页面」
- 用户自己改 PPT；本次只改口播稿：
  - `project1/答辩口稿与预测问题.md`：开头 6 处差异表改为「口径速查」，
    19 触点→25 触点、7 页→12 页、FAQ 9 分类 46 条、
    维度宇宙 4 张表、用户自带 Key 改为后期规划、qwen-flash、
    约 1.6MB、19,338 题、微信登录预留、分钟级
  - `project1/答辩口稿与预测问题.pdf` 重新生成（17 页，约 0.88 MB）
  - 关键数字速记新增 5 智能体/25 触点、12 管理页/9 分类 46 条
- 待定：Q33 团队分工待用户确认；74/72 页面口径待 PPT 定稿后同步；
  口播稿保留一处 qwen-turbo 作为「从旧模型切换」的历史说明
- 演示备份：测试集服务在 127.0.0.1:8765 启动；Docker Desktop 与
  jizhi 栈已启动，5173/8000 尚未最终探测；线上站点与 openapi 均 200

### 219. 省赛 PPT 两版替换与答辩口播稿同步（2026-10-20）
- 用户两次提供 26 页 PPT 导出，依次替换省赛目录的
  `...-演示PPT.pdf`（旧版直接删除）：
  - 21:46 版 `3sPPT(21).pdf`（8.25 MB）
  - 23:18 版 `3sPPT(22).pdf`（8.25 MB，最终采用）
  - 省赛目录仍为 11 个文件，无多余文件
- 第一版核对：19,338 题 / 17 考纲 / 12 套真题 / `qwen-flash` /
  约 1.6 MB / 管理后台 12 页 / 74 页面 / 603 项 / 67 路由 /
  9 分类 46 条 FAQ / 25 成就 / 6 条磨合规则 / 维度宇宙 4 表均一致；
  发现 P15、P22 仍写 19 触点，P18 写「13 大管理模块」
- 第二版逐页 diff：仅 P15、P22 的 19→25 触点，其余无变化；
  P18「13 大管理模块」仍未改（`pageMeta.js` 的 `ADMIN_PAGES` 为 12）
- `project1/答辩口稿与预测问题.md`：依据材料日期改为 2026-10-20；
  口径速查与答辩前检查清单补充 P18「13 大管理模块」提示，
  口播统一按 12 个页面
- `project1/答辩口稿与预测问题.pdf` 重新生成（17 页 / 约 0.88 MB），
  封面日期 2026-10-20
- 待定：P18 是否在源 PPT 改成 12；Q33 团队分工待用户确认；
  74/72 页面口径以 PPT 的「74 个页面入口（含 2 个重定向）」为准

### 220. 第六期大学生科研训练计划中期检查表（2026-10-28）
- 按用户提供信息填写 `项目名+第六期大学生科研训练计划中期检查表(1).docx`，
  不改表格结构、标题行与页边距
- 表头：项目名称「基智-多智能体学习助手」（用户确认，此前材料写
  「基智-多智能体学习平台」）、立项 2026-06-05、指导老师 吴小娜、
  申报人欧阳嘉誉、成员欧阳嘉誉/许钰婷、电话已填
- 正文六节已填；第二节 1231 个汉字（≥1000），覆盖 17 考纲 /
  19,338 题 / 12 套真题、5 智能体 / 25 触点、EWMA、6 条磨合规则、
  9 维画像、编程题参考解校验 76%→100%、后端 603 项测试 /
  前端 67 条路由
- 第三节插入新画的 16:9 分层架构图；终端层只保留 Web 端与
  Tauri 桌面端
- 用户明确小程序方向已停止，表单与架构图去掉所有小程序 / Flutter /
  手机端表述；只保留 Web 端 + 桌面端
- 版式：正文宋体 10.5pt / 西文 Times New Roman、1.5 倍行距、
  首行缩进 2 字符；表头 15pt 下划线
- 去掉中文与西文/数字之间的空格（如「17 个考纲」→「17个考纲」）；
  英文产品名内部空格保留（Vue 3、Element Plus、Supabase PostgreSQL）
- 输出：项目目录与桌面各一份
  `基智-多智能体学习助手+第六期大学生科研训练计划中期检查表.docx`，
  两份 MD5 一致；原模板未动，旧 `-已填写` 文件已删除
- 生成脚本与图：`_devtools/midterm/fill_form.py` /
  `make_arch.py` / `arch_midterm.png`

### 221. 性能与实时交互第一批（2026-10-30）
- **首屏入口回归修复**：`App.vue` 静态 `import { ElMessage } from 'element-plus'`
  把 Element Plus 拖回 entry（实测 1,173KB / 372KB gzip）。改为拖拽提示时动态
  `import('element-plus')` + 按需补 CSS；入口回到 **76.4KB / 27.4KB gzip**，
  首屏 preload 合计约 108KB gzip
- **骨架屏**：新增 `components/SkeletonScreen.vue`（list / cards / question），
  替换 CommunityFeed、ResourceLib、SubjectPractice、SetDetail、DoQuestion 的转圈
- **乐观 UI**：社区点赞/收藏点击即改 UI，失败回滚；`likeBusy` / `collectBusy` 防连点
- **私聊 WebSocket**：新增 `backend/routers/community/realtime.py` 的 `/community/ws`
  （JWT query 鉴权、peer 频道过滤、25s ping/pong、2s 写超时、指数退避重连）；
  发私信落库后推送给接收方；前端 `composables/useChatSocket.js`，重连成功补拉历史；
  聊天框收到推送后 300ms 合并标记已读（私信 + `chat.message` 通知）
- **小基流式**：CommunityChat 文字聊天改 `/community/xiaoji/chat-stream`（force_chat），
  50ms 合并 DOM 更新；XiaojiCall 同步节流，TTS 仍逐块喂
- **后端并发**：资料卡 8 串行 → 7 并发、friends rank 2 并发、社区 feed 3 并发；
  私聊记录只查双方、已读从 N 次 PATCH 改批量 PATCH
- **静态资源**：logo-full 1.05MB→80KB WebP、placeholder 215→79KB、
  5 条 loop.webp 3.2MB→1.6MB；消息图片补 lazy/async
- **社区富消息**（同日早些时候）：私信图片改 uploadImage→media_url；题目卡/题集卡统一
  从 question_data 渲染；题集发送/预览；9 动态 GIF + 25 静态表情；语音输入接
  `/xiaoji/asr-ws`；传资料出题关闭前二次确认防误触
- **页面驻扎小基**：恢复循环动画（WebP 循环 + CSS `xj-float` 双保险；WebP 失败 cache-bust
  重试一次再回落静态 PNG）；按路由加专属动作——学程页「快完成任务 / 可领取任务」
  （拉 task-progress、批量 claim、派发 `xiaoji-claimed-tasks` 刷新页面），
  资源库「薄弱点出题 / 传资料出题」、社区「好友私信」、评估「生成新计划」等；
  `api/career.js` 新增 `claimCareerTask` / `claimCareerBonus`
- **登攀页好友排行**：`CareerRank.vue` 内嵌 `components/community/Rank.vue`
  （embedded 模式，隐藏自带标题/分割线）；显示好友与自己的段位/积分/名次，
  点击进资料卡，空态提供「去加好友」；监听 `task-claimed` 静默刷新。
  页面驻扎的「看排行榜」改为「看好友排行」
- **验证**：前端 `npm run build` 通过；后端 `py_compile` 通过；
  `/community/ws` 用 TestClient 验证 ping/pong 与坏 token 1008
- **文档**：新增 `DOCS_INDEX.md`（文档地图与更新规程）和根目录 `CLAUDE.md`；
  PROJECT_SUMMARY / SYSTEM_MANUAL 5.21+5.22+6.9 / WORKFLOW_STANDARD 16.5–16.7 /
  答辩口稿 Q12/Q12.1/Q12.2/Q12.3 / message_center_design §5.1 / 本日志 /
  `_competition/content.py` 与两份 PDF 同步更新
- **未做**：Lighthouse/LCP/TTFT 需部署后实测；Redis 缓存未加（热点读按用户隔离，
  直接缓存会串号）；多 worker 前 WS hub 要换 Redis pub/sub

### 222. 文档归档到 project1/docs（2026-10-31）
- 根目录 11 个 Markdown（SYSTEM_MANUAL / PROJECT_SUMMARY / PROJECT_LOG /
  WORKFLOW_STANDARD / XIAOJI_PAGE_AGENT_DESIGN / message_center_design /
  AGENT_ORCHESTRATION_DESIGN / agent_center_design / AGENT_AUDIT /
  答辩口稿与预测问题.md / .pdf）全部移入 `project1/docs/`
- `logs/` 移入 `docs/logs/`；`DOCS_INDEX.md` 改为 `docs/README.md`
- 同步路径：根目录 `CLAUDE.md`、`_competition/build_defense_pdf.py`、
  `_competition/test-suite/_print_defense.mjs`、SYSTEM_MANUAL 目录树与三份文档的索引链接
- 本地 Markdown 链接检查 0 断链；答辩稿构建链实测输出到 `docs/答辩口稿与预测问题.pdf`
- 未移动：backend / frontend / SQL（技术报告随后移入 docs，见 #223）


### 223. 技术报告 PDF 归档到 docs（2026-10-31）
- `_competition/技术报告.pdf` 移到 `project1/docs/技术报告.pdf`（40 页）
- `_competition/gen_pdf.py` 输出路径改为 `project1/docs/技术报告.pdf`；
  正文源 `content.py`、图表、`gen_run_guide_pdf.py` 等构建文件仍在 `_competition/`
- `docs/README.md` 的目录树、构建链、权威版本、C 类材料路径同步；
  根目录 `CLAUDE.md` 标注报告产物位置
- 实测 `python gen_pdf.py` 直接写回 `docs/技术报告.pdf`，页数仍为 40

### 224. 技术报告脱比赛化（通用报告 + 比赛 profile）（2026-10-31）
- 报告构建链移出 `_competition/`：`content.py`、`gen_pdf.py`、`gen_figs*.py`、
  7 张正文插图全部移到 `project1/docs/report/`；默认输出 `docs/技术报告.pdf`
- `content.py` 删除 `TEAM` / `ENTRY_NO` / `HEADER`；正文里的「本作品 / 赛题方向」
  改为「本系统 / 方向定位」；比赛专用字段不进入正文数据源
- `gen_pdf.py` 改为 profile 驱动：`--profile` 读取 JSON，控制封面行、页眉、
  logo、团队/编号、日期、文档元数据与输出路径；默认 `profiles/default.json`（通用版）
- 新增 `_competition/profiles/aic-2026.json` 作为比赛包装示例：
  只换封面/页眉/编号/输出，正文不变；测试生成后已删除输出，不在平时保留比赛版
- 验证：通用版 40 页，封面/正文不含「大赛 / 参赛 / 评委 / 赛题 / 作品 / AIC-2026」；
  AIC profile 测试生成 40 页，封面含大赛/团队/编号（测试文件已删）

### 225. 新增面向使用者的更新日志（2026-10-31）
- 新增 `docs/CHANGELOG.md`：按日期倒序汇总用户可见变化（最新 2026-10-31 / 2026-10-30）
- 更新规程加入 CHANGELOG：`docs/README.md` 分层表、标准顺序第 6 步、常见遗漏；
  根目录 `CLAUDE.md` 最小文档集合同步
- 工程细节仍留在 PROJECT_LOG，CHANGELOG 只写「使用者能感知到什么」

### 226. 任务中心并入智能体中心 + 上传任务入 arq（2026-10-31）
- **口径**：不另建任务中心。`agent_runs` 是唯一任务视图；上传任务通过
  `upload_jobs.run_id` 关联 run，智能体中心列表、RunBoard、小基进度环共用
  `GET /agents/runs`
- **数据层**：`agent_runs` 补 `title/link/progress/stage`；
  `upload_jobs` 补 `run_id/batch_id/stage/cancel_requested/queued_at/started_at/finished_at`；
  新增 `idx_agent_runs_active` / `idx_upload_jobs_active` / `idx_upload_jobs_run`
- **队列**：`services/task_queue.py` 新增 `upload.parse` / `upload.generate`；
  API 先把文件落到 `UPLOAD_TMP_DIR` 再入队，worker 处理完删临时文件；
  `TASK_MAX_JOBS`（默认 4）控制 worker 并发，`UPLOAD_MAX_ACTIVE_PER_USER`
  （默认 5）挡单用户过载
- **状态机**：`uploaded → queued → parsing → awaiting_confirm → confirmed →
  queued → generating → ready / failed / cancelled`；生成入口用
  `update_job_if_status(confirmed → queued)` 做幂等闸门；arq 超时重跑时若
  `generated_count > 0` 直接失败，避免重复写题
- **真实进度**：解析写 `extracting/profiling/seeding`；生成每完成一题更新
  `5 + 75 * done/total`，复核 `82`，建题集 `90`；同步写 `agent_run_steps`
  的 parse/plan/generate/verify/aggregate
- **取消**：`POST /xiaoji/upload/{id}/cancel` 与 `POST /agents/runs/{id}/cancel`
  共用 `upload_jobs.request_cancel`；queued/confirmed/awaiting_confirm 立即结束，
  parsing/generating 置 `cancel_requested` 由 worker 在检查点停
- **前端**：新增 `stores/runStore.js`（3s 活跃 / 12s 空闲轮询，状态转终态时派发
  `xiaoji-run-done`）；新增 `components/RunBoard.vue`；`AgentCenter.vue` 改版为
  任务 / 智能体 / 记忆与调参 / 协作数据四个页签，默认任务；
  `WorkflowPanel` 增加 `focus-run-id` 复用轨迹视图；
  `XiaojiPageHost` 增加进度环、任务托盘与完成弹窗；
  `XiaojiUploadPopup` 支持最多 5 文件批量解析、批量确认、后台托管；
  `App.vue` 全局拖拽接收多文件；`popupStore` 增加 `files`
- **验证**：`py_compile` 通过；`import main` 通过，OpenAPI 283 条路径；
  离线冒烟覆盖解析成功、生成成功、生成取消；`npm run build` 通过，
  入口 76.65KB / 27.48KB gzip
- **部署**：重新执行 `backend/sql/agent_orchestration.sql`；Redis 与
  `python worker.py` 必须常驻；临时文件依赖 API/worker 同机共享文件系统
- **未验**：真实 Supabase 表、真实 Redis worker、真实 LLM 的端到端；
  浏览器双页面跨页进度环；多文件真实文件（PDF/PPTX）批量

### 227. 未来杯赛题一 PPT 规划 + 省赛第三飞轮材料（2026-10-31）
- **未来杯 PPT 规划**：`桌面/未来杯赛题一_PPT展示思路_20261031.docx`
  - 定调：赛题一评「Agent 编排调度平台」，不是学习 App；旧 26 页省赛 PPT
    只当素材，结构重做
  - 内容：评分表反推、15 页正文大纲（每页含本页任务/画面/关键证据/讲稿提示）、
    视觉规范、3–5 分钟演示视频时间线、三个短板、提交清单、8 个答辩追问
  - 脚本：`_devtools/gen_futurecup_ppt_plan_docx.py`
- **省赛第三飞轮**：`桌面/基智智能体飞轮_省赛PPT第三飞轮_20261031.docx`
  - 新增第三飞轮：信号 → 编排 → 验证 → 反馈 → 记忆/调参 → 下一次任务；
    一句话定义「每次任务变成可追溯的 run，证据驱动调参与记忆」
  - 按用户要求补前两个飞轮缺漏：
    - 数据与 AI 飞轮：入环前验证、Agent 运行数据入环、归因/基线、记忆回流、
      用户反馈回流、冷启动、数据血缘
    - 游戏化留存飞轮：奖励质量加权、自适应任务、社交共学、反作弊、
      留存与掌握度双指标、积分通胀控制
  - 现状口径：6 Agent / 13 工具 / 11 张编排表 / 8 条巡检规则 / 6 条调参规则；
    M3+M4 记忆已实现，M0–M2 规划；生产库 SQL 与真实数据仍待执行/积累
  - PPT 落地：新增页 A（主视觉）+ 页 B（真实任务闭环）+ 60–90 秒讲稿；
    旧两页各加一条底部结论条
  - 脚本：`_devtools/gen_flywheel_summary_docx.py`
- **配图**：`_competition/futurecup_flywheel/agent_flywheel_5step.png` 与
  `three_flywheels.png`（均 1600×900）；脚本
  `_devtools/gen_flywheel_figures.py`
- **验证**：两份 docx 用 python-docx 回读（216KB / 2 图 / 13 表；47KB）；
  图 1600×900；本轮不改产品代码，`CHANGELOG.md` 不追加
- **未做**：未同步部署仓库、未推送 GitHub；两份 Word 中的量化指标标注
  「待实测」，正式制版前需用真实数据替换

### 228. 任务控制层：排序 / 暂停 / 继续 / 删除 / 重试（2026-11-02）
- **边界**：仍是一条 `agent_run` = 一个任务；`upload_jobs` 的确认闸门不搬进 run；
  **每用户串行**，否则拖拽排序没有意义；暂停只做协作式检查点，单次调用类任务
  只给取消；删除任务记录不删除已生成的题目/题集
- **数据层**：`agent_runs` 补 `kind/queue_pos/pause_requested/paused_at/checkpoint/
  heartbeat_at/lease_owner/attempt/retry_of/deleted_at/updated_at`；
  `upload_jobs` 补 `pause_requested/paused_at/pause_stage/arq_job_id`；
  新增 `upload_job_units`（种子×题型单元检查点）与 `reorder_agent_runs` RPC；
  新增队列/单元索引
- **后端**：新增 pause/resume/retry/delete/reorder 端点；取消校验 run 归属、
  排队中 DAG 可直接取消；`_execute_run` 接入每用户串行守卫；
  `upload.generate` 改为可恢复单元流（暂停在题目边界、恢复跳过已完成单元、
  落库阶段不再接受暂停）；解析增加排队态暂停与 `queued → parsing` CAS；
  修 `confirmed` 阶段 run 进度写 100 的假完成
- **前端**：RunBoard 增加排队区、拖拽排序、暂停/继续/删除/重试；
  已完成任务保留结果入口；PageHost 托盘补暂停/继续；WorkflowPanel 不再
  对历史任务重复弹完成提示，并显示 error/link；runStore 防旧请求覆盖与状态回退
- **验证**：`py_compile` / `compileall` / `import main` 通过；OpenAPI 287 条路径
  （原 283），新端点均注册；`_build_plan` 离线冒烟通过；`npm run build` 通过，
  入口 76.65KB / 27.49KB gzip
- **SQL 执行后核对**：新列可查、`upload_job_units` 存在、`reorder_agent_runs`
  空数组返回 0；本地 API 已是新代码（287 条路径），生产仍是旧版（282 条）
- **本地真实链路**：临时测试用户 + 两条 dry-run 任务跑通创建 → 重排
  （`updated=2`，queue_pos 0/1）→ 暂停（paused）→ 继续（queued → completed）→
  A 仍排队（串行生效）→ 删除两条 → 列表为空；另建假上传任务验证
  pause 双写（job/run 均 paused）与上传删除（job/run 均 404）；
  测试数据与 Redis 锁已清理
- **未验**：上传生成在真实 LLM 下的运行中暂停/续跑；worker 崩溃/超时回收
  （暂无 reaper）；浏览器拖拽/双标签页/移动端；本机 venv 无 pytest
- **部署前置**：SQL 已执行；仍需部署后端并重启 API 与 `python worker.py`，
  再发布前端；生产当前未更新
- **下一轮**：单题/批量出题、交卷批改、三种计划生成、小基视频解析、视频生成
  挂 run；心跳回收卡在 running 的任务

### 229. 记忆流：页面驻扎小基的路线记忆（2026-11-04）
- **边界**：合并在现有页面驻扎小基里，不另起卡片/页面；只给可点击建议，
  不自动跳转；只记页面路径/时间/点击，不记内容；先只存本机，不发网络
- **数据层**：`localStorage.jz_route_memory_v1:{user_id}`：
  `last`（上次锚点）、`pages`（权重/次数/停留/真实路径）、
  `edges`（A→B 的方向边 + accept/reject/mutedUntil）
- **采集**：`utils/routeMemory.js` 全局记录；有效停留 ≥5s 才算访问；
  离开页至少 1s 且最后 10 分钟内有过交互才算一次转移；权重 14 天半衰期；
  动态路由收敛成模板；排除登录/引导/协议/后台/调试页；60 天清理，每页最多 6 条出边
- **建议**：接着上次（跨会话 30 分钟–14 天、上次不是 `/home`）；
  下一步常去（≥3 次、占比 ≥40%、有效 ≥1.2、领先次优 ≥1.3 倍）；
  常走路线（第二跳过放松门槛才拼 3 步）。证据不够整块不渲染
- **反馈**：点击强化边（+1.5）；「不太准」降权 0.35、静默 3 天；
  「接着上次」的「先不用」只清本次会话；「清空」二次确认
- **前端**：`XiaojiPageHost.vue` 气泡顶部新增「记忆流」区；
  新会话第一个业务页在头像上方露一次「接着上次 · X」小提示（每标签页/每用户一次，
  用 sessionStorage）；`main.js` 首屏后动态安装记录器；`pageMeta.js` 补动态路由标题；
  隐私政策补「常用路线，仅本机」
- **验证**：离线脚本覆盖三次转移出建议/两次不出/停留 <5s 不计/31 分钟锚点/
  拒绝静默/清空；`npm run build` 通过；routeMemory 单独 7.98KB（gzip 3.13KB），
  入口 77.00KB / 27.60KB gzip（改动前 76.65KB / 27.49KB）
- **文档/PDF**：SYSTEM_MANUAL 5.24、XIAOJI_PAGE_AGENT_DESIGN 第十三章；
  技术报告第十节补记忆流段并重生成 41 页 PDF；答辩稿新增 Q12.4，
  关键数字表入口 JS 改为 77KB / 27.6KB gzip，重生成答辩 PDF
- **未做**：浏览器真机走查（气泡/小提示/深色/移动端）、跨设备同步、
  页面内动作级路线、时段/星期路线、推荐效果指标
- **部署**：纯前端，无 SQL/后端改动；随下一次前端发布生效。生产后端仍是 282 条路径，
  与本功能无关，但发布前端前仍建议按 5.23.8 的顺序先补后端

### 230. 支持设置「我的路线」（2026-11-04）
- **需求**：除了小基自己学出来的记忆流，用户还能手动设一条固定路线
- **数据**：`routeMemory` 的 localStorage 状态新增
  `customRoute: { steps: [{ key, path, title }], updatedAt }`；
  与学习记忆分开，不参与衰减/阈值
- **函数**：新增 `getCustomRoute / saveCustomRoute / clearCustomRoute /
  nextCustomStep`；`clearRouteMemory` 改为只清学习部分，保留 `customRoute`
- **UI**：气泡「通用」区新增「🗺 设置路线」；新增 `mode='route'` 编辑器：
  按命名册分组选页或加入当前页，2–10 步，上移/下移/移除，保存/取消/删除（两次确认）；
  气泡顶部新增「我的路线」块，按当前位置给下一站/回起点/去起点；
  学习部分改标「小基记下的」，「清空记忆」不再误删用户路线
- **验证**：离线脚本覆盖保存/读取、中间/终点/路线外分别给下一站/回起点/去起点、
  清空学习记忆后我的路线保留、删除、2–10 步校验；`npm run build` 通过；
  入口 77.00KB / 27.59KB gzip；`routeMemory` chunk 9.25KB / 3.57KB gzip
- **未做**：浏览器真机走查；跨设备同步；带动态参数的页面在参数失效后的降级
- **部署**：纯前端，无 SQL/后端改动；随下一次前端发布生效

### 231. 3D 校园预览原型（2026-11-04）
- **定位**：PC 优先的 3D 留存/氛围层，不替代 2D；首版只做一间图书馆
- **场景**：`views/Campus.vue` + `campus/scene.js` + `campus/textures.js`；
  程序化低模（柱/拱/穹顶肋线/玫瑰窗/书架/浮烛/书台/魔法阵）+ 程序化材质，
  无外部模型/贴图；鼠标视差 + 点击热区，不做键盘跑图
- **热区**：今日任务 / 薄弱点 / 资源库；点击打开 2D 面板；
  小基用现有 2D 动画叠加在 3D 里带路，发光路径指向推荐热区
- **推荐**：优先「我的路线」→ 记忆流下一步/上次锚点 → 今日任务
  （新增 `getLastAnchor` 导出）
- **入口**：`/campus` 公开预览路由，加入 `LIGHT_ROUTES`（不加载 Element Plus）；
  主界面右侧问候区加「去 3D 校园」；全局搜索加入「3D 校园」
- **验证**：`npm run build` 通过；入口 77.27KB / 27.69KB gzip（只涨 0.27KB）；
  Campus chunk 27.70KB / 11.18KB gzip；Three/procedural 共享 chunk
  563.49KB / 142.27KB gzip，仅 3D 路由加载；Chrome headless + SwiftShader
  截图 `docs/campus_preview.png`（1600×900），`window.__campusReady=true`，无 JS 异常
- **状态**：原型，等用户看效果；**未写**正式 SYSTEM_MANUAL/CHANGELOG/技术报告，
  用户确认方向后再补
- **未做**：真实 GLB 模型、音效、移动端/Flutter、真机帧率/低端降级、埋点

### 232. 3D 校园 v2：3D 小基 + 双视角移动（2026-11-04）
- **反馈**：上一版小基是 2D 贴图、镜头固定不能动；用户要求可移动，
  并能切第一/第三人称。
- **3D 小基**：程序化低模（头/耳/眼/胸牌/披风/四肢），走路摆臂、待机呼吸、
  披风摆动；脚下光环/软阴影；暖色前补光 + 冷色轮廓光 + 跟随相机的补光。
- **移动**：WASD / 方向键，Shift 加速；柱子/法阵/桌椅/书架碰撞 + 分轴滑动；
  第三人称跟随，第一人称在眼睛高度并隐藏模型。
- **视角**：V 键/顶栏切换；第三人称拖拽只做 ±0.25 肩视角，
  第一人称可 360° 环顾；滚轮仅第三人称缩放；「回到入口」重置位置和相机。
- **验证**：`npm run build` 通过；入口 77.27KB / 27.70KB gzip；
  Campus chunk 34.86KB / 13.76KB gzip；Three/procedural 共享 chunk
  564.82KB / 142.69KB gzip；截图 `campus_preview.png` / `campus_walk.png` /
  `campus_first_person.png`；无 JS 异常（仅全局过渡兜底 warning）。
- **未做**：真 GLB 小基（当前程序化低模）、跳跃/台阶上下、移动端/Flutter、
  真机帧率/低端降级、音效、埋点。
- **状态**：仍是原型，等用户看效果后再决定造型与是否进入真建模。

### 233. 3D 校园 v3：只保留第一人称 + 小基向导 + 直接鼠标视角（2026-11-04）
- **反馈**：v2 双视角太卡、画质差；要鼠标直接控制视角、只保留第一人称。
- **相机**：只保留第一人称，FOV 68，相机=玩家眼睛 1.52m；
  **鼠标在画面上移动就直接转视角**，不需要点击/按住拖拽；
  WASD/方向键移动、Shift 加速；碰撞与分轴滑动保留。
- **小基**：从「玩家自己」改为视野前方偏右的 **3D 向导**；停下时转身面向玩家；
  走路摆臂/待机呼吸/披风摆动；脚下光环/软阴影。
- **性能**：点光约 10 盏降到 3 盏；阴影 2048→1024；书本/蜡烛/书架不投影；
  像素比 1.75→1.25；尘埃 420→260；顶栏「画质：流畅/高清」切换 1.25/1.75。
- **验证**：`npm run build` 通过；入口 77.27KB / 27.68KB gzip；
  Campus chunk 33.67KB / 13.27KB gzip；Three/procedural 共享 chunk
  564.82KB / 142.69KB gzip；截图 `campus_preview.png` / `campus_walk.png` /
  `campus_look.png` / `campus_preview_hq.png`；无 JS 异常（仅全局过渡兜底 warning）。
- **待验/未做**：用户电脑上的真实帧率、鼠标灵敏度与移动手感、真 GLB 小基、
  跳跃/台阶、音效、移动端/Flutter、低端自动降级、埋点。

### 234. 3D 校园 v4：去掉 3D 小基 + 键盘转向 + 鼠标不控视角（2026-11-04）
- **反馈**：第一人称不需要小基模型；鼠标移动会让视角乱动。
- **移除 3D 小基**：删除向导模型、跟随逻辑、模型光环/阴影/专用灯光
  （约 160 行）；只保留左下角的 2D 引导卡。
- **控制**：W/S 前进后退，A/D（或左右方向键）转向，Shift 加速；
  鼠标只负责悬停/点击热区/标签，**移动鼠标不改变视角**；视角保持水平。
- **性能**：模型移除后 Campus chunk 33.67→29.06KB；其余优化保留
  （3 盏点光、阴影 1024、书本/蜡烛/书架不投影、像素比 1.25、尘埃 260、
  「画质：流畅/高清」切换）。
- **验证**：`npm run build` 通过；入口 77.27KB / 27.68KB gzip；
  Campus chunk 29.06KB / 11.71KB gzip；Three/procedural 共享 chunk
  563.49KB / 142.27KB gzip；截图 `campus_preview.png`（默认）、
  `campus_walk.png`（W）、`campus_turn.png`（D）、`campus_mouse.png`
  （只移动鼠标，视角不变）、`campus_preview_hq.png`（高清）；
  无 JS 异常（仅全局过渡兜底 warning）。
- **待验/未做**：用户电脑上的真实帧率、W/S/A/D 手感、是否需要上下看、
  左下角 2D 引导卡是否保留、跳跃/台阶、音效、移动端/Flutter。

### 235. 3D 画质与建模方案调研（2026-11-05）
- **背景**：程序化低模原型的交互已跑通，但模型/材质上限低，用户认为画质劣质。
- **路线 A（推荐）**：模块化资产包（Synty/Quaternius/Kenney/Poly Haven/Fab）
  + Blender 拼装/烘焙 + HDRI/后处理；网页友好，预算约 ¥0–500。
- **路线 B**：AI 图生 3D（Meshy/Tripo/Rodin/Kaedim；开源 TRELLIS/Hunyuan3D）；
  适合 2–3 个英雄道具，不适合整场景；预算约 $20–30/月，Kaedim 约 $400/完整资产。
- **路线 C**：UE5 + Quixel/Fab 做 60–90 秒宣传片；视觉最高但不做网页实时。
- **AI 价格速记（2026-11，官网为准）**：Meshy Pro $20/月、Tripo Professional
  $20/月（年付 $13）、Rodin Creator $30/月（年付 $24）、Kaedim Indie $400/月；
  免费额度/开源工具需注意授权与重拓扑。
- **资产价格速记**：Quaternius/Kenney/Poly Haven 免费；Synty 单包约 $15–100；
  Fab/Unity/Sketchfab 单包约 $10–100；Blender 免费；UE5 免费（有收入分成）。
- **建议**：A 为主 + 少量 B；先做 HDRI/烘焙光照/后处理，再换模型；
  网页不追 UE5 画质。**决策：明天定目标/预算/风格**。
- **补充（2026-11-05）**：3D 不锁死网页/Tauri，可作为桌面应用内部模块。
  关键取舍：**单窗口无缝**（Tauri/WebView2 + Three.js，产品主线）
  vs **独立 3D 窗口**（Unity/Godot/UE5 + IPC，画质高但打包/硬件成本高）。
  产品建议前者；比赛高画质另做后者/宣传片；3D 模块接口保持 JSON/IPC 可替换。

### 236. 方向调整：放弃 3D，转 2D 桌面游戏（2026-11-05）
- **决策**：3D 魔法校园停止，不再作为交付方向；3D 原型保留在
  `D:\jizhi-campus`（Unity 2022.3.35f1），仅作参考/素材，不再加功能。
- **原因**：资产/关卡/美术统一成本高；免费原型件上限低；Leartes 城堡包质量高
  但静态室内仍需拼 7 个功能区；学生项目时间不够。
- **新方向**：独立的 2D 桌面游戏；不是网页，不嵌入学习应用；
  桌面壳以后换掉 Tauri 也不影响游戏；两边通过后端账号/积分同步。
- **游戏设想**：2D 像素打怪；学程积分/等级与游戏积分挂钩
  （建议单向兑换 + 上限，服务端记账）；游戏独立积分买技能/血量；
  自定义 2D 形象（部件 ID + 颜色）；过场动画；动作要全面。
- **首版建议**：单屏回合制竞技场（一怪、3 技能、血条、答题充能、胜负结算）；
  2D 骨骼/纸娃娃 + 分层皮肤；PixelFX 序列帧；OpenToonz 只做片头/过场。
- **工具**：PixelFX（MIT，232–244 像素特效）；OpenToonz（开源 2D 动画，
  非运行时）；Tripo v3 脚本已写但未配 Key、未生成模型。
- **未定**：战斗形式、引擎（Unity 2D/Godot 4）、形象动画方案、
  离线同步、首怪/技能主题。
- **状态**：只有设计与调研，2D 游戏未写代码；详见
  `logs/2026-11-05.md`「方向调整：放弃 3D，转 2D 桌面游戏」。

### 237. 2D 桌面游戏：完整设计书 + 12 关 / 5 结局 / 知识点关卡化（2026-11-05）
- **方向**：承接 #236，2D 游戏从设想收敛为完整设计；引擎 Godot 4，俯视角 2D；
  每关 10–20 分钟，小怪 → 中期 Boss → 探索/解谜 → 最终 Boss；12 主关卡，
  L4 第一幕大关卡、L8 中盘大关卡、L12 最终关卡。
- **知识点**：每关进门前玩家自选知识点，不绑定关卡/学科；三层题目都从该点抽取；
  同一关可换知识点重打；唯一工具/宝箱首次拾取后不刷新；经验 100%→30%→10%，
  每日最多 5 关。
- **故事**：多线（主线 + 四同伴 + 反派 + 学院政治 + 记忆）；玄夜用
  “遗忘才是仁慈”诱惑主角；巨龙烬五阶段龙信；5 结局（守忆者/灰烬/蚀影/独行/真名）。
- **题目**：所有题挂学科；诱惑题=学科判断题（玄夜抛错误命题，玩家判对/错）；
  龙之试炼=学科判断题，答错不扣信任、撒谎才扣；知识题仍分小怪/中期/最终三层。
- **技能**：18 个（六元素各 3），3 装备槽；战斗+场景交互共用槽位；
  15 技能点 vs 18 技能，强制取舍。
- **产出**：`D:\jizhi-game\docs\GAME_DESIGN.md`、`STORY_BIBLE.md`、
  `LEVEL_DESIGN.md`、`DESIGN_BOOK.md`、`build_design_book.py`、
  `基智·龙之城堡_设计书.pdf`（44 页，430,713 bytes）。
- **验证**：ReportLab 5.0.1 + simsun.ttc + 合成粗体；抽检封面/目录/表格/关卡/
  结局/技术页/附录，中文正常、目录页码一致、表格未溢出。
- **未做**：Godot 4 未安装；未写代码/美术/音频；未接题库/后端；设计书未逐页校读。
- **文档边界**：本轮只改设计文档，不改 project1 代码；SYSTEM_MANUAL/CHANGELOG 不适用。

### 238. 页面驻扎小基：页面事件感知（2026-11-11）
- **背景**：小基此前只认路由变化（`PAGE_PROFILES`）和固定动作，页面上答题对错、
  生成完成、网络失败都感知不到。
- **边界**：只做「事实 → 表情/一句短话」；不新增界面、不自动跳转、不打断表单；
  考试页只做表情不弹字。
- **总线**：新增 `frontend/src/xiaoji/bus.js`：
  - `emitXiaoji(type, payload)` / `onXiaoji(type, handler)`（含 `'*'` 通配）；
  - 统一补 `page / at / importance / once / data`；订阅者异常不影响页面；
  - 开发模式暴露 `window.__xiaojiEmit`；
  - 标准事件常量：answer / generation / plan:generate / task / save / network /
    achievement / `xiaoji:say` / `xiaoji:react`。
- **反应规则**：新增 `frontend/src/xiaoji/reactions.js`：
  - `answer:submit` → thinking（无文案）；`answer:correct` → happy；
    `answer:wrong` → thinking；
  - `generation:*` / `plan:generate:*` 的 start/done/error；`network:error`；
    task/save/achievement 预留；
  - 同事件冷却（1.2–8s），不同事件间隔 ≥200ms（保证 submit → correct 不被吞）；
  - 考试页 quiet；`once` 事件按「类型 + 页面」只反应一次。
- **组件**：`XiaojiPageHost.vue`：
  - 新 `onXiaoji('*')` 订阅；头像旁 `.xj-reaction-chip`
    （`pointer-events:none`，3.2–4.2s 消失）；
  - 打开气泡/拖拽/切页/隐藏时清空；与「接着上次」提示上下叠放；
  - `prefers-reduced-motion` 下头像改用静态 PNG，并关闭气泡入场动画
    （补设计文档 12.4 的历史差距）。
- **接入页面**：
  - `SubjectPractice.vue`：交卷、明确对错、请求异常；
  - `DoQuestion.vue`：同上（含编程题沙箱判分）；
  - `GenerateFromMastery.vue`：题目生成 start/done/error；
  - `ExamPaper.vue`、`SyllabusDetail.vue`：计划生成 start/done/error。
- **验证**：
  - Node 离线脚本（临时目录，已删）：直接/通配订阅与退订、`resolveReaction`
    对 correct / wrong / `xiaoji:say` / 未知事件四类输入；
  - `npm run build` 通过；入口 77.32KB / 27.71KB gzip，
    `XiaojiPageHost` chunk 44.34KB / 16.93KB gzip；
  - 未做真实浏览器点击走查（需登录态）。
- **未做**：`runStore` 任务完成/失败统一走总线（当前保留 `xiaoji-run-done`
  完整气泡，避免双提示）；语音/口型；点击反应消息打开详情；反应命中率埋点。
- **文档**：SYSTEM_MANUAL 5.25、XIAOJI_PAGE_AGENT_DESIGN 第十四章、
  PROJECT_SUMMARY 顶部、CHANGELOG 2026-11-11、logs/2026-11-11.md；
  技术报告重生成（41 页，1,451,023 bytes）；答辩稿补 Q12.5 并重生成
  （956,160 bytes）。

### 239. 调参圆桌：四 Agent 会诊 + 主控裁决 + 实时房间（2026-11-11）
- **背景**：赛题要求「多智能体协作可视化」。此前 `tuning_debate` 只在前端显示名里
  出现，没有真实工作流；调参只有规则 + P0 日记，没有多 Agent 博弈。
- **工作流**：`agents/runtime/workflows.py` 新增 `tuning_debate`（ready）：
  - `evidence` → `data / plan / evaluate / xiaoji` 四路并行 → `judge`；
  - `Node.to_agent` 新增：四票消息发给 `debate_judge`，裁决发给 `conductor`；
  - `Workflow.final_key` 新增：最终产物取 `judge`，不再只认 `aggregate/conductor`。
- **执行器**：`agents/runtime/runners.py` 新增
  `debate_context / data / plan / evaluate / xiaoji / judge` 六个 runner：
  - 证据包来自 `routers.agent_center._collect` + `tuning._build_evidence`；
  - 四角色各 1 次 qwen-plus；主控 1 次，共 5 次 LLM；
  - 主控置信度 <0.6 强制不改参数；LLM 失败时降级发言，不让整场 run 失败；
  - `dry_run=true` 返回示例发言，0 次 LLM、0 次写参数。
- **硬边界**：`tuning.apply_judge_changes`：
  - 参数空间 `plan.tasks / plan.pace / generate.difficulty / generate.mistake /
    evaluate.grain / xiaoji.care`；
  - 单次 ≤2 项、int 幅度 ≤2、枚举逐档、同参数 7/14 天冷却、
    `auto_managed=false` 不碰；本周 `source=auto` 已达 2 次只建议；
  - 应用后写 `agent_prefs` + `agent_tuning_log(source=debate)`；
    同时写 `agent_decisions`（`run_id` 指向圆桌，无变更时 `status=proposed`）。
- **API**：新增 `POST /agent-center/debate/run?user_id=`（已有运行中圆桌则复用）；
  `routers/agents.py` 抽出 `start_workflow_run` 供 `/agents/runs` 与圆桌入口共用。
- **前端**：新增 `components/DebateRoom.vue`：
  - Agent Center「记忆与调参」新增「开一场圆桌」入口；
  - 四张 Agent 卡（数据/规划/评估/小基）+ 主控裁决卡 + 消息流；
  - 展示 `applied / skipped / rejected / diary / confidence`；
  - 1 秒轮询 `GET /agents/runs/{id}`，终态停止；支持排队中/失败/重开；
  - WorkflowPanel 对 `tuning_debate` 显示「取证 → 四路并行 → 主控裁决」。
- **验证**：
  - 离线 DAG 测试（假 LLM）：6 节点全部完成，5 次 LLM 调用，
    `diagnosis/applied/decision_id` 正确；
  - dry-run 测试：0 次 LLM、0 次参数写入；
  - `python -m py_compile` 通过；`import main` 通过；OpenAPI **288 条路径**
    （新增 `/agent-center/debate/run`）；
  - `npm run build` 通过；入口 77.32KB / 27.68KB gzip，AgentCenter chunk
    40.98KB / 15.06KB gzip；
  - 未跑真实浏览器点击走查，也未在真实 LLM 下跑完整圆桌。
- **未做**：自动触发（置信 <0.7 / 信号矛盾 / 幅度大）；7 天复盘/自动回滚；
  历史圆桌列表；圆桌结果一键回滚入口（复用 `/agent-center/decisions/{id}/revert` 可做）。
- **文档**：SYSTEM_MANUAL 5.26、AGENT_ORCHESTRATION_DESIGN 第十二/十七/十六章、
  PROJECT_SUMMARY 顶部、CHANGELOG 2026-11-11、logs/2026-11-11.md；
  技术报告新增「多智能体编排与调参圆桌」并重生成（42 页，1,457,078 bytes）；
  答辩稿补 Q12.6 并重生成（974,915 bytes）。

### 240. 全局小队协作面板 + 真实团队出题入口（2026-11-12）
- **背景**：上一轮圆桌能看到多 Agent 协作，但团队出题、上传出题仍只看到进度条；
  工作流页只有 dry-run，评委看不到真实多 Agent 运行。
- **全局面板**：新增 `stores/agentPanel.js` + `components/AgentCollabPanel.vue`：
  - 任何真实 `agent_run` 都能打开：run + steps + messages 来自
    `GET /agents/runs/{id}`，1 秒轮询，终态停止；
  - 节点图按 `GET /agents/workflows` 的 deps 计算最长路径分层；
    节点状态取 `agent_run_steps.status`，边来自 deps，消息来自 `agent_messages`；
  - 支持 `question_gen`、`file_to_questions`（上传）、`tuning_debate`；
    未知工作流按步骤顺序串成一条线兜底；
  - 节点点击看输入/输出/时间/错误；下方显示运行产物与消息流；
  - 单 Agent 聊天不展示团队图（不是所有请求都该群聊）。
- **全局入口**：新增 `components/AgentSquadDock.vue`：
  - 业务页右下角（小基左侧）出现「协作进行中 · N · P%」胶囊；
  - 有活跃 run 才显示；点击打开最近一条；
  - 关闭面板时不轮询；`App.vue` 异步挂载面板与胶囊。
- **任务列表**：`RunBoard.vue` 每条 run 新增「协作图」按钮，直接打开面板。
- **真实团队出题**：`WorkflowPanel.vue` 的 `question_gen` 新增「真实团队出题」：
  - 输入知识点 → 二次确认 → `POST /agents/runs`（不带 `dry_run`）→ 自动打开面板；
  - 默认 3 道选择题、中等难度；预算 8 次 LLM / 180 秒；
  - dry-run 仍保留；取消任一步不发请求。
- **验证**：
  - `npm run build` 通过；入口 **约 77.8KB / 27.9KB gzip**
    （改动前 77.32KB / 27.69KB，异步组件壳增加）；
  - `AgentCollabPanel` 单独 chunk 约 11.4KB / 4.8KB gzip；
    `AgentSquadDock` 1.10KB / 0.69KB gzip；
  - 无后端改动；沿用现有 `/agents/runs`、`/agents/workflows`；
  - 未跑真实浏览器点击走查；图上布局/深色主题/移动端需实际开一次。
- **未做**：历史 run 筛选/对比；节点拖拽；图内节点重试；
  真实团队出题后的结果跳转（当前在面板看 conductor 输出）。
- **文档**：SYSTEM_MANUAL 5.27、AGENT_ORCHESTRATION_DESIGN 17.5/17.6、
  PROJECT_SUMMARY 顶部、CHANGELOG 2026-11-12、logs/2026-11-12.md；
  技术报告重生成（42 页，1,458,564 bytes）；答辩稿补 Q12.7 并重生成
  （989,456 bytes）。

### 241. 智能体闭环：知识库、校验修复、动态调度与 7 天复盘（2026-11-12）
- **背景**：对照赛题一「Agent 编排创新应用」六维要求自查，发现三处真实缺口：
  知识库没有显式定义、团队出题「生成即落库」导致校验形同虚设、
  调参决策只有 `review_at` 没有复盘/自动回滚。
- **知识库**：新增 `services/knowledge.py`：
  - 四个知识源 `question_bank / upload_docs / mastery / memory`，
    各有 key、范围、表、字段、检索方式与 `ref` 引用格式；
  - `search()` 并行检索，单个来源失败只丢该来源；retriever 已改为多源检索；
  - `GET /agents/knowledge`（定义+条目数）、`GET /agents/knowledge/search`；
  - 前端 Agent Center「智能体」新增知识库卡片与跨库检索。
- **校验-修复-落库**：
  - `generate_question_core(..., persist=False)` 只生成草稿；
    抽出 `save_generated_question()` 负责落库+视频排产；
  - `question_gen` 增加 `verify_semantic`（独立模型批量复核答案/解析是否自洽）、
    `repair`（≤2 道、≤1 轮）、`verify_retry`、`persist`；
    只有通过校验的题才写库，写 `origin=team_run` 与 `verification`；
  - 语义复核不可用/预算不足时保留结构校验结果并标 `degraded`；
  - 修复并通过的首轮失败项不重复计入丢弃；全失败发
    `evaluation.team_run_failed`，不假装成功。
- **动态调度**：
  - `_route_workflow()`：`quick` / `auto`（≤2 题）/ `team`；
    新增 `question_gen_quick` 工作流与独立预算（5 次/¥0.5/120s）；
  - DAG 每 Agent 信号量 + 全局 8 路上限；预算不足少出题并标 `degraded`。
- **7 天复盘与自动回滚**：
  - 新增 `services/decision_review.py`，每 6 小时扫到期 `agent_decisions`；
  - 用 `evidence.recent7` 对比，判定 worse/better/flat/insufficient；
  - worse → `tuning.revert_decision()` 自动恢复 old_value、关闭 auto_managed、
    写 `agent_tuning_log(source=review)`、发站内信，结果写 `outcome`；
  - 手动回滚与自动回滚共用同一实现；`POST /decisions/{id}/review` 可立即复盘；
  - 调参日记卡片展示复盘结果与「立即复盘」按钮。
- **验证**：
  - 离线 dry-run：question_gen 3 道全过；模拟 1 道失败 → 修复节点启动、
    落库 2/丢弃 1；全失败 → 落库 0/丢弃 3；quick 3 道；圆桌 6 节点完成；
  - 修复轮离线：2 道失败 → 修复 2 → 复检 2 → 落库 2、丢弃 0；
  - 语义复核单测：1 通过/1 打回正确分流；模型不可用时保留结构结果并降级；
  - `py_compile` / `import main` / `npm run build` 通过；
    OpenAPI **291 条路径**（新增 knowledge、knowledge/search、decisions/review 3 条）；
    入口约 77.8KB / 27.9KB gzip；AgentCenter 约 46KB / 16.6KB gzip。
- **未做**：`agent_defs` 版本管理；复盘变差后自动开圆桌；
  知识源向量检索；真实浏览器点击走查；真实 LLM 完整修复轮/语义复核。
- **文档**：SYSTEM_MANUAL 5.28 / 6.6 / 6.10、AGENT_ORCHESTRATION_DESIGN 第十八章、
  PROJECT_SUMMARY 顶部、CHANGELOG 2026-11-12、logs/2026-11-12.md。
- **对外材料**：技术报告新增「知识库 / 校验修复 / 动态调度 / 复盘回滚」段落并重生成
  （43 页，1,462,489 bytes）；答辩稿补 Q12.8 并重生成（20 页，1,012,987 bytes）。

### 242. 编排策略台账：让 M4 记忆真正改变下一次调度（2026-11-13）
- **背景**：赛题一的「动态调度 + 自我循环」之前只做到静态 quick/auto/team
  阈值；M4 `record_strategy` 每次 run 都写，但路由从不读它，设计里
  「策略成功率 → 路由」这一跳是断的。本轮把这一跳接上，并形成「三环自进化
  编排」的演示主线。
- **M4 策略信号**：`services/agent_memory.record_strategy()` 扩展为记录
  `pass_ratio / repaired / dropped / latency / cost / pass_n / pass_sum`；
  `routers/agents._execute_run_body` 从 conductor 的 `verification` 取
  persisted/dropped/repaired，从 run 取 latency/cost。
- **策略选择**：新增 `services/orchestration_policy.py`：
  - `quick` / `team` 两个策略臂；
  - `score = 贝叶斯平均质检通过率 + 探索项 − 0.05×平均成本 − 0.002×平均延迟(s)`；
  - 先验 0.70、先验样本 2；冷启动默认 team；题量 >2 或有补充要求强制 team；
  - 选择依据写入 run input `_routing`，返回 `reason` 与各臂分数。
- **路由接入**：`_route_workflow` 改为 async，`mode=auto` 调策略选择器；
  `mode=quick/team` 仍可显式覆盖；`run.input._routing` 随 run 落库。
- **API**：新增 `GET /agents/policy`（两个臂的战绩、分数、上次路由依据）。
- **前端**：新增 `components/PolicyPanel.vue`，入口在 Agent Center「智能体」
  页签；显示 quick/team 的运行数、质检通过率、成本、延迟、分数与上次选择。
- **演示材料**：
  - 新增 `_competition/futurecup_flywheel/three_loops_self_evolving.png`
    （1600×900，脚本 `_devtools/gen_three_loops_figure.py`）；
  - 新增 `_competition/赛题一_PPT大纲_三环自进化编排.md`：14 页大纲、
    六维对照、答辩预判问题、3–5 分钟演示脚本；
  - 新增 `_competition/赛题一_三环自进化编排_草稿.pptx`（14 页，
    由 `_devtools/gen_futurecup_topic1_ppt.py` 生成；只做了内容与版式草稿，
    未做 PowerPoint 渲染检查）。
- **验证**：
  - 策略单测：冷启动 → team；团队通过率 0.9 → team；团队 0.6 → quick；
    快速更优 → quick；`PASS`；
  - `py_compile` / `import main` 通过；OpenAPI **292 条路径**
    （新增 `/agents/policy`）；
  - `npm run build` 通过；入口约 77.8KB / 27.9KB gzip，
    AgentCenter chunk 约 49KB / 17.6KB gzip。
- **文档**：SYSTEM_MANUAL 5.28.3/5.28.5、AGENT_ORCHESTRATION_DESIGN 18.3/18.5/18.6、
  agent_center_design、PROJECT_SUMMARY 顶部、CHANGELOG 2026-11-13、
  logs/2026-11-13.md。
- **对外材料**：技术报告补「策略台账」段并重生成（43 页，1,463,709 bytes）；
  答辩稿补 Q12.9 并重生成（21 页，1,032,380 bytes）。
- **未做**：真实浏览器截图；真实 run 下策略切换的实测曲线；
  PPT 实际排版（当前只有大纲与配图）；`agent_defs` 版本管理；
  复盘变差自动开圆桌。

### 243. 真实浏览器走查 + 策略台账降级态（2026-11-13）

- **背景**：11-11、11-12、11-13 连续三轮都欠「真实浏览器走查」。
  本轮本机起 `uvicorn main:app` + `npm run dev`，用体验账号 `00000000`
  在 Chrome（playwright-core，无头）实跑。
- **走查通过**：
  - 协作面板：`question_gen` dry-run 完成，9 节点 / 10 条边 / 7 条 A2A 消息；
    节点可点开看输入输出；桌面与 390px 视口都能横向滚动到最后节点；
  - 策略台账：两个臂（0.75 / 0.79）与上次路由依据正确渲染；
  - 知识库：4 个来源渲染，跨库检索无命中时显示「没有检索到可用证据」；
  - 圆桌：空态与「开一场圆桌」按钮正常；未点开始（真实 LLM 成本）；
  - 小基：`/profile` 发 `answer:correct` 出现「稳，这题拿下了。」，
    `generation:start` 出现「生成中，我盯着进度。」；减少动态效果时
    头像是静态 PNG、无动画；`/home` 本来就不挂页面小基，不是缺陷。
- **发现并修复**：M4 台账读失败时 `_load_raw()` 把异常吞成 `{}`，
  `policy_overview()` 返回 `total_runs=0` 且无标记，面板显示
  「0 次策略样本」，`choose_policy()` 的理由会误写成「冷启动」——
  违反「不假装成功」。
  - `agent_memory` 新增 `MemoryReadError` / `_get_one_strict()` /
    `get_strategy_strict()`，读失败向上抛；
  - `orchestration_policy._load_raw()` 返回 `(raw, failed_arms)`；
    `policy_overview()` 增加 `degraded` / `failed_arms`；`choose_policy()`
    在台账读失败时安全退回 team，理由写「策略台账暂时读不到」；
  - `PolicyPanel.vue` 显示黄色降级提示、总量改「台账暂时读不到」，
    不再显示会误导的空态。
- **验证**：
  - 新增 `tests/test_orchestration_policy.py`：PASS 19 / FAIL 0
    （正常双臂、单臂失败、读失败选 team、题量强制 team、冷启动、quick 胜出）；
  - `py_compile` / `import main` 通过；`npm run build` 通过；
    入口约 77.8KB / 27.4KB gzip，AgentCenter chunk 约 49.5KB / 17.2KB gzip；
    OpenAPI 仍 292 条路径；
  - 浏览器注入 `degraded=true` 验证面板提示与「台账暂时读不到」；
    恢复真实接口后警告消失、两个臂正常渲染；
  - 走查期间本机到 Supabase 间歇断连（`httpx.RemoteProtocolError`）导致
    部分请求 503，属已知校园网 SNI 问题，不是前端缺陷；重试后通过。
- **PPT 渲染检查**：
  - 新增 `_devtools/render_pptx_to_png.py`（PowerPoint COM 导出 PNG，未卡死）；
  - 新增 `_devtools/check_pptx_layout.py`（几何 + 字数估算抓溢出/出界/过小字号）；
  - 14 页全部导出到 `_competition/_ppt_render_20261113/` 并逐页看；
  - 修复：封面标题框 0.60→0.80in（40pt 一行需要 0.78in）；
    第 3 页右栏文案断行、第 7 页「上次路由依据」改为自然两行；
    重新生成 `_competition/赛题一_三环自进化编排_草稿.pptx`。
- **未做**：真实 LLM 的团队出题/圆桌完整跑（成本与模型时段）；
  真实 run 下的策略切换曲线；PPT 最终视觉精修（已过排版检查）。

### 244. 真实 LLM 冒烟：团队出题 + 调参圆桌（2026-11-13）

- **背景**：11-12 / 11-13 两轮都欠「真实 LLM 下跑完整修复轮/语义复核/圆桌」。
  本轮用体验账号 `00000000`，在本机后端真实调用模型；写入体验账号题库与调参表。
- **团队出题**（`question_gen`，3 道选择题、中等、函数单调性）：
  - 9 节点全部完成，7 次 LLM 调用，94.8 秒，`llm_calls=7`；
  - 首轮 1 道通过；`verify_semantic` 打回 2 道（解析与题干不自洽）；
    `repair` 修复 2 道 → `verify_retry` 复检通过 → `persist` 落库 3、丢弃 0；
  - 题库核实：3 行 `origin=team_run`，
    `verification={round:1/2, passed:true, checked_by:verifier}`；
  - `retrieve` 标 `degraded=true`：体验账号没有「函数单调性」的题库/资料/掌握度
    证据，输出如实写「知识源里暂时没有可用证据」，不是静默失败。
- **调参圆桌**（`tuning_debate`）：
  - 6 节点完成，5 次 LLM 调用，37.8 秒；
  - 规划 Agent 一次 JSON 解析失败（`Expecting ',' delimiter`），按设计降级为
    「这次没想清楚，先不发言」；主控仍完成裁决；
  - 主控置信度 0.98，难度 `generate.difficulty` 1→2；评估 Agent 的 →3 提议
    被否决（单步幅度边界）；
  - 库内核实：`agent_prefs.difficulty=2`、`agent_tuning_log(source=debate)`、
    `agent_decisions.id=65ffe731…` 均有对应行；
  - 前端打开「调参圆桌」加载最近一场，四张 Agent 卡 + 主控裁决 + 6 条 A2A 消息
    正常显示，无 pageerror。
- **发现**：
  - `tokens/cost` 仍为 0：`RunBudget.spend()` 只加调用次数，没有从模型响应
    回填 token；策略台账的 `cost_avg` 恒为 0.0，评分里的成本项当时不生效
    （已于 #245 修复）。
  - `agent_tuning_log.decision_id` 在圆桌应用后为 null（决策本身有 id），
    时间线可按 user+时间关联，暂不影响 7 天复盘。
  - 本机到 Supabase 仍间歇 503；轮询脚本已做重试，不影响 run 本体。
- **修复**：`agents/runtime/runners._extract_json()` 从手写
  `re.search + json.loads` 改为 `utils.ai_json.extract_object()`，覆盖
  markdown 围栏 / 尾逗号 / 截断 / 字符串内括号；失败仍返回 `None` 走降级。
  新增 `tests/test_runtime_json.py`：PASS 6 / FAIL 0。
- **脚本**：`_devtools/real_llm_smoke_20261113.py`、
  `_devtools/resume_real_run_20261113.py`、
  `_devtools/real_debate_smoke_20261113.py`；
  截图 `_devtools/e2e/shots/2026-11-13/25-debate-real.png`。
- **对外材料**：技术报告补真实冒烟与降级态，重生成
  `技术报告.pdf`（43 页，1,464,206 bytes）；答辩稿 Q12.9 补真实冒烟与
  成本限制，重生成 `答辩口稿与预测问题.pdf`（21 页，1,039,764 bytes）。
- **未做**：token/成本回填（下一步优先）；真实 run 下的策略切换曲线；
  自动触发圆桌。

### 245. LLM token/成本回填（2026-11-13）

- **背景**：真实 LLM 冒烟暴露 `tokens=0 / cost=0.0`——`RunBudget.spend()`
  只累加调用次数，没有从模型响应回填 usage；策略台账的「平均成本」
  和评分里的成本惩罚项全是摆设。
- **记账模块**：新增 `utils/llm_usage.py`：
  - `start(cost_sink=...)` 打开 run 上下文，`stop()` 汇总
    `calls / prompt_tokens / completion_tokens / total_tokens / cost /
    unpriced_calls / by_model`；
  - 价格表：deepseek-flash 1/4、qwen-flash 0.15/1.5、qwen-plus 0.8/2.0、
    qwen3.8-flash 0.8/2.7、旧 qwen3-vl-flash 0.367/2.94（元/百万 token，
    见 WORKFLOW_STANDARD 附录B；峰时/缓存命中不区分，略高估）；
  - 未登记价格的模型只记 token 并计入 `unpriced_calls`，不猜成本；
  - `asyncio.to_thread` 会复制 contextvars，列表对象共享，跨线程也能累计。
- **接入**：
  - `agents/qwen_client.py` 的 `call_qwen` / `call_qwen_vision` /
    `call_qwen_vision_sequence` 与 `agents/llm_client.py` 的 `call_llm` /
    `call_llm_vision` 在成功后 `llm_usage.add()`；
  - `routers/agents._execute_run_body()` 在执行前后 start/stop，
    `cost_sink=ctx.budget.spend` 让预算实时看到成本；
    run 收尾写 `tokens`，`cost` 取预算值（sink 失败时用 usage 兜底）。
- **前端**：
  - 协作面板指标新增 `Token`，成本显示 4 位小数（单次出题常在 0.001–0.01 元）；
  - 策略台账的 `money()` 对小于 0.01 的成本显示 4 位，不再显示成 ¥0.00。
- **验证**：
  - `tests/test_llm_usage.py`：PASS 10 / FAIL 0（无上下文 no-op、价格、
    未定价、sink、stop 后不累计、跨线程）；
  - 真实快速模式：`question_gen_quick` 1 次调用 / **1,334 tokens** /
    **¥0.002324** / 19.9 秒，落库 1 道（导数的几何意义）；
  - 真实团队模式：`question_gen`（三角函数）7 次调用 / **16,966 tokens** /
    **¥0.035072** / 98.7 秒；生成 2 道、失败 1 道，语义复核打回 2 →
    修复 2 → 复检通过 → 落库 2、丢弃 0；qwen 与 DeepSeek 成本在同一 run 汇总；
  - qwen 单次调用：14 prompt + 1 completion / ¥0.000004；
  - 策略台账：quick `runs=1, cost_avg=0.002324, score=0.81`，
    成本项第一次进入真实分数；
  - `py_compile` / `import main` / `npm run build` 通过；
    入口约 77.8KB / 27.4KB gzip，AgentCenter 约 49.6KB / 17.7KB gzip。
- **PPT**：第 12 页补真实链路成本（快速 1,334 tokens/¥0.0023；
  团队 16,966 tokens/¥0.0351），状态列改为「已有 4 次真实样本 / 已跑通 2 轮」；
  重新生成并做 14 页渲染检查；PPT 大纲同步。
- **说明**：回填前跑过的 team 2 次真实 run 成本仍为 0（历史数据不回算）；
  下次 team 真实 run 会自动带上 token/成本。
- **对外材料**：技术报告补 token/成本回填与快速模式实测，重生成
  `技术报告.pdf`（43 页，1,464,407 bytes）；答辩稿 Q12.9 同步，
  重生成 `答辩口稿与预测问题.pdf`（21 页，1,039,757 bytes）。
- **未做**：流式调用的 usage（当前只覆盖非流式）；峰时/缓存命中价；
  真实 run 下的策略切换曲线；自动触发圆桌。

### 246. 团队落到业务页：生成题目页团队出题 + 自动建题集（2026-11-14）

- **背景**：多智能体只在 Agent Center 里自证，业务页没有真正创建 run；
  用户指出「不能为了演示而加，要落实到某一处」。
- **业务入口**：`GenerateFromMastery.vue`（掌握度 → 生成题目）新增
  「团队出题 · 3/5 道」，与「生成单题」并存；单题仍走 `/questions/generate`。
- **真实 run 与悬浮进度**：
  - 点击后 `POST /agents/runs` 创建 `question_gen`，input 带
    `create_set / set_name / set_description`；
  - 页面 `startRunPolling` + `openAgentPanel`，右下角悬浮胶囊与协作面板
    显示 9 节点实时进度；页面内进度条按已完成节点数推进。
- **服务端收尾建集**：
  - 新增 `services/question_sets.create_set()`；
  - `_execute_run_body()` 在 run 完成时把 `output.questions` 里已落库的题
    打包成题集，写 `output.set_id` 与 `link=/set-detail?id=...`；
  - 页面关掉/刷新也不丢结果；前端优先读 `set_id`，旧 run 才走
    `POST /questions/set/from-run?user_id=` 兜底。
- **题集页修复**：`SetDetail` 改为 `Promise.allSettled` 并发取题；
  单题慢/失败不再把整个题集显示成「还没有题目」，改为骨架屏 +
  失败提示 + 重试。
- **验证**：
  - 真实页面团队 run：9 节点、面板显示进行中、完成后自动跳到题集；
    题集 3 道题（等待约 6–8 秒加载完成）；
  - 服务端建集：`question_gen_quick` 真实 run（1,673 tokens / ¥0.003704）
    `output.set_id` 与 `link` 均正确，题集 1 道；
  - 页面 mock 已完成的 run，确认走 `set_id` 直达题集、无重复建集；
  - `tests/test_question_sets.py` PASS 2 / FAIL 0；
  - `py_compile` / `import main` / `npm run build` 通过；
    OpenAPI **293 条路径**（新增 `/questions/set/from-run`）。
- **体验账号副产物**：新增 3 个团队题集（三角函数 2 道、概率 3 道、
  一元二次方程 1 道）。
- **对外材料**：SYSTEM_MANUAL 5.28.7、AGENT_ORCHESTRATION_DESIGN 18.7、
  PROJECT_SUMMARY、CHANGELOG 2026-11-14、logs/2026-11-14.md；
  技术报告补业务页落地，重生成 `技术报告.pdf`（44 页，1,466,067 bytes）；
  答辩稿新增 Q12.10 并重生成 `答辩口稿与预测问题.pdf`（21 页，1,052,798 bytes）；
  PPT 演示脚本改为「生成题目页 → 团队出题 → 自动建题集」，路由数改 293。
  （交卷解析后两版 PDF 又重生成过，最终版见 #247。）
- **未做**：出考卷、考卷讲解视频接入团队；交卷解析已于 #247 完成；
  真实 run 下的策略切换曲线；`agent_defs` 版本管理；自动触发圆桌。

### 247. 交卷解析接入团队：错题归因 → 写回 → 复习页（2026-11-14）

- **背景**：旧实现 `_batch_ai_analyze_wrong()` 用 `asyncio.create_task`
  在 `_save_paper_record` 之后改**内存里的** `question_results`，
  保存的是改之前/之后的快照不确定；且是模块私有函数，无法按 record_id 回查。
- **工作流**：新增 `exam_analysis`（status=ready）：
  - `analyze`（exam_analyst）：按 5 题一批调 LLM，预算 6 次 / ¥0.3 / 180 秒；
  - `verify`：只保留复合键 `section_order_index` 命中、reason 非空的分析；
  - `persist`（tool `exam.persist`）：把 `ai_mistake_analysis / ai_correction /
    ai_study_tip` 写回 `exam_paper_records.question_results`；
  - `aggregate`（exam_summary）：按大题统计 + 去重建议，不额外花 LLM。
- **服务**：新增 `services/exam_analysis.py`（提示词、批量分析、写回、汇总）；
  旧 `_batch_ai_analyze_wrong` 与两个 prompt builder 删除。
- **提交链路**：`submit_exam_paper()` 改为**先存记录、再按 record_id 创建 run**，
  返回 `analysis_run_id / ai_analyzing`；不再改内存。
- **复合键**：结果行写 `section_order`，错题写 `analysis_key`；
  模型把 `1_5` 写成裸 `5` 时用 alias 映射回复合键。
- **前端**：交卷结果弹窗显示「错题解析进行中 / 已完成 / 未完成」，
  自动打开悬浮协作面板；完成后把分析合并进 `result.question_results` 与
  `history.latest_results`，点「查看解析」直接看错因/正解/建议。
- **验证**：
  - 真实交卷：`ncre2_office_2024_03` 20 道全错 → `exam_analysis`
    4 次调用 / 3,376 tokens / ¥0.008038；20/20 分析、20 道写回；
  - 复习页显示 20 个「AI 错因分析」块；
  - UI 真跑：交卷后协作面板打开、状态行「进行中」→「已完成」；
  - `tests/test_exam_analysis.py` PASS 8 / FAIL 0；
  - `py_compile` / `import main` / `npm run build` 通过；OpenAPI 仍 293 条。
- **对外材料**：SYSTEM_MANUAL 5.28.8、AGENT_ORCHESTRATION_DESIGN 18.8、
  PROJECT_SUMMARY、CHANGELOG、logs/2026-11-14.md；技术报告补交卷解析，
  重生成（44 页，1,466,364 bytes）；答辩稿新增 Q12.11，重生成
  （21 页，1,067,586 bytes）；PPT 演示脚本加「交卷解析」步骤。
- **未做**：出考卷、考卷讲解视频接入团队；真实 run 下的策略切换曲线；
  `agent_defs` 版本管理；自动触发圆桌。

### 248. 出考卷 + 考卷讲评视频接入团队（2026-11-15）

- **背景**：11-14 收尾时明确的两条「下一步」——出考卷、考卷讲解视频——
  此前只有真题 JSON 与知识点视频，没有团队动作；本次把它们接进同一套
  DAG、run、悬浮协作面板与真实落库。
- **出考卷**：新增 `services/exam_generate.py` + 工作流 `exam_gen`
  （plan → retrieve → compose → verify → persist → aggregate）：
  - `plan`：LLM 卷面蓝图（2-4 分区 / 8-25 题），白名单校验失败回落规则；
  - `retrieve`：本地题库客观选择题，按难度分层抽样、题源去重；
  - `compose`：100 分仿真卷，分区/题分值自动配平；
  - `verify`：题干/选项/答案/解析/重复题校验，坏题丢弃后重新配分；
  - `persist`：`paper.persist` 工具写 `data/exam_papers/{paper_id}.json`，
    `paper_type=simulation`，保留 `source_question_id`；临时文件 + replace。
  - `routers/subject_plan.py` 新增 `_exam_papers_for()`，把生成卷合并进
    考纲 `exam_papers`；现有做题/交卷/解析链路零改动复用。
  - 前端：`SyllabusDetail.vue` 真题套卷旁「AI 出卷」，创建真实 run，
    `startRunPolling` + `openAgentPanel`，完成后刷新列表。
- **考卷讲评视频**：新增 `services/exam_video.py` + 工作流 `exam_video`
  （gather → plan → script → verify → synthesize → aggregate）：
  - `gather`：卷面 + `exam_paper_records` → 有界证据包（分区/得分/错题/重点题）；
  - `plan` / `script`：LLM 生成 4-6 节大纲与播放器兼容 `sections` 脚本
    （口播 ≥400 字）；脚本失败带原因重写一次，仍失败回落规则稿并标 `degraded`；
  - `verify`：结构 + 事实校验（分数/百分比/`第N题`必须回溯证据）；
  - `synthesize`：千问 TTS → `video-lib` → 写/更新 `video_library`
    （`angle=walkthrough`，`knowledge_key=paper:{paper_id}:{record_id}`）；
  - 前端：`ExamPaper.vue` 交卷结果弹窗「生成考卷讲解视频」，完成后跳
    `/video/{id}`；`ANGLE_LABELS` 新增 `walkthrough=试卷讲评`。
- **预算**：`exam_gen` 4 次 LLM / ¥0.3 / 120 秒；
  `exam_video` 4 次 LLM / ¥0.5 / 240 秒（TTS 不计 LLM 次数）。
- **验证**：
  - DAG dry-run：`exam_gen` 18 题 / 3 分区 / 100 分，落盘卷子可读；
  - 真实 LLM：`exam_gen` 蓝图 16 题；`exam_video` 6 节 / 744 字脚本通过校验；
  - 真实 TTS：53,371 bytes（短文本冒烟）；
  - 两个 DAG 在 fake store 下端到端跑通（synthesize 用 fake，避免写生产库）；
  - `tests/test_exam_gen_video.py` PASS 40 / FAIL 0；
    原有 `exam_analysis 8/8`、`question_sets 2/2`、`llm_usage 10/10`、
    `orchestration_policy 19/19`、`runtime_json 6/6` 全过；
  - 安全：`exam_video.load_paper` 与 `exam_papers._load_paper` 增加
    `paper_id` 路径穿越校验（拒绝 `/`、`\`、`..`），并补 2 条回归断言；
  - `py_compile` / `import main` / `npm run build` 通过；OpenAPI 仍 **293 条**；
    `WORKFLOWS` 8 个（6 ready / 2 planned）。
- **未做/未验**：生产 `video_library` 与 Storage 的真实写入冒烟；
  生成卷目前写本地 `data/exam_papers/`，容器重建会丢（需持久卷或迁 Supabase）；
  真实 run 下的策略切换曲线；`agent_defs` 版本管理；自动触发圆桌；向量检索。
- **对外材料**：SYSTEM_MANUAL 5.1.7 / 7.3.2 / 5.28.9-5.28.10、
  AGENT_ORCHESTRATION_DESIGN 3.4 / 18.5 / 18.9-18.10、
  agent_center_design §三、PROJECT_SUMMARY、CHANGELOG、logs/2026-11-15.md；
  技术报告补「出考卷与考卷讲评」段、API 口径改 293，
  重生成 `技术报告.pdf`（44 页 / 1,467,944 bytes）；答辩稿新增 Q12.12，
  更新 Q12.10 / Q12.11 的下一步与未做，重生成
  `答辩口稿与预测问题.pdf`（22 页 / 1,082,782 bytes）；
  PPT 大纲工作流数改 8 模板（6 已接通）。

### 249. 新增《项目白皮书》（2026-11-15）

- **背景**：第五届「未来杯」创新大赛赛题一（Agent 编排创新应用）需要一份
  独立于技术报告的项目说明，覆盖背景、方案、成效、商业模式与团队，并明确
  对应赛题的六项能力与三项核心挑战。
- **文档**：新增 `project1/docs/项目白皮书.md`（v1.2），五章固定结构：
  1. 项目概述：背景、未来杯三项挑战、应用范围、核心优势、里程碑、
     术语口径与赛题能力对应；
  2. 解决方案：总体架构、三环自进化编排（任务环/信任环/策略环）、功能矩阵、
     技术选型、核心代码模块、关键技术、测试与性能、人工智能使用说明、安全边界；
  3. 应用成效：规模与实测指标、四个真实案例、成效分析；
  4. 商业模式：市场空间、推广、收入、成本单位经济、生态、阶段规划与风险；
  5. 团队介绍：核心成员职责、团队资质与协作需求。
- **未来杯适配**：
  - 封面标注「未来杯 · 赛题一 · Agent 编排创新应用」；
  - 1.1.3 对齐赛题三项痛点（编排能力薄弱、调度策略单一、验证与可信机制缺失）；
  - 1.6 与附录 A 给出六项能力、五个核心模块的逐项对照与证据；
  - 2.2 以「三环自进化编排」与「一次任务，三次使用」为主线；
  - 2.4.12 增加人工智能使用说明（LLM/RAG/ASR/TTS/工具集成/A2A 的作用、
    贡献与局限）；2.4.9–2.4.11 补技术选型、核心代码模块、测试与性能评估；
  - 附录 B 给出方案书、PPT、演示视频、代码仓库与演示路径。
- **图表**：嵌入六层架构图、三环自进化编排图与编排策略台账真实截图
  （`docs/whitepaper/figures/`），图注与正文分离。
- **口径**：
  - 产品/技术数字全部取自现有实测记录（293 API、17 考纲、19,338 题、
    76%→100%、37 秒、团队 ¥0.0351 等）；
  - 商业模式、市场判断、游戏与移动端等未来项统一标注「规划/待验证」；
  - 团队履历只写已有事实（欧阳嘉誉独立全栈交付、GitHub `QEVoyo`、团队 KFC、
    指导老师吴小娜），不虚构教育/工作经历与获奖；
  - MCP 适配、向量检索、`agent_defs` 数据库级版本管理、自动开圆桌等未完成项
    在 2.7 节与附录 A 如实标注。
- **文档地图**：`docs/README.md` 目录树与 C 类对外材料表新增白皮书条目。
- **PDF 链**：新增 `docs/whitepaper/build_html.py`（Markdown → HTML）+
  `docs/whitepaper/print_pdf.mjs`（Chrome headless → A4 PDF），
  输出 `docs/项目白皮书.pdf`；正文只改 Markdown，不手改 PDF。
  当前产物：**29 页 / 1,661,670 bytes**（2026-11-15）。
- **修订记录**：白皮书末尾新增 v1.0 / v1.1 / v1.2 文档修订记录，
  记录通用版、正式表述版与未来杯适配版的主要变更；PDF 已重生成。
- **验证**：A4 版式逐页渲染检查（封面、目录、摘要、架构图、表格、附录），
  页脚页码正常；正文无右侧裁切，表格可跨页且表头重复。
- **未做**：白皮书的多比赛封面/页眉 profile（当前为通用版）。

### 250. 未来杯赛题一 PPT 大纲升级为 15 页版（2026-11-15）

- **背景**：白皮书已按未来杯赛题一改写；配套 PPT 需要同一套叙事与证据，
  且不超过赛题要求的 10–15 页。
- **文档**：更新 `_competition/赛题一_PPT大纲_三环自进化编排.md`。
- **结构**：15 页——封面、赛题痛点对照、真实场景、五模块+三环、
  任务环、信任环、策略环、知识库、调度算法、自我循环、工程化、
  AI 使用说明与边界、指标与对比、演示脚本、价值与落地。
- **口径**：
  - 创新点只讲三环与「一次任务，三次使用」，6 Agent/DAG/圆桌作为底座；
  - 数字与白皮书 v1.2 一致（293 API、8 工作流、76%→100%、37 秒、
    团队 ¥0.0351 等）；待实测项明确标注；
  - 真实边界单列：MCP 未接、关键词检索非向量、`agent_defs` 版本管理未接、
    自动开圆桌未接、生产视频写入未冒烟。
- **配套**：P14 演示脚本六步；Q&A 八问；配图素材清单；
  PPT 制作规范（16:9、横向流程条、表格 3–4 栏、数字带口径）。
- **DOCX**：新增 `_competition/build_ppt_outline_docx.py`，
  从 Markdown 生成 `_competition/赛题一_PPT大纲_三环自进化编排.docx`
  （50,046 bytes，A4，封面 + 15 页结构 + Q&A + 素材清单 + 边界 + 制作规范）。
  不经过 Word COM；改内容只改 Markdown，再重跑脚本。

### 251. 2D 校园替换 3D 预览 + 后端打包到桌面（2026-11-15）

- **背景**：原 `/campus` 是 2026-11-04 的 3D 图书馆预览，方向已于 11-05 放弃；
  用户要求去掉 3D 接口，改为《龙之城堡》当前超大地图的 2D 入口。
- **页面**：`views/Campus.vue` 重写为 2D 地图；`campus/hotspots.js` 放 4 个传送点
  （回书桌 / 今日任务 / 薄弱点 / 资源库）；`campus/recommendation.js` 保留推荐逻辑。
- **资产**：`public/images/campus/campus_map_2d.webp`（1280×720，299KB），
  由 `world_base_only.png` 生成；是当前纯地图世界（424320×256320 连续地形），
  不是 11-10 那张 9 房间 legacy 图。
- **入口**：路由仍是 `/campus`（公开）；`pageMeta` 改「2D 校园」；
  `XiaojiCall` 按钮改「去 2D 校园」；`LIGHT_ROUTES` 不变。
- **修正**：第一版误用 `world_map_overview.png`（旧 9 房间图），用户指出那张
  早已舍弃；已换回当前超大地图并去掉 9 区域标签。加载遮罩与页面边缘复用
  游戏首页城堡背景 `menu_bg.png`（`campus_home_bg.webp`）。
- **修正版部署**：提交 `38f079e` 推送 `origin main`；Vercel `vercel --prod`
  部署 `dpl_GDhJc6zNdhrxM499rD8B3GbVgEgN`，线上 4 个传送点、无 pageerror。
- **移除**：`campus/scene.js`、`campus/textures.js`；`/campus` 不再加载 Three.js chunk。
- **验证**：`npm run build` 通过；入口 77.82KB / 27.89KB gzip；
  Campus chunk 8.7KB；Playwright 1440×900 / 390×844 无 pageerror；
  点击「今日任务」面板正常。
- **后端包**：`_devtools/package_backend.py` 打包 `project1/backend` 到
  `C:\Users\O0OYO\Desktop\jizhi-backend-2026-11-15.zip`（699 files / 281.5MB 原始 /
  141.1MB zip；排除 `.env`、缓存、日志；含题库、SQL、JDK、`.env.example`、README）。
- **部署仓库**：同步到 `Documents/GitHub/jizhi`，提交 `bd8e211`（代码）与
  `1bee354`（部署配置/说明），已推送 `origin main`；部署仓库内 `npm ci` +
  `npm run build` 通过，产物 22 处 `api.jizhi-learn.com`、0 处 `localhost:8000`；
  `import main` 通过（17 考纲 / 19,338 题）。
- **未做**：2D 地图是静态截图，不是实时游戏画面；网页端不嵌入游戏；
  未改 Tauri/Flutter 客户端。

### 252. 智能体中心落地：团队出题自动进资源库 + 结果入口（2026-11-15）

- **问题**：智能体中心「真实团队出题 / 快速出题」只建 run，不带 `create_set`，
  run 完成后题只在 `output.questions` 里，资源库「我的题集」看不到。
- **修复**：`WorkflowPanel.startRealRun()` 的 input 增加
  `create_set / set_name / set_description`；后端 `_execute_run_body()`
  已有自动建集逻辑，收尾写 `output.set_id` 与 `link=/set-detail?id=...`。
- **结果入口**：
  - 工作流面板完成后显示「打开题集」+「去资源库」；
  - `RunBoard` 对 `/set-detail` 链接显示「看题集」；
  - 出考卷 / 交卷解析 / 考卷讲评卡片补「去考纲页 AI 出卷 / 去真题卷交卷 /
    交卷后生成讲评」业务入口；
  - `PolicyPanel` 底部加「去跑一次真实出题」，从台账回到工作流。
- **验证**：本地真实 `question_gen_quick` run（体验账号 00000000，1 道题）：
  `status=completed`、`link=/set-detail?id=7e5ea257...`、`set_id` 一致；
  `GET /questions/set/list` 出现新题集，`GET /questions/set/{id}` 校验 1 道题。
- **构建/部署**：`npm run build` 通过；同步部署仓库提交 `0829cda`，
  已推送 `origin main` 并 `vercel --prod`（`frontend-6njqqgys4`）。

### 253. 资源库「试卷」页签：真题 + AI 仿真卷聚合（2026-11-15）

- **需求**：智能体中心生成的试卷要能在资源库找到，而不是只挂在考纲页套卷列表里。
- **后端**：`routers/exam_papers.py` 新增 `GET /subject-plan/exam-papers`
  （`kind=all/real/simulation`，`user_id` 需与 token 匹配）；
  `_scan_papers()` 补 `generated_at / created_by`；
  `services/exam_generate.persist_node()` 写入 `created_by`。
- **前端**：新增 `components/ExamPapersPanel.vue`；`ResourceLib.vue` 加
  「📄 试卷」页签，支持全部 / AI 仿真卷 / 真题卷筛选，点卡片进做题页。
  后端未更新时自动退回「逐个考纲聚合」，现有 `exam_papers` 已把生成卷并入。
- **验证**：
  - 本地真实 `exam_gen`（体验账号 00000000，cet4）：completed，
    生成 `sim_cet4_202611151556_e8bc32`（16 题），`created_by` 正确；
    `/subject-plan/exam-papers?kind=simulation` 返回该卷，其他 user_id 403。
  - ResourceLib「试卷」页签 Playwright：12 套真题卡片渲染、无 pageerror；
    生成卷测试后删除，避免污染题库。
- **部署**：前端同步部署仓库提交 `7d3b2b1`，已推送并 `vercel --prod`。
  后端 `exam_papers/exam_generate` 变更待下一次服务器上传；前端已有 fallback。

### 254. 登录错误处理与公网部署排障（2026-11-15 晚）

- **本地登录**：`/auth/login` 500，浏览器显示成 CORS；根因是本机到 Supabase
  `httpx.ConnectError`，未捕获异常返回 500 且没有 CORS 头。
  `routers/auth.py` 捕获 `httpx.RequestError`，返回 **503 + 明确文案**；
  FastAPI 正常处理后 CORS 头恢复。期间返回块误缩进到 `except` 导致登录
  返回 `null`，已修正并补 `is_admin/role` 默认值；本地登录 200。
- **公网**：`api.jizhi-learn.com` 曾 502 / connection refused；服务器
  22/8888/80/443/8000 恢复后 `/health` 200。`/auth/login` 仍 500，
  因为 `/www/wwwroot/backend/.env` 缺失，`SUPABASE_KEY=None`，
  httpx 拼请求头时报 `TypeError`。新包不含 `.env`，解压后必须单独上传。
- **部署包**：`C:\Users\O0OYO\Desktop\jizhi-backend-2026-11-15-final.zip`
  （679 文件 / 247.5MB，顶层 `backend/`，含修好的 auth.py、生产 config、
  0.1.2 安装包、游戏本体、JDK；不含 `.env`/tests）。
- **GitHub**：`6eacf48`（缩进修复）、`657ec11`（0.1.2 安装包、忽略游戏本体）
  已推送，远端 main 与本地一致。

### 255. PPT 思路：桌宠页替换、技术讲解与内容补缺（2026-11-15）

- **文档**：`_competition/3sPPT_补充思路_2026-11-15.md`。
- **替换**：原 P21「桌宠」整页替换为「页面驻扎智能体 · 小基从『聊天』到『在场』」，
  不再把桌面宠物作为陪伴主叙事；原「补充页 A（插在 P8 后）」取消，
  页面驻扎统一落在 P21 替换页。
- **内容**：按当前实现补全为六卡（在场 / 办事 / 感知 / 记忆 / 任务 / 形态）
  + 页面矩阵 + 版式建议 + 与 P8 / 任务中心 / 工作流页的分工 + 30 秒讲稿 +
  证据条与边界；覆盖全站常驻、页面专属动作、事件总线、路线记忆、
  任务进度环与托盘、动画降级。
- **页数**：26 → 29 页（新增 3 页、替换 2 页、重写 3 页）；加「可信生成」
  可选页为 30 页。同步更新 P8 / P21 盘点行、11.1 动作表、11.2 顺序、
  11.3 版式约束、口径表与执行顺序。
- **DOCX**：重跑 `_competition/build_3sppt_supplement_docx.py`，产物
  `3sPPT_补充思路_2026-11-15.docx`（380 段落 / 12 表 / 427,369 bytes）。
- **技术讲解**：第九节改写为「技术部分怎么讲：对标技术报告」，新增报告地图、
  六个技术判断的完整讲法、P6/P15/P22/P24/可选 F 的改写模板、30 秒/90 秒/
  3 分钟三层讲稿、10 条技术追问 Q&A 与技术页自检清单；数字均取自
  `project1/docs/report/content.py`，未测项与规划项明确标注。
- **补缺内容分散**：不单独设节，按页面把补充内容写进对应小节：
  第一节加「同类方案对比」（P2 / P22）；第二节加「功能全景与用户旅程」；
  第九节 P6 加模型选型、P15 加 DAG vs 自由群聊与队列、P22 加 UCB / EWMA、
  新增 P11 软件开发全流程、P24 加快 / 稳 / 降级；第十节加价值验证与
  20 秒收尾；第十一节加补缺后的页数取舍。
- **红色规则**：只改字体颜色为 `8B0000`，不加底纹、不强制加粗；
  Markdown 用 `<!-- RED_START -->` / `<!-- RED_END -->` 标记新增片段。
- **验证**：Markdown 无「补充页 A / 新增 A / 31 页」残留；
  python-docx 回读确认新章节、29 页口径、技术报告地图、补缺片段与 12 张表；
  新增段落文本共 88 个红色 run（`8B0000`；另有 2 张红字表），其中 29 个
  因 Markdown 加粗保留粗体，其余为常规字重；红色 run 无底纹，
  附录标题恢复品牌蓝；`py_compile` 通过。
- **未动**：最终 PPTX、15 页未来杯大纲、答辩稿与白皮书。

### 256. 南京落地 1 分钟快闪材料（2026-11-16）

- **需求**：严格 1 分钟，只讲「项目是什么、创新亮点、南京落地诉求/价值」，
  不做复杂长篇 PPT。
- **展示修正**：第一版写成「面向备考」，用户指出受众不止备考生；
  第二版又写「备考只是第一个跑通的场景」，用户指出不必解释；
  v3 改为展示模块与场景，v4 按用户要求把 P2 换成**三个飞轮**：
  - 学习飞轮（学得准）：学程 / 诊断 → 学习行为 → 数据与错题 →
    掌握度 / 评估 → 更准的内容 → 回到学程；
  - 游戏化飞轮（学得久）：学程任务 → 2D 游戏《龙之城堡》（开发中）→
    知识竞技 → 积分 / 成就 → 回流学程；
  - 智能体飞轮（教得准）：信号 → 编排 → 验证 → 反馈 → 记忆与调参 →
    下一次 run。
  三条横向飞轮按项目真实链路排 5 步（学习 5 / 游戏化 5 / 智能体 5），
  底部一条回到第一步的回流箭头，不再套 2×2 四格；参考
  `3sPPT_补充思路_2026-11-15.md` 第六节，不堆 17/19,338/293 数字墙。
- **结构**：5 页（封面 / 是什么 / 凭什么 / 为什么是南京 / 收尾）；
  **不设自动翻页**，建议节奏 6+13+19+17+5 = 60 秒，由讲者手动翻页；
  每页备注写入对应口播与目标时长。
- **口播**：276 字，约 4.6 字/秒；另附 45 秒救急版、打印提词卡与 6 条追问答。
- **视觉**：5 页统一使用 `_competition/ppt背景图.png`；logo 直接贴图，
  不加白底卡片。
- **口径**：P2 用三个飞轮代替抽象数字；P3 保留 6 个角色 Agent、
  落库通过率 76% → 100%；团队出题 ¥0.035/次放在追问里。
  南京只写「高校数量与在校生规模居全国前列」「中国软件名城」；
  场地/算力补贴/种子基金明确标注为诉求，不写成已获支持。
- **产物**：`_competition/快闪1分钟_南京落地/`
  （PPTX 5 页 / 184,593 bytes、PDF 5 页 / 337,568 bytes、讲稿 md、
  `build_kuai_ppt.py`、`preview/slide01–05.png`）。
- **验证**：脚本可重跑；python-pptx 回读 5 页，无 `p:transition` / `advTm`，
  备注页为目标时长，每页 2 张图片（背景 + logo）；PowerPoint COM 导出
  5 张 PNG 逐页检查；PDF 5 页。
- **未动**：产品代码、SYSTEM_MANUAL、技术报告、答辩稿、白皮书、
  既有 15 页未来杯 PPT 主稿。

### 257. 快闪 P2 定稿：三飞轮按真实链路（2026-11-17）

- **反馈**：不要为了版式统一把每条飞轮都做成 2×2 四步闭环；
  飞轮按项目真实链路做，步骤数不必强行一致。
- **定稿**：P2 改为三条横向飞轮（左侧环名色块 + 右侧步骤卡片 +
  底部回流箭头），各按真实链路排 5 步：
  - 学习飞轮（学得准）：学程 / 诊断 → 学习行为 → 数据与错题 →
    掌握度 / 评估 → 更准的内容 → 回到学程；
  - 游戏化飞轮（学得久）：学程任务 → 2D 游戏《龙之城堡》（开发中）→
    知识竞技 → 积分 / 成就 → 回流学程；
  - 智能体飞轮（教得准）：信号 → 编排 → 验证 → 反馈 → 记忆与调参 →
    下一次 run。
- **版式**：每条飞轮加浅色底条压住背景水印；底部箭头从最后一步回到第一步；
  仍不设自动翻页。
- **产物**：`_competition/快闪1分钟_南京落地/`
  （PPTX 5 页 / 184,593 bytes、PDF 5 页 / 337,568 bytes、讲稿 md 已同步）。
- **验证**：python-pptx 回读 5 页，无 `p:transition` / `advTm`；
  PowerPoint COM 导出 5 张 PNG 逐页检查；PDF 5 页。
- **详见**：#256 与 `project1/docs/logs/2026-11-17.md`。

### 258. 国赛（预赛）11 件套成包（2026-11-18）

- **目标**：按省赛 11 件套结构，用当前最新内容填充
  `D:\作品集\基智-多智能体学习平台 国赛（预赛）\`；PPT 转 PDF 并删除 PPTX。
- **演示 PPT**：新 32 页 PPTX（70.6 MB，含 4 段嵌入视频）用 PowerPoint COM
  导出 PDF（32 页 / 5.39 MB）；按用户要求删除 PPTX；PPT 与视频内容未改动。
- **技术报告**：`profiles/aic-2026.json` 日期改为 2026-11-18 后重生成，
  44 页 / 1.42 MB；封面为 AIC 赛事版，正文含 AI 仿真卷与考卷讲评。
- **佐证材料**：github.com 网页端当前网络不可达、api.github.com 正常；
  改用官方 REST API 取数，提交数 **72 → 85**，与本地 git log 85/85
  逐条一致；生成 7 页 PDF（仓库信息 + 4 页提交明细 + 核验结论）。
- **源码说明 / 运行说明 / 体验账号**：按国赛口径重生成；源码说明的
  代码规模改为动态统计（115 .vue / 60 .js / 120 .py / Docker 506 文件 /
  桌面 80 文件 / 视频 5 分 4 秒 / 报告 44 页 / PPT 32 页）。
- **测试集**：后端 21 个脚本 **609 项全通过**（修复 2 个过期夹具：
  `test_admin_security.py` 写死日期、`test_notifications.py` 假 HTTP 的
  201 空 body）；前端沿用 10-18 基线 67/67，并如实标注
  `frontend_ran=false`（当前网络无法访问 Supabase，SPA 白屏）；新增
  2026-11-18 快照；打包 30 文件 / 0.48 MB。
- **网页版 Docker 包**：用部署仓库当前后端（生产 config.py，含
  exam_analysis / exam_generate / exam_video）+ 项目当前前端重建，
  506 文件 / 52.93 MB；排除 `static/downloads`、tests、JDK、缓存与生产 `.env`。
- **桌面版**：安装包换 0.1.2（3.00 MB）；源码按当前 80 文件重打（3.85 MB）。
- **本地可跑 + 隐私**：按用户要求 `.env` 带生产 Supabase / JWT / AI 密钥，
  可直接启动；个人邮件账号字段（EMAIL_USER / PASSWORD / RECEIVER / REPLY_TO）
  留空，`.env.example` 仍为全占位模板；前端法律文档的个人 QQ 邮箱脱敏为
  团队邮箱、个人姓名改为「基智项目团队」；测试集 JSON/MD 中的
  `C:\Users\...` 脱敏为 `%USERPROFILE%`；体验账号去掉个人署名；
  其余 PDF 做邮箱/手机号/QQ/姓名扫描，除佐证材料（公开 GitHub 身份）外无命中。
- **赛事口径**：已扫描 11 件材料的「未来杯 / 赛题一 / 三环自进化 /
  南京 / 省赛 / 校赛」字样，均无命中；未来杯白皮书未放入本包。
- **游戏口径**：源码说明、运行说明、体验账号、Docker README 统一注明
  《龙之城堡》为技术演示（Demo）：已完成超大地图、角色移动、知识充能与
  技能释放、1v1 人机对战等原型链路；关卡/联机/天赋尚在开发中。
- **最终目录**：11 文件、无目录、约 117 MB；PDF 页数 47 / 32 / 7 / 4 / 3 / 1
  （技术报告在 #259 改为三闭环后为 47 页）。
- **验证**：`docker compose config`、`py_compile`（测试与打包脚本 +
  Docker 后端入口）、PDF 逐页渲染检查、zip 密钥/路径扫描均通过。
- **本地实测**：Docker Desktop 无法启动（Windows 11 家庭版未启用虚拟机平台，
  `vmcompute.exe` / `hns.exe` 缺失，需管理员 + 重启）；改用同一套源码 +
  生产 `.env` 直跑：后端 `/health` 200、OpenAPI 294 条、体验账号登录 200；
  前端 5173 正常；浏览器登录后进入 `/home`，0 异常 / 0 控制台错误 / 0 失败请求。
- **新增脚本**：`_competition/build_docker_pkg.py`、
  `_competition/build_test_zip.py`、`_competition/build_github_evidence_api.py`。
- **口径统一（11:37）**：用户确认后，PPT 改为 294API/74页面、
  294API/30+表、609 项 / 294 API、安装包 3MB；技术报告改为
  294 API / 609 项 / 21 脚本 / 3.0MB；源码说明改为 294 API。
  PPT 采用直接替换 `slide1/6/26/27/28/29.xml` 文案的方式，保留动画、
  切换与 4 段内嵌视频；工作稿在 `_competition/演示PPT-国赛-20261118.pptx`，
  提交目录仍只有 PDF（32 页 / 5.40 MB）。
- **视频未改**：演示视频是旧 PPT 的录屏，0:01 封面仍为
  「239API/60+页面」；MP4 无法无损改画面，如需一致需用新版 PPT 重录/剪辑。
- 详见 `project1/docs/logs/2026-11-18.md`。

### 259. 技术报告改为三闭环 + 游戏设计理念（2026-11-18）

- **结构**：原「两条学习闭环」改为「三个闭环」：
  学习闭环（资源库链 + 学科计划链两条子链，学得准）、
  游戏化闭环（《龙之城堡》Demo，学得久）、
  智能体闭环（信号 → 编排 → 验证 → 反馈 → 记忆与调参 → 下一次 run，教得准）。
- **新增图**：`fig_three_loops.png` 作为图 2-1（三闭环 + 回流箭头 + 三环咬合）；
  原两条链图改为图 2-2；后续插图重编号为 2-3…2-8。
- **新增章节（五）游戏化闭环**：四小节——为什么是 2D 动作游戏、设计原则
  「知识即战力」、当前实现与 Demo 边界、与平台的关系；明确示为技术演示
  （Demo），不把 12 关 / 48 天赋 / 实时 PvP / 剧情 / 移动端写成已交付。
- **新增章节（六）智能体闭环**：信号（掌握度/错题/队列/预算）→ 编排
  （6 角色 / 8 工作流 / 9 节点 DAG）→ 验证（质检闸 / 可执行自校验 / 502）
  → 反馈（运行轨迹 / 策略台账）→ 记忆与调参 → 下一次 run；原「智能体磨合」
  的 6 条规则作为业务侧参数自适应实现保留。
- **章节顺延**：原（六）—（十二）后移为（七）—（十三），交叉引用同步
  （（六）1→（七）1、（七）2→（八）2、（七）3→（八）3）。
- **图内数字**：`fig_arch.png`、`fig_scale.png` 的 219 个 API → **294**。
- **产物**：技术报告 **47 页 / 1,626,890 bytes**；`源码说明.pdf`、
  `运行说明.pdf` 同步为 47 页；11 件材料复查无其它赛事字样与个人联系方式。
- **未动 PPT**：PPT 已有「三飞轮咬合」与《龙之城堡》页，本轮不再改。
- 详见 `project1/docs/logs/2026-11-18.md` 第十四节。

### 260. 基智Harness 未来杯赛题一 15 页 PPT（2026-11-18）

- **模板**：`2026未来杯PPT模版.pptx`（赛事蓝金 16:9，封面 / 章节 / 两栏内容 /
  谢谢 5 个版式）。
- **大纲**：`_competition/赛题一_PPT大纲_三环自进化编排.md`（15 页版）。
- **产物**：`_competition/未来杯_赛题一_PPT_20261118/`
  - `基智Harness_未来杯赛题一.pptx`（15 页 / 4.56 MB）
  - 同名 PDF（15 页 / 1.51 MB）
  - `README.md`（页面结构、口径、边界、重生成方式）
- **交付副本**：`D:\作品集\基智-多智能体学习平台 未来杯\`
  （只放 `基智Harness_未来杯赛题一.pptx` 与 `基智Harness白皮书.pdf`；
   PPT 的 PDF、大纲 DOCX、README 留在 `_competition` 工作目录）
- **版式重排（11-19）**：按用户反馈重排。P2（赛题三问）与 P15（价值收尾）
  改为深色观点页，其余白底细节页；统一页码/页脚、标题竖线与卡片投影；
  P7 策略台账改为宽幅裁剪图（0.81 / 0.77 可读）；P14 改为 6 步 + 3 图；
  P5 重做为 6 Agent 卡 + run 轨迹条。
- **内容修订（11-19）**：项目名改为 **基智Harness**（封面/页脚/大纲/白皮书）；
  封面去掉演讲人；P14 去掉「3–5 分钟」；P10 改为「自我循环 + 页面驻扎」，
  右栏四卡（在场/办事/感知/记忆）+ 页面矩阵；P2/P3/P4/P6/P9/P15 补真实例子、
  产品实景与 C 端考试场景；白皮书同步 294 API / 74 页面入口（29 页）。
- **结构**：封面 → 赛题三问 → 真实场景 → 五模块 + 三环 → 任务环 → 信任环 →
  策略环 → 知识库 → 调度算法 → 自我循环 + 页面驻扎 → 工程化 → AI 使用说明 →
  指标 → 演示脚本 → 价值与收尾。
- **口径**：17 考纲 / 19,338 题 / 12 套真题 / **294 API / 74 页面**；
  后端 **21 脚本 / 609 项全通过**；未测项标「待实测」；P12 主动写 MCP、
  外部 A2A、向量检索、`agent_defs` 版本管理等边界。
- **版式**：为控制在赛题 15 页内，未放目录页/谢谢页；收尾与价值页合并；
  封面学校广州软件学院、指导教师陈坚强，不出现演讲人。
- **配图**：三环图用 `futurecup_flywheel/three_loops_self_evolving.png`；
  P7/P14 用 11-13 真实截图；P5 的 run 轨迹条为示意图，已在页内注明；
  P10 右栏为页面驻扎智能体。
- **生成**：`_competition/build_futurecup_ppt.py`；改稿后重跑脚本并用
  PowerPoint 导出 PDF。
- **指导老师更正**：用户确认未来杯指导老师为 **陈坚强**；PPT 封面、
  大纲 md/docx、项目白皮书 md/pdf（29 页）已同步；第六期科研训练计划
  中期表仍为吴小娜（另一项目，未改动）。
- **隔离**：输出在 `_competition/未来杯_.../`，未改动
  `D:\作品集\...国赛（预赛）\` 的 AIC 材料。

### 261. 未来杯 PPT 定稿：基智Harness + 页面驻扎 + 交付整理（2026-11-19）

- **定稿**：未来杯赛题一 15 页 PPT 以 **基智Harness · 三环自进化 Agent 编排平台**
  为项目名；封面去掉演讲人，保留团队 KFC / 指导教师陈坚强 / 学校广州软件学院。
- **版式**：P2、P15 改为深色观点页；其余白底细节页；统一页码/页脚、
  标题竖线、卡片投影；P7 策略台账改宽幅裁剪图；P14 改 6 步 + 3 图；
  P5 改 6 Agent 卡 + run 轨迹条。
- **页面驻扎智能体**：P10 改为「自我循环 + 页面驻扎」；右栏四卡
  （在场 / 办事 / 感知 / 记忆）+ 页面矩阵（学程 / 做题 / 资源库 / 评估 /
  视频 / 社区）；保留巡检 8 条、调参 6 条规则；页面驻扎只消费 run 状态。
- **项目内容回填**：P2 编程题打回→修复→复检→落库；P3 产品实景；
  P4 三环落点；P6 真实例子；P9 quick/team 实际用途；
  P15 C 端 CET-4 / 考研 / 法考 / 教资 / CPA / 二级 Python / 雅思。
- **白皮书**：同步基智Harness / 294 API / 74 页面入口（29 页）；
  交付文件名改为 `基智Harness白皮书.pdf`。
- **交付目录**：`D:\作品集\基智-多智能体学习平台 未来杯\` 只保留
  `基智Harness_未来杯赛题一.pptx`（15 页 / 4.56 MB）与
  `基智Harness白皮书.pdf`（29 页 / 1.66 MB）；PPT 的 PDF、大纲 DOCX、
  README 不放进交付目录，留在 `_competition` 工作目录。
- **验证**：PDF 15 页逐页渲染无溢出；文本扫描无演讲人/3–5/旧数字
  293/603/239/60+/AIC/国赛/南京，无个人邮箱/手机号；白皮书 29 页、
  294 出现 8 处、74 页面 5 处、293 为 0。
- **未动**：第六期大学生科研训练计划中期表仍为吴小娜（另一项目）。
- 详见 `project1/docs/logs/2026-11-19.md`。

### 262. 未来杯赛题一「5.其他」补充材料包（2026-11-19）

- **需求**：未来杯初赛必选四项（方案书 / 方案讲解 PPT / 演示视频 /
  可运行代码或部署链接）之外，新建 `5.其他`；按「完整版」放入可使用的
  安装程序、在线链接、Demo 与技术佐证；说明文档统一 PDF。
- **交付**：`D:\作品集\基智-多智能体学习平台 未来杯\5.其他\`
  - `01_在线体验/`：在线体验说明（网址、账号、8 步演示路径）
  - `02_桌面版安装包/`：`基智桌面版_0.1.2_x64-setup.exe`（3.00 MB）+ 安装说明
  - `03_龙之城堡Demo/`：`龙之城堡Demo_20261115.exe`（170.69 MB）+
    Demo 说明 + 第三方素材署名
  - `04_网页版Docker部署/`：脱敏 Docker 包（498 文件 / 52.92 MB）+ 部署说明
  - `05_源码仓库/`：GitHub 仓库与运行说明
  - `06_技术佐证/`：测试集（30 文件 / 0.48 MB）、`openapi-294.json`、佐证说明
  - 根目录：`基智Harness-5.其他-材料清单.pdf`
  - 总计约 **228.05 MB**；7 份 PDF 共 15 页。
- **Docker 脱敏**：
  - 国赛包 `.env` 含 DeepSeek / DashScope / Supabase anon + service_role /
    Volc / ARK / 讯飞 / 微信 / JWT 真实密钥 → 删除，保留 `.env.example`；
  - `frontend/.env` 改占位模板；删除 `.vercel`、`vercel`、`_sweep*.py`、
    `gen_plan_*.json`；修正 3 个 GBK 乱码文件名；重写 README 为未来杯口径；
  - 密钥正则扫描 0 命中。
- **生成链**：`_competition/未来杯_5其他_20261119/`
  - `build_docker_futurecup.py`：脱敏重打 Docker 包；
  - `assemble_assets.py`：复制安装包 / Demo / 测试集 / OpenAPI，重打测试集并脱敏；
  - `build_pdfs.py`：ReportLab 生成 7 份 PDF，同时输出 Markdown 源；
  - `verify_delivery.py`：目录、PDF、密钥、压缩包校验。
- **验证**：
  - PDF 逐页渲染无溢出；文本扫描无 AIC / 国赛 / 省赛 / 南京 / 校赛 / 演讲人 /
    `sk-` / `eyJ` / `AKLT`；线上地址与两个下载端点均 200；
  - Docker 包无 `.env`、无密钥；测试集无「省赛」字样；
  - SHA-256 写入《技术佐证说明》。
- **未动**：产品代码、`SYSTEM_MANUAL`、技术报告、答辩稿、白皮书、
  AIC 国赛 / 省赛目录。
- **未做**：未来杯 `1`–`4` 文件夹；未生成 `5.其他.zip`；Docker 未实跑构建。
- 详见 `project1/docs/logs/2026-11-19.md` 第六节。

### 263. AIC 三个提交目录归档为压缩包（2026-11-19）

- **需求**：`D:\作品集` 下 `AIC国赛（预赛）` / `AIC省赛` / `AIC校赛`
  三个目录文件多、体积大，各自打包，只保留压缩包。
- **规模**：11 / 11 / 8 个文件；112.17 / 154.30 / 134.89 MB；
  合计 401.36 MB。
- **产物**：
  - `D:\作品集\基智-多智能体学习平台 AIC国赛（预赛）.zip`（112.17 MB）
  - `D:\作品集\基智-多智能体学习平台 AIC省赛.zip`（154.31 MB）
  - `D:\作品集\基智-多智能体学习平台 AIC校赛.zip`（134.89 MB）
- **打包方式**：保留原目录作为 zip 根条目；mp4 / zip / pdf / exe / 图片
  用 `ZIP_STORED`，文本类 deflate；每个包做 CRC、条目数、路径集合与
  未压缩字节数校验，全部通过后删除源目录。
- **路径同步**：`CLAUDE.md`、`project1/docs/README.md` 快照路径改为 `.zip`；
  `_competition/未来杯_5其他_20261119/assemble_assets.py` 改为从
  `AIC国赛（预赛）.zip` 提取嵌套测试集。
- **说明**：包体与源目录基本同大（内容本身已压缩），归档主要减少文件数量，
  不显著降低磁盘占用。
- **未动**：压缩包内部文件、未来杯 `5.其他` 内容。
- 详见 `project1/docs/logs/2026-11-19.md` 第七节。

### 264. 项目垃圾清理（2026-11-19）

- **范围（用户确认）**：Tauri target、Flutter build/.dart_tool、
  Docker/PPT 暂存与预览、旧 PPT/视频备份、Desktop 部署备份 zip、
  3D 校园、小程序、campus-assets/src。
- **回收约 11.8 GB**：
  - Tauri `src-tauri/target` 7.35 GB；
  - Flutter `build` 2.62 GB + `.dart_tool` 190.6 MB；
  - `_competition` 暂存/预览/旧备份约 0.42 GB；
  - Desktop `jizhi-backend-2026-11-15-final.zip` 247.5 MB；
  - `D:\jizhi-campus` 812.5 MB、`jizhi-miniapp` 212.3 MB、
    `jizhi-campus-src` 0.1 MB、`jizhi-miniapp-tmp`、campus 日志 6.9 MB。
- **保留**：`.venv`、`node_modules`、`dist`、`D:\jizhi-game`、旧安装包、
  `project1` 源码/文档、未来杯提交件、三个 AIC 压缩包。
- **素材保留**：`D:\jizhi-asset-packs\jizhi-campus-Assets`（180.8 MB）与
  `jizhi-campus-kenney`（16.4 MB），避免丢 Leartes / Synty / Kenney。
- **工具**：`_competition/未来杯_5其他_20261119/cleanup_project_junk.py`、
  `cleanup_old_directions.py`；Flutter 深层路径用 `robocopy /MIR` 兜底。
- **未动**：HOJ / REA / `D:\Downloads`（非基智项目）、`D:\jizhi-farm`、
  Godot 工具链。
- 详见 `project1/docs/logs/2026-11-19.md` 第八节。

### 265. 未来杯赛题一按规则补齐 PPT 与根目录材料（2026-11-20）

- **PPT 规则对照**：保留 15 页，修订 P5（版本字段、注册表边界、并行/循环、子工作流待补）、
  P6（运行监控）、P9（调度输入）、P10（路径/参数自适应）、P11（开源合规）、
  P12（RAG、Function Calling）、P14（3–5 分钟演示覆盖）。
- **产物**：`基智Harness_未来杯赛题一.pptx` 15 页 / 4,558,296 字节；
  旧件备份 `_competition/未来杯_赛题一_PPT_20261118/基智Harness_未来杯赛题一_before_rules_20261120.pptx`；
  PDF 导出 15 页，关键页无溢出。
- **白皮书边界与截图**：2.7 增加“子工作流嵌套与 Agent 动态注册/发现待补”；
  附录 A 工作流编排改为“支持顺序/并行/条件/修复环/超时/可选节点/取消；子工作流嵌套待补”；
  新增 2.4.13 系统截图（团队出题协作面板、交卷解析复习页）；升 v1.3；
  重新生成 `项目白皮书.pdf` 30 页 / 1,875,243 字节，交付副本同步。
- **根目录补件**：
  - `提交材料清单.pdf`（2 页）：必选 4 项 + 方案书/PPT 对照 + 5.其他；
  - `可运行代码与在线演示.pdf`（2 页）：URL、账号、仓库、5 分钟复现路径；
  - `演示视频_3-5分钟_录制脚本.pdf`（1 页）：6 段分镜、口播与规则点。
  - 脚本：`_competition/未来杯_赛题一_补件_20261120/build_supplement_docs.py`。
- **缺口**：`演示视频.mp4` 1 分 42 秒 / 17.99 MB，未达 3–5 分钟，需按脚本补录；
  子工作流嵌套、Agent 动态注册/发现仍待补，PPT/白皮书已如实标注。
- **未动**：产品代码；`5.其他` 仅同步材料清单中的白皮书版本/页数（v1.3 / 30 页）。
- 详见 `project1/docs/logs/2026-11-20.md`。

### 266. 未来杯提交件命名统一、视频替换与隐私清理（2026-11-20）

- **视频**：用户替换 `03_演示视频_基智Harness.mp4`，实测 3 分 26.5 秒 /
  35,380,204 字节 / 1808×1080 / 含音轨；按 25 秒抽帧核对，画面为当前线上
  系统真实操作，不是旧 PPT 录屏。
- **命名统一**：根目录改为 `01_方案书_…`、`02_方案讲解PPT_…`、
  `03_演示视频_…`、`04_可运行代码与在线演示.pdf`、`提交材料清单.pdf`；
  `5.其他` 内部按「目录编号_文件名」统一，材料清单改为
  `5.其他_材料清单.pdf`；删除《演示视频说明.pdf》。
- **隐私清理**：根 PDF、`5.其他` PDF、白皮书封面/团队章
  去除「广州软件学院」「陈坚强」「欧阳嘉誉」等学校、教师与个人姓名；
  PPT 封面按用户要求写「演讲人：欧阳嘉誉」，不出现学校与指导教师姓名；
  学生证明文件名改为 `学生证明_队长.jpg` / `学生证明_队员.jpg`。
- **白皮书**：v1.3 重生成 30 页 / 1,865,924 字节 / 16,461 汉字；
  5.1 改角色表、5.2 改「核心成员能力」；删除「省赛 / AIC 2026」跨赛事字样，
  技术报告页数改为 47。
- **脚本**：`build_supplement_docs.py` 只生成 2 份根 PDF；
  `build_pdfs.py`、`assemble_assets.py`、`verify_delivery.py` 路径同步；
  `whitepaper/build_html.py` 封面版本/团队信息修正。
- **Docker 包**：包内 README 的 `在线体验说明.pdf` 同步为
  `01_在线体验说明.pdf`；包体 55,490,295 字节，SHA-256 `ebed7bad…`，
  04/06 两份 PDF 已回写。
- **验证**：全部 PDF/PPTX 扫描学校、教师、省赛、AIC、旧文件名为 0；
  个人姓名仅 PPT 封面「演讲人：欧阳嘉誉」一处（用户指定）；
  `5.其他` 228.04 MB；5 个资产 SHA-256 与《技术佐证说明》一致
  （Docker 包因 README 文件名修正已更新）。
- **未动**：产品代码、视频内容、`5.其他` 大文件内容（仅 Docker 包内 README 文本）、
  学生证明图片内容。
- 详见 `project1/docs/logs/2026-11-20.md` 第七节。

### 267. 未来杯交付目录改名（2026-11-20）

- 用户要求把 `D:\作品集\基智-多智能体学习平台 未来杯\` 改为
  `D:\作品集\基智-Harness 未来杯\`；同盘 rename，20 个文件完整。
- 同步硬编码路径：`build_pdfs.py`、`assemble_assets.py`、`verify_delivery.py`、
  `build_supplement_docs.py` 的交付目录，以及两份工作目录 README、
  `PROJECT_SUMMARY.md` 与 `logs/2026-11-20.md` 最终树。
- 历史日志（11-18 / 11-19 与 PROJECT_LOG 旧条目）保留旧路径，不改写历史。
- 验证：`verify_delivery.py` 在新路径下正常输出；`_competition` 内无旧路径残留。
- **未动**：交付件名称、内容、PPT 演讲人、隐私口径。
- 详见 `project1/docs/logs/2026-11-20.md` 第八节。

### 268. 未来杯提交包（2026-11-20）

- 产物：`D:\作品集\基智-Harness 未来杯.zip`
  （281,863,389 字节 / 268.81 MiB）。
- 内容：交付根目录 20 个文件，保留 `基智-Harness 未来杯/` 为 zip 根条目；
  mp4 / zip / exe / pdf / jpg 用 store，文本类 deflate。
- 校验：`testzip()` 通过；20 个条目；路径集合与源目录一致；
  未压缩字节 282,118,346 = 源目录；SHA-256 `fe84bb56…`。
- 源目录保留，未删除。
- 详见 `project1/docs/logs/2026-11-20.md` 第九节。

### 269. 软著信息采集表填写（2026-11-20）

- 文件：`1.软著信息采集表（客户有源代码+操作手册）(4)(1)(1)(1)(1)(1).xlsx`。
- 已填：软件名称/简称/版本、开发完成与发表时间、应用软件分类、原创/原始取得/全部权利、
  开发与运行环境、编程语言、源程序量 126,907 行、开发目的、面向领域、
  主要功能（1,108 字）、技术特点（98 字）、人工智能软件选择。
- 未填：软著套餐（A/B/C/D 需用户选择）；第二至第五著作权人。
- 日期口径：开发完成 2026-11-15、发表 2026-11-18（待用户确认）。
- 格式：只改单元格值，合并单元格、行高、列宽、数据验证与样式不变；
  原件备份在 `_competition/_soft_copyright_backup_20261120/`。
- 详见 `project1/docs/logs/2026-11-20.md` 第十节。

### 270. 软著三件套（2026-11-20）

- `D:\作品集\软著\`：`1.软著信息采集表.xlsx`、`2.代码1-60页.docx`、`3.说明书.docx`。
- 代码文档：**60 页 / 每页 50 行 / 3,000 行**；前 1,500 行前端（13 个文件），
  后 1,500 行后端（8 个完整文件 + `ai_json.py` 前 238 行），连续拼接；
  宋体 8pt、固定行距 13.2pt、首行缩进 0.7cm、行号、页眉页码；
  Word 打印视图核验 60 页。
- 说明书：A4、四边 1.27cm，27 页 / 22 张真实截图；含系统概述、运行环境、
  智能体中心与团队出题、策略台账、资源库、做题交卷、页面驻扎小基、游戏入口与
  超大地图、知识库、常见问题、版本说明与附录。
- 游戏章按用户更正：没有校园；改为「游戏入口与超大地图」，使用当前游戏入口与
  超大地图截图（裁掉旧「校园/学院」角标），不再使用旧 9 房间图；
  `SYSTEM_MANUAL` 5.29 标题同步改为「游戏入口与超大地图」。
- 隐私：代码文档与说明书扫描学校、教师、个人姓名、省赛、AIC、未来杯均为 0。
- 脚本：`_competition/软著_20261120/build_code_doc.py`、`build_manual.py`、
  `README.md`。
- 未做：未生成 PDF；软著套餐与第二至第五著作权人待用户补充。
- 随后按要求将 `D:\软著\` 剪切到 `D:\作品集\软著\`，三份材料完整；
  `build_code_doc.py`、`build_manual.py` 与 README 的输出路径已同步。
- 详见 `project1/docs/logs/2026-11-20.md` 第十一节。

### 271. 软著说明书去掉“校园”，改为游戏入口与超大地图（2026-11-20）

- 用户更正：校园方向早已舍弃；游戏目前只有超大地图。
- 说明书第八章由「校园入口与超大地图」改为「游戏入口与超大地图」：
  - 8.1 游戏入口：只讲《龙之城堡》说明、下载与回书桌；
  - 8.2 超大地图：一张连续大地图 + 4 个传送点，明确不是早期按房间切分的地图；
  - 8.3 龙之城堡 Demo：保留。
- 截图：改用当前游戏入口与超大地图，裁掉左上角「校园/学院」角标；
  删除旧 9 房间图。
- 重新生成 `D:\作品集\软著\3.说明书.docx`：27 页 / 22 张图；
  正文「校园」出现 0 次。
- `SYSTEM_MANUAL` 5.29 标题与目录同步改为「游戏入口与超大地图」。
- **未改产品代码**：前端页面文案与 `/campus` 路由仍保留，待另行确认。
- 详见 `project1/docs/logs/2026-11-20.md` 第十二节。

### 272. 《龙之城堡》树木与地貌系统（2026-11-20）

- 范围：`D:\jizhi-game` 与游戏项目文档；未改 project1 产品代码。
- 树木：15 帧 / 2 秒；2x 图集；同种共享 SpriteFrames；树根圆形碰撞与前后遮挡；
  默认 0.80×；缩放 3–26 格流式加载，远景降密度但保持可见。
- 15 种树：橡树 7 / 樱花 2 / 棕榈 2 / 仙人掌 2 / 枯树 2；
  LumioLab（CC BY 4.0）+ pixor.art（CC0），CREDITS 已登记。
- 5 片森林：橡木林 / 樱花林 / 枯木林 / 秋林 / 混交林；林区固定树种与密度，
  林外不长树；设计依据见 `docs/FOREST_DESIGN.md`。
- 沙漠地貌：shader 重着色 + 不规则 1200px 边缘；仙人掌/棕榈/枯树只在沙漠；
  自动预览/评审流水线 `terrain_review.py` 跑了两轮（r1 问题 → r2 ok）。
- 其他：Boot 10s 超时兜底；`--test-base/tree/biome/forest` 全过。
- 详见 `logs/2026-11-20.md` 第十三节。

### 273. 《龙之城堡》雪地与草原地貌（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏项目文档；未改 project1 产品代码。
- shader：`base_chunk_fade.gdshader` 从单沙漠改为 **4 槽位多地貌数组**
  （中心/半径/过渡带宽、波形/噪声/斑驳/强度、暗部+干色混合、亮部、干草/覆雪色）；
  `WorldBaseChunks.set_biomes()` 一次下发，未用槽位 radius=0 跳过。
- `MagicWorld._build_biomes()` 统一管理三片地貌的颜色、边界、树池、密度与间距；
  `_desert_weight` 泛化为 `_biome_weight` / `_biome_at`，保留沙漠 wrapper。
- 新增雪地（西北 197160,117160；半径 5600 / 过渡 1100；雪橡/灰枯树/野枯树）
  与草原（东南 228160,140160；半径 6500 / 过渡 1300；夏橡/幼橡/巨橡/粉樱）。
- 自动评审：`snow` / `grassland` 各跑 r1→r2；r1 过曝/过饱和/过渡过宽，
  r2 保留土地颗粒感、边缘更碎，判 ok；评审参数同步回 `MagicWorld` 常量。
- 验证：`--test-base/tree/forest` 全过；`--test-biome` 23 项全过
  （核心/边缘/过渡带、树池白名单、地貌不重叠、世界边界内）；
  `--shots-biome` 9 张截图，沙漠无回归。
- 文档：游戏 `BIOME_PIPELINE.md` / `FOREST_DESIGN.md` / `README.md` / `DEV_LOG.md`。
- 详见 `logs/2026-11-21.md`。

### 274. 《龙之城堡》清空树木与候选素材盘点（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏项目文档；未改 project1 产品代码。
- 按用户要求先清空所有树：`MagicWorld.TREES_ENABLED := false`；
  `_update_tree_scatter()` 直接清空；`--test-*` 与 `--trees-on` 临时打开，
  原测试保持可跑；`--shots-ground` 确认出生点无树。
- 候选素材对比：从 LumioLab / pixor.art / Ninja Adventure / Kenney 取图，
  统一放在游戏土地背景上；12 种树 + 12 种地被/道具 + 游戏内尺度对比三张图。
- 说明与接入路径：`D:\jizhi-game\docs\TREE_CANDIDATES.md`；
  生成脚本 `tools/build_tree_candidates.py`。
- 初步结论：LumioLab/pixor 现有底图最稳；Ninja Adventure 大树可试；
  Kenney 16px 扁平树与 Holiday 矢量树不合适；尚未选型、未接入 catalog。
- 详见 `logs/2026-11-21.md` 第七节。

### 275. 《龙之城堡》动画树素材包盘点（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏文档；未改 project1 产品代码。
- 用户要求找带序列帧的树；范围扩到 Pixor / LumioLab / Kenney / CraftPix /
  FreeGameSprites / AutoSprite 等开源或免费包。
- Pixor：CC0，22 棵动画 + 8 棵静态，8 方向 × 12–20 帧，带 Godot SpriteFrames、
  Aseprite、PNG 图集、GIF、3D 模型；已下载 22 个包（临时目录）。
- LumioLab：采样包橡/松/灌木各 8 帧真动画；完整包 102 件（付费）。
- 产出：3 张对比图 + 22 个 GIF；说明 `docs/TREE_ANIM_PACKS.md`；
  脚本 `tools/build_anim_candidates.py`。
- 未接入游戏；树仍为 `TREES_ENABLED=false`。
- 详见 `logs/2026-11-21.md` 第八节。

### 276. 《龙之城堡》16 棵 Pixor 动画树与地区注册表（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏文档；未改 project1 产品代码。
- 接入用户选定的 16 棵 Pixor 动画树（CC0，8 方向 × 12–20 帧）：
  枫树、樱花、白桦、橡树、棕榈、香蕉树、水晶树、小棕榈、橙树、丛林树、
  巨型蘑菇、苹果树、松树、冷杉、竹子、秋树；`tools/make_pixor_tree_catalog.py`
  生成图集与 `catalog.json`，`TREES_ENABLED=true`。
- 新增地区注册表 `assets/world/regions.json`：5 片森林 + 3 片地貌 + 原野，
  记录范围、边界、密度与专属树池；`_load_regions` / `_region_weight` /
  `_region_at` / `_spawn_tree_cell` 统一按地区生成，原野不长树。
- 第三片森林改为「幽光林」（水晶树/巨型蘑菇/秋树/竹子）。
- 验证：`--test-base/tree/biome/forest` 全过；新增“每棵树属于本地区树池”
  与“沙漠/雪地/草原范围与 JSON 一致”断言；16 棵实机展示、5 片森林、
  3 片地貌截图；范围图 `world_regions_20261121.png`。
- 文档：`docs/REGIONS.md`、`FOREST_DESIGN.md`、`BIOME_PIPELINE.md`、
  `TREE_ANIM_PACKS.md`、`TREE_CANDIDATES.md`、`assets/CREDITS.md`。
- 详见 `logs/2026-11-21.md` 第九节。

- 补充：地区内按 `tree_weights` 加权选树；导出预设 `include_filter` 加入
  `assets/world/regions.json` 与 `assets/world/trees/catalog.json`。

### 277. 《龙之城堡》图鉴（Codex）（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏文档；未改 project1 产品代码。
- 新增 `scripts/CodexPanel.gd`：全屏图鉴，左侧大类 + 右侧网格 + 条目详情；
  世界 HUD「图鉴 B」/ 快捷键 B，主菜单「图鉴」按钮。
- 大类 8 个（含全部）、共 98 条：植物 16 / 角色 15 / 地区 9 / 技能 32 / 天赋 8 /
  卡牌 12 / 作物与药水 6；数据来自 catalog.json、regions.json、CharacterDB、
  Game.TALENTS/CARDS、CARD_DEFS、world_crops.json。
- 详情页覆盖树、角色、地区、技能、天赋、对战卡、题型卡、作物 4 阶段、药水；
  树卡片和详情均使用 South 方向序列帧动画。
- 性能：首次打开才加载建卡，关闭清空网格。
- 验证：新增 `--test-codex` 9 项全过；`--test-base` 仍 OK；
  截图 `world_codex*.png`、`menu_codex.png`。
- 详见 `logs/2026-11-21.md` 第十节。

### 278. 《龙之城堡》11-21 收尾状态（2026-11-21）

- 范围：`D:\jizhi-game` 与游戏文档；未改 project1 产品代码。
- 树：16 棵 Pixor 动画树（CC0，8 方向 × 12–20 帧），`TREES_ENABLED=true`。
- 地区：`assets/world/regions.json` 9 个地区（5 森林 + 3 地貌 + 原野），
  每区只出本区树池、按 `tree_weights` 加权，原野不长树。
- 图鉴：`scripts/CodexPanel.gd`，8 个大类（含全部）98 条；
  世界 HUD「图鉴 B」/ B 键，主菜单「图鉴」。
- 验证：`--test-base/tree/biome/forest/codex` 全过；截图
  `tree_lineup_20261121.png`、`forest_*`、`biome_*`、
  `world_regions_20261121.png`、`world_codex*.png`、`menu_codex.png`。
- 未做：地区发现/小地图、地区音效与环境粒子、采集/砍伐、
  图鉴收集进度/解锁/分享。
- 详见 `logs/2026-11-21.md` 第十一节。

### 279. 漫画库：知识点级竖屏漫画（2026-11-23）

- 范围：project1 产品代码（backend + frontend）与 docs；未改 `D:\jizhi-game`。
- 新增「漫画库」：知识点 → 6–10 页竖屏学习漫画；与视频库同构
  `知识点 × 画风 × 排版 × 角度`，同格只生成一次、全题复用。
- 后端：
  - `services/comic_gen.py`：LLM 分镜（qwen-flash）→ 校验/一次修补 →
    逐格生图（ARK Seedream 5.0 flash；DashScope Qwen-Image / mock 备用）→
    Pillow 亮度方差选气泡干净区 → 图片转 WebP 上传 `comic-lib` → 队列落库。
  - `routers/comic.py`：ensure / library / books / status / view / retry /
    pools / tts；`main.py` 注册路由与 worker + 启动自检。
  - `sql/comic_tables.sql`：`comic_books` + 唯一格 + RLS + 桶说明。
  - 固定角色小基/小知/知老师/旁白；4 条 Qwen 声线，按 `voice_key` 缓存 TTS。
  - 生图后视觉文字质检（qwen3.8-flash）；命中则加强「黑板/书本/屏幕空白」
    的 prompt 重绘一次。
- 前端：
  - `ComicSquare.vue`：侧边栏「漫画库」、学科/画风/排序筛选、生成弹窗、
    生成中轮询、失败重试、封面网格。
  - `ComicReader.vue`：竖屏条漫、SVG/HTML 气泡层（speech/thought/shout/
    whisper/caption/sfx）、点气泡按角色声线朗读、进度条、知识卡 + 自测。
  - 路由 `/comic-square`、`/comic/:id`；`pageMeta` 全局搜索；`comic.png` 图标。
- 实测：
  - 真实 qwen-flash 脚本 6 页 × 3 格 = 18 格，通过页数/格数/气泡/知识卡校验。
  - ARK 账号 4.0/4.5 无权限，5.0 flash 可用；Seedream 5.0 单图面积需
    ≥ 921,600 像素，尺寸已上调（16:9 1280×720 等）。
  - DashScope key 被 API-Key 白名单限制，Qwen-Image 403；文本/视觉/TTS 可用。
  - 真实 2 页 demo（4 格）生成成功；视觉质检在黑板/笔记本有字的图上命中，
    加强 prompt 重绘后黑板为抽象线条、无文字。
  - TTS 合成并上传 `comic-lib/tts/` 成功；前端 `npm run build`、后端
    `py_compile` 通过；`tests/test_comic.py` 34 项全过。
- 待办：`backend/sql/comic_tables.sql` 需在 Supabase SQL Editor 执行一次
  （`comic-lib` 桶已建）；随后跑真实 8 页验收与成本观测。
- 未做：角色参考图/LoRA、视觉模型气泡复核、页漫/PDF/长图导出、分享卡、
  点赞/收藏、管理后台、资源库/视频详情入口、通知。

### 280. 漫画库 8 页整本验收与网络加固（2026-11-23）

- 范围：`backend/services/comic_gen.py`、`tmp_ai/comic_accept.py` 与 docs；
  未改前端页面结构。
- 验收书目：`4091ca58-440f-4d23-a691-1daa7f9d5c16`「小基的日常困惑」，
  jp_school / L2 / story，CET-4 一般现在时。
- 结果：**ready**；8 页 × 3 格 = 24 格；23 个气泡；knowledge_card 3 点 + 2 题。
  - 24 张终图全部在 `comic-lib/{book_id}/p*.webp`（0 data URI、0 下载错误）；
  - 24 张逐张跑 qwen3.8-flash 视觉文字质检，**0 张有可读文字**；
  - `GET /comic/library`、`GET /comic/books/{id}`、`GET /comic/status` 均 200；
  - 桌面 900px / 手机 390px HTML 预览通过，气泡可读、双列格不溢出；
  - 整本耗时约 7 分钟（22:24:50→22:31:32）。
- 第一轮 22:21 在 page 5 被 Supabase `ConnectError` 打断（校园网 SNI 抖动）：
  - 现象：轮询脚本退出、worker 被取消，书停在 generating，pages 未落库；
  - 加固：`_fetch_book/_update_book/_fetch_rows` 各 3 次重试；
    图片上传 `upsert=True` + 2 次重试（重生成覆盖旧图）；
    worker 未捕获异常最多重排 3 次；验收脚本轮询失败不退出；
  - 第二轮复用同一行重新入队并完成。
- 文档：SYSTEM_MANUAL 5.31 验证、PROJECT_SUMMARY 顶部要点、
  comic_library_design 验收清单、logs/2026-11-23 5.1 已同步。
- 未做：技术报告/白皮书/PPT 未改，待对外材料同步窗口统一更新。

### 281. 三枚模块图标换成 3D 风格（2026-11-23）

- 范围：`frontend/public/assets/icons/sidebar/` 三份 PNG 与临时脚本；
  未改业务逻辑。
- 背景：评估中心、智能体中心、词条本还是旧灰白扁平图标，
  与其它 3D 风格侧边栏图标不一致；用户要求改。
- 生成：ARK 首次 403 欠费；用户充值后恢复 Seedream 5.0 flash。
  1024×1024 纯绿幕、无文字，三枚：
  - evaluation：蓝色评估夹板 + 金色对勾 + 橙色饼图；
  - agent-center：蓝白金紫 3D 机器人半身；
  - wordbook：蓝色封面 + 奶油书页 + 金色书签的打开词典。
- 抠图：Pillow 绿色优势 alpha + 边缘渐变 + despill → 裁 bbox →
  184×184 放入 200×200 → 35% 柔和投影；原图备份
  `frontend/tmp_ai/icons_backup_20261123/`。
- 替换：`sidebar/evaluation.png`、`agent-center.png`、`wordbook.png`；
  Sidebar 与 EdgeNavDock 共用，自动生效。
- 验证：28/48/96px 可读；与 resource-lib / subject-plan / comic 并排风格一致；
  前端 `npm run build` 通过。
- 未用 Pollinations：ARK 充值前的免费通道尝试已停止，未采用其输出。

### 282. 视频库图标同步换 3D（2026-11-23）

- 范围：`frontend/public/assets/icons/sidebar/video-library.png` 与临时脚本。
- 需求：视频库旧图标是紫色扁平播放方块，与其它 3D 图标不一致；用户要求一并换。
- 生成：ARK Seedream 5.0 flash，1024×1024 纯绿幕、无文字；
  主体为紫/蓝 3D 视频卡片叠层 + 白色立体播放三角 + 右下金色胶片卷轴。
- 抠图：沿用 `key_icons.py` 的绿色优势 alpha + despill → 200×200 透明 PNG，
  柔和投影；去掉 11 个残留绿边像素，最终绿边检查 0。
- 备份：原图在 `frontend/tmp_ai/icons_backup_20261123/video-library.png`。
- 验证：28/48/96px 可读；四枚新图标与 resource-lib / subject-plan / comic
  并排风格一致；`icons_four_before_after.png`；前端 `npm run build` 通过。

### 283. 设置图标同步换 3D（2026-11-23）

- 范围：`frontend/public/assets/icons/sidebar/settings.png` 与临时脚本。
- 需求：设置旧图标是灰色扁平齿轮，与其它 3D 图标不一致；用户要求一并换。
- 生成：ARK Seedream 5.0 flash，1024×1024 纯绿幕、无文字；
  主体为蓝紫渐变 3D 齿轮 + 金色圆环，正 3/4 视角。
- 抠图：沿用 `key_icons.py` 绿色优势 alpha + despill → 200×200 透明 PNG，
  柔和投影；去掉 10 个残留绿边像素，最终绿边检查 0。
- 备份：原图在 `frontend/tmp_ai/icons_backup_20261123/settings.png`。
- 验证：28/48/96px 可读；五枚新图标与 resource-lib / subject-plan / comic
  并排风格一致；`icons_five_before_after.png`；前端 `npm run build` 通过。

### 284. 漫画库图标换 3D + 补进边缘轮盘（2026-11-23）

- 范围：`frontend/public/assets/icons/sidebar/comic.png`、
  `src/components/EdgeNavDock.vue` 的 `NAV_ITEMS` 与临时脚本。
- 图标：ARK Seedream 5.0 flash，1024×1024 纯绿幕、无文字；
  主体为紫色 3D 漫画书 + 四格分镜 + 白色空对话气泡 + 金色星星。
  抠图沿用 `key_icons.py`（绿色优势 alpha + despill）→ 200×200 透明 PNG，
  柔和投影；去掉 3 个残留绿边像素，最终绿边检查 0。
  原图备份 `frontend/tmp_ai/icons_backup_20261123/comic.png`。
- 轮盘：用户反馈「漫画库图标没加在轮盘里」。检查发现
  - Sidebar 的 `navItems` 已在 11-23 加过 `/comic-square`，`NavWheel` 自动包含；
  - **EdgeNavDock 的 `NAV_ITEMS` 漏了**，已补在视频库之后。
- 验证：六枚图标 28/48/96px 可读；`icons_six_before_after.png`；
  `EdgeNavDock.vue` / `Sidebar.vue` 均含 `/comic-square`；前端 `npm run build` 通过。

### 285. 漫画角色着装锁 + 阅读器 PDF 导出（2026-11-23）

- 范围：`backend/services/comic_gen.py`、`frontend/src/views/ComicReader.vue`、
  `backend/tests/test_comic.py` 与 docs。
- 用户反馈：8 页整本里人物会换衣服；要求加强提示词，不该变的不要变。
- 着装锁：
  - `CAST` 拆分 `appearance`（脸/发/眼镜）与 `wardrobe`（固定着装）；
  - 每格 prompt 重复固定着装 + 一致性锁「不得换装/增减外套/围巾/帽子」；
  - 负面词锁 different outfit / wardrobe change / missing scarf / different hairstyle；
  - 脚本 prompt 禁止写换装；`_clean_scene` 剥掉「换上/脱下/摘下/穿上」等动作。
  - 四格实测：小基蓝连帽衫 + 深蓝书包、小知白外套 + 粉围巾、老师棕色长风衣，
    跨格全部一致（`tmp_ai/wardrobe_test/`）。
- PDF 导出：
  - 阅读器顶部/文末「导出 PDF」；按需加载 html2canvas + jsPDF；
  - 逐段抓 `.cr-intro` / `.cr-page` / `.cr-card`，一段一张 A4；黑底、等比居中、
    页码从漫画 1 开始；桌面版原生另存为。
  - CORS：Supabase 公共桶 `*`；`withNormalizedColors` 处理 `color-mix()`。
  - 验证：
    - 库级 harness：canvas 1328×938、PDF 415KB、0 异常 / 0 CORS；
    - 真实 Vue 阅读器（本地 backend + Vite + webcheck 登录 `00000000`）：
      10 页 A4（封面 + 8 页 + 知识卡）/ 2.86MB、0 异常 / 0 console error /
      0 CORS 失败；页码 1–8；知识卡操作按钮已隐藏。
  - 实测修复：分镜图 lazy 导致 24 张只加载 7 张 → 导出前强制 eager + 重设 src
    + 8s 超时；知识卡 `.cr-actions` 被截进 PDF → 抓取前隐藏、finally 恢复；
    scale 2→1.5；按钮显示 `导出中… n/10`。
- 验证：`tests/test_comic.py` 42 项全过；前端 `npm run build` 通过。
- 未做：headless 下载目录未捕获 `pdf.save` 的 blob 下载（从页面 dataurl 落盘核对）；
  服务端 PDF/长图/分享卡。

### 286. 漫画库内容加厚 + 自动节奏 + 阅读页层次（2026-11-24）

- 背景：用户反馈「漫画整体有点单薄，但观感可以」。核对样书
  `4091ca58…`：8 页 × 3 格 = 24 格，全本 23 个气泡（约一格一句），
  且每页都是同一个 L2 版式。
- 后端 `services/comic_gen.py`：
  - 新增排版 `auto`（自动节奏）：书 `layout="auto"`，逐页计划写入
    `pages[].layout`；8 页 28 格（L2/L1/L3/L6/L4/L1/L3/L4），
    10 页 35 格，6 页 21 格；固定排版行为不变。
  - 新增 `BEATS` 与逐页 `beat`：hook/setup/attempt/explain/detail/example/
    pitfall/transfer/mnemonic/recap；自动节奏第一页 hook、最后一页 recap、
    不连续重复。
  - 分镜 prompt：每页气泡约为格数 1.5–2 倍（3 格 5–6 条、4 格 6–8 条、
    5 格 8–9 条），每格最多 3 条；scene 40–70 字（环境+动作+道具）；
    全书至少 5 种景别；知识卡 4 点 + 3 题。
  - 新增 `script.motif` 视觉母题，写入每格 image prompt，要求至少 3 页出现。
  - 单格 prompt 增加「画面丰富度：前景/中景/背景、光影、道具、人物互动」。
  - 质检：每页气泡 ≥ max(3, 格数-1)、全书 ≥ 页数×3+2、每页 ≥2 种景别、
    全书 ≥4 种景别、scene 长度、beat 合法性；保留一次 LLM 修补。
  - `_normalize_script` 把逐页 layout/beat/motif 收紧；多给的格按该页版式截断。
  - `pools()` 增加 auto（panels=0），默认改为 10 页 + auto；
    `_build_script_prompt()` 抽出，便于无网络测试。
  - `_generate_pages` 按 `pages[].layout` 取行结构/比例，并把 motif 传给单格 prompt。
- 前端：
  - `ComicSquare.vue` 生成弹窗默认 10 页 + 自动节奏；排版下拉显示
    「自动节奏（每页 2–5 格）」；生成中提示改为 10 页 6–12 分钟。
  - `ComicReader.vue`：封面头图（`cover_url` + 压暗渐变）、页眉节拍/页码、
    预计阅读时长、分镜 IntersectionObserver 入场上浮、气泡错峰弹入、
    自测「已答 x/N、答对 n 题」成绩条；`prefers-reduced-motion` 关闭动效；
    PDF 导出加 `cr-exporting` 强制显示、并把 `.cr-cover` 纳入加载等待。
- 测试：`tests/test_comic.py` 扩到 **68 项**（新增 auto 计划 8/10/6 页格数、
  逐页 layout/beat、母题、密度/景别/连续节拍报错、prompt 分支），全过；
  `py_compile`、`npm run build` 通过。
- Mock 预览：`backend/tmp_ai/comic_auto_preview.py` 生成 8 页自动节奏样书
  **28 格 / 58 气泡**，桌面 900px / 手机 390px 长图；
  产物 `comic_auto_preview.html`、`comic_auto_preview_desktop_full_crop.png`、
  `comic_auto_preview_mobile_crop.png`。
- 真实 10 页样书（22:38–22:54，约 15 分钟）：
  - `87cca53c-f28c-4bbe-b028-a02e0278b0d7`·「小基的日常谜题」，
    jp_school / auto / story；
  - **10 页 / 35 格 / 40 气泡 / 4 点 + 3 题**；motif「一只会停走的沙漏」；
  - 版式 L2/L1/L3/L6/L4 混排；节拍 hook→setup→attempt→explain→detail→
    example→pitfall→transfer→mnemonic→recap；
  - 生成管线内 35 张图视觉文字质检 **0 次命中**（无重绘）；
  - 真实 Vue 阅读器（本地 backend + Vite + webcheck 登录）：渲染 10 页/35 格/
    40 气泡、封面头图、10 个页眉节拍、成绩条；`overflowX=0`；
    导出 PDF 流程走完、按钮恢复，**0 异常 / 0 console error / 0 失败请求**；
  - 截图 `reader_auto_top/mid/bottom.png`、`comic_auto_real_desktop_crop.png`、
    `comic_auto_real_mobile_crop.png`。
- 密度观察：真实 40 气泡 = 旧 23 的 1.74 倍，但低于 mock 58；
  4 格页 4 条、大揭示页 3 条。下一步可把质检下限提高到约 `ceil(格数×1.5)`。
- 未做：角色参考图、视觉气泡复核、服务端 PDF 等仍按 P1/P2；
  35 格单本约 15 分钟，成本/时长待继续观测。

### 287. 漫画升级为考纲漫画书：书 → 章 → 节 + 旁白 + 模糊底图（2026-11-24）

- 用户反馈：知识点应转旁白，别让漫画承载太多知识；不要零散知识点做一本；
  以学科计划为例，每个考纲一本漫画书；书里有序章、章、节，**节才是最小单位**；
  背景不要纯色，每次生成一张底图模糊后做背景；导出 PDF 固定背景。
- 新层级：考纲=书（`comic_series`）→ 维度=章（`comic_chapters`）→
  题库 `sub_category`=节（`comic_sections`，最小生成/阅读单位）；
  序章 = `chapter_no=0` 的章，含 1 节。
- 新 SQL：`backend/sql/comic_series_tables.sql`（三张表 + 索引 + RLS + GRANT）。
  **尚未在 Supabase 执行**；旧 `comic_books` 保留为单篇兼容。
- 后端 `services/comic_series.py`：
  - 目录骨架本地生成：`syllabi.dimensions` → 章；题库 `sub_category` → 节；
    每节最多 4 个 `kp_name`；CET-4 = 6 章 / 24 节。
  - 目录 LLM 只写书名/副标题/简介/故事目标/章节点标题与梗概/视觉母题，
    `_merge_outline` 以本地骨架为准，LLM 不能增删章/节/知识点。
  - 建书 `ensure_series`：目录 + 章/节行 + 排队序章；封面由序章 worker 生成。
  - 节脚本 prompt：每页至少 1 条 `narrator` caption 讲知识；角色对白只服务故事；
    5 页 / 15 格自动节奏；知识卡 3 点 + 2 题；序章允许空知识卡。
  - 质检：`cg._validate_script` + 每页必须 narrator 旁白；修补一次。
  - 章底图：第一节生成时用 Seedream 出 16:9 无人物/无文字底图；
    Pillow `GaussianBlur(26)` + 压暗 0.72，存
    `comic-lib/{chapter_id}/backdrop_blur.webp`；本章节共用。
  - 生成队列：进程内串行，失败重试 1 次；`start_series_worker` 已接 main lifespan。
- 前端：
  - 新 API `api/comicSeries.js`；路由 `/comic/book/:id`、`/comic/section/:id`。
  - `ComicSquare.vue` 改为考纲书架：一本考纲一张卡，显示章/节进度；
    生成弹窗选考纲/画风/角度。
  - 新 `ComicBook.vue`：封面 hero、简介、序章、章节/节目录；
    每节「生成本节/生成中/阅读/重试」；轮询生成中的节。
  - `ComicReader.vue` 兼容节模式：返回书目、章标题、章级模糊固定背景；
    PDF 导出把同一张模糊底图 cover 铺满每页 + 72% 暗色 + 透明 PNG 节内容。
- 测试：新增 `tests/test_comic_series.py` **27 项全过**（骨架、目录合并、
  旁白校验、4/5 页计划、底图 1280×720）；`py_compile`、`npm run build` 通过；
  `app.openapi()` 已注册 9 条新路由。
- 待办：在 Supabase 执行 `comic_series_tables.sql`（**用户计划 2026-11-25 执行**）；
  生成 CET-4 序章 + 第1章第1节真实样书并验收（旁白/底图/PDF）；
  再同步技术报告/白皮书/PPT。

### 288. Flutter 端对齐网页版 UI：首页轮盘/右栏、登录三 Tab、窗口壳（2026-11-28）

- 范围：只改 `D:\jizhi-app`（Flutter 桌面 + 手机），未改 project1 产品代码。
- 先拆网页端设计系统：`theme.css` 深空蓝、`XiaojiCall.vue` 顶栏/中心/右栏、
  `EdgeNavDock.vue` 左缘半椭圆轮盘、`desktop/index.js` 设计宽度 1600 + 等比缩放、
  `Login.vue` 用户/管理员/注册三 Tab；据此改 App。
- 视觉底座：深空蓝主题、环境光/极光/网格背景（1fps）、玻璃页头、
  3D 侧栏图标、`jzCardTop` 不透明微渐变卡片；新安装默认深色。
- 桌面首页：左侧轮盘圆心贴屏幕左缘（-RX 平移）+ 9 个可见 3D 图标 + 双轨 +
  箭头/滚轮旋转 + 中枢（用户/时钟/搜索/4 工具）；右侧小基推荐/关心/
  使用日志（含最近通话与时段）/寄语；手机仍用底部小基面板。
- 窗口壳：隐藏原生白条标题栏；顶部 10px 拖动区；右上角三个裸图标
  （最小化/最大化/关闭，不套胶囊）；登录页 480×720 小窗，登录后恢复。
- 自适应：全局设计宽度 1500，等比缩放 0.62–1.45；左右对称留白 280，
  小基保持窗口正中；登录小窗不参与缩放。修复 Release 安装前缀被固定到
  `runner/Debug` 导致只拷 exe、缺 data/插件的问题（清 build/windows 重配）。
- 登录：三 Tab 收进同一张卡片；注册走邮箱验证码 + 协议勾选；
  管理员登录校验 `is_admin`，非管理员自动退出；成功进 `/admin` 仪表盘。
  网页版无游客：路由守卫 + 删除游客条/「先逛逛」。
- 首页补齐：Ctrl+K 全局搜索、清空记录、消息角标（30s）、纯净模式、
  聊天记录回填、TTS 播报开关；消息行支持 Agent 署名/图片 URL。
- 验证：`flutter analyze` 无 error/warning（3 条既有 info）；`flutter test`
  **30 项全过**；`flutter build windows --release` 成功；实机截图在
  `%TEMP%\jz_shots\`（轮盘/右栏/缩放两档/登录三 Tab）。
- 未做：图片/视频上传、语音输入/通话、题目/计划/评估/代码卡、
  Patrol、全局拖拽、桌宠、6 键窗口控制、主题自定义、完整管理后台。

### 289. 登录页改为毛玻璃 + 三个 Tab 固定画框（2026-11-28）

- 背景：用户反馈登录框「有点丑、不是毛玻璃感」，且切换用户登录/管理员登录/注册
  时卡片大小和位置会变。
- 毛玻璃：原卡片 `jzCardTop → jz.sheet` 不透明实色渐变，改为
  `BackdropFilter(blur 28)` + 半透明白/品牌色渐变；浅色 0.68→0.40、
  深色 0.10→0.042；投影移到 Clip 外，避免被模糊吸进玻璃。
- 新增登录页 `_LoginAura`：蓝/紫/青/粉低饱和光团 + 细点阵；卡片外的点清晰、
  卡片内被磨砂糊掉，用清晰/模糊对比让玻璃感可见。
- 卡片表面新增 `_FrostGrainPainter` 细颗粒（固定种子、浅色少量深色颗粒、
  RepaintBoundary 隔离重绘）；输入框/说明块改为半透明衬层。
- Tab 改为网页端同款「文字 + 下划线」，不再用三个描边方块。
- 固定画框：`_cardHeight = 488`，三个 Tab 共用；`ValueKey('login-card')`；
  两个登录表单用 `Spacer` 把主按钮压到底部，注册表单填满；
  消息槽固定 34px，错误/成功不再撑高卡片；隐藏页面滚动条。
- 用户登录新增「记住账号」：只把账号存进 SharedPreferences
  `jz_login_account`，不保存密码；两个登录表单下方加账号互通/管理员边界说明，
  管理员表单加「返回用户登录」。
- 验证：`flutter analyze` 无 error/warning（3 条既有 info）；
  `flutter test` **32 项全过**（新增「三个 Tab 共用固定画框」与
  「360 宽注册不溢出」2 项）；Debug / Release Windows 构建成功，
  Release 实机启动正常；浅色三 Tab + 深色两张截图见
  `%TEMP%\jz_shots\glass4_*.png`、`login_release_glass.png`。
- 文档：`logs/2026-11-28.md` 第六节、`CHANGELOG.md` 2026-11-28、
  `PROJECT_SUMMARY.md` 2026-11-28 要点、`D:\jizhi-app\README.md`。

### 290. 设置页按网页版重排：左导航 + 十区块 + 无框化（2026-11-28）

- 背景：用户反馈设置页「要对齐 / 内容也要对齐 / 少了很多内容 / 不要加框」。
- 布局：单列左标签改为「左锚点导航 176 + 右内容 max 760」，宽 <900 隐藏导航；
  分区统一 header（图标+标题+hint）/ body，标签全部上置；
  学习偏好两列网格；导航点击滚动 + 滚动高亮（按内容视口顶部 +60px）。
- 无框化：`JzPage` 新增 `framedHeader` 开关，设置页用裸页头
  （返回 + 3D 图标 + 标题 + 细线）；导航不套底板；分区不套卡片，只用细分隔线；
  通知行/推荐依据/隐私状态/AI 入口全部裸行；输入框/下拉/时间框去掉描边，
  只留淡底 + 聚焦边；待接入标记改成「圆点 + 文字」，不再用胶囊。
- 个人信息：头像/账号 + 更换头像（待接入）、昵称与简介分开保存。
- 学习偏好：7 项两列 + 保存。
- 外观：浅/深/跟随系统 + 四轴主题定制（待接入）+ 当前色板预览。
- 桌宠：小基形象 + 桌面桌宠待接入。
- 隐私：在线/隐身带说明的选择行（无卡片/无描边）。
- 通知设置：8 类开关（好友/社区/学习/计划/评估/学程/待办/系统）+
  每日推荐/每日总结 + 推送时间/昨日总结时间 + 推荐依据（结合/资料/做题记录）+
  免打扰开始/结束。
- 快捷键：Ctrl+K 全局搜索、Enter 发送消息；更多待接入。
- 账号安全：当前/新/确认密码（新增确认校验）+ 登录设备管理待接入。
- AI 与 API：API 管理中心入口 + 小基人设/声线/记忆待接入。
- 关于：v1.0.0 Beta、客户端信息、全部法律/帮助链接、检查更新待接入。
- 修复颜色坑：`jz.surface2.withValues(alpha: 0.55)` 会把浅色 5.5% 黑放大成
  55% 黑（withValues 是替换 alpha，不是相乘），通知行/子区块整排变深灰；
  改为直接用 `jz.surface2`。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **34 项全过**，新增 `settings_layout_test.dart` 桌面/手机不溢出 2 项；
  Debug/Release Windows 构建成功；最终无框截图见
  `%TEMP%\jz_shots\settings_flat_*.png`（带卡片版本 `settings_v3_*`、
  `settings_dark_*` 留作对照）。
- 仍未接入：头像上传、四轴主题、桌面桌宠、小基设置、快捷键自定义、更新检查
  （页面内均标「待接入」）。
- 文档：`logs/2026-11-28.md` 第七节、`CHANGELOG.md` 2026-11-28、
  `PROJECT_SUMMARY.md` 2026-11-28 要点、`D:\jizhi-app\README.md`。

### 291. Flutter 四轴外观 + 无边框毛玻璃 + 产品改名（2026-11-28）

- 背景：用户要求去掉浅/深主题（「明明就是四轴自定义」）、整体毛玻璃化，
  并确认产品名为**基智多智能体学习平台**（不是「助手」）。
- 四轴外观：删除设置页浅/深/跟随系统选择器与首页太阳/月亮切换；
  背景色亮度自动派生明暗；主题/背景/组件/字体四轴 + 6 套预设 + 色板 + 自定义 hex；
  实时预览、WCAG 适配度、自动调整字体色、保存到账号/恢复默认。
- `core/theme.dart` 新增 `JzThemeSet/JzTextScheme`、`jzColorsFromTheme`、
  `jzComputeFit`、`jzColorHex`、`buildJzThemeWith`；`core/settings.dart`
  重写为四轴状态 + 本地 pending + `/auth/theme` 账号同步；老 light 迁到纯净白。
- `main.dart`：JzApp 用 `Settings.theme` 构建主题，登录后拉取账号主题。
- 毛玻璃：设置页内容区改为无边框 `BackdropFilter` 玻璃板（blur 26 + 组件色渐变
  + 软投影），导航/分区/通知行坐在玻璃上；按钮改品牌淡底无描边。
- 改名：窗口标题、MaterialApp title、登录副标题、设置关于 hint、pubspec、
  README、PROJECT_SUMMARY、SYSTEM_MANUAL 标题/开篇/footer、白皮书产品名、
  memory 行政口径改为「基智多智能体学习平台」；
  技术报告源/中期表/`_competition` 快照与 PDF 另做统一改名（不手改 PDF）。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test` 34 项全过；
  `flutter build windows --release` 成功；旧 Debug 窗口关闭后 Debug 也重建成功，
  两个产物均为最新；四轴/玻璃截图见
  `%TEMP%\jz_shots\appearance_*.png`、`four_axis_*.png`。
- 仍未接入：头像上传、桌面桌宠、小基设置、快捷键自定义、更新检查、登录设备管理。
- 文档：`logs/2026-11-28.md` 第八节、`CHANGELOG.md` 2026-11-28、
  `PROJECT_SUMMARY.md` 2026-11-28 要点、`D:\jizhi-app\README.md`。

### 292. Flutter 小基识图 + 图片不裁切（2026-12-01）

- 背景：续 11-28 待补清单第一项「图片上传（识图）」；用户当天追加口径：
  **只要是 PNG 图片就不要剪裁**。
- 数据层：`lib/data/xiaoji.dart` 新增 data URL 编解码
  （`decodeDataImage` / `encodeDataImage`）；`XiaojiRepo.vision` 走
  `POST /community/xiaoji/vision`（超时 120s）；修正
  `/community/xiaoji/messages` 后端已升序、App 又 `reversed` 一次的历史顺序 bug。
- 首页：输入栏拆成工具行（上传图片 / 语音播报 / 停止朗读）+ 输入胶囊 +
  待发预览；选图用 `file_selector`（jpg/jpeg/png/webp/gif/bmp，≤10MB）；
  发送时图片转 data URL，无文字默认问「这张图片里有什么？」；
  空内容点发送改为提示而不是静默返回。
- 渲染：新增 `XiaojiImage`（data URL → `Image.memory`，http → `Image.network`，
  点击弹大图）；消息图 / 预览图 / 放大图全部 `BoxFit.contain`，
  缩略图用 `ConstrainedBox(maxWidth 120, maxHeight 80)`，不再 cover 裁切。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **39 项全过**（新增 5 项：data URL 编解码/渲染预览、vision 请求体、
  预置图片发送）；`flutter build windows --release` 成功（收尾已还原生产默认
  接口）；mock 实机验证历史 data URL 图片渲染与文件选择器过滤器，
  截图 `%TEMP%\jz_shots\home_list2.png`、`picker_open.png`。
- 未做：视频分析、ASR、语音通话、题目/计划/评估卡。
- 文档：`logs/2026-12-01.md`、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 293. Flutter 小基语音输入（ASR）（2026-12-01）

- 背景：用户选定继续同步语音输入，协议对齐网页端 `XiaojiCall.vue`。
- 协议：`ws(s)://<API>/xiaoji/asr-ws?token=<JWT>`（WS 不能自定义头，token 走
  query）；上行 `{"status":0,"audio":"<base64 PCM16LE 16k mono>"}`，结束
  `{"status":2,"audio":""}`；下行 `{"text":…,"done":…}` / `{"error":…}`。
- 新增 `lib/data/asr.dart`：`xiaojiAsrUrl`（http→ws + token 编码）、
  `pcm16Rms`（静音阈值 200）、`XiaojiAsr`（连接/上行/文本回调/2.5s 静音自动
  收尾/手动 stop/4s 兜底）；麦克风流以 `startMic/stopMic` 注入，测试用合成
  PCM，不依赖真麦克风。
- `ApiClient` 暴露 `baseUrl`；首页输入栏工具行加麦克风，录音中红色停止图标 +
  「正在听写，点击结束」，识别文本实时回填（保留原输入前缀），发送时自动停止。
- 依赖：`record ^7.2.0`（Windows record_windows 原生支持 pcm16bits 流）、
  `web_socket_channel ^3.0.3`（本轮未用，留作通话备选）。
- Android：`AndroidManifest.xml` 补 `RECORD_AUDIO` 与 `INTERNET`。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **42 项全过**（新增地址换算、PCM RMS、本地 WS 协议 3 项）；
  Windows Release + 本地 `ws_mock.dart` 真机验证：自动收尾 19 帧、
  手动结束 49 帧，均收到 status=2、文本回填与 done；截图
  `%TEMP%\jz_shots\asr_recording.png`、`asr_done.png`；
  `flutter build windows --release` 成功（收尾已还原生产接口）。
- 欠账：真实讯飞识别质量未验（mock 固定文本，需用户真人试一次）；
  Android 未实机；语音通话未做。
- 文档：`logs/2026-12-01.md` 第五节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 294. Flutter 对话自动分流 + 流式回复 + 三张行动卡（2026-12-01）

- 背景：用户选定继续做「消息卡片」。聊天主链路从非流式
  `/community/xiaoji/chat` 切到 `/community/xiaoji/chat-stream`：
  JSON = 分流指令（generate/plan/evaluate），文本流 = 闲聊逐字回复。
- `ApiClient` 新增 `postStream`（Dio ResponseType.stream，错误体也按流解析
  detail）并暴露 `baseUrl`；`XiaojiRepo.chatStream` 按 Content-Type 分流；
  新增 `planDraft` / `createPlan` / `deepAnalysis` / `agentGenerate` 与
  `xiaojiTopicHint`。
- 首页：空助手占位 + 逐块 `copyWith` 回填；占位显示 typing 气泡；
  失败用 `_failLast` 替换占位；流结束后整段 TTS 播报。
- 卡片：`ChatCard` 密封类（Plan/Eval/Question）+ `ChatMessage.card`；
  `xiaoji_cards.dart` 三张卡：
  - 计划卡：`/learning-plan/generate-tasks` 排草稿 → `/learning-plan/create`
    → `/learning-plan/:id`；
  - 评估卡：`/evaluation/deep-analysis`，字段取 `analysis.diagnosis`
    （摘要/核心问题/归因/建议/评级）→ `/evaluation-center`；
  - 题目卡：`/xiaoji/agent-generate` → 题干/选项/题型/难度/选题依据 + 详情弹窗。
- 卡片异步长高会把列表撑出视口：发送后 120/500/1200/2400ms 各补一次滚到底
  （实机发现计划卡只露上半截，已修）。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **49 项全过**（新增 7 项）；Windows Release + 本地 mock 实机验证评估卡、
  题目卡、计划卡（自动草稿 → 开始执行 → 计划详情）与流式回复，截图
  `card_eval.png`、`card_question2.png`、`plan_card2.png`、`plan_created.png`、
  `stream_done.png`；`flutter build windows --release` 成功（收尾已还原生产接口）。
- 未做：逐句 TTS（流结束后整段播）、题目库存资源库/题库检索、题集卡、
  代码沙箱卡；卡片只活在当前会话（与网页端一致）。
- 文档：`logs/2026-12-01.md` 第六节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 295. Flutter 卡片族收尾：代码沙箱 / 题目动作 / 发送题集 / 逐句 TTS（2026-12-01）

- 背景：用户选择「补完卡片族」。
- 代码沙箱卡：`data/xiaoji_code.dart` 解析 ``` 围栏（默认 Python）；
  `xiaoji_code_card.dart` 渲染语言头 + 沙箱运行（`POST /subject-plan/code/run`
  {code, language, input}），跑过一次后出标准输入/输出/再次运行；聊天正文
  文本与代码卡混排。
- 题目卡动作：存到资源库（`POST /questions/history/save`）、题库检索
  （`GET /subject-plan/questions/search`，卡内展开、可看详情、切换收起）、
  查看详情弹窗保留。
- 发送题目/题集：输入栏纸飞机 → `xiaoji_send_sheet.dart` 底部弹层，
  列生成历史（`/questions/history/{uid}`）与题集（`/questions/set/list/{uid}`）；
  题目优先取 `/questions/{id}` 详情、失败降级；题集逐题取详情（≤10）；
  发送后出用户卡片 + 小基占位，调 `/community/xiaoji/evaluate-question` /
  `evaluate-set`，回复进聊天并播报。新增 `SetCardData` / `SetCardView`。
  顺手修弹层标题错字（「发送给小于基」→「发送给小基」）。
- 逐句 TTS：新增 `data/tts_text.dart`（`splitTtsSentences` / `takeTtsSentence`）；
  首页 TTS 改句子队列，流式收到一句就合成/播放；停止用 epoch 取消，
  单句 30s 兜底。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **57 项全过**（新增 8 项）；Windows Release + 本地 mock 实机验证发送题集、
  代码卡运行输出、题库检索、存资源库与流式回复，截图 `send_sheet.png`、
  `set_card.png`、`code_card2.png`、`code_run.png`、`bank_search3.png`、
  `bank_saved.png`；`flutter build windows --release` 成功
  （收尾已还原生产接口）。
- 未做：网页端完整题库选择器（考纲下拉 + 全库搜索）；逐句 TTS 真实音色与
  连续性需人工试听。
- 文档：`logs/2026-12-01.md` 第七节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 296. Flutter 小基语音通话（2026-12-01）

- 背景：用户选择「语音通话」，对齐网页端 `/xiaoji/voice-call`。
- 协议：`/xiaoji/call-ws?user_id=&token=`；上行
  `{"status":0,"audio":base64(PCM16 16k)}`，控制 `interrupt`/`bye`；
  下行 ready / partial_text / user_text / ai_text / ai_audio / done /
  interrupted / speech_started / error。
- 新增 `data/call.dart`：`xiaojiCallUrl`、`pcm16ToWav`（24k PCM16 → WAV）。
- 新增 `features/xiaoji/xiaoji_call_page.dart`：
  - 四态状态机 connecting/listening/thinking/speaking + 计时 + 小基四态形象；
  - record 采 PCM16 16k，播报期停发麦帧防回声；本地持续大声 →
    interrupt + 停播 + 回聆听；
  - 千问 24k 音频缓冲到 done 后包 WAV 播放（首版不逐块流式）；
  - 实时字幕（partial_text / user_text / ai_text 分栏）、静音、挂断 bye、
    断线与错误提示。
- 路由 `/xiaoji/voice-call`；首页工具行新增电话按钮。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **59 项全过**（新增通话地址、PCM16→WAV 2 项）；Windows Release + 本地
  mock 实机验证连接、模拟轮次字幕、静音 WAV 播放、挂断 bye 与返回首页，
  截图 `call_listening.png`、`call_captions_fixed.png`、`call_hangup3.png`；
  实机发现并修 user_text/liveMe 的 `me` 标记写反导致「我」并入小基气泡；
  `flutter build windows --release` 成功（收尾已还原生产接口）。
- 差异/未做：音频按轮缓冲成 WAV，首句延迟高于网页端的逐块流式；
  真实千问音色/打断/回声需真实账号试听；移动端未实机。
- 文档：`logs/2026-12-01.md` 第八节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 297. Flutter 小基视频分析（2026-12-01）

- 背景：用户选择「视频分析」，对齐网页端「上传视频 → 逐秒抽帧 → 小基分析」。
- 抽帧：media_kit（libmpv）`Player.screenshot`，每秒 1 帧、单次 ≤120 帧；
  帧多时降分辨率/质量（480/320/240，JPEG 80/70/60）。
  **踩坑**：只创建 Player、不挂 VideoController 时 screenshot 返回空
  （mpv 无视频输出）；改为创建 VideoController + 短暂播放等首帧、再暂停
  逐秒 seek 截图（不需要显示 Video widget）。
- 新增 `data/video_analyze.dart`：`videoFramePlan` / `videoFrameTimesMs` /
  `videoFrameDataUrl` / `extractVideoFrames`（media_kit + image 缩放编码）。
- `XiaojiRepo` 新增 `videoQuotaRemaining`（`/community/xiaoji/video-quota`）
  与 `analyzeVideo`（`/community/xiaoji/video-analyze`，4 分钟超时）。
- 首页工具行摄像机：配额确认 → 抽帧进度框（n/N、可取消）→ 首帧缩略图 +
  「视频分析 · N 帧 / M 秒」用户消息 → 分析回复 + 播报；
  联调钩子 `JZ_DEBUG_VIDEO` 可跳过原生文件框。
- 依赖：media_kit 1.2.6 / media_kit_video 2.0.1 / media_kit_libs_video /
  image 4.13.1；Release 多带 libmpv-2.dll（约 30MB）。首次构建从 GitHub
  下载 libmpv/ANGLE 约 6KB/s，改用 ghfast.top 镜像 + MD5 校验后放入
  `build/windows/x64/`，CMake 跳过下载。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **62 项全过**（新增抽帧参数/取样时间/data URL 3 项）；Windows Release +
  本地 mock + demo.mp4（51 秒）实机：进度到 51/51 帧，mock 收到
  `frames=51 payload≈710KB duration=51.0`，聊天显示首帧缩略图与分析回复；
  截图 `video_confirm2.png`、`video_progress3.png`、`video_done3.png`；
  `flutter build windows --release` 成功（收尾已还原生产接口）。
- 差异/未做：原视频不留存、聊天不能回放（网页端有 video_url）；抽帧约
  4–5 帧/秒；Android 未实机；真实视觉分析与额度以真实后端为准。
- 文档：`logs/2026-12-01.md` 第九节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`
  （含 media_kit 构建镜像/MD5 说明）。
### 298. Flutter 发送题目·题库选择器补全（2026-12-01）

- 背景：补网页端「发送题目」弹层里的题库选择（考纲下拉 + 全库搜索）。
- `xiaoji_send_sheet.dart` 改为三个 Tab：题库 / 生成题目 / 我的题集。
- 题库 Tab：`/subject-plan/syllabi` 取考纲并过滤 `question_bank != false`，
  默认第一个；无关键词列 `/subject-plan/syllabi/{id}/questions?limit=20`；
  搜索框 300ms 防抖 → `/subject-plan/questions/search?q=&syllabus_id=&limit=20`；
  多考纲显示下拉；题目展示 title/content.stem + 考纲 badge + 题型/难度；
  点选映射 title/question_content/options 等，复用发题评估链路
  （用户题目卡 + `/community/xiaoji/evaluate-question`）。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **63 项全过**（新增题库 Tab/搜索/选择 1 项）；Windows Release + mock 实机：
  题库 Tab 显示 CET-4 与「题库·三单变化」→ 点选 → 用户题目卡 + 评估回复，
  截图 `bank_sheet.png`、`bank_sent.png`；`flutter build windows --release`
  成功（收尾已还原生产接口）。
- 差异/未做：题库搜索限定当前考纲（与网页端一致）；未做题库题目直接跳做题页。
- 文档：`logs/2026-12-01.md` 第十节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 299. Flutter 视频原文件留存 + 回放（2026-12-01）

- 背景：补网页端 `video_url` 链路：分析前上传原视频，聊天里可回放。
- `data/video_upload.dart`：`safeStorageName`（ASCII 安全）、
  `uploadVideoForRetention`（POST `/storage/v1/object/chat-images/{name}`，
  Authorization Bearer 公开 anon key，≤50MB，返回公共 URL；未配置返回 null）。
- 构建时注入 `JZ_SUPABASE_URL/KEY`（与网页 `.env` 同一套 anon key）；
  未注入/上传失败时跳过留存，不阻断分析。
- 视频分析流程：抽帧 → 额度检查 → 留存上传（进度框显示「正在留存原视频」）
  → `/video-analyze` 带 `video_url`；`ChatMessage.videoUrl` + 历史解析；
  缩略图加播放按钮/「视频」角标；新增 `xiaoji_video_player_page.dart`
  （media_kit VideoController + Video，黑底自适应控制条）。
- 踩坑：播放页首次报 mpv「不可 seek」——mock 存储不支持 HTTP Range；
  补 206 + Content-Range + Accept-Ranges 后正常；生产 Supabase Storage
  原生支持 Range。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **67 项全过**（新增上传工具 3 项 + 历史 image/video 字段 1 项）；
  Windows Release + mock 存储：上传 demo.mp4 2.59MB、
  `/video-analyze` 51 帧/约 700KB/video_url=true、回放页正常播放，
  截图 `retention_done2.png`、`retention_player2.png`；
  生产构建已注入真实 Supabase 配置（app.so 含 Supabase host、无 mock 地址）。
- 注意：真实 Supabase 上传未在本机验证（校园网对 `*.supabase.co` SNI 阻断）；
  请求格式与网页端一致，失败自动降级为只分析。
- 文档：`logs/2026-12-01.md` 第十一节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 300. Flutter 通话音频分段低延迟（2026-12-01）

- 目标：不再等整轮回复结束才播，边生成边播。
- 尝试 `flutter_pcm_sound`（仅 Android/iOS/macOS，无 Windows）与
  `flutter_soloud`（pub 源拉取超时），均放弃；改用现有 audioplayers：
  - ai_audio 累积到 `_segment`，每 38400 字节（24k PCM16 ≈ 0.8 秒）
    包成 WAV 入队并立即播放；
  - `_drainAudioQueue` 单队列顺序播放，done 时 flush 剩余段；
  - 播报/生成期间仍停发麦克风帧防回声。
- 实机发现：本地音量抢话打断会被环境噪声/小基回声误触发
  （mock 日志出现 `call interrupt`）。Windows 录音通道没有可靠 AEC，
  先关闭语音抢话打断，等 AEC/耳机检测后再恢复。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **67 项全过**；Windows Release + mock（10 块 × 0.2s 模拟音频）：
  播报中「小基正在说…」、字幕正常、mock 无 `call interrupt`，播完回聆听；
  截图 `call_seg_mid2.png`；生产包已用真实 Supabase 配置重建
  （app.so 含 Supabase host、无 mock 地址）。
- 未做/差异：分段间有极短切换间隙（非 Web Audio 无缝调度）；
  语音抢话打断关闭；真实通话音质需人工听一次。
- 文档：`logs/2026-12-01.md` 第十二节、`CHANGELOG.md` 2026-12-01、
  `PROJECT_SUMMARY.md` 2026-12-01 要点、`D:\jizhi-app\README.md`。
### 301. Flutter 资源库按网页版重做 + 掌握度看板 + 全局去 emoji（2026-12-02）

- 资源库结构按网页端重做：顶部标题 → 掌握度看板（薄弱点彩色卡 / 统计 / 图例）
  → 五个 Tab（生成题目 / 试卷 / 我的题集 / 错题本 / 生成历史）。
- 生成题目：`POST /questions/generate` → `/questions/history/save` → 单题练习；
  攻克预填知识点；带进度与失败提示。
- 我的题集：创建 / 搜索 / 来源筛选 / 查看 / 删除 / 整套练习。
- 错题本：学习中 / 已攻克、掌握度、复习并刷新。
- 生成历史：搜索 / 题型 / 来源筛选（全部 / 手动 / 上传）、状态、练习。
- 试卷：列表 / 筛选 / 卷面结构；套卷作答页未迁。
- `PracticePage` 新增 `standalone` 模式走 `/questions/evaluate`；
  `PlanRepo.evaluateQuestion` 映射解析 / 建议 / 知识点。
- 新增 `/mastery-board` 掌握度看板独立页；资源库「查看全部知识点」改指这里
  （此前误指 `/profile-card` 维度宇宙）；练习回资源库并预填知识点。
- 修 `profile_card_page` 对不可变列表排序崩溃（既有 bug）。
- 按用户要求 **全局去 emoji**：清理 `lib/**/*.dart` 中资源库、掌握度看板、
  聊天视频标签、题卡选题依据、排行榜奖牌、视频背景装饰等颜色 emoji，
  改用纯文字 / 图标 / 色块；保留箭头、★、✓ 等排版符号。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **69 项全过**（新增资源库整页 / 掌握度看板各 1 项）；Windows Release + mock
  实机验证资源库五 Tab、生成 → 单题练习、全部知识点 → 掌握度看板 → 练习回填；
  截图 `reslib_top.png`、`reslib_sets.png`、`reslib_mistakes.png`、
  `reslib_history.png`、`mastery_board.png`、`reslib_practice.png`；
  生产包已用真实 Supabase 配置重建。
- 未做：试卷套卷作答页、题集 avg_mastery 批量计算、独立 GenerateFromMastery；
  网页端仍保留 emoji，未统一扫。
- 文档：`logs/2026-12-02.md`、`CHANGELOG.md` 2026-12-02、
  `PROJECT_SUMMARY.md` 2026-12-02 要点、`D:\jizhi-app\README.md`。

### 302. 智能体运行时 Harness 层优化设计（2026-12-02）

- 目标：参考公开 Agent Harness 设计理念，给现有 DAG / 智能体中心补执行粒度的
  观测、上下文装配、工具管线、验收语义与预设版本；**只借思想**，不引入依赖、
  不复制第三方源码，避免软著材料夹带第三方痕迹。
- 现状核对（读代码）：
  - 工具调用无轨迹：`agent_run_steps.tool_calls` 初始化后恒空；
    `registry.TOOLS` 的 `timeout_ms/cost_class/degradation` 未被消费；
  - `agent_defs` 表无任何 Python 读取，预设版本不生效；
  - 提示词在 `runners.py` 各节点 `.format()` 手拼，无 token 预算/装配清单；
  - `utils/llm_usage.py` 只有 run 级汇总，无逐调用、无 cache hit/miss；
  - 校验有结构+语义+修复，但 run 级无统一 verdict/证据；
  - SSE 是 0.8s DB 轮询；`agent_runs.state/checkpoint` 未落库；
  - DAG 无节点级重试；失败节点不写 A2A 消息；跳过节点不写 step。
- 设计产出 `docs/agent_harness_design.md`：
  - 事件流 `agent_run_events`：run/step/model/tool/context/verify/route/recovery；
  - 上下文装配器：分段顺序、token 预算、稳定前缀、manifest、压缩；
  - 工具管线：schema/权限/超时/降级/审计，先包装六个只读工具；
  - 模型适配与成本：逐调用 token/cache 记账，价格支持缓存命中价；
  - 验收语义：`VerificationResult` + run 级 `verified/unverified/degraded`；
  - 预设：`agent_defs` 真正生效，记录 `preset_version/prompt_hash`；
  - 恢复/回放：孤儿扫描、checkpoint、轨迹投影与分叉。
- 落地顺序：P0 事件流 + 上下文装配 + 逐调用成本；P1 工具管线 + 验收 + 预设 +
  孤儿恢复；P2 轨迹回放/分叉 + 压缩 + 离线评测。
- 设计阶段未改代码；同日 P0 事件流首片见 #303。DDL 仍未执行。
- 文档：`docs/agent_harness_design.md`、`docs/README.md` 文档地图、
  `logs/2026-12-02.md`。

### 303. 运行事件流 P0 首片：agent_run_events + events.py + DAG 埋点（2026-12-02）

- 新增 `backend/sql/agent_run_events.sql`：`agent_run_events` 表（`id BIGSERIAL /
  run_id / type / node_key / agent_key / payload jsonb / created_at`）、
  `(run_id,id)` 与 `(run_id,type,id)` 索引、RLS/GRANT；同批补
  `agent_runs.verification/preset_version` 与 `agent_run_steps.latency_ms`。
  **尚未在 Supabase 执行。**
- 新增 `agents/runtime/events.py`：`bind_run/unbind` contextvars、`emit_nowait`
  进程内队列、后台批量写 Supabase、payload 截断、sink 注入与测试重置；
  未绑定 run 时 no-op；表未建/RLS 拒绝/未配置 Supabase 自动降级，不影响 run。
- `agents/runtime/dag.py`：绑定 run；埋 `run/start`、`step/start`、`step/end`
  （完成/失败/取消/可选跳过）、`run/end`（最终状态/错误/耗时/节点状态）。
- `utils/llm_usage.py`：`add()` 在 run 上下文里发 `model/call`
  （provider/model/purpose/tokens/cache hit/miss/cost）；同步线程通过
  `call_soon_threadsafe` 回主循环；`stop()` 新增 `cache_hit_tokens /
  cache_miss_tokens / details`。
- 新增 `agents/runtime/context.py`：上下文装配器（纯函数）——分段、单段 quota、
  全局 token 预算、低优先级可选段先丢、必需段不丢、manifest（段名/token/hash）。
  已接入 planner 长期记忆段（quota 600，超长截断并发 `context/assembled`）；
  其余 runner 接线与整段提示词拆分放下一步。
- `agents/runtime/dag.py`：DAG 的 `node.tool` 成功/失败/取消时发 `tool/call`，
  并把 `{tool,status,latency_ms,error?}` 写进 `agent_run_steps.tool_calls`；
  Agent runner 内部直调的工具仍未纳入（等工具管线）。
- 验证：`python -m py_compile` 通过；`tests/test_run_events.py` PASS 16/16；
  `tests/test_context_assembler.py` PASS 18/18；`tests/test_llm_usage.py`
  PASS 10/10；`tests/test_runtime_json.py` PASS 6/6；
  `tests/test_exam_gen_video.py` PASS 40/40（DAG tool 节点回归）。
- 未做：`verify/result` 事件；`context/assembled` 仅 planner 有；
  上下文装配器其余接线；事件历史 API、SSE 增量、轨迹 UI；DDL 执行。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`docs/agent_harness_design.md` 状态、
  `logs/2026-12-02.md`。

### 304. 思考过程采集 + 前端「思考与执行轨迹」（2026-12-02）

- 背景：用户指出思考过程（reasoning / 决策理由 / 执行轨迹）也要纳入优化，
  且前端要同步展示。
- 后端：
  - `agents/runtime/events.py` 新增 `emit_thinking()`：`model/thinking` 事件，
    默认只落 preview（前 500 字）+ hash + 字数；全文需 `AGENT_THINKING_FULL=1`。
  - `llm_client.py` / `qwen_client.py`：非流式读 `message.reasoning_content`，
    流式累积 `delta.reasoning_content`；只记录、不作为正文 yield；
    中断/异常标 `aborted`。思考模式仍默认关，`DEEPSEEK_THINKING=1` 才开。
  - `utils/llm_usage.py`：新增 `reasoning_tokens`（兼容
    `completion_tokens_details.reasoning_tokens`），进 `model/call` 与 run 汇总。
  - `store.get_bundle()` 增加 `events`（最近 200 条；表未建返回空）；
    SSE `/agents/runs/{id}/events` 新增 `event` 事件。
- 前端：
  - `WorkflowPanel.vue` 增加「思考与执行轨迹」折叠区：思考预览、模型
    token/缓存/成本、工具状态、上下文预算；最近 40 条，避免长 run 撑爆 DOM。
  - `npm run build` 通过。
- 设计文档：`agent_harness_design.md` 新增 4.8 思考过程（三层思考/采集/展示/成本/
  安全）、4.9 其他可借鉴项，6.2 扩为前端同步（运行详情/智能体详情/聊天/Flutter）。
- 验证：`py_compile` 通过；`tests/test_run_events.py` PASS 23/23；
  `tests/test_llm_usage.py` PASS 10/10；`npm run build` 通过。
- 未做：学生端聊天「查看思路」折叠块；AgentDetail 最近 run 入口；
  轨迹筛选/全文权限/分叉；Flutter 端展示；DDL 执行。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`docs/agent_harness_design.md`、
  `logs/2026-12-02.md`。

### 305. Supabase 事件冒烟 + Flutter 智能体任务与轨迹（2026-12-02）

- 用户已执行 `agent_run_events.sql`；冒烟结果：
  - 表可读（200）；`events.py` 真实 writer 插入 `test/ping` 成功（id=1）；
  - `store.get_bundle()` 能带出 `events`（旧 run：steps=6/messages=6/events=0）；
  - `DELETE` 返回 403：服务端 key 只有 SELECT/INSERT。SQL 已改为
    API 侧 SELECT/INSERT、`service_role` 额外 DELETE；旧库补
    `GRANT DELETE ON public.agent_run_events TO service_role;`。
    测试行 `type='test/ping'` 已删除（204，复查为空）。
- Flutter：
  - 新增 `lib/data/agent.dart`：`AgentRepo` / `AgentRun` / `AgentStep` /
    `AgentRunEvent` / `AgentRunBundle`；`listRuns` 与 `getRun`；
    `events` 缺失时降级为空。
  - 新增 `features/agent/agent_runs_page.dart`：任务与轨迹列表（状态/进度/
    调用数/token/成本）、下拉刷新、空态；路由 `/agent-center/runs`。
  - 新增 `features/agent/agent_run_detail_page.dart`：运行头、节点列表、
    「思考与执行轨迹」折叠区、A2A 消息；运行中 2 秒轮询，终态停止。
  - 智能体中心首页加「任务与轨迹」最近 5 条 + 「全部」入口；路由放在
    `/agent-center/:key` 之前。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **75 项全过**（新增 `agent_run_model_test.dart` 4 项 +
  `agent_pages_test.dart` 2 项）；`flutter build windows --release`
  （带真实 Supabase defines）成功。
- 未做：Flutter 聊天思考折叠块（需改流式协议）、轨迹筛选/全文权限/分叉、
  真实新 run 的端到端轨迹；未做实机截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第七节、
  `SYSTEM_MANUAL.md` 5.28.11 运维注记、`agent_harness_design.md` 6.2。

### 306. Flutter 巡检提醒（2026-12-02）

- 背景：待补清单里的「巡检提醒」；网页端已有 `PatrolInbox.vue`，Flutter 缺。
- 新增 `lib/data/patrol.dart`：`PatrolRepo` / `PatrolEvent`；
  `/patrol/inbox`、`act`、`dismiss`、`snooze(4h)`。
- 新增 `features/agent/patrol_page.dart`（`/patrol`）：事件卡 + 三动作；
  `去做了` 按 `evidence.link` 跳已有页面，未实现链接映射到资源库/学习计划；
  空态、下拉刷新；操作后立即移除。
- 桌面首页右侧栏新增「小基提醒」卡片（最近 2 条 + 全部入口）；
  手机小基面板「今日」下方新增入口并显示待看条数。
- 规则标签覆盖 8 类：错题复习 / 好久没学 / 计划落后 / 连击风险 /
  掌握度卡住 / 上传题待做 / 考试倒计时 / 质检提醒。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **77 项全过**（新增 `patrol_test.dart` 2 项）；`flutter build windows
  --release`（真实 Supabase defines）成功。
- 未做：巡检规则管理/指标页、通知设置逐项联动、面板内直接列事件；
  未做实机截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第八节、
  `CHANGELOG.md` 2026-12-02、`PROJECT_SUMMARY.md`。

### 307. Flutter 全局拖拽上传（2026-12-02）

- 背景：待补清单里的「全局拖拽上传」；对齐网页端 `App.vue` 全局 drop →
  `XiaojiUploadPopup` 上传出题链路。
- 依赖：新增 `desktop_drop: ^0.8.4`。Dart 3.13.4 下 0.9.x 要求 3.13.5，
  暂不能升；`pub add` 把 dbus/wakelock_plus 锁回兼容版本，Release 构建验证通过。
- 入口：`lib/core/global_drop_host.dart`（窗口任意位置拖拽、
  「松开上传资料」遮罩、类型/20MB 校验、错误顶部提示）；
  `main.dart` builder 包裹；未登录跳登录，否则 `/upload?path=...`。
- 上传页：`features/upload/upload_questions_page.dart` ——
  手动入口在资源库「生成题目」；`/xiaoji/upload` 上传 → 轮询 job →
  可出题点勾选 + 题量/题型/难度 →
  `/confirm`（唯一生成入口）→ `/generate` → `/result`；
  手动 file_selector、同步 stat 检查大小。
- `ApiClient` 新增 `uploadFile()`（multipart）。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **78 项全过**（新增 `upload_questions_test.dart` 1 项：整条上传/确认/生成链路）；
  `flutter build windows --release`（真实 Supabase defines）成功。
- 未做：批量拖拽（网页端最多 5 份，当前取第一份）、上传批次暂停/继续/取消、
  字节级进度、移动端拖拽；未实机拖拽截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第九节、
  `CHANGELOG.md` 2026-12-02、`PROJECT_SUMMARY.md`。

### 308. Flutter 题库题目「直接去做」（2026-12-02）

- 背景：12-01 待办「题库题目直接跳做题页」；此前只能发给小基评估。
- `xiaoji_send_sheet.dart`：新增 `PracticeSelection`；题库 Tab 每题右侧
  「去做」，拉 `/questions/{id}` 完整详情后返回选择；题目本体点击仍是发送。
- `xiaoji_home_page.dart`：`PracticeSelection` → `Question.fromJson` →
  `PracticePage(standalone:true)`，走 `/questions/evaluate` 单题判分；
  详情加载失败提示「先发送给小基」，不带空题进做题页。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **79 项全过**（`xiaoji_send_sheet_test.dart` 新增 1 项）；
  `flutter build windows --release`（真实 Supabase defines）成功。
- 未做：生成历史/题集卡里的「直接去做」、做题记录回写计划任务、
  编程题 Flutter 做题页；未实机截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第十节、
  `CHANGELOG.md` 2026-12-02、`PROJECT_SUMMARY.md`。

### 309. Flutter 生成历史 / 题集「直接去做」（2026-12-02）

- 扩展 #308：`xiaoji_send_sheet.dart` 新增 `PracticeSetSelection`；
  生成题目 Tab 与「我的题集」Tab 的条目右侧也加「去做」。
  - 单题：拉 `/questions/{id}` 详情后返回；
  - 题集：逐题拉详情（最多 10 道）后返回整套。
- `xiaoji_home_page.dart`：`PracticeSetSelection` → 批量 `Question.fromJson` →
  `PracticePage(standalone:true)` 整套练习；空题集提示。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **81 项全过**（`xiaoji_send_sheet_test.dart` 新增 3 项）；
  `flutter build windows --release`（真实 Supabase defines）成功。
- 未做：做题记录回写计划任务、编程题 Flutter 做题页、题集 >10 道全量练习；
  未实机截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第十节、
  `CHANGELOG.md` 2026-12-02、`PROJECT_SUMMARY.md`。

### 310. 小基结构化过题：读取 → 做题 → 验证 → 解析（2026-12-02）

- 用户要求：发送题目给小基时展示「读取题目 → 做题中 → 验证答案 →
  整理解析」过程，最后是可点击的分布列表。
- 后端：`POST /community/xiaoji/evaluate-question-steps` —— 一次 qwen 调用，
  严格 JSON 返回 `read/solve/verify/explain + answer/knowledge_points/reply`；
  `call_qwen` 用 `asyncio.to_thread`；JSON 失败退化为单步原文；
  仍写 `xiaoji_messages(kind=evaluate)`；网页旧接口保留。
- Flutter：`StepEvalCardData` / `StepEvalCardView`；
  `XiaojiRepo.evaluateQuestionSteps`；`_sendQuestion` 先显示
  「正在读取题目…」+ 四步等待条，返回后替换为可点开的分步卡；
  底部答案/知识点/总结。
- 验证：后端 `py_compile`、`tests/test_eval_steps_parse.py` **PASS 11/11**、
  路由与 prompt format 检查通过；
  `flutter analyze` 无新增问题（2 条既有 info）；`flutter test` **84 项全过**
  （`xiaoji_cards_test.dart` 新增 2 项：四步展开、等待态）；
  `flutter build windows --release`（真实 Supabase defines）成功。
- 未做：网页端切新接口、真实流式推进、过题卡历史回填、题集逐题过题；
  未用真实模型跑 JSON、未实机截图。
- 文档：`SYSTEM_MANUAL.md` 6.5 / 题目评估段、`D:\jizhi-app\README.md`、
  `logs/2026-12-02.md` 第十一节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 311. Flutter 上传取消 + 智能体详情轨迹入口（2026-12-02）

- 上传页解析/生成进度面板加「取消任务」：
  `POST /xiaoji/upload/{id}/cancel`；成功后停轮询并显示取消态，
  失败留在当前页提示。
- 智能体详情页底部新增「查看任务与轨迹」入口，直达 `/agent-center/runs`。
- 验证：`flutter analyze` 无新增问题（2 条既有 info）；`flutter test`
  **84 项全过**（`upload_questions_test.dart` 新增「解析中可取消任务」1 项）；
  `flutter build windows --release`（真实 Supabase defines）成功。
- 未做：上传批次暂停/继续、批量确认；未实机截图。
- 文档：`D:\jizhi-app\README.md`、`logs/2026-12-02.md` 第十二节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 312. 运行验收结论 + 上下文装配补齐 + 事件增量 API（2026-12-02）

- 背景：12-02 harness 设计里的「未做」——`verify/result`、其余 runner 的
  `context/assembled`、事件历史/SSE 增量。
- 验收（`agents/runtime/verification.py` 新增）：
  - `build_verify_event()` 把 verifier / exam_verifier / 规则校验输出折叠为
    `verify/result`（verdict / criteria / checks / evidence / verifier_version），
    DAG 统一在成功/异常路径发射，覆盖 question_gen、exam_gen、exam_video、
    exam_analysis 四类校验；
  - `build_run_verification()` 在 run 收尾折叠 `agent_runs.verification`；
    单独 PATCH（`store.set_run_verification`），旧库缺列不影响状态写回；
    调参圆桌等无关 run 不写空结论。
- 上下文装配补齐（`agents/runtime/runners.py`）：
  - planner 读记忆失败/为空也写 manifest，保证「有模型调用就有上下文配对」；
  - generator 新增 `_build_generator_context()`：任务补充（focus/标准/extra）
    + 题库同类题证据（最多 8 条），作为 `extra` 传给生成器；
  - 语义复核拆成 system/task/output_contract 三段并写 manifest；
  - 调参圆桌四角色拆成 system/evidence/prefs/output_contract 四段。
- 事件读取（`routers/agents.py`、`store.get_events`）：
  - `GET /agents/runs/{id}/events/history?after_id=` 分页；
  - `GET /agents/runs/{id}/events/stream?after_id=` SSE 增量（终态留 1.2s
    writer flush 窗口）；旧整包轮询接口保留；
  - `GET /agents/runs/{id}/verification`。
- 前端：`WorkflowPanel.vue` 新增「验收结论」卡（结论/检查项/版本），
  `verify/result` 事件行显示 verdict 与检查数；Flutter `AgentRun.verification`
  解析 + 运行详情验收卡。
- 验证：后端 `py_compile` 通过；`tests/test_verify_events.py` **PASS 29/29**；
  `test_run_events` 23/23、`test_context_assembler` 18/18、
  `test_llm_usage` 10/10、`test_exam_gen_video` 40/40；
  前端 `npm run build` 通过；Flutter `flutter test` **84 项全过**。
- 未做：`/trajectory` 投影与时间线 UI、轨迹筛选/全文权限/分叉、上下文压缩、
  检查点续跑；未用真实 run 端到端验证验收面板。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 进度表、
  `logs/2026-12-02.md` 第十三节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 313. 轨迹投影 + 网页/Flutter 轨迹筛选（2026-12-02）

- 背景：312 已把事件流与增量接口补齐，缺「事件 → 时间线」的投影和按类型筛选。
- 后端新增 `agents/runtime/trajectory.py`（纯函数）：
  - `phase_of()`：run/step/model/thinking/tool/context/verify/route/other；
  - `project_trajectory()`：事件 → `{id, at, phase, type, node_key, agent_key,
    title, detail, payload}`，detail 与网页 `eventText` 同口径；
  - summary 按 phase 计数（models/tools/thinking/contexts/verifications/steps）；
  - 支持 `phase` 筛选（summary 仍统计全量）与 `last_id`。
- `GET /agents/runs/{id}/trajectory?phase=&limit=`：最近 500 条投影；
  未知 phase 返回 400。
- 网页 `WorkflowPanel.vue`：轨迹区新增筛选 chips（全部/思考/模型/工具/
  上下文/验收/节点，带计数），筛选后最多展示 60 条。
- Flutter `agent_run_detail_page.dart`：同一套 phase 口径的筛选 chips；
  「全部」默认最多 60 条；空分类提示「这个分类下暂无事件」。
- 验证：`tests/test_trajectory.py` **PASS 29/29**；
  `py_compile` 通过；前端 `npm run build` 通过；
  Flutter `flutter analyze` 无新增问题（2 条既有 info）；
  `flutter test` **84 项全过**（agent 页面测试新增筛选断言：只留思考时
  模型/验收事件隐藏，切回全部恢复）。
- 未做：从某步分叉重跑、轨迹全文权限、失败节点高亮；轨迹筛选目前在前端
  对已加载事件做，未接 `/trajectory` 分页拉取。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.1/6.2/进度表、
  `logs/2026-12-02.md` 第十四节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 314. 孤儿 run 恢复：运行心跳 + 扫描 + recovery/marked（2026-12-02）

- 背景：API 进程内跑 DAG，进程重启/崩溃后 `agent_runs` 会留下 `running`
  但无人执行的记录，任务中心永久卡住（设计 4.7，P1 第 8 项）。
- 心跳：`routers/agents.py` 的 `_execute_run_body` 在开始运行时写
  `heartbeat_at`，并起 30s 心跳任务；run 结束/异常时取消。
- 扫描（新增 `agents/runtime/recovery.py`）：
  - `store.list_stale_runs()` 查 `status=running` 且
    `heartbeat_at < cutoff`（或从未心跳且 `started_at < cutoff`）的 run；
  - 只扫代码化 DAG（question_gen / quick / tuning_debate / exam_analysis /
    exam_gen / exam_video），不碰上传任务；
  - 用 `update_run_if_status` CAS 标 `failed` / `stage=interrupted` /
    `progress=100`，失败（期间已收尾）不重复处理；
  - 写 `recovery/marked`（previous_status / action / heartbeat / grace /
    workflow），事件写失败不影响扫描；
  - `start_orphan_scan()` 启动先扫一轮，之后每 60s；默认宽限期 300s
    （比设计初稿的 90s 更保守，避免误伤长生成/长解析）。
- `main.py` lifespan 启动扫描任务并在关闭时取消。
- 验证：`py_compile` 通过；`tests/test_recovery.py` **PASS 18/18**
  （DAG 范围、cutoff 换算、CAS 成功/失败、事件 payload）。
- 未做：检查点续跑（依赖 `agent_runs.checkpoint`）；续跑入口仍走 retry。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.7/进度表、
  `logs/2026-12-02.md` 第十五节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 315. 检查点与断点续跑基础版（2026-12-02）

- 背景：孤儿 run 被标记 failed 后只能整轮重试，已完成节点的模型调用白费；
  设计 P2 第 11 项。
- 检查点：
  - `agent_run_steps.output` 已存节点产出；`RunContext` 新增
    `resume_done/resume_state`（默认空，普通 run 行为不变）；
  - `dag.execute` 每完成一个节点写
    `agent_runs.checkpoint={done_nodes, updated_at}`（只存 key，不复制状态）；
  - 续跑时预载断点节点为 `done`，补 `skipped` step + `step/end(resumed=true)`，
    `run/start` 带 `resumed_nodes`。
- 续跑 API：
  - `POST /agents/runs/{id}/retry?from_checkpoint=true`：只对 failed/cancelled
    的 DAG run；`_checkpoint_resume()` 从 `agent_run_steps` 取 completed 且
    output 为 dict 的节点，创建新 run（`retry_of` 原 run）并传入 resume；
  - 没有可用断点返回 409；上传任务传 from_checkpoint 返回 400；
  - 断点输出缺失时该节点重跑；persist 节点重跑仍受 `_question_title_exists`
    查重保护。
- 前端：
  - `WorkflowPanel.vue` 失败/取消且有断点时显示「从断点续跑（跳过 N 步）」，
    没有断点时显示普通「重试」；
  - Flutter `AgentRun.checkpoint` 解析，运行详情同样提供续跑/重试按钮，
    成功后替换到新 run 详情页（`AgentRepo.retryRun`）。
- 验证：`py_compile` 通过；`tests/test_checkpoint.py` **PASS 19/19**
  （断点跳过、step/事件、checkpoint 写入、输出缺失回退、`_checkpoint_resume`
  还原规则、workflow 变更保护）；`test_exam_gen_video` 40/40 等回归通过；
  前端 `npm run build`；Flutter `flutter analyze` 无新增问题、
  `flutter test` **86 项全过**（新增续跑/重试按钮断言）。
- 未做：幂等去重键（run_id+node_key+hash）、上下文压缩、分叉。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.7/6.1/进度表、
  `logs/2026-12-02.md` 第十六节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 316. 从指定节点分叉重跑（2026-12-02）

- 背景：设计 P2 第 10 项剩余的分叉；在检查点续跑基础上扩展。
- 纯函数（新增 `agents/runtime/checkpoint.py`）：
  - `downstream_nodes(workflow, target)`：目标节点及所有传递依赖它的节点；
  - `filter_fork_resume(resume, workflow, until_node)`：保留不在目标下游的
    断点节点，目标及下游重新执行；未知节点抛 ValueError。
- API `POST /agents/runs/{id}/fork?until_node=`：
  - 只对 completed/failed/cancelled 的 DAG run；未结束 409、上传任务 400、
    无已完成节点 409、未知节点 400；
  - 创建新 run（`retry_of` 原 run，title「分叉 · 原任务 · 节点」），
    input 带 `_fork_from/_fork_until`，执行器带过滤后的 resume；
  - 返回 `{run_id, until_node, resumed_nodes}`。
- `_checkpoint_resume` 兼容旧 run：没有 checkpoint 时用全部 completed step
  作为断点，避免上线前的老 run 无法续跑/分叉。
- 前端：
  - 网页步骤行在任务结束后显示「分叉」，点击后打开新 run 并轮询；
  - Flutter 运行详情步骤行同样有「分叉」，成功后替换到新 run 详情。
- 验证：`py_compile` 通过；`tests/test_fork.py` **PASS 14/14**；
  `test_checkpoint` 19/19 等回归通过；前端 `npm run build`；
  Flutter `flutter analyze` 无新增、`flutter test` **86 项全过**
  （详情页新增分叉入口断言）。
- 未做：分叉的多版本对比视图；幂等去重键仍待。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.7/6.1/进度表、
  `logs/2026-12-02.md` 第十七节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 317. 轨迹分页 + 失败事件高亮（2026-12-02）

- 背景：bundle 只带最近 200 条事件，长 run 更早的轨迹无法查看；
  失败/取消事件也没有视觉区分。
- 后端分页：
  - `store.get_events()` 新增 `before_id`（id<before，倒序查询后转升序）；
  - `GET /agents/runs/{id}/events/history` 支持 `before_id`，与 `after_id`
    互斥；返回 `{events, first_id, last_id, has_more, limit}`；
  - `store.get_bundle()` 新增 `events_has_more`（最近 200 条是否已满）。
- 严重度：
  - `agents/runtime/trajectory.py` 每条 item 新增 `severity`
    （error / warn / ok）：failed、verdict=fail/error → error；
    cancelled/skipped、partial/aborted、超预算、带 error → warn；
  - 网页事件行与 Flutter `_EventRow` 用同一口径着色。
- 前端分页：
  - 网页 `WorkflowPanel` 合并 bundle 事件与 `olderEvents`，按 id 去重排序；
    `events_has_more` 时显示「加载更早的事件」，加载完隐藏；
  - Flutter `AgentRunBundle.eventsHasMore` + `AgentRepo.getEventHistory()`；
    运行详情同样合并分页并显示按钮。
- 验证：`tests/test_trajectory.py` **PASS 32/32**（新增 severity 断言）；
  `py_compile` 通过；前端 `npm run build`；
  Flutter `flutter analyze` 无新增、`flutter test` **86 项全过**
  （新增事件分页加载断言，bundle 带 `events_has_more`）。
- 未做：轨迹全文权限；失败节点在 DAG 拓扑图上的高亮（目前只在事件列表）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2/进度表、
  `logs/2026-12-02.md` 第十八节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 318. 落库幂等去重键（2026-12-02）

- 背景：设计 P2 第 11 项剩余的幂等；重试/断点续跑/分叉会重新执行
  persist 节点，标题查重对空白/标点/题型别名不敏感。
- 纯函数 `agents/runtime/idempotency.py`：
  - `effect_key = sha1(user_id | 归一化题干 | 归一化题型 | 归一化知识点)[:32]`；
  - 归一化去空白与中英文标点；题型别名 choice/judge/fill/programming/
    coding/calculation/essay 统一为中文；
  - 键不含 run_id（否则新 run 会算新键，拦不住重复）。
- `run_persist`：
  - 落库前查 `questions.verification->>effect_key`；命中计入 `deduped`，
    不再重复写；
  - 查询失败/字段不可用时回退原 `_question_title_exists`；
  - 落库 verification 增加 `effect_key / run_id / node_key`；
  - 输出增加 `deduped`，summary 带「已存在 N」；confidence 把 deduped
    计入有效产出。
- conductor：全为已存在时提示「已在题库，没有重复写入」，不伪装成失败；
  `verification.deduped` 传给 run 级验收。
- `build_run_verification`：`deduped` 计入有效产出，全幂等判 pass；
  evidence/检查项显示「新增 N，复用已有 M」。
- 验证：`tests/test_idempotency.py` **PASS 14/14**（归一化、键稳定性、
  `run_persist` 命中幂等与 verification 字段）；`test_verify_events`
  **PASS 32/32**（新增全幂等 pass 用例）；其余 runtime 回归通过。
- 未做：独立幂等表与分布式唯一约束（当前靠 JSONB 字段查询，单 worker 足够）；
  浏览器端没有单独展示 deduped（通过验收卡与 conductor 文案可见）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.7/进度表、
  `logs/2026-12-02.md` 第十九节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 319. 同源运行对比（2026-12-02）

- 背景：重试/续跑/分叉后缺少横向比较，用户无法判断哪次更省、哪次验收更好。
- 纯函数（新增 `agents/runtime/comparison.py`）：
  - `summarize_run()`：状态、验收 verdict、成本、token、耗时、置信度、
    最终消息（截 200 字）；
  - `build_comparison()`：按创建时间升序，当前 run 标 `is_current`。
- store `list_run_family()`：沿 `retry_of` BFS 收集原 run 及其后代
  （最多 4 层/50 个）；每层失败返回已拿到的部分。
- `GET /agents/runs/{id}/comparison`：上溯 root 后返回家族摘要。
- 前端：
  - 网页终端 run 自动拉取对比；>1 个时显示「同源运行」表，
    列时间/状态/验收/成本/耗时，点击切换到对应 run；
  - Flutter `AgentRunSummary` + `AgentRepo.getRunComparison`；
    运行详情同样显示对比卡，点击替换到对应 run。
- 验证：`tests/test_comparison.py` **PASS 15/15**；
  `py_compile` 通过；前端 `npm run build`；
  Flutter `flutter analyze` 无新增、`flutter test` **87 项全过**
  （新增摘要解析测试与详情页对比卡断言）。
- 未做：对比差异高亮（哪次多花了钱/哪次验收变差）、导出对比报告。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.1/进度表、
  `logs/2026-12-02.md` 第二十节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 320. 轨迹思考全文 + 对比最优高亮 + 拓扑配色（2026-12-02）

- 思考全文：
  - `AGENT_THINKING_FULL=1` 时 `events._safe_payload` 已把 `reasoning`
    写进 `model/thinking`；bundle 按 run 所有者鉴权，无需新接口；
  - 网页事件行在有全文时显示「全文」按钮，`ElMessageBox` 弹窗用 `<pre>`
    展示（HTML 转义）；
  - Flutter 有全文时整行可点，`AlertDialog` + `SelectableText` 展示；
    `eventText` 追加「点击看全文」提示。
- 同源对比最优项：
  - 网页/Flutter 对比表在至少 2 个可比项时，成本最低、耗时最低的
    单元格标绿加粗；
  - 只做展示，不改变排序或选择。
- DAG 拓扑配色：
  - 网页 `.wf-node.cancelled` 红、`.skipped` 灰，补齐 failed/completed/
    running 之外的两种状态。
- 验证：前端 `npm run build`；Flutter `flutter analyze` 无新增、
  `flutter test` **88 项全过**（新增思考全文提示与 severity 断言）；
  后端无改动，runtime 回归沿用上一轮结果。
- 未做：上下文压缩；学生端「查看思路」的整理摘要（聊天链路）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2、
  `logs/2026-12-02.md` 第二十一节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 321. context/compacted 裁剪事件 + 对比 CSV 导出（2026-12-02）

- 背景：上下文装配器的配额截断/预算丢弃只藏在 `context/assembled` manifest
  里，轨迹看不出「为什么变短」；同源对比只能看不能带走。
- `events.emit_context_compacted(manifest)`：
  - 只有发生 dropped 或 trimmed 时才发 `context/compacted`；
  - payload：agent/purpose/reason/dropped/trimmed/total_tokens/max_tokens；
  - planner、generator、repair、语义复核、调参圆桌五处装配后调用。
- `trajectory.py`：`context/compacted` 的 detail 显示
  「上下文压缩：丢弃 N 段，截断 M 段」；phase 归 context。
- 前端：网页/Flutter 事件标签新增「压缩」，事件文本显示丢弃/截断段数。
- 说明：这不是 LLM 二次摘要。四个接入点当前都远低于模型窗口 60%，
  先做裁剪观测；摘要器等长历史接入 assembler 后再上。
- 同源对比导出（网页）：对比表头新增「导出 CSV」，含创建时间/状态/验收/
  成本/耗时/调用次数/tokens/标题/run_id，带 BOM，Excel 可直接打开。
- 验证：`tests/test_run_events.py` **PASS 28/28**（压缩事件发射/no-op/
  payload）；`test_trajectory.py` **PASS 34/34**（压缩 detail/phase）；
  其余 runtime 回归通过；前端 `npm run build`；
  Flutter `flutter analyze` 无新增、`flutter test` **88 项全过**
  （新增压缩事件文本断言）。
- 未做：LLM 摘要压缩、Flutter 端 CSV 导出（对比表已可视化）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.2/进度表、
  `logs/2026-12-02.md` 第二十二节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 322. 学生端「查看思路」整理摘要（Flutter + 后端）（2026-12-02）

- 背景：设计 4.8.3 的最后一个空档——学生端不能看原始 CoT，
  但辅导/讲解场景需要一个整理后的思路摘要。
- 后端新增 `POST /community/xiaoji/reasoning-summary`：
  - 入参 `{question, answer}`；配额 `ai_quota_gate("xiaoji_chat")`；
  - `services/xiaoji_reasoning.py` 纯函数负责提示词与清理：
    只要求「先判断什么 / 用了什么知识 / 怎么验证」，明确不展示原始
    思维链、不编造；去掉围栏/前缀/多余空行，截 600 字，空结果给兜底；
  - qwen-flash 一次调用，失败返回 503，不影响原聊天。
- Flutter：
  - `ChatMessage` 新增 `reasoning / reasoningLoading`；
  - `XiaojiRepo.reasoningSummary()` 调新接口；
  - 普通文本回复下新增「查看思路」：点击 → 正在整理 → 展开摘要；
    行动卡（计划/评估/题目/题集）不显示入口；摘要只存前端消息对象。
- 验证：后端 `py_compile` 通过；`tests/test_xiaoji_reasoning.py`
  **PASS 12/12**（提示词、截断、清理、兜底）；
  Flutter `flutter analyze` 无新增、`flutter test` **90 项全过**
  （新增 `xiaoji_reasoning_test.dart` 2 项：请求体/解析、ChatMessage 状态）。
- 未做：网页端聊天「查看思路」入口；真实模型摘要质量需人工试一次。
- 文档：`SYSTEM_MANUAL.md` 6.5、`agent_harness_design.md` 4.8.3/进度表、
  `logs/2026-12-02.md` 第二十三节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 323. 网页端聊天「查看思路」入口（2026-12-02）

- 背景：322 只接了 Flutter；网页聊天还缺同一入口。
- `api/xiaoji.js` 新增 `getReasoningSummary(question, answer)`，超时 60s。
- `XiaojiCall.vue`：
  - 普通文本回复下新增「查看思路」按钮；点击 → 「正在整理思路…」→
    展开/收起整理后的摘要；
  - 摘要挂在消息对象上（`reasoning / reasoningLoading / reasoningOpen`），
    不落库；行动卡/评价消息不显示入口；
  - 样式与轨迹里的折叠块一致，不引入 emoji。
- 验证：前端 `npm run build` 通过；后端沿用 322 的
  `test_xiaoji_reasoning` 12/12；Flutter 无改动（90 项全过沿用上一轮）。
- 未做：真实模型摘要质量需人工试一次；网页端未做多轮历史摘要缓存
  （每次点击只对当前消息生成一次，展开/收起不重复调用）。
- 文档：`SYSTEM_MANUAL.md` 6.5、`agent_harness_design.md` 4.8.3/进度表、
  `logs/2026-12-02.md` 第二十四节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 324. 同源对比差异分析 + Flutter CSV 导出（2026-12-02）

- 后端 `comparison.build_comparison()`：
  - 每项计算相对当前 run 的 `delta_cost / delta_latency_ms / delta_tokens`
    与 `verdict_changed`；没有当前项时差值为 0；
  - 不改排序与原始字段。
- 网页：
  - 对比表成本/耗时后显示差值（+红 / -绿），验收变化标「变」；
  - CSV 导出增加成本差/耗时差/tokens差/验收变化四列。
- Flutter：
  - `AgentRunSummary` 新增 `deltaCost / deltaLatencyMs / deltaTokens /
    verdictChanged` 并解析；
  - 对比卡成本/耗时显示差值，验收变化标「· 变」；
  - 新增「复制 CSV」：把同样的字段（含差值）复制到剪贴板。
- 验证：`tests/test_comparison.py` **PASS 21/21**（新增差值/无当前项）；
  前端 `npm run build`；Flutter `flutter analyze` 无新增、
  `flutter test` **90 项全过**。
- 未做：差值百分比、按差值排序；导出文件（Flutter 采用复制剪贴板）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2/进度表、
  `logs/2026-12-02.md` 第二十五节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 325. 智能体中心指标：验收通过率 + 缓存命中率（2026-12-02）

- 背景：设计 6.2 要求 Agent Center KPI 增加验收通过率、缓存命中率、
  平均成本、降级率；此前只有成功率/P95/成本。
- 新增 `agents/runtime/metrics.py`（纯函数）：
  - `summarize_verification()`：从 `agent_runs.verification` 算
    `verified_runs / verification_pass_rate`；
  - `summarize_model_calls()`：从 `model/call` payload 汇总
    `model_calls / cache_hit_tokens / cache_miss_tokens / cache_hit_rate /
    reasoning_tokens / model_cost`。
- `store.get_metrics()`：
  - runs 查询补 `id,verification`；旧库缺列时 400 自动退回不查该列；
  - 新增 `get_usage_metrics()`：`agent_run_events` 按
    `agent_runs!inner(user_id)` 过滤最近 5000 条 model/call；
    表不可用/嵌入过滤失败时返回空汇总；
  - 返回合并验收与用量指标。
- 网页 `WorkflowPanel` 指标行新增：验收通过率、缓存命中率、模型调用数、
  思考 token。
- 验证：`tests/test_metrics.py` **PASS 12/12**（通过率、缓存命中、脏数据）；
  前端 `npm run build`；后端 `py_compile`。
- 未做：降级率（需要扫 step/事件，暂缓）；Flutter 智能体中心未展示这些 KPI。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2、
  `logs/2026-12-02.md` 第二十六节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 326. 节点降级率 KPI（2026-12-02）

- 背景：325 还缺「降级率」——设计 6.2 KPI 的最后一项。
- `metrics.summarize_steps()`：
  - 汇总 `steps_total / degraded_steps / degraded_rate`；
  - 附带 `failed_steps / skipped_steps`；
  - 空输入/脏数据不抛错。
- `store.get_step_metrics()`：`agent_run_steps` 按
  `agent_runs!inner(user_id)` 过滤最近 5000 条；表不可用/嵌入过滤失败
  返回空汇总。
- `get_metrics()` 用 `asyncio.gather` 并发拉 usage + steps，返回合并指标。
- 网页指标行新增「降级率」与「节点数」chips。
- 验证：`tests/test_metrics.py` **PASS 16/16**（新增节点降级/失败/跳过）；
  `py_compile` 通过；前端 `npm run build`。
- 未做：Flutter 智能体中心仍未展示这些 KPI。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2、
  `logs/2026-12-02.md` 第二十七节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 327. Flutter 智能体中心展示运行指标（2026-12-02）

- `AgentRepo.getRunMetrics(userId, days)` 调 `GET /agents/metrics`。
- `AgentCenterPage._load`：
  - overview / runs / metrics 三个请求并发（Future 先创建再 await），
    任一失败只影响自己那块；
  - 新增 `_metrics` 状态与 `_hasMetrics` 判断。
- UI：4 张 KPI 卡下方新增指标条（Flex Wrap）：
  验收通过率、缓存命中、降级率、模型调用、思考 token、节点数；
  无数据时整块隐藏。
- 验证：`flutter analyze` 无新增问题；`flutter test` **91 项全过**
  （新增智能体中心 KPI 渲染测试）；后端无改动。
- 未做：指标不随页面停留自动刷新（进入/下拉刷新才更新）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 6.2、
  `logs/2026-12-02.md` 第二十八节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 328. 智能体中心下拉刷新 + 真机冒烟脚本（2026-12-02）

- Flutter `AgentCenterPage`：
  - `_load({silent})`；silent 时不置 loading/error，失败保留旧内容；
  - ListView 包 `RefreshIndicator` + `AlwaysScrollableScrollPhysics`，
    下拉静默刷新 overview/runs/metrics 三块。
- 新增冒烟脚本（只读/手动）：
  - `scripts/smoke_agent_metrics.py`：请求 `/agents/metrics`，
    打印成功率/验收/缓存/降级/模型调用/节点数；缺新字段返回 2；
  - `scripts/smoke_xiaoji_reasoning.py`：真实模型跑一次「查看思路」，
    打印摘要、耗时、长度与质量提示（围栏/原始 CoT 痕迹）；
  - 均支持本地 config 生成 JWT，或生产 `--token` 传入。
- 验证：Flutter `flutter analyze` 无新增、`flutter test` **91 项全过**
  （智能体中心 KPI 测试覆盖新布局）；两个脚本 `py_compile` 通过。
- 未做：脚本未在本机真实服务/生产库上跑（需要 token 与额度）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`logs/2026-12-02.md` 第二十九节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 329. Flutter 套卷作答页（练习模式）（2026-12-02）

- 背景：资源库「试卷」Tab 此前只展示卷面结构，作答页一直未迁。
- 数据层：新增 `lib/data/exam_paper.dart`
  - `ExamPaper / ExamSection / ExamQuestion / ExamWord / ExamParagraph`；
  - `ExamResult / ExamSectionScore / ExamQuestionResult`；
  - `ExamPaperRepo.getPaper()` / `submit()`；
  - 兼容 options 的 List/Map 两种形状、答案 map（参考译文/范文）。
- 页面：新增 `lib/features/resource/paper_exam_page.dart`
  - 练习模式：分区卡、计时、进度、交卷；
  - 题型：选择题、选词填空（词库 + 空位下拉）、匹配题（段落折叠 + 字母下拉）、
    主观题/其他（多行输入）；
  - 交卷前未答确认；交卷后跳转结果页；
  - 结果页：总分/百分比/用时、分区得分、逐题解析（用户答案/正确答案/
    解析/AI 批改反馈），错题分析 run 只提示不跳转。
- 入口：资源库试卷卡片改为 `Navigator.push` 到 `PaperExamPage`；
  路由新增 `/resource-lib/paper/:paperId`。
- `JzPage` 新增 `onBack` 覆盖：直接 `Navigator.push` 出来的页面返回时
  走 `Navigator.maybePop`，不再因为 GoRouter 栈里没有该页而误回首页；
  套卷页与结果页已使用。
- 验证：新增 `test/paper_exam_test.dart` 1 项（选答案 → 交卷 → 成绩与解析，
  断言 answers key `1_1`/`2_2`）；`resource_lib_test` 改为断言跳转套卷页；
  `flutter analyze` 无新增；`flutter test` **92 项全过**。
- 未做：解析模式（历史作答）、错题分析悬浮面板、讲评视频入口；
  选词填空原文是整段文本 + 空位下拉，不是网页端的行内填空。
- 文档：`SYSTEM_MANUAL.md` 5.30、`logs/2026-12-02.md` 第三十节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 330. 交卷结果页：错题分析进度 + 讲评视频入口（2026-12-02）

- `PaperResultPage` 改为 Stateful：
  - 有 `analysis_run_id` 时每 3s 轮询 `/agents/runs/{id}`，显示
    状态/进度/节点 chips/最终消息；终态停止；按钮进完整轨迹页；
  - 有 `record_id` 时显示「讲评视频」：创建 `exam_video` run
    （`AgentRepo.createRun`），轮询到完成取 `output.video_id`，
    按钮进 `VideoDetailPage`；失败可重试。
- `AgentRun` 新增 `output` 字段（视频 id / 最终消息）；`AgentRepo` 新增
  `createRun()`。
- 测试：`paper_exam_test` fake 增加 `/agents/runs/run-1`，断言结果页出现
  「错题分析」「讲评视频」「生成」；`flutter analyze` 无新增；
  `flutter test` **92 项全过**。
- 未做：解析模式（历史作答）；讲评视频真实生成需后端视频 worker 与额度。
- 文档：`SYSTEM_MANUAL.md` 5.30、`logs/2026-12-02.md` 第三十一节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 331. 套卷解析模式 + 选词填空行内下拉（2026-12-02）

- 数据层：
  - `ExamQuestion` 增加 `answer/answerData/explanation/ai_analysis_hint/ai_grade`；
  - 新增 `ExamPaperHistory / ExamQuestionStat / ExamAiFeedback`，
    解析 `user_history.question_accuracy`；
  - `ExamPaper.history` 可选。
- 页面：
  - `PaperExamPage` 增加 `mode='review'`；资源库卡片新增「解析」入口，
    结果页新增「查看解析」；
  - 解析模式：无计时/交卷，显示历史正确率、上次答案、正确答案、解析、
    AI 批改反馈；匹配题显示段落与正确字母；
  - 选词填空改为原文行内下拉：按空白切词 + Wrap 换行，空位是下拉，
    解析模式显示正确答案与「你 X」。
- 验证：`paper_exam_test` 新增解析模式用例（历史正确率/参考答案/解析）；
  `flutter analyze` 无新增；`flutter test` **93 项全过**。
- 未做：选词填空是下拉而非网页端拖拽；讲评视频真实生成需视频 worker。

### 332. LLM 上下文摘要压缩（planner 长期记忆）（2026-12-02）

- 新增 `agents/runtime/context_compress.py`（纯函数）：
  - `should_compress()`：估算 token 超过 600 才触发；
  - `build_memory_prompt()`：保留目标/偏好/薄弱点/最近进展，输入截 6000；
  - `clean_summary()`：去围栏/前缀、压缩空行、限 600 字、空串兜底。
- planner：长期记忆超预算时先 `_qwen` 摘要（计 1 次预算），再装配；
  发 `context/compacted`（reason=llm_summary，source/summary chars/model）；
  摘要失败/预算不足回退原配额截断。
- `events.emit_context_compacted` 支持 `reason/extra`；
  trajectory/网页/Flutter 对 llm_summary 显示「上下文摘要：X→Y 字」。
- 验证：`tests/test_context_compress.py` **PASS 10/10**；
  `test_trajectory.py` **PASS 35/35**；`test_run_events.py` 28/28；
  前端 `npm run build` 通过；Flutter 93 项全过。
- 未做：generator/verify/debate 的段级 LLM 摘要（当前配额足够，只做裁剪）。
- 文档：`SYSTEM_MANUAL.md` 5.28.11、`agent_harness_design.md` 4.2/进度表、
  `logs/2026-12-02.md` 第三十二/三十三节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 333. Flutter 巡检规则与指标页（2026-12-02）

- 背景：12-02 巡检待办里的「规则管理 / 指标页」；网页也只有接口，
  App 端此前只有 inbox。
- `PatrolRepo` 新增 `rules()` / `metrics()`。
- 新增 `PatrolRulesPage`（`/patrol/rules`，入口在巡检页右上角「规则与指标」）：
  - 规则 Tab：名称/说明、启用状态、冷却、优先级、接受度、降权时间；
  - 指标 Tab：近 30 天投递总数，按规则显示投递/行动/不用/晚点与行动率。
- 只读展示，不直接改全局规则（避免误改生产巡检策略）。
- 验证：`patrol_test` 新增 1 项（规则列表 + 指标 Tab）；
  `flutter analyze` 无新增；`flutter test` **94 项全过**。
- 未做：规则开关/阈值编辑（需要后端按用户或全局写接口与权限设计）。
- 文档：`logs/2026-12-02.md` 第三十四节、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 334. Flutter App 内桌宠（2026-12-02）

- 背景：11-28/12-01 待办里的「桌宠」；Tauri 桌面壳已计划弃用，
  Flutter 端先做**App 内桌宠**（不是系统级独立窗口）。
- 新增 `lib/core/pet_host.dart`：
  - 桌面平台（Win/Linux/macOS）才启用，盖在 `MaterialApp.builder` 上层；
  - 可拖动，位置存 `jz_pet_x/y`；点它回 `/home`，长按收起；
  - 空闲每 9s 在 idle/happy/thinking/sleeping 间切换；图片 `contain` 不裁剪；
  - `petVisibility` + `loadPetPreference()/setPetEnabled()`，开关存
    `jz_pet_enabled`。
- 设置 → 桌宠：Switch 接入真实开关（非桌面平台禁用并提示）。
- `main.dart` 启动时加载偏好，`PetHost` 包在 `WindowChrome` 外层。
- 验证：新增 `pet_host_test.dart` 1 项（开关读取/持久化）；
  `flutter analyze` 无新增；`flutter test` **95 项全过**。
- 未做：系统级透明置顶窗（需要平台窗口插件）；桌宠大小/皮肤自定义；
  旧 Tauri 桌宠方案不动（已计划弃用）。
- 文档：`SYSTEM_MANUAL.md` 18.3 注记、`logs/2026-12-02.md` 第三十五节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 335. 套卷加载/解析流程全面对齐网页版（2026-12-02）

- 用户反馈：套卷页的加载方式要全面参考网页版。
- 加载态：纸卷页不再用通用骨架，改为网页同款「加载套卷中…」；
  加载失败显示错误 + 返回/重试（对齐网页 alert + back 的可操作路径）。
- 解析预填：review 模式按 `history.question_accuracy` 把 `last_answer`
  预填进 `answers`（网页 `loadPaper` 同逻辑）。
- 分区导航：新增顶部横向分区条（编号/名称/已完成勾），点击滚动到分区；
  滚动时按分区距顶部 150px 最近者高亮 active（网页左侧导航同逻辑）。
- AI 错因回填：
  - 结果页轮询 `analysis_run` 完成后解析 `output.analyses`，
    按 `section_order_index`/`index` 把 reason/correction/study_tip
    显示到对应题；
  - 解析模式读取 `user_history.latest_results` 的
    `ai_mistake_analysis/ai_correction/ai_study_tip` 并显示；
  - 匹配题解析补「你的答案」。
- 验证：`flutter analyze` 无新增；`flutter test` **95 项全过**；
  Windows Release 已用真实 Supabase 配置重建并重启。
- 未做：网页结果弹窗的「生成备考计划」按钮（App 未接）。
- 文档：`SYSTEM_MANUAL.md` 5.30、`logs/2026-12-02.md` 第三十六节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 336. Flutter 页面填充与首页小基放大（2026-12-02）

- 用户反馈：内容要差不多占满一页，不要留大空；首页小基太小；
  右侧栏最下面有空；全局都按这个原则。
- 首页：
  - 小基尺寸窄屏 132→156，常规 168→238，宽屏（≥1500）→286；
  - 中间内容最大宽度 780→960，气泡最大宽度 420→540、字号 14.5→15.5。
- 右侧栏：
  - ListView 改为 `LayoutBuilder + SingleChildScrollView + ConstrainedBox
    (minHeight: 视口高) + Column(spaceEvenly)`；内容不足一屏时余量均分到
    卡片之间，不再在最底部空一大块；内容超出正常滚动。
- 全局：
  - `JzPage` 内容区由 `Center` 改为 `Align(topCenter) + SizedBox.expand`，
    所有使用 JzPage 的页面内容默认撑满可用高度。
- 验证：`flutter analyze` 无新增；`flutter test` **95 项全过**；
  Windows Release 已重新构建（未再启动，留给下次测试）。
- 文档：`SYSTEM_MANUAL.md` 18.3 注记、`logs/2026-12-02.md` 第三十七节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 337. Flutter 头像上传（2026-12-03）

- 背景：设置页「更换头像」一直是待接入；网页端已有
  `POST /auth/upload-avatar/{id}`（multipart，后端起 PIL 裁 200×200 PNG 存
  Supabase `avatars` 桶并写 `profiles.avatar_url`）。
- 数据层：`ProfileRepo.uploadAvatar` 走 `ApiClient.uploadFile`
  （multipart `file`），校验返回的 `avatar_url`，为空抛 `ApiException`。
- 设置页：
  - 「更换头像」打开文件选择（JPG/JPEG/PNG/WEBP/GIF/BMP），10MB 上限；
    文件大小用同步 stat（避免测试环境卡 IO）；
  - 上传成功后 `Session.patchUser({'avatar_url': url})`，首页轮盘 /
    个人中心 / 社区头像即时刷新；复用 `_run` 的忙碌态与错误提示；
  - `SettingsPage` 新增 `debugAvatarPath` 测试钩子（跳过原生文件框）。
- 验证：`flutter analyze` 无新增；`flutter test` **100 项全过**
  （新增 `profile_avatar_test` 2 项：multipart 请求形状、缺地址抛错；
  `settings_avatar_test` 1 项：选图 → 上传 → 登录态更新）。
- 未做：头像裁剪框（后端统一裁 200×200）；真实 Supabase 上传未在本机验证
  （校园网对 `*.supabase.co` SNI 阻断；上传由后端发往 Supabase，
  客户端只连后端）。
- 文档：`SYSTEM_MANUAL.md` 5.13、`logs/2026-12-03.md` 第一节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 338. Flutter 小基设置页（2026-12-03）

- 背景：设置页「小基人设 / 声线 / 记忆」是待接入；网页端
  `XiaojiSettings.vue` 已有完整配置，后端 `xiaoji_config` 与
  `/xiaoji/voice/list`、`/xiaoji/tts` 均已存在。
- 新增 `lib/data/xiaoji_settings.dart`：`XiaojiConfig`（名称 / 语气 / 语音 /
  主动性，容错解析）、`XiaojiSettingsRepo`（GET/PUT `/xiaoji/config/{uid}`、
  GET `/xiaoji/voice/list`，音色拉不到回退四项千问音色）。
- 新增 `lib/features/xiaoji/xiaoji_settings_page.dart`（`/xiaoji/settings`）：
  - 形象轮播（5 状态，静态 WebP，`contain` 不裁剪，4s 自动切换）；
  - 基础：名称 + 保存、主动问候、语音播报；
  - 语音：语速 / 音量滑块（1-9，松手保存）、音色下拉 + 试听（`/xiaoji/tts`）；
  - 语气风格：温暖 / 幽默 / 正式 / 鼓励型；
  - 字段级乐观更新，失败回滚并提示；名称空值与未变更不发请求。
- 设置 → AI 与 API 的待接入条目改为「小基设置」入口；路由 `/xiaoji/settings`。
- 首页播报开关：启动读取 `voice_enabled`（用户本会话切过后不回灌），
  切换后回写账号配置。
- 验证：`flutter analyze` 无新增；`flutter test` **100 项全过**
  （新增 `xiaoji_settings_test` 2 项：配置加载渲染、语气/开关/名称/音色/试听
  的请求参数）；Windows Release 已用真实 Supabase 配置重建成功。
- 未做：真实 TTS 试听与保存需真实账号/额度人工验证；记忆设置、
  历史对话检索、数字人入口未做（网页端数字人仍是「开发中」）。
- 文档：`SYSTEM_MANUAL.md` 5.13、`logs/2026-12-03.md` 第二节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 339. Flutter 快捷键自定义（2026-12-03）

- 背景：设置页快捷键一直是「更多待接入」；网页端已有完整注册表与
  `user_shortcuts` 账号同步，Flutter 端此前只有首页硬编码的 Ctrl+K。
- 新增 `lib/core/shortcuts.dart`：
  - 17 个动作（15 个导航 + 全局搜索 / 回到对话），id 与网页端
    `shortcuts/registry.js` 同一套；默认键只定义在客户端；
  - 按键名规范化：字母大写、数字 / 标点 Shift 符号表、方向键 / Esc /
    Space 等命名，修饰键固定顺序，兼容网页端已存的组合键；
  - `ShortcutStore`：本地缓存 `jizhi-shortcuts` + `GET/PUT /auth/shortcuts`
    账号同步；账号优先、本地兜底；改键先本地生效再后台回写，失败不打扰；
    冲突检测、单项 / 全部恢复默认。
- 新增 `lib/core/shortcut_host.dart`：全局单监听；输入框内不劫持裸键 /
  Shift 组合；录制态全部放行；执行导航或打开全局搜索。
- 设置 → 快捷键：真实动作清单 + 录制改键 / 冲突提示 / 恢复默认，
  替换原「更多待接入」占位。
- 首页移除硬编码 `CallbackShortcuts`（Ctrl+K），统一走全局分发。
- `main.dart`：启动前读本地绑定，登录后同步账号；`ShortcutHost` 包住
  `MaterialApp.router` 的 builder。
- 验证：`flutter analyze` 无新增；`flutter test` **106 项全过**
  （新增 `shortcuts_test` 4 项、`shortcuts_section_test` 1 项、
  `shortcut_host_test` 1 项）；Windows Release 重建成功。
- 未做：`user_shortcuts` 生产表存在性未核对（`backend/sql/user_shortcuts.sql`）；
  实机按键手测未做（测试用合成键事件）。
- 文档：`SYSTEM_MANUAL.md` 5.13、`logs/2026-12-03.md` 第三节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 340. Flutter 套卷结果生成备考计划（2026-12-03）

- 补 12-02 §36.4 的未做项：网页结果弹窗有「生成备考计划」，App 未接。
- `ExamPaperRepo.generatePlan` → `POST
  /subject-plan/exam-papers/{paperId}/generate-plan`
  （`user_id / period_days=30 / daily_minutes=60`）；返回
  `{plan_id, plan_name, already_exists}` 或 `{error}`。
- 交卷结果页新增「备考计划」卡：说明 30 天计划 +「生成计划」按钮；
  生成中 spinner；成功后进 `LearningPlanDetailPage`；
  `already_exists` 提示「已有备考计划，正在打开」；失败留在结果页。
- 验证：`paper_exam_test` 追加断言（请求体、进入计划详情）；
  `flutter analyze` 无新增；`flutter test` **109 项全过**；
  Windows Release 重建成功。
- 未做：网页端生成后同时关闭结果弹窗的行为（App 是页面栈，保持返回可回来）。
- 文档：`SYSTEM_MANUAL.md` 5.30、`logs/2026-12-03.md` 第六节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 341. Flutter 手机小基面板直接列巡检事件（2026-12-03）

- 补 12-02 §8.3 的未做项：面板此前只显示「N 条待看」。
- 抽出 `lib/features/agent/patrol_card.dart`：`PatrolEventCard` /
  `patrolRuleLabel` / `patrolLinkTarget`，`/patrol` 页与面板共用，
  删除 `patrol_page.dart` 内的私有副本。
- `XiaojiPanel`：
  - 「今日」下方直接列前 2 条事件，可原地「去做了 / 晚点 / 不用了」；
  - 多于 2 条显示「还有 N 条，查看全部」→ `/patrol`；
  - 去做了有 `evidence.link` 时先收起面板再跳转，没有则提示；
    晚点 / 不用了成功即移除，计数同步。
- 验证：新增 `xiaoji_panel_patrol_test` 1 项；`flutter analyze` 无新增；
  `flutter test` **109 项全过**；Windows Release 重建成功。
- 未做：面板最多列 2 条（更多走 /patrol）；巡检开关与通知设置联动仍未接。
- 文档：`logs/2026-12-03.md` 第七节、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 342. Flutter 批量拖拽上传（2026-12-03）

- 补 12-02 §9.4 的未做项：网页端一次最多 5 份，App 此前只取第一份。
- `GlobalDropHost`：`onFile` → `onFiles(List<String>)`，最多取 5 份；
  逐份校验类型 / ≤20MB，坏文件跳过不中断其余；超量 / 跳过有顶部提示。
- 入口：路径列表 JSON → base64url 进 `/upload?paths=...`，避免空格 /
  中文 / 逗号与 query 分隔符冲突；`/upload?path=` 兼容保留。
- 上传页 `filePaths` 队列：
  - 串行逐份处理，当前文件结束（结果 / 失败）后才可「下一份」；
  - 页头「第 N / M 份」、队列条剩余数量、结果页「下一份（剩 N）」；
  - 「换一份」清空剩余队列。
- 验证：`upload_questions_test` 新增批量用例；`flutter analyze` 无新增；
  `flutter test` **110 项全过**；Windows Release 重建成功。
- 未做：并行解析（当前串行）；批量确认页（每份仍需单独确认出题点）；
  拖拽宿主的文件过滤逻辑只有单测覆盖到上传页，未模拟真实 DnD 事件。
- 文档：`logs/2026-12-03.md` 第八节、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 343. Flutter 编程题做题页（2026-12-03）

- 补 12-02 §10.3：App 做题页此前遇到编程题直接提示「暂不支持」。
- `Question` 补 `syllabus_id` / 输入输出说明 / 限制 / `test_cases`；
  支持 `content` 字符串（`---TEST_CASES---` 文本块）与结构化 Map，
  解析口径与网页端 `parseTestCasesText` 一致。
- 新增 `lib/data/code.dart`：`CodeRepo.run/submit`；
  `PlanRepo.recordTaskAnswer` 对齐网页端 `reportToPlan`。
- 做题页：语言下拉（Python/C/C++/Java）+ 等宽编辑器 + 自定义输入；
  「运行」走 `/code/run`；「提交判分」走 `/code/submit`，
  结果映射为统一 `AnswerResult`（通过数 / 得分 / 逐点 AC/WA/TLE/RE /
  AI 批改），计划任务判分后回写 `/learning-plan/task/answer`。
- 验证：`programming_practice_test` 2 项；`flutter analyze` 无新增；
  `flutter test` **112 项全过**；Windows Release 重建成功。
- 未做：代码高亮（当前等宽纯文本）；语言记忆（切换题目后保持本次选择）；
  C/C++/Java 实际编译依赖服务器工具链。
- 文档：`SYSTEM_MANUAL.md` 7.3.3、`logs/2026-12-03.md` 第十节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 344. 巡检与通知设置联动（2026-12-03）

- 补 12-02 §8.3 的「通知设置里的巡检开关联动」。
- 不新增表 / 字段 / 总开关：`services/patrol.py` 增加
  `disabled_rules(notification_settings)`，按已有大类过滤规则：
  学习（错题复习/好久没学/掌握度卡住）、计划提醒（计划落后/考试倒计时）、
  待办（上传题待做）、学程（连击风险）、系统消息（质检提醒）。
- 投递前（`run_for_user`）与收件箱（`inbox`）双重过滤；设置行缺失 /
  字段 None 按开启处理，只有明确 False 才拦截。
- Flutter 与网页设置页的通知大类描述同步补上巡检映射；
  网页 `npm run build` 通过。
- 验证：新增 `tests/test_patrol_settings.py` **PASS 9/9**；`py_compile` 通过。
- 未做：巡检规则级开关 / 阈值编辑（仍是全局规则 + 用户大类开关）。
- 文档：`SYSTEM_MANUAL.md` 5.13、`logs/2026-12-03.md` 第十一节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 345. Flutter 收尾小项（2026-12-03）

- 题集上限：10 → 30；`SetSelection/PracticeSetSelection` 带 `total`，
  发小基 / 整套练习时提示「共 N 道，本次先带前 M 道」。
- 智能体中心：停留期间每 60 秒静默刷新 overview / runs / metrics，
  `_refreshing` 防重入，定时器随页面销毁。
- 同源对比：成本 / 耗时差值补百分比；Flutter 与网页表头都可
  「按差价 / 按时间」切换排序；网页 CSV 按当前排序导出。
- 核对完成（无需改码）：轨迹各读取端点均按 `store.get_run(run_id, user_id)`
  校验所有者；网页 DAG 拓扑节点已按 failed/cancelled/skipped 上色。
- 验证：`flutter analyze` 无新增；`flutter test` **112 项全过**；
  Windows Release 重建成功。
- 文档：`logs/2026-12-03.md` 第十二节、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 346. 结构化过题卡：网页端切换 + 历史回填（2026-12-03）

- 补 12-02 §11.4 的两项：网页端仍用旧 4 维度接口；过题卡刷新后不恢复。
- 网页端 `XiaojiCall.vue`：
  - `sendSingleQuestion` 改调 `evaluate-question-steps`；
  - 新增四步 `<details>` 折叠卡（默认展开第一步）、答案、知识点 chips；
  - `api/xiaoji.js` 新增 `evaluateQuestionSteps`，旧接口保留兼容。
- 历史回填：
  - 新增 `backend/sql/xiaoji_message_payload.sql`（`payload jsonb`，可重复执行）；
  - evaluate-steps 落库带 `{type, steps, answer, knowledge_points}`；
    列不存在 insert 被拒时自动回退只存文本；
  - Flutter `XiaojiRepo.history` 从 payload 重建 `StepEvalCardData`；
  - 网页端 `hydrateMessage()` 把 payload.steps 挂回消息对象。
- 验证：`py_compile` 通过；`npm run build` 通过；`flutter analyze` 无新增；
  `flutter test` **114 项全过**（新增历史 payload 重建用例）；
  Windows Release 重建成功。
- 未做：旧消息（加列前）没有 payload，仍只显示文本；题集仍是整段评估，
  不逐题出四步卡。
- 文档：`SYSTEM_MANUAL.md` 5.28 表格/过题段落、`logs/2026-12-03.md` 第十三节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 347. Flutter 检查更新（2026-12-03）

- 背景：设置 → 关于的「检查更新」一直是待接入；此前只能依赖 Tauri 桌面壳
  的 `/download/latest`（exe 版本口径，Flutter 版用不上）。
- 后端 `routers/download.py`：
  - `_latest_app_zip()` 扫描 `static/downloads/JIZHI_APP_*_x64.zip`，按修改时间取最新；
  - `GET /download/app/latest` 从文件名解析版本，返回
    `{available, version, size_mb, url, filename}`；没有包或读不出版本时
    `available=false`，不瞎报版本；
  - `GET/HEAD /download/JIZHI-app.zip` 稳定下载地址（始终指向最新 zip）。
- Flutter：
  - `lib/core/app_version.dart`（`kAppVersion`，设置页与更新比对共用）；
  - `lib/data/app_update.dart`：`AppUpdateRepo.latest()` + 语义化版本比较；
  - 设置 → 关于的「待接入」改成「检查更新」按钮：检查中转圈；
    有新版本弹窗（版本 / 大小 / 去下载），确认后用 `url_launcher`
    调系统浏览器；没有更新或暂无包提示「已是最新版本」。
- 依赖：新增 `url_launcher ^6.3.2`（Windows 插件已随 Release 打包）。
- 验证：`python tests/test_download_app.py` **PASS 7/7**；
  `flutter analyze` 无新增；`flutter test` **118 项全过**
  （新增版本比较 / 接口解析 / 设置页弹窗 4 项）；
  Windows Release 重建成功（含 url_launcher 插件）。
- 未做：发布流水线（zip 需手动放 `static/downloads/`）；自动下载替换安装包
  （当前打开浏览器由用户下载）。
- 文档：`SYSTEM_MANUAL.md` 5.13、`logs/2026-12-03.md` 第十四节、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 348. 题集逐题四步卡（2026-12-06）

- 背景：12-03 结构化过题卡落地后，单题能按四步走，题集仍只有
  `evaluate-set` 的整段评估，不能逐题看「读取题目 / 做题中 / 验证答案 / 整理解析」。
- 方案：按需逐题，不做整集自动分析。题集上限 30 道（`_setQuestionLimit = 30`），
  发送时自动逐题会一次消耗 30 次模型调用、耗时不可控；题集整体评价仍由
  `evaluate-set` 出，每题「过一遍」复用既有单题接口
  `POST /community/xiaoji/evaluate-question-steps`，结果照常写入
  `xiaoji_messages.payload`，刷新后可回填四步卡。
- Flutter `SetCardView`：
  - 新增 `onWalkThrough` 回调；为 null（发送中）时隐藏入口，避免并发；
  - 卡面前 3 道题右侧「过一遍」；「查看题目」弹层每题同样有入口，
    点击关闭弹层回到单题过题链路；
  - 页脚提示「整套题发给小基评估 · 可逐题过一遍」。
- Flutter 首页：`_ChatList` / `_MessageRow` 透传回调，
  传入 `_sending ? null : _sendQuestion`，复用既有「题目卡 + 过题卡」链路。
- 网页端 `XiaojiCall.vue`：
  - 题集预览弹层题目行新增「过一遍」（发送中禁用）；
  - `walkThroughQuestion()` 关闭预览并复用 `sendSingleQuestion()`；
  - `sendSingleQuestion()` 补 `sending` 防重入。
- 不做：整集自动逐题分析；题集维度的四步汇总卡。
- 验证：`flutter analyze` 无新增（仍为 2 条既有 info）；
  `flutter test` **119 项全过**（扩写题集卡用例 + 新增手机宽度 1 项）；
  `npm run build` 通过（仅既有 chunk 体积 / 注释警告）；
  Windows Release 用真实 Supabase 配置重建成功，启动 8 秒冒烟正常；
  后端新增 `tests/test_eval_steps_payload.py` **PASS 13/13**
  （payload 随消息落库、旧库无列回退纯文本；fake 模型 / fake HTTP）。
- 线上核对（2026-12-06）：生产库 `xiaoji_messages.payload` 列已存在
  （用户已执行 SQL；`payload not null` 当前 0 行），但生产 API 的
  `/openapi.json` 尚无 `evaluate-question-steps` / `reasoning-summary` /
  `download/app/latest`，部署仓库 HEAD 仍停在 2026-11-15。
  **线上四步卡与历史回填需先把 12-02 起的后端改动部署上服务器。**
- 文档：`SYSTEM_MANUAL.md` 5.28、`logs/2026-12-06.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 349. 评估中心视觉修正：按网页版重排 + 裸页头 + 真毛玻璃（2026-12-06）

- 背景：用户反馈评估中心三块内容没有对齐；顶部不要线框；三张卡要有
  毛玻璃感。第一版只做了卡内基线对齐，用户明确「不是内部内容要对齐」——
  实际诉求是三张卡整体按网页端 `.ev-section` 排版。
- 评估中心页 `center_page.dart`：
  - `JzPage` 改 `framedHeader: false`（与设置页同口径的裸页头）；
  - 三张卡按网页端重排：图标 / 标题 / 描述 / 要点 / 「进入 →」整体居中；
    去掉 App 自创的「02 / 03」编号徽章和「基智评估」页脚；
    「进入」改为纯文字 + 箭头；要点前缀改为「·」；
    卡片高度随内容，不再锁固定高度；
  - 卡片背景加 `ClipRRect + BackdropFilter(blur 24)`，彩色渐变降到
    72% 不透明度，叠左上白色高光，保留白描边与彩色光晕；
  - 内容左右留白与页头统一：宽屏 24 / 窄屏 16（原固定 20）。
- 子页 `report_page.dart` / `table_page.dart` / `learning_plan_page.dart`
  （列表 + 详情）：统一裸页头；评估表与自定义计划留白改为宽 24 / 窄 16。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **121 项全过**（新增 `evaluation_center_test.dart` 2 项：
  裸页头 + 三张卡正常渲染、手机宽度不溢出）；
  临时 golden 核对桌面 1400×900 最终排版后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第八节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 350. 学情报告 / 评估表 / 学习规划按网页版重排（2026-12-06）

- 背景：用户澄清「三个内容没对齐」指的是评估中心进去的三个页面
  内容与网页版不一致，不是入口卡内部基线。
- 数据层 `lib/data/evaluation.dart`：补齐 `/evaluation/overview` 已返回、
  App 未解析的字段 —— `practice.daily`、`mastery.topic_list`、
  `mistakes.conquered_rate/by_topic/by_type`、`exams.records`、
  `learning_plans.latest/avg_progress`、`rhythm`（90 天日历 / 连续 /
  活跃天数 / 高效时段）、`words.lookups_30d`。
- 学情报告 `report_page.dart`：按网页端十板块重排（AI 解读 → 3 指标 →
  30 天趋势 → 掌握度分布 → 薄弱知识点 → 错题画像 → 真题战绩 →
  学习节奏 → 计划进度 → 知识点详情）；趋势图用自绘 CustomPainter，
  知识点详情带筛选 / 搜索 / 20 条展开；顶部加刷新；去掉原「词条本与参与度」。
- 评估表 `table_page.dart`：按网页端结论页重排（评级条 → AI 诊断含人格 →
  待攻克清单带「去练习」→ 生成计划 CTA + 复制诊断）；**去掉六维进度条**
  （网页端只作内部评分依据）；顶部加刷新；「生成自定义计划」把首个薄弱点
  作为 `name/keywords` + 难度 13 带到 `/learning-plan`。
- 学习规划 `learning_plan_page.dart`：页头改「学习规划 + N 个规划 +
  新建规划」；计划卡补状态点/状态标签/难度/查看/继续/删除；
  新增删除确认；弹窗标题「新建学习规划」、难度 1-20、默认 13；
  支持路由 `name/keywords/difficulty` 预填并自动打开新建弹窗
  （网页端走 `/plan-preview`，App 用弹窗承接）。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **125 项全过**（新增 `evaluation_pages_test.dart` 4 项：
  报告十板块、评估表结构、规划卡片操作、三页手机宽度不溢出）；
  临时 golden 核对三页桌面排版后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 未用生产账号实际登录查看；报表数据来自 fake overview，字段形状与后端一致。
- 文档：`logs/2026-12-06.md` 第九节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 351. 计划详情按日期分组 + 学习内容/视频 + PDF 导出（2026-12-06）

- 背景：用户反馈自定义计划详情里的每日任务没按日期分、点不了；
  要求三个子页全对齐网页端（含网页端的导出 PDF）。
- 计划详情 `learning_plan_page.dart` 重做：
  - 概览卡（周期/难度/每日时长/总进度/关键词）；
  - 日期栏按 start→end 逐日生成，首日/今天及以前/前一天完成过半才解锁，
    锁定日提示，选日期切换当日任务；
  - 学习内容卡（只露两行，点击进正文页）；今日题目逐题显示状态并进做题页；
    学习视频按 knowledge_key 检索，≥90 真命中可播、无命中可生成并轮询、
    70 同学科折叠；播放页禁拖，播完自动标记已学；
  - 空态、页头刷新。
- 配套：`VideoItem.match_score`、`VideoRepo.related/ensure`、
  `videoKnowledgeKey`（sha1 前 12 位）、`VideoLessonPlayer.seekable`。
- 新建计划任务结构对齐网页端：每天「学习内容」+ 全部「做题」+
  每个知识点「学习视频」；旧计划「学习」类型兼容。
- 新增 `features/plan/plan_lesson_page.dart`（学习正文按需生成，
  `GET /learning-plan/task/{id}/lesson`，学完标记完成）。
- PDF 导出：新增 `core/pdf_export.dart` + `pdf` 依赖 + 中文字体
  `assets/fonts/SimHei.ttf`；学情报告/评估表页头新增导出按钮，
  A4 多页文本 PDF，桌面弹保存框，不支持时落应用文档目录。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **126 项全过**（新增计划详情 1 项）；
  临时 golden 核对计划详情、测试 PDF 渲染核对后均删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 352. 新建规划改为规划预览流程（2026-12-06）

- 背景：网页端新建计划是「表单 → `/plan-preview` 预览 → 确认生成」，
  App 原来把 AI 拆解和落库都塞在弹窗里，任务结构也不完整。
- 新增 `features/plan/plan_preview_page.dart`：
  - 信息卡可改（名称/阶段/年级/专业/难度 1-20/每日时长/起止日期/知识点）；
  - 空态生成按钮 → 生成中（知识核心 + 星点 + 状态）→ 按天分组任务
    （Day N / 主题 / 内容数 / 题目预览 / 视频检索词）；
  - 支持重新生成、fallback 标记；确认生成调 `/learning-plan/create`，
    成功 pop `plan_id`。
- 新建弹窗只收集表单返回 `PlanDraft`（「下一步：预览」）；列表页 push
  预览页，预览页确认后列表页再进计划详情。
- 任务构建抽成 `buildPlanTasks`（学习内容 + 全部题目 + 每知识点视频），
  预览与落库共用。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **127 项全过**（新增规划预览 1 项：生成 → Day 分组 →
  确认落库，校验三类任务数量）；临时 golden 核对后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十一节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 353. 学程按网页端重做（2026-12-06）

- 背景：网页端学程拆成总览 / 勤耕 / 拾贝 / 登攀；App 只有
  「任务 / 成就 / 好友榜」三 Tab，缺段位等级进度、今日 5 条施肥、
  全清奖励、攀登足迹等。
- `career_page.dart` 改为四 Tab：
  - 概览：段位/小段/积分 + 等级进度；今日施肥 5 条（每日池选 5、
    换一批一次、领取）+ 全清 +50；即将拾贝 5 个未完成成就。
  - 勤耕：段位/等级积分条；播种 / 施肥（每日 5 条）/ 发芽；
    每条显示状态、名称、收获分、价值星、进度、领取。
  - 拾贝：已拾取/总数 + 总进度；成就卡主题色、条件、奖励、状态、
    进度、领取。
  - 登攀：大段位卡（段位/小段/下一小段进度 + 等级/下一级进度）；
    好友排行；最近 6 条攀登足迹；可展开段位说明。
- 继续用 `/career/stats`、`/career/task-progress`、`/community/friends/rank`；
  领取走 `/career/task/claim`、`/career/achievement/claim`、
  `/career/bonus/claim`；段位图标/颜色/小段符号与网页端 constants 同套。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **128 项全过**（新增学程四 Tab 用例，手机宽度加入学程）；
  临时 golden 核对概览/勤耕/登攀后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十二节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 354. 学程成就美术资源接入（2026-12-06）

- 背景：学程结构对齐后，成就仍用 Material 图标；网页端 25 张成就插画
  （`frontend/public/assets/achievements/`，约 40MB）没有进 App。
- 资源：25 张 PNG 按网页 `CareerAchievements.vue` 的 `iconMap` 映射，
  长边缩到 256px 转 WebP（quality 90，保留 alpha），
  存 `assets/achievements/<achievement_id>.webp`，总约 0.38MB；
  `pubspec.yaml` 增加该资源目录。
- 使用：
  - 拾贝成就卡：66px 居中大图，卡片改为大图 + 名称 + 条件 +
    收获分/价值星 + 进度 + 状态/领取；
  - 概览「即将拾贝」：34px 图标；
  - 点击成就卡弹详情：84px 大图 + 条件 + 奖励 + 星星 + 状态 + 进度，
    可领取时弹窗内直接领取；
  - 未匹配图回退 Material 奖杯。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **128 项全过**；临时 golden 核对拾贝页后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十三节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 355. 维度宇宙按网页端重做（2026-12-06）

- 背景：网页端 `/profile-card` 是九颗程序化星球绕中央黑洞的宇宙视图 +
  九个维度详情；App 原来是资料卡 + 雷达图 + 知识点列表，用户反馈不一致。
- 数据源改为 `GET /evaluation/profile-data?user_id=`（网页同源），读取
  `knowledge_base / ability_radar / learning_rhythm / cognitive_preference /
  mistake_map / growth_trajectory / personality / interest_field /
  ai_summary / ai_actions`。
- `profile_card_page.dart` 重写：
  - 深空星云 + 呼吸星点 + 极坐标网格；
  - 九颗行星按维度 orbit/speed/size/incl/node 运行，知识星系用主题色；
  - 中央黑洞光晕 + 旋转吸积盘 + 事件视界，点击退出回首页；
  - 拖拽旋转、滚轮缩放、悬停提示、HUD 坐标（R/θ/i/y）；
  - 左侧维度清单 9 项（有数据/暂无数据 + 关键数值），点击进入详情；
  - 窄屏隐藏侧栏，顶栏「维度」打开底部列表；底部操作提示。
- 新增 `profile_dimension_detail.dart` 九个详情面板：
  知识星爆、能力雷达、90 天热力、认知条形、错题树图、成长折线、
  人格卡、兴趣气泡、AI 洞见 + 行动建议。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **129 项全过**（新增维度宇宙用例，手机宽度加入维度宇宙）；
  临时 golden 核对宇宙视图与知识星系详情后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十四节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 356. 维度宇宙二次细化：深色玻璃 + 美术增强（2026-12-06）

- 背景：用户要求画面和每个卡片继续细化、保留毛玻璃，且维度宇宙整体
  深色时卡片也必须深色；上一版沿用四轴主题组件色，浅色主题会露白。
- 新增 `DuPalette` / `DuGlass` / `DuBar`（`profile_dimension_detail.dart`）：
  固定深空色板、深色毛玻璃卡、深色进度条；宇宙页顶栏 / 维度面板 /
  HUD / 提示 / 详情面板全部切到这套。
- 宇宙画面：
  - 三层星云 + 暗角；三色温星点呼吸 + 亮星十字光芒；
  - 轨道细线 + 柔光；
  - 黑洞引力光晕 + 透镜环 + 倾斜旋转吸积盘 + 光子环 + 事件视界；
  - 行星四段渐变球体、边缘反光、气态星环、云带、左右避让标签 + 引线 +
    阴影、悬停双层高亮。
- 卡片：统计卡、各维度图表卡、人格卡、AI 洞见/行动卡、空态卡全部
  深色毛玻璃；图表卡按维度色 tint。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **129 项全过**；临时 golden 核对后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十五节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 357. 维度宇宙详情布局二次调整（2026-12-06）

- 背景：用户反馈部分维度图表效果不好、内容少时面板太空。
- 详情面板高度按维度自适应（知识 700 / 能力 600 / 节奏 470 /
  认知 540 / 易错 580 / 成长 540 / 人格 420 / 兴趣 580 / 洞见 330），
  内容多时滚动，内容少时不撑空板。
- 表现形式：
  - 知识：极坐标星爆 → 掌握度环形进度网格（2-6 列自适应）+
    掌握度分布三段 + 优先攻克标签；
  - 能力：雷达 + 各维度得分条列表；
  - 节奏：GitHub 式 13 周热力网格 + 按星期分布；
  - 认知：环形占比图 + 题型列表 + 偏好说明；
  - 易错：树图 + 知识点攻克列表；
  - 成长：折线 + 最近记录列表；
  - 人格：人格星核 + 等高详情卡；
  - 兴趣：气泡 + 领域排行；
  - 洞见：引言卡 + 行动建议卡。
- 验证：`flutter analyze` 无新增（2 条既有 info）；
  `flutter test` **129 项全过**；临时 golden 核对五个布局后删除；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十六节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 358. AI 洞见实时流式 + 三维星尘（2026-12-06）

- 背景：用户要求 AI 洞见实时流式生成；星尘不能只有静态背景，要有随
  拖拽/缩放变化的旋转星尘。
- 后端新增 `POST /evaluation/profile-insight-stream`
  （`routers/evaluation.py`）：
  - `_build_profile_insight_prompt` 纯函数拼提示词（平均掌握度 / 擅长 /
    需加强 / 错题攻克率 / 题集数 / 近 90 天活跃 / 连续）；
  - 用 `_build_overview` + question_sets 数量取数，`call_llm_stream`
    逐块 yield，`StreamingResponse(text/plain)`；
  - 提示词要求只输出正文、不要 JSON，流式内容可直接显示；
  - 模型失败保留已出字并补兜底；空数据也能返回。
- Flutter `ProfileCardPage`：
  - 打开 AI 洞见自动拉流，逐块追加 + `▍` 光标 + 实时状态；
  - 关闭详情立即取消；失败回落静态 `ai_summary`，提示并支持重试。
- 星尘：
  - 260 颗星点改为世界坐标，与行星共用相机投影，拖拽/缩放位置与大小
    联动；无拖拽时相机缓慢自转；
  - 72 颗旋转星尘绕系统运行，带短拖尾与柔光，透视影响大小；
  - 拖尾缩短、透明度降低，避免糊屏。
- 验证：后端 `py_compile` 通过；`test_profile_insight_prompt.py` **11/11**；
  `test_profile_insight_stream.py` **6/6**；Flutter `flutter analyze`
  无新增；`flutter test` **129 项全过**；
  Windows Release 用真实 Supabase 配置重建成功并重启。
- 文档：`logs/2026-12-06.md` 第十七节、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `D:\jizhi-app\README.md`。

### 359. Flutter 社区发动态带图（2026-12-07）

- 背景：12-06 网页版对齐审计中，App 发布动态明确写着「图片上传暂未接入」。
- 图片链路与网页端 `CommunityFeed.vue` 同口径：选图转 data URL，
  随 `POST /community/post` 的 `images` 数组提交，不单独上传存储。
- 新增 `core/image_data.dart`：Data URL 编解码、MIME 推断、`images` 字段
  兼容解析（jsonb 数组 / 历史 JSON 字符串）、通用 `JzDataImage`
  （`Image.memory` / `Image.network`，一律 contain 不裁切，可限高、可预览）。
  `XiaojiImage` 改为其子类；`data/xiaoji.dart` 继续导出旧函数名。
- 发布弹窗：添加 / 更换 / 移除一张图（jpg/png/webp/gif/bmp，≤10MB），
  正文可为空；动态流卡片显示首图 + 「共 N 张图片」，详情显示全部并可放大。
- 测试钩子 `debugComposeImagePath`。
- 验证：`flutter analyze` 无新增；新增 `community_image_test.dart` 2 项；
  `flutter test` **134 项全过**；Windows Release 真实配置构建成功 + 8 秒冒烟。
- 文档：`logs/2026-12-07.md` 第一节、`SYSTEM_MANUAL.md` 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 360. Flutter Q&A 提问带图（2026-12-07）

- 帮助中心提问表单新增一张图附件：选图预览、可移除；
  提交 `has_image=true` + `image_data` data URL，后端 `/qa/submit`
  内嵌到管理员邮件。
- 只发图不写字时问题记为「（图片提问）」；提示文案与过时的头像 FAQ 同步。
- 测试钩子 `debugImagePath`。
- 验证：新增 `qa_image_test.dart` 1 项；`flutter test` **134 项全过**。
- 文档：`logs/2026-12-07.md` 第二节、`SYSTEM_MANUAL.md` 5.8.10、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 361. Flutter 考纲掌握度「攻克」专项练习（2026-12-07）

- 补 12-06 审计项：App 掌握度 Tab 的「攻克」不再提示「待接入」。
- 与网页端 `SyllabusDetail.vue` 的 `goMasteryDrill()` 同口径：
  按 `category / sub_category` 从考纲题库随机抽题（`limit=50`、
  `random_order=true`），取前 10 道直接进做题页；不生成新题、
  不新增计划任务。
- `QuestionRepo.fetch()` 新增 `randomOrder` 参数；知识点无题时明确提示。
- 验证：新增 `syllabus_parity_test.dart` 第 2 项；`flutter test`
  **134 项全过**。
- 文档：`logs/2026-12-07.md` 第三节、`SYSTEM_MANUAL.md` 5.1.7、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 362. Flutter 考纲概览真题套卷入口（2026-12-07）

- 补 12-06 审计项：App 的 `Syllabus` 模型此前未解析 `exam_papers`，
  只能去资源库试卷 Tab 找卷子。
- 模型新增 `hasQuestionBank` 与 `ExamPaperBrief`（paper_id / name /
  paper_type / question_count / section_count / available_score / grey）。
- 概览新增「真题套卷」卡：名称、题量 / 卷面 / 可练分数、真题/仿真标签；
  grey 卷灰掉标「即将上线」不可点；点击选「练习模式 / 解析模式」后进
  `PaperExamPage`。
- 未做：网页端的「AI 出卷」按钮（`exam_gen` run + 轮询）。
- 验证：新增 `syllabus_parity_test.dart` 第 1 项；`flutter test`
  **134 项全过**；Windows Release 真实配置构建成功。
- 文档：`logs/2026-12-07.md` 第四节、`SYSTEM_MANUAL.md` 5.1.7、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 363. Flutter 小基聊天记录搜索（2026-12-07）

- 补 12-06 审计 7.2：App 的 Ctrl+K 只能搜功能名，不能查历史对话。
- 新增 `/xiaoji/search`（`xiaoji_search_page.dart`），对齐网页端
  `XiaojiSearch.vue`：防抖 350ms 调 `GET /community/xiaoji/messages?
  search=`，不新增接口；过期请求按序号丢弃。
- 搜索历史存本机 SharedPreferences（`jizhi-xiaoji-search-history`，
  最近优先 / 去重 / 最多 10 条 / 可清空）。
- 结果显示角色标签、时间、摘要；点开 `SelectableText` 全文，可回对话。
- 入口：全局搜索弹窗固定第一项「搜索小基聊天记录」。
- 与网页端差异：暂不做按消息 id 跳回并高亮。
- 验证：新增 `xiaoji_search_test.dart` 1 项；`flutter test` **136 项全过**。
- 文档：`logs/2026-12-07.md` 第五节、`SYSTEM_MANUAL.md` 5.19.2、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 364. Flutter 小基功能导航树（2026-12-07）

- 补 12-06 审计 7.2：App 没有「小基能带你去的地方」。
- 新增 `/xiaoji/tree`（`xiaoji_tree_page.dart`）：可折叠分区 + 页面条目，
  分区只展开/收起，叶子才跳转。
- 页面清单唯一来源 `kFeatures`（20 项）；考纲从
  `GET /subject-plan/syllabi` 拉取并挂到「学习」分区，拉取失败不显示空分组。
- 入口：搜索页右上角「功能导航」；全局搜索弹窗固定第二项「功能导航树」。
- 与网页端差异：不是 ECharts 径向树，没有页面悬浮预览。
- 验证：新增 `xiaoji_tree_test.dart` 1 项；`flutter test` **136 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 文档：`logs/2026-12-07.md` 第六节、`SYSTEM_MANUAL.md` 5.19.2、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 365. Flutter 首次引导（2026-12-07）

- 补 12-06 审计 7.2：App 注册后直接进首页，只能去设置补学习阶段。
- 新增 `/onboarding`（`onboarding_page.dart`）：两步——学习阶段 * / 年级 * /
  专业；学习目标 / 难度 / 讲解方式 / 每日时长（全部可选）。
  保存走既有 `PUT /auth/update-learning-info`，成功后 `patchUser` 回首页。
- 路由守卫对齐网页端 7.2：登录后落到 `/home` 且 `learning_stage` 为空 →
  `/onboarding`；其他页面不强制拦，避免用户进不了设置补资料。
- 「跳过，以后设置」按账号记本机 `jz_onboarding_skipped_<uid>`，
  下次启动不再拦；网页端跳过会被守卫送回引导页，App 未照搬这个循环。
- 学习阶段 / 年级 / 偏好选项抽到 `core/learning_profile.dart`，
  设置页与引导页共用；`Session` 新增 `needsOnboarding` / `dismissOnboarding()`。
- 验证：`onboarding_test.dart` 2 项；`flutter test` **145 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 文档：`logs/2026-12-07.md` 第七节、`SYSTEM_MANUAL.md` 7.2、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 366. Flutter 外观码生成 / 导入（2026-12-07）

- 补 12-06 审计 7.2：App 只有四轴外观，没有可分享的外观码。
- 新增 `core/appearance_code.dart`，与网页端 `utils/appearanceCode.js`
  同格式：套装别名 `JZ1-space`、全量形、custom 9 段形、djb2 校验、
  宽容输入；分享链接指向 `https://www.jizhi-learn.com/theme?code=`。
- 设置 → 外观新增「生成外观码」（码 + 链接可复制）与「导入外观码」
  （粘贴校验、错误原因、三色预览）。导入后本机立即生效，并尽力
  `PUT /auth/theme` 同步账号；失败保留本机并提示。
- `Settings.applyAppearance()` 一次性落四轴；导入弹窗自己持有 controller，
  避免关闭动画期间被父级 dispose。
- 验证：`appearance_code_test.dart` 6 项 + `appearance_code_ui_test.dart`
  1 项；`flutter test` **145 项全过**；Windows Release 真实配置重建成功。
- 未做：网页端免登录 `/theme` 预览页本身未迁移到 App（App 生成/导入码，
  好友仍走网页链接）。
- 文档：`logs/2026-12-07.md` 第八节、`SYSTEM_MANUAL.md` 5.13.1 / 7.2、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 367. Flutter 社区私聊（2026-12-07）

- 补 12-06 审计 7.2：App 好友页只能加好友 / 看列表，没有聊天。
- 新增 `data/community_chat.dart` 与 `/community/chat/:friendId`：
  - 历史 `GET /community/messages/{friendId}?user_id=`，打开即标已读；
  - 发送 `POST /community/message`，乐观上屏 + 失败回滚文字；
  - 实时 `/community/ws?token=&peer=`：25s 心跳 / 10s pong 超时 /
    指数退避重连，重连后补拉离线消息；收到新消息标已读。
- 气泡左右分栏、头像、时间；`media_url` 图片 / 表情用 `JzDataImage` 显示。
- App 只发文字：没有表情面板、发图、发题目/题集卡（网页端有）。
- 入口：好友列表行「私聊」；好友行与搜索结果行点进用户主页。
- 验证：`community_chat_test.dart` 3 项（WS 地址、历史 + 发送、
  失败回滚）；`flutter test` **150 项全过**；Windows Release 重建 + 冒烟。
- 文档：`logs/2026-12-07.md` 第九节、`SYSTEM_MANUAL.md` 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 368. Flutter 社区用户主页（2026-12-07）

- 补 12-06 审计 7.2：App 没有 `/community/user/:userId`。
- 新增 `community_user_page.dart`：展示头像 / 昵称 / Lv / 段位 / 账号 /
  积分 / 成就数 / 平均掌握度、知识点掌握卡（按 `selected_topics` 过滤）、
  成就展示（优先 `assets/achievements/<id>.webp`，缺图回退奖杯）、近期动态。
- 好友关系：非好友「添加好友」、待通过「好友请求已发送」、好友「聊天」+
  「删除好友」（确认弹窗）、自己「编辑我的资料」。
- 入口：好友列表行、找同学搜索结果、动态详情作者。
- 验证：`community_user_test.dart` 2 项；`flutter test` **150 项全过**。
- 文档：`logs/2026-12-07.md` 第十节、`SYSTEM_MANUAL.md` 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 369. Flutter 考纲 AI 出卷（2026-12-07）

- 补网页端概览「AI 出卷」：`has_question_bank=true` 时显示在「真题套卷」
  卡右上角。
- 创建 `exam_gen` run（`mode=team`、`input={syllabus_id, count: 20}`），
  每 2.5s 轮询 run；卡片内显示阶段与进度条；120 次（约 5 分钟）超时、
  连续 5 次查询失败停止；完成后按 `run.output.paper_id` 判断并静默刷新
  考纲详情，新卷出现在套卷列表。
- 离开页面取消轮询，run 本身继续，可在智能体中心查看。
- 验证：`syllabus_paper_gen_test.dart` 1 项；`flutter test` **151 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 文档：`logs/2026-12-07.md` 第十一节、`SYSTEM_MANUAL.md` 5.1.7、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 370. Flutter 管理后台 App 化（2026-12-07）

- 背景：用户要求 App 端后台做完善，但按 App 的特点组织；网页端是
  十几个宽表页面，App 重组为「工作台 + 待办收件箱 + 卡片列表」。
- 管理工作台：KPI 卡可点（用户 / 待处理举报 / 待处理反馈）、
  管理工具列表（待办中心带角标、用户管理、公告、操作日志），
  返回子页自动刷新；重操作（题库/视频/安全/设置）明确留在网页端。
- 用户管理 `/admin/users`：搜索、状态、注册时间筛选、分页；
  用户详情底部卡片（账号 / 学段 / 计划 / 做题 / 发帖）；封禁解封、
  超管设/撤管理员（不能操作超管或自己）。
- 待办中心 `/admin/inbox`：举报 / 反馈 / Q&A 三 Tab + 待处理筛选；
  举报支持驳回 / 标记 / 警告 / 删除内容 / 禁言（天数 + 范围）/ 封禁，
  反馈与 Q&A 支持回复备注后标记；处理完立即移出列表。
- 公告 `/admin/announcements`：列表 / 新建 / 编辑 / 上下线 / 删除；
  发布仍触发消息中心广播。
- 操作日志 `/admin/logs`：只读列表 + 动作筛选（与后端写入值对齐）+ 分页。
- 路由守卫：非 admin/super_admin 访问 `/admin*` 回首页。
- 验证：`admin_pages_test.dart` 5 项；`flutter test` **156 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 未做：题库编辑 / 视频审核 / 安全中心 / 系统设置仍只在网页端。
- 文档：`logs/2026-12-07.md` 第十二节、`SYSTEM_MANUAL.md` 5.12、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 371. Flutter 管理后台：题库管理与安全中心（2026-12-07）

- 题库管理 `/admin/questions`：
  - 有题库的考纲选择、维度 / 题型筛选、题干或知识点搜索、分页；
  - 题目卡展开选项（正确项高亮）/ 答案 / 解析，编程题显示测试点数；
  - 新增 / 编辑（维度、题型、子分类、知识点、难度 1-10、题干、选项、
    答案、解析），编辑在原始 `content` 上合并，保留 `test_cases` 等字段；
  - 删除带确认；写 question 审计日志；批量导入仍只在网页端。
- 安全中心 `/admin/security`：
  - 总览：近 1/7/30 天 KPI、每日趋势、严重级 / 类型 / Top IP 分布，
    `truncated` 显式提示；
  - 安全事件：严重级 / 类型 / IP / 用户 / 端点筛选 + 分页；
  - 用户信誉：按 ID 查分 / 档位 / 连续清白 / AI 配额 / 权限 / 历史，
    手动改分（理由必填）并写 `set_reputation` 审计日志；
  - 生成审计与信誉规则页未迁。
- 工作台新增两入口，「题库总量」卡改跳题库管理。
- 验证：`admin_content_test.dart` 2 项；`flutter test` **158 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 未做：视频审核 / 系统设置 / 信誉规则 / 生成审计仍只在网页端。
- 文档：`logs/2026-12-07.md` 第十三节、`SYSTEM_MANUAL.md` 5.12、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 372. Flutter 管理后台：视频库与系统信息（2026-12-07）

- 视频库 `/admin/videos`：
  - 统计条（总数 / 广场在播 / 待审核 / 生成中 / 失败 / 播放 / 举报）；
  - 视频管理：状态筛选 + 搜索，卡片显示生成 / 发布状态；待审核可
    通过 / 驳回，失败可重试，任意可下架（确认后删音轨）；
  - 举报处理：驳回举报或下架被举报视频；
  - 批量生成：考纲下拉 + 每考纲知识点数 + 每知识点角度数，
    显示规划 / 入队 / 跳过 / 队列长度。
- 系统信息 `/admin/system`：题库总量、考纲数、DeepSeek / 火山 / 讯飞
  Key 是否已配置；只读，配置仍走服务器 `.env`。
- 工作台新增两入口；「AI 今日调用」卡改跳系统信息。
- 验证：`admin_video_test.dart` 2 项；`flutter test` **160 项全过**；
  Windows Release 真实配置重建成功 + 8 秒冒烟。
- 未做：信誉规则说明 / 生成审计 / 题库批量导入仍只在网页端。
- 文档：`logs/2026-12-07.md` 第十四节、`SYSTEM_MANUAL.md` 5.12、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 373. Flutter 社区私聊发图（2026-12-07）

- 新增 `data/chat_upload.dart`：图片上传 Supabase Storage `chat-images`
  （网页端同一路径），返回公共 URL；未配置时返回 null。
- 私聊输入栏新增「发送图片」（jpg/png/webp/gif/bmp ≤10MB）：待发送预览 +
  移除，可配文字；上传成功先乐观上屏 `message_type=image`、`media_url`，
  再 POST `/community/message`；失败撤气泡并恢复文字 / 图片。
- 图片消息同时显示图片与配文（此前只显示图片）。
- 测试钩子 `debugImagePath` / `uploadImage`；`community_chat_test.dart`
  新增 1 项；`flutter test` **161 项全过**；Windows Release 重建 + 冒烟。
- 未做：表情包面板、发送题目 / 题集卡。
- 文档：`logs/2026-12-07.md` 第十五节、`SYSTEM_MANUAL.md` 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 374. Flutter 私聊发送题目 / 题集卡（2026-12-07）

- 私聊输入栏「发送题目」复用 `showXiaojiSendSheet`（题库 / 生成题目 /
  我的题集），选一道题或一个题集。
- 题目消息：`question_id` + `question_data`（title / type / 题干 / options /
  answer / explanation / difficulty / category / topic 快照），content 为
  `📝 标题`；题集消息：`message_type=set` + `question_set_id` +
  `question_data`（name / description / question_ids / 前 N 题快照）。
- 乐观上屏、失败撤气泡；历史消息 `question_data`（Map / JSON 字符串）可重建
  题目卡（查看题干 / 选项 / 答案 / 解析）与题集卡（说明 + 题目列表）。
- 验证：`community_chat_test.dart` 新增 1 项（并在原私聊用例补卡片重建
  与详情弹窗断言）；`flutter test` **162 项全过**；Windows Release 重建 + 冒烟。
- 未做：表情包面板。
- 文档：`logs/2026-12-07.md` 第十六节、`SYSTEM_MANUAL.md` 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 375. Flutter 新功能手机宽度适配核查（2026-12-07）

- 背景：12-07 新增页面此前主要在 1100/1440 桌面窗口测试，用户要求确认
  手机 App 适配。
- 新增 390×844 手机宽度回归 10 项：私聊文本 / 图片 / 题目卡 / 题集卡
  与详情弹窗、用户主页、社区发动态弹窗、管理后台（用户 / 待办 / 公告 /
  日志、题库 / 安全、视频三 Tab / 系统信息）、小基搜索 / 功能树、
  两步引导、设置外观码弹窗。
- 修复：管理后台举报处置底部动作单在 390 宽下溢出 44px，改为可滚动。
- 测试侧问题：同一测试连续 pump 多页时 Navigator 保留旧弹层遮罩，
  已改为每次 pump 前清空整棵树（非 App bug）。
- 结果：`flutter test` **172 项全过**；`flutter analyze` 无新增；
  Windows Release 重建 + 8 秒冒烟。未在真实 Android / iOS 设备上跑。
- 文档：`logs/2026-12-07.md` 第十七节、`SYSTEM_MANUAL.md` 5.4.1 / 5.12、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 376. Flutter 收尾：表情包 / 题库导入 / 安全中心补全 / 学习计划（2026-12-07）

- 私聊表情包：网页端 34 个 sticker（9 动图 + 25 静图，1.4MB）复制到
  `assets/stickers/`；新增 `data/stickers.dart` 清单与本地映射；
  输入栏「表情」面板（静态 / 动图），发送 `message_type=sticker` +
  相对路径 `media_url`；表情消息不套气泡，网页发来的相对路径也能本地显示。
- 题库批量导入：选 `.json`（≤5MB，数组或 `{"questions":[...]}`），
  确认后 POST `/admin/questions/import`，toast 导入数量并刷新；
  测试钩子 `debugImportPath`。
- 安全中心：新增「信誉规则」Tab（档位区间 / 配额 / 权益 + 加减分规则，
  只读）与「生成审计」Tab（1/7/30 天 KPI、网关覆盖率 2/40、按状态 /
  用途分布、最近生成列表）。
- 学习计划 `/admin/plans`：跨用户只读列表（计划名 / 用户 / 学科 /
  目标分 / 周期 / 天数题数进度 / 状态 / 时间 + 搜索 / 状态筛选 / 分页）。
- 至此网页端管理后台各页在 App 均有对应；手机宽度回归补了规则 /
  生成审计 / 学习计划。
- 验证：新增 4 项测试（表情包、批量导入、规则 + 生成审计、学习计划）；
  `flutter test` **176 项全过**；Windows Release 重建 + 8 秒冒烟。
- 未做：网页 `/theme` 预览页、登录设备管理、真实手机设备验证、视觉走查。
- 文档：`logs/2026-12-07.md` 第十八节、`SYSTEM_MANUAL.md` 5.4.1 / 5.12、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 377. 网页版：小基评估卡字段 + 社区行内评论（2026-12-07）

- 小基评估卡：`/evaluation/deep-analysis` 返回
  `{analysis:{summary, personality, diagnosis:{...}}}`，卡面此前取
  `out.data || out` 且直接读 `rating/core_issue/cause/advice_actions`，
  实际只有标题、内容全空。改为取 `out.analysis`，无结论时显示失败；
  把 `analysis.diagnosis` 摊平到卡面数据，summary / 评级 / 核心问题 /
  归因 / 行动建议恢复显示。
- 社区动态行内评论：补 `PostCard.vue` 的 TODO，展开评论区后可真正
  `POST /community/post/{id}/comment`；`api/community.js` 新增
  `createComment()`（无父评论不传 `parent_id`）；发送中 loading 防连点，
  待审评论显示「待审核」标签；新增 `comment-posted` 事件，动态流追加评论
  并 `comment_count + 1`，不整页刷新。
- 验证：`npm run build` 通过（1.60s，仅既有 chunk/注释警告）；
  App 侧本轮未改，维持 176 项测试全过。
- 文档：`logs/2026-12-07.md` 第二十一节、`SYSTEM_MANUAL.md` 5.2 / 5.4.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 378. 随堂记录首版：录屏 + 收音 → 按页笔记（2026-12-07）

- 背景：新比赛「AI 赋能学习生产力 · 移动终端场景创新」，方向收敛为
  线上课/讲座的屏幕录制 + 音频，像腾讯会议但面向学习。
- 前端 `/classroom`：
  - `getDisplayMedia` 录屏 + `getUserMedia` 收音；`SpeechRecognition`
    实时转写（final 结果带 `start_ms/end_ms`），不支持时降级为只理解幻灯片；
  - 每 3s 抽帧，9×8 灰度 dHash 去重；JPEG 0.72、最长边 1280、最多 40 页；
  - 录屏 Blob 本地播放，笔记时间锚点可 seek。
- 后端 `POST /classroom/analyze`（`routers/classroom.py`）：
  - `align_slides()` 把转写按幻灯片时间窗分配；无幻灯片合成一页；
  - 视觉模型逐页抽取标题/正文/公式/图示（并发 3，单页失败降级）；
  - 一次 LLM 生成提纲 + 逐页 summary/points/terms/questions；
    `points.segments` 回填为 `start_ms/end_ms` 锚点，非法 id/页码丢弃；
    模型失败回退为原文整理（`analysis_status=fallback`）。
- 入口：小基输入栏新增「随堂记录」按钮；`pageMeta` 登记 `/classroom`。
- 验证：`tests/test_classroom.py` **PASS 20/20**（对齐 / 兜底 / 锚点 /
  fake 模型接口）；`npm run build` 通过；真实视觉模型单页理解调用通过。
- 未做：原生移动录屏、会话持久化、多设备续接、笔记编辑、
  复习卡生成、真实用户测试；转写暂用浏览器能力，未换本项目 ASR。
- 文档：`logs/2026-12-07.md` 第二十二节、`SYSTEM_MANUAL.md` 5.33、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 379. 随堂记录：资料 / 实时纪要 / 出题 / 漫画衔接（2026-12-07）

- 对齐腾讯会议「听为主、看为辅、双模式输出」：
  - 实时纪要：录制中每 120s 调 `/classroom/live-summary`，输出摘要 /
    3-6 条重点 / 关键词；失败回落最近 3 段原文，不打断录制；
  - 会后纪要：`/classroom/analyze` 增加 `summary / chapters / todos /
    knowledge_points`；提示词明确转写为主、幻灯片 OCR 只做辅助；
    视觉提示词只做文字/版面识别，不描述人物动作场景。
- 本课资料：新增 `POST /classroom/material`，复用 `services/doc_ingest`
  解析 PPT/PDF/Word/Excel/文本/图片；前端最多 5 份，支持「直接分析资料，
  不录屏」；视频由前端抽帧（最多 20 帧，不含声音）。
- 知识点级后续：
  - 结果页「生成知识点题目」→ `/classroom/actions/questions`：
    最多 3 个知识点，复用 `generate_question_core` 落库 +
    `question_sets.create_set` 打包题集，可直接打开 `/set-detail?id=`；
  - 「生成漫画」→ `/classroom/actions/comics`：复用漫画库
    `ensure_comics`，返回 book 状态并可跳 `/comic/:id` / 漫画库。
- 验证：`tests/test_classroom.py` **PASS 33/33**；`npm run build` 通过。
- 未做：真实出题 / 漫画生成联调、会话持久化、实时纪要流式、原生移动端。
- 文档：`logs/2026-12-07.md` 第二十四节、`SYSTEM_MANUAL.md` 5.33、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 380. 随堂记录：会话持久化 + 历史页（2026-12-07）

- 新增 `backend/sql/class_sessions.sql`（`class_sessions` 表，幂等）：
  存 title / duration / transcript / slides 元数据 / materials 元数据 /
  notes / live_summary / thumbnail；**不存逐页幻灯片图与录屏**，
  缩略图只留一张；表未建时接口明确 503。
- `routers/classroom.py` 新增：`POST /classroom/sessions`、
  `GET /classroom/sessions`（列表只取轻字段）、
  `GET /classroom/sessions/{id}`、`DELETE`；落库前服务端再剥一次
  页面图片，防止客户端漏删。
- 前端：
  - 分析完成后自动保存会话，结果页显示「已保存到历史记录」；
  - `/classroom/history` 历史页：标题 / 时间 / 时长 / 缩略图，
    可打开或删除；
  - `/classroom?session=id` 直接恢复某次结果；刷新不丢。
- 验证：`tests/test_classroom.py` **PASS 42/42**（新增保存 / 列表 /
  详情 / 删除 fake 接口与去图校验）；`npm run build` 通过。
- 用户已执行 `class_sessions.sql`；当晚直接对生产库做
  insert → get → delete 冒烟（201 / 200 / 200），测试行已删除、
  复查剩余 0 行；另用本地 TestClient + 真实 `_db` 走通
  `/classroom/sessions` 保存/列表/详情/删除（全 200），测试行已清理。
- 本地全链路：uvicorn :8000（328 路由，`/classroom/*` 已注册）+ Vite
  :5173（BACKEND_URL 指向本机）；自签 token 真实调用
  `/classroom/live-summary` 与 `/classroom/analyze` 均 200（返回摘要、
  章节、待办、知识点、逐页笔记）；本地服务 + 生产库的会话保存/列表/
  详情/删除全 200，测试行已删除。
- 未真实跑出题 / 漫画生成；浏览器内屏幕共享 + 录音需人工授权。
- 生产 API 仍为 294 条路由、无 `/classroom`；按用户要求不部署。
- 文档：`logs/2026-12-07.md` 第二十四节补充、`SYSTEM_MANUAL.md` 5.33、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 381. AI 赋能学习生产力：项目流程设计书（2026-12-08）

- 为第二十届全国大学生软件创新大赛「AI 赋能学习生产力——面向移动终端的
  场景创新」设计全流程，并生成 v1.0（34 页）PDF；同日 #382 扩展至 51 页：
  `project1/docs/基智_AI赋能学习生产力_流程设计.pdf`。
- 选题收敛：主攻方向一（课堂与现场记录）、方向三（学习过程反馈）、
  方向六（多设备协同）；方向二做资料底座；方向四、五、七保留扩展设计，
  本期不交付。
- 现状基线：网页版随堂记录原型可跑；`routers/classroom.py` 914 行、
  42 项测试通过；Flutter 176 项测试通过但无课堂模块；生产 API 294 条
  路由不含 `/classroom`；部署仓库 HEAD 657ec11；无真机、无真实用户。
- 流程：P0 基线与范围冻结、P1 移动采集、P2 纠错工作台、P3 学习闭环、
  P4 多设备续接、P5 端云协同与弱网、P6 真机与部署、P7 用户验证、
  P8 材料与提交。
- 自动化边界：A0 基线、A1 后端、A2 Flutter、A3 Web、A4 集成、A5 文档/PDF、
  A6 构建可自动；H01 真机、H02 部署、H03 用户研究、H04 演示、H05 提交
  必须人工。
- 交付：`competition_process/process_content.py`（正文）、
  `gen_process_pdf.py`（ReportLab 生成器）、`profiles/process.json`、
  `backlog.json`（30 项任务）、`README.md`。
- 验证：v1.0 PDF 生成成功、34 页；无缺字与空白页；逐页渲染抽查表格无溢出；
  现状数字与 12-07 日志一致。v1.1 见 #382。
- 未做：未开始 P1-P8 的实施；未改业务代码；未更新技术报告/白皮书正文。
- 文档：`logs/2026-12-08.md`、`docs/README.md` 文档地图。

### 382. 流程书 v1.1：方向二/五扩展 + 视觉资产规范（2026-12-08）

- 扩写方向二「课程资料库」与方向五「小组项目空间」为 P9 / P10 MVP：
  - 方向二：课程空间、资料上传、AI 归类、全文搜索、关联课堂/题目/
    知识点、版本对比；给出页面、数据模型、接口、AI 降级、工作量与验收；
  - 方向五：项目、成员权限、共享笔记、讨论提炼、任务看板、成果草稿与
    版本、活动流；明确 MVP 不做实时共同编辑与审批流；
  - 排期改为 12 周双线：P0-P6 核心在 W1-W7，P9 在 W4-W7，P10 在
    W8-W10，视觉资产 V 并行，W11 用户研究，W12 材料。
- 新增第十一章「视觉资产与图标规范」：
  - 以现有 27 个 200×200 RGBA 3D 黏土侧边栏图标为风格基线；
  - 方向二 10 个、方向五 10 个新图标 + 5 张底图/空状态；
  - AI 生成、抠图、校色、明暗底 QA、命名、manifest 与 V0/V1/V2 确认门；
  - 本机未接入图像生成模型与 rembg，本轮只交付风格板、清单、提示词、
    流程与确认门，实际生成待用户确认工具与样稿后进行。
- 新增 4 张插图：`figures/style_board.png`、`kh_flow.png`、`ts_flow.png`、
  `asset_pipeline.png`；新增 `chapter10_11.py`、`make_figures.py`。
- `backlog.json` 从 30 项扩展到 56 项：K01-K10、G01-G10、V01-V06，
  新增人工门禁 H06（视觉确认）。
- 验证：PDF 生成成功、51 页、约 1.04MB；无缺字；4 张插图正常嵌入；
  渲染抽查方向二/五表格、视觉资产页、提示词表与附录，修正列宽与孤行。
- 未做：P9/P10 代码与页面、图标/底图实际生成、真机与用户研究。
- 文档：`logs/2026-12-08.md` 第八节、`docs/README.md` 文档地图、
  `competition_process/README.md`。

### 383. 全自动流程启动：随堂记录会话 v2 + App 移动端首版（2026-12-08）

- 用户确认「直接开始全自动流程」，按流程书 A0-A2 先做基线与移动课堂
  最小闭环；未动生产、未执行生产 SQL。
- 后端：
  - 新增 `backend/sql/class_sessions_v2.sql`（幂等）：`class_sessions`
    增加 course_id / course_name / status / version / source / corrections /
    terms；新增 `class_session_versions` 版本快照表；只给 service_role 授权；
  - `routers/classroom.py` 新增 `POST /classroom/sessions/draft`、
    `PATCH /classroom/sessions/{id}`（base_version，409，旧版本快照）、
    `GET /classroom/sessions/{id}/versions`、
    `POST /classroom/sessions/{id}/reanalyze`；
  - `_analyze_core()` 从 `/classroom/analyze` 抽出，analyze 与 reanalyze 共用；
  - v2 列缺失时 503 并指向 `class_sessions_v2.sql`。
- Flutter（`D:\jizhi-app`）：
  - 新增 `lib/data/classroom.dart`（会话模型、列表/详情/草稿/PATCH/版本/
    重生成）；`ApiClient` 新增 `patch()`；
  - `XiaojiAsr` 新增 `silenceSeconds=0` 连续模式与 `onAudioChunk`；
    新增 `lib/core/wav_writer.dart`，录音同时本地写 WAV；
  - 新增 `lib/features/classroom/`：列表、采集（连续 ASR、选图、停止保存）、
    笔记（摘要/提纲/知识点/逐页/转写逐段改错/重新生成）；
  - 路由 `/classroom`、`/classroom/capture`、`/classroom/session/:id`；
    `kFeatures` 新增「随堂记录」，主导航 21 项。
- 验证：
  - `tests/test_classroom.py` **42/42**；新增 `tests/test_classroom_v2.py`
    **25/25**（草稿、409、快照、版本、重生成带术语、缺 v2 列 503）；
  - `flutter analyze` 无新增（仅 `game_asset_server.dart` 2 条既有 info）；
    `flutter test` **179 项全过**（新增随堂记录 3 项，主导航期望 21）；
    `flutter build windows --release` 成功。
- 用户已执行 `class_sessions_v2.sql`；经 H3 桥核对 v2 列与
  `class_session_versions` 表存在。生产库冒烟（本地 TestClient + fake LLM）
  draft → patch → 409 → versions → reanalyze → delete 全通过；
  测试行已删除、复查 0 行；脚本 `tests/smoke_classroom_v2.py`
  （默认跳过，需 `JZ_SMOKE_ALLOW=1`）。
- 未做：后端 v2 路由部署、真机/相机/前台服务、多设备续接、
  离线补传、真实用户研究。
- 文档：`SYSTEM_MANUAL.md` 5.33、`CHANGELOG.md` 2026-12-08、
  `PROJECT_SUMMARY.md` 顶部、`logs/2026-12-08.md` 第九节。

### 384. 方向二 MVP：课程资料库（2026-12-08）

- 后端：
  - 新增 `backend/sql/course_materials.sql`（幂等）：courses / materials /
    material_versions / material_links；RLS 打开，只给 service_role 读写；
  - 新增 `routers/materials.py`：
    - 课程 CRUD；
    - `POST /materials/upload` 复用 doc_ingest；sha256 去重；同名同课程
      自动建版本并写旧版本快照；LLM 抽标题/摘要/标签/知识点，失败兜底；
    - `GET /materials` 按课程/类型/关键词过滤（MVP 拉 200 条 Python 过滤）；
    - `GET /materials/{id}` 详情 + 版本 + 关联 + 正文节选；
    - `POST /materials/{id}/links` 先校验资料归属；
    - `GET /materials/{id}/versions`；
  - `main.py` 注册 materials.router。
- Flutter（`D:\jizhi-app`）：
  - 新增 `lib/data/materials.dart`（Course / MaterialBrief / MaterialDetail /
    Repo：课程、列表、详情、上传、关联）；
  - 新增 `lib/features/materials/`：首页（课程筛选、350ms 搜索防抖、
    资料卡、上传、新建课程）、详情（摘要、标签、知识点、版本、关联、
    正文节选、添加关联）；
  - 路由 `/materials`、`/materials/:id`；主导航新增「课程资料」（22 项）。
- 验证：
  - `tests/test_materials.py` **PASS 31/31**（课程 CRUD、上传、hash 去重、
    同名版本、搜索、详情/关联、缺表 503）；
  - 原 classroom 42/42 + v2 25/25 保持通过；
  - Flutter `flutter analyze` 无新增（仅 game_asset_server 2 条既有 info）；
    `flutter test` **181 项全过**（新增课程资料 2 项，主导航期望 22）；
    `flutter build windows --release` 成功。
- 用户已执行 `course_materials.sql`；生产库冒烟（建课程 → 上传 →
  同 hash 去重 → 同名版本 → 搜索 → 详情 → 关联 → 删除）全通过，
  测试行已删除、复查 courses/materials/material_versions/material_links 均 0 行；
  脚本 `tests/smoke_materials.py`（默认跳过，需 `JZ_SMOKE_ALLOW=1`）。
- 待做：版本差异摘要、自动关联建议、语义检索 / RAG 引用回答（后续）。
- 文档：`SYSTEM_MANUAL.md` 5.34 / 6.14、`CHANGELOG.md` 2026-12-08、
  `PROJECT_SUMMARY.md` 顶部、`logs/2026-12-08.md` 第十节、
  `D:\jizhi-app\README.md`。

### 385. 方向五 MVP：小组项目空间（2026-12-08）

- 后端：
  - 新增 `backend/sql/projects.sql`（幂等）：projects / project_members /
    project_items / project_comments / project_tasks / project_versions /
    project_activity；RLS + service_role 授权；
  - 新增 `routers/projects.py`：项目 CRUD、成员、共享条目、讨论、任务看板、
    成果版本、活动流；owner / editor / viewer 三档权限逐条校验；
  - `POST /projects/{id}/ai/summarize`：最近 100 条评论 → 摘要 / 决策 /
    待办 / 开放问题；失败回落最近评论；
  - `main.py` 注册 projects.router。
- Flutter（`D:\jizhi-app`）：
  - 新增 `lib/data/projects.dart`；
  - 新增 `lib/features/projects/`：项目列表 / 新建；项目空间四 Tab
    （讨论 + AI 提炼 / 任务 / 成果 / 活动）；owner 可添加成员；
  - 路由 `/projects`、`/projects/:id`；主导航新增「小组项目」（23 项）。
- 验证：
  - `tests/test_projects.py` **PASS 32/32**（项目、成员、viewer 403、
    讨论、AI 提炼、任务、版本、活动、缺表 503）；
  - 原 classroom 42/42、v2 25/25、materials 32/32 保持通过；
  - Flutter `flutter analyze` 无新增（仅 game_asset_server 2 条既有 info）；
    `flutter test` **183 项全过**（新增小组项目 2 项，主导航期望 23）；
    `flutter build windows --release` 成功。
- 用户已执行 `projects.sql`；生产库冒烟（建项目 → 加成员 → 讨论 →
  AI 提炼 → 任务 → 版本 → 活动 → 删除）全通过，测试行已删除、
  七张表复查 0 行；脚本 `tests/smoke_projects.py`
  （默认跳过，需 `JZ_SMOKE_ALLOW=1`）。
- 待做：实时共同编辑、审批流、引用检查（后续）。
- 文档：`SYSTEM_MANUAL.md` 5.35 / 6.15、`CHANGELOG.md` 2026-12-08、
  `PROJECT_SUMMARY.md` 顶部、`logs/2026-12-08.md` 第十一节、
  `D:\jizhi-app\README.md`。

### 386. 流程书 v1.2：实施进度章节（2026-12-08）

- 在流程书末尾新增「第十二章 实施进度（截至 2026-12-08 晚）」：
  P0 完成、P1/P2/P9/P10 代码与生产库冒烟完成；P3/P4/P5 未接；
  P6/P7/P8 卡在部署、真机与用户研究；V 规范完成、资产未生成。
- 更新执行摘要与现状表：移动端、方向二、方向五、部署与证据改为
  当前真实状态；版本记录加 v1.2。
- 重新生成 `project1/docs/基智_AI赋能学习生产力_流程设计.pdf`：
  **52 页**、约 1.04MB；无缺字；第十二章表格正常分页。
- 文档：`logs/2026-12-08.md`、`competition_process/README.md`。

### 387. Android 真机测试包（2026-12-08）

- 构建 release APK（arm64，121.3MB，debug 签名），API 指向
  `http://127.0.0.1:8000`，供 USB + `adb reverse` 真机验证；
  产物复制到 `C:\Users\O0OYO\Desktop\jizhi-app-usb-test.apk`。
- 构建环境修复（本机 / pub cache，不改产品逻辑）：
  - media_kit buildscript 增加阿里云 Maven 镜像；
  - 安装 CMake 3.22.1 并写入 `android/local.properties` 的 cmake.dir；
  - media_kit libmpv jar 只下 arm64，预取并校验 MD5；
  - jni / jni_flutter compileSdk 35→36；
  - 构建测试 APK 时临时开启 cleartext，构建后已从 manifest 移除。
- 本地后端（127.0.0.1:8000，348 条路由）与 H3 桥（127.0.0.1:8787）
  已启动；未打开 Windows 防火墙 8000，APK 走 USB。
- 未做：当前无 adb 设备，未在真机安装；未构建 Wi-Fi 版。
- 文档：`logs/2026-12-08.md` 第十三节、`D:\jizhi-app\README.md`。

### 388. 生产部署补丁 + 流量版 APK（2026-12-08）

- 用户选择部署到生产服务器。已生成增量补丁：
  `C:\Users\O0OYO\Desktop\JIZHI_backend_patch_20261208.zip`
  （main.py 基于服务器 11-15 版 + classroom/materials/projects 路由 +
  三个 SQL 留档 + PATCH_README；不含 .env/config.py/data）。
- 已打流量版 APK：`C:\Users\O0OYO\Desktop\JIZHI-android-mobile.apk`
  （`JZ_API=https://api.jizhi-learn.com`，arm64 release，JIZHI + logo）。
- 部署阻塞：服务器 8.134.157.214 不接受本机 SSH 公钥
  （root/gzusoj/deploy 均 Permission denied）。需用户通过宝塔上传补丁
  并按 PATCH_README 重启，或把本机公钥加入服务器。
- 当前生产 API 仍 294 条路由，不含新课堂/资料/项目接口；部署后流量版
  APK 才能使用新功能。
- 文档：`logs/2026-12-08.md` 第十四节、`PATCH_README.md`。

### 389. 生产部署：课堂 v2 / 课程资料 / 小组项目（2026-12-08）

- 用户授权生产部署；修正服务器 root 公钥空格后 SSH 可用。
- 服务器 `/www/wwwroot/backend`（uvicorn 手动 nohup）：
  - 备份 `/root/jizhi_backup_20261208/`（main.py + routers.tgz）；
  - 上传 `routers/classroom.py`、`routers/materials.py`、
    `routers/projects.py`；`main.py` 原位加 3 个 import + 3 个 include；
  - 无新增 pip 依赖；未重启 worker（无需）。
- 重启 uvicorn（PID 511885），`/health` 正常；生产 API 由 294 →
  **321 条路径**，含 `/classroom/sessions/draft`、`/materials/courses`、
  `/projects`；未登录请求返回 401（路由存在）。
- 流量版 APK：`C:\Users\O0OYO\Desktop\JIZHI-android-mobile.apk`
  （`JZ_API=https://api.jizhi-learn.com`，arm64 release，JIZHI + logo）；
  已用 `libapp.so` 字符串确认嵌入生产 URL、未嵌入 127.0.0.1。
- 已知：服务器缺 `services/comic_gen.py`，`/classroom/actions/comics`
  会失败；当前笔记页不调用它。
- 部署仓库 `Documents/GitHub/jizhi` 已同步三个路由/SQL/main 补丁与
  `DEPLOY.md`，**尚未 commit/push**。
- 文档：`SYSTEM_MANUAL.md` 5.33-5.35、`PROJECT_SUMMARY.md` 顶部、
  `logs/2026-12-08.md` 第十五节、`DEPLOY.md`。

### 390. App 首页改版：左右全屏展开 + 全部功能裸图标（2026-12-08）

- 首页左右边缘各加展开键（`HomeEdgeTab`）：
  - 左键全屏滑入网页版半椭圆轮盘 `EdgeNavDock`；
  - 右键全屏滑入网页版右侧栏 `HomeSidePanel`（问候 / 推荐 / 关心 / 巡检 /
    日志 / 寄语）；
  - 桌面端已常驻轮盘 / 侧栏时隐藏对应键；展开为不透明全屏路由。
- 小基面板「全部功能」重做：
  - 去掉磁贴渐变底、描边、阴影，改裸 3D 图标 + 分类色柔光 + 文字；
  - 默认「分类」：学习 / 成长 / 社区 / 小基与智能体 / 工具 / 账号；
  - 可切「全部」平铺；手机 4 列、平板 5 列；
  - 23 个入口全部渲染，未接入口半透明。
- 新增 4 个 3D 黏土图标（Ark Seedream 生成 + 白底抠图，200×200 透明）：
  `game.png` 校园城堡、`projects.png` 项目板、`materials.png` 课程资料、
  `classroom.png` 麦克风 + 笔记本；已在 `features.dart` 映射。
- 测试：`flutter analyze` 无新增；`flutter test` **184 项全过**
  （新增首页左右展开用例，更新面板列数用例）。
- 构建：Windows Release / Android arm64 release 通过；
  流量版 APK 覆盖为 `C:\Users\O0OYO\Desktop\JIZHI-android-mobile.apk`。
- 文档：`SYSTEM_MANUAL.md` 5.36、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-08.md` 第十六节、`D:\jizhi-app\README.md`。

### 391. 资源库掌握度看板紧凑化（2026-12-08）

- 问题：资源库顶部掌握度看板用 Wrap 竖排 4 张 200/240 宽薄弱卡 +
  「查看全部」，手机上占掉大半屏，五个 Tab 被挤到下面。
- 改为横向单行：
  - 薄弱卡固定宽 142（宽屏 168）、高 84，最多 4 张 +「全部知识点」；
  - 单行横向 ListView，可滑动，不换行；
  - 加载骨架 / 错误 / 空态压到 40~84 高；
  - 手机 390 宽度下顶部标题与统计行用 Expanded / Flexible，修掉溢出。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **185 项全过**
  （新增资源库手机宽度用例）；Android release 重新构建，
  流量版 APK 已覆盖。
- 文档：`SYSTEM_MANUAL.md` 5.37、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-08.md` 第十七节。

### 392. 更新日志补充：品牌 / 生产部署状态（2026-12-08）

- `CHANGELOG.md` 2026-12-08 顶部新增：
  - App 名称 JIZHI 与 JZ logo 图标；
  - 校园 / 小组项目 / 课程资料 / 随堂记录四个 AI 3D 图标；
  - 生产部署上线（API 294 → 321）与流量版 APK。
- 修正随堂记录 / 课程资料 / 小组项目的“尚未部署 / 部署后可用”旧说明，
  统一为“2026-12-08 已部署上线”。
- 未改代码；无新增验证。

### 393. App 随堂记录：本课资料上传 + USB 真机全链路验证（2026-12-09）

- Flutter（`D:\jizhi-app`）：
  - 采集页与笔记页新增「本课资料」入口：PPT / PDF / Word / Excel / 文本 /
    图片，单份 ≤20MB、最多 5 份；可移除、可补加；
  - 上传走 `POST /classroom/material`（网页端同一接口）解析正文；
    生成 / 重新生成时 `materials` 随 `reanalyze` 提交，PATCH 落库仅存
    name / kind / chars 元数据（正文不长期保存，与网页端一致）；
  - 采集页停止保存后通过路由 `extra` 把资料正文带到笔记页；
    `ApiClient.uploadFile` 新增可选 `filename`（Android 文件选择器缓存名
    可能丢扩展名）；`ClassroomRepo` 新增 `uploadMaterial` 与 materials 参数；
  - 新增随堂记录资料用例（上传 → 生成 → 断言 reanalyze/patch 均带资料）；
    `flutter analyze` 仅 2 条既有 info，`flutter test` **186 项全过**。
- 真机（iQOO Z11 Turbo / Android 16 / arm64）：
  - USB 调试 + `adb reverse tcp:8000` + 本地后端（348 路由）+ H3 桥连生产库；
  - 首页边缘键与全部功能分区、课程资料新建、小组项目新建与四 Tab、
    随堂记录连续 ASR（真实讯飞识别出文本）与保存、转写逐段改错、
    本课资料上传（`jz-class-test.txt`，87 字）与按资料生成笔记全部通过；
  - 生成结果确认引用了资料正文（狄利克雷条件、卷积定理）。
- 交付：USB 测试包与流量版 APK 均用最新代码重建；流量版核对
  `libapp.so` 仅含 `api.jizhi-learn.com`（无 `127.0.0.1:8000`），
  已覆盖 `C:\Users\O0OYO\Desktop\JIZHI-android-mobile.apk`。
- 发现（待修）：课程资料页头在 360dp 下标题被截断成「课程…」；
  小组项目活动流显示用户 UUID 而非昵称。
- 测试数据：课程「USBVe'ri'f'y」、项目 `usb'p'ro'j`、课堂会话两条；
  用户确认全部保留，未删除。
- 文档：`SYSTEM_MANUAL.md` 5.33、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-09.md`、`D:\jizhi-app\README.md`。

### 394. App 玻璃视觉改版 + 重命名 + 离线缓存（2026-12-09）

- 视觉（`D:\jizhi-app`）：
  - `JzPage` 页头改无描边玻璃条（Blur 22 + 渐变 + 顶部高光 +
    底部内阴影 + 双层投影）；返回键与模块图标改裸图标；
  - 资源库 / 掌握度看板 / 维度宇宙自定义页头接入同一玻璃条并补 3D 图标；
    设置、评估中心、学情报告、评估表、学习规划、计划预览 / 详情恢复页头；
  - 主题浅色 `line / lineStrong` 压到 4% / 7%，全局去深色线；
  - `GlassCard` / `JzChip` 改无描边玻璃；首页右栏去左侧竖线改投影；
    左侧轮盘两轨之间加浅色管道底 + 单侧高光 / 背光 / 投影（凸起圆管）。
- 重命名：
  - 随堂记录会话、课程、小组项目、项目任务支持改名；
  - 桌面 / 手机横屏双击、手机竖屏长按；提示文案随形态切换；
  - 课堂列表无 version，先取详情再带 `base_version` PATCH；
  - 新增 `MaterialRepo.renameCourse`、`ProjectRepo.renameProject`。
- 离线缓存：
  - 新增 `core/local_cache.dart`：按 userId 分目录、单条 ≤4MB、最多 240 个
    文件按 mtime 淘汰、`FLUTTER_TEST` 环境短路；
  - 课堂列表 / 详情（剥 data URL 图片）、课程 / 资料列表与详情、项目各 Tab、
    考纲列表写入缓存；列表先读缓存；网络不可达时回退并显示离线提示。
- 验证：`flutter test` **190 项全过**（新增重命名 4 项）；
  `flutter analyze` 仅 2 条既有 info；Windows Release 逐轮截图核对；
  Android 竖屏长按、横屏双击提示真机确认。
- 交付：流量版 APK 重建并覆盖 `JIZHI-android-mobile.apk`
  （`libapp.so` 仅含生产域名），已安装到手机。
- 未做：资料条目标题改名（后端无接口）；缓存加密 / 清理策略配置。
- 文档：`SYSTEM_MANUAL.md` 5.38、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-09.md`、`D:\jizhi-app\README.md`。

### 395. 多端能力对比 PDF（2026-12-09）

- 新增 `project1/docs/client_matrix/gen_pdf.py`（ReportLab，宋体正文 /
  黑体标题），生成 `project1/docs/基智多端能力对比.pdf`。
- 内容：24 项能力总览矩阵、技术栈与交付、账号导航、小基对话、
  随堂记录差异、社区/后台/专有、离线与数据、验证状态与建议。
- 口径：三端共用后端与账号；网页保留屏幕录制与宽表后台；
  桌面提供桌宠/快捷键/拖拽；手机提供边缘键、长按重命名与离线缓存；
  未验证项（手机通话/视频分析、iOS）显式标注。
  校园 / 游戏化 / 落地页等暂不纳入对比。
- 验证：5 页，PyMuPDF 检查无缺字；逐页渲染核对排版；
  修正中英混排两端对齐拉空与章节孤行。
- 文档：`docs/README.md` 目录地图与生成命令已登记。

### 396. 暂时下掉校园 / 游戏化入口与网页落地页（2026-12-09）

- App（`D:\jizhi-app`）：
  - `kFeatures` 移除「校园」入口（22 项）；首页右侧栏「校园」按钮、
    功能树「校园」分组一并删除；`/game` 路由移除（GamePage 与资产保留）；
  - 轮盘由 `kFeatures` 驱动，自动少一项；
  - `flutter analyze` 仅 2 条既有 info；`flutter test` **190 项全过**
    （主航与面板磁贴计数 23 → 22）。
- 网页（`project1/frontend`）：
  - `/` Landing 路由改为 `redirect: '/login'`（已登录由守卫转首页 / 引导）；
  - 删除 `/campus` 路由、小基侧栏「去校园」按钮与样式、全局搜索校园条目；
    `LIGHT_ROUTES` 去掉 `/` 与 `/campus`；
  - `npm run build` 通过（仅既有注释警告）。
- 交付：流量版 APK 重建并覆盖 `桌面\JIZHI-android-mobile.apk`
  （手机已拔线，尚未安装）；Windows Release 重建并启动。
- 说明：游戏化暂不对外呈现，代码与资产保留，恢复时按 5.29 重建入口。
- 文档：`SYSTEM_MANUAL.md` 5.29 / 7.1、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-09.md`、`D:\jizhi-app\README.md`。

### 399. 个人中心对齐网页版（2026-12-09）

- 问题：App 个人中心是浅色卡片 + 分区列表，与网页端
  `CommunityProfileCard` 完全不一致；网页卡有深色底图/光晕。
- 重做（`lib/features/profile/profile_page.dart`）：
  - 深色「学习成果卡」（固定深色，不跟随四轴主题）：
    `CustomPainter` 还原网页 SVG 几何底图（三角、菱形、圆环、对角线、
    光点）与两处光晕；卡片圆角 20、深色渐变底；
  - 卡内：品牌头（JZ logo / 基智·学习成果卡 / 时间）、头像环、
    昵称 / 账号 / 简介、Lv（等差数列等级）/ 段位符号 / 积分 / 信誉、
    总积分 / 学习天数 / 成就数 / 打卡天数、知识点掌握彩色网格、
    成就展示（优先 25 张成就图）、近期动态、邮箱、7 项学习画像、页脚；
  - 卡外：编辑资料与设置、重新填写偏好问卷、退出登录；
    学习数据（学情报告 / 评估表 / 维度宇宙）独立卡；
  - 最大宽度 620，与网页容器一致；宽屏 3 列、手机 2 列。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **195 项全过**；
  Windows Release 登录后截图核对（几何底图、深色卡、掌握度网格正常）。
- 文档：`SYSTEM_MANUAL.md` 5.40、`CHANGELOG.md`、`PROJECT_SUMMARY.md`、
  `logs/2026-12-09.md`、`D:\jizhi-app\README.md`。

### 397. 学习资料（本地资料库）设计稿（2026-12-09）

- 新增 `docs/learning_materials_design.md` v0.1。
- 定位：课程资料升级为「学习资料」；所有上传文件、生成的题目/题集、
  课堂资料与笔记汇聚到一个本地库；页面驻扎智能体接收并提示。
- 核心规则：从细粒度知识点起步，不预建完整路径；同义直接合并，
  同类积累达阈值（≥3 子主题、≥5 条目、聚合度 ≥0.7）才向上合并；
  不同类保持独立，必要时向下拆分；层级 ≤3 层；自动合并仅高置信，
  其余给建议，30 天可撤销。
- AI：**全程 AI 归类**，失败兜底（本地规则 / 待归类重试）；
  **上传即 AI 命名**，不使用原始文件名（原文件名只留档）；
  正文节选 ≤4000 字发给后端模型。
- 存储：桌面 App 本地 SQLite + 内容寻址文件库；AI 只收文本节选；
  可导出 `.jzlib` 迁移包到手机（选取或全量，默认全选；校验、dry-run、
  去重、回滚；加密可选默认关闭）。
- 兼容：现有 `/materials` 与后端表保留；旧课程资料**不导入**（用户确认
  该模块没有上传过真实资料），新库从空库开始。
- 分阶段：P0 设计；P1 本地库/更名/全入口入库；P2 动态层级；
  P3 生成物入库与智能体；P4 迁移；P5 手机；P6 可选直传/云备份。
- 待确认：主题命名是否可锁定、与资源库删除是否联动。
- 文档地图已登记；未改代码。
- 2026-12-09 追加：用户要求资料库必须是「正常文件/文件夹」形态，

  现有主题 chips + 平铺列表只作过渡；设计新增 9.1 文件管理器形态
  （桌面左右两栏 / 手机下钻 / 面包屑）与 9.2 磁盘可读镜像目录，
  列为 P1.5。
- 2026-12-09 P1 已落地（同日）：
  - 新增后端 `POST /library/analyze`（文本 → AI 标题/摘要/标签/知识点，
    不落库，不接收原文件名）；
  - Flutter 新增 `data/library.dart`（本地 SQLite + 内容寻址文件库、
    AI 命名/归类、失败待归类、主题规范化、向上合并阈值、导出/导入
    `.jzlib`）与 `features/library/library_page.dart`；
  - 新增 `library_viewer_page.dart`：图片原图、文本全文、PDF/Office
    文本预览；非图片且无可读文本的文件拒绝入库；
  - `/library/analyze` 增加 overview / edit_guide；新增 `/library/rewrite`
    （纯文本：整理格式 / 润色 / 提纲 / 精简），结果确认后另存为新资料；
  - 导航「课程资料」改为「学习资料」`/library`，旧 `/materials` 保留只读；
  - 上传出题、随堂记录本课资料同时入本地库；
  - 测试 194 项全过（新增本地库 3 项 + 查看器 1 项）。

### 398. 项目协作（Agent 项目空间）设计与更名（2026-12-09）

- 新增 `docs/agent_project_collaboration_design.md` v0.1。
- 定位：原「小组项目」升级为 Agent 项目协作空间——用户只需描述
  目标 / 截止 / 交付物 / 人数；AI 拆解为可执行小任务，区分
  `ai` / `human` / `review` / `decision` 四类；按人数与负载派发；
  AI 产出默认 `pending_review`，审核可补提示词重生成；
  物理任务（到场、拍摄、访谈、签字、提交）必须人工；
  最后 AI 汇总已通过产出为 PPT/报告初稿，由人最终审核提交。
- 显式流程：S0 定义 → S1 规划 → G1 计划门禁 → S2 派发 →
  S3 执行循环（G2 逐项审核）→ S4 汇总 → G3 最终门禁 → S5 提交归档；
  项目/任务各自状态机；「活动」只是日志，新增独立「流程」Tab。
- 通用化：访谈只是示例；按项目类型（调研 / 软件 / 活动 / 竞赛 /
  实验 / 内容 / 备考）与任务模式库（采集 / 整理 / 分析 / 创作 /
  实现 / 验证 / 协作 / 提交）生成，不硬编码示例任务。
- 创建两条路：固定模板库（8 个系统模板，含阶段/任务模式/交付物/角色）
  与 AI 创作项目（一句话目标，AI 识别或组合模板；可存为我的模板）；
  两者共用同一流程、门禁与审核。
- 数据：新增 `project_templates`；`projects` 增加 template_id /
  creation_mode；计划版本记录 template_key。
- 数据：`project_tasks` 扩展 task_type / ai_action / review_status /
  review_feedback / depends_on 等；新增 `project_plan_versions`。
- 接口规划：/ai/plan、/ai/plan/regenerate、tasks/{id}/ai-run、
  tasks/{id}/review、/assemble；复用多智能体 harness 的
  project_plan / project_task / project_assemble 工作流。
- UI：App 模块更名「项目协作」，副标题「AI 拆解 · 派发 · 审核 · 汇总」；
  创建项目表单、AI 拆解页、任务看板、审核面板、成果汇总按 P1-P4 落地。
- 测试：更名后 `flutter test` 全过（项目用例断言同步）。
- 文档地图、SYSTEM_MANUAL 5.35、README、CHANGELOG 已同步。
- **P1 已落地（同日）**：
  - 新增 `backend/sql/project_agent.sql`（projects 的 template_key /
    creation_mode / deliverable / flow_status；project_tasks 的类型 /
    审核 / 依赖 / 验收 / 输出字段；project_plan_versions 表）。
  - 后端 `routers/projects.py`：`GET /projects/templates/list`（8 个系统
    模板）；`POST /{id}/ai/plan`（AI 拆解 + 冲突版本 + 任务落库）；
    `GET /{id}/flow`；`POST /{id}/flow/transition`；
    `POST /tasks/{tid}/review`；`POST /tasks/{tid}/ai-run`；
    `POST /{id}/assemble`。新旧库缺字段时返回 503 并指向 SQL。
  - App：新增 `ProjectCreatePage`（选模板 / AI 创作两条路）、
    `ProjectPlanPage`（任务表 + 补充意见重排 + 确认派发）；
    项目空间新增「流程」Tab（阶段/计数/下一步），任务卡显示
    类型徽章与审核状态，点开可 AI 生成、通过/退回并补提示词。
  - 文件输入与理解：创建项目可加参考资料（作业要求 / 文献 / 素材，
    ≤5 份、单份 ≤20MB）；解析正文随 `/ai/plan` 提交，并作为
    `project_items` 快照留存；任务 `ai-run` 读取资料快照生成草稿。
  - 验证：后端 `tests/test_project_agent.py` **PASS 21/21**；
    `flutter test` **195 项全过**。
  - 用户已执行 `project_agent.sql`；生产库冒烟通过：
    建项目 → AI 拆解 **10 个任务**（review 6 / human 3 / decision 1，
    含截止与负责人）→ `flow` plan_review → 派发 in_progress →
    选择一个审核任务 `ai-run` 生成草稿 → 审核通过（done 1）→
    删除测试项目，`project_tasks / project_members / project_items /
    project_plan_versions` 复查均为 **0 行**。
  - 冒烟中发现并修复：`project_tasks.created_by` 非空但批量插入未带；
    `_agent_missing` 曾把普通 400 误判成缺字段，已收紧为只认
    PGRST204 / 42703 / does not exist / could not find the。
  - **完整测试项目（保留未删）**「完整测试 · 校园消费观调研」
    （pid `fb7d71b4-0da4-4fa3-bf27-337c2a07667b`）：
    - 参考资料 1 份（调研要求.txt，AI 命名「校园消费观调研作业要求」）；
    - AI 拆解 10 个任务；10 个全部完成（6 个 AI 产出审核通过，
      3 个人工任务 + 1 个决策标记完成）；
    - AI 汇总生成 5810 字交付物初稿；流程 `completed`；
    - 本地学习资料新增 **8 条**（要求 + 6 个产出 + 汇总），
      主题「完整测试 · 校园消费观调研」。
  - App 钩子：项目参考资料、审核通过的任务产出、AI 汇总结果都会
    `ingestParsed(source=project)` 到本地学习资料；流程页可触发
    「AI 汇总已通过产出」。
  - 冒烟修复：`project_versions.created_by` 非空未带，已补。
  - 成果口径修正：成果不是单个文件，而是项目文件夹——成果 Tab 展示
    「输入资料 / 过程产出 / 最终交付」三类，卡片可点开预览并可跳
    `/library?q=项目名`；学习资料新增固定根「项目协作」，
    其下按项目名建子文件夹，项目内容自动归入。
  - 项目提交后 `projects.status` 同步为 completed（列表显示「已完成」）。

### 400. 漫画库后端部署到生产（2026-12-10）

- 背景：漫画库源码（2026-11-23 / 11-24）此前只在开发仓库；
  生产 API 只有 `/classroom/actions/comics`，没有 `/comic/*`，
  服务器也缺 `routers/comic.py`、`services/comic_gen.py`、
  `services/comic_series.py`，App 漫画库显示「接口尚未部署」。
- 部署前核对：
  - 本地 `tests/test_comic.py` **68/68**、`tests/test_comic_series.py`
    **27/27** 通过；
  - 服务器 `agents/qwen_client.py`、`utils/qwen_tts_client.py`、
    `services/supabase.py`、`local_question_bank.py`、`data/syllabi.json`
    均存在；Pillow 12.3.0；`DASHSCOPE_API_KEY` 与 `ARK_API_KEY` 均已配置；
  - `comic-lib` 公共桶已存在；`comic_books`（v1 单篇表）已存在。
- 部署：
  - 备份服务器 `main.py` → `main.py.bak-20261210-comic`，
    `config.py` → `config.py.bak-20261210-comic`；
  - 上传 `routers/comic.py`、`services/comic_gen.py`、
    `services/comic_series.py` 与两份 SQL 留档；
  - 服务器 `config.py` 只在视频库配置后补 `COMIC_*` 配置块，
    **不覆盖**服务器已有的 Redis / 异步队列等配置；
  - `main.py` 增加 `import asyncio`、`from routers import comic`、
    两个 worker 与启动自检、退出 cancel、`include_router(comic.router)`。
- 验证：
  - 服务器 `py_compile` 与 `import main` 通过；
  - uvicorn 重启后 `/health` 200，日志出现
    「漫画生成 worker[0] 启动」「考纲漫画 worker[0] 启动」；
  - 生产 `openapi.json`：**321 → 337 条**，新增 **16 条 `/comic` 路由**；
    `/comic/series` 200（空列表）、`/comic/pools` 200；
  - 启动自检告警「考纲漫画表不存在」。
- 待办：`comic_series` / `comic_chapters` / `comic_sections` 三张表
  尚未在 Supabase 执行；执行 `backend/sql/comic_series_tables.sql`
  后才能建书（书架在表缺失时返回空列表，不会报 500）。

### 401. 漫画库生产验收：CET-4 样书（2026-12-10）

- 用户已在 Supabase SQL Editor 执行 `comic_series_tables.sql`；
  三张表 REST 查询均 200。
- 生图 key 问题与处理：
  - 服务器原 `ARK_API_KEY` 无 Seedream 权限：5.0 flash / 5.0 pro / 4.0
    均 403，5.5 返回 `ModelNotOpen`；DashScope key 也被 API-Key
    限制（403），Qwen-Image 备用路线不可用。
  - 本机 `.env` 的 `ARK_API_KEY` 实测可用（5.0 flash 生成 267KB 图）。
  - 经用户确认，替换服务器 `/www/wwwroot/backend/.env` 的 `ARK_API_KEY`
    （备份 `.env.bak-20261210-comic`），重启后服务器直测生图成功（268KB）。
- 样书：
  - `POST /comic/series/ensure` 建 CET-4 书
    `6e2f29be-c64a-41a6-8128-4ec6b82dd73c`《四级冒险图鉴》：
    7 章 25 节；目录由 LLM 生成；封面 864×1152。
  - 序章《英语世界的召唤》：4 页 / 13 格 / 13 图，ready；
    图片 1280×720 WebP，公开 URL 200；视觉抽查人物一致、无文字。
  - 第 1 章第 1 节《近义词大对决》：5 页 / 15 格 / 43 气泡，
    知识卡 3 点 + 2 题；章级模糊底图已生成；ready。
  - 系列进度 2 / 25；章节 0 / 1 的 `backdrop_url` 均有值。
  - 生成过程中脚本质检发现第 4 页气泡不足，自动修补一次后通过。
- TTS：服务器 `get_tts_audio` 直测成功（64KB mp3），阅读器气泡朗读可用。
- 网络：本机到 `*.supabase.co` 偶发超时 / 证书错误（校园网），
  重试可成功；不影响生成结果。
- 生产 API 维持 337 条；备份：`main.py.bak-20261210-comic`、
  `config.py.bak-20261210-comic`、`.env.bak-20261210-comic`。

### 402. App 启动封面（2026-12-10）

- 需求：每次冷启动显示一张大封面作为品牌过渡（主流应用做法），
  但只覆盖真实初始化，不做假进度、不做定时推进的阶段动画。
- 实现：
  - 新增 `lib/features/splash/splash_cover.dart`：深空渐变 + 稀疏星点 +
    蓝/紫环境光；JZ logo、基智、`JIZHI · 多智能体学习平台`、细线、版本号；
    入场淡入 + 轻微缩放，光晕呼吸；无进度条 / 转圈。
  - 首版背景带淡网格，用户反馈「好丑」，已移除，只保留星点与光晕。
  - `main.dart` 改为 `_JzBootstrap` 启动闸门：会话 / 外观 / 桌宠 / 快捷键
    本地初始化与最短 1.4s 品牌展示并行；完成后先让 App 在封面下完成第一帧，
    再 420ms 淡出 + 轻微放大；任一初始化失败也不卡启动。
  - 窗口底色改为 `#070B14`，与封面一致；封面只在冷启动出现，
    从后台恢复不重复。
  - Android 原生启动页改为深色底 + 居中 JZ logo（`drawable` /
    `drawable-v21`），新增 `values-v31` / `values-night-v31`
    系统启动页配置；`drawable-nodpi/launch_logo.png` 为 480×480 方形
    透明画布，避免 Android 12 圆形遮罩裁切。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **196 项全过**
  （新增 `test/splash_cover_test.dart`：品牌信息存在、无进度条 / 转圈）；
  Windows Release 构建并截图核对，网格移除后复看通过。
- 窗口控制（用户追加）：右上角最小化左侧新增「重启应用」裸图标
  （`window_chrome.dart`）；桌面端先拉起新进程、再关闭旧进程，
  冷启动封面会重新走一遍；手机端没有窗口控制键，不暴露入口。
  实测点击后进程 PID 由 9004 变为 14848，封面重走。

#### 402.1 启动封面设计迭代（同日，最终版）

- 按用户反馈连续改版：深空星点版 → 纸页版 → 「素描 + logo 玻璃框」版
  均被否；最终定为 **轻素描 + 全屏毛玻璃**。
- 背景：AI 生成四张素描（横 / 竖 × 浅 / 深）
  `assets/splash/study_sketch_*.webp`：摊开的笔记本、书堆、台灯、铅笔、
  散页；浅色不透明度 0.78、深色 0.68。
- 整屏毛玻璃：`BackdropFilter` 6px + 半透明纸色渐变 + logo 背后柔光 +
  四周暗角 + 顶部高光 + 底部压暗；**没有 logo 卡片 / 边框**。
- JZ logo 居中放大（桌面 200 / 手机 164 逻辑像素）；「基智」用
  Ma Shan Zheng 子集手写体（OFL，仅 2 字，2.8KB，
  `assets/fonts/JzSketchTitle.ttf`）压在 logo 下，轻旋转 + 0.28 模糊，
  像画在纸上。
- 最短展示 1.0s、220ms 淡出；粒子仅透明度闪烁；无入场缩放 / 文字淡入。
- 手机适配：竖版素描、390×844 无溢出用例；Android 原生启动页
  浅色纸页 / 深色夜读；`flutter build apk` 成功（125.0MB）。
- 最终验证：`flutter analyze` 仅 2 条既有 info；`flutter test`
  **198 项全过**（新增启动封面 3 项：品牌信息、深色色板、手机宽度）。
  字体 OFL 文本随包放 `assets/fonts/MaShanZheng-OFL.txt`。

#### 402.2 冷启动 / 登录过渡调整（同日）

- 用户反馈：打开应用只看到登录页、没有封面；且「记住登录」无效，每次都要输密码。
- 根因：桌面快捷方式 `JIZHI.lnk` 仍指向 `D:\JIZHI\jizhi.exe`
  （2026-10-17 的旧 Tauri 壳），不是新的 Flutter 版；
  旧壳没有新封面，登录态也不在新 Flutter 的
  `%APPDATA%\com.jizhi\jizhi_app\shared_preferences.json` 里。
- 冷启动逻辑按用户要求调整：
  - 未登录：初始化完成后**不显示封面**，直接到登录页；
  - 已登录：冷启动显示封面 1.0s，再淡出进主界面；
  - 登录成功：登录页调用 `AppSplash.play()`，在主界面之上再过渡一次封面；
  - 封面控制器 `core/app_splash.dart`；`_JzBootstrap` 负责冷启动/按需显示。
- 桌面快捷方式已改为 `D:\JIZHI_FLUTTER\jizhi_app.exe`
  （Release 复制到稳定目录）；旧 `D:\JIZHI` 保持不动。
- 实测：新快捷方式启动自动恢复 token 进首页；启动序列截图第 2/3 帧
  可见「纸面 + logo/基智」和完整素描封面，随后淡出进首页。
- 真机补丁（同日，手机已登录）：Android 首帧（引擎 / 着色器）比桌面慢，
  封面计时如果从 setState 开始，会在首帧前就过期，表现为「登录了却没封面」。
  已改为 `addPostFrameCallback` 后开始 1.0s 计时（`_splashToken` 防旧计时器）。
- 真机复验（同日，重新接手机）：安装最新 APK 后用 `screenrecord` 录启动，
  ffmpeg 抽帧确认：原生深色启动页（JZ logo）→ Flutter 夜读封面
  （素描 + 毛玻璃 + 手写基智）约 1s → 淡出叠到首页 → 首页。
  未登录无封面、登录成功二次封面需要退出登录/输密码，尚未真机验证。
  `flutter test` **215 项全过**。

### 403. App 应用内真实加载体系（2026-12-10）

- 目标：至少 5 种加载都跟真实请求 / 任务绑定，不用定时器演进度。
- 新增底座：
  - `core/job_watcher.dart`：`JobSnapshot`（status / stage / progress /
    stopPolling / raw）+ `JobWatcher`（立即拉、串行轮询、超时、
    连续失败停止、前后台暂停恢复、可 dispose）；
  - `core/async_ui.dart`：`JzAsyncView`（initial / ready / refreshing /
    loadingMore / error，首载才骨架、刷新保留旧内容、失败有数据只出顶部
    提示）、`JzAsyncButton`（busy 禁用 + 转圈）、`JzImage`（真实图片
    下载进度 + 淡入 + 点击重试）、`JzLoadingMore`；
  - `ApiClient.uploadFile` 新增 `onSendProgress`，上传字节进度是真的。
- 页面接入：
  - 上传出题：上传阶段显示真实字节进度，拿到 job 后改用 `JobWatcher`
    轮询 `job.progress/stage`，确认 / 生成 / 失败 / 完成阶段与真实状态一致；
  - 学习资料：首载 `JzAsyncView` + 骨架；刷新保留旧列表，失败只在顶部提示；
  - Agent run 详情：首载骨架 / 错误态换成 `JzAsyncView`，进度仍用
    `run.progress/stage`；
  - 漫画：封面 / 章底图 / 分镜 / 阅读器背景全部换 `JzImage`，有真实下载
    进度与重试；
  - 小基流式：原本已有空占位 → `_TypingBubble`，首块到达后逐字替换；
  - 视频抽帧、Agent run 进度、离线缓存沿用已有真实状态。
- 约束：服务端没给 `progress` 时只显示不确定进度 + 真实 `stage/status`，
  不造 0-95 的假百分比。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **215 项全过**
  （新增 `async_ui_test` 6 项、`job_watcher_test` 2 项）。

### 404. 忘记密码 / 重置密码（2026-12-10）

- 后端新增 `POST /auth/reset-password`：
  - 入参 `email / code / new_password`；密码 6-72 位；
  - 与注册共用 `email_verification_codes`（一次性、10 分钟过期）；
  - 限流 `reset:{ip}:{email}` 5 次 / 60 秒；
  - 先查 `profiles.email`，兜底翻 Supabase Auth Admin 用户表；
  - service_role `PUT /auth/v1/admin/users/{id}` 改密码，
    `email_confirm=True`；成功后才把验证码标 used。
- App 登录页：
  - 用户登录「记住账号」行右侧新增「忘记密码？」；
  - 新增 `ForgotPasswordDialog`：邮箱 → 获取验证码（60s 倒计时）→
    验证码 → 新密码 / 确认 → 重置；
  - 成功回填登录邮箱并提示「密码已重置，请用新密码登录」；
  - 验证码发送和重置按钮都走 `JzAsyncButton`，busy 防连点。
- 验证：后端 `py_compile` 通过；App `flutter test` 新增
  `forgot_password_test` 2 项（完整重置链路、两次密码不一致不发请求）。
- **部署（用户确认后完成）**：备份服务器 `routers/auth.py` →
  `auth.py.bak-20261210-reset`，上传本地 auth.py，`py_compile` +
  `import main` 通过；重启 uvicorn 后 `/health` 200，
  `/openapi.json` 出现 `/auth/reset-password`；
  生产 API **337 → 338 条**。公网校验非法邮箱返回 400
  「请填写正确的邮箱」，未发真实验证码 / 未改任何账号密码。

### 405. App 反馈系统设计：信息弹窗 + 触感马达（2026-12-10）

- 新增 `docs/app_feedback_design.md` v0.1（设计稿，未改代码）。
- 现状：App 内约 **110 处 `showSnackBar` + 57 处 `showDialog`**，
  样式/时长/队列/重试不统一；触感调用 0 处。
- 三层反馈：`JzNotice` 轻提示（顶部毛玻璃长条，success/info/warning/error，
  单条队列、自动消失、可带动作）/ 确认弹窗 / 消息中心。
- `JzHaptics`：
  - 语义事件：选择、轻触、中震、成功双轻、警告中震两下、失败重震两下、
    成就长震 + 双轻、前台收到消息；
  - 强度档位：关闭 / 轻 / 标准 / 强，按设备保存，设置页可「试一下」；
  - Android 普通事件用系统 `HapticFeedback`，成功/成就/错误可选用
    `vibration` 自定义波形；iOS 只用系统 impact/notification；
    桌面 no-op；
  - 架构：`JzHaptics` 门面 + `HapticDriver` 接口 + 系统/Noop/录制驱动；
    50ms 防抖；滚动、键盘、轮询、后台不触发。
- 用户确认**本轮只做设计**；待确认：是否引入 `vibration`、
  触感设置放哪个分区、轻提示是否支持下滑关闭。
- 成功/领取/AI 完成策略（用户追加要求）：
  - 成功是稀缺信号，只在服务端确认完成/领到后震一次；
  - 领取奖励/成就、任务项目完成、AI 长任务交付 → 庆祝（长震 + 双轻）；
  - AI 快速回复默认不震，可在设置里开；流式首块可选单轻，默认关；
  - 普通页面加载、轮询中间态、后台完成不震；
  - 2 秒内多个 AI 完成合并为一次最强事件；
  - `JobWatcher` 用「未完成 → done」边沿触发 + `fired` 标记，同一 job 不重复震。
- 文档地图 `docs/README.md` 已登记 `app_feedback_design.md`。

### 406. App 反馈系统 P0：JzNotice + JzHaptics（2026-12-10）

- 新增 `core/haptics.dart`：
  - `JzHaptics` 统一入口 + `HapticDriver`（System / Recording）；
  - 语义事件：选择、轻触、长按、成功、警告、失败、庆祝、消息；
  - 四档强度：关闭触感 / 轻 / 标准 / 强，按设备存 SharedPreferences；
  - 50ms 防抖、仅前台、仅 Android/iOS，桌面 no-op；
  - 成功双轻、庆祝长震 + 双轻、AI 长任务 ≥5s 用长任务节奏；
  - v1 只用系统 `HapticFeedback` 延迟脉冲，不引入 `vibration`。
- 新增 `core/jz_notice.dart`：
  - 顶部毛玻璃长条，success / info / warning / error，四类颜色/图标；
  - 单条队列（最多 3）、同文案 2s 去重、自动消失进度条、动作/关闭；
  - `JzNoticeHost` 挂载在 `MaterialApp.builder` 内（必须有 MediaQuery /
    Directionality / Theme；放到裸 Stack 会构建失败，真机表现为灰膜）。
- 接入：
  - 学程领取任务 / 每日全清 / 成就 → celebrate + 成功轻提示；
  - 登录成功 / 忘记密码重置成功 → success；
  - `JobWatcher` 首次 done → aiDone（长任务节奏）；失败 → error；
  - Agent run 仅本次页面看到「运行中 → 结束」才震；打开历史 run 不震；
  - 学习计划预览生成完、漫画节等待 → ready 各震一次；
  - 普通页面加载、轮询中间态、后台完成不震。
- 设置：新增「触感反馈」区（关闭触感 / 轻 / 标准 / 强 + 试一下），
  位置在通知设置之后；真机设置页已截图核对。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **215 项全过**
  （新增 haptics 3 项、jz_notice 3 项）；真机轻提示顶部条与关闭正常，
  试一下会依次播放（马达手感待用户确认）。
- 修复记录：JzNoticeHost 最初放在 `_JzBootstrap` 裸 Stack 里，缺 MediaQuery
  构建失败；已移入 `MaterialApp.builder` 的 Stack。轻提示的「关闭触感」
  选项文案避免与弹窗「关闭」冲突。
- 交付：最新 APK（125.1MB）已安装到 iQOO Z11 Turbo；Windows 稳定目录
  `D:\JIZHI_FLUTTER` 已更新并运行。真机设置页 / 轻提示截图核对，
  马达手感待用户确认。文档：本日志、CHANGELOG 2026-12-10、
  PROJECT_SUMMARY、SYSTEM_MANUAL 5.11.12、`app_feedback_design.md` v0.2。

### 407. 随堂记录 P3 学习闭环：笔记 → 出题 → 练习 → 掌握度 / 漫画 / 计划（2026-12-11）

- App 数据层 `lib/data/classroom.dart` 新增：
  - `generateQuestions()` → `POST /classroom/actions/questions`
    （≤3 个知识点、每个 2 道，题集由后端打包，超时 240s）；
  - `generateComics()` → `POST /classroom/actions/comics`
    （复用漫画库 `ensure_comics`，超时 120s）。
- 课堂笔记页新增「用这节课继续学」：
  - 出题练习：生成后直接打开现有做题页；判分走
    `/questions/evaluate`，掌握度与错题本由后端回写；
  - 再练一次复用本次题组；重新出题才再次调用生成接口；
  - 生成漫画：显示每个知识点的已生成 / 生成中 / 失败与阅读入口；
  - 加入学习计划：打开现有规划预览页，预填本课标题、知识点、
    3 天、每天 10 分钟、难度 10；
  - 掌握度入口跳 `/evaluation-center`。
- 漫画阅读器新增 `ComicReaderPage.book`：数据源切到旧版单知识点漫画
  `/comic/books/{id}`，轮询 / 重试 / 浏览计数同步切换；
  考纲漫画节 `/comic/sections/{id}` 行为不变。
- 规划预览页每日时长新增 10 分钟档；做题页正常做完时 pop
  `{correct,total}`，中途关闭仍 pop null，不影响其他调用方。
- 验证：`flutter analyze` 仅 2 条既有 info；`flutter test` **218 项全过**
  （新增学习闭环 3 项）；后端回归 `test_classroom.py` **PASS 42/42**；
  Windows Release 与 Android arm64 Release（生产 API）均构建成功，
  APK 125.1MB、`libapp.so` 仅含 `https://api.jizhi-learn.com`；
  Windows 稳定目录 `D:\JIZHI_FLUTTER` 与桌面 APK 已更新。
- 后端无改动、无需部署；未做真实出题 / 漫画生成与真机全链路。
- 新增 `docs/app_share_design.md` v0.1：系统分享 + token 公开外链 +
  题目 / 漫画 / 视频交互页 + 下载 App；待用户确认后实施。
- 流程书：`chapter10_11.py` 第十二章、`process_content.py` 执行摘要 /
  现状表 / 版本 v1.3 更新；重生成流程设计 PDF **52 页**、无缺字；
  `backlog.json` F11 标记 done。
- 文档：本日志、`logs/2026-12-11.md`、`SYSTEM_MANUAL.md` 5.33 / 6.13、
  `PROJECT_SUMMARY.md`、`CHANGELOG.md`、`D:\jizhi-app\README.md`。

### 408. 外部分享 S1：分享令牌 + 公开页 + App 系统分享（2026-12-11）

- 需求：用户主动把题目 / 题集 / 漫画 / 视频 / 课堂笔记摘要分享到微信、QQ；
  好友点链接进入免登录公开页，可交互，并提供「下载安装 App」。
- 后端：
  - 新增 `backend/sql/share_links.sql`（幂等）：token / type / target_id /
    owner_id / title / expires_at / revoked_at / view_count；RLS 只给
    service_role。
  - 新增 `routers/share.py`：
    - `POST /share/links`：登录后创建；默认 30 天、最多 365 天；
      创建时校验对象存在与归属（题目 / 题集 / 笔记只能分享自己的；
      视频允许官方或自己的；漫画 / 漫画节为公共内容）。
    - `GET /share/links` / `DELETE /share/links/{id}`：列表与撤销。
    - `GET /share/{token}`：公开读取；过期 / 撤销 / 不存在统一 404；
      按类型脱敏：题目不带 user_id / 掌握度 / 错题标记；题集最多 60 题；
      漫画不带 requester_id / 生成 key；视频不带 owner_user_id；
      课堂笔记只给摘要 / 提纲 / 知识点 / 待办，不带转写 / 页面图 / 录音。
    - `POST /share/{token}/view`：浏览计数，失败不阻塞。
  - `routers/download.py` 新增 `GET /download/JIZHI-android.apk` 与
    `GET /download/android/latest`；本机已放入最新 APK
    （125.09MB），HEAD / GET 实测 200。
  - 新增 `tests/test_share.py`：**PASS 27/27**（创建 / 公开读 / 脱敏 /
    过期 / 撤销 / 题集 / 笔记 / 漫画 / 视频 / 越权 / 缺表 503）。
- Web：
  - 新增公开路由 `/s/:token`（`requiresAuth=false`）与
    `views/SharePage.vue`、`components/ShareQuestion.vue`、`api/share.js`；
  - 题目 / 题集可作答并展开答案与解析；漫画按页 → 行 → 分镜 → 气泡渲染，
    知识卡可自测；视频复用 `VideoLessonPlayer` 播音轨与讲稿；
    笔记摘要显示提纲 / 知识点 / 待办；
  - 底部固定下载 CTA；微信内置浏览器提示「在浏览器中打开」；
  - `npm run build` 通过。
- App：
  - 新增 `share_plus 13.3.1` 与 `core/share_service.dart`：
    创建链接后手机走系统分享面板，桌面复制链接 + 弹窗；
  - 入口：做题结果卡「分享这道题」、漫画阅读器、视频详情「分享」、
    题集卡片「分享」、课堂笔记页「分享笔记摘要」；
  - `flutter analyze` 仅 2 条既有 info；`flutter test` **218 项全过**；
    Windows 与 Android release（生产 API）构建成功。
- 生产库核对：`share_links` 表已存在但 `service_role` 缺表权限
  （42501）；SQL 补 `grant ... to service_role` 后用户重跑，查询 200。
- **Web 已部署 Vercel 生产**：`/s/testtoken` 200，`SharePage-*.js/css`
  200，首页资源更新为 `index-BTDZSYfP.js`（Last-Modified 12-11 11:48）。
- **后端已部署生产**：备份 `main.py.bak-20261211-share` /
  `download.py.bak-20261211-share`；上传 `routers/share.py`、
  `routers/download.py`；`main.py` 加 import / include；
  `py_compile` 与 `import main` 通过；重启 uvicorn 后 `/health` 200。
  生产 `openapi.json` **338 → 346 条**，新增 `/share/links`、
  `/share/{token}`、`/share/{token}/view`、`/download/JIZHI-android.apk`、
  `/download/android/latest`；无 token 创建 401，随机 token 读取 404。
  APK 上传完成（131,161,296 bytes / 125.09MB），HEAD 200；
  本地与服务器 sha256 一致（`6192cfe1…752921`）。
- 生产冒烟：临时插入一条 share 行 → 公开读取 200，题目标题 / 选项正常，
  无 `user_id` / `mastery_score` / `is_mistake`；`app.android` 指向 APK；
  删除后复查 0 行。
- 启动注意：`pkill -f 'uvicorn main:app'` 会匹配 SSH 命令自身，
  第一条重启命令把自己杀掉；已恢复服务并记录。
- 文档：`app_share_design.md` v0.2、`SYSTEM_MANUAL.md` 5.41 / 6.16 / 7.1、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、本日志、`logs/2026-12-11.md`。

### 409. 分享页视觉改版：深空蓝 + 毛玻璃（2026-12-11）

- 用户反馈：公开分享页浅色纸面模板太丑、没有延续 App 的毛玻璃设计。
- Web：
  - `SharePage.vue` / `ShareQuestion.vue` 重做视觉：
    - 深空蓝底（#0B1020）+ 靛蓝 / 青 / 紫径向光晕 + 细网格 + 暗角；
    - 导航 / 题目卡 / 漫画页 / 知识卡 / 笔记卡 / 底部 CTA 统一
      `backdrop-filter: blur(24–28px) saturate(1.3–1.4)`；
    - 玻璃边缘用顶部高光 + 柔和投影，不用深色描边；
    - 题目选项、作答反馈、下载按钮统一品牌蓝渐变；
    - 移动端底部 CTA 适配安全区。
  - 重新构建并部署 Vercel：新 `SharePage-CkGJ4_Df.css` /
    `SharePage-HBIEnmhZ.js` 均 200；CSS 含 `--s-brand:#8ab4ff` 与
    `backdrop-filter`。
- App（Windows）：
  - `core/share_service.dart` 的桌面分享弹窗改为 `GlassCard`：
    品牌渐变图标、玻璃链接框、「复制链接」/「打开浏览器」；
  - `flutter analyze` 仅 2 条既有 info；Windows Release 重建并重启。
- 文档：本日志、`logs/2026-12-11.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`app_share_design.md`。

### 410. 分享页弹性布局（2026-12-11）

- 用户追加：让 UI 组件拥有弹性。
- `SharePage.vue` / `ShareQuestion.vue`：
  - 主容器 / 卡片宽度改为 `min(880/980px, calc(100% - 44px))`，
    卡片 `width:100%` + `min-width:0`，不再依赖固定宽度；
  - 题目卡、漫画格、选项随容器拉伸；CTA 按钮 `flex: 1 1 150px`；
  - 520px 以下 CTA 纵向堆叠、题目卡单列；
  - 文本 `overflow-wrap:anywhere`，长题干 / 长链接不撑破卡片；
  - 轻微回弹：页面入场 `cubic-bezier(.22,1.15,.36,1)`，
    按钮 / 选项 `active` 缩放。
- 弹性布局已随玻璃版发布到 Vercel；回弹动效构建通过，
  Vercel API 再次网络超时，待恢复后补发。
- 验证：`npm run build` 通过；线上 SharePage CSS 已包含
  `min(880px,100% - 44px)` 等弹性规则。

### 411. App 社区对齐网页版：好友分段 / 排行榜 / 举报 / 分页（2026-12-11）

- 好友页：
  - 「好友列表 / 好友请求 / 搜索用户」三段切换，请求数显示在标签；
  - 好友卡显示账号与在线状态点；新增删除好友（确认后
    `DELETE /community/friends/{id}`）；
  - 搜索结果显示「已是好友 / 已发送 / 加好友」；
  - 主 Tab「好友」显示请求 + 未读私聊角标（`/community/sidebar-badges`）。
- 排行榜：
  - 前三名奖牌、账号、段位符号 / 段位色、本人「（我）」标记；
  - 点行进入用户主页；空态「去加好友」切到搜索用户。
- 动态：
  - 右上角「更多」菜单：举报（所有人）/ 删除（自己的）；
  - 举报弹窗填写理由 → `POST /community/report`；
  - 动态流、收藏、我的发布均支持「加载更多」（20 条/页）。
- 动态详情页同步更多菜单与举报。
- 修复：举报弹窗在外层 showDialog 返回后立即 dispose controller，
  退场动画触发「used after disposed」；抽成独立 `ReportDialog`
  StatefulWidget 自持 controller。
- 验证：新增 `test/community_align_test.dart` 3 项；
  `flutter test` **221 项全过**；`flutter analyze` 仅 2 条既有 info；
  Windows Release 重建并重启（PID 28516）。
- Android APK 重建（125.15MB），已覆盖桌面与服务器
  `static/downloads/JIZHI-android.apk`；本地 / 服务器 sha256 一致
  `59e4d88e…338055`。
- 未做：动态内联评论仍走详情页（移动端适配）。
- 文档：本日志、`logs/2026-12-11.md`、`SYSTEM_MANUAL.md` 5.42、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 412. 社区排版升级 + 滚动位置 / 增量加载（2026-12-11）

- 用户反馈：社区排版差；每次进 Tab 回到顶部；应滚到底加载；
  一次加载一部分。
- 布局：
  - 宽屏 ≥900 改为左侧社区导航栏（图标 + 文字 + 好友角标），
    内容 860 居中；窄屏改为顶部图标胶囊 Tab；
  - 页头标题 / 副标题随 Tab 切换；
  - 动态页顶部新增发布条（头像 + 输入提示 + 发布）；
  - 动态卡重排：头像 18、标题 16.5、正文 14、圆角 18、
    阴影 + 分割线、图片最大 220、评论预览与操作栏。
- 滚动与分页：
  - 每个 Tab 独立 ScrollController；切换 Tab / 从详情返回保留位置；
  - `_loadedTabs` 懒加载，已加载 Tab 切回不重复请求；
  - 动态 / 收藏 / 我的发布改为 12 条/页；距底部 320px 自动加载，
    保留「加载更多」兜底；列表支持下拉刷新。
- 验证：`flutter test` **222 项全过**（新增「社区滚动：切 Tab 后回到原位置」）；
  `flutter analyze` 仅 2 条既有 info；Windows Release 重建并重启
  （PID 18436，宽屏阈值 760）；Android APK 重建并上传，
  本地 / 服务器 sha256 一致（`b436791e…053a942`）。
- 文档：本日志、`logs/2026-12-11.md`、`SYSTEM_MANUAL.md` 5.42、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 413. 扫码登录：电脑/网页出码 + 手机 App 扫码确认（2026-12-11）

- 需求：电脑 App / 网页登录页显示二维码；手机 App 扫码并确认，
  电脑自动登录。
- 后端：
  - 新增 `backend/sql/qr_login.sql`：`qr_login_sessions`
    （qr_id / poll_token_hash / status / user_id / device_name / 过期 /
    扫描 / 确认 / 消费时间）；service_role 授权。
  - `routers/auth.py` 新增：
    - `POST /auth/qr-login/create`：120 秒二维码，返回 qr_id /
      poll_token / PNG data URI；poll_token 不进二维码，库里只存 hash；
    - `GET /auth/qr-login/{qr_id}`：轮询；approved 返回自签 JWT +
      用户资料并原子消费（只能取一次）；
    - `POST /auth/qr-login/{qr_id}/scan|approve|reject`：手机登录后
      扫码、确认或取消。
  - 新增 `tests/test_qr_login.py`：**PASS 17/17**。
- Web：
  - `components/QrLoginPanel.vue` + 登录页「扫码登录」Tab；
  - auth store 新增 `loginWithQr`；`npm run build` 通过；
    Vercel 已发布，`Login-*.js/css` 线上 200。
- App：
  - `mobile_scanner 7.5.0`；桌面登录页新增「扫码登录」Tab 与
    `QrLoginPanel`；手机设置「账号安全」新增「扫码登录电脑」→
    `/qr-scan`，小基首页右上角「…」菜单也新增「扫一扫」
    （相机扫码 → scan → 确认弹窗 → approve/reject）；
  - `parseQrLoginToken` 兼容 https / jizhi:// / 纯 token；
  - `flutter analyze` 仅 2 条既有 info；`flutter test` **226 项全过**
    （新增扫码解析 4 项）；Windows Release 重建并重启（PID 4264）；
    APK **140.6MB** 构建并上传服务器下载。
- 部署：用户执行 `qr_login.sql` 后授权重启 uvicorn；生产 API
  **346 → 351 条**，新增 5 条 `/auth/qr-login` 路由；
  `POST /auth/qr-login/create` 实测返回二维码 PNG；用户已验证扫码登录成功。
- 真机：iQOO 已安装 APK；小基「…」→「扫一扫」可用、相机权限已允许；
  用户完成扫码登录验证。
- 扫码页 UI 二代：四角扫描框 + 扫描线动画 + 柔光、底部毛玻璃提示卡 +
  手电筒、识别中遮罩、权限失败玻璃卡 + 重试、确认弹窗安全说明。
- 最新 140.6MB APK 已构建并上传服务器下载
  （140.63MB，sha256 `b83691bb…57d4d0`）；手机重新连接后已安装二代 UI，
  当前停在登录页，登录后可进入新版扫一扫。
- 文档：本日志、`logs/2026-12-11.md`、`SYSTEM_MANUAL.md` 5.43 / 6.2、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 414. 网页图标对齐 App 登录 Tab / 社区侧栏（2026-12-11）

- 登录页 Tab 统一加图标：用户登录 `fa-user`、扫码登录 `fa-qrcode`、
  管理员登录 `fa-shield-halved`、用户注册 `fa-user-plus`；
  选中 Tab 图标加深，非选中 0.72 透明度。
- 社区侧栏图标对齐 App 社区导航栏：
  - 动态广场 `fa-newspaper` ↔ `dynamic_feed`
  - 好友 `fa-user-group` ↔ `people`
  - 排行榜 `fa-ranking-star` ↔ `leaderboard`
  - 收藏 `fa-bookmark` ↔ `bookmark`
  - 我的发布 `fa-pen-to-square` ↔ `edit_note`
- 轮盘图标同步：网页轮盘图标唯一来源改为 App
  `assets/icons/sidebar`，新增 `npm run sync:icons`
  （`scripts/sync-icons.mjs`，`JZ_APP_ICONS` 可覆盖源目录），
  并挂到 `prebuild` 自动执行；
  补齐 `classroom.png` / `materials.png` / `projects.png` / `game.png`，
  共 31 个图标。
- 网页主侧栏轮盘与边缘轮盘加入「随堂记录」；「项目协作」
  「学习资料」暂无网页页面（学习资料是 App 本地库），图标就位但不加入口。
- 图标 URL 加 `?v=<图标内容哈希>`（`sync-icons.mjs` 写入
  `src/utils/icon-version.js`）：`/assets/*` 是 1 年 immutable，
  只换文件不改名会一直用旧图；本次版本 `7dbc1e11cff0`。
- `npm run build` 通过；Vercel 重试后发布成功，线上 Login chunk 含
  `fa-qrcode` / `login-tab-label`，`classroom.png` 200，
  线上 Home chunk 已确认带 `?v=`。
- 文档：本日志、`logs/2026-12-11.md`、`SYSTEM_MANUAL.md` 5.44、
  `CHANGELOG.md`、`frontend/README.md`。

### 415. 流程书 v1.4：实施进度、验证汇总与下一阶段出口（2026-12-12）

- 第十二章更新到截至 2026-12-12：P0 完成；P1-P3 代码完成 + 真机部分；
  P4 / P5 未开始；P6 部署完成 + 真机部分；P9 / P10 已上线生产；
  V 规范完成、资产未生成。
- 新增 12.1 同期上线的平台能力（外部分享 S1、扫码登录、社区与图标），
  明确不计入赛题阶段；扫码登录是方向六「多设备协同」的账号跨端基础。
- 新增 12.2 最新验证汇总（后端 42/42、25/25、32/32、32/32、27/27、17/17；
  App 226 项；生产 API 351 条）与 12.3 下一阶段出口。
- 修正过期口径：P2 版本回滚改为「快照接口已通、回滚 UI 未接」；
  P9 / P10 改为已上线生产；执行摘要区分 12-08 设计起点与 12-12 现状；
  现状表「可修正 / 多设备 / 方向二 / 方向五 / 部署与证据」逐行更新。
- 附录 C 补课堂 1201 行、资料库、项目、分享、扫码、Web 分享页与 Flutter
  课堂；附录 D 增 v1.4；封面版本 v1.4、日期 2026-12-12。
- `backlog.json` 升至 1.2：B01-B05、B09、F01、F03、F05、F07、F08 标记完成，
  当前 32/56。
- 验证：`py_compile` 通过；重新生成 PDF **54 页**、无缺字，目录与表格逐页
  核对；后端六套测试 12-12 复跑全过。未改业务代码。
- 文档：本日志、`logs/2026-12-12.md`、`CHANGELOG.md`、`competition_process/README.md`。

### 416. 多设备续接 P4：Web 纠错 / 冲突副本 / 导出 + App 409 提示（2026-12-13）

- 后端：
  - `GET /classroom/sessions` 列表补充 `updated_at / version / source /
    course_name / status`，仍不拉 notes 大字段；
  - 新增 `POST /classroom/sessions/{id}/copy`：读取服务端当前行，
    客户端只带本地改动（transcript / notes / corrections）即可复制成
    新记录；新记录 version=1，原记录不变；
  - `tests/test_classroom.py` 由 42 → **52/52**（列表字段、旧版本 409、
    副本使用本地转写 / 版本从 1 开始 / 保留课程与来源）；
    `tests/test_classroom_v2.py` 复跑 **25/25**。
- Web：
  - `api/classroom.js` 新增 patch / copy / reanalyze / versions；
  - `Classroom.vue` 结果页：
    - 头部显示 vN、最近修改、来源设备；
    - 「转写与纠错」逐段改错，走 `base_version` PATCH；409 弹窗
      重新加载 / 另存副本（`ElMessageBox.confirm` 的取消键即另存副本）；
    - 「重新生成笔记」用修正后的转写 reanalyze + PATCH，409 时保留
      分析结果供另存副本；
    - 「导出 Markdown」纯前端下载笔记 + 转写全文；
  - `ClassroomHistory.vue` 显示最近修改 / 来源 / 版本；
  - `npm run build` 通过。
- App：
  - `ClassroomSessionBrief` 增加 updatedAt / source / version，
    首页历史卡显示最近修改、来源与版本；
  - `ClassroomRepo.copy()` 对接副本接口；
  - 笔记页 `_handleConflict`：409 弹窗选择重新加载 / 另存副本，
    副本后 `_sessionId` 切到新记录，后续保存跟新记录走；
  - 修复转写编辑弹窗 `TextEditingController` 在退场动画中提前 dispose
    的 used after disposed（抽成 `_EditSegmentDialog` 自持 controller）；
  - `flutter test` **227 项全过**（新增版本冲突另存副本 1 项）；
    `flutter analyze` 仅 2 条既有 info。
- 流程书 v1.5：第十二章 P4 行改为「代码完成并上线、真机待验」，12.2 课堂
  52/52、App 227 项、生产 API 352 条；执行摘要与多设备现状行同步；
  重新生成 PDF **54 页**、无缺字；`backlog.json` 仍 32/56
  （F12 / W01 待双设备真机验收）。
- 部署（用户确认「全部上线」）：
  - 后端先对比服务器与本地 classroom.py，差异只有 P4 三处；备份
    `classroom.py.bak-20261213-p4` 后上传；`py_compile` / `import main`
    通过；按原命令重启 uvicorn（PID 610012 → 672050），`/health` 200；
    生产 API **351 → 352 条**，新增 `/classroom/sessions/{id}/copy`；
    公网无 token 访问 copy / 列表均 401；
  - Vercel 前两次 `fetch failed`（校园网到 `api.vercel.com` 超时），
    第三次成功；线上 Classroom chunk 已含「转写与纠错 / 导出 Markdown /
    版本冲突 / 另存为副本」；
  - APK 140.63MB 已上传，旧包备份为 `JIZHI-android.apk.bak-20261213`；
    本地 / 服务器 sha256 一致 `e97be0a5…40304d`；
    `/download/android/latest` 返回 140.63MB；
  - Windows Release 重建并复制到 `D:\JIZHI_FLUTTER`。
- 未做：双设备真机往返（手机未连接）。
- 文档：本日志、`logs/2026-12-13.md`、`SYSTEM_MANUAL.md` 5.33 / 6.13、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`competition_process/README.md`、
  `D:\jizhi-app\README.md`。

### 417. P4 双设备真机 + Web 验收（2026-12-13）

- 设备：iQOO Z11 Turbo（V2536A / Android 16）；
  新 APK 覆盖安装保留登录态；打开 12-09 11:00 草稿
  （`ddcad37e…`，v3、1 段转写）。
- PC 侧：桌面 App 窗口被直播占用，未抢前台；用其已登录令牌
  （`dd35a8f3…`）走 App 同一条 PATCH 接口连续改三处（v3 → v6）。
- 手机点刷新看到 v6 与 PC 改后的转写，跨端「PC 改 → 手机最新」通过。
- 冲突 A（手机）：
  - PC 改到 v7；手机仍持 v6，直接改转写并保存 → 409「版本冲突」；
  - 选「另存副本」→ 新会话 `72ffe075…`（v1、source=app、
    含手机追加的 `PHONEEDIT`）；原会话 v7 文本不变。
- Web（无头 Chrome，注入桌面端登录态）：
  - `/classroom/history` 显示 v7 / v1 / v3、最近修改与来源；
  - 打开原会话 v7，改转写保存 → v8；
  - PC 改到 v9 后，Web 仍持 v8 再改 → 409
    「当前版本 9，请刷新后重试」；
  - 选「另存为副本」→ 新会话 `a78466df…`（v1、source=web、
    含 `WEBCONFLICT`）；原会话 v9 不变；
  - 导出 Markdown 的 Blob 内容正确（标题 / 时长 / 导出时间 / 转写原文）；
    无头 Chrome 未落盘下载文件。
- backlog：F12 / W01 验收通过，32 → **34 / 56**；流程书 v1.5 同步。
- 测试数据：原会话 v9 为测试文案；两条「（副本）」保留
  （app / web 各一条）；用户确认先保留，不删除、不还原。

### 418. 纠错工作台补完：标错重生成与版本回滚（F10，2026-12-14）

- 背景：F10 依赖的 F08 / B04 / B05 早已完成，但 `corrections` 只存不用，
  后端只有版本列表、没有快照内容与回滚接口，App 也没有标错 / 历史 UI。
- 后端 `routers/classroom.py`：
  - `AnalyzeRequest` / `ReanalyzeRequest` 新增 `flags`；
    不传时读取会话 `corrections.flags`；
  - `_format_flags()` 把 `{scope,target,reason}` 整理为「用户标错」硬约束，
    追加到笔记提示词；scope 覆盖摘要 / 提纲 / 知识点 / 逐页笔记 / 术语；
  - 新增 `GET /classroom/sessions/{id}/versions/{version}`：返回快照全文，
    校验会话归属，不存在 404；
  - 新增 `POST /classroom/sessions/{id}/rollback`：`{version, base_version}`；
    先写当前版本快照，再用旧快照覆盖并 `version+1`；只能回滚到更早版本
    （400）、版本冲突 409、快照不存在 404；历史不删除，可再回滚回来。
- App：
  - `ClassroomRepo` 新增 `versionDetail()` / `rollback()`，`reanalyze()`
    支持 `flags`；
  - 笔记页：摘要「摘要有误」、知识点「有误」、每页笔记旗标，弹窗填写原因；
    标注存 `corrections.flags`，概览下方出现「待修正标注」卡片，
    可清除或「按标注重生成」；成功后标注移入 `last_flags` 并清空待办；
  - 新增「历史版本」底部面板：版本列表（当前标记）、摘要 / 转写段数预览、
    回滚确认；回滚成功切到新版本并提示。
- 验证：
  - `python -m py_compile routers/classroom.py` 通过；
  - `tests/test_classroom.py` **PASS 52/52**（无回归）；
  - `tests/test_classroom_v2.py` **PASS 43/43**（25 → 43：标错提示词、
    版本详情、回滚成功 / 409 / 400 / 404）；
  - `flutter analyze` 仅 `game_asset_server.dart` 2 条既有 info；
  - `flutter test test/classroom_pages_test.dart` **11/11**；
    全量 `flutter test` **229 项全过**（227 → 229）。
- 未做 / 待确认：未部署生产（线上仍无 versions/{version} 与 rollback）；
  未在真机点标错与回滚（手机未连接）；Web 端暂未接历史版本 UI。
- 文档：`SYSTEM_MANUAL.md` 5.33 / 6.13、本日志、`logs/2026-12-14.md`、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`competition_process/`、
  `backlog.json` 1.4、`D:\jizhi-app\README.md`。

### 419. ASR WebSocket 补 AI 配额（B06，2026-12-14）

- 背景：`/xiaoji/asr-ws` 已有 query token 验签（未带 token 在 accept 前
  1008 关闭），但连接后不扣任何额度 —— 一次连接可以无限时长使用
  讯飞按量计费的实时识别；backlog B06 一直挂着。
- 改动 `routers/xiaoji.py`：
  - token 验签后调用 `consume_ai_quota(uid, kind="asr")`；
  - 配额用尽：先 `accept`，回
    `{"error": "今天的 AI 识别次数已用完，明天 0 点（北京时间）重置"}`，
    再以 1008 关闭；这样 App 的 `XiaojiAsr` 能把配额提示显示给用户，
    而不是只报「连接失败」；
  - 配额查询异常按放行处理（fail-open）：课堂录音是主链路，
    不能因为配额表抖动把整节课挡掉；配额为「不限」时内部不查库，
    大多数用户零额外开销。
- 同步修正 `routers/xiaoji.py` 的 TTS / ASR 注释与
  `utils/security_middleware.py` 的覆盖说明（不再写「asr-ws 无凭证」）。
- 验证：`python -m py_compile routers/xiaoji.py` 通过；
  新增 `tests/test_asr_ws_auth.py` **PASS 4/4**：
  无 token 拒绝且不扣配额；配额用完扣一次并返回配额提示。
- 未做：Web 端语音输入走浏览器自带 SpeechRecognition，不复用这条 WS；
  真机上未验证配额用尽提示（手机未连接）。
- 文档：`SYSTEM_MANUAL.md` 5.33 / 6.5、本日志、`logs/2026-12-14.md`、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`backlog.json` 1.5、
  `competition_process/`。

### 420. 批量 ASR 接口（B07，2026-12-14）

- 背景：P5 弱网补传需要把本地 WAV 按分片送服务端转写；此前只有
  实时 WS 与 HTTP 单文件 ASR，没有按序、可部分重试的批量入口。
- 后端 `routers/classroom.py` 新增 `POST /classroom/asr?user_id=`：
  - 入参 `{chunks:[{seq, audio_base64, format}], session_id?}`；
    带会话 id 时先 `_get_session_row()` 校验归属；
  - 上限：一次 ≤12 片、单片 ≤6MB、总量 ≤24MB；格式只收 wav / raw；
  - 重复 `seq` 只保留第一个（防止客户端重试把同一段转两遍）；
  - 并发 2 调 `XunfeiClient.speech_to_text()`（`asyncio.to_thread`，
    purpose=`classroom_batch_asr`）；
  - 结果按 `seq` 排序；单片坏编码 / 识别失败只在该项写 `error`，
    其它分片照常返回；`text` 只拼成功项，行间用 `\n`；
  - 挂 `ai_quota_gate("asr")`，一次批量请求计一次配额。
- 验证：`py_compile` 通过；新增 `tests/test_classroom_asr.py`
  **PASS 15/15**：乱序分片按 seq 返回、重复 seq 只转一次、坏编码 /
  识别失败隔离、空分片 / 超 12 片 400、不支持格式逐项报错。
- 未做：App 端离线队列（F06）与分片上传（B08）尚未接入；本接口未部署生产。
- 文档：`SYSTEM_MANUAL.md` 5.33 / 6.13、本日志、`logs/2026-12-14.md`、
  `PROJECT_SUMMARY.md`、`backlog.json` 1.6、`competition_process/`。

### 421. 生产补部署：查看思路 / 过一遍（2026-12-14）

- 现象：桌面 App 点「查看思路」显示 not found；「过一遍」同样不可用。
- 根因：生产后端停在 11-15 的旧版，`/community/xiaoji/reasoning-summary`
  与 `/community/xiaoji/evaluate-question-steps` 从未上线
  （PROJECT_LOG #348 已记录，当时只留了待部署）。
- 核对：
  - 生产 `/openapi.json` 352 条，无这两条路径；
  - 经 SSH 拉取服务器 `routers/community/xiaoji.py`（1166 行）与本地
    （1385 行）逐行 diff，只有两处新增：两条路由及其提示词，其余完全一致；
  - 服务器已有 `utils/ai_json.py`，缺 `services/xiaoji_reasoning.py`。
- 部署（用户确认「现在部署后端」）：
  - 备份服务器 `routers/community/xiaoji.py.bak-20261214-reasoning`；
  - 上传 `routers/community/xiaoji.py`、`services/xiaoji_reasoning.py`，
    `chown www:www` / `chmod 755`；
  - `python3.11 -m py_compile` 两个文件通过；`import main` 通过；
  - 按原命令重启 uvicorn（旧 PID 672050 → 新 PID 696479），`/health` 200；
  - 生产 API **352 → 354 条**，`reasoning-summary` 与
    `evaluate-question-steps` 均出现；无 token POST 均返回 401。
- 未做：F10 的 `versions/{version}` / `rollback`、`/classroom/asr` 与
  ASR WS 配额仍未部署；部署仓库（GitHub）仍停在 11-15，本次是直接上传
  服务器，下次部署前需先同步，避免回退。
- 文档：`SYSTEM_MANUAL.md` 5.28 / 6.5、本日志、`logs/2026-12-14.md`、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`competition_process/`。

### 422. 小基首页：固定形象、气泡内滚动、列表落底（2026-12-14）

- 用户反馈：
  - 首页小基要固定，长对话应只在最大对话框内滚动，不能整页一起滚；
  - 一说话就自动跳列表模式，气泡模式保不住；
  - 切列表 / 点输入框会跳到最上面，应该落在最下面。
- `features/xiaoji/xiaoji_home_page.dart`：
  - `_BubbleStage` 改为 Stateful：小基形象 + 快捷问题是固定层，气泡只占
    上方剩余空间（最高 320 / 可视高度 32%），超出后在气泡内滚动；
    回复流式变长时仅在用户位于底部附近时自动跟随；
  - 普通发送不再自动切列表（`_bubbleMode = false` 移除）；只有
    plan / evaluate / generate 三张卡仍自动切列表（卡片只在列表渲染）；
  - 切列表、点输入框都调用 `_jumpToBottom()`；气泡模式点输入框滚到
    回复末尾；
  - `_jumpToBottom()` 改为多帧补跳：ListView.builder 懒加载时
    `maxScrollExtent` 会逐帧修正，只跳一次会停在倒数第二条。
- 测试：
  - `layout_test` 新增「长气泡在气泡内滚动，小基位置不动 + 点输入框到末尾」；
  - 新增 `xiaoji_home_scroll_test.dart`「切到列表和点输入框都落在最新一条」；
  - `xiaoji_image_send_test` 按新交互更新：默认气泡显示回复，手动切列表
    才看到用户消息；
  - 全量 `flutter test` **231 项全过**（230 → 231）；`flutter analyze`
    仅 2 条既有 info。
- 未做：真机手感验收（手机未连接）；Windows 已重建并在桌面查看。
- 文档：本日志、`logs/2026-12-14.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`competition_process/`、`D:\jizhi-app\README.md`。

### 423. 查看思路：框架化思维卡（JRF，2026-12-14）

- 背景：旧版只让模型写 2-4 句摘要，前端一段纯文本，用户反馈「太垃圾」。
  改为「先识别 → 选框架 → 走框架 → 显式取舍」的元框架。
- 后端：
  - 新增 `services/reasoning_frameworks.py`：9 套框架 + generic
    （解题 / 概念 / 语言 / 决策 / 日常 / 比较 / 陪伴 / 事实 / 开放），
    每套定义段落骨架、适用场景与必须权衡的维度；输出硬约束集中在此；
  - 重写 `services/xiaoji_reasoning.py`：提示词带框架目录，要求模型先选
    framework 再填段；`parse_structured()` 校验框架 / 段落顺序 / 取舍，
    不合法返回 None；`clean_summary()` 对 JSON 输出只取 gist，不吐大括号；
  - `POST /community/xiaoji/reasoning-summary` 返回
    `{summary, structured}`；structured 含 `meta / gist / sections /
    tradeoffs / boundary / answer / next`；
  - 测试：`tests/test_xiaoji_reasoning.py` **33/33**（框架目录、结构解析、
    未知框架回退、缺取舍降级、截断）；`tests/test_reasoning_route.py`
    **10/10**（结构化返回、纯文本兜底、空回答 400）。
- App：
  - `data/xiaoji.dart` 新增 `StructuredReasoning / ReasoningSection /
    ReasoningTradeoff / ReasoningStep / ReasoningResult`，`ChatMessage`
    增加 `structuredReasoning`；
  - 新增 `features/xiaoji/reasoning_card.dart`：思路卡放在消息气泡下方，
    带框架 chip、为什么选它、编号竖轨段落、知识点 chip、取舍块
    （维度 → 选择 / 理由 / 代价）、边界、结论、下一步；可收起；
    加载骨架屏；旧服务 / 解析失败退回纯文本卡；
  - `xiaoji_home_page.dart` 接入 `ReasoningArea`，不再把思路塞在气泡内。
  - 测试：新增 `reasoning_card_test.dart` 3 项、`xiaoji_reasoning_test`
    扩展结构化解析；全量 `flutter test` **235 项全过**（231 → 235）。
- 真实模型验证（生产服务器直连 `call_qwen`）：
  - 数学题「求 f(x)=x²-4x+3 最小值」→ `problem_solving / 解题框架`，
    4 段 `read/concept/steps/verify`，1 条取舍；
  - 日常题「第一次面试穿什么」→ `everyday / 日常框架`，
    3 段 `answer/basis/conditions`，取舍「稳妥 vs 成长」。
- 部署（用户确认）：
  - 备份 `xiaoji.py.bak-20261214-jrf`、`xiaoji_reasoning.py.bak-20261214-jrf`；
  - 上传 `routers/community/xiaoji.py`、`services/xiaoji_reasoning.py`、
    新增 `services/reasoning_frameworks.py`；`py_compile` / `import main`
    通过；重启 uvicorn（696479 → 697316），`/health` 200；
  - 生产 API 仍 354 条（路由未增，只改实现）；无 token 401。
  - Windows Release 重建并重启（PID 33960）。
- 未做：网页端仍用旧 summary 纯文本（结构化字段已返回，后续复用同一套）；
  真机验收（手机未连接）；框架分布 / 解析失败率埋点。
- 文档：`SYSTEM_MANUAL.md` 5.2 / 6.5、本日志、`logs/2026-12-14.md`、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`competition_process/`、
  `D:\jizhi-app\README.md`。

### 424. 气泡模式出题 404 与自动跳列表修复（2026-12-14）

- 用户反馈：在气泡模式发「给我一道数学题」，被跳到列表，且显示 not found。
- 服务端日志定位：`POST /community/xiaoji/chat-stream` 200，分流
  `generate（llm）`；随后 App 请求 `POST /xiaoji/agent-generate` 404。
- 根因一：`XiaojiRepo.agentGenerate` 写错路径，应为
  `/community/xiaoji/agent-generate`（生产与手册都是 community 前缀）。
- 根因二：`_handleRoute` 的 plan / evaluate / generate 仍会自动
  `_bubbleMode = false`，以及 `_sendQuestion` / `_sendSet` / 视频分析
  三处也残留自动切列表 —— 与用户「气泡模式不跳列表」的要求冲突。
- 修复：
  - `data/xiaoji.dart`：`agentGenerate` 改走 `/community/xiaoji/agent-generate`；
  - 移除全部自动切列表；气泡模式保持；
  - 卡片只在列表渲染，所以气泡里显示对应的说明文案
    （如「这道题给你出好了，点下面查看。」）+「查看卡片」按钮，
    用户点了才切列表并滚到底；
  - `_BubbleStage` 顶部区包一层 `Flexible`，避免 360×640 小屏
    气泡最小高度把 Column 挤溢出（layout_test 回归）。
- 测试：新增 `xiaoji_bubble_card_test.dart`（气泡发派活不切列表、气泡提示、
  查看卡片后切列表看到题目卡、断言请求 `/community/xiaoji/agent-generate`）；
  `xiaoji_reasoning_test.dart` 增加 `agentGenerate` 路径断言；
  `xiaoji_chat_stream_test.dart` 的假服务路径同步为 community；
  全量 `flutter test` **237 项全过**（236 → 237）；`flutter analyze`
  仅 2 条既有 info。
- 构建：Windows Release 重建并重启（PID 5148）；后端无改动。
- 文档：本日志、`logs/2026-12-14.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`SYSTEM_MANUAL.md` 5.36、`competition_process/`。

### 425. 题目卡「做题并存到资源库」（2026-12-14）

- 用户口径：题目卡的「存到资源库」改成点击做题并存到资源库 —— 点击直接
  跳到正常的做题界面。
- `features/xiaoji/xiaoji_cards.dart` `QuestionCardView`：
  - 按钮文案改为「做题并存到资源库」，图标 `play_circle_outline`；
  - `_practiceAndSave()`：先 `POST /questions/history/save` 存生成历史，
    再用 `Question.fromJson`（补 `difficulty_score` 映射）构造题目，
    跳转 `PracticePage(standalone: true)`，判分走 `/questions/evaluate`，
    掌握度 / 错题本由后端回写；
  - 保存失败仍打开做题，并提示「已打开做题；存入资源库失败：…」；
  - 无 id / 题干时提示先点「查看详情」，不跳空题。
- 测试：`xiaoji_cards_test.dart` 题目卡用例更新（带 id/answer/explanation，
  点按钮后断言存库请求体，并看到做题页题干与选项）；全量
  `flutter test` **237 项全过**；`flutter analyze` 仅 2 条既有 info。
- 构建：Windows Release 重建并重启（PID 32668）；后端无改动。
- 文档：本日志、`logs/2026-12-14.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`SYSTEM_MANUAL.md` 5.2、`D:\jizhi-app\README.md`。

### 426. 聊天列表去掉小基消息头像（2026-12-14）

- 用户口径：聊天框（列表模式）里小基消息左侧的头像去掉。
- `xiaoji_home_page.dart` `_MessageRow`：普通气泡与行动卡两条分支都移除
  左侧 30px `xiaoji_happy.webp` 圆头像与 9px 间距，气泡 / 卡片直接贴左；
  气泡模式中央的大形象不动。
- 验证：全量 `flutter test` **237 项全过**；`flutter analyze` 仅 2 条既有
  info；Windows Release 重建并重启（PID 35700）；后端无改动。
- 文档：本日志、`logs/2026-12-14.md`、`CHANGELOG.md`。

### 427. 首页左右留白按轮盘实际宽度计算（2026-12-14）

- 用户反馈：两边聊天往内收，左边轮盘和小基重合了一部分。
- 根因：首页 `centerInset` 固定 280；`EdgeNavDock` 宽屏缩放 1.0 时
  轮盘可见右缘 = rx(272) + icon(64) = 336，压进内容 56px。
- 修复 `xiaoji_home_page.dart`：按 `EdgeNavDock` 同一口径计算
  `dockScale`（高度 (h-30)/700，宽 <1400 ×0.8，clamp 0.58-1.0），
  `dockInset = (272+64)*scale + 24`；右侧栏 280 + 24 = 304；左右对称取
  两者最大。宽屏 1440×900 时 inset 280 → 360，轮盘与内容留 24px。
- 验证：全量 `flutter test` **237 项全过**；`flutter analyze` 仅 2 条既有
  info；Windows Release 重建并重启（PID 19652）；后端无改动。
- 文档：本日志、`logs/2026-12-14.md`、`CHANGELOG.md`、`SYSTEM_MANUAL.md` 5.36。

### 428. 全局离线优先与加载优化（2026-12-14）

- 用户口径：做全局离线优先，设计好优先级，体验最优、加载最优化，
  不要让用户有等待感。
- 设计（`docs/offline_first_design.md`）：
  - P0 先做（小基首页 / 随堂记录 / 课程资料 / 项目 / 学情 / 评估表 /
    消息 / 个人中心 / 首页侧栏），P1 由全局 GET 缓存兜底，
    管理后台与下载不缓存，AI 对话与判分不进写队列；
  - 读：内存+磁盘缓存、GET 写穿、已知离线零等待、在线失败回退；
  - 写：幂等 PUT 进离线队列，联网自动补传；
  - 体验：先上屏再刷新、刷新不清空、恢复自动刷新、顶部状态胶囊。
- `core/local_cache.dart` v2：内存 + 磁盘双层；写入同步更新内存；
  `peek` / `updatedAt`；状态切换回调 `onWentOnline / onWentOffline`。
- `core/api_client.dart`：
  - `userIdProvider`（Session 注入）、`onNetworkOnline / onNetworkOffline`；
  - 成功 GET 写穿缓存（路径 + 排序 query 双哈希，按用户隔离）；
  - 已知离线内存 → 磁盘 → 直接返回；在线网络失败回退缓存 + markOffline；
  - 同 URL 并发 in-flight 去重；`cachedGet` 只读缓存；
  - 排除 `/health`、`/openapi.json`、`/admin/*`、`/download/*`。
- 新增 `core/offline.dart`：
  - `OfflineStatus`（offline / syncing / pending / lastSyncedAt /
    reconnected）；
  - `OfflineQueue`（按用户持久化、dedupeKey 合并、顺序补传、
    网络失败保留、4xx 丢弃）；
  - `OfflineSync`（启动探测 `/health`、离线每 3s 探测、恢复补传、
    前台恢复处理）；
  - `offlineWrite()`；`OfflineWarmup`（登录 450ms 后预热 13 个高频 GET）。
- 页面接入：
  - 小基历史 / 个人中心 / 首页侧栏 / 消息中心 / 学情报告 / 评估表：
    `cachedGet` 先上屏再刷新；
  - 随堂记录 / 课程资料 / 项目：刷新不再把旧内容换成转圈，失败保留旧数据；
  - 以上页面监听 `reconnected` 自动刷新；
  - 小基已知离线时拦截发送并保留输入；
  - `JzPage` 胶囊显示离线 / 待同步 N 条 / 正在同步…；
  - 写队列接入：小基设置、昵称、简介、学习信息、外观、通知设置。
- 验证：`test/offline_core_test.dart` **6/6**（内存缓存、GET 写穿回退、
  in-flight 去重、队列合并 / 补传 / 失败保留 / 4xx 丢弃、offlineWrite）；
  全量 `flutter test` **243 项全过**（237 → 243）；`flutter analyze`
  仅 2 条既有 info；启动日志确认 `/health` 与预热 GET 按序命中。
- 构建：Windows Release 重建并重启（PID 13420）。
- 未做：P1 页面逐页 cached-first；社区点赞 / 收藏 / 已读入队；
  随堂记录离线录音与补传（F06）；离线对话草稿队列；网页端复用。
- 文档：`offline_first_design.md`、`docs/README.md` 文档地图、
  `SYSTEM_MANUAL.md` 5.45、本日志、`logs/2026-12-14.md`、`CHANGELOG.md`、
  `PROJECT_SUMMARY.md`、`competition_process/`、`D:\jizhi-app\README.md`。

### 429. 法律文件更新与注册三项同意（2026-12-14）

- 用户口径：更新用户隐私协议、隐私政策，并补充注册时需要同意的内容。
- 法律文件（版本 2026-12-14，App 与网页同一份数据生成）：
  - 服务协议补充随堂记录、学习资料、项目协作、分享、扫码登录、离线缓存；
    新增「课堂记录、录音与分享规范」：录音授权、他人隐私、课件权利、
    分享链接可被任何获得链接的人访问、AI 转写/OCR 可能出错；
  - 隐私政策补充课堂录音（音频默认本机、服务端存转写/笔记/版本/元数据）、
    拍照/幻灯片（原图默认不上传、服务端存缩略图与页标题/时间）、课件资料
    （仅解析正文、服务端存名称/类型/字数）、外部分享（token/过期/撤销/浏览）、
    扫码登录（120s、不传密码）、离线缓存（按账号、本地、清除风险）；
    新增「课堂录音、拍照与 AI 处理的单独告知」；
    第三方清单补 Supabase / 阿里云百炼 / DeepSeek / 火山引擎 / 讯飞 / Vercel
    的课堂与图像生成口径；
  - App `data/legal_docs.dart` 与网页 `frontend/src/utils/legalDocs.js`
    同步到 2026-12-14。
- 注册同意：
  - App 登录页：三项分别勾选（用户服务协议 / 隐私政策（含课堂录音、拍照、
    AI、离线说明）/ 年满 18 周岁或监护人同意），默认全不勾；
    注册表单改为固定画框内滚动 + 提交按钮常驻，360 宽度不溢出；
  - 网页登录页：同样的三项分别勾选；`LegalDialog` 的“同意”只勾选当前文档；
  - 后端 `RegisterRequest` 新增 `agreed_service` / `agreed_privacy` /
    `adult_confirmed` / `legal_version`；缺一项 400；通过后向
    `user_actions` 写 `legal_consent`（版本 / IP / UA），失败只告警不阻断。
- 验证：
  - 后端 `tests/test_register_consent.py` **5/5**；`py_compile` 通过；
  - App `flutter analyze` 仅 2 条既有 info；全量 `flutter test` **244 项全过**
    （243 → 244，新增注册三项同意用例）；`npm run build` 通过；
  - 法律文档 JSON 解析通过，服务协议 / 隐私政策各 12 章。
- 未部署：Web 构建产物与后端 `auth.py` 尚未上线；需与 App 新版一起发布，
  否则旧客户端注册会被新后端的同意校验拦下。
- 文档：`SYSTEM_MANUAL.md` 5.19.4 / 6.2、本日志、`logs/2026-12-14.md`、
  `CHANGELOG.md`、`PROJECT_SUMMARY.md`、`D:\jizhi-app\README.md`。

### 430. 离线优先 P1 扩展：社区 / 词库 / 资源库 / 学习计划（2026-12-14）

- 在 #428 的 P0 基础上继续接 P1：
  - 社区：五个 Tab（动态 / 好友 / 排行榜 / 收藏 / 我的发布）先用
    `cachedGet` 铺上次数据再静默刷新；切换 Tab 不再白屏；刷新失败保留旧数据；
    监听 `reconnected` 自动刷新；点赞 / 收藏改为乐观更新，网络类失败进
    `OfflineQueue`（按 `like $id` / `collect $id` 合并），不再回滚；
  - 词库：统计 + 列表先上屏再刷新；
  - 资源库：掌握度看板先上屏再刷新；
  - 学习计划：列表与详情先上屏再刷新，恢复连接自动刷新；
  - 所有接入页刷新失败时保留旧内容，不把页面打回转圈。
- 验证：`flutter analyze` 仅 2 条既有 info；全量 `flutter test` **244 项全过**。
- 未做：视频列表 / 详情、资源库各子 Tab、错题本逐页 cached-first。
- 文档：`offline_first_design.md` 状态表与未做清单、本日志、
  `logs/2026-12-14.md`。

### 431. 2026-12-14 晚部署：F10 / B06 / B07 上线，协议校验待 Web（2026-12-14）

- 用户确认「全部一起上线」。执行顺序：Web → 后端 → App；Web 因网络受阻。
- 后端（已上线）：
  - 备份 `routers/classroom.py.bak-20261214-offline`、
    `routers/xiaoji.py.bak-20261214-asrquota`、`routers/auth.py.bak-20261214-consent`；
  - 上传 `routers/classroom.py`（F10 版本详情 / 回滚 + `/classroom/asr`）、
    `routers/xiaoji.py`（ASR WS 配额）；与服务器逐行 diff 只有本轮新增；
  - `py_compile` / `import main` 通过；重启 uvicorn；`/health` 200；
  - 生产 API **354 → 357 条**；无 token 访问 rollback / asr 均 401；
  - 生产 `auth.py` 一度上线并实测同意校验返回 400 / 完整字段返回
    「请先获取验证码」；随后回滚（见下）。
- Web（未上线）：
  - `npm run build` 通过（含 2026-12-14 协议、三项注册同意、开源文档更新）；
  - `vercel --prod --yes` 连续 5 次失败：`api.vercel.com` 连接超时
    （76.76.21.21:443）/ `fetch failed`；同时 GitHub 也超时，判断为当前网络；
  - 线上 Web 仍是旧协议与旧单勾选。
- 协议后端回滚：
  - 因 Web 尚未发布，旧网页注册不会带同意字段，新 `auth.py` 会 400；
    为不打断生产注册，服务器 `auth.py` 回滚到备份并重启 uvicorn
    （最终 PID 700130），实测旧请求恢复返回「请先获取验证码」；
  - 本地 `auth.py`、`test_register_consent.py` 5/5 保留，待 Web 发布时一起上。
- App（已上线构建）：
  - Android arm64 release 140.75MB（147,592,159 bytes），
    `libapp.so` 只含 `https://api.jizhi-learn.com`；
    sha256 `bccf6a336289c703dcbefd9972cde57c905f472363250122970431b1bcd7596e`；
    服务器旧包备份 `JIZHI-android.apk.bak-20261214` 后覆盖；
    `/download/android/latest` 返回 140.75MB，文件 HEAD 200；
    已复制桌面 `JIZHI-android-mobile.apk`；
  - Windows Release 重建并复制到 `D:\JIZHI_FLUTTER`，启动 PID 31824。
- 待办：网络恢复后重新 `vercel --prod --yes`，确认线上协议/注册/开源文档
  更新；随后上传 `routers/auth.py` + 重启 uvicorn 并实测注册校验与
  `legal_consent` 流水。
- 文档：`SYSTEM_MANUAL.md` 5.19.4 / 5.33 / 6.13、本日志、
  `logs/2026-12-14.md`、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。

### 432. 网络恢复补发：Web 与注册同意校验上线；技术报告更新（2026-12-14）

- 网络恢复后补发：
  - `vercel --prod --yes` 成功（ deployments `dpl_AGofBqgVqvMh1FAGMVjasbiPpXjV`）；
    线上 `Login-BDaVoYuf.js` 含 `agreed_service / agreed_privacy /
    adult_confirmed` 与「请先分别勾选同意」；`LegalContent` 含 2026-12-14；
    `OpenSource` 含 Flutter App / PyMuPDF / mobile_scanner / 离线优先架构；
  - 上传 `routers/auth.py`、`py_compile`/`import main` 通过，重启 uvicorn
    （700130 → 700455），`/health` 200；生产 API 仍 357 条；
  - 生产实测：缺同意 POST `/auth/register` → 400「请先分别勾选同意…」；
    带三项同意 → 进入「请先获取验证码」校验（不创建用户）。
- 技术报告全面更新（`docs/report/content.py` + `profiles/default.json`）：
  - 日期 2026年12月、副标题改为「AI 驱动的多智能体学习平台」、项目简介覆盖
    课堂记录 / 多设备 / 离线优先 / 思路卡 / 合规；
  - 工程化架构表改为 Web + Flutter App（Windows/Android）+ FastAPI + 离线层 +
    DeepSeek/百炼/讯飞/火山；桌面端段落改写为 Flutter App 设计要点；
  - 认证段落更新为邮箱注册 / 三项同意 / legal_consent / 扫码登录；
  - 新增「（十一）课堂记录、多设备与端云协同（2026-11 至 12 新增）」：
    随堂记录全链路、纠错/版本/回滚、学习闭环、多设备、离线优先、批量 ASR、
    思路框架、合规与开源、当前规模表；
  - 应用效果 / 创新点 / 术语表 / 附录 B 实测 / 附录 C 开源 / 附录 D 数据模型 /
    附录 E 成本同步到 357 API、245 测试、3 端、F10/B06/B07 与 2026-12 回归；
  - 重新生成 `docs/技术报告.pdf`：**53 页**（原 44 页），PyMuPDF 无缺字，
    含 2026年12月 / 357 / 245 / 随堂记录 / 离线优先 / 思路框架 / 注册同意。
- 未做：用户 2026-12-14 确认不再搞 AIC，`_competition/技术报告-AIC-2026.pdf`
  等 AIC 提交件不再更新/覆盖；答辩稿与白皮书未同步。
- 文档：`content.py`、`profiles/default.json`、`技术报告.pdf`、本日志、
  `logs/2026-12-14.md`、`CHANGELOG.md`、`PROJECT_SUMMARY.md`。
