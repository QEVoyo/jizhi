<template>
  <div class="os-page">
    <!-- 顶栏 -->
    <header class="os-topbar">
      <button class="os-back" @click="$router.push('/home')">
        <i class="fas fa-arrow-left"></i>
        <span>返回</span>
      </button>
      <h1 class="os-title">📖 开源文档</h1>
      <div class="os-spacer"></div>
    </header>

    <div class="os-body">
      <p class="os-subtitle">本项目基于以下开源技术栈构建，感谢所有开源贡献者</p>

      <div class="os-grid">
        <!-- 前端 -->
        <div class="os-card">
          <div class="os-card-header frontend">
            <i class="fas fa-layer-group"></i>
            <h3>前端技术栈</h3>
          </div>
          <div class="os-card-body">
            <a href="https://vuejs.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Vue 3</span>
              <span class="os-dep-desc">渐进式 JavaScript 框架</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://router.vuejs.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Vue Router</span>
              <span class="os-dep-desc">Vue 官方路由</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pinia.vuejs.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Pinia</span>
              <span class="os-dep-desc">Vue 状态管理</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://element-plus.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Element Plus</span>
              <span class="os-dep-desc">Vue 3 UI 组件库</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://fontawesome.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Font Awesome</span>
              <span class="os-dep-desc">图标库</span>
              <span class="os-dep-license">Free / MIT</span>
            </a>
            <a href="https://vitejs.dev/" target="_blank" class="os-dep">
              <span class="os-dep-name">Vite</span>
              <span class="os-dep-desc">前端构建工具</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://axios-http.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Axios</span>
              <span class="os-dep-desc">HTTP 客户端</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://echarts.apache.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">ECharts</span>
              <span class="os-dep-desc">学情图表与数据可视化</span>
              <span class="os-dep-license">Apache 2.0</span>
            </a>
            <a href="https://github.com/parallax/jsPDF" target="_blank" class="os-dep">
              <span class="os-dep-name">jsPDF</span>
              <span class="os-dep-desc">报告 PDF 导出</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://html2canvas.hertzen.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">html2canvas</span>
              <span class="os-dep-desc">页面截图导出</span>
              <span class="os-dep-license">MIT</span>
            </a>
          </div>
        </div>

        <!-- Flutter App -->
        <div class="os-card">
          <div class="os-card-header frontend">
            <i class="fas fa-mobile-screen"></i>
            <h3>Flutter App</h3>
          </div>
          <div class="os-card-body">
            <a href="https://flutter.dev/" target="_blank" class="os-dep">
              <span class="os-dep-name">Flutter / Dart</span>
              <span class="os-dep-desc">桌面 + 手机跨端 UI</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://pub.dev/packages/go_router" target="_blank" class="os-dep">
              <span class="os-dep-name">GoRouter</span>
              <span class="os-dep-desc">声明式路由与深链</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pub.dev/packages/provider" target="_blank" class="os-dep">
              <span class="os-dep-name">Provider</span>
              <span class="os-dep-desc">状态管理</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pub.dev/packages/dio" target="_blank" class="os-dep">
              <span class="os-dep-name">Dio</span>
              <span class="os-dep-desc">HTTP 与全局缓存/离线层</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pub.dev/packages/media_kit" target="_blank" class="os-dep">
              <span class="os-dep-name">media_kit</span>
              <span class="os-dep-desc">视频播放 / 抽帧</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pub.dev/packages/record" target="_blank" class="os-dep">
              <span class="os-dep-name">record</span>
              <span class="os-dep-desc">麦克风采集 / 课堂录音</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://pub.dev/packages/share_plus" target="_blank" class="os-dep">
              <span class="os-dep-name">share_plus</span>
              <span class="os-dep-desc">系统分享面板</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://pub.dev/packages/mobile_scanner" target="_blank" class="os-dep">
              <span class="os-dep-name">mobile_scanner</span>
              <span class="os-dep-desc">扫码登录</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://pub.dev/packages/sqflite" target="_blank" class="os-dep">
              <span class="os-dep-name">sqflite</span>
              <span class="os-dep-desc">本地学习资料库</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://pub.dev/packages/file_selector" target="_blank" class="os-dep">
              <span class="os-dep-name">file_selector</span>
              <span class="os-dep-desc">文件选择</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://pub.dev/packages/window_manager" target="_blank" class="os-dep">
              <span class="os-dep-name">window_manager</span>
              <span class="os-dep-desc">桌面窗口控制</span>
              <span class="os-dep-license">MIT</span>
            </a>
          </div>
        </div>

        <!-- 后端 -->
        <div class="os-card">
          <div class="os-card-header backend">
            <i class="fas fa-server"></i>
            <h3>后端技术栈</h3>
          </div>
          <div class="os-card-body">
            <a href="https://fastapi.tiangolo.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">FastAPI</span>
              <span class="os-dep-desc">高性能 Python Web 框架</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://www.python.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Python</span>
              <span class="os-dep-desc">编程语言</span>
              <span class="os-dep-license">PSF</span>
            </a>
            <a href="https://github.com/openai/openai-python" target="_blank" class="os-dep">
              <span class="os-dep-name">OpenAI SDK</span>
              <span class="os-dep-desc">LLM API 调用</span>
              <span class="os-dep-license">Apache 2.0</span>
            </a>
            <a href="https://supabase.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Supabase</span>
              <span class="os-dep-desc">开源 BaaS 平台</span>
              <span class="os-dep-license">Apache 2.0</span>
            </a>
            <a href="https://www.uvicorn.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Uvicorn</span>
              <span class="os-dep-desc">ASGI 服务器</span>
              <span class="os-dep-license">BSD</span>
            </a>
            <a href="https://python-dotenv.readthedocs.io/" target="_blank" class="os-dep">
              <span class="os-dep-name">python-dotenv</span>
              <span class="os-dep-desc">环境变量管理</span>
              <span class="os-dep-license">BSD</span>
            </a>
            <a href="https://docs.pydantic.dev/" target="_blank" class="os-dep">
              <span class="os-dep-name">Pydantic</span>
              <span class="os-dep-desc">请求/响应模型校验</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://www.python-httpx.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">httpx</span>
              <span class="os-dep-desc">异步 HTTP 客户端</span>
              <span class="os-dep-license">BSD</span>
            </a>
            <a href="https://github.com/redis/redis" target="_blank" class="os-dep">
              <span class="os-dep-name">Redis / arq</span>
              <span class="os-dep-desc">异步任务队列（视频/漫画）</span>
              <span class="os-dep-license">RSALv2 / SSPL · MIT</span>
            </a>
            <a href="https://github.com/pymupdf/PyMuPDF" target="_blank" class="os-dep">
              <span class="os-dep-name">PyMuPDF</span>
              <span class="os-dep-desc">PDF 文本/渲染</span>
              <span class="os-dep-license">AGPL-3.0 / 商用</span>
            </a>
            <a href="https://github.com/py-pdf/pypdf" target="_blank" class="os-dep">
              <span class="os-dep-name">pypdf</span>
              <span class="os-dep-desc">PDF 文本层兜底</span>
              <span class="os-dep-license">BSD-3-Clause</span>
            </a>
            <a href="https://github.com/python-openxml/python-docx" target="_blank" class="os-dep">
              <span class="os-dep-name">python-docx</span>
              <span class="os-dep-desc">Word 解析</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://github.com/scanny/python-pptx" target="_blank" class="os-dep">
              <span class="os-dep-name">python-pptx</span>
              <span class="os-dep-desc">PPT 解析</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://openpyxl.readthedocs.io/" target="_blank" class="os-dep">
              <span class="os-dep-name">openpyxl</span>
              <span class="os-dep-desc">Excel 解析</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://github.com/jpadilla/pyjwt" target="_blank" class="os-dep">
              <span class="os-dep-name">PyJWT</span>
              <span class="os-dep-desc">JWT 鉴权</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://github.com/lincolnloop/python-qrcode" target="_blank" class="os-dep">
              <span class="os-dep-name">qrcode</span>
              <span class="os-dep-desc">扫码登录二维码</span>
              <span class="os-dep-license">BSD</span>
            </a>
            <a href="https://github.com/websocket-client/websocket-client" target="_blank" class="os-dep">
              <span class="os-dep-name">websocket-client</span>
              <span class="os-dep-desc">讯飞 ASR WebSocket</span>
              <span class="os-dep-license">Apache 2.0</span>
            </a>
          </div>
        </div>

        <!-- AI -->
        <div class="os-card">
          <div class="os-card-header ai">
            <i class="fas fa-brain"></i>
            <h3>AI / 大模型</h3>
          </div>
          <div class="os-card-body">
            <a href="https://www.deepseek.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">DeepSeek</span>
              <span class="os-dep-desc">大语言模型 API</span>
              <span class="os-dep-license">商用</span>
            </a>
            <a href="https://www.xfyun.cn/" target="_blank" class="os-dep">
              <span class="os-dep-name">讯飞星火</span>
              <span class="os-dep-desc">语音识别 API</span>
              <span class="os-dep-license">商用</span>
            </a>
            <a href="https://www.aliyun.com/product/bailian" target="_blank" class="os-dep">
              <span class="os-dep-name">阿里云百炼（千问）</span>
              <span class="os-dep-desc">小基推理 / 识图 / TTS / 通话 / 漫画图像</span>
              <span class="os-dep-license">商用</span>
            </a>
            <a href="https://www.volcengine.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">火山引擎</span>
              <span class="os-dep-desc">语音合成 / Seedream 漫画插图</span>
              <span class="os-dep-license">商用</span>
            </a>
          </div>
        </div>

        <!-- 工具链 & 部署 -->
        <div class="os-card">
          <div class="os-card-header tools">
            <i class="fas fa-rocket"></i>
            <h3>工具链 & 部署</h3>
          </div>
          <div class="os-card-body">
            <a href="https://git-scm.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Git</span>
              <span class="os-dep-desc">版本控制</span>
              <span class="os-dep-license">GPL v2</span>
            </a>
            <a href="https://github.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">GitHub</span>
              <span class="os-dep-desc">代码托管 & CI/CD 部署</span>
              <span class="os-dep-license">SaaS</span>
            </a>
            <a href="https://www.nginx.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Nginx</span>
              <span class="os-dep-desc">Web 服务器 / 反向代理</span>
              <span class="os-dep-license">BSD</span>
            </a>
            <a href="https://www.postgresql.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">PostgreSQL</span>
              <span class="os-dep-desc">关系型数据库（Supabase 底层）</span>
              <span class="os-dep-license">PostgreSQL</span>
            </a>
            <a href="https://www.docker.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Docker</span>
              <span class="os-dep-desc">容器化部署</span>
              <span class="os-dep-license">Apache 2.0</span>
            </a>
            <a href="https://godotengine.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Godot Engine</span>
              <span class="os-dep-desc">《龙之城堡》游戏原型</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://nodejs.org/" target="_blank" class="os-dep">
              <span class="os-dep-name">Node.js</span>
              <span class="os-dep-desc">前端构建与文档链</span>
              <span class="os-dep-license">MIT</span>
            </a>
            <a href="https://vercel.com/" target="_blank" class="os-dep">
              <span class="os-dep-name">Vercel</span>
              <span class="os-dep-desc">网页托管与发布</span>
              <span class="os-dep-license">SaaS</span>
            </a>
          </div>
        </div>
      </div>

      <!-- 项目信息 -->
      <div class="os-footer-card">
        <h3>关于本项目</h3>
        <p>基智（Jizhi）是一个面向大学生的一站式学习平台，集学科计划、题库训练、AI 诊断、课堂记录、学习资料与社区交流于一体。网页端 Vue 3，App 端 Flutter（桌面 + 手机），后端 FastAPI + Supabase（PostgreSQL），并采用全局离线优先架构（内存 + 磁盘缓存、离线写队列、恢复自动刷新）。项目源码和文档将逐步开放。</p>
        <div class="os-meta">
          <span class="os-ver">v{{ appVersion }} · Beta</span>
          <span class="os-divider">|</span>
          <span>Built with ❤️ by Jizhi Team</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import pkg from '../../package.json'

