# 智能体运行时 Harness 层优化设计

> 2026-12-02 · 设计稿 + P0 事件流首片
> 范围：`project1/backend/agents/`、`routers/agents.py`、`routers/agent_center.py`、
> `utils/llm_usage.py`、Agent Center 前端。
> 参考：公开的 Agent Harness 设计理念（DeepSeek Harness 等）。
> **只借鉴设计思想，不引入其依赖、不 vendor 源码、不复制命名与注释。**
>
> **已落地（2026-12-02）**：`backend/sql/agent_run_events.sql`、
> `backend/agents/runtime/events.py`、`dag.py` 的 run/step/tool 事件、
> `utils/llm_usage.py` 的 `model/call` / cache / reasoning 字段、
> `agents/runtime/context.py`（18/18，**planner 记忆段已接入**）、
> `model/thinking` 采集（`llm_client` / `qwen_client`）、
> WorkflowPanel「思考与执行轨迹」、Flutter 智能体「任务与轨迹」、
> `backend/tests/test_run_events.py`（23/23）。
> `agent_run_events` 已在 Supabase 执行（服务端 DELETE 授权待补）；
> 其余 runner 接线、验收事件、学生端思考展示仍待做。

---

## 零、一页结论

目标：让智能体中心从「结果仪表盘」升级为「过程可解释的运行时」。

三句话：

1. **事件流是底座** —— 现在只知道「哪个节点完成」，不知道「模型看到了什么、调了什么工具、花了多少」。
2. **上下文装配决定质量与成本** —— 现在提示词在各 runner 里手拼，没有 token 预算、没有装配记录、没有压缩。
3. **验收语义决定可信度** —— 现在有结构校验 + 语义复核 + 修复，但 run 级没有统一的「已验证/未验证/降级」结论。

明确不做：插件热插拔内核、模型生成代码执行（PTC）、全量 event-sourcing 状态机重写。
我们是单体 FastAPI + 固定教育工作流，增量旁路比推倒重来更稳。

---

## 一、设计原则

1. **增量旁路，不推翻 DAG**：现有 `dag.execute()`、工作流模板、A2A 消息、调参闭环全部保留；
   新能力以投影/包装的方式接入，出问题可一键关闭。
2. **模型可见即已记录**：每次模型调用前，先落一条上下文装配清单（段名、估算 token、
   hash、丢弃原因）；调用后落 usage。没有清单的模型调用视为缺陷。
3. **稳定前缀优先**：静态 system、工具 schema 放在最前且字节稳定；动态状态放消息尾部。
   这是缓存命中与成本的前提。
4. **记账失败不影响业务**：事件写入、成本统计、轨迹投影全部 best-effort；
   表未建、网络抖动、RLS 拒绝都不能让 run 失败。
5. **业务语义自研**：代码标识符用我们自己的命名体系（run_events / context_pack /
   tool_pipeline / verification / preset），不出现参考框架的专有名词。

---

## 二、现状基线（2026-12-02 核对）

### 2.1 已具备

| 能力 | 现状 | 位置 |
|---|---|---|
| DAG 执行 | 依赖驱动、条件分支、节点超时、可选节点、取消、全局/按 Agent 并发上限 | `agents/runtime/dag.py:104-228` |
| 预算 | 调用数 / 成本 / 截止时间；超预算降级收尾 | `agents/runtime/models.py:14-40` |
| 校验-修复 | 结构规则 + LLM 语义复核 + 修复一轮 + 复检查重 | `runners.py:407-589` |
| 数据模型 | `agent_runs / agent_run_steps / agent_messages / agent_defs / agent_memory / agent_decisions` | `sql/agent_orchestration.sql` |
| 策略路由 | quick / team 两臂，贝叶斯均值 + 探索项 − 成本 − 延迟 | `services/orchestration_policy.py` |
| 调参闭环 | 6 条规则、圆桌、7 天复盘、自动回滚 | `agents/tuning.py`、`services/decision_review.py` |
| 记忆 | M3 语义 / M4 程序，置信度与证据 | `services/agent_memory.py` |
| 成本 | run 级 token / cost 聚合，价格表 | `utils/llm_usage.py` |
| 观测 | 节点级 SSE（轮询 DB 投影） | `routers/agents.py:318-365` |

### 2.2 关键缺口

