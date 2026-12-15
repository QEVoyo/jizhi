# App 分享与外链打开设计（v0.2）

> 日期：2026-12-11 · 状态：**已上线**
> 目标：把题目、漫画、视频等可分享内容发到微信 / QQ 等外部应用；
> 好友点开链接进入一个可交互的公开页面，页面提供「下载安装 App」入口。
>
> 已落地：`backend/sql/share_links.sql`（含 service_role 授权）、
> `backend/routers/share.py`、Web `/s/:token`（Vercel 已发布）、
> App `core/share_service.dart` 与五类分享入口；生产 API 338 → 346 条；
> APK 125.09MB 已上传，公开读取冒烟 200、临时数据已清理。
> 待完成：线上用真实账号从 App 分享一条内容做最终端到端验收。

## 一、结论与边界

- 可以做，且不需要一上来就接微信 / QQ SDK：
  第一版用系统分享面板（Android / iOS 自带），微信、QQ 会出现在面板里；
  分享的是一条**带随机 token 的公开链接**，不是原始内容地址。
- 外链页面是 Web 公开路由（免登录），按内容类型渲染：
  题目可作答并看解析、漫画可翻页、视频可播放；页面固定放「下载 App」。
- 第一版不做：
  - 微信内自定义分享卡片（需要认证公众号 + JS-SDK + 备案域名，放第二步）；
  - iOS 安装（App 尚未构建 / 上架），只提供 Android APK 与 Windows 安装包；
  - 未主动分享的内容公网可访问（不做内容广场）。
- 课堂笔记默认不进入分享范围：转写可能含课堂隐私，若以后要分享，
  只分享用户勾选的笔记摘要，不分享原始录音 / 转写全文。

## 二、现状

- App 没有引入 `share_plus`；题目、漫画、视频页面均无分享入口。
- Web 前端部署在 `https://www.jizhi-learn.com`，路由守卫已有
  `meta.requiresAuth=false` 的公开页机制，但当前 `/` 已改为登录页，
  没有公开的分享 / 下载页。
- 后端没有分享表与分享接口；下载路由只有桌面安装包
  （`/download/JIZHI-setup.exe`、`/download/JIZHI-app.zip`），
  没有 Android APK 的稳定地址。
- 漫画有两套可分享对象：
  - 考纲漫画节 `/comic/sections/{id}`（书 → 章 → 节）；
  - 单知识点漫画 `/comic/books/{id}`（随堂记录 P3「生成漫画」）。
- 题目在 `questions` 表；题集在 `question_sets`；视频在视频库。
  这些内容的主键都是 UUID，但**不能把 UUID 当分享凭证**——
  必须由用户主动生成带过期与撤销能力的分享 token。

## 三、数据模型

新增 `share_links`（Supabase SQL，幂等）：

| 字段 | 类型 | 说明 |
|---|---|---|
| id | uuid | 主键 |
| token | text unique | 32 字节随机，URL 安全；不少于 128 bit 熵 |
| type | text | `question` / `comic_book` / `comic_section` / `video` / `question_set` |
| target_id | uuid | 被分享对象 id |
| owner_id | uuid | 分享创建者 |
| title | text | 生成时的标题快照，便于管理页显示 |
| expires_at | timestamptz | 默认 30 天；可空表示永久（不建议默认） |
| revoked_at | timestamptz | 撤销时间；非空即失效 |
| view_count | int | 打开次数，只做统计 |
| created_at | timestamptz | 创建时间 |

- RLS：只有 `service_role` 读写；客户端不直连。
- 索引：`token` 唯一，`owner_id + created_at` 用于管理页。
- 内容本体不复制到分享表；公开接口按 `type + target_id` 读原表，
  读之前校验 token、过期、撤销与对象归属。

## 四、接口

```
POST /share/links?user_id=            # 登录；创建分享
  # {type, target_id, ttl_days?=30}
  # → {id, token, url, expires_at}

GET  /share/links?user_id=            # 我创建的分享（管理页）
DELETE /share/links/{id}?user_id=     # 撤销（owner 才能撤销）

GET  /share/{token}                   # 公开；不需要登录
  # → {type, title, content, expires_at, app:{download_url, scheme?}}
POST /share/{token}/view              # 可选：打开计数（限流）
```

