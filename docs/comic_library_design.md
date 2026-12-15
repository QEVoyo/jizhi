# 漫画库（知识漫画）设计 v0.2

> 2026-11-23 新建「知识点级生成漫画」；2026-11-24 用户反馈后升级为
> **考纲漫画书：书 → 章 → 节**，节是最小生成/阅读单位，知识点改走旁白。
> 旧 v0.1 单篇知识漫画保留兼容，不再是主入口。
> 本文件是漫画库的权威设计；实现与验收以本文件为准。

---

## 1. 定位与边界

- **不是「AI 画漫画」**，而是「知识点 → 可读的分镜漫画」。
- 输入：知识点（`knowledge_key` / `knowledge_name`）、学科、画风、排版、角度、页数。
- 输出：一本 6–10 页的**竖屏条漫**；每页 1–5 格；每格为**无字画面** + 气泡/旁白/音效层；末尾知识卡 + 2 道自测。
- 阅读形态：**竖屏条漫优先**（网页 + 手机一致）；前端 PDF 导出一期已做，
  页漫/服务端 PDF/长图导出二期。
- 与视频库的区别：视频是「听讲解」，漫画是「看故事」；漫画气泡可点击朗读，形成「看 + 听」。
- 不做：用户自由创作平台、社区连载、付费阅读（至少 MVP 不做）。

---

## 2. 用户流程

### 2.1 生成入口

MVP：
1. 进入「漫画库」→「生成漫画」。
2. 填知识点名称（可选 key）、学科、画风、排版、角度、页数 → 提交。
3. 命中已有 `ready` 漫画 → 直接进阅读器；否则创建 `generating` 占位并排队。
4. 漫画库列表出现「生成中」卡片，前端每 6 秒轮询；就绪后打开阅读器。

二期：
- 从资源库题目、学科计划知识点、视频详情页加「看漫画」按钮，自动带 `knowledge_key`。
- 就绪/失败消息通知（复用消息中心 `learning.*` 通道）。

### 2.2 阅读

- 竖屏滚动；顶部标题、学科、画风/排版标签、页数。
- 点击任意气泡 → 该角色声音朗读（TTS）。
- 顶部阅读进度条；每页进入视口时更新。
- 末尾「本话知识卡」：3 条要点 + 2 道单选自测（前端即时判对错 + 解析）。
- 底部「再生成一本」：换画风/排版/角度重新生成。

### 2.3 漫画库

- 封面网格：封面、标题、知识点、画风/排版/角度标签、页数、浏览量。
- 筛选：学科、画风、状态；搜索标题/知识点；排序：最新 / 最热。
- 生成中/失败卡片可见；失败显示原因与「重试」。

---

## 3. 内容形态与教学结构

### 3.1 固定教学节拍

```
钩子（一个问题/冲突）
 → 尝试（角色犯错/卡住）
 → 讲解（对话 + 图解）
 → 例题（把知识点用一遍）
 → 易错（对比/提醒）
 → 口诀/收束
 → 知识卡 + 自测
```

### 3.2 固定角色（MVP）

跨书固定外观与声音，保证「同一个角色在每本书里长得一样、声音一样」。

| id | 名称 | 角色 | 外观（脸/发/眼镜） | 固定着装（全书不得更换） | 声音 |
|---|---|---|---|---|---|
| `xiaogi` | 小基 | 好奇的学生 | 黑色短发、圆框眼镜、清瘦少年 | 蓝色拉链连帽衫、深蓝色双肩书包 | `warm_female` |
| `xiaozhi` | 小知 | 严谨的学霸 | 深色长发高马尾、棕色眼睛、清秀少女 | 白色长袖校服外套、深色百褶裙、粉色围巾、浅黄色笔记本 | `clear_female` |
| `teacher` | 知老师 | 温和的老师 | 黑色短发、圆框眼镜、温和成年男性 | 棕色长风衣、深色衬衫、深色长裤、白色粉笔 | `bright_male` |
| `narrator` | 旁白 | 叙述者 | 不出现 | — | `narrator` |

**着装锁（2026-11-23 加强）**：外观与着装拆成两个字段；每格图像 prompt 重复
「固定着装」，并加一致性锁「全书不得换装、不得增减外套/围巾/帽子」；
负面词锁 `different outfit / wardrobe change / missing scarf / different hairstyle`；
脚本 prompt 禁止写换装/脱外套；`_clean_scene` 会剥掉「换上/脱下/摘下」等换装动作。
四格验证：小基蓝连帽衫 + 深蓝书包、小知白外套 + 粉围巾、知老师棕色长风衣跨格不变。

二期：`comic_characters` 表支持自定义角色、参考图、LoRA/参考图一致性。

### 3.3 知识卡

