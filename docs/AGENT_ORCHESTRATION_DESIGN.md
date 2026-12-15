# 基智 · 多智能体编排与自我循环 — 总体设计

> 2026-10-30 · 目标赛事：第五届「未来杯」创新大赛 **赛题一 · Agent 编排创新应用**
> 定位：**真实学习产品 + 可演示的 Agent Harness**。不造第二个 LangChain，做学习场景专用的编排层。
> 前置文档：`XIAOJI_PAGE_AGENT_DESIGN.md`（小基页面智能体/桌宠/资产设计）

---

## 零、一页结论

现状不是"没有智能体"，而是**账本精致、干活层单薄**：

- 有意图路由（规则→关键词门→qwen-flash 三级）、有 5 个智能体卡片、有 25 个触点、有参数磨合规则；
- 但规划/评估 Agent 仍是"换人设 + 带真数据聊天"，不产出结构化结果、不写数据；
- `agent_prefs` 只写不读，磨合闭环断在最后一公里；
- 小基的"协作"只停留在文案与进度条，真实路径是单 Agent 顺序调用。

本设计把四条主线合成一个东西：**一个能开会、能干活、能自查、能记住、能主动找人的小基团队**。

| 赛题要求（五模块） | 本项目落点 | 可见证据 |
|---|---|---|
| Agent 团队定义与管理 | 6 个 Agent 的角色/工具/记忆范围/版本注册表 | `/agent-center` 团队页 |
| 工作流编排 | 轻量 DAG 执行器 + 代码化模板 + 只读可视化 | 工作流页 + 实时节点 |
| 智能调度与执行 | 复杂度路由 L0–L3 + 优先级 + 并发配额 + 预算 | 运行详情页 |
| 工具与外部系统集成 | ToolRegistry：题库/沙箱/文档解析/视觉/LLM/TTS/DB | 工具调用轨迹 |
| 执行监控与结果验证 | run/step/message 三层轨迹 + Verifier + 置信度 | 运行轨迹 + 校验报告 |
| 反馈与自我优化 | 巡检 Self-Loop + **LLM 仲裁 + 调参日记 + 四 Agent 圆桌** + 分层记忆 | 自循环/日记/圆桌/记忆页 |

**三条不能妥协的工程原则：**

1. **分层调度**：不是每句话都开三个 Agent。绝大多数消息走 L0 单 Agent，只有"出题/计划/评估/上传"这类需要交叉校验的任务才升级到 L2 群聊。
2. **验证后写记忆**：只有通过校验的产出才能沉淀为长期记忆。坏结果污染记忆，比不记忆更糟。
3. **用户可中断**：任何长任务都能取消、降级、转后台；小基不能为了"演示多智能体"把用户卡在转圈里。

---

## 一、真实基线（读代码得出的）

### 1.1 已有可复用资产

| 资产 | 位置 | 本次怎么用 |
|---|---|---|
| 三级意图路由 | `backend/agents/intent_router.py` | 作为 L0 入口；升级为复杂度路由的第一级 |
| 小基聊天/流式 | `routers/community/xiaoji.py` | Conductor 的说话通道，保留 SSE |
| 单题生成管线 | `routers/questions.py:generate_question_core` | Generator 的核心工具；补"源文引用 + 校验" |
| 代码沙箱 | `utils/code_runner.py` + `/subject-plan/code/*` | Verifier 对编程题做真跑校验 |
| 分层记忆 | `services/xiaoji_memory.py`（facts + summary + recent） | 升级为 M1–M3；新增 M4 程序记忆 |
| 每日调度 | `services/daily_scheduler.py`（10 分钟轮询） | 主动巡检的宿主循环；新增 patrol 任务 |
| 参数磨合 | `agents/tuning.py`（6 条规则 + 冷却期） | 并入 Self-Loop 的"策略自适应"层，并**真正读取** |
| 消息点注册表 | `backend/notification_registry.py`（66 个点） | 新增 4 个主动提醒/上传类消息点 |
| 任务队列 | `services/task_queue.py`（arq + Redis） | 上传解析、批量生成、长任务入队 |
| 智能体中心 | `routers/agent_center.py` + `AgentCenter.vue` | 扩展为"编排中心"：团队/工作流/运行/自循环/记忆 |
| 桌宠窗口 | `_devtools/jizhi-desktop/ui/pet.html` + Tauri 命令 | 双形态之一；复用同一套核心逻辑与资产 |

### 1.2 已知欠账（本次顺手还掉）

- `agents/planner.py` / `generator.py` / `evaluator.py` 是 25 行死代码 → 本次用真正的 Agent 实现替换或删除。
- `agent_prefs` 只写不读 → Planner/Generator 在调用时读取难度、任务量、关心频率。
- `tuning.py` 先 `sleep(24h)` 再干活 → 改为启动后先跑一轮，再按日循环。
- 小基的"智能体进度条"是假动画 → 换成真实 run 事件流。
- `useXiaojiAvatar.js` 只有 5 张静态图 → 扩展为 manifest 驱动的状态机（见前置文档）。

### 1.3 结论

**不重建，做增量。** 新代码集中在 `backend/agents/runtime/`、`backend/services/patrol.py`、`backend/services/doc_ingest.py`、`frontend/src/xiaoji/`，老接口保持兼容。

---

## 二、总体架构

```
┌─────────────────────────────────────────────────────────────┐
│ ① 交互层                                                     │
│   page（页面驻扎）  home（小基主页）  pet（桌宠）  popup（小窗） │
│   共用：XiaojiCore（状态机/API/上传/意图）+ 资产 manifest       │
└──────────────────────────┬──────────────────────────────────┘
                           │ 事件 / SSE / 上传
┌──────────────────────────▼──────────────────────────────────┐
│ ② 编排层                                                     │
│   Conductor（小基）→ 复杂度路由 L0/L1/L2/L3                   │
│   → Scheduler（优先级/并发配额/预算/取消）                    │
│   → DAG Executor（顺序/并行/条件/循环/子工作流/检查点）        │
└──────────────────────────┬──────────────────────────────────┘
                           │ A2A 消息
┌──────────────────────────▼──────────────────────────────────┐
│ ③ Agent 层                                                   │
│   planner 规划 · retriever 检索 · generator 生成              │
│   evaluator 评估 · verifier 校验 · conductor 汇总             │
└──────────────────────────┬──────────────────────────────────┘
                           │ ToolCall
┌──────────────────────────▼──────────────────────────────────┐
│ ④ 工具层                                                     │
│   ToolRegistry：题库/沙箱/文档解析/视觉/LLM/TTS/DB/通知       │
│   ParallelExecutor：并发 + 超时 + 重试 + 熔断 + 降级 + 预算    │
└──────────────────────────┬──────────────────────────────────┘
                           │ 读/写
┌──────────────────────────▼──────────────────────────────────┐
│ ⑤ 记忆层 M0–M4                                               │
│   工作 / 会话 / 情节 / 语义 / 程序                            │
│   读：按 Agent 作用域组装 MemoryPack；写：验证后门禁写入       │
└──────────────────────────┬──────────────────────────────────┘
                           │ 轨迹
┌──────────────────────────▼──────────────────────────────────┐
│ ⑥ 观测层                                                     │
│   agent_runs / agent_run_steps / agent_messages               │
│   校验报告 / 置信度 / 成本 / 延迟 / 降级计数 / 基准对比        │
└─────────────────────────────────────────────────────────────┘
```

### 2.1 请求分级（关键：不是所有请求都群聊）

| 级别 | 触发 | 参与方 | 预算 | 典型延迟 |
|---|---|---|---|---|
| **L0 快聊** | 默认；闲聊、答疑、情感 | 小基单 Agent | 1 次 LLM | 0.5–2s |
| **L1 单兵+工具** | 带明确知识点/需要查库/看掌握度 | 小基 + 1–2 个工具 | 1–2 次 LLM + 工具 | 2–6s |
| **L2 团队** | 出题、计划、评估、需要交叉校验 | planner + generator + verifier + conductor（retriever 按需） | 3–8 次 LLM + 工具 | 8–25s |
| **L3 后台** | 上传解析、批量出题、长报告 | 入 arq 队列；完成后通知 | 按任务预算 | 1–10min |

路由依据：意图、约束数量、是否需要"正确性保证"、用户历史（该知识点是否反复错）、成本余量。
**默认降级**：判不准就走 L0/L1；只有明确的生成/评估/计划/上传才升 L2/L3。

### 2.2 目录规划

```
backend/agents/runtime/
  __init__.py
  registry.py       # Agent/Tool 定义、版本、能力画像
  router.py         # 复杂度路由（复用 intent_router）
  scheduler.py      # 优先级、并发配额、预算、取消
  dag.py            # DAG 执行器（fanout/when/loop/checkpoint）
  bus.py            # A2A 消息总线 + 持久化
  memory.py         # MemoryPack 组装 + 写入门禁
  verifier.py       # 统一校验入口
  budget.py         # token/成本/时间预算
  tools/
    __init__.py
    registry.py
    executor.py     # 并发 + 熔断 + 降级
    bank.py         # 题库检索
    sandbox.py      # 代码沙箱
    docs.py         # 文档解析/切片
    vision.py       # 识图/OCR
    llm.py          # 文本生成
    notify.py       # 消息点
backend/services/
  patrol.py         # 主动巡检信号管道
  patrol_scheduler.py
  doc_ingest.py     # 上传 → 解析 → 提纲
  upload_jobs.py    # 上传任务状态机
frontend/src/xiaoji/
  core/             # 框架无关：state/api/bus/manifest/upload
  vue/              # XiaojiAvatar/Host/Popup/FileDrop/SquadPanel
  profiles/         # 页面 Profile
frontend/src/components/xiaoji/
  MiniPractice.vue  # 小窗做题
  UploadCard.vue    # 上传/确认/生成结果卡
```

---

## 三、核心一：A2A 群聊（从"单线分发"到"后台开会"）

### 3.1 为什么不是"让 Agent 自由群聊"

自由群聊好看但不可控：谁先说、什么时候停、说多少轮、错了谁负责，全是模型即兴决定。工程上会变成：延迟不可预测、成本不可控、结果不可复现——恰好是赛题批评的"难收敛、不可解释"。

**采用"结构化 A2A"：DAG 做骨架，LLM 做节点内决策，讨论只在有界的校验-修复环里发生。**

- 骨架负责：谁依赖谁、哪些能并行、失败怎么回退、最多几轮。
- LLM 负责：拆解任务、生成候选、给出批评、决定是否打回。
- 用户看到：小基团队在"开会"，每一步都有真实状态与产物。

### 3.2 Agent 团队定义

| Agent | 角色 | 工具 | 记忆范围 | 主要产出 |
|---|---|---|---|---|
| **小基 Conductor** | 队长：路由、汇总、对用户说话 | chat、inbox、tts | M1–M4 读；M2 写 | 用户回复 / 卡片 |
| **规划 Planner** | 拆任务、选工作流、定成功标准 | mastery_lookup、bank_stats、memory_read | M3–M4 读 | `Plan` JSON（步骤/依赖/验收标准） |
| **检索 Retriever** | 题库、知识块、掌握度取证 | question_search、doc_chunks、mastery_lookup | M3 读 | `EvidencePack` |
| **生成 Generator** | 出题、讲解、计划正文 | llm、vision、sandbox（示例验证） | M3 读 | 候选 JSON |
| **评估 Evaluator** | 批改、诊断、归因 | llm_judge、sandbox、record_lookup | M3 读 | `Evaluation` JSON |
| **校验 Verifier** | 独立校验，能否决任何人 | schema_check、duplicate_check、sandbox、llm_crosscheck | M4 读；M3 写证据 | `Verdict` JSON |

> 现有 Agent Center 的 5 张卡片保留（chat/plan/generate/evaluate/xiaoji），**新增第 6 张校验 Agent**。卡片数据来自真实 `agent_runs`，不再是空账。

### 3.3 A2A 消息协议

```json
{
  "run_id": "run_01J...",
  "seq": 12,
  "from": "verifier",
  "to": "generator",
  "kind": "critique",
  "content": "第 2 题答案 B 与解析矛盾：解析推出 C。",
  "data": { "item_id": "q2", "checks": [{"name": "answer_explanation", "ok": false}] },
  "confidence": 0.93,
  "refs": ["step_7", "q2", "chunk_3"],
  "created_at": "2026-10-30T..."
}
```

`kind` 只允许：`task | proposal | critique | verdict | result | escalation`。
**约束**：每条消息必须带 `run_id + seq + from + kind`；没有证据（`refs`）的否决无效；同一 `run` 内 `seq` 单调递增。这样整场"会议"可回放、可审计、可复现。

### 3.4 工作流模板（P0 三条）

**① `question_gen`（聊天出题 / 定向出题）**

```
planner ──► retriever ──► generator(fanout=N) ──► verifier(逐题)
                │                                   │
                └──────────────► 失败项 ──► generator(repair, ≤1 轮)
                                                    │
                                               conductor 汇总
```

- planner 先读 M3（薄弱点/偏好）与 `agent_prefs`，定难度、题型、题量、成功标准。
- retriever 并行取：题库同类题、用户掌握度、最近错题主题。
- generator 一次出 N 题（N≤5），每题带 `source_ref`（题库题号或源文块）。
- verifier 逐题并行校验；失败项打回 generator 修复一次；仍失败则丢弃并如实报告。
- conductor 只汇总通过校验的题，并把"选题依据/丢弃原因"讲清楚。

**② `evaluate`（批改/学情分析）**

```
retriever ──► evaluator ──► verifier ──► conductor
     └──► sandbox(编程题) ──┘
```

**③ `file_to_questions`（上传文件生成题目）**

```
doc_ingest ──► planner(提纲/题量) ──► 用户确认 ──► generator(fanout)
     ──► verifier(逐题 + 源文落地) ──► conductor(题集卡)
```

> 三条模板都用同一执行器；新增场景 = 加一个 `WORKFLOWS` 字典项，不改执行器。
>
> **现状（2026-11-15）**：注册表共 **8 个工作流（6 ready / 2 planned）**。
> 本节三条是 P0 起点；后续新增的 `question_gen_quick`、`tuning_debate`、
> `exam_analysis`、`exam_gen`、`exam_video` 见 §18。