公开返回按类型脱敏：

- `question`：题干 / 题型 / 选项 / 知识点 / 难度；答案与解析随内容返回，
  由前端「先作答再揭示」；不返回 `user_id`、`is_mistake`、`mastery_score`。
- `comic_book` / `comic_section`：标题、页数组（panels / bubbles /
  rows）、知识卡；不返回 `requester_id`、生成错误栈。
- `video`：标题、封面、时长、可播放地址；若视频地址不是公开 URL，
  由后端签发短时签名 URL，不暴露存储 key。
- `question_set`：题集名、题目数、前 N 道题；完整题集仍在 App 内练。

## 五、Web 公开页

- 路由：`/s/:token`（`meta.requiresAuth=false`）。
- 页面结构：
  1. 顶部：内容类型标签、标题、来源（基智）；
  2. 主体：按类型渲染；
  3. 底部固定 CTA：`下载 App`（Android APK / Windows 安装包）+
     `打开 App`（已安装时尝试自定义 scheme，第二步接）；
  4. 过期 / 撤销 / 不存在：统一显示「这个分享已失效」，不泄露原因。
- 题目页：作答后显示对错、解析与「去 App 练更多」。
- 漫画页：复用漫画阅读器的「页 → 行 → 分镜 → 气泡」版式，
  图片懒加载；点气泡朗读可放第二步（TTS 需要额外成本）。
- 视频页：HTML5 `<video>`；不支持时给封面 + 下载 App 提示。
- 分享页需要 `og:title` / `og:description` / `og:image`，
  方便微信 / QQ 抓取标题与缩略图；微信内自定义卡片仍需 JS-SDK。

## 六、App 分享入口

- 新增依赖：`share_plus`（Android / iOS / Windows 系统分享）。
- 统一 `ShareService.createAndShare(type, targetId)`：
  1. 调 `POST /share/links` 拿 URL；
  2. `Share.share(url, subject: title)`；
  3. 桌面端没有系统分享时，复制链接 + 弹窗显示二维码
     （`qr` 依赖已在，可复用）。
- 入口位置（第一批）：
  - 做题页判分结果卡：「分享这道题」；
  - 漫画书页 / 阅读器：「分享这本漫画 / 这一节」；
  - 视频播放页：「分享这个视频」；
  - 题集卡片：「分享题集」（第二批）。
- 分享成功后 `JzNotice.success('链接已复制/已打开分享')`；
  失败给可重试提示，不阻塞当前页面。

## 七、下载与安装

- 后端新增稳定地址：
  - `GET /download/JIZHI-android.apk`（始终指向 `static/downloads/` 下最新 APK）；
  - 保留现有 Windows `JIZHI-setup.exe` / `JIZHI-app.zip`。
- APK 由构建链产出后上传到服务器 `static/downloads/`；
  文件名可带版本，路由只暴露稳定名。
- 分享页按 UA 显示：
  - Android → APK 下载；
  - Windows → Windows 安装包；
  - iOS → 「iOS 版尚未上架」，可留邮箱 / 引导先用网页版。
- 微信内置浏览器限制：Android 微信通常会拦截 APK 下载。
  页面需要提示「右上角 → 在浏览器中打开」并提供复制链接按钮；
  不在微信里直接承诺安装成功。

## 八、安全与隐私

- 只有用户主动点分享才创建 token；默认 30 天，可随时撤销。
- token 随机、不可枚举；公开接口限流（IP + token）。
- 公开页不显示用户邮箱、账号、user_id；昵称 / 头像是否显示需单独确认。
- 分享内容为 AI 生成时，页面标注「AI 生成内容」；
  后续可加举报入口与内容下架流程。
- 课堂笔记 / 转写 / 录音默认不分享；如需要，单独设计摘要分享与脱敏。

## 九、分期