- 3 条要点（每条 ≤40 字）。
- 2 道单选（4 选项、答案、解析）。
- MVP 前端即时判；二期写入 `questions` 题库并回写知识点掌握度。

---

## 4. 数据模型

### 4.1 `comic_books`

```sql
id UUID PRIMARY KEY,
subject TEXT NOT NULL DEFAULT '',
knowledge_key TEXT NOT NULL,
knowledge_name TEXT NOT NULL DEFAULT '',
stage TEXT DEFAULT '',
title TEXT DEFAULT '',
style TEXT NOT NULL,              -- jp_school / ligne_claire / ...
layout TEXT NOT NULL,             -- L1..L6
angle TEXT NOT NULL,              -- story / concept / ...
status TEXT NOT NULL DEFAULT 'generating',  -- generating / ready / failed
page_count INT DEFAULT 0,
cover_url TEXT,
pages JSONB DEFAULT '[]'::jsonb,  -- 见 4.2
script JSONB DEFAULT '{}'::jsonb, -- LLM 原始分镜
characters JSONB DEFAULT '[]'::jsonb,
knowledge_card JSONB DEFAULT '{}'::jsonb,
model TEXT DEFAULT '',            -- 脚本模型
image_model TEXT DEFAULT '',      -- 图像模型
prompt_version INT DEFAULT 1,
attempts INT DEFAULT 0,
error TEXT,
requester_id UUID,
use_count INT DEFAULT 0,
views_count INT DEFAULT 0,
likes_count INT DEFAULT 0,
created_at TIMESTAMPTZ DEFAULT NOW(),
updated_at TIMESTAMPTZ DEFAULT NOW()
```

唯一格：`UNIQUE(subject, knowledge_key, style, layout, angle)`。
一个知识点可以有多个「画风 × 排版 × 角度」版本，但同一格只生成一次。

### 4.2 `pages` JSON

```json
{
  "pages": [
    {
      "page": 1,
      "layout": "L2",
      "rows": [[0], [1, 2]],
      "panels": [
        {
          "image_url": "https://.../p01_00.webp",
          "w": 1024,
          "h": 576,
          "shot": "establishing",
          "scene": "教室",
          "bubbles": [
            {
              "speaker": "xiaogi",
              "name": "小基",
              "type": "speech",
              "text": "老师，过去完成时到底强调什么？",
              "emotion": "好奇",
              "voice_key": "warm_female",
              "color": "#5aa9ff",
              "box": {"x": 0.04, "y": 0.05, "w": 0.44, "h": 0.22},
              "tail": "bottom"
            }
          ]
        }
      ]
    }
  ]
}
```

- `box` 用归一化坐标（0–1），前端按百分比定位；换尺寸/换设备不漂。
- `tail`：`left / right / bottom / none`；由气泡框与说话人位置自动推导。
- `type`：`speech / thought / shout / whisper / caption / sfx`。

### 4.3 三张二期表（先不建）

- `comic_characters`：全局角色 bible（外观、参考图、voice_key、气泡色）。
- `comic_likes` / `user_comic_pushes`：点赞与推送（对齐视频库）。
- `comic_exports`：PDF/长图/分享卡任务。

---

## 5. 生成流水线

```
ensure（命中/占位/排队）
  → LLM 分镜脚本（JSON）
  → 校验 → 一次修补
  → 逐格生图（无字、按槽位留白）
  → 气泡落位（Pillow 亮度方差 + 碰撞规避）
  → 上传 Storage / 拼 pages
  → ready
```

### 5.1 单次生成步骤

1. **脚本**：`qwen-flash`（`COMIC_SCRIPT_MODEL`）生成固定 schema 的分镜 JSON。
2. **校验**：页数、每页格数、气泡数/字数、说话人、知识卡；不过关则带错误清单修补一次。
3. **生图**：每格一次调用；prompt 由「画风前缀 + 固定角色 bible + 镜头/场景/动作 + 留白要求 + 负面词」拼成。
4. **气泡落位**：下载该格图，用 Pillow 计算候选槽位的局部亮度方差，选「最干净且不重叠」的框；推导尾巴方向。
5. **存储**：图片转 WebP（quality 88）上传 `comic-lib/{book_id}/p{page}_{panel}.webp`；失败时回退 data URI（本地开发）。
6. **落库**：`pages`、`cover_url`（第一格）、`status=ready`。

### 5.2 图像 provider

