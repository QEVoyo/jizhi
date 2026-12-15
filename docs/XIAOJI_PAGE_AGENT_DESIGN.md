# 小基页面智能体 — 全站设计（2026-10-30）

> 目标：小基常驻全站，每个页面有独立的出现位置、默认表情、可触发动作、
> 气泡文案和轻特效；桌面宠物复用同一套运行时与资产。
> 原则：**资产统一、页面配置化、事件驱动、可降级**。

---

## 一、三层架构

```
① 动画资产层
   表情静态图 + 常驻循环 + 一次性动作 + 状态过渡
        ↓
② 运行时 XiaojiAvatar
   状态机 / 预加载 / 双缓冲 / 透明动画 / 静态图降级 / 暂停恢复
        ↓
③ 行为层 XiaojiPageAgent
   页面 Profile / 全局事件总线 / 气泡文案 / 轻特效 / 页面上下文
```

**不要给每个页面单独做视频。** 页面只配置「用哪个表情、什么时候触发」，
视频是全局共用的一套资产库。

---

## 二、资产层

### 2.1 表情库

| 表情 | 类型 | 典型触发 | 优先级 |
|---|---|---|---|
| idle 平静 | 常驻循环 | 默认 | P0（已有） |
| thinking 思考 | 常驻循环 | 生成中、分析中 | P0（已有） |
| speaking 说话 | 常驻循环 | 讲解、语音输出 | P0（已有） |
| happy 开心 | 一次性 / 循环 | 答对、完成 | P0（已有） |
| sleeping 睡觉 | 常驻循环 | 长时间无操作 | P0（已有） |
| focused 专注 | 常驻循环 | 做题、计时学习 | P0（新增） |
| surprised 惊讶 | 一次性 | 异常结果、难题 | P0（新增） |
| confused 疑惑 | 一次性 | 歧义输入、没听懂 | P0（新增） |
| encouraging 加油 | 一次性 | 答错鼓励、进度落后 | P0（新增） |
| celebrating 庆祝 | 一次性 | 成就、连续打卡 | P0（新增） |
| listening 倾听 | 常驻循环 | 语音通话、等待提问 | P1（新增） |
| sad 难过 | 一次性 | 连续答错、低完成率 | P1（新增） |
| apologetic 抱歉 | 一次性 | 接口失败、服务异常 | P1（新增） |
| wink 调皮 | 一次性 | 彩蛋、轻松场景 | P1（新增） |

**首批只做 P0 的 5 个新增**：focused / surprised / confused / encouraging / celebrating。
加上已有 5 个，覆盖页面智能体约 80% 的场景。

### 2.2 视频规格

| 用途 | 格式 | 尺寸 | 背景 |
|---|---|---|---|
| 网页 / 桌宠循环 | 动画 WebP（alpha） | 720×960 | 透明 |
| 网页 / 桌宠一次性动作 | WebM VP9 alpha，回退 APNG | 720×960 | 透明 |
| PPT / 演示 | H.264 MP4 | 720×960 或 16:9 | 浅底 `#EDF1F7` |
| 降级静态图 | PNG | 415×601 / 160×232 | 透明 |

> WebView2/Chromium 支持 WebP 动画和 VP9 alpha；Safari 对 VP9 alpha 支持不稳，
> 网页端检测失败时降级到 APNG 或静态 PNG。

### 2.3 视频生产清单

| 资产 | 类型 | 来源图 | 说明 |
|---|---|---|---|
| idle_loop | 循环 | idle | 呼吸 + 轻摇摆（已有本地版） |
| focused_loop | 循环 | focused | 眼神收紧、身体前倾、轻微呼吸 |
| thinking_loop | 循环 | thinking | 托腮 + 头部摆动（已有） |
| speaking_loop | 循环 | speaking | 口型开合（已有） |
| sleeping_loop | 循环 | sleeping | 缓慢呼吸（已有） |
| listening_loop | 循环 | listening | 手放耳边、点头 |
| happy_oneshot | 一次性 | happy | 弹跳 + 眯眼笑（已有循环） |
| surprised_oneshot | 一次性 | surprised | 睁大眼、张嘴、双手抬起 |
| confused_oneshot | 一次性 | confused | 歪头、问号气泡 |
| encouraging_oneshot | 一次性 | encouraging | 握拳加油 |
| celebrating_oneshot | 一次性 | celebrating | 双手举起 + 彩带 |
| sad_oneshot | 一次性 | sad | 耳朵下垂、眼睛湿润 |
| apologetic_oneshot | 一次性 | apologetic | 双手合十、汗滴 |
| wink_oneshot | 一次性 | wink | 单眼眨、微笑 |

**一次性动作的做法**：`idle → 表情` 首尾帧生成 5 秒，倒放拼成
`idle → 表情 → idle`，再加速到 3–4 秒。这样起点和终点都是同一张 idle 图，
播放完能无缝回到循环。