### 3.5 并发策略：流水线，不是栅栏

**不要 `gather` 等所有题生成完再统一校验。** 正确做法是流水线：

- 第 1 题生成完 → 立即进 verifier；
- 第 2 题还在生成时，第 1 题可能已经在修复；
- 用户看到的是"逐题通过"，不是长时间空白后一次性弹出。

实现：`asyncio.Queue` 连接各阶段；每个节点完成即写 `agent_run_steps` 并推 SSE 事件。这样最慢的一条链决定总时长，而不是各阶段最慢之和。

### 3.6 动态调度

| 维度 | 策略 |
|---|---|
| 任务优先级 | 用户在前台等待 L2 > 后台 L3；同一用户最多 2 个并发 run |
| Agent 负载 | 每 Agent 一个信号量（默认 3），队列满时降级到单 Agent |
| 能力匹配 | 简单题 qwen-flash；难题/校验 qwen-plus；视觉 qwen3-vl-flash |
| 预算 | 每 run 设 `max_llm_calls / max_cost / deadline`；超限降级（少出题、跳过二次校验） |
| 取消 | 用户关闭小窗/切页 → `cancel_event` → 当前节点完成即止，已产出保留 |
| 失败回退 | 节点失败 → 重试 1 次 → 降级工具 → 仍失败则上报 conductor，如实说明 |

### 3.7 结果校验（Verifier）

校验分四层，逐层加价：

| 层 | 检查 | 成本 |
|---|---|---|
| 1 结构 | JSON schema、题型必填字段、选项唯一、答案键存在 | 零 |
| 2 规则 | 选择/判断/填空答案合法；解析与答案一致；难度在区间 | 零 |
| 3 确定性 | 编程题真跑测试用例；计算题用沙箱复算 | 低 |
| 4 交叉 | 独立模型复核"答案是否被解析支持""是否被源文支持"；与题库查重 | 中 |

置信度 = 各层加权得分。`≥0.75` 自动通过；`0.5–0.75` 展示但标注"建议核对"；`<0.5` 丢弃/修复。
**任何被丢弃的题都记录原因**，在结果卡上显示"2 道未通过质检已丢弃"，不假装全成功。

### 3.8 用户看到的"群聊"

`SquadPanel.vue` 订阅 `GET /agents/runs/{id}/events`（SSE），显示：

```
规划：拆成 3 步——取薄弱点 → 出 5 题 → 逐题校验
检索：找到 12 道同类题，薄弱点「函数单调性」近 7 天错 4 次
生成：第 1/5 题完成
校验：第 1 题通过（0.91）
生成：第 2/5 题完成
校验：第 2 题打回——答案与解析不一致
生成：第 2 题已修正
...
小基：5 道里 4 道通过，1 道仍在修，先做这 4 道？
```

这不是装饰：每一条都对应 `agent_messages` 里的一行，可以点开看完整输入输出。

### 3.9 任务中心合并：run 即任务（2026-10-31 落地）

「任务中心」和「智能体中心」原本是同一件事的两个叫法——都该看
「谁的哪次运行、跑到哪、结果在哪」。因此不新建 `/tasks`，统一用 `agent_runs`：

- `agent_runs` 补 `title / link / progress / stage`，智能体中心列表、RunBoard、
  小基进度环共用 `GET /agents/runs`（`active=true` 只看未结束）
- 上传任务：`upload_jobs` 仍保留用户确认状态机，通过 `run_id` 关联一条 run；
  解析阶段写 `parse / plan` 节点，生成阶段写 `generate / verify / aggregate`
- 长任务迁移：`upload.parse` / `upload.generate` 进 arq + Redis，
  API 进程不再用 `asyncio.create_task`；重启、多 worker 不丢任务
- 取消统一：`POST /agents/runs/{run_id}/cancel` 先试进程内 DAG run，
  否则按 `upload_jobs.run_id` 转发给 `request_cancel`
- 边界：run 表示「一次任务」，**用户确认闸门仍由 `upload_jobs.status` 把守**；
  不要用 run 状态替代业务状态机

**2026-11-02 任务控制层**：在「run 即任务」上补执行控制，而不是另建一套：

- `agent_runs` 补 `kind / queue_pos / pause_requested / paused_at / checkpoint /
  heartbeat_at / lease_owner / attempt / retry_of / deleted_at / updated_at`；
  `upload_jobs` 补 `pause_requested / paused_at / pause_stage / arq_job_id`
- 新增 `upload_job_units`（种子 × 题型单元检查点）与 `reorder_agent_runs` RPC
- **每用户串行**：`services/task_queue.py` 的 Redis 锁 + DB 队列头检查；
  非队首延迟重入，不占 worker；进程内 DAG 也走同一守卫
- **暂停**只做协作式检查点：上传生成按题落盘后写 `paused`，
  继续时跳过 `done` 单元；解析开始后、单次调用、DAG 运行中不支持暂停
- **删除**只删任务记录/临时文件，不删产出；**重试**优先新 run（`retry_of`），
  上传生成只在未落库时可从单元检查点续跑
- 迁移前提：先执行 `backend/sql/agent_orchestration.sql`，再重启 API 与 worker

---

## 四、核心二：后台主动巡检（Proactive Self-Loop）

### 4.1 它不是"定时推送"，是"信号 → 决策 → 投递 → 行为回流 → 自适应"的闭环

现有 `daily_scheduler` 只做"到点发每日推荐"；`tuning.py` 只做"每天调参数"。两者都不看用户是否真的响应。
本次把两件事合成一条 **Self-Loop 管道**：

```
采集（DB 批量查询）
  → 规则评估（确定性，零 LLM）
  → 优先级打分（紧急度 × 影响 × 接受度 − 打扰成本）
  → 文案合成（可选 1 次 LLM）
  → 投递（站内信 / 页面气泡 / 桌宠）
  → 行为回流（act / dismiss / snooze）
  → 自适应（阈值、频率、规则权重）
```

### 4.2 规则清单（P0 八条）

| rule_key | 触发条件 | 建议动作 | 冷却 |
|---|---|---|---|
| `review_gap` | 近 3 天没错题复习，且错题 ≥5 | 挑 3 道错题提醒复习 | 2 天 |
| `inactive` | 近 3 天无学习行为 | 关心 + 给一个 5 分钟小任务 | 3 天 |
| `plan_behind` | 计划完成率 <50% 连续 3 天 | 建议调整任务量/节奏 | 3 天 |
| `streak_risk` | 连续学习 ≥3 天，今天 20:00 后仍无记录 | 提醒保住连击 | 1 天 |
| `mastery_stuck` | 同一知识点 7 天内错 ≥3 次 | 定向练习/讲解视频 | 3 天 |
| `upload_pending` | 上传已生成题集但 24h 未做 | 提醒"题还热着" | 1 天 |
| `exam_countdown` | 倒计时 ≤3 天 | 冲刺建议 | 1 天 |
| `verification_warning` | 最近一次团队 run 通过率 <60% | 告知并建议重生成 | 7 天 |

> 规则全部**确定性**，不花 LLM 钱；只有"要不要发、怎么措辞"才可选调一次 qwen-flash。
> 新用户（无学习记录）不打扰；考试/全屏模式下只入 inbox，不弹气泡。

### 4.3 优先级与打扰控制

```
score = urgency(0–1) × impact(0–1) × receptivity(0–1) − interruption_cost(0–1)
```

- `receptivity` 是该用户对同类提醒的历史接受率（act / delivered），初始 0.5。
- 每人每天最多 1 条主动提醒（可在设置里调 0/1/3）；免打扰时段默认 23:00–07:00。
- 同一 `dedupe_key`（规则 + 对象 + 日期）只发一次；未读不重复发，聚合计数。
- **安全类**（考试倒计时、账号异常）不受频率上限约束。

### 4.4 投递与回流

- 写 `notifications`（新增 `learning.proactive_reminder`，聚合型）+ `patrol_events` 一行。
- `GET /xiaoji/inbox` 返回待投递事件；页面小基/桌宠/主页各自按 `mode_hint` 展示。
- 用户点"去做"→ `POST /patrol/events/{id}/act`；点"不用了"→ `dismiss`；"晚点"→ `snooze`。
- **只有 act 才算转化**；打开提醒不算（避免"点了就算成功"的假指标）。

### 4.5 自适应（这才是 Self-Loop）

| 观察 | 调整 |
|---|---|
| 同类提醒连续 3 次被 dismiss | 该规则对该用户降权 14 天；不删规则 |
| 同类提醒 act 率高 | 提高频率上限（仍受每日总上限约束） |
| snooze 到具体时间 | 按 snooze 时间重投，不重新计冷却 |
| 用户主动完成了建议 | 记为正样本，提升该规则的 `receptivity` |
| 某规则长期 0 转化 | 在 Agent Center 标为"低效规则"，提示运营/用户关闭 |

同时把 `tuning.py` 的 6 条参数规则接进同一张观察表：调参后 7 天内指标是否改善，没改善则回滚（保留 `agent_tuning_log` 的旧值）。这样"参数自适应"第一次有了效果验证，而不是只写不读。

### 4.6 指标（Agent Center > 自循环）

- 投递数、打开率、行动率、 dismiss 率、平均行动时长；
- 每条规则的转化率与近 30 天趋势；
- 调参前后对比（计划完成率、正确率、复习率）；
- 明确展示"本周系统为你调整了什么、为什么、效果如何"。

---

## 五、核心三：并发工具调度与记忆进化

### 5.1 ToolRegistry：每个工具都有"身份证"

```python
@dataclass(frozen=True)
class ToolSpec:
    key: str                 # bank.search
    name: str
    description: str
    input_schema: dict
    output_schema: dict
    timeout_ms: int = 8000
    retry: int = 1
    max_concurrency: int = 4
    cost_class: str = "free" # free / cheap / expensive
    degradation: str = ""    # 降级到的工具 key
    circuit: dict = ...      # 失败阈值/冷却
    enabled: bool = True
```

工具清单（P0）：

| key | 能力 | 超时 | 降级 |
|---|---|---|---|
| `bank.search` | 本地题库/生成题检索 | 2s | 退化为 LLM 生成 |
| `bank.by_ids` | 按 id 取题 | 1s | 跳过 |
| `mastery.lookup` | 掌握度/错题聚合 | 2s | 用最近记录估算 |
| `sandbox.run` | 代码执行/判题 | 10s | 退化为静态审查（置信度降低） |
| `docs.parse` | PDF/PPTX/DOCX/XLSX/图片解析 | 30s | 退化为只提取文本层 |
| `vision.ocr` | 图片/扫描页识别 | 15s | 让用户补文字 |
| `llm.generate` | 文本生成 | 55s | 换更小模型/返回部分结果 |
| `llm.judge` | 批改/校验 | 55s | 退化为规则校验 |
| `notify.push` | 消息点 | 3s | 只写库不推送 |
| `memory.read/write` | 记忆读写 | 2s | 读空/跳过写 |

### 5.2 ParallelExecutor：并发 + 预算 + 熔断 + 降级

- **并发**：独立工具用 `asyncio.gather(return_exceptions=True)`；每个工具独立信号量；全局最多 8 路。
- **预算**：每次 run 有 `max_calls / max_cost / deadline`；每次调用前扣减，超限走降级而不是硬失败。
- **熔断**：Redis 共享状态 `closed → open → half-open`；连续 5 次失败/60s 打开，30s 后半开试一次；成功即闭合。Redis 不可用时退化为进程内状态。
- **降级**：优先返回"部分可用"结果，并在 `agent_run_steps.degraded=true` 里留痕；用户看到的文案也要如实（"题库暂时查不到，我直接按知识点出题"）。
- **取消**：`cancel_event` 传播到每个 tool；未开始的取消，进行中的等超时或完成。

**"狂暴并发"不等于无限并发**：真正的工程能力是**在预算和限流下并发**。否则演示时一次 429 就全盘失败。

### 5.3 记忆分层：M0–M4

| 层 | 内容 | 存储 | 生命周期 | 谁读 |
|---|---|---|---|---|
| **M0 工作记忆** | 当前 run 的中间产物、候选、校验结果 | `agent_runs.state` | 随 run | 所有节点 |
| **M1 会话记忆** | 最近 10 条原文 | `xiaoji_messages` | 会话 | conductor |
| **M2 情节记忆** | 滚动摘要 + 关键事件时间线 | `xiaoji_memory` + `agent_memory(kind=event)` | 90 天 | conductor、planner |
| **M3 语义记忆** | 事实、薄弱点、误解标签、偏好 | `agent_memory(kind=fact/weakness/misconception/preference)` | 直到被反证/过期 | planner、generator、verifier |
| **M4 程序记忆** | 哪种工作流/工具/提示词对该用户有效 | `agent_memory(scope=workflow/agent, kind=strategy)` + `agent_tuning_log` | 长期 | router、planner |

### 5.4 读：MemoryPack 按作用域组装

每个 Agent 调用前，`memory.build_pack(agent, task, budget)` 返回结构化片段：

```
【你记得的】
- 薄弱点：函数单调性（近 7 天错 4 次，置信 0.86）
- 易混：奇偶性与单调性（错 3 次，置信 0.72）
- 偏好：喜欢先看例题，再看解析
- 有效策略：先出 3 道简单题建立信心，再做 2 道变式（成功率 78%）
```

- 按 `relevance × confidence × recency` 排序，取 top-k；
- 不同 Agent 拿不同切片：generator 不拿"用户情绪"，verifier 不拿"偏好"（避免被讨好）；
- Token 预算：system 800 + memory 600 + history 800 + task 400；超了先砍 M2，再砍低置信 M3。

### 5.5 写：验证后门禁

```
run 完成且 verification.pass_ratio ≥ 0.8
  → 抽取候选记忆（带证据：run_id / question_id / 原话）
  → 证据 ≥2 次，或用户明确说过
  → 去重 / 合并 / 冲突消解
  → 写 M3；策略类写 M4
```