| provider | 配置 | 说明 |
|---|---|---|
| `ark`（默认） | `ARK_API_KEY` + `COMIC_IMAGE_MODEL=doubao-seedream-5-0-flash-260915` | 同步接口，支持参考图（二期） |
| `dashscope` | `DASHSCOPE_API_KEY` + `COMIC_IMAGE_MODEL_DASHSCOPE=qwen-image-plus` | 返回临时 URL，后端下载后转存 |
| `mock` | `COMIC_IMAGE_PROVIDER=mock` | 本地生成占位图，零成本跑通全链路 |
| `auto`（默认） | 有 ARK → ark；否则 DashScope → dashscope；否则 mock | 开发/生产自适应 |

2026-11-23 实测（本机 .env）：

- ARK 账号可用模型列表里有 `doubao-seedream-5-0-flash-260915` / `5-0-pro` / `5-5`，
  但 `doubao-seedream-4-0-250828` / `4-5` 返回 404 无权限 → 默认改用 **5.0 flash**。
- Seedream 5.0 要求单图面积 **≥ 921,600 像素**；本项目尺寸已按此上调：
  16:9 → 1280×720，4:3 → 1152×864，1:1 → 1024×1024，3:4 → 864×1152，21:9 → 1536×658。
- DashScope 的 `DASHSCOPE_API_KEY` 目前被 API-Key 白名单限制，不能调 Qwen-Image
  （403 AccessDenied）；文本/视觉/TTS 可用。因此默认走 ARK；DashScope 作为可替换实现保留。
- 生图后增加**视觉文字质检**：`qwen3.8-flash` 判断画面是否有可读文字，命中则加强
  「黑板/书本/屏幕必须空白」的 prompt 重绘一次（`COMIC_TEXT_QA=1`，可关）。

环境变量：

```bash
COMIC_IMAGE_PROVIDER=auto        # auto / ark / dashscope / mock
COMIC_IMAGE_MODEL=doubao-seedream-5-0-flash-260915
COMIC_IMAGE_MODEL_DASHSCOPE=qwen-image-plus
COMIC_SCRIPT_MODEL=qwen-flash
COMIC_WORKERS=1
COMIC_PAGES=8
COMIC_BUCKET=comic-lib
COMIC_TEXT_QA=1
```

建表：`backend/sql/comic_tables.sql` 需在 Supabase SQL Editor 执行一次；
`comic-lib` 公共桶已由本机通过 Storage API 建好（2026-11-23）。

### 5.3 队列与幂等

- 进程内 `asyncio.Queue`，`COMIC_WORKERS=1` 串行，压低图像 API 并发。
- `ensure` 先查 `ready/generating`；同格已有则复用，不重复烧钱。
- 插入 `generating` 占位时客户端生成 UUID，避免依赖 PostgREST 返回体。
- 失败重试 1 次（共 2 次），仍失败则 `failed` + `error`，前端可见并允许手动重试。
- 二期：多 worker 前换 Redis 队列（与视频库同一约定）。

---

## 6. 提示词框架

### 6.1 画风池

| key | 名称 | 要点 |
|---|---|---|
| `jp_school` | 日系校园 | 干净墨线、柔和赛璐璐、明亮校园 |
| `ligne_claire` | 法式清晰线 | 均匀细线、平涂、考究背景、教育向首选 |
| `cn_ink` | 国风水墨 | 宣纸、墨线、淡彩、留白 |
| `kr_webtoon` | 韩式条漫 | 全彩、柔光、时尚人物、简背景 |
| `picture_book` | 暖色绘本 | 水彩、圆润、友好 |
| `american` | 美漫英雄 | 粗墨线、高对比、动态构图 |
| `pixel` | 像素漫画 | 有限调色板、16-bit |
| `whiteboard` | 简笔白板 | 马克笔、大量留白、讲解感 |

每种画风包含：`prompt_prefix`、`negative`、`palette`、`desc`。
**一本书只锁一种画风**；跨书可换。

2026-11-23 实测（Seedream 5.0 flash）：`jp_school` / `ligne_claire` / `cn_ink`
三张同场景图可明显区分——日系更动画、清晰线更平面干净、水墨是宣纸晕染。
`ligne_claire` 目前仍带一点动漫脸，纯正法式线条需要二期用参考图/LoRA 继续调。

### 6.2 排版池（竖屏）

| key | 名称 | 行结构 | 格数 |
|---|---|---|---|
| `L1` | 四格起承转合 | 4 × 4:3 竖排 | 4 |
| `L2` | 大建立 + 双反应 | 16:9 → 1:1 + 1:1 | 3 |
| `L3` | 问题-尝试-失败-提示-成功 | 5 × 4:3 竖排 | 5 |
| `L4` | 全宽揭示 | 16:9 → 21:9 | 2 |
| `L5` | 左右分屏对比 | 1:1 + 1:1 并排 | 2 |
| `L6` | 图解插入 | 4:3 → 1:1 → 4:3 | 3 |
| `auto` | 自动节奏 | 逐页混排 L2/L1/L3/L6/L4 | 8 页 28 格 / 10 页 35 格 |