**常驻状态的做法**：`idle → 状态` 过渡 + 状态循环 + 反向过渡。

### 2.4 静态表情图生产

1. 用 `qwen-image-edit-max` 以现有 idle 图为底图，提示词明确：
   - 保留：角色形象、头身比例、白色披风、J 徽章、3D 卡通风格、浅灰蓝背景
   - 只改：表情 + 手臂/头部姿态
2. 每个表情出 **2 张候选**，拼对比图人工选。
3. 选中的图再做视频；不要直接拿第一张就跑视频。
4. 固定 seed，便于复现和二次微调。

**成本预估**：首批 5 个表情 × 2 张 ≈ 10 张图；每个表情 1 条一次性视频
（480P，5 秒）≈ 0.5 元，反向免费；合计约 **5–10 元**。

---

## 三、运行时 XiaojiAvatar

### 3.1 组件职责

- 播放常驻循环；切换状态时先播过渡，再切循环。
- 双缓冲：两层 `<video>` / `<img>`，交叉淡化 120ms，避免硬切。
- 预加载：当前状态 + 相邻状态；页面切换时预加载下一页默认状态。
- 暂停：`document.hidden`、滚动出视口、低电量/省流量时暂停。
- 降级：视频/WebP 失败 → 静态 PNG；`prefers-reduced-motion` → 静态图。
- 不挡交互：容器 `pointer-events: none`，只有小基本体可点。
- 全局单例：挂在 `App.vue`，路由切换不重建，状态连续。

### 3.2 状态机

```
idle ──> thinking ──> speaking ──> idle
  │          │            │
  ├──> focused ──> idle   ├──> sleeping
  ├──> listening ──> idle │
  └──> 一次性动作（happy/surprised/confused/encouraging/celebrating/
       sad/apologetic/wink）──> 回到触发前状态
```

**中断规则**：
- 高优先级（apologetic / surprised / celebrating）立即打断。
- 普通一次性动作排队，最多排 1 个。
- 低优先级（wink）忙时丢弃。
- 同一表情 2 秒内不重复触发。

### 3.3 API

```js
const xiaoji = useXiaoji()

xiaoji.set('focused')                 // 切常驻状态
xiaoji.play('surprised', { once: true }) // 播一次性动作
xiaoji.say('这题稳了')                 // 气泡
xiaoji.react('answer:correct')         // 走当前页面的 Profile
xiaoji.move('bottom-right')            // 切位置
xiaoji.hide() / show()
```

---

## 四、行为层：页面 Profile

### 4.1 Profile 结构

```js
{
  id: 'do-question',
  match: /^\/do-question/,
  enabled: true,
  anchor: 'bottom-right',     // 'center' | 'sidebar-bottom' | 'edge-right' | {x,y}
  size: 0.5,                  // 相对 720×960
  zIndex: 40,
  idle: 'focused',
  onEnter: { expression: 'encouraging', once: true },
  onLeave: 'idle',
  interactions: {
    click: 'wink',
    hover: 'happy',
  },
  events: {
    'answer:correct': { expression: 'happy', once: true,
      bubble: ['稳！这题拿下了。', '漂亮，继续保持。'] },
    'answer:wrong': { expression: 'encouraging', once: true,
      bubble: ['没关系，看看错因。', '这题值一个复盘。'] },
    'answer:submit': { expression: 'thinking', duration: 2000 },
    'idle:60s': { expression: 'confused', once: true,
      bubble: ['卡住了？要不要提示？'] },
  },
  hideOn: ['modal:open', 'exam:fullscreen'],
  effects: ['sparkle'],
}
```

### 4.2 事件总线

```js
import { xiaojiBus } from '@/xiaoji/bus'

xiaojiBus.emit('answer:correct', { questionId, timeSpent })
xiaojiBus.emit('generation:start', { kind: 'plan' })
xiaojiBus.emit('achievement:unlock', { id: 'streak-7' })
```

**标准事件**：
- 页面：`page:enter` / `page:leave`
- 学习：`task:start` / `task:complete` / `task:fail`
- 做题：`answer:correct` / `answer:wrong` / `answer:submit`
- 生成：`generation:start` / `generation:done` / `generation:error`
- 计划：`plan:generate:start` / `plan:generate:done`
- 评估：`eval:analyze:start` / `eval:analyze:done`
- 成长：`achievement:unlock` / `streak:milestone` / `level:up`
- 社交：`message:new` / `like:received`
- 异常：`network:error` / `api:error`
- 空闲：`idle:60s` / `idle:10min` / `user:active`
- 语音：`voice:listening` / `voice:speaking` / `voice:end`
- 直接控制：`xiaoji:say` / `xiaoji:react` / `xiaoji:move`