const appVersion = pkg.version
</script>

<style scoped>
.os-page {
  height: calc(100vh - var(--jz-top, 0px));
  overflow-y: auto;
  /* 原为写死的深色渐变（rgba(15,23,42) / rgba(17,24,39)），
     导致本页完全脱离「外观色」——自定义主题/切浅色时这里纹丝不动，
     而文字用的是 var(--text-primary)，浅色下会变成深字压深底。
     改用与其它页面一致的 --bg-color。 */
  background: var(--bg-color);
  display: flex;
  flex-direction: column;
  animation: osFadeIn 0.35s ease;
}
@keyframes osFadeIn {
  from { opacity: 0; transform: translateY(12px); }
  to { opacity: 1; transform: translateY(0); }
}

/* 顶栏 */
.os-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 24px;
  border-bottom: 1px solid color-mix(in srgb, var(--text-primary) 8%, transparent);
  background: color-mix(in srgb, var(--surface, #ffffff) 2%, transparent);
  backdrop-filter: blur(12px);
  -webkit-backdrop-filter: blur(12px);
  flex-shrink: 0;
}
.os-back {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  border-radius: 8px;
  border: 1px solid color-mix(in srgb, var(--text-primary) 8%, transparent);
  background: color-mix(in srgb, var(--surface, #ffffff) 3%, transparent);
  color: var(--text-secondary);
  font-size: 13px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-family: inherit;
}
.os-back:hover {
  background: color-mix(in srgb, var(--surface, #ffffff) 8%, transparent);
  color: var(--text-primary);
  transform: translateX(-2px);
}
.os-title {
  font-size: 20px;
  font-weight: 700;
  color: var(--text-primary);
}
.os-spacer { width: 80px; }

/* 主体可滚动 */
.os-body {
  flex: 1;
  overflow-y: auto;
  padding: 24px 32px 40px;
  max-width: 1100px;
  margin: 0 auto;
  width: 100%;
}

.os-subtitle {
  color: var(--text-secondary);
  font-size: 14px;
  text-align: center;
  margin-bottom: 20px;
}

.os-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

@media (max-width: 768px) {
  .os-body { padding: 16px; }
  .os-grid { grid-template-columns: 1fr; }
  .os-spacer { display: none; }
}

.os-card {
  background: color-mix(in srgb, var(--surface, #ffffff) 4%, transparent);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid color-mix(in srgb, var(--text-primary) 8%, transparent);
  border-radius: 14px;
  overflow: hidden;
  transition: all 0.3s ease;
}
.os-card:hover {
  border-color: var(--line-soft);
  transform: translateY(-2px);
  box-shadow: 0 8px 32px rgba(0,0,0,0.12);
}
.os-card-header {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 14px 18px;
  font-size: 16px;
  font-weight: 600;
  color: var(--text-primary);
  border-bottom: 1px solid color-mix(in srgb, var(--text-primary) 6%, transparent);
}
.os-card-header i { font-size: 18px; }
.os-card-header.frontend { background: linear-gradient(135deg, rgba(59,130,246,0.15), rgba(99,102,241,0.08)); }
.os-card-header.backend { background: linear-gradient(135deg, rgba(16,185,129,0.15), rgba(20,184,166,0.08)); }
.os-card-header.ai { background: linear-gradient(135deg, rgba(168,85,247,0.15), rgba(236,72,153,0.08)); }
.os-card-header.tools { background: linear-gradient(135deg, rgba(245,158,11,0.15), rgba(234,179,8,0.08)); }

.os-card-body {
  display: flex;
  flex-direction: column;
}
.os-dep {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 18px;
  text-decoration: none;
  color: var(--text-secondary);
  transition: all 0.2s ease;
  border-bottom: 1px solid color-mix(in srgb, var(--text-primary) 4%, transparent);
}
.os-dep:last-child { border-bottom: none; }
.os-dep:hover {
  background: color-mix(in srgb, var(--surface, #ffffff) 4%, transparent);
  color: var(--text-primary);
  transform: translateX(4px);
}
.os-dep-name {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-primary);
  min-width: 80px;
  flex-shrink: 0;
}
.os-dep-desc {
  font-size: 12px;
  flex: 1;
}
.os-dep-license {
  font-size: 10px;
  color: var(--text-muted);
  background: color-mix(in srgb, var(--surface, #ffffff) 4%, transparent);
  padding: 2px 8px;
  border-radius: 6px;
  flex-shrink: 0;
}

.os-footer-card {
  margin-top: 16px;
  padding: 24px 28px;
  background: color-mix(in srgb, var(--surface, #ffffff) 3%, transparent);
  backdrop-filter: blur(16px);
  -webkit-backdrop-filter: blur(16px);
  border: 1px solid color-mix(in srgb, var(--text-primary) 8%, transparent);
  border-radius: 14px;
  text-align: center;
}
.os-footer-card h3 {
  font-size: 18px;
  color: var(--text-primary);
  margin-bottom: 8px;
}
.os-footer-card p {
  color: var(--text-secondary);
  font-size: 14px;
  line-height: 1.7;
  max-width: 640px;
  margin: 0 auto 14px;
}
.os-meta {
  font-size: 12px;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
}
.os-ver {
  background: rgba(99,102,241,0.12);
  color: color-mix(in srgb, #a78bfa 60%, var(--text-primary));
  padding: 2px 10px;
  border-radius: 6px;
  font-weight: 600;
}
</style>