- **置信度更新**：确认 `c = c + α(1-c)`；反证 `c = c(1-β)`；60 天半衰期。
- **冲突**：新旧矛盾时不覆盖，保留两条并标 `disputed`，下次相关任务优先验证。
- **遗忘**：用户可删；低置信（<0.2）180 天自动过期；不存原始答案全文，只存聚合与证据指针。
- **绝不让坏产出进记忆**：校验失败的题、被用户否定的解释，只写 `agent_messages` 供审计，不写 M3。

### 5.6 记忆如何改变调度（"融合进协同"）

| 记忆 | 影响的决策 |
|---|---|
| 薄弱点 | planner 选题、generator 难度、verifier 是否要求"针对该点" |
| 误解标签 | generator 出"辨析题"而不是重复同型题 |
| 偏好 | conductor 措辞、是否先举例 |
| 策略成功率 | router 选择 `quick` 还是 `team`、是否启用二次校验 |
| 无学习记录 | patrol 不打扰；planner 降低任务量 |
| 连续 dismiss | patrol 降权；conductor 少弹气泡 |

> 记忆不是"另一个 RAG 库"，它是**编排的输入**。这是本设计与普通"加个向量库"的区别。

---

## 六、小基双形态：页面驻扎智能体 × 桌宠

### 6.1 形态定义（严格切割）

| 形态 | 出现位置 | 形态 | 核心职责 | 不做什么 |
|---|---|---|---|---|
| **page 页面驻扎** | 任意业务页（`/home` 除外） | 右下/侧边小形象 + 气泡 + 快捷动作 | 页面上下文问答、解释选中、总结本页、页面动作、拖文件入口 | 不承载长对话、不做全站巡检弹窗 |
| **home 小基主页** | `/home` | 全屏小基（现有 XiaojiCall） | 完整聊天/语音/推荐/日志/团队状态/上传/做题 | 不重复页面专属动作 |
| **pet 桌宠** | 桌面壳外部、主窗口之外 | 透明置顶窗口 | 跨应用提醒、专注计时、快捷聊天/语音、拖文件、打开主程序 | 不知道页面上下文 |
| **popup 小窗** | 由 page/home/pet 唤起 | 小面板/小窗 | 简单对话、上传确认、生成进度、小窗做题 | 不做复杂设置/长报告 |

**主页 = 桌宠能力的完整版**：主页拥有桌宠的陪伴、提醒、计时、语音，同时多了团队可视化与历史记录。

### 6.2 能力矩阵

| 能力 | page | home | pet | popup |
|---|---|---|---|---|
| 页面上下文问答 | ✅ | ✅ | ❌ | ✅（继承唤起方） |
| 全站聊天 | ➡️ 开 popup | ✅ | ✅ | ✅ |
| 语音 | ➡️ 开 popup | ✅ | ✅ | ✅ |
| 文件上传生成题 | ➡️ 拖入开 popup | ✅ | ➡️ 拖入开 popup | ✅ |
| 小窗做题 | ➡️ 开 popup | ✅ | ➡️ 开 popup | ✅ |
| 主动提醒 | 气泡 | 卡片 | 桌面气泡 + 通知 | ❌ |
| 专注计时 | ❌ | ✅ | ✅ | ❌ |
| 团队实时状态 | ❌ | ✅ | ❌ | ❌ |
| 页面动作（解释/高亮/跳转） | ✅ | ❌ | ❌ | ✅（继承） |
| 跨应用提醒 | ❌ | ❌ | ✅ | ❌ |

### 6.3 统一运行时

- `XiaojiCore`（框架无关）：状态机、API 客户端、上传、意图确认、事件协议、manifest。
- `XiaojiHost.vue`（Vue）：挂在 `App.vue`，路由切换只换 Profile，不重建形象。
- `pet.html`：引入同一份 `XiaojiCore` 的轻量 bundle；不再各写一套。
- 资产：`public/xiaoji/xiaoji_manifest.json` 统一管理循环/一次性/静态降级；页面与桌宠共用。
- 事件：Web 用 `xiaojiBus`；桌面用 Tauri `emit/listen`；后端 `inbox` 做持久化兜底。

### 6.4 模式仲裁

```
Web：
  当前路由 → page 或 home
  任何形态 → 可开 popup

桌面：
  主窗口可见且聚焦 → page / home
  主窗口最小化/隐藏 → pet 为主
  桌宠可常驻可见（设置开关）；"先躲起来"仍是唯一收起入口
  page/home 与 pet 同时存在时：
    - 提醒只由一处弹气泡（按 mode_hint 选，避免双弹）
    - 文件拖到谁身上，谁开 popup
```

### 6.5 页面 Profile（沿用前置设计）

每个页面只配置：出现位置、默认表情、触发事件、气泡文案、允许的快捷动作、是否隐藏。
Profile 结构、事件总线、文案规则见 `XIAOJI_PAGE_AGENT_DESIGN.md` 第四、五节，本次不重复。
新增字段：

```js
{
  id: 'do-question',
  context: () => ({ questionId, stem, options, userAnswer, isCorrect }),
  actions: [
    { key: 'explain', label: '讲讲这题', run: 'explain_current' },
    { key: 'upload', label: '传份资料出题', open: 'popup:upload' },
  ],
  hideOn: ['modal:open', 'exam:fullscreen'],
}
```

### 6.6 小窗（popup）状态机

```
closed
  → chat           （普通对话）
  → upload_intent  （拖入文件/点上传）
  → confirm        （小基给出提纲与题量建议，等用户确认）
  → generating     （进度 + 可取消）
  → practice       （逐题作答 + 可随时问小基）
  → summary        （正确率/错题/再来一批）
```

- 小窗可以在 `practice` 时侧滑出对话，不打断做题。
- 关闭小窗不丢任务：生成继续在后台跑，完成写 inbox；下次打开显示"上次的题好了"。
- 小窗状态存 `sessionStorage`，刷新恢复；跨设备不保证。

---

## 七、上传文件生成题目

> **核心原则：上传不是 OCR + 出题，而是"理解文档 → 抽象出可问的命题 → 用户确认 → 按命题出题 → 校验命题是否真的被考到"。**
> OCR 只解决"字是什么"；抽象解决"这份文件里什么值得问、能怎么问、问了算不算数"。
> 这份文件可能是一份没有小标题的报告、一页白板照片、一张数据表——**不能假设它天生就有知识点和题目**。

### 7.1 支持范围与"出题适配度"

| 类型 | 扩展名 | 解析方式 | 出题适配度 | P0 |
|---|---|---|---|---|
| PDF（文本层） | `.pdf` | `pypdf` / `pymupdf` 文本 | 看内容，通常高 | ✅ |
| PDF（扫描件） | `.pdf` | `pymupdf` 渲染页 → 视觉 OCR | 中（看清晰度） | ✅ |
| PPT/PPTX | `.pptx` | `python-pptx` 文本/表格/备注；图片页走视觉 | 高 | ✅ |
| Word | `.docx` | `python-docx` 段落/表格 | 中–高 | ✅ |
| Excel/CSV | `.xlsx` `.csv` | `openpyxl` / `csv`，表头识别 | 中（数据理解题） | ✅ |
| 图片 | `.png` `.jpg` `.webp` `.heic` | 视觉 OCR + 版面理解 | 低–高（看内容） | ✅ |
| 纯文本/Markdown | `.txt` `.md` | 直接读 | 看内容 | ✅ |
| 试题/答案 | 任意 | 识别题干/答案区 | 特殊：导入现有题或生成变式 | ✅ |
| 视频/音频/压缩包/可执行 | — | **明确拒绝**，提示可上传截图/讲义 | — | — |

> venv 里 `pymupdf / pypdf / python-docx / python-pptx / openpyxl / Pillow` 已装；
> **必须补进 `backend/requirements.txt`**，并在启动自检里检查——服务器缺可选依赖是本项目常见病根。

### 7.2 总体流水线（九步）

```
上传 → 存 Storage + upload_jobs
  → ① 解析：文本层 / OCR / 表格 / 图片 / 代码，切成带 source_ref 的块
  → ② 文档画像 DocumentProfile：这是什么文件？适不适合出题？能出几道？
  → ③ 可出题点抽象 QuestionSeeds：具体命题 + 证据 + 问法 + 难度 + 干扰项角度
  → ④ 用户确认：要不要生成？选哪些可出题点？几道？什么题型/难度？
  → ⑤ 题目蓝图 QuestionBlueprint：问法/答案/干扰项/评分点
  → ⑥ 生成：逐题绑定 seed + evidence，不自由发挥
  → ⑦ 校验：命题保真 + 源文落地 + 答案一致 + 查重 + 沙箱
  → ⑧ 留存：questions + question_sets + generation_history
  → ⑨ 小窗做题 / 资源库查看
```

**关键差别**：旧方案是"解析 → 直接生成"；新方案在中间加了 ②③④⑤——**先把"能问什么"抽象出来，再让用户决定要不要问**。这样既防幻觉，也让"抽象文件"有可出题的下限。

### 7.3 ① 解析：只负责变成结构化块

- **文本层优先**：PDF 平均每页字符数 < 80 才走 OCR，避免对可复制 PDF 白花视觉钱。
- **扫描页**：`pymupdf` 以 150 DPI 渲染 → JPEG → `qwen3-vl-flash`；每页一次，失败重试 1 次；记录 OCR 置信度。
- **PPT**：按 slide 取 `shape.text` / 表格 / 备注；纯图片页把图片对象送视觉；保留 slide 号。
- **Excel**：识别表头行（首行非空且唯一值多）；转 Markdown 表；超过 200 行按主题截断并标注。
- **代码**：按函数/类切块，保留语言、签名、注释。
- **答案区隔离**：识别"答案/参考答案/解析"章节或表格列，标记为 `answer_key`，**生成时禁止引用**；同时识别"已有题目"，供用户选择"导入"或"生成变式"。
- **切片**：按章节/幻灯片/表页切，块内保留标题层级；每块带 `source_ref={file_id,page,slide,sheet,quote}`。
- **失败如实说**：扫描件 OCR 置信度低、表格缺表头、图片模糊——不要硬生成，先告诉用户哪里看不清。

### 7.4 ② 文档画像 DocumentProfile：先判断"能不能出题"

不是每份文件都适合出题。先给文件做一次"体检"：

```json
{
  "doc_type": "textbook|slides|paper|report|notes|dataset|code|exam|image|mixed|unknown",
  "domain": "数学",
  "language": "zh",
  "structure": { "sections": 6, "tables": 2, "figures": 3, "formulas": 8, "code_blocks": 0 },
  "content_density": { "chars": 8200, "concepts": 14, "examples": 4 },
  "answer_key_present": true,
  "answer_key_refs": ["p12-13"],
  "has_existing_questions": false,
  "questionable_ratio": 0.62,
  "estimated_questions": 9,
  "warnings": ["第 3 页是扫描图，OCR 置信度偏低"],
  "recommendation": "可以出 8–10 道概念/计算题"
}
```

判定与分流：

| 情况 | 处理 |
|---|---|
| `estimated_questions ≥ 3` 且 `questionable_ratio ≥ 0.2` | 进入 ③ 抽象，展示可出题点 |
| `estimated_questions < 3` 或 `questionable_ratio < 0.2` | **不自动生成**；提示"这份文件更像观点/报告，能出题的点很少"，提供"理解题模式（3 道主问题）"或换文件 |
| `answer_key_present` | 让用户二选一：**导入现有题**（提取题干+答案）或 **生成新题**（答案区排除） |
| 扫描质量差 / 关键页缺失 | 先请用户补图或确认关键文本，不硬出题 |
| 纯数据表 | 走"数据理解题"：读数、趋势、对比、计算；要求单位与精度 |

> 这一步用规则 + 一次 qwen-flash 即可（成本约 0.004 元），但它决定了后面所有事。

### 7.5 ③ 可出题点抽象 QuestionSeeds（本功能的核心）

**"可出题点"不是一个主题，而是一条具体、可判定、有证据的命题。**

- 不合格：`"一元二次方程"` —— 太宽，模型只能自由发挥。
- 合格：`"Δ=b²−4ac 的符号决定实数根个数：Δ>0 两个不等实根，Δ=0 两个相等实根，Δ<0 无实根"` —— 具体、有源文、有干扰项空间。

每个种子：

```json
{
  "seed_id": "s3",
  "kind": "definition|fact|relation|process|comparison|classification|formula|calculation|application|argument|data_trend|causal|method|limitation",
  "concept": "一元二次方程判别式",
  "proposition": "Δ>0 有两个不等实根；Δ=0 有两个相等实根；Δ<0 无实根",
  "evidence": { "chunk_id": "c7", "quote": "……原文……", "page": 12 },
  "question_forms": ["choice", "fill", "calculation"],
  "distractor_angles": ["Δ<0 仍有两个实根", "Δ=0 与无实根混淆"],
  "difficulty": "中等",
  "questionability": 0.92,
  "self_contained": true,
  "requires_external_context": false,
  "reason": "命题明确、可客观判定、有易错点"
}
```

**可问性打分（questionability）**：

| 维度 | 权重 | 判据 |
|---|---|---|
| 清晰度 | 0.30 | 命题自洽、无歧义、不依赖未给出的上下文 |
| 可验证 | 0.30 | 能客观判对错，而不是"见仁见智" |
| 学习价值 | 0.20 | 非平凡，对应真实概念/方法，而不是常识 |
| 干扰项空间 | 0.10 | 有合理的错误选项/常见误解 |
| 证据充分 | 0.10 | 源文引用足以支撑答案 |

- `≥0.6` 才进入候选；低于阈值丢弃，并记录原因。
- **按概念去重**，同一概念最多 3 个种子，避免一份文件只出某一段的题。
- **覆盖优先**：先保证每个主题至少 1 个，再按分数补足。
- **抽象内容的特殊问法**（关键）：

| 内容形态 | kind | 怎么抽象成题 |
|---|---|---|
| 观点/论述 | `argument` | 主张是什么、论据是什么、哪项最能支持/削弱 |
| 方法/实验 | `method` | 为什么选这个方法、步骤顺序、该方法的局限 |
| 数据/图表 | `data_trend` | 读数、趋势、极值、对比、按公式计算 |
| 结论/适用条件 | `limitation` | 该结论在什么条件下成立、边界在哪 |
| 流程/操作 | `process` | 下一步是什么、顺序能否调换、漏一步会怎样 |
| 分类/对比 | `comparison` | 两类事物的关键区别、适合场景 |