Payload 统一带 `{ page, importance: 'low'|'normal'|'high', once, data }`。

### 4.3 文案规则

- 界面文案保持专业；小基对白口语化（既定口径，别改成统一腔）。
- 气泡 ≤ 20 字，最多两行。
- 不打断主流程：答题/考试中只做表情，不弹气泡。
- 负面场景先共情再给下一步，例如「我这边卡了一下，再试一次？」。

---

## 五、全站页面矩阵

### 5.1 公开 / 账号

| 页面 | 路径 | 出现方式 | 默认 | 触发 | 特效/气泡 | 新视频 |
|---|---|---|---|---|---|---|
| 落地页 | `/` | 右下 0.45 | idle | 滚到功能/定价→speaking；点击开始→happy | 轻光晕；「先选个考纲？」 | 无 |
| 登录 | `/login` | 底部居中 0.5 | idle | 校验失败→apologetic；成功→happy | 汗滴 | apologetic |
| 引导 | `/onboarding` | 居中 0.9 | listening | 每步→speaking；完成→celebrating | 彩带 | listening/celebrating |
| 协议/隐私 | `/agreement` `/privacy` | 隐藏 | — | — | — | — |
| 设置 | `/settings` | 侧边栏底部 0.6 | idle | 保存成功→happy；失败→apologetic | 小对勾/汗滴 | apologetic |
| 个人中心 | `/profile` | 侧边栏底部 0.6 | idle | 编辑→thinking；保存→happy | 无 | 无 |

### 5.2 核心学习

| 页面 | 路径 | 出现方式 | 默认 | 触发 | 特效/气泡 | 新视频 |
|---|---|---|---|---|---|---|
| 主界面 | `/home` | 居中/左栏 1.0 | idle | 任务完成→happy；连续学习→encouraging；点输入→listening | 气泡「今天还有 N 个小任务」 | listening/encouraging |
| 学科计划 | `/subject-plan` | 侧边栏 0.7 | thinking | 诊断→thinking；计划生成→thinking；完成→speaking | 进度光晕 | 无 |
| 考纲详情 | `/subject-plan/:syllabusId` | 右下 0.55 | idle | 选考纲→happy；开始诊断→thinking | 气泡「先摸底，别急着刷题」 | 无 |
| 练习 | `/subject-plan/:syllabusId/practice` | 右下 0.55 | focused | 答对→happy；答错→encouraging；提交→thinking | sparkle | focused/encouraging |
| 真题 | `/subject-plan/:syllabusId/exam/:paperId` | 右下 0.45 | focused | 计时→speaking；交卷→thinking；出分→surprised/celebrating；超时→apologetic | 全屏时隐藏 | focused/surprised/celebrating |
| 学习计划 | `/learning-plan` | 侧边栏 0.7 | idle | 任务完成→happy；落后→encouraging；调整→thinking | 气泡「今天先做 3 个」 | encouraging |
| 计划预览/详情 | `/plan-preview` `/plan-detail/:id` | 右下 0.6 | speaking | 讲解→speaking；完成→happy | 无 | 无 |
| 每日任务 | `/plan-lesson/:taskId` | 右下 0.5 | focused | 讲解→speaking；完成→celebrating | confetti | focused/celebrating |
| 做题 | `/do-question/:taskId` | 右下 0.5 | focused | 答对→happy；答错→encouraging；提交→thinking；卡 60s→confused | sparkle/question | focused/confused/encouraging |
| 掌握度 | `/mastery-board` | 侧边栏 0.6 | thinking | 分析→thinking；薄弱点→surprised；建议→speaking | 高亮 | surprised |
| 题集 | `/set-detail` | 右下 0.5 | idle | 收藏→happy | 小对勾 | 无 |
| 定向生成 | `/generate-from-mastery` | 右下 0.55 | thinking | 生成中→thinking；完成→speaking/happy；失败→apologetic | 进度光晕 | apologetic |
| 资源库 | `/resource-lib` | 侧边栏 0.6 | idle | 生成/收藏→happy | 无 | 无 |
| 评估中心 | `/evaluation-center` | 右下 0.55 | thinking | 分析→thinking；报告→speaking；异常→surprised | 光晕 | surprised |
| 评估报告/表 | `/evaluation-report` `/evaluation-table` | 右下 0.5 | speaking | 低分→encouraging | 无 | encouraging |
| 画像 | `/profile-card` | 右下 0.55 | speaking | 总结→speaking；彩蛋→wink | 星星 | wink |
| 词条本 | `/wordbook` | 右下 0.45 | listening | 发音→speaking；掌握→happy | 声波 | listening |
| 每日学习 | `/daily-learn/:id?` | 右下 0.5 | focused | 完成→celebrating；中断→encouraging | confetti | focused/celebrating |
| 视频广场/详情 | `/video-square` `/video/:id` | 右下 0.4 | idle | 播放→speaking；暂停→idle；久置→sleeping | 无 | 无 |