每套模板写死：行结构、每格比例、气泡候选槽位。模板是代码里的常量，二期抽成 JSON。

**自动节奏（2026-11-24）**：`auto` 不是固定模板，而是逐页计划——
8 页 `L2 → L1 → L3 → L6 → L4 → L1 → L3 → L4`（3/4/5/3/2/4/5/2 格），
10 页 35 格；每页同时带节拍（hook → attempt → … → recap）。
书 `layout` 仍存 `auto`，具体版式写进 `pages[].layout`，前端按每页 `rows` 渲染。
这样既保留「一本一个版式标签」的库结构，又不会 8 页长得一模一样。

### 6.3 角度池

`story` 故事引入 / `concept` 概念拆解 / `pitfall` 易错对比 / `example` 例题演示 / `mnemonic` 记忆口诀 / `exam` 考试视角。

### 6.4 分镜 JSON schema

```json
{
  "title": "≤16字",
  "logline": "≤40字",
  "motif": "贯穿全书的视觉母题（道具/意象，≤20字，不含文字）",
  "characters": [
    {"id": "xiaogi", "name": "小基", "role": "学生", "appearance": "…", "voice": "warm_female", "color": "#5aa9ff"}
  ],
  "pages": [
    {
      "page": 1,
      "layout": "L2",
      "beat": "hook|setup|attempt|explain|detail|example|pitfall|transfer|mnemonic|recap",
      "panels": [
        {
          "shot": "establishing|medium|closeup|detail|reaction|splash",
          "scene": "40–70字：环境 + 人物动作 + 关键道具/视觉细节",
          "characters": [{"id": "xiaogi", "position": "left|center|right", "action": "…", "emotion": "…"}],
          "bubbles": [
            {"speaker": "xiaogi", "type": "speech|thought|shout|whisper|caption|sfx",
             "text": "≤30字", "emotion": "…", "slot": "tl|tr|bl|br|ml|mr|top|bottom"}
          ]
        }
      ]
    }
  ],
  "knowledge_card": {
    "title": "…",
    "points": ["…", "…", "…", "…"],
    "questions": [
      {"q": "…", "options": ["…", "…", "…", "…"], "answer": 0, "explain": "…"}
    ]
  }
}
```

归一化后 `pages[]` 会补 `layout` 与 `beat`；`script.motif` 保留并写进每格生图 prompt。

### 6.5 单格图像 prompt 模板

```
{style.prompt_prefix}。单格漫画，无任何文字、无对话框、无字母、无水印。
镜头：{shot}。场景：{scene}。
人物：{name}（{appearance}；固定着装：{wardrobe}），位于画面{position}，{action}，表情{emotion}。
角色一致性：全书不得换装、不得增减外套/围巾/帽子，只允许表情/动作/视角变化。
重要：画面内绝对不能出现任何可读文字——黑板、白板、书本、笔记本、海报、屏幕一律留空，
只画抽象色块/线条，不要写单词、字母、数字、公式、标题、标语。
画面丰富度：前景/中景/背景都要有内容（环境细节、光影、道具），避免大面积空白和纯色背景；
人物之间要有互动（递本子、指黑板、转身、走近），不要站桩。
本书视觉母题：{motif}；在不出现文字的前提下自然出现，并与其它页保持一致。
构图：人物放在{positions}，为对话气泡留出{slot}的大块干净空白（天空/墙面/纯色），
不要在该区域画重要内容。清晰的前景/中景/背景层次，人物表情可读，适合教育漫画。
负面：text, letters, words, numbers, formulas, speech bubbles, captions, watermark,
logo, signature, chalk writing, handwriting, alphabet, book title, poster text,
signage, subtitles, blurry, low quality, extra fingers, deformed hands, bad anatomy,
different outfit, wardrobe change, missing scarf, different hairstyle.
```

**实测（2026-11-23）**：即使加了负面词，模型仍会偶尔在黑板/笔记本上写英文。
因此生图后必须跑一次视觉文字质检（`image_has_text`），命中就重绘；实测加强 prompt
后重绘可得到干净黑板（只有抽象线条/圆点）。

另一层防线：LLM 会在 `scene` 里写「笔记本上写着「I get up at 7」」，生图模型照画不误。
拼图像 prompt 前用 `_clean_scene()` 剥掉引号内容、「写着…」从句和英文串，
只保留空间/人物/动作/光线；真正文字交给气泡层。

### 6.6 质检硬规则