| # | 缺口 | 证据 |
|---|---|---|
| 1 | **工具调用没有轨迹** | `agent_run_steps.tool_calls` 初始化后恒为空（`store.py:189-202`）；`TOOL_RUNNERS` 是手写字典 |
| 2 | **工具注册表元数据不生效** | `registry.TOOLS` 的 `timeout_ms / cost_class / degradation` 未被消费，DAG 只用 `max_concurrency`（`dag.py:38-51`） |
| 3 | **Agent 预设不生效** | `agent_defs` 表无任何 Python 读取；`registry.py:4` 自注「代码里的这份是出厂默认」 |
| 4 | **没有上下文装配与预算** | 提示词在各 runner 用 `.format()` 手拼（`runners.py:172-176,492-497`）；MemoryPack 无 token 预算 |
| 5 | **模型调用没有逐调用账单** | `llm_usage.add()` 只记 run 级汇总；无 cache hit/miss；价格表未计缓存价 |
| 6 | **没有 run 级验收结论** | 校验结果只在节点输出；`agent_run_steps.verification` 仅上传链路使用 |
| 7 | **失败/跳过不可审计** | 失败节点不写 A2A 消息；条件跳过不写 step（`dag.py:175-179`） |
| 8 | **没有事件历史/回放** | SSE 每 0.8s 查 `get_bundle()`；`agent_messages` 只是节点摘要，不是完整会话 |
| 9 | **恢复粒度粗** | DAG 的 resume 是整条重跑；`agent_runs.state / checkpoint` 列闲置；执行上下文进程内 |
| 10 | **记忆写入门禁未实现** | 设计里的 pass_ratio 阈值、证据次数、冲突消解、半衰/过期均未实现 |

---

## 三、目标架构

```text
API / 任务队列
   │
   ├─ RunService          创建、排队、取消、恢复（复用现有 agents.py）
   │
   ├─ WorkflowRunner      DAG 执行（复用 dag.execute）
   │      │
   │      └─ AgentExecutor（每个节点）
   │             ├─ PresetResolver     agent_defs + 代码默认 → 生效配置
   │             ├─ ContextAssembler   分段、预算、稳定前缀、压缩、manifest
   │             ├─ ToolPipeline       权限、schema、超时、降级、审计
   │             ├─ ModelAdapter       统一 chat/stream/vision/usage
   │             └─ EventLog           追加式运行事件
   │
   ├─ Verifier            结构 / 语义 / 沙箱 / 查重 → VerificationResult
   ├─ Recorder            落库、去重、幂等
   └─ MemoryWriter        证据门禁 → M3/M4
```

原则：**EventLog 是旁路账本，不是新的状态机**。现有表继续承担业务状态；
事件流负责「过程」与「解释」，并可投影成轨迹、验收证据与成本账单。

---

## 四、模块设计

### 4.1 运行事件流（RunEventLog）

**目标**：一次 run 的所有关键动作按时间追加记录，支持轨迹、回放、分叉、成本归因。

**事件类型（第一版）**：

| type | 触发点 | payload 要点 |
|---|---|---|
| `run/start` | API 创建 run | workflow、mode、input 摘要、路由依据 |
| `run/end` | run 收尾 | status、error、latency、tokens、cost |
| `step/start` | 节点启动 | node_key、agent_key |
| `step/end` | 节点完成/失败/跳过 | status、degraded、latency、error、output 摘要 |
| `model/call` | 每次 LLM 调用 | provider、model、purpose、tokens、cache hit/miss、cost、latency |
| `model/thinking` | 每次带思考的模型调用 | provider、model、purpose、思考 chars/hash/preview（全文可选）、reasoning_tokens |
| `tool/call` | 每次工具调用 | tool_key、risk、status、latency、args/result 摘要、error |
| `context/assembled` | 每次模型调用前 | 段清单、token、hash、丢弃原因 |
| `verify/result` | 校验节点 | criteria、checks、verdict、evidence、verifier_version |
| `route/decision` | 策略选择 | policy、reason、arms、forced |
| `recovery/marked` | 孤儿 run 扫描 | previous_status、action |

**不变量**：

- `run/start` 与 `run/end` 必须成对；进程崩溃由启动扫描补 `recovery/marked`。
- 每次 `model/call` 必须有同一 run 的 `context/assembled` 在前。
- 事件只追加，不更新、不删除；投影（轨迹/账单）是只读派生。
- 事件写入失败只记日志，不阻断 run。

