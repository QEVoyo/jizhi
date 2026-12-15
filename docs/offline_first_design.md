# 全局离线优先与加载优化设计（2026-12-14）

> 适用端：Flutter App（桌面 / 手机）。网页端暂不在此范围。
> 核心口径：**能立刻给旧数据，就不要让用户等；能后台补传的写，就不要拦着用户。**

## 一、优先级

按「用户多久碰一次 + 没网时有多痛 + 实现风险」排序：

| 级别 | 模块 | 读（缓存优先） | 写（离线队列） | 状态 |
|---|---|---|---|---|
| **P0** | 小基首页（历史 / 配置 / 今日） | 历史先上屏再刷新；配置 / 今日 / 徽标全局 GET 缓存 | 小基设置（PUT 配置） | 已落地 |
| **P0** | 随堂记录列表 | 已有缓存 + 内存层即时命中 | 暂不排队（版本冲突风险） | 已落地 |
| **P0** | 课程资料 / 项目协作列表 | 已有缓存 + 内存层即时命中 | 暂不排队 | 已落地 |
| **P0** | 学情报告 / 评估表 | `cachedGet` 先上屏再刷新 | — | 已落地 |
| **P0** | 消息中心 | registry / badges / 列表先上屏再刷新 | — | 已落地 |
| **P0** | 个人中心 / 首页侧栏 | `cachedGet` 先上屏再刷新 | 昵称 / 简介 / 学习信息 / 外观 / 通知设置 | 已落地 |
| **P1** | 学习计划 / 错题本 / 词库 / 资源库 / 社区列表 / 视频列表 | 计划 / 词库 / 资源库掌握度 / 社区各 Tab 已接 `cachedGet` 先上屏；其它列表由全局 GET 缓存兜底 | 社区点赞 / 收藏已入队（按 post 合并）；其它写待接 | 已接大部分 |
| **P2** | 漫画 / 管理后台 / 下载地址 | 管理后台与下载不进通用缓存 | — | 按要求排除 |
| **P3** | 需要即时结果的操作（AI 对话、判分、生成） | 不进队列；离线明确提示、保留输入 | — | 已做对话拦截 |

判断规则：
- **能显示旧数据比转圈好** → 读走缓存优先；
- **写操作幂等、低风险、晚一点生效没关系** → 进队列；
- **需要立刻拿到服务端结果** → 不进队列，页面给明确提示；
- **管理 / 下载 / 健康检查** → 永远实时，不缓存。

## 二、架构

```
页面
 ├─ ① cachedGet / 仓库 cachedXxx（先上屏）
 ├─ ② repo.xxx() → ApiClient
 │       ├─ GET 写穿 LocalCache（按用户隔离）
 │       ├─ 已知离线：内存 → 磁盘 → 直接返回（不触网）
 │       ├─ 在线失败且是网络错误：回退缓存 + markOffline
 │       └─ 同 URL 并发 in-flight 去重
 ├─ ③ offlineWrite(...) 幂等写
 │       ├─ 离线 / 网络失败 → OfflineQueue
 │       └─ 在线 → 直接请求
 └─ ④ OfflineStatus.reconnected 监听 → 自动刷新当前页

OfflineSync
 ├─ ApiClient 网络钩子 → LocalCache.markOnline / markOffline
 ├─ 离线：每 3s 探 /health，恢复后 markOnline + 补传队列
 ├─ 启动即探测一次 /health（离线时尽快置位）
 └─ App 回到前台：在线补传 / 离线继续探测
```

### 1. LocalCache v2（`core/local_cache.dart`）

- **内存 + 磁盘双层**：写入先同步更新内存，再异步落盘；同一会话内 `read` / `peek`
  立即返回；重启后从磁盘回填（带回文件修改时间）。
- `peek(userId, key)` 同步读内存；`updatedAt` 查最近写入时间。
- 原有约束保留：按用户分目录、单条 ≤4MB、最多 240 个文件按 mtime 淘汰。
- 测试环境无 path_provider 时仍保留内存层，便于单测。
- 状态变化回调：`onWentOnline` / `onWentOffline`，只在实际切换时触发。

### 2. ApiClient 全局 GET 缓存（`core/api_client.dart`）

- `userIdProvider` 由 Session 注入；缓存键 = 用户 + 路径 + 排序后的 query
  （双 32 位哈希做文件名）。
- 成功 GET 写穿缓存；**已知离线**时：内存命中直接返回，否则读磁盘，不触网；
  在线请求遇到网络类失败（`statusCode == null`）回退缓存并标记离线。
- 同用户同 URL 并发请求复用同一个 Future（in-flight 去重），避免首页 / 预热
  重复打同一接口。
