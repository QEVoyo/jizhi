import asyncio
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, chat, tools, questions, career, library
import sys
from routers import community
from routers import qa
from pathlib import Path
from routers import feedback
from routers import profile_card
from routers import evaluation
from routers import learning_plan
from routers import video
from routers import video_social
from routers import xiaoji
from routers import materials
from routers import projects
from routers import subject_plan
from routers import exam_papers
from routers import admin
from routers import admin_video
from routers import admin_security
from routers import admin_content_review
from routers import agent_center
from routers import vocab
from routers import download
from routers import message_center
from routers import daily_learn
from routers import agents
from routers import upload_questions
from routers import patrol
from routers import comic
from routers import classroom
from routers import share
from agents.tuning import start_background_tuning
from services.video_gen import start_video_worker
from services.comic_gen import start_comic_worker, startup_check as comic_startup_check
from services.comic_series import start_series_worker, startup_check as comic_series_startup_check
from services.daily_scheduler import start_daily_scheduler
from services.patrol_scheduler import start_patrol_scheduler
from services.decision_review import start_decision_review_scheduler
from utils.security_middleware import SecurityMiddleware, startup_checks
from utils import security_log
sys.path.insert(0, str(Path(__file__).resolve().parent))


@asynccontextmanager
async def lifespan(app):
    # 起服务前先自检（JWT_SECRET 是否还是默认值 / 限流器前提是否成立）。
    # 只告警不拦截 —— 每条都是"现在能跑但前提已变"，直接拒绝启动会把误判变成宕机。
    startup_checks()
    # 磨合规则引擎：每日对近 14 天活跃用户自动评估（参数自动托管）
    tuning_task = start_background_tuning()
    # 视频库生成 worker：知识点级模板视频后台排产（2026-09-04）
    video_task = start_video_worker()
    # 漫画库生成 worker：知识点级竖屏漫画后台排产（2026-11-23）
    comic_task = start_comic_worker()
    # 考纲漫画书 worker：书/章/节，按需排产（2026-11-24）
    comic_series_task = start_series_worker()
    # 表/桶没建好时日志里给出 SQL 文件路径（一次性自检，不阻塞启动）
    asyncio.create_task(comic_startup_check())
    asyncio.create_task(comic_series_startup_check())
    # 每日推荐 / 每日总结：每 10 分钟醒来一次，把到点且今天还没生成的用户挑出来
    #（2026-10-08）。发不发由用户自己的开关 + 时间决定，见 services/daily_scheduler.py
    daily_task = start_daily_scheduler()
    # 主动巡检 Self-Loop（2026-10-30）：每 10 分钟跑一轮信号 → 打分 → 投递
    patrol_task = start_patrol_scheduler()
    # 调参决策 7 天复盘（2026-11-12）：到点对比指标，变差自动回滚
    review_task = start_decision_review_scheduler()
    # 孤儿 run 扫描（2026-12-02）：进程重启/崩溃后，把心跳超时的 running 任务
    # 标成 failed 并写 recovery/marked，避免任务中心永久卡在「运行中」。
    from agents.runtime.recovery import start_orphan_scan
    orphan_task = asyncio.create_task(start_orphan_scan())
    yield
    tuning_task.cancel()
    video_task.cancel()
    comic_task.cancel()
    comic_series_task.cancel()
    daily_task.cancel()
    patrol_task.cancel()
    review_task.cancel()
    orphan_task.cancel()
    # 先把队列里没写完的安全事件刷下去，再退出。
    # 不刷的话进程一停，最后几条（往往正是出事时那几条）就没了。
    await security_log.shutdown()


app = FastAPI(title="基智学习助手 API", version="1.0.0", lifespan=lifespan)