**实现**：

- 新表 `agent_run_events`（见第五节）。
- `agents/runtime/events.py`：`emit(run_id, type, payload, node_key="", agent_key="")`；
  进程内 `async` 队列 + 后台 flush；队列满时丢弃低优先级事件（`model/*` 与 `verify/*` 优先保留）。
- 写入走现有 Supabase REST（与 `store.py` 同风格），批量 insert；失败降级为内存环形缓冲，
  便于本地测试与故障排查。
- 保留期：默认 30 天；`model/call` 的 prompt 全文可单独配置是否落库
  （默认只存 manifest + hash，避免把用户隐私写进事件表）。

### 4.2 上下文装配器（ContextAssembler）

**目标**：把「拼 prompt」从各 runner 收出来，统一预算、顺序、来源与可追溯性。

**分段与顺序**（从稳定到动态）：

| 段 | 内容 | 是否必需 | 建议预算 |
|---|---|---|---|
| `system` | 角色、硬规则、输出契约 | 是 | ≤15% |
| `profile` | 稳定用户画像 / 长期偏好 | 否 | ≤10% |
| `task` | 本次任务输入、成功标准 | 是 | ≤15% |
| `memory` | M3/M4 记忆包（带置信、来源） | 否 | ≤15% |
| `evidence` | 题库/资料/学情检索结果（带来源） | 否 | ≤25% |
| `history` | 近期对话/前序节点摘要 | 否 | ≤20% |
| `tool_results` | 本轮工具结果 | 否 | ≤10% |
| `state` | 时间、进度、临时变量（放最后） | 否 | ≤5% |

**裁剪顺序**：低分证据 → 旧工具结果 → 旧历史 → 低置信记忆；
`system` 与 `task` 永不裁剪。每段裁剪都写进 manifest 的 `dropped`。

**接口**：

```python
@dataclass
class ContextSection:
    name: str
    text: str
    priority: int          # 越小越先保留
    quota: int             # 估算 token 上限
    required: bool = False

@dataclass
class ContextPack:
    system: str
    messages: list[dict]
    manifest: dict         # sections / tokens / hashes / dropped
    total_tokens: int
```

```python
pack = assemble(
    agent_key="generator",
    task={"topic": ..., "count": ..., "success_criteria": ...},
    memory=memory_pack,
    evidence=retrieved_items,
    history=recent_messages,
    tool_results=...,
    state={...},
)
```

**稳定前缀与缓存**：

- `system` 只放不随用户/时间变化的内容；工具 schema 固定顺序。
- 动态状态（时间、进度、用户当前输入）放在消息尾部，不拼进 system。
- 模型适配器支持「system 更新时追加一条 system 历史消息」而不是重写第 0 条
  （仅对声明支持该能力的 provider 开启），避免破坏前缀缓存。

**压缩（P2）**：

- 上下文超过模型窗口 60% 时，调用摘要器压缩最旧的历史/工具结果；
- 摘要以新事件 `context/compacted` 追加，原文仍留在事件流；
- 摘要记录 `source_event_ids`，模型只看「摘要 + 最近 N 轮」。
- **当前实现**：planner 的长期记忆超过 600 token 时先做一次 LLM 摘要
  （qwen-flash，`context_compress.py`），再进入装配，发
  `context/compacted`（reason=llm_summary，source/summary chars/model）；
  摘要失败/预算不足回退配额截断。其余段仍按配额/预算裁剪，并记
  `context/compacted`（dropped/trimmed/total/max），前端显示「压缩/摘要」。

**接入点（P0 先做四处）**：

1. `run_planner`（规划提示词 + 记忆）
2. `run_generator`（出题提示词 + 计划/证据）
3. `_run_semantic_verify`（独立校验提示词）
4. `_run_debater`（圆桌四角色）

其余链路（上传出题、考卷、小基聊天）按同一接口逐步迁移，不一次性改完。

### 4.3 工具管线（ToolPipeline）

**目标**：让 `registry.TOOLS` 从「说明书」变成「执行契约」。

**ToolSpec**（在现有元数据上补）：

```python
@dataclass
class ToolSpec:
    key: str
    name: str
    risk: str              # read / write / external
    timeout_s: float
    max_concurrency: int
    cost_class: str
    degradation: str
    input_schema: dict | None
    output_schema: dict | None
```