### 5.3 小基专属

| 页面 | 路径 | 出现方式 | 默认 | 触发 | 特效 |
|---|---|---|---|---|---|
| 小基设置 | `/xiaoji/settings` | 居中 0.8 | idle | 试听→speaking；保存→happy | 声波 |
| 语音通话 | `/xiaoji/voice-call` | 居中 1.0 | listening | 聆听→listening；回答→speaking；挂断→sleeping | 声波/呼吸光圈 |
| 搜索 | `/xiaoji/search` | 居中 0.7 | thinking | 搜索→thinking；结果→speaking | 无 |
| 树 | `/xiaoji/tree` | 居中 0.8 | focused | 展开→thinking | 节点光点 |

### 5.4 成长 / 社区

| 页面 | 路径 | 出现方式 | 默认 | 触发 | 特效 |
|---|---|---|---|---|---|
| 学程 | `/career` | 侧边栏 0.6 | idle | 升级→celebrating；差一点→encouraging | confetti |
| 段位/任务/成就 | `/career/rank` `/career/tasks` `/career/achievements` | 右下 0.5 | idle | 领奖→celebrating；未完成→encouraging | confetti |
| 社区 | `/community` `/community/*` | 右侧边缘 0.45 | listening | 新消息→wink；点赞→happy | 小星星 |
| 好友聊天 | `/community/chat/:friendId` | 右下 0.4 | listening | 输入→thinking；发送→speaking | 无 |
| Q&A / 帖子 | `/qa` `/post/:id` | 右侧边缘 0.4 | listening | 提问→thinking；回答→speaking | 无 |
| 消息中心 | `/message` | 右侧边缘 0.4 | listening | 新消息→wink；清空→happy | 红点联动 |

### 5.5 工具 / 管理

| 页面 | 路径 | 出现方式 | 默认 | 触发 |
|---|---|---|---|---|
| 智能体中心 | `/agent-center` `/agent-center/:agentKey` | 右下 0.5 | thinking | 分析→thinking；调参→speaking；完成→happy |
| API 中心 | `/api-center` | 角落 0.35 | idle | 测试→thinking；成功→happy；失败→apologetic |
| 指南/开源/主题/调试/动画演示 | `/guide` `/open-source` `/theme` `/vlp-debug` `/animation-demo` | 角落 0.3 或隐藏 | idle | 默认静默 |
| 管理后台 | `/admin` `/admin/*` | **默认隐藏** | — | 可选角落助手（thinking/speaking） |

### 5.6 默认规则

任何没有单独 Profile 的路由：

```
右下角 0.4，idle，静默；
/admin、/agreement、/privacy 默认隐藏；
/login、/onboarding 用自己的 Profile。
```

这样新增页面不用改代码，自动获得小基。

### 5.7 任务进度环与任务托盘（2026-10-31）

- **数据源**：`stores/runStore.js` 轮询 `GET /agents/runs`（与智能体中心同一接口）；
  不再有独立的 `/tasks` 接口或任务中心页面
- **头像右上角**：`activeRuns.length > 0` 时出现 conic-gradient 进度环，环内数字是
  活跃任务数，环的填充取所有活跃 run 的平均 `progress`
- **任务托盘**：点进度环或菜单「任务」进入 `mode='tasks'`，逐条显示
  标题 / 百分比 / 阶段；`awaiting_confirm` 给「去确认」（带 `input.job_id`
  打开上传小窗），有 `link` 给「看结果」，所有进行中任务可取消
- **完成提醒**：`runStore` 检测到活跃 → 终态时派发 `xiaoji-run-done`；
  `XiaojiPageHost` 弹 `mode='action'`，完成用 happy、失败用 thinking；
  正在总结/识图/处理动作时不打断
- **与小窗的分工**：小窗负责选文件、确认可出题点、批量提交；关掉小窗后
  解析/生成继续，小基负责跨页进度与完成提醒
- **取消**：统一走 `POST /agents/runs/{id}/cancel`，不在前端各写一套

---

## 六、桌面宠物

### 6.1 现状

- `_devtools/jizhi-desktop/src-tauri/tauri.conf.json` 已有 `pet` 窗口：
  220×220、透明、置顶、不占任务栏、可拖动。
- `_devtools/jizhi-desktop/ui/pet.html` 目前用静态 WebP
  （`pet/xiaoji_idle.webp`、`pet/xiaoji_speaking.webp`）。
- Rust 已有：`set_pet_visible` / `is_pet_visible` / `set_pet_token` /
  `set_pet_api_base` / `set_pet_prefs` / `get_pet_config` / `set_pet_size`。