> 对"抽象文件"，**允许生成更高阶的理解题**（主张/方法/局限），但必须在题干预告"根据材料"；不能假装它是教材。

### 7.6 ④ 用户确认：必须显式问"要不要生成"

上传解析完成后，小窗第一屏不是"正在生成"，而是**确认卡**：

```
我读完了：12 页课件 · 数学 · 一元二次方程
找到 9 个可出题点，建议生成 8 道
☑ 判别式与根的关系（选择/计算）
☑ 根与系数的关系（填空）
☐ 例题 3 的解题步骤（简答）
...
题量 [5] [8] [12]   题型 [选择][填空][计算]   难度 [简单][中等][困难]
[开始生成]  [先出 3 道试试]  [不生成]
```

- **没有用户确认，绝不生成**。
- 用户可展开每个种子看原文引用；可全选/反选；可改题量/题型/难度。
- 如果文件不适合出题，第一屏就是"说明 + 替代方案"，不出现"开始生成"按钮。
- 如果识别到答案区/已有题，先让用户选"导入"还是"生成新题"。

### 7.7 ⑤⑥ 蓝图与生成：不自由发挥

对每个选中的种子先生成**题目蓝图**，再生成题目：

```json
{
  "seed_id": "s3",
  "question_type": "choice",
  "stem_intent": "给出一个 Δ<0 的方程，问根的情况",
  "answer": "无实根",
  "distractors": ["两个不等实根", "两个相等实根", "无法判断"],
  "rubric": ["正确识别 Δ<0", "知道 Δ<0 对应无实根"],
  "source_ref": "c7"
}
```

生成 prompt 必须包含：种子命题、证据原文、蓝图、目标题型/难度、禁止项：

- 禁止引入文件外的知识（除非明确标"拓展"）；
- 禁止照抄答案区；
- 禁止出"以上都对/以上都不对"这种偷懒选项；
- 选择题必须 4 个唯一选项、有且只有一个正确、干扰项来自 `distractor_angles`；
- 计算题必须给完整步骤，供 Verifier 复算；
- 论述/理解题必须给评分点（rubric）。

并行：3–5 路生成，完成一道立即进 Verifier（流水线，不栅栏）。

### 7.8 ⑦ 校验：新增"命题保真"

在原有四层校验上加一层 **seed fidelity**：

| 检查 | 问题 | 手段 |
|---|---|---|
| 命题保真 | 这题真的在考种子那条命题吗？ | 独立模型判断 + 关键术语重叠 |
| 源文落地 | 答案能被 evidence 引用支撑吗？ | 引用重叠 + 模型判断 |
| 自包含 | 不看原文件能答吗？ | 题干是否缺条件；否则必须写"根据材料" |
| 答案一致 | 答案与解析矛盾吗？ | 规则 + 模型 |
| 干扰项 | 有没有两个正确/明显荒谬？ | 规则 + 模型 |
| 查重 | 和题库/历史题重复吗？ | 归一化题干相似度 >0.85 判重 |
| 确定性 | 编程/计算真对吗？ | 沙箱真跑/复算 |
| 难度 | 是否落在目标区间？ | difficulty_score 校验 |

失败 → 带着原因修复一次 → 仍失败则**丢弃并如实报告**（"2 道未通过质检：1 道源文不支持、1 道答案与解析矛盾"）。

### 7.9 ⑧ 留存：题集 + 生成历史 + 资源库

生成通过后，三处同时落库，缺一不可：

**1）`questions`（每题一行）**

```json
{
  "user_id": "...",
  "title": "...", "question_type": "choice",
  "options": {"A":"...","B":"...","C":"...","D":"..."},
  "answer": "B", "explanation": "...", "hint": "...",
  "difficulty_score": 5.2,
  "category": "数学", "topic": "判别式", "normalized_topic": "一元二次方程判别式",
  "source": "generated",
  "origin": "upload",
  "source_file_id": "...",
  "source_seed_id": "...",
  "source_ref": {"page": 12, "quote": "..."}
}
```

**2）`question_sets`（一批一行）**

```json
{
  "user_id": "...",
  "name": "《二次函数讲义.pdf》 · 10-30 生成",
  "description": "来自上传文件 · 8 道题 · 覆盖 3 个知识点",
  "set_type": "upload",
  "source": "upload",
  "source_file_id": "...",
  "upload_job_id": "...",
  "question_ids": ["q1", "q2", "..."]
}
```

**3）`generation_history`（每题一行）**

```json
{
  "user_id": "...", "question_id": "q1",
  "title": "...", "question_type": "choice",
  "category": "数学", "topic": "判别式",
  "status": "pending",
  "source": "upload",
  "set_id": "...", "file_name": "二次函数讲义.pdf",
  "upload_job_id": "..."
}
```

**资源库（`/resource-lib`）中的呈现：**

- **我的题集**：上传题集带「上传」徽标 + 文件名 + 题数；点「查看/练习」走现有 `/set-detail?id=...`，无需新页面。
- **生成历史**：每条带「上传」徽标 + 文件名；点进去可做题；可跳到对应题集。
- **筛选**：两个 Tab 各加「全部 / 手动 / 上传」筛选，不新增 Tab，避免页面膨胀。
- **题集详情/做题**：现有 `set-detail` 与 `/subject-plan/practice/submit` 已支持按题 id 从 `questions` 表取题，上传题无需特殊链路。
- **小窗做题**：直接使用同一个 `set_id`；做完后「查看题集」跳到资源库。

### 7.10 ⑨ 小窗交互（核心体验）

1. 拖文件到小基（页面/主页/桌宠）→ 小窗自动打开，文件 chip 显示。
2. "我看看这份文件……" → 解析进度（提取中/识别中/整理可出题点）。
3. **文档画像 + 可出题点确认卡**（见 7.6）——**先问要不要生成**。
4. 生成中：逐题进度 + 小基短句；可取消；可关小窗后台继续。
5. 完成：
   ```
   8 道题已生成（2 道未通过质检）
   [开始做题] [查看题集] [再来一批]
   ```
6. 做题：题干/选项/作答/即时反馈；侧边"问小基"；错题自动进错题本。
7. 总结：正确率、薄弱点、下一步建议；可"针对错题再出 3 道"。

### 7.11 额度与安全

- 每用户每日：上传文件 ≤10 份、生成题 ≤100 道（可在配置里调）；复用 `ai_quota_gate`。
- 单文件 ≤20MB；PDF ≤80 页；PPT ≤120 页；Excel ≤5000 行。
- 内容审核：复用 `sensitive_words.check_and_penalize`；命中则拒绝并说明。
- 生成审计：复用 `utils/gen_audit` / `safety_gateway`，记录 provider/model/tokens/cost。
- 答案区绝不引用；已有题目优先"导入"而不是"重出"。
- 版权提示：首次上传时提示"请上传你有权使用的资料，生成内容仅供个人学习"。
- 隐私：文件只用于本次生成；原文件默认保留 30 天，可在小窗删除；不做公开展示。

### 7.12 失败与边界（必须给出人话）

| 情况 | 小基怎么说 | 给什么出口 |
|---|---|---|
| 文件太短/信息不足 | "这份文件内容有点少，我最多能出 2 道，可能不够扎实。" | 换文件 / 只出 2 道理解题 |
| 太抽象（观点/报告） | "这更像一份报告，能出题的主要是观点、方法和数据。" | 理解题模式 / 只出 3 道 |
| 扫描模糊 | "第 3 页有点糊，可能识别不准。" | 重传该页 / 手动确认关键文字 |
| 识别到答案区 | "里面有答案，我要避开答案出题吗？" | 导入现有题 / 生成新题 |
| 全部未通过质检 | "这批题没过质检：源文不支持/答案不一致。我没有硬塞给你。" | 换可出题点重出 / 换文件 |
| 视频/音频 | "视频我暂时看不懂，你可以截图关键页或上传讲义。" | 上传截图/讲义 |

> **宁可少出，不出坏题。** 这是本功能与"上传就吐 20 道题"的产品的根本区别。

---

## 八、数据模型

> 全部 DDL 放 `backend/sql/agent_orchestration.sql`，可重复执行；RLS 沿用现有"后端 service key"惯例。

### 8.1 新增表

| 表 | 关键列 | 用途 |
|---|---|---|
| `agent_defs` | `agent_key, version, name, role, system_prompt, tools jsonb, model, config jsonb, enabled, user_id nullable` | Agent 定义/版本管理（全局 + 用户覆盖） |
| `agent_runs` | `id, user_id, workflow_key, mode, status, input jsonb, state jsonb, output jsonb, confidence, llm_calls, tokens, cost, latency_ms, error, created_at, finished_at` | 一次编排运行 |
| `agent_run_steps` | `id, run_id, node_key, agent_key, status, input, output, tool_calls jsonb, verification jsonb, degraded, retry_count, started_at, ended_at` | 节点级轨迹/检查点 |
| `agent_messages` | `id, run_id, seq, from_agent, to_agent, kind, content, data jsonb, confidence, refs jsonb, created_at` | A2A 会议记录 |
| `agent_memory` | `id, user_id, scope, kind, key, value jsonb, confidence, evidence jsonb, hit_count, last_used_at, expires_at, unique(user_id,scope,kind,key)` | 分层记忆 |
| `patrol_rules` | `rule_key, name, enabled, config jsonb, priority, cooldown` | 全局规则定义 |
| `patrol_user_state` | `user_id, rule_key, last_fired_at, last_acted_at, delivered, acted, dismissed, receptivity, suppress_until` | 每用户规则状态 |
| `patrol_events` | `id, user_id, rule_key, dedupe_key, score, title, content, evidence jsonb, status, mode_hint, delivered_at, acted_at, created_at` | 巡检事件/回流 |
| `upload_jobs` | `id, user_id, filename, mime, size, status, progress, source_type, profile jsonb, seed_count, selected_count, generated_count, passed_count, error, result_set_id, created_at` | 上传任务状态机 + 文档画像 |
| `upload_seeds` | `id, job_id, user_id, seed_key, kind, concept, proposition, evidence jsonb, source_ref jsonb, question_forms jsonb, distractor_angles jsonb, difficulty, questionability, self_contained, requires_external_context, reason, selected, generated_question_ids jsonb, created_at` | 可出题点（抽象结果），用户选择与生成溯源 |

### 8.2 补列

| 表 | 列 | 说明 |
|---|---|---|
| `questions` | `origin text default 'chat'` | `chat / reslib / mastery / upload / vocab`；与已有 `source` 并存，避免破坏旧查询 |
| `questions` | `source_file_id uuid` | 来源文件 |
| `questions` | `source_seed_id uuid` | 来源可出题点（`upload_seeds.id`） |
| `questions` | `source_ref jsonb` | `{page/slide/sheet, chunk_id, quote}` |
| `questions` | `verification jsonb` | 校验结果/置信度/丢弃原因（可选） |
| `question_sets` | `source text default 'manual'` | `manual / generated / upload` |
| `question_sets` | `source_file_id uuid` | 上传题集来源 |
| `question_sets` | `upload_job_id uuid` | 对应上传任务 |
| `generation_history` | `source text default 'generate'` | `generate / upload / vocab` |
| `generation_history` | `set_id uuid` | 所属题集 |
| `generation_history` | `file_name text` | 上传文件名 |
| `generation_history` | `upload_job_id uuid` | 对应上传任务 |
| `xiaoji_messages` | `kind` 增加 `upload` | 触点区分；已有列，仅扩值 |
| `notifications` | 新类型 | 见 8.3 |

### 8.3 新增消息点（`notification_registry.py`）

| type | group | aggregate | 说明 |
|---|---|---|---|
| `learning.proactive_reminder` | learning | ✅ | 主动巡检提醒（按天聚合） |
| `learning.upload_ready` | learning | ❌ | 上传题目生成完成 |
| `learning.upload_failed` | learning | ❌ | 上传解析/生成失败 |
| `evaluation.team_run_failed` | evaluation | ✅ | 团队 run 校验通过率过低 |

> 注册表是唯一入口：先注册再 `notify()`；未注册会 KeyError（现有设计）。

---

## 九、API 设计

### 9.1 编排

```
POST /agents/runs                    # 创建 run（workflow_key, input, mode）
GET  /agents/runs/{id}               # 状态/结果
GET  /agents/runs/{id}/events        # SSE：node/message/progress/done
POST /agents/runs/{id}/cancel
POST /agents/runs/{id}/feedback      # 结果反馈（好/不好/原因）→ M4
GET  /agents/workflows               # 模板列表 + 最近运行
GET  /agents/defs                    # Agent 定义/版本
GET  /agents/metrics?days=           # 通过率/延迟/成本/降级/基准
```

### 9.2 巡检

```
GET  /patrol/inbox                   # 待投递事件（含 mode_hint）
POST /patrol/events/{id}/act
POST /patrol/events/{id}/dismiss
POST /patrol/events/{id}/snooze      # {until}
GET  /patrol/rules                   # 规则 + 用户状态
PUT  /patrol/rules                   # 用户开关/频率
GET  /patrol/metrics                 # 投递/行动/转化
```

### 9.3 上传

```
POST   /xiaoji/upload                    # multipart → job_id；后台解析
GET    /xiaoji/upload/{job_id}           # status/progress/profile/seeds
POST   /xiaoji/upload/{job_id}/confirm   # {seed_ids, count, types, difficulty, mode}
                                         # mode = generate | import_existing | understanding
POST   /xiaoji/upload/{job_id}/generate  # 入队生成（confirm 后）
GET    /xiaoji/upload/{job_id}/result    # {set_id, questions, passed, dropped, reasons}
POST   /xiaoji/upload/{job_id}/retry     # 只对未通过的种子重出
DELETE /xiaoji/upload/{job_id}           # 删除任务、文件与可选出题点
```

> `GET` 在解析完成前返回 `status=parsing`；完成后返回 `profile` 与 `seeds`，**不自动生成**。
> `confirm` 是唯一能触发 `generate` 的入口——从 API 层保证"先问用户"。