**统一入口**：

```python
result = await invoke("bank.search", args, ctx, node=node)
```

执行顺序：

1. 解析 spec；未知工具直接拒绝。
2. 权限判定：`read` 自动放行；`write` 需显式 allow（工作流/预设声明）；
   `external` 默认 ask，headless 场景 fail-closed。
3. 参数校验：有 schema 就校验；没有 schema 记录 warning。
4. 并发与超时：按 spec 的信号量 + `asyncio.wait_for`。
5. 执行：调用现有 runner/业务函数，不重写业务逻辑。
6. 结果归一：统一 `{ok, data, error, degraded}`；按 `degradation` 链降级。
7. 审计：写 `tool/call` 事件；`agent_run_steps.tool_calls` 追加
   `{tool, status, latency_ms, args_digest, result_digest}`。
8. 输出隔离：工具结果用分隔符包起来，标记为「数据」而非「指令」。

**迁移策略**：先包装 `bank.search / mastery.lookup / rule.check / memory.read /
schema.check / duplicate.check` 六个只读工具；`sandbox.run`、`notify.push` 等
写/外部工具在 P1 接入权限后再包装。现有 `TOOL_RUNNERS` 保持可用，管线是外层包装。

### 4.4 模型适配与成本

**目标**：统一 DeepSeek / Qwen 调用，逐调用记账，支持缓存与降级。

- `agents/model_adapter.py`（新）：`chat / stream / vision` 三个方法，
  内部复用 `llm_client.py` 与 `qwen_client.py`；不复制其业务逻辑。
- `ModelRouter`：按 preset / 任务类型 / 预算选模型；provider 失败时 fallback。
- `llm_usage` 扩展：
  - 每次调用追加一条明细（run_id、provider、model、purpose、
    prompt_tokens、completion_tokens、cache_hit_tokens、cache_miss_tokens、
    cost、latency_ms）；
  - 价格表支持「缓存命中价」；未登记价格只记 token，不猜成本；
  - 汇总仍兼容现有 `start/stop` 接口，避免一次性改所有调用点。
- **缓存纪律**：见 4.2；DeepSeek 侧读取 `prompt_cache_hit_tokens` /
  `prompt_cache_miss_tokens`（若 SDK 返回），否则按 0 记并标注 `cache_unknown`。
- `safety_gateway` 保持现有输入/配额/输出闸门不变；模型适配器在其内部或旁边接入，
  不绕过安全网关。

### 4.5 验收语义（Verification）

**目标**：把「执行者说完成」升级为「独立验收给出结论 + 证据」。

```python
@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str = ""

@dataclass
class VerificationResult:
    criteria: list[str]
    checks: list[CheckResult]
    verdict: str           # verified / unverified / degraded
    evidence: dict
    verifier_version: str
```

- `criteria` 来源：planner 的 `success_criteria` + 工作流默认标准（结构、答案唯一、
  解析支撑、查重、沙箱）。
- run 收尾写 `agent_runs.verification`（新增 JSONB 列）与 `verify/result` 事件。
- 判定：
  - 全部 check 通过 → `verified`
  - 有硬失败 → `unverified`
  - 校验不可用/预算不足但仍有产出 → `degraded`
- **稳定性**：生产默认单次；评测模式可对同一输入跑 2–3 次，输出
  `pass@1 / pass@k / 方差`。不把多次运行塞进每次生产 run。
- **失败样本库**：`unverified` 的输入/输出/原因进入离线评测集，回归时复用。
- Agent Center 增加「验收通过率 / 一次通过率 / 降级率 / 失败样本数」。

### 4.6 预设与版本（Preset）

**目标**：让 `agent_defs` 真正生效，支撑 A/B 与版本回滚。

- `resolve_preset(agent_key, user_id)`：
  用户覆盖（`agent_defs.user_id`）→ 全局版本（`user_id IS NULL`，取 enabled 最高版本）
  → 代码里的 `registry.AGENTS` 兜底。
- 生效字段：`system_prompt / tools / model / config`（预算、温度、输出 schema、
  `thinking: off|auto|on`、`reasoning_effort`、`show_reasoning`）。