### 6.2 改造

- 桌宠**复用同一个运行时和资产**，不另做一套。
- 窗口尺寸按 3:4 调整（建议 240×320，或 220×293），保持透明/置顶。
- 循环用透明动画 WebP；状态切换用双 `<img>` 交叉淡化。
- 桌宠 Profile：

```js
{
  id: 'desktop',
  anchor: 'bottom-center',
  idle: 'idle',
  onEnter: { expression: 'happy', once: true },
  events: {
    'idle:10min': 'sleeping',
    'user:active': 'idle',
    'study:reminder': { expression: 'speaking', bubble: ['该学一会儿啦'] },
    'pomodoro:focus': 'focused',
    'app:notification': { expression: 'wink', once: true },
  },
}
```

- 点击：happy/wink；右键：保留现有轮盘菜单；拖动：现有窗口拖动。
- 从主应用同步事件：Tauri event / 后端通知 / 本地计时器。

### 6.3 透明素材

- 5 个循环重渲成带 alpha 的动画 WebP（本地渲染，无 API 成本）。
- 一次性动作和状态过渡用 WebM alpha；WebView2 不支持时回退 APNG。
- 模型生成的浅底过渡不直接用于桌宠；桌宠用交叉淡化 + 本地循环。
- 如果以后要模型过渡也透明：在纯绿底上生成，再做 chroma key + despill 测试；
  不要直接对白底角色做亮度抠像。

---

## 七、视频拼接瑕疵的修复

**现象**：当前 demo 里状态切换有轻微跳。

**根因**：每条过渡的**实际尾帧**和目标状态图不是同一张；
模型只是「接近」目标图，硬切就会露馅。

**修复方案（按优先级）**：

1. **实际尾帧接下一段首帧**
   - 生成 `A→B` 后，抽出实际最后一帧 `B_actual`；
   - 下一段 `B→A` 或 `B` 循环用 `B_actual` 做首帧，而不是静态 `B.png`；
   - `xiaoji_manifest.json` 记录每个衔接帧的 md5。
2. **接缝交叉淡化**
   - 两帧均值差 > 2/255 时，加 **120ms** 交叉淡化；
   - 用双层 `<img>/<video>`，不要用 ffmpeg 重编码。
3. **一次性动作正放 + 倒放**
   - 起点和终点都是同一张 idle，播放完无缝回循环。
4. **统一定版尺寸**
   - 所有状态图统一 720×960、角色高 820、底部 920；
   - 过渡和循环用同一套锚点，避免模型生成时比例漂移。
5. **过渡生成时固定 seed / 分辨率**
   - 480P 稳定；720P 曾在插帧阶段报 `AlgoError`，除非必要不升。

**明天动手顺序**：先抽尾帧 → 重新串现有 4 条过渡 → 看接缝；
再决定是否重生成哪一条。

---

## 八、素材命名与清单

```
public/xiaoji/
  xiaoji_idle_loop.webp
  xiaoji_focused_loop.webp
  xiaoji_thinking_loop.webp
  xiaoji_speaking_loop.webp
  xiaoji_sleeping_loop.webp
  xiaoji_listening_loop.webp
  xiaoji_happy_oneshot.webm
  xiaoji_surprised_oneshot.webm
  xiaoji_confused_oneshot.webm
  xiaoji_encouraging_oneshot.webm
  xiaoji_celebrating_oneshot.webm
  xiaoji_sad_oneshot.webm
  xiaoji_apologetic_oneshot.webm
  xiaoji_wink_oneshot.webm
  xiaoji_manifest.json
```

`xiaoji_manifest.json` 每个条目：

```json
{
  "id": "focused_loop",
  "type": "loop",
  "file": "xiaoji_focused_loop.webp",
  "duration": 4.0,
  "alpha": true,
  "firstFrameMd5": "...",
  "lastFrameMd5": "...",
  "fallback": "xiaoji_focused.png"
}
```

PPT 用的浅底 MP4 单独放 `_devtools/xiaoji_anim/dist/`，不要混进 `public/`。

---

## 九、实施排期

### 明天（Day 1）

1. 确认首批 5 个新增表情；开通 `qwen-image-edit-max` 并加入 Key 白名单。
2. 生成 5 个表情各 2 张候选，拼对比图定稿。
3. 搭 `src/xiaoji/`：`profiles.js`、`bus.js`、`runtime.js`、
   `XiaojiAvatar.vue`、`XiaojiHost.vue` 骨架。
4. 先接 3 个试点：`/home`、`/do-question`、`/xiaoji/voice-call`。

### Day 2–3

5. 5 个新增表情生成一次性视频；5 个已有循环重渲透明 WebP。
6. 全局 `XiaojiHost` + 事件总线接入核心 10 个页面。
7. 桌宠替换为透明动画 + 同一运行时。