- 不缓存：`/health`、`/openapi.json`、`/admin/*`、`/download/*`。
- 业务 4xx / 5xx 不回退缓存（不拿旧数据糊弄用户）；4xx/5xx 也说明服务器可达，
  标记在线。
- `cachedGet(path, query)` 只读缓存不触网，供页面两段式加载。

### 3. OfflineStatus / OfflineSync / OfflineQueue（`core/offline.dart`）

- `OfflineStatus`：`offline`、`syncing`、`pending`、`lastSyncedAt`、
  `reconnected`（每次离线→在线 +1，页面可监听自动刷新）。
- `OfflineQueue`：
  - 按用户存在 LocalCache 的 `offline.queue`；
  - 同 `dedupeKey` 合并（Map 数据合并，保留最先排队位置）；
  - 顺序补传；网络失败 / 5xx / 408 / 429 保留并停止本轮；
    其它 4xx 业务拒绝丢弃当前条继续，避免一条坏数据卡死队列；
  - 补传成功写 `lastSyncedAt`。
- `OfflineSync`：
  - 接管 ApiClient 网络钩子；离线后每 3s 探测 `/health`；
  - 恢复后 `markOnline` → 触发 `reconnected` + 补传队列；
  - App 生命周期 `resumed` 时：离线探测 / 在线补传。
- `offlineWrite(...)`：幂等写的统一入口（POST / PATCH / PUT / DELETE）。

### 4. 预热（OfflineWarmup）

登录后约 450ms 后台按优先级预热，写入全局 GET 缓存（失败静默）：

1. 小基历史、今日、消息徽标、随堂记录、学情总览、个人中心卡
2. 课程资料、项目、小基配置、外观、消息 registry / 列表

## 三、已接入的写队列

| 操作 | 方法 / 路径 | 合并键 |
|---|---|---|
| 小基设置 | PUT `/xiaoji/config/{uid}` | `PUT /xiaoji/config/{uid}` |
| 昵称 | PUT `/auth/update-nickname` | 每用户 |
| 简介 | PUT `/auth/update-bio` | 每用户 |
| 学习信息 | PUT `/auth/update-learning-info` | 每用户 |
| 四轴外观 | PUT `/auth/theme` | 每用户 |
| 通知设置 | PUT `/community/notification-settings` | 每用户 |
| 社区点赞 | POST / DELETE `/community/post/{id}/like` | 每帖 |
| 社区收藏 | POST / DELETE `/community/post/{id}/collect` | 每帖 |

点赞 / 收藏由页面先做乐观更新；网络类失败才入队，不再回滚。
不改密码、不排头像上传、不排随堂记录 PATCH（涉及版本冲突）。

## 四、加载体验

- **先上屏再刷新**：P0 页面先读 `cachedGet` / 仓库缓存，再静默请求最新。
- **刷新不清空**：有旧数据时不显示整页转圈，失败也只保留旧数据；
  随堂记录 / 课程资料 / 项目 / 学情 / 消息 / 个人中心都按此口径。
- **自动恢复**：监听 `OfflineStatus.reconnected` 自动 `_load()`。
- **状态可见**：`JzPage` 顶部胶囊显示「离线模式 · 显示上次数据 · 待同步 N 条」
  /「正在同步…」/「待同步 N 条」。
- **对话拦截**：已知离线时发送消息给出「当前离线，网络恢复后再发送」，
  不清空输入框、不产生空气泡。
- **请求去重**：同 URL 并发只发一次请求。

## 五、验证

- `test/offline_core_test.dart` **6/6**：
  - LocalCache 内存写读 / peek / 删除；
  - ApiClient GET 写穿、断网回退、按用户隔离；
  - 同 GET 并发 in-flight 去重；
  - 队列顺序补传、同 key 合并、网络失败保留、4xx 丢弃；
  - `offlineWrite` 离线进队列 / 在线直发。
- 全量 `flutter test` **245 项全过**（237 → 245，含注册同意）；
  `flutter analyze` 仅 2 条既有 info。
- 启动日志核对：`/health`、小基历史、今日、徽标、随堂记录、学情总览、
  个人中心卡均按预热顺序命中。

## 六、未做 / 后续

- P1 剩余：视频列表 / 详情、资源库各子 Tab、错题本逐页 cached-first；
- 离线写：社区已读、随堂记录纠错（需冲突策略）、其它乐观写；
- 随堂记录离线录音与补传（F06，需本地队列 + 分片，属于 P5）；
- 小基对话离线草稿队列（离线时目前保留输入并提示）；
- 缓存命中率 / 队列积压 / 预热耗时的埋点；
- 网页端复用同一套缓存策略。