- 每次 run 记录 `preset_version` 与 `prompt_hash`；调参圆桌/策略台账可按版本对比。
- Agent Center 先做只读展示 + 启用/停用；自由编辑放 P2，避免误改生产提示词。
- 现有 `agent_prefs` 继续承担「用户参数」，`agent_defs` 承担「角色定义」，两者不混。

### 4.7 恢复与回放

- **孤儿扫描**（已实现）：启动时 + 每 60 秒，找 `status='running'` 且
  `heartbeat_at < now()-300s` 的代码化 DAG run（上传任务有自己的恢复链路），
  标 `failed` / `stage=interrupted` 并写 `recovery/marked`；
  有 `checkpoint` 时允许用户手动续跑（P2）。运行期间每 30s 写心跳。
- **检查点**（已实现基础版）：每个节点完成后写
  `agent_runs.checkpoint = {done_nodes, updated_at}`；不复制状态，
  续跑时从 `agent_run_steps.output` 还原。`retry?from_checkpoint=true`
  创建新 run（`retry_of` 原 run）并跳过已完成节点；断点节点补
  `skipped` step 与 `resumed` 事件。幂等去重键仍待 P2。
- **回放**：`GET /agents/runs/{id}/events` 返回事件列表；
  前端按 `run → step → model/tool/verify` 重建时间线。
- **分叉**（已实现基础版）：复制原 run 的 input，保留指定节点上游的
  checkpoint 输出，创建新 run（`retry_of` 原 run）并重跑该节点及下游；
  用于调参实验与故障复盘。网页与 Flutter 已提供「分叉」入口。
- **幂等**（已实现落库部分）：题目落库用内容键
  `sha1(user_id | 题干 | 题型 | 知识点)` 去重（不含 run_id，否则换 run
  拦不住），写入 `questions.verification.effect_key`；视频排产按
  `knowledge_key` 唯一格复用；通知在 run 收尾只发一次。
  独立幂等表与分布式唯一约束待后续。

### 4.8 思考过程（Reasoning Trace）

> 2026-12-02 补充。思考不只是模型的 CoT，至少有三层，不能混在一起。

#### 4.8.1 三层思考

| 层 | 内容 | 数据源 | 默认展示 |
|---|---|---|---|
| **模型思考** | `reasoning_content` / thinking tokens | `llm_client` / `qwen_client` → `model/thinking` 事件 | 默认隐藏；折叠可看 |
| **决策思考** | 为什么调参：诊断、证据、被否决方案、复盘 | `agent_decisions` / `agent_tuning_log` / 调参日记 | Agent Center 调参页可见 |
| **执行思考** | thought → tool → observation 的节点轨迹 | `agent_run_events`（run/step/model/tool/context） | 运行轨迹抽屉可见 |

三层分别回答：**模型想了什么、Agent 为什么这么做、这次 run 实际做了什么。**

#### 4.8.2 采集

- **DeepSeek**：现有 `DEEPSEEK_THINKING` 默认关；开启后读
  `message.reasoning_content`（非流式）与 `delta.reasoning_content`（流式）。
  思考片段**不作为正文 yield**，只记录。
- **千问**：字段存在就采集；`enable_thinking` 由 preset / 环境开关控制，
  不默认打开（成本与首字延迟）。
- **事件**：`model/thinking` payload = provider / model / purpose / chars / hash /
  preview（前 500 字）/ reasoning（全文，仅 `AGENT_THINKING_FULL=1` 时落）/
  aborted。默认不把大段推理写进事件表。
- **usage**：`llm_usage` 读取 `reasoning_tokens`，进 `model/call` 与 run 汇总。
- **上下文纪律**：思考只作为输出记录，**不回灌下一条消息**；后续上下文只放最终答案，
  避免污染与额外 token。

#### 4.8.3 展示策略

- **学生端**：默认不显示原始 CoT。辅导/讲解场景可在答案后给一个折叠的
  「查看思路」，只展示整理后的思路摘要；考试、测评、校验类任务一律不显示，
  避免泄题与「照着思路抄」。
- **智能体中心**：`WorkflowPanel` 的「思考与执行轨迹」按事件类型展示
  `model/thinking` 预览、`model/call` token/成本、`tool/call`、`context/assembled`；
  全文只在所有者/管理员且开启留存时可见。
- **聊天**：生成期间显示「小基思考中…」状态；结束后按场景决定是否出
  「查看思路」折叠块，不逐字流式展示 CoT。