| 阶段 | 内容 | 状态 |
|---|---|---|
| S1 | `share_links` + 创建/公开读取 + 题目/题集/漫画/视频/笔记摘要公开页 + 系统分享 + APK 下载路由 | 已上线（2026-12-11） |
| S2 | 分享管理页（列表/撤销）、`打开 App` 深链、微信 OG 卡片 | 待做 |
| S3 | 二维码、分享数据看板、邀请奖励、微信 JS-SDK 自定义卡片 | 后续 |

## 十、验收

- Android 上从 App 分享题目 / 漫画 / 视频，系统面板能看到微信、QQ。
- 未登录浏览器打开 `/s/{token}`：题目可作答并看解析；漫画可翻页；
  视频可播放；页面有可用的下载按钮。
- 过期或撤销后返回统一失效页；公开响应中查不到 `user_id` / 邮箱。
- 微信内置浏览器打开时，能看到「在浏览器中打开」提示。
- `flutter analyze` 无新增；`flutter test` 全过；Web `npm run build` 通过；
  后端 `py_compile` 与分享接口测试通过。

## 十一、已确认与待确认

已确认（2026-12-11）：

1. 分享页路径用 `https://www.jizhi-learn.com/s/<token>`。
2. 第一批做题目 + 题集 + 漫画 + 视频 + 课堂笔记摘要。
3. 微信先走系统分享面板；自定义卡片放 S2。
4. 分享页不显示分享者昵称 / 头像。

待确认：

1. APK 放服务器 `static/downloads/`，还是对象存储 / CDN（S1 先按服务器目录实现）。
2. 执行 `share_links.sql` 与部署后端 / Web 的时间。
3. S2 是否做「分享管理页」（查看 / 撤销已创建的链接）。

## 十二、S1 落地清单（2026-12-11）

- 后端：
  - `backend/sql/share_links.sql`（含 `grant ... to service_role`；
    若表已建但没授权，重跑该文件即可补上）
  - `backend/routers/share.py`
  - `backend/routers/download.py`（Android APK 路由）
  - `backend/tests/test_share.py`（27/27）
- Web：
  - `frontend/src/views/SharePage.vue`
  - `frontend/src/components/ShareQuestion.vue`
  - `frontend/src/api/share.js`
  - `frontend/src/router/index.js`（`/s/:token`，免登录）
- App：
  - `lib/core/share_service.dart`
  - 入口：做题结果卡、漫画阅读器、视频详情、题集卡片、课堂笔记页
- 上线顺序：
  1. Supabase 执行 `share_links.sql`；
  2. 部署后端（`share.py`、`download.py`、`main.py` 注册）；
  3. 部署 Web（新增公开路由）；
  4. 上传 APK 到 `backend/static/downloads/JIZHI-android.apk`；
  5. 用真实账号生成一条分享链接，未登录浏览器打开验证。

## 十三、视觉口径（2026-12-11 改版）

- 公开页延续 App 深色主题：深空蓝底 `#0B1020`，靛蓝 / 青 / 紫径向光晕，
  细网格与暗角；不再用浅色纸面。
- 所有卡片用毛玻璃：`backdrop-filter: blur(24–28px) saturate(1.3–1.4)`，
  顶部高光 + 柔和投影，不使用深色描边。
- 品牌蓝 `#8AB4FF` / `#3B82F6`；主按钮渐变 + 柔光，次按钮玻璃。
- 题目选项、正确 / 错误反馈、漫画知识卡、笔记摘要、底部下载 CTA
  共用同一套玻璃与圆角（20–24px）。
- 弹性布局：容器 / 卡片宽度用 `min()` + `100%`，卡片 `min-width:0`；
  题目卡、漫画格、选项随容器拉伸；CTA 按钮 `flex: 1 1 150px`；
  520px 以下 CTA 纵向堆叠；文本 `overflow-wrap:anywhere`。
- 轻微回弹：页面入场与按钮 / 选项按压用弹性曲线，不做夸张弹簧。
- Windows 分享弹窗用 App 的 `GlassCard`，提供「复制链接」「打开浏览器」。