### Week 2

8. 补齐 P1 表情（listening/sad/apologetic/wink）。
9. 页面特效（sparkle/confetti/question/peek）与气泡文案。
10. 性能、降级、`prefers-reduced-motion`、验收。

---

## 十、验收清单

- [ ] 每个路由都有 Profile 或命中默认规则
- [ ] 页面切换时小基不重建、不闪、状态连续
- [ ] 所有接缝无可见跳变（或 120ms 内交叉淡化）
- [ ] 视频失败自动降级静态图
- [ ] 不挡点击、不挡表单、不挡考试全屏
- [ ] 页面隐藏/窗口最小化时暂停播放
- [ ] `prefers-reduced-motion` 下只显示静态图
- [ ] 桌宠透明、置顶、可拖动、右键菜单正常
- [ ] 连续 30 分钟无内存增长/无控制台报错
- [ ] 所有资产总大小可控（首屏只预加载 idle）

---

## 十一、待确认

1. 首批新增表情是否就按 focused / surprised / confused / encouraging / celebrating？
2. 管理后台是否默认隐藏小基？还是保留一个角落助手？
3. 桌宠窗口是否改成 240×320（3:4）？还是保持 220×220 裁切？
4. 语音通话要什么样的口型精度？现在只能用开合循环，不做音素级。
5. 网页端是否要兼容 Safari？如果要，VP9 alpha 需要 APNG 回退。

---

## 十二、2026-10-30 落地记录（第一版，已上线代码）

> 这一版没有按上面完整的 `XiaojiAvatar` / `XiaojiHost` 重构，而是在现有
> `components/XiaojiPageHost.vue` 上先把「动画 + 每页能办事」做出来。
> 下面的记录描述**现在代码里真实存在的东西**，上面章节仍作为后续完整形态的目标。

### 12.1 页面与显隐

- 常驻在登录后的业务页右下角，可拖动；位置存 `localStorage.xiaoji_page_pos`
- 不显示：`/home`（全屏小基）、`/xiaoji/*`、`/admin/*`、登录/引导/协议页

### 12.2 动画

- 主形态：`public/xiaoji/xiaoji_<state>_loop.webp`（idle / happy / thinking /
  speaking / sleeping，8fps 短循环，alpha 透明）
- 待机每 7–14 秒随机切 happy / thinking / sleeping，再回 idle
- 图片上叠加 `xj-float` CSS 浮动：即使 WebP 没播放，也不会是死图
- WebP `onerror` 先 cache-bust 重试一次，仍失败才回落静态 PNG
- `prefers-reduced-motion: reduce` 下关闭浮动动画
- 拖动时暂停动画，避免拖拽手感冲突

### 12.3 页面专属动作

- 入口：`pageActions` computed，按 `routePath` 正则匹配；气泡里先显示「针对这页」，
  再显示通用动作（总结/概览/截图/搜索/传资料/聊天/隐藏）
- 学程 `/career*`：
  - 「快完成任务」：`GET /career/task-progress/{uid}`，列出进度 ≥50% 的任务
  - 「可领取任务」：对 `ready && !done && !locked` 的任务逐个
    `POST /career/task/claim`，汇总积分；完成后派发 `xiaoji-claimed-tasks`，
    `CareerTasks.vue` 监听后 `loadData()` 刷新
  - 「看好友排行」：`/career/rank`；该页已内嵌 `components/community/Rank.vue`
    （好友+自己按段位/积分排序，领取奖励后静默刷新）
- 资源库 / 题集：薄弱点出题、传资料出题、掌握度看板
- 做题页：今日任务、薄弱点、问小基
- 评估页：生成新计划、评估表、薄弱点
- 计划页：今日任务、掌握度、评估报告
- 社区：动态广场、好友私信、消息中心
- 掌握度页：薄弱点出题、回资源库
- 视频：视频广场、问小基
- 消息中心：好友私信、回首页
- 画像 / 智能体中心：看掌握度、回首页

### 12.4 尚未做（对上面章节的差距）

- 独立 `XiaojiAvatar` / `XiaojiHost` 组件拆分与事件总线
- 口型同步、视频形态、桌宠复用
- 页面级 Profile 的完整文案/特效矩阵
- `prefers-reduced-motion` 下 WebP 本身仍会播放（只关了 CSS 浮动），
  需要后续换成静态帧或暂停 WebP 播放

---

## 十三、2026-11-04：记忆流（路线记忆）

> 目标：小基在页面里不只是「这一页能做什么」，还知道**你通常怎么走**。
> 再次打开时能接上上次停的地方；走得越久，下一步越准。它记的是有方向的路线，
> 不是「最近访问」倒序列表。

### 13.1 边界