- **网页 / Flutter**（已实现）：`ChatMessage.reasoning` 可选字段；普通文字
  回复下「查看思路」按需调 `POST /community/xiaoji/reasoning-summary`，
  只展示整理后的 2-4 句摘要，不落库、不回灌；行动卡不显示入口。

#### 4.8.4 成本与质量

- **按 Agent 决定是否开思考**：planner / tuning / verifier 可开；
  高频 chat / 批量 generator 默认关。开关与 effort 进 preset，可按版本 A/B。
- **指标**：思考 token、首字延迟、总延迟、质检通过率、修复率；
  策略台账可把「thinking on/off」作为新的策略臂。
- **质量**：记录思考长度、是否引用证据、是否与最终结论矛盾；
  但 **CoT 不是事实源**，验收仍以独立 verifier / 确定性检查为准。

#### 4.8.5 安全与隐私

- 思考内容按**不可信数据**处理：不执行、不当作指令、不回灌 system。
- 默认只存 preview + hash；全文留存需显式环境开关，并设保留期（建议 7 天）。
- 按 run 所有者/管理员授权；不跨用户展示；导出/日志脱敏。
- Prompt injection 可能污染思考；最终输出仍必须过 `safety_gateway` 与 verifier，
  思考本身不构成放行依据。

### 4.9 其他可借鉴但暂不立项的内容

| 概念 | 可借鉴点 | 我们的判断 |
|---|---|---|
| **Skills（技能包）** | 提示词 + 工具流 + 输出契约打包，按预设挂载 | 可映射成「教学技能」：出题/讲解/批改/计划/巡检；P2 再做 |
| **硬规则 vs 软记忆** | 工作区规则确定性挂载，不参与置信度排序 | 现在就做：把 system/硬规则与 M3/M4 记忆分开，记忆不能覆盖硬规则 |
| **Goal / Todo / Jobs** | 长任务的显式目标、待办、后台作业 | 我们的 run/任务中心已覆盖大半；节点级 todo 暂不做 |
| **Subagent lineage** | spawn/fork 的父子与血缘树 | 事件/run 加 `parent_run_id / root_run_id / fork_from`，P2 |
| **Stop conditions** | 最大步数、预算、验收通过、无进展即停 | DAG 已有预算/超时；若加 Agent loop，再补显式停止原因 |
| **Session projection** | 从事件流派生 UI 视图，不另存状态 | 已采用：轨迹/账单/验收都从事件投影 |

---

## 五、数据模型

### 5.1 新表：`agent_run_events`

```sql
CREATE TABLE IF NOT EXISTS agent_run_events (
    id BIGSERIAL PRIMARY KEY,
    run_id UUID NOT NULL REFERENCES agent_runs(id) ON DELETE CASCADE,
    type TEXT NOT NULL,                 -- run/start, step/end, model/call ...
    node_key TEXT NOT NULL DEFAULT '',
    agent_key TEXT NOT NULL DEFAULT '',
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_run_events_run
    ON agent_run_events(run_id, id);
CREATE INDEX IF NOT EXISTS idx_run_events_type
    ON agent_run_events(run_id, type, id);

ALTER TABLE agent_run_events ENABLE ROW LEVEL SECURITY;
CREATE POLICY "API can manage run events" ON agent_run_events
    FOR ALL USING (true) WITH CHECK (true);
GRANT SELECT, INSERT ON public.agent_run_events
    TO anon, authenticated, service_role;
```

说明：

- 用 `id` 作为全局追加顺序，不另造 per-run `seq`，避免多 worker 竞争。
- 只追加，不 UPDATE；投影在 API 侧做。
- 保留期由定时任务清理；默认 30 天（可配置）。

### 5.2 补列

```sql
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS verification JSONB;
ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS preset_version INT;
ALTER TABLE agent_run_steps ADD COLUMN IF NOT EXISTS latency_ms INT;
```

`agent_run_steps.tool_calls` 已有，开始写入；`verification` 已有，runtime 开始写。

---

## 六、API 与前端

### 6.1 API