### 9.4 资源库

```
GET /questions/set/list/{user_id}?source=all|manual|generated|upload
GET /questions/history/{user_id}?source=all|generate|upload
```

> 仅加筛选参数，不新增页面；现有 `ResourceLib.vue` / `QuestionSets.vue` / `GenerationHistory.vue` 直接复用。

### 9.4 小基

```
GET  /xiaoji/inbox                   # 合并巡检 + 上传完成 + 团队结果
POST /community/xiaoji/chat-stream   # 增加 mode=auto/quick/team 参数
POST /community/xiaoji/upload-chat   # 小窗内围绕文件的提问（带 job_id）
```

> 兼容：现有 `/community/xiaoji/chat-stream` 的 `route` 返回保留；新参数不传时行为不变。

---

## 十、前端信息架构

### 10.1 Agent Center 改造（五模块可见）

现有 `/agent-center` 保留，新增 5 个 Tab：

| Tab | 内容 |
|---|---|
| **团队** | 6 个 Agent 卡：角色、工具、记忆范围、版本、近 30 天成功率/延迟/成本 |
| **工作流** | 全部工作流模板（2026-11-15 为 8 个：6 ready / 2 planned）的只读 DAG 图 + 最近运行；点击节点看输入输出 |
| **运行** | run 列表 + 详情：节点时间线、A2A 消息、校验报告、降级标记、成本 |
| **自循环** | 8 条规则、投递/行动/转化、调参前后对比、低效规则提示 |
| **日记** | 每条自动调整的诊断/证据/变更/否决/7 天复盘；可回滚、锁定、反馈 |
| **圆桌** | 高风险/歧义决策的四 Agent 发言与主控裁决回放 |
| **记忆** | 用户薄弱点/误解/偏好/策略，置信度与证据；可删除/纠正 |
| **功能地图** | 聊天/出题/评估/计划/视频/上传/巡检/双形态 → 智能体/工具/指标，一处点穿 |

### 10.2 小基主页

- 左栏：导航 + 用户（现有）。
- 中栏：聊天/语音；新增「团队正在协作」折叠面板（SquadPanel）。
- 右栏：推荐/关心/日志（现有）；新增「待办提醒」卡（inbox）。
- 输入区：上传按钮 + 拖拽区；拖入 → 开 popup。

### 10.3 页面驻扎

- `XiaojiHost` 全局挂载；Profile 配置化。
- 页面通过 `useXiaojiPage()` 提供上下文与动作。
- 默认右下；考试/弹窗/全屏时隐藏；不挡交互。

### 10.4 桌宠

- 复用 `XiaojiCore` + manifest；透明动画/静态降级。
- 新增：`pet:inbox` 未读角标；拖文件 → 小窗；团队任务完成通知。
- 与主窗口：`pet-prefs`（已有）、`pet-state`（新增）、`pet-command`（新增）。

### 10.5 资源库（`/resource-lib`）

- 现有四个 Tab 不动：生成题目 / 我的题集 / 错题本 / 生成历史。
- **我的题集**：上传题集显示「上传」徽标、文件名、题数；「查看/练习」走现有 `set-detail`。
- **生成历史**：上传题显示「上传」徽标与文件名；点击做题，可跳题集。
- 两个 Tab 各加「全部 / 手动 / 上传」筛选；不新增 Tab。
- 上传任务失败/未生成时，在资源库顶部给一条轻提示（可关闭），不占主流程。

---

## 十一、排期（10-30 → 11-20，21 天）

> 目标：11-20 前有可运行 Demo + 方案书 + PPT + 3–5 分钟视频。
> 策略：**先打通一条演示主线，再横向铺开**。

### 第 0 周（10-30 → 11-01）：地基 + 最快见效的一步

- [ ] `agent_orchestration.sql`：10 张表 + 补列（`agent_decisions` 可随 P1 再加）；可重复执行。
- [ ] `agents/runtime/`：registry、run 状态机、SSE、trace 写库。
- [ ] `agent_defs` 6 个 Agent + 3 条工作流模板（先跑通 `question_gen`）。
- [ ] Agent Center「运行」Tab 骨架（能看 run 时间线）。
- [ ] **P0 调参日记（1–2 天，先做）**：现有 6 条规则触发时，调一次 qwen-plus 生成
      `diagnosis + evidence + diary`，写入 `agent_tuning_log` 扩展列；AgentDetail 时间线渲染。
      **不改变现有调参行为**，只加解释——这是风险最低、观感提升最大的一步。
- [ ] 冻结演示主线：**抽象文件 → 可出题点 → 团队出题 → 校验 → 小窗做题 → 资源库存留 → 巡检 → 日记/圆桌 → 记忆**。

### 第 1 周（11-02 → 11-08）：群聊 + 上传

- [ ] DAG 执行器：并行/fanout/条件/修复环/检查点/取消。
- [ ] Verifier 四层校验 + seed fidelity；置信度与丢弃原因。
- [ ] `doc_ingest`：PDF/PPTX/DOCX/图片/TXT/XLSX 解析；切块；答案区隔离；OCR 置信度。
- [ ] **DocumentProfile**：文件类型/学科/结构/可出题比例/建议题量/适不适合出题。
- [ ] **QuestionSeeds 抽象**：命题 + 证据 + 问法 + 干扰项角度 + 可问性打分；抽象内容走 argument/method/data_trend/limitation。
- [ ] **确认卡 API**：`GET` 返回 profile+seeds；`confirm` 是唯一生成入口。
- [ ] `file_to_questions` 工作流；蓝图 → 生成 → 校验。
- [ ] 留存三件套：`questions(origin=upload)` + `question_sets(source=upload)` + `generation_history(source=upload)`。
- [ ] 资源库：题集/生成历史的「上传」徽标与「全部/手动/上传」筛选。
- [ ] 小窗 popup：chat / upload_intent / confirm / generating / practice / summary。
- [ ] 拖拽上传（页面/主页/桌宠）；小窗做题复用 `/subject-plan/practice/submit`。

### 第 2 周（11-09 → 11-15）：Self-Loop + 仲裁 + 记忆 + 双形态

- [ ] 8 条巡检规则 + inbox + act/dismiss/snooze + 自适应。
- [ ] **P1 LLM 仲裁**：EvidencePack + Judge + 硬边界 + 规则回落；`agent_decisions`；回滚/锁定/反馈。
- [x] **P2 四 Agent 圆桌**：`tuning_debate` 工作流 + 主控裁决 + 圆桌 UI（2026-11-11；
  当前手动入口，自动触发待接）。
- [ ] **P3 偏好记忆**：偏好提取（形式/节奏/难度/讲解/反馈/时间/打扰）+ 置信/纠错；接入 Planner/Generator/Conductor。
- [ ] M0–M4 记忆；MemoryPack；验证后写入；Planner/Generator 读取。
- [ ] ParallelExecutor：预算/熔断/降级；接入新工作流。
- [ ] 页面 Profile 试点 3 页：`/home`、`/do-question`、`/subject-plan/:id/practice`。
- [ ] 桌宠接入 `XiaojiCore` + inbox；能力矩阵切割。
- [ ] Agent Center：自循环/日记/圆桌/记忆/团队 Tab。

> 裁剪原则：若时间不够，**P2 圆桌只做"演示触发"**（一个真实案例 + 完整轨迹），
> P1 仲裁与 P0 日记必须完整——它们才是"越用越懂你"的骨架。

### 第 3 周（11-16 → 11-20）：收口与材料

- [ ] **P4 功能绑定**：统一埋点 `feature/surface/run_id/decision_id`；功能地图；各页跳转打通。
- [ ] 日记/圆桌/记忆/自循环四页收口：空态、错误态、权限、性能。
- [ ] 基准测试：单 Agent vs 团队，30 个任务，准确率/通过率/延迟/成本。
- [ ] 性能与压力：并发 20 run；降级演练（断 Redis/断 LLM/断题库）。
- [ ] 演示视频脚本 + 录制；PPT 10–15 页；方案书 ≥5000 字。
- [ ] 部署检查：依赖、worker、任务注册、feature flag、回滚。
- [ ] 11-20 提交。

### Feature Flags

```
AGENT_TEAM_ENABLED=false        # 团队模式总开关
PATROL_ENABLED=false            # 主动巡检
UPLOAD_QUESTIONS_ENABLED=false  # 上传生成
PAGE_AGENT_ENABLED=false        # 页面驻扎
```

演示账号全开；生产默认关，验证后逐项打开。出问题可单点回滚，不用回滚整个版本。

---

## 十二、智能体中心升维：观测 — 思考 — 解释

> 现状的智能体中心是"仪表盘"：数字很多，但不懂用户；规则是 `if 完成率<50% 减任务`，冷冰冰。
> 升维目标：让它成为**会观察、会权衡、会解释、会复盘**的私人教练。
> 一句话：**规则负责发现，LLM 负责判断，多 Agent 负责辩论，日记负责解释，数据负责验证。**

### 12.1 五层闭环

```
① 观测 Observe
   行为特征（耗时/错题类型/断签/登录/视频观看）+ 学习结果 + 偏好 + 历史决策
        ↓
② 思考 Think
   规则触发「信号」而非直接改数据
   → EvidencePack（证据包）
   → LLM Judge 诊断与决策
   → 高风险/歧义时，四 Agent 圆桌博弈
        ↓
③ 解释 Explain
   调参日记：证据 + 诊断 + 改了什么 + 为什么 + 否决了什么 + 何时复核
        ↓
④ 行动 Act
   参数变更 / 提醒 / 内容推荐（有边界、有冷却、可回滚、用户可锁）
        ↓
⑤ 复盘 Review
   7 天后看指标：改善 / 无变化 / 回滚 → 写入程序记忆 M4
```

这条闭环同时是 **Agent Center 的新信息架构**：每个页面都能对应到其中一层。

### 12.2 从"硬编码"到"LLM 仲裁"

**现有 6 条规则不删，降级为"传感器"。** 它们只负责发现"这里可能有问题"，不再直接改数据。

| 现有规则 | 触发信号 | LLM 要判断的 |
|---|---|---|
| 计划完成率 <50% / >85% | 完成率、每题耗时、登录天数、错题类型 | 是题太难、时间不够、动力不足，还是计划本身不合理？ |
| 阶段节奏 <40% / >80% | 近 14 天完成曲线、任务难度 | 该降档、该升档，还是该换内容？ |
| 题集收录率 <60% / >85% | 出题后是否收藏、是否做完 | 难度不匹配，还是题目质量不行？ |
| 错题本 ≥10 且未开启 | 错题数量、重复错因 | 该开错题针对性，还是先补基础？ |
| 重做正确率 <70% | 首答/重做对比、知识点 | 错因颗粒度该加细，还是讲解方式不对？ |
| 连续 3 天没学 | 断签、登录、聊天情绪 | 需要关心、需要提醒，还是先别打扰？ |

**EvidencePack（证据包）** 每次只打包与该信号相关的特征，避免把用户全量数据塞给模型：

```json
{
  "window_days": 14,
  "signal": "plan_completion_drop",
  "behavior": {
    "login_days": 12, "study_days": 9, "streak": 4,
    "tasks_done": 22, "tasks_total": 58, "completion_rate": 0.38,
    "avg_minutes_per_question": 4.2, "baseline_minutes": 1.8
  },
  "errors": { "top_kp": ["微积分基础", "极限"], "repeat_wrong": 5, "types": ["计算题"] },
  "context": { "exam_countdown_days": 14, "recent_feedback": ["太难了", "看不懂解析"] },
  "current_prefs": { "tasks": 6, "difficulty": 7, "pace": "适中", "care": "中" },
  "preferences": { "format": "视频", "avoid": ["大段文字解析"] },
  "last_decisions": [{ "date": "2026-10-23", "change": "tasks 5→6", "outcome": "无改善" }]
}
```

**LLM Judge 输出（强制 JSON）**：

```json
{
  "diagnosis": "不是懒，是题太难导致卡住：每题耗时 4.2 分钟（基线 1.8），仍每天登录",
  "confidence": 0.84,
  "evidence_used": ["每题耗时翻倍", "计算题连错 5 道", "登录 12/14 天"],
  "changes": [
    {"agent_key": "generate", "param_key": "difficulty", "from": 7, "to": 5,
     "reason": "降低计算量，先恢复完成感"},
    {"agent_key": "plan", "param_key": "tasks", "from": 6, "to": 5,
     "reason": "略减任务量，但不砍到 4 以下，避免进度落后"}
  ],
  "actions": [
    {"type": "recommend_video", "topic": "微积分基础", "reason": "用户偏好视频"}
  ],
  "rejected": ["加提醒——用户每天都登录，不是动力问题"],
  "review_after_days": 7
}
```

**硬边界（LLM 不能越过）：**

- 只能在已知参数空间内改（`tasks/difficulty/pace/grain/mistake/care`），不能发明新参数。
- 数值范围：`tasks 1–10`、`difficulty 1–10`、单次变化 ≤2；一周最多 2 次自动调整。
- 用户锁定的参数（`auto_managed=false`）一律不碰。
- `confidence < 0.6`、JSON 不合法、模型超时 → **回落到旧的确定性规则**，并记 `fallback=true`。
- 任何变更必须有 `evidence_used` 与日记；没有证据的变更不允许落库。
- 成本上限：每用户每天最多一次 Judge 调用；多条信号合并评估。

> **为什么保留规则？** 规则是"动作空间"和最后的安全网；LLM 是"策略"。纯 LLM 会漂，纯规则会冷。混合才是工程最优。

### 12.3 调参日记（Thought Log）

每一次真正生效的调整，都生成一条**用户能读懂**的日记，存 `agent_decisions`，展示在 Agent Center：

```
2026-10-30 · 难度 7 → 5 · 任务 6 → 5
我注意到：你微积分连错 3 道，每题要 4 分钟（平时 1.8 分钟），但你每天都来。
我的判断：不是不想学，是卡住了。
所以我：把难度从 7 降到 5，任务从 6 减到 5，给你排了一条「微积分基础」视频。
我没做：加提醒——你每天都登录，提醒只会烦你。
7 天后我会回来看：如果你能做完 80%，我再把难度加回去。
[为什么这么判断] [我不同意] [别再自动改这个]
```

