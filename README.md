# 基智 · 多智能体学习平台

> 项目负责人 / 独立开发：欧阳嘉誉（GitHub：[@QEVoyo](https://github.com/QEVoyo)）
> 在线体验：<https://www.jizhi-learn.com>

基智是一套多智能体学习平台与全栈 AI 应用：以「三飞轮咬合」串起数据与 AI、游戏化留存与智能体编排，覆盖随堂记录、知识资源库、学科计划、AI 出题 / 批改、小基 AI 伴侣、视频库、评估中心、学程 / 社区、消息中心与管理后台等模块。

## 技术栈

| 层 | 技术 |
|---|---|
| Web 前端 | Vue 3 + Vite + Pinia + Element Plus + ECharts |
| 移动 / 桌面客户端 | Flutter（Android / Windows，独立工程维护） |
| 后端 | FastAPI + httpx + asyncio |
| 数据 | Supabase（PostgreSQL + PostgREST + RLS）、Redis |
| AI | DeepSeek / 通义千问 / 讯飞语音 · 多智能体 DAG · RAG · 结构化输出 |
| 部署 | 阿里云服务器 + Nginx + Vercel |

## 目录结构

```text
project1/
├── backend/                 # FastAPI 后端
│   ├── routers/             # 接口路由（含 community 子包）
│   ├── services/            # 业务服务（编排、出题、漫画、课堂、分享等）
│   ├── agents/              # 智能体客户端与 runtime（DAG / 工作流 / 事件 / 轨迹）
│   ├── utils/               # 中间件、限流、安全、日志等通用工具
│   ├── sql/                 # 数据库建表 / 迁移 SQL（按日期与功能归档）
│   ├── data/                # 本地题库与考纲数据（JSON）
│   ├── scripts/             # 数据导入与运维脚本
│   ├── tests/               # 后端回归测试（独立脚本，可直接 python 运行）
│   └── static/downloads/    # 安装包下载目录（不进仓库，由服务器托管）
├── frontend/                # Vue 3 网页端
│   ├── src/                 # views / components / api / stores / utils 等
│   ├── public/              # 图标、贴纸、背景与演示资源
│   └── scripts/             # 构建前脚本（图标同步等）
├── docs/                    # 项目文档（文档地图见 docs/README.md）
│   ├── SYSTEM_MANUAL.md     # 系统说明书
│   ├── PROJECT_LOG.md       # 总日志
│   ├── logs/                # 每日流水
│   ├── *_design.md          # 专题设计文档
│   ├── report/              # 技术报告构建链
│   ├── whitepaper/          # 白皮书构建链
│   └── competition_process/ # 流程设计构建链
├── requirements.txt         # 根依赖
└── *.sql                    # 早期数据库迁移脚本
```

## 仓库文件分类规则

本仓库**只保存源码、文档和构建所需资源**；以下内容由 `.gitignore` 排除，不会上传到 GitHub：

| 分类 | 内容 | 处理 |
|---|---|---|
| 源代码 / 文档 | `backend/`、`frontend/src`、`frontend/public`、`docs/`、SQL、测试 | 上传 |
| 依赖清单与模板 | `requirements.txt`、`package.json`、`package-lock.json`、`.env.example`、`vercel.json` | 上传 |
| **关键文件（敏感）** | `.env`、`.env.local`、`backend/.env`、`frontend/.env*`、证书 / 密钥（`*.pem`、`*.key`、`*.keystore` 等）、`.vercel/`、`.claude/` | **不上传** |
| **生产运行产物** | `backend/static/downloads/`（APK / 安装包）、`backend/tmp_ai/`、`frontend/tmp_ai/`、上传临时目录、运行日志、`*.bak*` 备份 | **不上传** |
| 构建产物与缓存 | `frontend/dist/`、`node_modules/`、`__pycache__/`、`*.pyc`、`.venv/`、`.pytest_cache/` | **不上传** |
| 本地工具链 | `backend/utils/jdk/`、`backend/utils/mingw/` | **不上传** |
| 临时脚本 / 输出 | `frontend/_sweep*.py`、`backend/shoot.py`、`frontend/gen_plan_*.json` 等 | **不上传** |

### 本地启动

```bash
# 1. 后端配置：复制模板并填入自己的密钥
cp .env.example backend/.env

# 2. 后端
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload --port 8000

# 3. 网页端
cd frontend
npm ci
npm run dev
```

## 文档

完整文档地图、分层与更新规程见 [`docs/README.md`](docs/README.md)。