```text
GET  /agents/runs/{id}/events/history?after_id=&limit=  # 事件历史（分页，已实现）
GET  /agents/runs/{id}/trajectory?phase=            # 轨迹投影（已实现，支持 phase 筛选）
GET  /agents/runs/{id}/verification                 # 验收结论（已实现）
GET  /agents/runs/{id}/comparison                   # 同源 run 对比（已实现）
GET  /agents/runs/{id}/events/stream?after_id=      # SSE 增量（已实现，替代 0.8s 轮询）
POST /agents/runs/{id}/retry?from_checkpoint=       # 整轮重试 / 断点续跑（已实现）
POST /agents/runs/{id}/fork?until_node=             # 从某节点分叉重跑（已实现）
```

现有 `GET /agents/runs/{id}/events`（SSE 轮询）保留一个版本周期，
前端切到新接口后再下线。

### 6.2 前端同步（与后端一起改）

**运行详情（`WorkflowPanel.vue`，任务页/智能体中心共用）**
- 已接「思考与执行轨迹」折叠区：`run/step/model/tool/context` 事件按时间展示；
  `model/thinking` 显示 preview 与字数，`model/call` 显示模型/token/缓存/成本，
  `tool/call` 显示工具/状态/耗时。默认最多 40 条，避免长 run 撑爆 DOM。
- 已增加：按类型筛选（全部/思考/模型/工具/上下文/验收/节点）、事件分页
  「加载更早」、失败/取消/超预算事件高亮（网页与 Flutter 同一套 phase
  与 severity 口径）、从某节点分叉、同源运行对比表（状态/验收/成本/耗时，
  最优项标绿、相对当前显示差值、验收变化标「变」，可导出/复制 CSV，
  可切换 run）、思考全文查看（`AGENT_THINKING_FULL=1` 时，
  bundle 所有者可见）。

**智能体详情（`AgentDetail.vue`）**
- 保留现有「调参日记 / 磨合记录」作为**决策思考**；
- 增加三个只读区块：
  - **运行轨迹入口**：最近 run + 跳转任务页轨迹；
  - **验收证据**：criteria → checks → verdict，失败原因可展开；
  - **成本与缓存**：按模型/节点的 token、cache hit、cost、reasoning tokens。
- `AgentCenter.vue` / Flutter 智能体中心 KPI（已实现）：验收通过率、
  缓存命中率、模型调用数、reasoning token、成本、节点降级率/节点数。

**聊天（`XiaojiCall.vue`）**
- 生成中显示「小基思考中…」，不逐字展示原始 CoT；
- 回答结束后按场景给「查看思路」折叠块（辅导/讲解可开，考试/测评默认关）。

**移动端（Flutter）**
- 已接：智能体中心「任务与轨迹」→ run 列表 → 单次 run 的节点 /
  思考与执行事件折叠区（`lib/data/agent.dart`、
  `features/agent/agent_runs_page.dart`、`agent_run_detail_page.dart`）；
  运行中 2 秒轮询，终态停止。
- 待接：`ChatMessage.reasoning` 可选字段与聊天思考折叠块；
  轨迹筛选/全文权限/分叉与网页端保持同一套规则。

**展示红线**
- 原始 CoT 默认只给 run 所有者/管理员；学生端只给整理后的思路摘要；
- 考试、测评、校验类任务不显示思考块；
- 不把思考内容当作事实或指令，最终答案仍以 verifier 结论为准。

---

## 七、落地顺序与验收

### P0（底座，先做）

> 进度（2026-12-02）：第 1 项完成；第 2 项四个接入点全部完成
> （planner / generator / semantic verify / debate，均写 `context/assembled`）；
> 第 3 项逐调用 / cache / reasoning 字段完成；第 4 项事件与上下文测试已完成；
> `model/thinking` 采集与 WorkflowPanel「思考与执行轨迹」首版已接；
> P1 第 6 项完成（`verify/result` + `agent_runs.verification` + 前端验收卡）；
> P1 第 8 项完成（运行心跳 + 孤儿扫描 + `recovery/marked`）；
> P2 第 10 项完成事件历史、SSE 增量、轨迹投影/筛选/分页/高亮、
> 从某节点分叉与同源运行对比；
> P2 第 11 项完成检查点/断点续跑基础版、落库幂等去重与上下文裁剪事件，
> planner 长期记忆段已接 LLM 摘要压缩（其余段仍只裁剪）；
> 学生端「查看思路」网页与 Flutter 均已接（按需摘要）。

1. `agent_run_events` DDL + `events.py` + 在 `dag.py` / 模型客户端埋
   `run/step/model/thinking` 事件。