日记卡包含：触发信号、证据 chips、诊断、变更前后、被否决的方案、复核时间、复盘结果。
用户可展开证据（原始数据），可一键回滚，可锁定参数，可标记"我不同意"（作为负样本）。

**复盘**：`review_at` 到期后自动计算指标（完成率/正确率/耗时），写 `outcome = improved | unchanged | worse`；`worse` 自动回滚并生成一条"我调错了，已恢复"的日记。这才是真正的自我循环。

### 12.4 多智能体圆桌博弈（Multi-Agent Debate）

不是每次调参都开会——**只在歧义或高风险时触发**：

- 信号互相矛盾（完成率下降，但考试临近）；
- 变更幅度大（难度 ±2、任务 ±2）；
- Judge 置信度 < 0.7；
- 用户明确表达过冲突偏好（想提分但讨厌刷题）。

**四个 Agent + 一个主控**，各说一段，主控裁决：

| 角色 | 关注 | 典型发言 |
|---|---|---|
| 数据 Agent | 事实、趋势、薄弱点 | "近 7 天完成率 38%，但登录 7/7；计算题耗时是基线 2.3 倍。" |
| 规划 Agent | 任务量、节奏、内容安排 | "建议任务 6→4、难度 7→4，先补基础。" |
| 评估 Agent | 目标、考试、标准 | "两周后期中，微积分是重点；不能把中档题全砍掉。" |
| 小基 Agent | 用户感受、偏好、沟通 | "他昨天说'看到大题就烦'，但没说放弃；先降难度加视频，别加提醒。" |
| 主控 Judge | 权衡、边界、最终决定 | "采纳折中：难度 7→5、任务 6→5，保留 2 道中档，附基础视频；7 天后复核。" |

协议：**1 轮陈述 + 1 轮反驳（可选）+ 主控裁决**，总调用 ≤6 次，预算封顶。
过程写入 `agent_messages`（`workflow_key=tuning_debate`），前端用"圆桌"卡片实时展示——这就是评委想看的"吵架过程"，而且每一句都有证据。

> 圆桌不是表演：主控的裁决仍受 12.2 的硬边界约束；评估 Agent 的一票否决只对"减负过头"生效。

**落地（2026-11-11）**：`tuning_debate` 工作流 + `DebateRoom.vue` 已完成。
- `evidence → data / plan / evaluate / xiaoji 四路并行 → judge`；
  四票消息发给 `debate_judge`，裁决发给 `conductor`，全部写 `agent_messages`。
- 主控输出经 `tuning.apply_judge_changes` 按硬边界应用：单次 ≤2 项、
  int 幅度 ≤2、枚举逐档、7/14 天冷却、`auto_managed=false` 不碰；
  越界/冷却/锁定项写入 `skipped`，前端原样展示。
- 应用后写 `agent_prefs` + `agent_tuning_log(source=debate)`，
  同时写 `agent_decisions`（`run_id` 指向圆桌 run，无变更时 `status=proposed`）。
- 入口：Agent Center「记忆与调参」→「开一场圆桌」；API
  `POST /agent-center/debate/run`；执行复用同一个 DAG 执行器。
- 当前为手动触发；自动触发（置信度 <0.7、信号矛盾、变更幅度大）与
  7 天复盘/自动回滚仍未接。

### 12.5 个性化偏好画像（Preference Memory）

复用 M3 语义记忆，新增 `preference` 类型，记录"极端偏好"：

| 维度 | 例子 | 来源 |
|---|---|---|
| 形式 | 爱看视频，讨厌大段文字解析 | 观看时长、跳过率、显式反馈 |
| 节奏 | 喜欢每天 5 道，不接受 10 道 | 完成率、任务量调整反馈 |
| 难度 | 喜欢先易后难，或喜欢挑战 | 选题行为、放弃点 |
| 讲解 | 先看例题 / 先看定义 / 要图 | 点击与停留 |
| 反馈 | 要直接指出错误 / 要先鼓励 | 对话情绪、反馈按钮 |
| 时间 | 晚上 21:00 后效率高 | 作答时段分布 |
| 打扰 | 不接受桌面弹窗，只接受站内信 | 通知设置、dismiss 率 |

写入规则：显式表达（"我不喜欢…"）置信度高；行为证据需 ≥3 次；与"逃避难题"严格区分——
**"讨厌长解析"要尊重；"不想做难题"不能当成偏好而降标准**，只能在形式上换（视频/例题/分步提示），难度仍按教学目标走。

使用：Planner 选形式与节奏；Generator 决定解析长度、是否配视频；Conductor 决定措辞；Patrol 决定渠道与时间。
用户可在「记忆」页查看、纠正、删除每一条偏好。

### 12.6 把现有功能牢牢绑到中心

**原则：中心不产生数据，只聚合真实数据；没有 run/touchpoint 的功能不算接入。**

| 功能 | 绑定点 | 中心看到什么 |
|---|---|---|
| 小基聊天 | `xiaoji_messages.kind=chat` + `run_id` | 对话量、分流、团队触发率 |
| 出题/题集 | `questions.origin` + `question_sets.source` | 生成量、通过率、上传占比 |
| 评估/批改 | `question_records.ai_feedback` + `agent_runs` | 批改量、判错率、校验拦截 |
| 计划 | `plan_daily_tasks` + `subject_plans.source` | 完成率、调整历史 |
| 视频 | `video_library` + `watch_video` | 推荐命中、观看完成率 |
| 上传 | `upload_jobs` + `upload_seeds` | 文件类型、可出题率、丢弃率 |
| 巡检 | `patrol_events` | 投递、行动、转化 |
| 记忆 | `agent_memory` | 偏好、薄弱点、策略命中 |
| 页面小基/桌宠 | `user_actions.metadata.surface` | 各形态使用与打扰 |

**统一埋点约定**：所有新功能写 `user_actions` 时带 `metadata: { feature, surface, run_id, decision_id? }`。
Agent Center 的「功能地图」按 feature 聚合，点进去直接跳到对应 run / 日记 / 题集。

### 12.7 落地路径（不推翻重做）

| 阶段 | 内容 | 工时 | 价值 |
|---|---|---|---|
| **P0 日记** | `tuning.py` 触发后调一次 qwen-plus，生成 `diagnosis + diary`；写入 `agent_tuning_log` 扩展列；AgentDetail 时间线渲染 | 1–2 天 | 立刻从"仪表盘"变"有解释的中枢" |
| **P1 仲裁** | EvidencePack + LLM Judge + 硬边界 + 规则回落；`agent_decisions` 表；同意/回滚/锁定 | 3–4 天 | 规则退居传感器，决策有诊断 |
| **P2 圆桌** | `tuning_debate` 工作流 + 四 Agent + 主控；歧义/高风险触发；圆桌 UI | 3–4 天 | 评委可见的多 Agent 博弈 |
| **P3 偏好** | 偏好提取/置信/纠错；接入 Planner/Generator/Conductor；记忆页 | 2–3 天 | 千人千面 |
| **P4 绑定** | 功能地图、统一埋点、run/decision 关联 | 2 天 | 全站一眼看穿 |

> 用户说的"只加一次 LLM 生成日记"就是 P0，确实是最稳的第一步；P1–P2 再把它升级成真正的仲裁与圆桌。

### 12.8 数据模型与 API

**表/列**

- `agent_tuning_log` 扩展：`trigger_signal, evidence jsonb, diagnosis, confidence, rationale, alternatives jsonb, diary, model, review_at, outcome jsonb, fallback boolean`
- `agent_decisions`（P1）：`id, user_id, run_id, signal, evidence jsonb, diagnosis, confidence, changes jsonb, actions jsonb, rejected jsonb, diary, status, outcome jsonb, review_at, created_at`
- `agent_messages`：复用，`run_id` 指向 `tuning_debate` run
- `agent_memory`：`kind=preference`，`value={dimension, value, source, confidence}`
- `user_actions.metadata`：`feature, surface, run_id, decision_id`

**API**

```
POST /agent-center/tuning/run              # 触发 Judge（或入队）
GET  /agent-center/decisions?user_id=&days= # 日记列表
GET  /agent-center/decisions/{id}           # 证据/变更/被否决方案
POST /agent-center/decisions/{id}/revert    # 回滚
POST /agent-center/decisions/{id}/feedback  # 同意/不同意/别自动改
POST /agent-center/debate/run               # 手动触发圆桌（演示用）
GET  /agent-center/preferences?user_id=     # 偏好画像
PUT  /agent-center/preferences/{key}        # 用户纠正/删除
GET  /agent-center/features?user_id=&days=  # 功能地图
```

### 12.9 验收指标

- **日记覆盖率 100%**：每一条生效变更都有 `evidence + diary`；没有就拒绝落库。
- 用户查看率、同意率、回滚率、锁定率。
- 决策后 7 天改善率（完成率/正确率/耗时），按 `outcome` 统计。
- 圆桌触发率（应只在歧义/高风险时发生，避免成本失控）。
- 单次决策成本与延迟（P50/P95）。
- **"无证据变更" = 0**；**"调错自动回滚"可演示**。

### 12.10 与赛题的对应

| 赛题要求 | 本项目 |
|---|---|
| 反馈与自我优化 | Judge + 日记 + 复盘 + 回滚 |
| 结果验证 | 证据包 + 硬边界 + 7 天指标验证 |
| 多 Agent 协作 | 四 Agent 圆桌 + 主控裁决 |
| 记忆管理 | 偏好画像 + 行为证据 + 用户可纠错 |
| 工程化与落地 | 现有 6 条规则平滑升级，feature flag 可回滚 |

---

## 十三、验收与演示

### 13.1 五模块验收清单

- [ ] 团队：6 个 Agent 可注册、可版本化、可查看能力与工具。
- [ ] 编排：3 条 DAG 模板可运行；并行/条件/修复环/检查点可见。
- [ ] 调度：L0–L3 分级；同一请求可被路由到不同模式；并发/预算/取消生效。
- [ ] 工具：题库/沙箱/文档/视觉/LLM 至少 5 个真实工具；熔断与降级可演示。
- [ ] 验证：每题有校验报告；低置信可拦截；编程题真跑。
- [ ] 自循环：巡检规则命中 → 投递 → 用户 act → 规则自适应；指标可查。
- [ ] 记忆：薄弱点写入有证据；Planner 读取后改变出题；用户可删除。
- [ ] 双形态：页面小基/主页/桌宠/小窗各自能力符合矩阵；不双弹、不挡操作。
- [ ] 上传：5 类文件可解析；确认后生成；小窗做题；错题入错题本。
- [ ] 可复现：一条命令起后端 + worker；部署文档；种子数据。

### 13.2 演示主线（3–5 分钟）

1. **0:00–0:50 抽象**：先拖一份**没有小标题的项目报告/论文**到小基 → 小窗不直接出题，而是显示：
   "这是一份报告，能出题的主要是观点、方法和数据；找到 6 个可出题点" → 展开看原文引用 → 勾选 5 个 → 确认生成。
   *（这一步专门演示"不是 OCR"：从抽象内容抽象出特定命题。）*
2. **0:50–1:50 团队开会**：规划/检索/生成/校验实时状态；一道题因"源文不支持"被打回并修正；小基汇总。
3. **1:50–2:40 小窗做题**：答对/答错即时反馈；问小基"这题为什么错"；错题自动收录。
4. **2:40–3:10 留存**：切到资源库 → 我的题集出现带「上传」徽标的题集；生成历史出现 5 条；点进去继续做题。
5. **3:10–3:50 观测—思考—解释**：Agent Center 自循环页展示"复习提醒"的投递/行动/转化；
   点开一条「调参日记」看诊断、证据、改了什么、否决了什么；点「圆桌」看四 Agent 怎么吵、主控怎么裁决；
   展示 7 天复盘与"调错自动回滚"。
6. **3:50–4:20 记忆与调度**：展示"函数单调性"薄弱点与"讨厌大段文字"偏好及证据；回到出题，难度/形式已按记忆改变。
7. **4:20–5:00 指标**：团队 vs 单 Agent 的通过率/延迟/成本对比；降级演练（断题库/断 Redis）。

### 13.3 量化指标（必须真的测）

| 指标 | 基线（单 Agent 串行） | 团队模式目标 |
|---|---|---|
| 题目一次通过率 | 测 | +15pp |
| 编程题答案正确率 | 测 | ≥95%（沙箱兜底） |
| P50 延迟 | 测 | ≤1.5× 基线 |
| 单题成本 | 测 | ≤1.8× 基线 |
| 巡检行动率 | 测 | ≥25% |
| 记忆命中后正确率 | 测 | +10pp |

> 没有基线数字就先测，不要写"显著提升"。评委最反感拍脑袋指标。

---

## 十四、风险与降级

| 风险 | 影响 | 对策 |
|---|---|---|
| 范围过大做不完 | 演示翻车 | 冻结主线；P0 只做一条端到端；feature flag |
| 多 Agent 成本/延迟高 | 用户等不及 | 分级路由；预算；流水线；可取消；超时给部分结果 |
| LLM 输出不稳 | 坏题入库 | 四层校验；低置信丢弃；修复一轮；如实报告 |
| 上传解析失败 | 核心卖点失效 | 多格式降级；扫描件 OCR；失败给可操作提示；保留原文 |
| 服务器缺依赖 | 线上 500 | 补 requirements；启动自检；明确错误 |
| Redis/worker 不可用 | 长任务丢失 | `TASK_QUEUE_FALLBACK_INLINE`；任务状态可重试；inbox 兜底 |
| 桌宠与页面双弹 | 打扰 | mode_hint；inbox 已读；每处只弹一次 |
| 页面小基挡操作 | 体验差 | `pointer-events:none` 容器；考试/弹窗隐藏；可关闭 |
| 记忆写脏 | 越用越偏 | 验证后写；证据门槛；冲突保留；用户可删 |
| **LLM 仲裁调错** | 参数越调越偏 | 硬边界 + 冷却 + 置信阈值 + 规则回落 + 7 天复盘 + 自动回滚 |
| **圆桌成本/延迟失控** | 每次调参都开会 | 只在歧义/高风险触发；总调用 ≤6；预算封顶；演示可预生成一条真实轨迹 |
| **日记像"事后编故事"** | 评委质疑可解释性 | 诊断与证据**同一次 JSON 输出**；证据 chips 可展开原始数据；决策可回放 |
| **偏好误判** | 把"逃避难题"当偏好 | 显式表达优先；行为证据 ≥3 次；只换形式不降标准；用户可纠错/删除 |
| **中心数据是假的** | 一票否决 | 统一埋点；没有 `run_id/touchpoint` 的功能不算接入；中心只聚合真实表 |
| 评委质疑"是不是套壳" | 失分 | 强调真实场景、真实工具、真实校验、真实数据；展示 trace 与基准 |