# ⚠️ 安全中间件必须注册在 CORS **之前** —— 顺序是个坑，别调换。
#    Starlette 的 add_middleware 是往列表头部插，而列表里**第一个是最外层**。
#    所以这里的写法得到的外层顺序是：CORS → Security → 路由。
#    反过来写的话，Security 会在 CORS 外面，它直接 send 出去的 429
#    **不带任何 CORS 头** —— 浏览器不会显示"请求过于频繁"，
#    只会报一个语焉不详的 CORS 错误，排查时完全看不出是限流。
app.add_middleware(SecurityMiddleware)

# ====== CORS 配置 - 允许所有前端域名 ======
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://jizhi-learn.com",
        "https://www.jizhi-learn.com",
        "https://frontend-ebon-gamma-45.vercel.app",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:5174",  # 加上 5174 以防你用了其他端口
        "http://localhost:8000",
        # 本地联调：手机/另一台电脑通过局域网 IP 访问 Vite 时，Origin 不是 localhost。
        # 当前调试机 IP（会随网络变化，下面还有一条私网正则兜底）。
        "http://10.231.178.79:5173",
        "http://10.231.178.79:5174",
        "http://10.231.178.79:5175",
        "http://172.20.89.175:5173",
        "http://172.20.89.175:5174",
        "http://172.20.89.175:5175",
        # 桌面版（Tauri）的本地页面源。桌宠窗口加载的是壳内的本地 html，
        # 它要直接调后端 API 就必须在这里放行 —— 否则被浏览器 CORS 拦掉。
        # Windows/Linux 是 http://tauri.localhost，macOS 是 tauri://localhost。
        "http://tauri.localhost",
        "tauri://localhost",
    ],
    # 本地联调兜底：任何私网 IP + 任意端口都放行（localhost/127/10.x/192.168.x/172.16–31.x）。
    # 生产环境可以设置 ALLOW_LAN_CORS=0 关掉；API 本身仍要求 JWT。
    allow_origin_regex=(
        r"http://(?:localhost|127\.0\.0\.1|10\.\d{1,3}\.\d{1,3}\.\d{1,3}|"
        r"192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])\.\d{1,3}\.\d{1,3}):\d+"
        if os.getenv("ALLOW_LAN_CORS", "1") != "0" else None
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(tools.router)
app.include_router(questions.router)
app.include_router(career.router)
app.include_router(video.router)
app.include_router(comic.router)
app.include_router(video_social.router)
app.include_router(community.router)
app.include_router(profile_card.router)
app.include_router(feedback.router)
app.include_router(qa.router)
app.include_router(evaluation.router)
app.include_router(learning_plan.router)
app.include_router(xiaoji.router)
app.include_router(subject_plan.router)
app.include_router(exam_papers.router)
app.include_router(admin.router)
app.include_router(admin_video.router)
app.include_router(admin_security.router)
app.include_router(admin_content_review.router)
app.include_router(agent_center.router, prefix="/agent-center")
app.include_router(vocab.router)
app.include_router(download.router)
# 消息中心（2026-10-07）：前缀就是 /messages，唯一的一套读接口
app.include_router(message_center.router)
app.include_router(daily_learn.router)
# 多智能体编排（2026-10-30）：run / 轨迹 / SSE / 工作流 / 团队定义
app.include_router(agents.router, prefix="/agents")
# 主动巡检 Self-Loop（2026-10-30）：inbox / act / dismiss / snooze / metrics
app.include_router(patrol.router, prefix="/patrol")
# 上传文件生成题目（2026-10-30）：解析 → 画像 → 可出题点 → 用户确认
app.include_router(upload_questions.router, prefix="/xiaoji")
app.include_router(classroom.router)
app.include_router(materials.router)
app.include_router(projects.router)
# 分享链接（2026-12-11）：公开页只凭 token 读，内容由后端脱敏
app.include_router(share.router)
# 学习资料（2026-12-09）：只做文本 → AI 标题/归类，不落库
app.include_router(library.router)

@app.get("/")
def root():
    return {"message": "基智学习助手后端已启动"}

@app.get("/health")
def health():
    return {"status": "ok"}