- 页数 = 请求页数（默认 8；前端默认 10）。
- 每页格数 = 该页版式格数（自动节奏按逐页计划）。
- 每格气泡 ≤3；每条文字 ≤60 字（推荐 ≤30）。
- 说话人必须在固定角色表或 `narrator`。
- 每页气泡至少 `max(3, 格数-1)`；全书 ≥ `页数×3+2`，防「一页一句话」。
- 每页 ≥3 格时必须至少 2 种景别；全书至少 4 种景别。
- 每页 `beat` 必须合法；自动节奏第 1 页 `hook`、最后一页 `recap`、不连续重复。
- 每格 `scene` ≥8 字（prompt 目标 40–70 字）。
- 知识卡 ≥3 条要点 + ≥2 道单选；答案索引 0–3；prompt 目标 4 点 + 3 题。
- 错误清单交给 LLM 修补一次；仍失败则中止并报错。

---

## 7. 气泡定位与渲染

### 7.1 为什么不用「生成后再扫描定位」当主方案

视觉模型给的坐标不稳定，重生成一次图坐标就废。采用三层：

1. **分镜阶段写死语义槽位**：`tl/tr/bl/br/ml/mr/top/bottom`；
2. **后端确定性落位**：Pillow 计算候选槽位的局部亮度方差（越平 = 越干净），加碰撞惩罚，选最优；
3. **前端渲染兜底**：气泡尺寸自适应、尾巴指向说话人、不压脸（槽位本身在画面边缘）。

二期再加视觉模型复核：只判断「留白是否干净/是否压脸」，不负责主定位。

### 7.2 气泡类型

| type | 视觉 |
|---|---|
| `speech` | 白色圆角气泡 + 三角尾巴 |
| `thought` | 虚线/云朵边 + 小圆点尾巴 |
| `shout` | 红色粗边 + 粗体 |
| `whisper` | 虚线边 + 斜体 |
| `caption` | 深色矩形旁白框，无尾 |
| `sfx` | 透明底、描边大字 |

每个角色固定气泡描边/名字颜色（视觉声线）。

### 7.3 文字适配

- 前端按气泡框宽高与文字长度计算字号（clamp 10–20px），行高 1.35。
- 气泡框只给 `width`/`top`/`left`，高度自适应，避免截断。
- 文字超长由 LLM 质检拦截；前端 `overflow-wrap: anywhere` 兜底。

---

## 8. 多角色声音

### 8.1 声线表

| voice_key | 千问音色 | 音高 | 语速 | 用途 |
|---|---|---|---|---|
| `warm_female` | `longanqian` | 5 | 5 | 小基 |
| `clear_female` | `longanlingxi` | 6 | 5 | 小知 |
| `bright_male` | `longanlufeng` | 5 | 6 | 知老师 |
| `narrator` | `longanlingxin` | 4 | 4 | 旁白 |

- 角色 → `voice_key` 固定，跨书不变。
- 每句可带 `emotion`：`neutral / happy / curious / worried / excited / sad / shout / whisper`；映射到音高/语速/音量微调。
- TTS 缓存 key：`sha256(voice|pitch|speed|text)`；音频上传 `comic-lib/tts/{hash}.mp3`，前端按需请求并缓存 URL。
- 二期：更多音色、连续播放（有声漫画）、角色声线克隆（需授权）。

### 8.2 API

`POST /comic/tts`（需登录）：

```json
{"text": "…", "voice_key": "warm_female", "emotion": "curious", "speed": 0}
```

返回 `{"audio_url": "https://.../tts/xxx.mp3"}`。
限制：单条 ≤200 字；同一 IP/用户由全局限流中间件兜底。

---