2. `context.py` + 接入 planner / generator / semantic verify / debate 四处；
   每次模型调用写 `context/assembled` manifest。
3. `llm_usage` 逐调用明细 + cache / reasoning 字段；Agent Center 成本卡先接 run 级。
4. 测试：事件顺序、失败不影响 run、上下文预算/裁剪、manifest 覆盖。

### P1（可信与可控）

5. `tool_pipeline.py` + 六个只读工具包装 + `tool_calls` 落库。
6. `VerificationResult` + `agent_runs.verification` + 验收面板。
7. `resolve_preset()` + `agent_defs` 生效 + 版本记录。
8. 孤儿 run 扫描 + `recovery/marked`。
9. 思考过程：preset 的 thinking 开关/effort；Agent Center 轨迹筛选与全文权限；
   学生端「查看思路」策略与保留期。

### P2（体验与实验）

10. 事件历史 API + SSE 增量 + 轨迹时间线 + 分叉。
11. 上下文压缩 + 检查点续跑 + 幂等去重。
12. 离线评测集（golden set）+ pass@1/pass@k + 失败样本回归。
13. 工具能力域（read/write/external）与审批；代码沙箱接入管线。
14. 思考质量指标（长度/证据引用/结论矛盾）与 thinking on/off A/B。

### 验收指标

- 事件覆盖：`model/call` 与 `context/assembled` 配对率 100%；写入失败不阻断 run。
- 上下文：四个接入点的 manifest 覆盖率 100%；预算超限时按既定顺序裁剪；
  同一输入的 system 前缀 hash 稳定。
- 成本：能按 run / 模型 / 节点拆分 token 与成本；缓存命中率可见；
  思考 token 单列，不计入正文 token。
- 思考：开启 thinking 的调用 100% 有 `model/thinking`（preview + hash）；
  默认不落全文；学生端默认看不到原始 CoT；Agent Center 可折叠查看。
- 验收：`question_gen` 100% 有 verdict；`unverified` 样本可导出。
- 回放：抽样 run 的事件投影能重建节点顺序、模型调用与验收结论。
- 回归：run 成功率、P95 延迟不劣化超过 5%。

---

## 八、软著与合规

1. **只借鉴思想**：不引入 `deepseek-harness` 包，不 vendor 任何第三方源码，
   不复制其注释、类名、事件名、目录结构。
2. **自研命名**：`run_events`、`context_pack`、`tool_pipeline`、`verification`、
   `preset`；不出现参考框架的专有术语。
3. **按业务重组**：围绕出题、批改、计划、巡检的教育闭环设计，
   不是通用 coding agent 的「翻译式」实现。
4. **保留原创证据**：本设计稿、git 历史、日志与测试都是原创过程证据；
   提交软著的 60 页源码保持自有实现，不夹带第三方代码片段。
5. **对外材料**：技术报告/答辩稿可写「参考公开 Agent Harness 设计理念」，
   不写「基于某框架」；不把参考框架的架构图直接搬进材料。

---

## 九、风险与不做清单

| 风险 | 应对 |
|---|---|
| 事件表写入量增大 | 批量 flush、异步队列、30 天保留、只存摘要与 hash |
| prompt 含隐私 | 默认只存 manifest/hash；全文落库需显式开关 + RLS + 保留期 |
| 上下文装配改变提示词导致质量波动 | 特征开关 + 四个接入点先 A/B；保留旧拼装路径可回退 |
| 工具管线包一层带来延迟 | 只读工具先接；管线内部零额外 LLM 调用；超时可配 |
| 全量 event-sourcing 复杂度过高 | 只做追加日志 + 只读投影，不做状态机重建 |
| 软著材料出现第三方痕迹 | 代码评审加一条「无第三方源码/专有命名」检查 |

**不做**：插件热插拔、动态加载、PTC 代码模式、跨进程分布式调度、
把 `dag.py` 改写成通用 Agent 内核。

---

## 附：与现有文档的关系

- 运行时与工作流：`AGENT_ORCHESTRATION_DESIGN.md`（本设计是其增量，不替代）
- 智能体中心指标与调参：`agent_center_design.md`
- 行为/接口变更落地后：同步 `SYSTEM_MANUAL.md` 5.28.x 与 6.x
- 软著材料：`docs/README.md` 的对外材料链不因本设计自动重建，按需更新