- 只在**页面驻扎小基**里呈现（主页全屏小基不重复做）；入口在气泡的「记忆流」区
- **不自动跳转**：只给可点击的建议；新会话第一次落到业务页时，头像上方
  （靠近窗口顶部时翻到下方）露一次「接着上次」小提示，点 × 本次会话不再打扰
- 只记页面路径、时间、点击，不记页面内容；按用户隔离存本机
- 第一版不做跨设备同步，不发网络请求；后续如要同步，批量写 `agent_memory`

### 13.2 数据模型

`localStorage.jz_route_memory_v1:{user_id}`：

```
{
  v: 1,
  last: { key, path, fullPath, at },          // 上次锚点
  pages: {
    [pageKey]: { w, n, dwell, last, path, fullPath }
  },
  edges: {
    [fromKey]: {
      [toKey]: { w, n, last, accept, reject, mutedUntil, path, fullPath }
    }
  },
  stats: { resume_accept, resume_reject },
  customRoute: {                               // 用户自己设的固定路线
    steps: [{ key, path, title }],
    updatedAt
  }
}
```

- `pageKey` 用路由模板归一（动态 id 收敛），`path` 保留最后一次真实路径，
  `fullPath` 用于「接着上次」精确回到带 query 的页面
- 有效访问：可见停留 ≥ 5s；转移：离开页至少待 1s、且最后 10 分钟内有交互
- 权重按 14 天半衰期衰减；每页最多 6 条出边，全局最多 50 个页面，60 天清理

### 13.3 建议与反馈

| 类型 | 门槛 | 说明 |
|---|---|---|
| 接着上次 | 跨会话 ≥30 分钟、≤14 天；上次不是 `/home` | 用 `fullPath` 精确回到原页面 |
| 下一步常去 | 出边 ≥3 次、占比 ≥40%、有效 ≥1.2、领先次优 ≥1.3 倍 | 有方向的预测 |
| 常走路线 | 第二跳也过放松门槛（≥2 次、≥32%、有效 ≥0.9） | 展示 3 步，如「资源库 → 薄弱点出题 → 掌握度」 |

- 点击建议：`w += 1.5`，`accept+1`
- 「不太准」：`w *= 0.35`，`reject+1`，该边静默 3 天
- 证据不够时整块不渲染；不在冷启动阶段猜
- 「清空记忆」二次确认，只清学习部分，保留「我的路线」；清空后当前访问不补记，
  避免刚清空又长回来

### 13.4 实现位置

- `frontend/src/utils/routeMemory.js`：采集、衰减、阈值、反馈、存储
- `frontend/src/main.js`：首屏后 `requestIdleCallback` 动态安装全局路由记录
  （小基在 `/home`、管理后台、协议页不挂载，但路线要从首页开始记）
- `frontend/src/components/XiaojiPageHost.vue`：气泡「记忆流」区 + 头像上方
  「接着上次」小提示
- `frontend/src/utils/pageMeta.js`：补动态路由标题（帖子/视频/计划/私聊等）
- `frontend/src/utils/legalDocs.js`：隐私政策第 6 节补「常用路线，仅本机」

### 13.5 验证与未做

- 离线脚本验证：三次同向转移出下一步与三步路线；两次转移不出建议；
  停留 <5s 不计访问；跨 31 分钟出新会话锚点；拒绝后不再推；清空后建议与
  localStorage 都消失
- 自定义路线另验：保存/读取；当前页在中间/终点/路线外分别给下一站/回起点/去起点；
  清空学习记忆后我的路线保留；删除路线；少于 2 步不保存、超过 10 步裁剪
- 前端 `npm run build` 通过；`routeMemory` 单独 9.25KB（gzip 3.57KB），
  入口 77.00KB / 27.59KB gzip
- 未做：浏览器真机走查（气泡/小提示/深色主题/移动端）、跨设备同步、
  页面内动作级路线、基于时段/星期的路线、推荐效果指标

### 13.6 自定义路线：我的路线

- 入口：小基气泡「通用」区的「🗺 设置路线」；已设置时「我的路线」块里也有「编辑」
- 编辑器：按命名册选页面（或直接加入当前页，保留 query/hash），2–10 步；
  支持上移/下移/移除；
  保存 / 取消 / 删除（删除需点两次）
- 展示：气泡最上方「我的路线」块，按当前位置给下一站：
  当前页在路线中间 → 下一站；当前页是终点 → 回起点；
  当前页不在路线里 → 去起点。路线本身始终显示为 `A → B → C`
- 与学习记忆分开：`customRoute` 单独存储，不参与衰减、阈值和「不太准」反馈；
  「清空记忆」只清学习部分，不删「我的路线」
- 实现：`routeMemory.js` 的 `getCustomRoute / saveCustomRoute / clearCustomRoute /
  nextCustomStep`；`XiaojiPageHost.vue` 的 `mode='route'` 编辑器

