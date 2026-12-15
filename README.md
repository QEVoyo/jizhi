# 基智 · 多智能体学习平台（前端页面框架）

基智是一套多智能体学习平台与全栈 AI 应用，覆盖随堂记录、知识资源库、学科计划、AI 出题 / 批改、小基 AI 伴侣、视频库、评估中心、学程 / 社区、消息中心与管理后台等模块。

> 本仓库仅公开 **前端页面框架**：Vue 3 + Vite 的页面、路由、组件与交互骨架，以及页面渲染所需的图标与静态资源。
> 后端核心实现、AI 编排与提示词、数据库脚本、题库数据及内部文档均不在本仓库中。

- 在线体验：<https://www.jizhi-learn.com>
- 前端技术栈：Vue 3 · Vite · Vue Router · Pinia · Element Plus · ECharts
- 作者：欧阳嘉誉（GitHub：[@QEVoyo](https://github.com/QEVoyo)）

## 目录结构

```text
.
├── README.md
├── .gitignore
└── frontend/
    ├── index.html
    ├── package.json / package-lock.json
    ├── vite.config.js / vercel.json
    ├── public/              # 图标、贴纸、背景与图片资源
    ├── scripts/             # 构建前脚本（图标同步）
    └── src/
        ├── views/           # 页面（含 admin 管理后台）
        ├── components/      # 通用组件与业务组件
        ├── api/             # 接口封装（服务地址由环境变量配置）
        ├── stores/          # 状态管理
        ├── router/          # 路由表
        ├── composables/     # 组合式函数
        ├── desktop/         # 桌面端窗口与右键菜单
        ├── shortcuts/       # 快捷键
        ├── styles/          # 全局样式与主题
        ├── utils/           # 通用工具
        └── xiaoji/          # 小基页面框架与状态
```

## 页面与模块

- 首页 / 小基主界面（对话、思路卡、拍题与语音入口）
- 随堂记录（课堂会话、笔记与历史版本）
- 资源库 / 掌握度 / 学科计划 / 出题与批改 / 评估中心
- 视频库 / 考纲漫画 / 错题本 / 词库
- 学程 / 社区（动态、好友、排行榜）/ 消息中心
- 登录 / 注册 / 扫码登录 / 设置 / 外观主题 / 分享页
- 管理后台（用户、题库、视频、公告、日志、安全等）

## 本地预览（仅前端）

```bash
cd frontend
npm ci
npm run dev
```

后端接口未随仓库提供；可通过环境变量 `VITE_BACKEND_URL` 指向自己的服务。仅查看页面框架时，前端可独立运行并浏览各路由页面。