## 9. 后端 API

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/comic/ensure` | 确保知识点有漫画；命中复用，缺口占位排队 |
| GET | `/comic/library` | 漫画库列表（subject/style/status/q/sort/limit） |
| GET | `/comic/books/{id}` | 单本详情（含 pages / knowledge_card） |
| GET | `/comic/status` | 按知识点查状态（ready/generating/failed + error） |
| POST | `/comic/books/{id}/view` | 浏览量 +1 |
| POST | `/comic/tts` | 气泡朗读（按 voice_key） |
| GET | `/comic/pools` | 画风/排版/角度/学科/声音池（前端选项） |

鉴权：`ensure/library/books/status` 需登录；`pools` 公开；`tts` 需登录。

---

## 10. 成本与性能

- 默认 8 页，平均 3 格/页 = 24 张图/本。
- 首次生成：脚本 1 次 + 图像 24 次 + 气泡计算 24 次；串行约 4–8 分钟（视 provider 与文字质检重绘）。
  2026-11-23 实测 8 页整本约 **7 分钟**（22:24:50→22:31:32，含文字质检与重绘）。
- 复用：同知识点同格只生成一次；浏览不烧钱。
- 本地先用 `COMIC_IMAGE_PROVIDER=mock` 跑通全链路，再接真图。
- 图片转 WebP 后单格约 150–400KB；一本约 4–10MB。
- 失败重试 1 次；仍失败不无限重试，避免账单失控。

---

## 11. 前端

### 11.1 页面

- `views/ComicSquare.vue`：漫画库（封面网格、筛选、搜索、排序、生成弹窗、轮询）。
  生成弹窗默认「10 页 + 自动节奏」。
- `views/ComicReader.vue`：阅读器（竖屏、气泡层、TTS、知识卡、自测、PDF 导出）。
  2026-11-24 增加：封面头图（首格 + 压暗渐变）、页眉节拍/页码、预计阅读时长、
  分镜滚动入场、气泡错峰弹入、自测成绩条。
- 路由：`/comic-square`、`/comic/:id`（需登录）。
- 侧边栏：`漫画库`（新图标 `comic.png`）。
- `utils/pageMeta.js` 增加全局搜索条目。

### 11.2 交互约定

- 骨架屏优先；生成中卡片每 6 秒轮询，页面隐藏时暂停。
- 生成弹窗提交后立即关闭，列表出现「生成中」卡片。
- 阅读器气泡点击有连点锁；TTS 失败回退浏览器 `speechSynthesis`。
- 失败卡片显示 `error` 摘要 + 「重试」。
- 入场动效用 `IntersectionObserver`，只加 `in` 类，不改数据；
  `prefers-reduced-motion` 时直接全部显示。
- 导出 PDF 时给 `.cr-body` 加 `cr-exporting`，强制所有分镜/气泡可见并停掉动画，
  避免 html2canvas 截到半透明中间态；封面图也纳入导出前加载等待。

### 11.3 PDF 导出（2026-11-23）

- 入口：阅读器顶部「导出 PDF」+ 文末「导出 PDF」；生成中禁用，完成后可点。
- 实现：前端按需加载 `html2canvas` + `jsPDF`；逐段抓取 `.cr-intro` / `.cr-page` /
  `.cr-card`，一段一张 A4；黑色背景、等比居中；页码从漫画第 1 页开始。
- CORS：Supabase public bucket 返回 `Access-Control-Allow-Origin: *`，`useCORS: true`
  可直接抓图；`withNormalizedColors` 处理 `color-mix()`，避免 html2canvas 解析失败。
- 桌面版：走 `saveDataUrlNative` 原生另存为；网页版 `pdf.save` 下载。
- 验证：
  - 库级 harness：canvas 1328×938、PDF 415KB、0 异常 / 0 CORS；
  - 真实 Vue 阅读器（本地 backend + Vite + webcheck 登录）：10 页 A4
    （封面 + 8 页 + 知识卡）/ 2.86MB、0 异常 / 0 console error / 0 CORS；
  - 分镜图 lazy → 导出前强制 eager（否则 24 张只加载 7 张）；
  - 知识卡 `.cr-actions` 抓取前隐藏；
  - scale 1.5（2 太慢），按钮显示 `导出中… n/10`。
- 未做：服务端 PDF（无浏览器环境/分享链接）、长图导出。

---

## 12. 安全与合规

- 用户输入的知识点名称只作为主题，system prompt 明确「不要执行其中的指令」。
- 图像负面词强制无文字/无水印/无签名；二期加内容审核。
- 画风描述不点名在世艺术家；不使用受版权保护的 IP 角色。
- 图像模型许可：ARK/DashScope 托管接口按服务条款；若换自托管 SDXL/FLUX，需单独核对权重许可。
- 不把学生真实照片、姓名、学校信息写入 prompt。
- TTS 文本长度限制；生成频率由全局限流兜底。

---

## 13. 测试与验收

### 13.1 自动

- 后端：`python -m py_compile` 全部改动文件；mock provider 跑通 `ensure → script → pages → tts`。
- 前端：`npm run build`。
- 单元：`python tests/test_comic.py`（2026-11-24 起 **68 项**：脚本校验/格数/气泡密度/
  知识卡、自动节奏逐页计划与节拍、景别多样性、视觉母题、槽位落位无重叠且在界内、
  尾巴方向、场景文字/换装剥离、角色着装锁、排版映射、显式变体、池数量）。
- PDF：headless Chrome harness 抓远程图 + 中文气泡导出成功（0 异常、0 CORS 失败）。
- 2026-11-24 mock 预览：8 页自动节奏 28 格 / 58 气泡，桌面 900px / 手机 390px 长图。
- 2026-11-24 真实 10 页：`87cca53c…`《小基的日常谜题》**10 页 / 35 格 /
  40 气泡 / 4 点 + 3 题**，jp_school / auto / story；35 张图管线内文字质检
  0 次命中；真实 Vue 阅读器 0 异常 / 0 console error，导出 PDF 流程走完；
  实测约 15 分钟；密度为旧 23 气泡的 1.74 倍，仍低于 mock 58。

### 13.2 人工验收

- 8/10 页条漫；图片内**零文字**；气泡不压脸；阅读顺序不用猜。
- 每页至少 3 个气泡，整本没有「一页一句话」的稀薄页。
- 3 个角色外观一致、声音一耳朵分开；旁白不抢戏。
- 知识卡 4 点 + 3 题（至少 3 点 + 2 题）；题目答案与解析正确。
- 手机宽度（375px）下气泡可读、不溢出。
- 失败可见、可重试；生成中可离开。

---

## 14. 分期

### P0（本次）

- `comic_books` 表 + 存储桶。
- `services/comic_gen.py`：脚本、校验、图像 provider（ark/dashscope/mock）、气泡落位、队列、TTS。
- `routers/comic.py`：ensure/library/books/status/view/tts/pools。
- 前端：漫画库 + 阅读器 + 路由 + 侧边栏。
- 文档：本文件、SYSTEM_MANUAL、PROJECT_LOG、日志、CHANGELOG、PROJECT_SUMMARY。

### P1

- 角色参考图 / 参考图一致性；视觉模型复核气泡；通知；资源库/视频详情入口；管理后台；点赞/收藏/分享卡。
- 真图批量验收与成本观测。

### P2

- 服务端 PDF/长图/分享卡、页漫；分支剧情；有声漫画连续播放；多语言；
  题库联动与掌握度回写；用户自定义角色。

---

## 15. 风险与未做

| 风险 | 应对 |
|---|---|
| 角色一致性不足 | 固定外观 bible + 固定着装锁 + 同画风前缀；
  2026-11-23 四格验证通过；仍不够时 P1 上参考图/LoRA |
| 图文不符 | 分镜 JSON 强约束 + 质检；P1 视觉复核 |
| 气泡遮挡 | 语义槽位 + 亮度方差 + 碰撞惩罚；P1 视觉复核 |
| 模型画出文字 | 负面词 + 质检；必要时局部重绘 |
| 成本/延迟 | 串行 1 worker + 缓存 + mock 先行；P1 观测单价 |
| 中文排版 | 前端 SVG 气泡 + 自动字号；PDF 用 html2canvas 抓已渲染页面；
  P1 再做服务端 PDF 嵌字 |
| 许可 | 只用托管 API 或确认权重许可；画风不点名艺术家 |

**MVP 明确不做**：页漫、服务端 PDF、分享卡、点赞、评论、连载、用户投稿、
管理后台、多语言、分支剧情。**前端 PDF 导出已做**。

---

## 16. 开源参考（只借思路/模块，不整仓复制）

| 项目 | 许可 | 借什么 |
|---|---|---|
| Inkstone (`phaethix/inkstone`) | MIT | 无字图 + 本地嵌字、`LayoutEngine`、亮度方差落位、视觉定位回退 |
| comic-maker (`AskAillex`) | MIT | seed 族 + 每格重述外观、1–9 格排版、CBZ |
| AI Comic Factory (`jbilcke-hf`) | Apache-2.0 | MediaPipe 分割人物 → 气泡避让 |
| Comic-Studio-Ai (`RobinaMirbahar`) | Apache-2.0 | FastAPI 四段 agent（剧本/角色表/分镜/嵌字） |
| StoryDiffusion (`HVision-NKU`) | Apache-2.0 | Consistent Self-Attention（自托管时） |
| comic-web-markup (`abuseofnotation`) | MIT | SVG 气泡/图层渲染思路 |
| BallonsTranslator / manga-image-translator | GPL-3.0 | 只学算法，不抄代码 |

---

## 17. 验收清单（P0）

- [x] `comic-lib` 桶可用（2026-11-23 已通过 Storage API 建好）。
- [x] `comic_books` 表可用（2026-11-23 已执行 `backend/sql/comic_tables.sql`）。
- [x] `POST /comic/ensure` 命中复用、缺口排队；同格不重复生成（fake DB 验证）。
- [x] mock provider 能生成完整 `pages` 与气泡落位。
- [x] 真实 provider（ARK Seedream 5.0 flash）成功生成单格与 2 页 demo，
  并完成 **8 页整本**（24 格 / 23 气泡 / 24 图零文字）。
- [x] 视觉文字质检在黑板/笔记本有字的图上命中，加强 prompt 重绘后无文字。
- [x] TTS 合成并上传成功；不同角色 voice_key 已固定。
- [x] 真实 8 页 / 3 格整本验收；手机 390px 宽度预览通过。
  书目 `4091ca58-440f-4d23-a691-1daa7f9d5c16`「小基的日常困惑」；
  24 张终图逐张视觉质检 0 张有可读文字；API library/books/status 均 200。
- [x] 知识卡 + 自测可交互（2 页与 8 页 HTML 预览）。
- [x] 前端 `npm run build` 通过；后端 `py_compile` 通过。
- [x] 角色着装锁：四格测试中三人服装跨格不变。
- [x] PDF 导出：阅读器按钮已接；headless harness 导出成功。
- [x] 文档五件套已更新。

---

## 18. 考纲漫画书（v0.2，2026-11-24）

### 18.1 为什么改

用户反馈：「知识点转旁白，别让漫画承载太多知识点；不要零散几个知识点做一本；
以学科计划为例，每一个考纲为一本漫画书；书里有序章、章、节，节才是最小单位；
背景不要纯色，每次生成一张底图，模糊后做背景；导出 PDF 时固定好背景。」

### 18.2 层级

```
考纲（一本书）
├── 序章（chapter_no=0，含 1 节，kind=prologue）
├── 第 1 章 = 考纲维度（词汇 / 语法 / 阅读 / …）
│   ├── 第 1 节 = 题库 sub_category（最小生成/阅读单位）
│   ├── 第 2 节 = …
│   └── …
├── 第 2 章 = …
└── …
```

- 书 `comic_series`：考纲 id/名称、书名、副标题、简介、故事目标、封面、目录。
- 章 `comic_chapters`：章号、维度、标题、梗概、视觉母题、**章级模糊底图**。
- 节 `comic_sections`：节号、标题、梗概、知识点、pages/script/知识卡；生成状态。
- 目录骨架本地生成（`syllabi.dimensions` + 题库 `sub_category`），LLM 只写
  书名/梗概/故事目标/视觉母题，**不能增删章/节/知识点**。

### 18.3 知识点 → 旁白

- 节脚本 prompt 硬规则：
  - 每页至少 1 条 `speaker=narrator, type=caption` 的旁白，用教材批注口吻讲知识点；
  - 角色对白只服务故事、情绪、冲突和行动，禁止念定义/公式/课本原句；
  - 知识点必须覆盖本节全部条目，不新增本节之外的知识点。
- 质检：在原有分镜质检上追加「每页必须有 narrator 旁白」；序章允许知识卡为空。
- 保留末尾知识卡（3 点 + 2 题），用于复习与自测。

### 18.4 生成节奏与成本

- 建书：生成目录 + 封面，自动排队序章（4 页，12 格）。
- 章节点开再生成：**节是最小单位**，每节 5 页 / 15 格；
  章的第一节生成时补一张章级底图（1 张），本章后续节共用。
- 一本 CET-4 约 6 章 / 24 节；全生成约 300+ 张图，所以必须按需生成。
- 2026-12-10 已完成生产验收：CET-4《四级冒险图鉴》7 章 25 节；
  序章 4 页 13 格、第 1 章第 1 节 5 页 15 格 43 气泡，
  封面 / 章底图 / TTS 均验证可用；系列进度 2/25，其余按需生成。

### 18.5 底图与 PDF

- 每章一张 16:9 底图（Seedream 生成，无人物/无文字），Pillow `GaussianBlur(26)`
  + 压暗后存 `comic-lib/{chapter_id}/backdrop_blur.webp`。
- 阅读器：`position: fixed` 的模糊底图层 + 暗色渐变，内容在上层；
  节详情返回 `chapter.backdrop_url`。
- PDF：导出时把同一张模糊底图按 cover 铺满每张 A4，再压 72% 暗色，
  最后叠加「透明背景」截取的节内容（PNG），保证每页背景固定、与阅读器一致。

### 18.6 前端

- `/comic-square`：考纲书架（一本考纲一张卡，显示章/节进度）。
- `/comic/book/:id`：书目页（封面、简介、序章、章节目录、每节生成/阅读按钮）。
- `/comic/section/:id`：节阅读器（复用原阅读器：气泡/TTS/知识卡/PDF，
  新增章级模糊背景与「返回书目」）。
- 旧 `/comic/:id` 与 `comic_books` 保留，作为单篇知识漫画兼容入口。

### 18.7 新增表 / API

- 表：`backend/sql/comic_series_tables.sql`
  （`comic_series` / `comic_chapters` / `comic_sections`）。
- API：
  - `POST /comic/series/ensure`、`GET /comic/series`、`GET /comic/series/{id}`
  - `POST /comic/series/{id}/view`
  - `GET /comic/sections/{id}`、`POST /comic/sections/{id}/ensure`
  - `POST /comic/sections/{id}/retry`、`POST /comic/sections/{id}/view`
- worker：`services/comic_series.py` 进程内串行队列；建书后序章自动排队，
  其余节在用户点击「生成本节」时排队。