---

## 十五、待拍板（我的建议）

1. **演示主线**：按 13.2 的"抽象文件 → 可出题点 → 团队出题 → 小窗做题 → 资源库存留 → 巡检 → 调参日记/圆桌 → 记忆"走。这条线同时覆盖五模块，也把"不是 OCR"和"不是 if-else"讲清楚。
2. **工作流可视化**：P0 只做**只读 DAG + 实时状态**；拖拽式编辑器放 P2。赛题写的是"可视化或代码化"，代码化 + 只读图已经满足。
3. **Agent 数量**：保留现有 5 张卡，新增**校验 Agent** 第 6 张；检索作为工具节点，不单独占卡。
4. **文件格式**：P0 支持 PDF/PPTX/DOCX/图片/TXT/XLSX；视频/音频明确拒绝；扫描件走视觉 OCR。
5. **抽象深度**：P0 自动抽 `QuestionSeeds` + 用户勾选/改题量题型难度；**允许用户手动编辑命题文字放 P1**（P0 先保证抽得准、可解释）。
6. **答案区/已有题**：P0 检测并避开答案区；"导入现有题"放 P1，避免第一版把"生成"和"导入"两条链路同时做重。
7. **资源库**：不新增 Tab，只在「我的题集」「生成历史」加「上传」徽标与「全部/手动/上传」筛选。
8. **桌宠默认**：桌面端默认可见，可"先躲起来"；主窗口最小化才把提醒交给桌宠；避免双弹。
9. **中心升维顺序**：P0 日记 → P1 LLM 仲裁 → P2 圆桌 → P3 偏好 → P4 绑定。P0 只加解释不改行为，风险最低，建议**今天就做**。
10. **圆桌触发**：只在"信号矛盾 / 变更幅度大 / Judge 置信 <0.7 / 用户有冲突偏好"时开；日常调参不开口水会，成本可控。
11. **偏好边界**：尊重"形式/时间/渠道"，不尊重"因为怕难而要求降标准"；只换讲法，不降教学目标。
12. **是否现在开工**：建议今天先落 `agent_orchestration.sql` + `agents/runtime/` 骨架 + `question_gen` 工作流 + **P0 调参日记**；明天做 `DocumentProfile + QuestionSeeds`，先把"抽象文件"这条演示跑通。

---

## 十六、实现进度（2026-10-30）

> 数据库迁移已在真库执行（`backend/sql/agent_orchestration.sql`，11 张表 + 补列全部可读）。

### 已完成并验证

| 模块 | 落点 | 验证 |
|---|---|---|
| 数据层 | `agent_orchestration.sql`；`agent_runs/steps/messages/memory/decisions`、`patrol_*`、`upload_*` | 真库逐表/逐列查询通过 |
| P0 调参日记 | `agents/tuning.py` + `agent_decisions` + `DecisionTimeline.vue` | 真库写入 + qwen-plus 日记生成通过 |
| Agent 运行时 | `agents/runtime/`（registry/store/dag/runners/workflows） | `question_gen` dry-run 5 节点全通过；A2A 消息/轨迹落库 |
| 编排 API | `routers/agents.py`（run/SSE/cancel/workflows/defs/metrics/memory） | OpenAPI 路由可见；dry-run 端到端通过 |
| 工作流 UI | `WorkflowPanel.vue`（团队/DAG/轨迹/dry-run） | 前端构建通过 |
| 上传抽象 | `services/doc_ingest.py` + `doc_profile.py` + `question_seeds.py` | 真实 PPT 文本文件抽出 8–10 个可出题点，证据可定位 |
| 上传生成/留存 | `routers/upload_questions.py` + `services/upload_generate.py` | 真用户端到端生成 1 题、建题集、写生成历史、清理通过 |
| 小窗 | `XiaojiUploadPopup.vue` + `api/xiaoji.js` + `App.vue` 全局拖拽 | 前端构建通过 |
| 主动巡检 | `services/patrol.py` + `patrol_scheduler.py` + `routers/patrol.py` + `PatrolInbox.vue` | 真用户命中 `mastery_stuck`，投递/act/metrics 通过 |
| 记忆 M3/M4 | `services/agent_memory.py` + `MemoryPanel.vue`；做题回写薄弱点；planner 读记忆 | 真库写入/读取/置信度衰减通过 |
| 页面驻扎 | `XiaojiPageHost.vue` + `App.vue`：可拖动、92×122 透明抠图、全局菜单、5 条透明动画 WebP 循环 + 待机随机动作 | Playwright 实测拖动/气泡/菜单/表情切换 |
| 框架化页面总结 | `xiaoji/pageFrameworks.js` 本地模板（0 token）+「让小基细说」按需调模型 | 个人中心总结实测 |
| 框选区域截图 | `html2canvas(foreignObjectRendering)` → `ScreenshotCropper.vue` 拖拽框选 → `POST /agents/image-analyze`（不落库/不传 Storage） | 框选 + 视觉模型返回实测 |
| 动画资产 | `public/xiaoji/xiaoji_{idle,happy,thinking,speaking,sleeping}_loop.webp`（300×400/10fps/完美 alpha，约 3.2MB）；`public/stickers/*.gif` 社区表情包（200×200/白描边） | 浏览器内透明循环 + GIF 实测 |
| 主页透明抠图 + 声波 | 去掉 3D 球；透明 WebP 直接放页面；待机每 7–14 秒随机 happy/thinking/sleeping；`XiaojiWaves.vue` 两侧 6 条细长曲线，仅 speaking 时显示并波动；状态签跟随 displayStatus | Playwright 实测点击说话/随机动作/状态签 |
| 上传弹窗 | 居中显示；multipart Content-Type / 轮询竞态修复 | 中心坐标 720,450 实测；生成结果可出 |

### 待做（按优先级）

1. **P1 LLM 仲裁（未做）**：把 `tuning.py` 的「规则直接改参数」升级为
   「EvidencePack → Judge → 有边界地改」；P0 目前只加日记，未改行为。
2. **P2 四 Agent 圆桌（2026-11-11 已做，手动触发）**：`tuning_debate` 工作流 +
   主控裁决 + `DebateRoom.vue`；自动触发（置信 <0.7 / 信号矛盾 / 幅度大）仍未接。
3. **页面事件总线（2026-11-11 已做）**：答题对错/生成完成 → 页面小基气泡；
   `xiaoji/bus.js` + `xiaoji/reactions.js`，首批接入练习/做题/生成/计划页。
4. **动画资产扩展**：已有 5 条基础循环的完美 alpha WebP + GIF 表情包；还差首批 5 个新表情（focused/surprised/confused/encouraging/celebrating）。**图像编辑模型（qwen-image-edit-max/plus/edit、wanx2.1-imageedit）当前全部 403，需先在 DashScope 控制台开通**；`to_*`/`from_*` 过渡剪辑也未接。
5. **桌宠统一运行时**：`pet.html` 接 `XiaojiCore` + `/patrol/inbox`，并换成同一套 WebP 循环；与页面小基共享资产与状态。
6. **基准与材料**：单 Agent vs 团队 30 任务对比、并发/降级演练、视频/PPT/方案书。

### 并行实现说明（避免下次踩坑）

上传功能曾有两套并行实现：另一套（`upload_questions.py` + `doc_profile.py` + `upload_generate.py` + `XiaojiUploadPopup.vue`）是完整的纵向切片，**最终采用它**；我重写了 `doc_ingest.py` / `question_seeds.py` / `upload_jobs.py` 以匹配其接口，并删除了重复的 `routers/xiaoji_upload.py`。后续只改这一套。

---

## 十七、2026-11-11 落地记录：调参圆桌

> 这一章只记录**代码里真实存在的东西**；设计目标仍看第十二章。

### 17.1 工作流

`backend/agents/runtime/workflows.py` 新增 `tuning_debate`（status=ready）：

```
evidence ──► data ─────┐
         ├─► plan ─────┤
         ├─► evaluate ─┼─► judge
         └─► xiaoji ───┘
```

- `evidence`（`debate_context`）：`routers.agent_center._collect` 拉 16 张表 →
  `tuning._build_evidence` 压成证据包；当前参数从 `tuning._fetch_context` 读。
- 四路发言节点没有互相依赖，DAG 会同时启动；`judge` 等四票到齐。
- `Node.to_agent` 新增：四票消息发给 `debate_judge`，裁决发给 `conductor`。
- `Workflow.final_key` 新增：`tuning_debate` 的最终产物是 `judge` 节点，
  `dag.execute` 不再只认 `aggregate/conductor`。
- 预算沿用默认 6 次 LLM / 120 秒；四个角色 + 主控各 1 次，共 5 次。

### 17.2 角色与输出

| 节点 | 角色 | 输出 |
|---|---|---|
| `data` | 数据 Agent：事实、趋势、异常 | `stance / points / evidence_used / proposal` |
| `plan` | 规划 Agent：任务量、节奏、内容 | 同上 |
| `evaluate` | 评估 Agent：目标、考试、标准 | 同上，可一票不调 |
| `xiaoji` | 小基 Agent：感受、偏好、沟通 | 同上 |
| `judge` | 主控：权衡、边界、裁决 | `diagnosis / changes / rejected / diary / review_after_days` |

- 四个角色只提案，不改参数；主控裁决后由
  `tuning.apply_judge_changes` 统一应用。
- 主控置信度 <0.6 时强制不改参数，只写诊断。
- LLM 失败/JSON 不合法：角色返回"这次没想清楚"的降级发言；主控返回
  "本轮不改参数"，不会让整个 run 失败。

### 17.3 硬边界

- 参数空间：`plan.tasks`(1–10)、`plan.pace`、`generate.difficulty`(1–10)、
  `generate.mistake`、`evaluate.grain`、`xiaoji.care`。
- 单次最多 2 项；int 幅度 ≤2；枚举逐档；同参数 7/14 天冷却；
  `agent_prefs.auto_managed=false` 不碰；本周 `source=auto` 已达 2 次时只建议。
- 越界/冷却/锁定项写入 run 输出的 `skipped`；前端在裁决卡里原样展示，
  不假装成功。
- 应用后写 `agent_prefs` + `agent_tuning_log(source=debate,trigger_signal=tuning_debate)`；
  同时写 `agent_decisions`（`run_id` 指向圆桌 run；无变更时 `status=proposed`）。

### 17.4 API / 前端 / 验证

- `POST /agent-center/debate/run?user_id=`：已有运行中的圆桌则复用；
  执行复用 `routers.agents.start_workflow_run` 与同一个 DAG。
- `frontend/src/components/DebateRoom.vue`：Agent Center「记忆与调参」入口；
  四张 Agent 卡 + 主控卡 + 消息流；1 秒轮询 `GET /agents/runs/{id}`。
- WorkflowPanel 里 `tuning_debate` 显示为「取证 → 四路并行 → 主控裁决」；
  按钮仍是 dry-run（0 次 LLM、0 次写参数），真实入口在 DebateRoom。
- 离线验证：
  - 假 LLM 下 `evidence → 四路 → judge` 6 节点全部完成，5 次 LLM 调用；
  - 主控输出被正确写入 run output，`applied/decision_id` 可读；
  - dry-run 路径 0 次 LLM 调用、0 次参数写入；
  - `python -m py_compile` 与 `import main` 通过，OpenAPI 288 条路径。
- 未做：真实浏览器点击走查；自动触发；7 天复盘/自动回滚；历史圆桌列表。

### 17.5 全局小队协作面板（2026-11-12）

> 圆桌只是一个 run；用户还需要在团队出题、上传出题这些真实任务里看到同样的
> 「谁在干活、依赖是什么、卡在哪、产出了什么」。因此新增全局面板，而不是再造
> 一套只有圆桌能用的 UI。

- 组件：
  - `components/AgentCollabPanel.vue`：全局模态；按 `run_id` 拉
    `GET /agents/runs/{id}`，1 秒轮询，终态停止。
  - `components/AgentSquadDock.vue`：业务页小基左侧的「协作进行中」胶囊；
    有活跃 `agent_run` 才显示，点击打开最近一条。
  - `stores/agentPanel.js`：只存 `open/runId`；任何页面都能
    `openAgentPanel(runId)`。
- 图：用 `GET /agents/workflows` 的节点/deps 计算最长路径分层；
  节点状态取 `agent_run_steps.status`；边来自 deps；消息来自 `agent_messages`。
  - `question_gen`：plan → retrieve → generate → verify → verify_semantic →
    repair（有失败时）→ verify_retry → persist → aggregate；
  - `file_to_questions`（上传）：parse → plan → generate → verify → aggregate；
  - `tuning_debate`：evidence → 四路并行 → judge；
  - 未知工作流：按步骤出现顺序串成一条线兜底。
- 节点详情：输入、输出、开始/结束时间、错误；运行产物与消息流在下方。
- 单 Agent 聊天不展示团队图——不是所有请求都该群聊，这条原则不能为了演示破掉。

### 17.6 真实团队出题入口（2026-11-12）

> 此前工作流页只有 dry-run；dry-run 用的是假题，评委看不到真实多 Agent 协作。
> 新增「真实团队出题」按钮，让 `question_gen` 能从 UI 真跑。

- 入口：`WorkflowPanel.vue` → `question_gen` →「真实团队出题」。
- 交互：输入知识点 → 二次确认（说明会真实调用模型、写入题库）→
  `POST /agents/runs`，input 为 `{topic, count: 3, question_type: '选择题',
  difficulty: '中等'}`，不带 `dry_run`；创建后自动打开全局协作面板。