---

## 十四、2026-11-11：页面事件感知

> 这一章落地设计书 4.2「事件总线」的最小版本：页面把已经发生的事告诉小基，
> 小基做表情、说一句；不做语音、不做页面内动作级路线。

### 14.1 边界

- 只做「事实 → 表情/一句短话」，不新增界面、不自动跳转、不打断表单。
- 事件通过独立模块传递，页面不直接 import 小基组件，避免页面和驻扎组件耦合。
- 文案继续按 4.3：界面专业，小基对白口语化；一句不超过 20 字左右。
- 考试页（`/exam/`）只做表情，不弹字。
- 反应文字 `pointer-events: none`，绝不挡页面点击。

### 14.2 事件总线

`frontend/src/xiaoji/bus.js`：

```js
emitXiaoji('answer:correct', { data: { question_type: 'choice' } })
const off = onXiaoji('answer:correct', detail => { ... })
const offAll = onXiaoji('*', detail => { ... })   // 通配
emitXiaoji('xiaoji:say', { text: '先歇会儿。', look: 'happy' })
emitXiaoji('xiaoji:react', { look: 'thinking', ms: 1800 })
```

- `detail` 统一带 `{ type, page, at, importance, once, data }`；
  `xiaoji:say / xiaoji:react` 额外带 `text / look / ms`。
- `page` 取 `window.location.pathname`；异步任务完成时用户已换页，则丢弃。
- 订阅者异常只 `console.error`，不影响发事件的页面。
- 开发模式暴露 `window.__xiaojiEmit`，可在控制台验证反应。

### 14.3 反应规则

`frontend/src/xiaoji/reactions.js`：

| 事件 | 表情 | 持续时间 | 冷却 | 文案 |
|---|---|---|---|---|
| `answer:submit` | thinking | 1.8s | 2.5s | 无 |
| `answer:correct` | happy | 2.6s | 1.2s | 随机一句鼓励 |
| `answer:wrong` | thinking | 3.2s | 1.2s | 先共情再看错因 |
| `generation:start` | thinking | 4.2s | 6s | 「开始搞了，你先去忙别的。」 |
| `generation:done` | happy | 3s | 4s | 「弄好了，去看看结果？」 |
| `generation:error` | thinking | 3.6s | 6s | 「我这边卡了一下，再试一次？」 |
| `plan:generate:*` | 同上 | 同上 | 同上 | 计划开始排 / 排好了 / 没排成 |
| `network:error` | thinking | 3s | 8s | 「网络抖了一下，稍后再试。」 |

- 同一事件按 `cooldown` 节流；不同事件之间至少 200ms，避免表情乱跳，
  又不会吞掉「交卷 → 答对」这种快速连续事件。
- `payload.once` 按「事件类型 + 页面」只反应一次。
- 正在总结/识图/办动作（`mode=loading/imageLoading` 或 `actionBusy`）时不抢状态。
- 反应文字只在气泡未展开、小基未被拖拽时显示；打开气泡立刻收起。

### 14.4 展示

- 新增 `.xj-reaction-chip`：头像上方（靠近窗口顶部时翻到下方）的小气泡，
  3.2–4.2 秒自动消失，`pointer-events: none`。
- 「接着上次」提示也在头像上方时，反应气泡再往上叠 44px，避免互相覆盖。
- 切页、隐藏小基、打开气泡时清空。
- `prefers-reduced-motion: reduce` 下不做气泡入场动画；同时把头像从 WebP
  循环换成静态 PNG，补上 12.4 记录的历史差距。

### 14.5 已接入页面

| 页面 | 事件 |
|---|---|
| `views/SubjectPractice.vue` | `answer:submit`；编程题/AI 批改明确对错后 `answer:correct/wrong`；异常 `network:error` |
| `views/DoQuestion.vue` | 同上（含编程题沙箱判分） |
| `views/GenerateFromMastery.vue` | `generation:start/done/error` |
| `views/ExamPaper.vue` | `plan:generate:start/done/error` |
| `views/SyllabusDetail.vue` | `plan:generate:*`（含已存在计划的重建分支） |

### 14.6 验证与未做

- Node 离线脚本：直接订阅/通配订阅、退订；`resolveReaction` 对
  `answer:correct`、`answer:wrong`、`xiaoji:say`、未知事件分别返回正确结果。
- `npm run build` 通过；入口 77.32KB / 27.71KB gzip，
  `XiaojiPageHost` chunk 44.34KB / 16.93KB gzip。
- 未做：真实浏览器点击走查（需要登录态）；`runStore` 任务完成/失败统一走总线
  （当前仍用 `xiaoji-run-done` 弹完整气泡，避免双提示）；语音/口型；
  点击反应消息打开详情；反应命中率埋点。