- dry-run 仍保留，且也会打开面板；两者区别在 input 和预算，不在 UI。
- 预算：`question_gen` 为 8 次 LLM / 180 秒；默认出 3 道，成本可控。
- 未做：出题结果的一键跳转（当前在协作面板看 conductor 输出）；
  出题前的题量/题型选择（先固定 3 道选择题）。

---

## 十八、2026-11-12 落地：知识库、校验修复、调度与复盘

> 本章只记录代码里真实存在的东西；目标设计仍看第三/四/五/十二章。

### 18.1 知识库定义与集成

- 新增 `backend/services/knowledge.py`，把已有数据显式定义成四个知识源：
  `question_bank` / `upload_docs` / `mastery` / `memory`。
- 每个来源都有 key、名称、范围、类型、表、字段、检索方式和引用格式
  （`question:{id}`、`seed:{id}`、`mastery:{kp_id}`、`memory:{id}`）。
- `search()` 并行检索，统一 item 结构；单个来源失败只丢该来源。
- retriever 节点已改为多源检索，A2A `refs` 带来源引用；
  `GET /agents/knowledge` / `/agents/knowledge/search` 可查看定义和检索结果。
- 当前是关键词检索，不是向量库；以后替换单个 source 的实现即可，
  调用方、A2A 协议、前端都不用改。

### 18.2 校验-修复-落库

- 旧链路：`generate_question_core` 生成即落库，verifier 打回也删不掉坏题。
- 新链路：生成阶段 `persist=False` 只拿草稿；`persist` 节点只写入
  通过校验的题，写 `origin=team_run` 与 `verification`。
- `question_gen` 增加 `verify_semantic`（独立模型批量复核答案/解析是否自洽）、
  `repair`（≤2 道、≤1 轮）与 `verify_retry`；修复题带 `_repair_of` 对账，
  修复并通过的首轮失败项不再计入丢弃。语义复核不可用/预算不足时保留
  结构校验结果并标 `degraded`。
- 全部未过质检 → `evaluation.team_run_failed` 通知，不假装成功。

### 18.3 动态调度：策略台账驱动

- `_route_workflow()`：`quick` / `team` 显式路径，`auto` 读 M4 策略台账；
  新增 `question_gen_quick` 工作流与独立预算。
- 新增 `services/orchestration_policy.py`：
  - `quick` / `team` 两个策略臂；奖励 = 真实质检通过率；
  - `score = 贝叶斯平均通过率 + 探索项 − 0.05×成本 − 0.002×延迟(s)`；
  - 先验 0.70、先验样本 2；冷启动默认 team；复杂任务强制 team；
  - `record_strategy()` 每次 run 后写 `pass_ratio / repaired / dropped /
    latency / cost` 到 M4；
  - 选择依据写入 run input `_routing`，`GET /agents/policy` 可查，
    前端「编排策略台账」展示两个臂的战绩；
  - **读失败 ≠ 0 样本**：M4 台账读不到时返回 `degraded=true` +
    `failed_arms`，面板明确提示「台账暂时读不到」；`auto` 路由此时
    按安全边界选 team，理由不再冒充冷启动。
  - **token/成本回填（2026-11-13）**：`utils/llm_usage` 在 run 上下文里从
    模型响应累计 usage，按价格表估算成本；`cost_sink` 实时回写预算。
    未登记价格的模型只记 token，避免猜数。
- DAG 执行器增加每 Agent 信号量（conductor/planner 2、retriever/verifier 4、
  generator/evaluator 3）与全局 8 路上限。
- 预算不足时少出题并标 `degraded`，不再整体失败；`agent_run_steps.degraded`
  可查。

### 18.4 7 天复盘与自动回滚

- 新增 `services/decision_review.py`：每 6 小时扫到期的 `agent_decisions`，
  用近 7 天快照对比决策时 `evidence.recent7`；旧决策退回 30 天 `behavior`，
  口径不一致时判 `insufficient`，不做自动回滚。
- 判定 `worse / better / flat / insufficient`；完全没有新行为 → 样本不足，
  不判断、不回滚。
- `worse` → `agents.tuning.revert_decision()` 自动恢复 `old_value`、关闭
  `auto_managed`、写 `agent_tuning_log(source=review)`、发站内信，
  结果写 `agent_decisions.outcome`。
- 手动回滚与自动回滚共用同一实现；只回滚当前值仍等于 `new_value` 的参数。
- `POST /agent-center/decisions/{id}/review` 可立即复盘。

### 18.5 与赛题一的对照（2026-11-12 自查）

| 赛题要求 | 当前落点 | 判定 |
|---|---|---|
| 知识库定义与集成 | 4 个知识源定义 + 多源检索 + ref 引用 + 知识库页面 | ✅ 有真实定义与集成；检索仍是关键词，不是向量 |
| Agent 团队定义 | `registry.py` 6 Agent（角色/工具/记忆/模型/版本/并发）+ `/agents/defs` | ⚠️ 可查看、可代码化定义；`agent_defs` 表尚未做版本/用户覆盖 |
| 工作流编排 | DAG 执行器（依赖驱动/条件/超时/取消/预算/轨迹）+ 8 个模板（6 ready / 2 planned） | ✅ 代码化编排 + 只读图；无拖拽编辑器（设计允许） |
| 动态调度 | 每用户串行队列、M4 策略台账 + UCB 选臂、预算降级、每 Agent 并发上限、取消/重试 | ✅ 策略级调度已真实接入；无优先级队列分级/熔断器 |
| 自我循环（Self-Loop） | 巡检 8 规则 + 投递/act/dismiss/snooze + receptivity 自适应；调参 6 规则 + 圆桌 + 7 天复盘/自动回滚 | ✅ 主链路闭环；圆桌自动触发尚未接 |
| 结果验证与反馈优化 | 结构/规则/查重 + LLM 语义复核 + 修复轮 + 落库门禁；用户 agree/disagree/lock + 手动/自动回滚 + 7 天指标验证 | ✅ 核心闭环；上传链路另有源文保真 crosscheck |

**仍缺的三块**（按优先级）：
1. `agent_defs` 真正落库，做团队版本管理和用户级覆盖；
2. 复盘变差后自动开圆桌（当前只回滚，不再开会）；
3. 知识源接入向量检索（当前是关键词 ilike）。

### 18.6 验证与未做

- 离线 dry-run：`question_gen` 全通过 3 道；模拟 1 道失败 → 修复节点启动、
  落库 2、丢弃 1；模拟全失败 → 落库 0、丢弃 3；quick 3 道；
  `tuning_debate` 6 节点完成。
- 修复轮离线：2 道失败 → 修复 2 → 复检 2 → 落库 2、丢弃 0。
- 语义复核单测：模型返回 1 通过/1 打回时正确分流；模型不可用时保留
  结构校验结果并标 `degraded`。
- 策略选择单测：冷启动 → team；团队通过率 0.9 → team；团队 0.6 → quick；
  快速更优 → quick；台账读失败 → team 且 `degraded=true`。
- **真实 LLM 冒烟（2026-11-13）**：
  - `question_gen` 9 节点 / 7 次调用 / 94.8s；首轮 1 道通过、语义复核打回 2 道
    → 修复 2 → 复检通过 → 落库 3、丢弃 0；题库行 `origin=team_run`。
  - `tuning_debate` 6 节点 / 5 次调用 / 37.8s；规划 Agent 一次 JSON 解析降级，
    主控仍完成裁决（难度 1→2，`agent_decisions`/`agent_prefs`/`agent_tuning_log` 均落库）。
  - `question_gen_quick` 1 次调用 / 1,334 tokens / ¥0.002324 / 19.9s，落库 1 道；
    `utils/llm_usage` 的 token/成本回填与 `cost_sink` 生效。
- **运行时 JSON 解析**：`runners._extract_json` 改用 `utils.ai_json.extract_object`，
  覆盖围栏 / 尾逗号 / 截断；`tests/test_runtime_json.py` PASS 6/6。
- `py_compile` / `import main` / `npm run build` 通过。
- 未做：真实 run 下的策略切换曲线；向量检索；自动触发圆桌；`agent_defs` 版本管理。

### 18.7 业务页落地：生成题目页的团队出题（2026-11-14）

- **入口**：`views/GenerateFromMastery.vue` 新增「团队出题 · 3/5 道」，
  与原有「生成单题」并存；单题仍走 `/questions/generate`。
- **真实 run**：点击后 `POST /agents/runs` 创建 `question_gen`，
  input 带 `create_set / set_name / set_description`；
  页面 `startRunPolling` + `openAgentPanel`，悬浮胶囊与协作面板显示 9 节点进度。
- **服务端收尾**：`_execute_run_body()` 在 run 完成时调
  `services/question_sets.create_set()` 把 `output.questions` 打包成题集，
  写 `output.set_id` 与 `link=/set-detail?id=...`；页面关掉也不丢。
- **手动补建**：`POST /questions/set/from-run?user_id=`。
- **题集页**：`SetDetail` 并发取题 + 失败重试，避免单题慢导致空题集假象。
- **验证**：真实页面团队 run 9 节点、面板进行中、完成后生成题集；
  快速 run 服务端建集验证 tokens/cost、set_id、link；OpenAPI 293 条。

### 18.8 交卷解析接入团队（2026-11-14）

- **工作流** `exam_analysis`：`analyze → verify → persist → aggregate`。
  - `analyze` 按 5 题一批调 LLM；`verify` 按复合键过滤；
  - `persist` 写回 `exam_paper_records.question_results`；
  - `aggregate` 做分布统计与建议去重，不额外花 LLM。
- **提交链路**：先存记录，再按 `record_id` 创建 run，返回 `analysis_run_id`；
  不再用 `asyncio.create_task` 改内存。
- **复合键**：`section_order_index`；模型返回裸 index 时用 alias 映射。
- **前端**：结果弹窗显示解析状态，自动打开悬浮协作面板；完成后合并到
  `result.question_results` 与 `history.latest_results`，复习页直接显示。
- **验证**：20 道错题全分析/写回，4 次调用 / 3,376 tokens / ¥0.008038；
  `tests/test_exam_analysis.py` PASS 8/8。

### 18.9 AI 出考卷接入团队（2026-11-15）

- **入口**：考纲页真题套卷区「AI 出卷」→ `POST /agents/runs` 创建
  `exam_gen`（mode=team）；页面 `startRunPolling` + `openAgentPanel`。
- **DAG**：`plan → retrieve → compose → verify → persist → aggregate`
  （6 节点，复用 planner/retriever/generator/verifier/conductor 五个角色）。
  - `plan`：LLM 卷面蓝图（分区/题量），白名单校验失败回落规则；
  - `retrieve`：本地题库选择题，难度分层抽样，题源去重；
  - `compose`：100 分仿真卷，分区/题分值自动配平；
  - `verify`：结构/答案/解析/重复题校验，坏题丢弃后重新配分；
  - `persist`：`paper.persist` 工具写 JSON（临时文件 + replace）；
  - `aggregate`：输出 `paper_id` / `link`，run 收尾写 `run.link`。
- **卷面**：`paper_type=simulation`，只考客观选择题，明确标注仿真；
  写 `source_question_id` 保留题源回溯。
- **列表合并**：考纲详情把磁盘生成卷并入 `exam_papers`；
  现有做题/交卷/解析链路零改动复用。
- **预算**：4 次 LLM / ¥0.3 / 120 秒。
- **验证**：dry-run 18 题 / 3 分区 / 100 分；真实 LLM 16 题；
  `tests/test_exam_gen_video.py` PASS 40/40。

### 18.10 考卷讲解视频接入团队（2026-11-15）

- **入口**：交卷结果弹窗「生成考卷讲解视频」→ 创建 `exam_video`
  （input: `paper_id` + `record_id`）；完成后跳 `/video/{id}`。
- **DAG**：`gather → plan → script → verify → synthesize → aggregate`
  （6 节点；gather/synthesize 是工具节点，其余复用三角色）。
  - `gather`：卷面 + 作答记录 → 有界证据包（分区、得分、错题、重点题）；
  - `plan`：LLM 4–6 节讲评大纲；不可用回落规则；
  - `script`：LLM 播放器兼容 `sections` 脚本（口播 ≥400 字）；
    校验失败带原因重写一次，仍失败回落规则并标 `degraded`；
  - `verify`：结构 + 数字/题号事实校验（分数、百分比、第 N 题必须能回溯证据）；
  - `synthesize`：千问 TTS → `video-lib` → 写/更新 `video_library`
    （`angle=walkthrough`，`knowledge_key=paper:{paper_id}:{record_id}`）；
  - `aggregate`：`video_id` / `duration` / `link`。
- **播放器**：复用 `VideoLessonPlayer` 的 `sections` 结构；
  `ANGLE_LABELS.walkthrough = 试卷讲评`。
- **预算**：4 次 LLM / ¥0.5 / 240 秒（TTS 不计 LLM 次数）。
- **验证**：真实 LLM 6 节 / 744 字脚本通过校验；真实 TTS 53,371 bytes；
  DAG 端到端（synthesize 用 fake）跑通。生产 `video_library`/Storage
  写入未在本地冒烟，上线前用体验账号补一次真实合成。

---

## 附：与现有设计文档的关系

- `XIAOJI_PAGE_AGENT_DESIGN.md`：小基资产、页面 Profile、桌宠、视频接缝——**保留**，本文第六节只补"双形态切割 + 小窗"。
- `agent_center_design.md`：触点/指标/磨合——**扩展**，本文把"运行/工作流/自循环/记忆"接进同一个中心。
- `message_center_design.md`：通知开关/聚合——**复用**，新增 4 个消息点。
- `SYSTEM_MANUAL.md`：以本文为准更新 5.14（智能体中心）、6.5（小基 API）、18.3（桌宠）三节。
- `agent_harness_design.md`（2026-12-02）：运行时 Harness 层的增量设计——事件流、上下文装配、
  工具管线、验收语义、预设版本、恢复/回放。**不替代本文**；第 3/5/12 节的现有语义继续有效，
  新设计只补"执行粒度"的过程与解释。
