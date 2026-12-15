<!--
  随堂记录（2026-12-07 首版）

  目标场景：线上课 / 讲座 / 腾讯会议式课堂。
  前端负责：屏幕录制 + 麦克风收音 + 实时转写 + 幻灯片关键帧去重；
  后端 /classroom/analyze 负责：视觉理解幻灯片 + 按时间对齐转写 + 生成带锚点笔记。

  ⚠️ 实时转写用浏览器 SpeechRecognition（Chrome/Edge），不走讯飞 iat：
     现有 iat WS 是按 40ms 实时推流的，90 分钟课要跑 90 分钟，不适合整堂课。
     浏览器不支持时仍可录屏，但只能生成“只靠幻灯片”的笔记。
-->
<template>
  <div class="cr-page">
    <header class="cr-head">
      <div>
        <h2>随堂记录</h2>
        <p>录下屏幕和声音，AI 按页整理成可核对、可回看的课堂笔记。</p>
      </div>
      <span class="cr-privacy">录屏 / 录音前请确认已获得课堂允许</span>
    </header>

    <!-- ===== 待开始 ===== -->
    <section v-if="phase === 'idle'" class="cr-card cr-start">
      <label class="cr-label">课程名称</label>
      <input v-model="title" class="cr-input" placeholder="例如：高等数学 · 第 12 讲" maxlength="60" />

      <div class="cr-material-head">
        <span class="cr-label">本课资料（可选）</span>
        <span class="cr-muted">PPT / PDF / Word / Excel / 文本 / 图片，最多 5 份</span>
      </div>
      <div class="cr-material-actions">
        <button class="cr-ghost" :disabled="materialBusy || materials.length >= 5" @click="materialInput?.click()">
          {{ materialBusy ? '解析中…' : '添加文件' }}
        </button>
        <button class="cr-ghost" :disabled="materialBusy || importedSlides.length > 0" @click="videoInput?.click()">
          导入视频（抽帧）
        </button>
        <input ref="materialInput" type="file" hidden accept=".pdf,.pptx,.docx,.xlsx,.xlsm,.csv,.txt,.md,.markdown,.png,.jpg,.jpeg,.webp,.bmp" @change="onMaterialFile" />
        <input ref="videoInput" type="file" hidden accept="video/*" @change="onVideoFile" />
      </div>
      <div v-if="materials.length" class="cr-material-list">
        <span v-for="(m, i) in materials" :key="i" class="cr-material-chip">
          {{ m.name }}<em>{{ m.chars }} 字</em>
          <button class="cr-chip-x" @click="materials.splice(i, 1)">×</button>
        </span>
      </div>
      <p v-if="importedSlides.length" class="cr-muted">
        视频已抽取 {{ importedSlides.length }} 帧；视频抽帧只理解画面，不含声音。
      </p>

      <ul class="cr-tips">
        <li>点击开始后，浏览器会让你选择要共享的屏幕 / 标签页 / 窗口。</li>
        <li>请勾选「分享音频」，老师的声音才会一起录进去。</li>
        <li>实时转写由浏览器语音服务提供；不支持时会退化为只理解幻灯片。</li>
        <li>建议先录 5–10 分钟试一次，确认屏幕和声音都正常。</li>
      </ul>

      <div class="cr-start-actions">
        <button class="cr-primary" @click="start">开始随堂记录</button>
        <button
          v-if="materials.length || importedSlides.length"
          class="cr-ghost"
          :disabled="materialBusy"
          @click="analyzeMaterialsOnly"
        >直接分析资料，不录屏</button>
        <router-link class="cr-link" to="/classroom/history">查看历史记录 →</router-link>
      </div>
      <p v-if="errorMsg" class="cr-error">{{ errorMsg }}</p>
    </section>

    <!-- ===== 录制中 ===== -->
    <section v-else-if="phase === 'recording'" class="cr-record">
      <div class="cr-record-bar">
        <span class="cr-dot"></span>
        <b>录制中</b>
        <span class="cr-time">{{ fmt(durationMs) }}</span>
        <span class="cr-count">幻灯片 {{ slides.length }} 张</span>
        <span class="cr-count">转写 {{ transcript.length }} 段</span>
        <button class="cr-stop" @click="stop">结束并生成笔记</button>
      </div>

      <div class="cr-record-grid">
        <div class="cr-preview">
          <video ref="previewVideo" muted autoplay playsinline></video>
          <span class="cr-preview-tag">正在录屏</span>
        </div>

        <div class="cr-live">
          <h3>实时转写</h3>
          <p v-if="asrWarning" class="cr-warn">{{ asrWarning }}</p>
          <div class="cr-live-list">
            <div v-for="s in transcript.slice(-10)" :key="s.start_ms" class="cr-live-row">
              <span class="cr-live-time">{{ fmt(s.start_ms) }}</span>
              <span>{{ s.text }}</span>
            </div>
            <div v-if="interimText" class="cr-live-row cr-interim">
              <span class="cr-live-time">…</span>
              <span>{{ interimText }}</span>
            </div>
            <div v-if="!transcript.length && !interimText" class="cr-live-empty">
              正在听老师说话…（若一直没有文字，请检查是否勾选了共享音频 / 麦克风权限）
            </div>
          </div>
        </div>
      </div>

      <div class="cr-live-summary">
        <div class="cr-live-summary-head">
          <h3>实时纪要</h3>
          <span v-if="liveSummaryAt" class="cr-muted">更新于 {{ liveSummaryAt }}</span>
          <button class="cr-ghost small" :disabled="liveSummaryBusy || !transcript.length" @click="refreshLiveSummary">
            {{ liveSummaryBusy ? '生成中…' : '刷新纪要' }}
          </button>
        </div>
        <div v-if="liveSummary?.summary" class="cr-live-summary-body">
          <p>{{ liveSummary.summary }}</p>
          <ul v-if="liveSummary.bullets?.length">
            <li v-for="(b, i) in liveSummary.bullets" :key="i">{{ b }}</li>
          </ul>
          <div v-if="liveSummary.keywords?.length" class="cr-live-keywords">
            <span v-for="(k, i) in liveSummary.keywords" :key="i" class="cr-chip">{{ k }}</span>
          </div>
        </div>
        <p v-else class="cr-muted">
          约每 2 分钟自动刷新一次；也可以随时点「刷新纪要」。以转写为主，幻灯片只做辅助。
        </p>
      </div>
    </section>

    <!-- ===== 处理中 ===== -->
    <section v-else-if="phase === 'processing'" class="cr-card cr-processing">
      <div class="cr-spinner"></div>
      <h3>{{ processingText }}</h3>
      <p>页面关键帧 {{ slides.length }} 张 · 转写 {{ transcript.length }} 段</p>
      <p class="cr-muted">通常需要十几秒到一分钟；请不要关闭页面。</p>
    </section>

    <!-- ===== 结果 ===== -->
    <section v-else-if="phase === 'done'" class="cr-result">
      <div class="cr-result-head">
        <div>
          <h2>{{ notes.title || title }}</h2>
          <p class="cr-muted">
            {{ fmt(durationMs) }} · {{ notes.slides?.length || slides.length }} 页 · {{ transcript.length }} 段转写
            <span v-if="notes.analysis_status === 'fallback'" class="cr-warn"> · 模型暂不可用，已降级为原文整理</span>
            <span v-if="sessionSaved">
              · 已保存到历史记录 · v{{ sessionVersion }}
              <template v-if="sessionUpdatedAt"> · 最近修改 {{ fmtDateTime(sessionUpdatedAt) }}</template>
              <template v-if="sessionSource"> · 来源 {{ sourceLabel(sessionSource) }}</template>
            </span>
            <span v-else-if="saveError" class="cr-warn"> · {{ saveError }}</span>
          </p>
        </div>
        <div class="cr-result-actions">
          <button class="cr-ghost" @click="exportMarkdown">导出 Markdown</button>
          <button
            v-if="sessionSaved"
            class="cr-ghost"
            :disabled="regenBusy"
            @click="regenerateFromCorrections"
          >{{ regenBusy ? '生成中…' : '重新生成笔记' }}</button>
          <button class="cr-ghost" @click="reset">再录一次</button>
        </div>
      </div>

      <details v-if="sessionSaved && transcript.length" class="cr-transcript">
        <summary>
          转写与纠错 · {{ transcript.length }} 段
          <span class="cr-muted">（改完保存到云端，另一台设备打开就是最新版）</span>
        </summary>
        <div class="cr-tr-list">
          <div v-for="(t, i) in transcript" :key="i" class="cr-tr-row">
            <span class="cr-tr-time">{{ fmt(t.start_ms) }}</span>
            <span class="cr-tr-text">{{ t.text }}</span>
            <button class="cr-ghost small" @click="editSegment(i)">改</button>
          </div>
        </div>
      </details>

      <p v-if="notes.summary" class="cr-summary-main">{{ notes.summary }}</p>

      <div v-if="notes.chapters && notes.chapters.length" class="cr-chapters">
        <span class="cr-outline-title">章节</span>
        <div v-for="(c, i) in notes.chapters" :key="i" class="cr-chapter">
          <button class="cr-anchor" @click="seek(c.start_ms)">{{ fmt(c.start_ms) }}</button>
          <b>{{ c.title }}</b>
          <span v-if="c.summary">{{ c.summary }}</span>
        </div>
      </div>

      <div v-if="notes.todos && notes.todos.length" class="cr-todos">
        <span class="cr-outline-title">课后待办</span>
        <div v-for="(t, i) in notes.todos" :key="i" class="cr-todo">{{ i + 1 }}. {{ t }}</div>
      </div>

      <div v-if="videoUrl" class="cr-video">
        <video ref="player" :src="videoUrl" controls></video>
        <p class="cr-muted">录屏只保存在本机；笔记里的时间点可以点击跳转。</p>
      </div>

      <div v-if="notes.outline && notes.outline.length" class="cr-outline">
        <span class="cr-outline-title">本课提纲</span>
        <span v-for="(o, i) in notes.outline" :key="i" class="cr-chip">{{ o }}</span>
      </div>

      <section class="cr-continue">
        <div class="cr-continue-head">
          <div>
            <h3>用这节课继续学</h3>
            <p class="cr-muted">
              {{ notes.knowledge_points?.length || 0 }} 个知识点可出题 / 生成漫画；
              题目会打包成题集，漫画进入漫画库。
            </p>
          </div>
          <div class="cr-continue-actions">
            <button
              class="cr-primary small"
              :disabled="actionBusy || !notes.knowledge_points?.length"
              @click="genQuestions"
            >{{ actionBusy === 'questions' ? '生成中…' : '生成知识点题目' }}</button>
            <button
              class="cr-ghost"
              :disabled="actionBusy || !notes.knowledge_points?.length"
              @click="genComics"
            >{{ actionBusy === 'comics' ? '排产中…' : '生成漫画' }}</button>
          </div>
        </div>

        <div v-if="notes.knowledge_points && notes.knowledge_points.length" class="cr-kps">
          <span v-for="(k, i) in notes.knowledge_points" :key="i" class="cr-kp">
            <b>{{ k.name }}</b>
            <em v-if="k.category || k.sub_category">{{ [k.category, k.sub_category].filter(Boolean).join(' · ') }}</em>
          </span>
        </div>
        <p v-else class="cr-muted">没有识别到明确知识点，可以先补资料或重新录制。</p>

        <div v-if="questionResult" class="cr-action-result">
          <span>
            已生成 {{ questionResult.count }} 道题<span v-if="questionResult.set">，题集《{{ questionResult.set.name }}》</span>。
          </span>
          <router-link
            v-if="questionResult.set?.id"
            class="cr-link"
            :to="`/set-detail?id=${questionResult.set.id}`"
          >打开题集 →</router-link>
          <span v-if="questionResult.errors?.length" class="cr-warn">
            {{ questionResult.errors.length }} 个知识点生成失败
          </span>
        </div>

        <div v-if="comicResult" class="cr-action-result comic">
          <div v-for="(r, i) in comicResult.results" :key="i" class="cr-comic-row">
            <span>{{ r.knowledge_point }}</span>
            <template v-if="r.error">
              <span class="cr-warn">{{ r.error }}</span>
            </template>
            <template v-else-if="r.books?.length">
              <span class="cr-muted">
                {{ r.books[0].status === 'ready' ? '已生成' : '生成中' }}
              </span>
              <router-link
                v-if="r.books[0].status === 'ready'"
                class="cr-link"
                :to="`/comic/${r.books[0].id}`"
              >打开漫画 →</router-link>
              <router-link
                v-else
                class="cr-link"
                :to="`/comic-square?q=${encodeURIComponent(r.knowledge_point)}`"
              >去漫画库看进度 →</router-link>
            </template>
          </div>
        </div>
      </section>

      <div v-if="!notes.slides || !notes.slides.length" class="cr-empty">
        没有生成可用笔记。请确认录制时屏幕上有文字，或换一段再试。
      </div>

      <article
        v-for="s in notes.slides"
        :key="s.index"
        class="cr-note"
      >
        <div class="cr-note-head">
          <span class="cr-page-no">第 {{ s.index }} 页</span>
          <h3>{{ s.title }}</h3>
          <button v-if="s.ts_ms" class="cr-ghost small" @click="seek(s.ts_ms)">从这里看</button>
        </div>

        <div class="cr-note-body">
          <div v-if="s.image_url" class="cr-slide">
            <img :src="s.image_url" alt="幻灯片" loading="lazy" />
          </div>
          <div class="cr-note-text">
            <p v-if="s.summary" class="cr-summary">{{ s.summary }}</p>

            <ul v-if="s.points && s.points.length" class="cr-points">
              <li v-for="(p, i) in s.points" :key="i">
                <button class="cr-anchor" @click="seek(p.start_ms)">{{ fmt(p.start_ms) }}</button>
                <span>{{ p.text }}</span>
                <span v-if="p.uncertain" class="cr-uncertain">待确认</span>
              </li>
            </ul>

            <div v-if="s.terms && s.terms.length" class="cr-terms">
              <span v-for="(t, i) in s.terms" :key="i" class="cr-term">
                <b>{{ t.term }}</b><span v-if="t.explain">：{{ t.explain }}</span>
              </span>
            </div>

            <div v-if="s.questions && s.questions.length" class="cr-questions">
              <span class="cr-q-title">复习一下</span>
              <div v-for="(q, i) in s.questions" :key="i" class="cr-q">{{ i + 1 }}. {{ q }}</div>
            </div>
          </div>
        </div>
      </article>
    </section>

    <!-- ===== 失败 ===== -->
    <section v-else class="cr-card cr-processing">
      <h3>生成失败</h3>
      <p class="cr-error">{{ errorMsg }}</p>
      <button class="cr-primary" @click="reset">重新开始</button>
    </section>
  </div>
</template>

<script setup>
import { ref, onBeforeUnmount, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import {
  analyzeClassSession,
  copyClassSession,
  generateClassComics,
  generateClassQuestions,
  getClassSession,
  liveClassSummary,
  parseClassMaterial,
  patchClassSession,
  reanalyzeClassSession,
  saveClassSession,
} from '@/api/classroom'

const authStore = useAuthStore()
const route = useRoute()
const router = useRouter()

const MAX_SLIDES = 40
const SNAPSHOT_MS = 3000

const phase = ref('idle')
const title = ref('')
const durationMs = ref(0)
const transcript = ref([])
const interimText = ref('')
const slides = ref([])
const notes = ref({})
const videoUrl = ref('')
const errorMsg = ref('')
const asrWarning = ref('')
const processingText = ref('正在理解幻灯片…')
const materials = ref([])
const importedSlides = ref([])
const materialBusy = ref(false)
const materialInput = ref(null)
const videoInput = ref(null)
const actionBusy = ref('')
const questionResult = ref(null)
const comicResult = ref(null)
const liveSummary = ref(null)
const liveSummaryAt = ref('')
const liveSummaryBusy = ref(false)
const sessionId = ref('')
const sessionSaved = ref(false)
const saveError = ref('')
const sessionVersion = ref(1)
const sessionUpdatedAt = ref('')
const sessionSource = ref('web')
const sessionCorrections = ref({})
const regenBusy = ref(false)

const previewVideo = ref(null)
const player = ref(null)

let displayStream = null
let micStream = null
let recorder = null
let recorderChunks = []
let recognition = null
let startedAt = 0
let lastEndMs = 0
let timer = null
let snapshotTimer = null
let progressTimer = null
let liveSummaryTimer = null
let lastHash = ''
let stopping = false

function fmt(ms) {
  const n = Math.max(0, Math.floor((ms || 0) / 1000))
  const m = Math.floor(n / 60)
  const s = n % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
}

function elapsed() {
  return startedAt ? Date.now() - startedAt : 0
}

function startLiveSummaryLoop() {
  clearInterval(liveSummaryTimer)
  // 腾讯会议的实时纪要约 2 分钟刷新一次；这里保持同一节奏。
  liveSummaryTimer = setInterval(refreshLiveSummary, 120000)
}

async function refreshLiveSummary() {
  if (phase.value !== 'recording' || liveSummaryBusy.value || !transcript.value.length) return
  liveSummaryBusy.value = true
  try {
    const res = await liveClassSummary(authStore.user.id, {
      title: title.value.trim() || '随堂记录',
      transcript: transcript.value,
      previous_summary: liveSummary.value?.summary || '',
    })
    if (res?.summary || (res?.bullets || []).length) {
      liveSummary.value = res
      liveSummaryAt.value = new Date().toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
    }
  } catch {
    // 实时纪要失败不打断录制；下一次定时会再试。
  } finally {
    liveSummaryBusy.value = false
  }
}

async function onMaterialFile(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  if (materials.value.length >= 5) {
    ElMessage.warning('最多添加 5 份资料')
    return
  }
  if (file.size > 20 * 1024 * 1024) {
    ElMessage.warning('单个文件不能超过 20MB')
    return
  }
  materialBusy.value = true
  try {
    const res = await parseClassMaterial(authStore.user.id, file)
    if (!res?.text) {
      ElMessage.warning(res?.warnings?.[0] || '这份资料没有解析出文字')
      return
    }
    materials.value.push({
      name: res.filename || file.name,
      kind: res.kind || '',
      text: res.text,
      chars: res.chars || res.text.length,
    })
    ElMessage.success(`已解析 ${res.filename || file.name}`)
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '资料解析失败')
  } finally {
    materialBusy.value = false
  }
}

async function onVideoFile(e) {
  const file = e.target.files?.[0]
  e.target.value = ''
  if (!file) return
  if (importedSlides.value.length) {
    ElMessage.warning('已经导入过视频，先移除再换一份')
    return
  }
  if (file.size > 200 * 1024 * 1024) {
    ElMessage.warning('视频不能超过 200MB')
    return
  }
  materialBusy.value = true
  try {
    importedSlides.value = await sampleVideoFrames(file)
    ElMessage.success(`已从视频抽取 ${importedSlides.value.length} 帧`)
  } catch (e) {
    ElMessage.error('视频抽帧失败，请换一个格式（mp4 / webm）')
  } finally {
    materialBusy.value = false
  }
}

function sampleVideoFrames(file) {
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file)
    const video = document.createElement('video')
    video.preload = 'auto'
    video.muted = true
    video.src = url
    let done = false
    const finish = frames => {
      if (done) return
      done = true
      URL.revokeObjectURL(url)
      resolve(frames)
    }
    video.onerror = () => {
      URL.revokeObjectURL(url)
      reject(new Error('video error'))
    }
    video.onloadedmetadata = async () => {
      try {
        const duration = Math.max(0.1, video.duration || 0.1)
        const n = Math.min(20, Math.max(3, Math.ceil(duration / 30)))
        const frames = []
        const canvas = document.createElement('canvas')
        for (let i = 0; i < n; i++) {
          const t = (i + 0.5) * duration / n
          await seekVideo(video, t)
          const maxW = 1280
          const scale = Math.min(1, maxW / (video.videoWidth || maxW))
          canvas.width = Math.max(320, Math.round((video.videoWidth || 640) * scale))
          canvas.height = Math.max(180, Math.round((video.videoHeight || 360) * scale))
          canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height)
          frames.push({
            ts_ms: Math.round(t * 1000),
            image_url: canvas.toDataURL('image/jpeg', 0.72),
            width: canvas.width,
            height: canvas.height,
          })
        }
        finish(frames)
      } catch (e) {
        URL.revokeObjectURL(url)
        reject(e)
      }
    }
  })
}

function seekVideo(video, time) {
  return new Promise((resolve, reject) => {
    const timer = setTimeout(() => reject(new Error('seek timeout')), 8000)
    const onSeeked = () => {
      clearTimeout(timer)
      video.removeEventListener('seeked', onSeeked)
      resolve()
    }
    video.addEventListener('seeked', onSeeked)
    video.currentTime = Math.max(0, Math.min(time, video.duration || time))
  })
}

async function genQuestions() {
  const kps = notes.value?.knowledge_points || []
  if (!kps.length || actionBusy.value) return
  actionBusy.value = 'questions'
  try {
    const res = await generateClassQuestions(authStore.user.id, {
      title: title.value.trim() || '随堂记录',
      knowledge_points: kps,
      count_per_point: 1,
      difficulty: '中等',
    })
    questionResult.value = res
    if (res?.count) ElMessage.success(`已生成 ${res.count} 道题`)
    else ElMessage.warning('这次没有生成出题目，稍后再试')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '生成题目失败')
  } finally {
    actionBusy.value = ''
  }
}

async function genComics() {
  const kps = notes.value?.knowledge_points || []
  if (!kps.length || actionBusy.value) return
  actionBusy.value = 'comics'
  try {
    const res = await generateClassComics(authStore.user.id, {
      knowledge_points: kps,
    })
    comicResult.value = res
    const n = (res?.results || []).filter(r => !r.error).length
    ElMessage.success(n ? `已为 ${n} 个知识点排队生成漫画` : '漫画排产失败')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '生成漫画失败')
  } finally {
    actionBusy.value = ''
  }
}

async function start() {
  if (!authStore.user?.id) {
    ElMessage.warning('登录后才能使用随堂记录')
    return
  }
  if (!navigator.mediaDevices?.getDisplayMedia) {
    errorMsg.value = '当前浏览器不支持屏幕录制，请使用 Chrome / Edge 桌面版。'
    return
  }
  errorMsg.value = ''
  asrWarning.value = ''
  transcript.value = []
  slides.value = []
  interimText.value = ''
  notes.value = {}
  durationMs.value = 0
  lastEndMs = 0
  lastHash = ''
  stopping = false

  try {
    displayStream = await navigator.mediaDevices.getDisplayMedia({
      video: { frameRate: 5 },
      audio: true,
    })
    try {
      micStream = await navigator.mediaDevices.getUserMedia({ audio: true })
    } catch {
      micStream = null
      asrWarning.value = '没有麦克风权限：只录屏幕声音，不生成实时转写。'
    }
  } catch (e) {
    errorMsg.value = '没有拿到屏幕/麦克风权限。请重新点击并允许共享。'
    cleanupTracks()
    return
  }

  if (importedSlides.value.length) {
    ElMessage.warning('已导入视频帧；本次录屏会与视频帧一起分析，时间轴可能重叠')
  }
  startedAt = Date.now()
  if (!title.value.trim()) {
    const d = new Date()
    title.value = `随堂记录 · ${d.getMonth() + 1}月${d.getDate()}日`
  }
  phase.value = 'recording'

  await nextTick()
  if (previewVideo.value) {
    previewVideo.value.srcObject = displayStream
    previewVideo.value.play().catch(() => {})
  }

  // 录制：屏幕视频 + 系统音频；系统音频缺失时用麦克风补一条声轨。
  try {
    const recStream = new MediaStream()
    displayStream.getVideoTracks().forEach(t => recStream.addTrack(t))
    const sysAudio = displayStream.getAudioTracks()[0]
    if (sysAudio) {
      recStream.addTrack(sysAudio)
    } else if (micStream?.getAudioTracks()?.[0]) {
      recStream.addTrack(micStream.getAudioTracks()[0])
    }
    const mime = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm']
      .find(x => window.MediaRecorder?.isTypeSupported?.(x)) || ''
    recorder = new MediaRecorder(recStream, mime ? { mimeType: mime } : undefined)
    recorderChunks = []
    recorder.ondataavailable = e => {
      if (e.data && e.data.size) recorderChunks.push(e.data)
    }
    recorder.onstop = () => {
      if (recorderChunks.length) {
        videoUrl.value = URL.createObjectURL(new Blob(recorderChunks, { type: 'video/webm' }))
      }
    }
    recorder.start(2000)
  } catch (e) {
    console.warn('录屏文件创建失败，仍可生成笔记', e)
  }

  displayStream.getVideoTracks()[0]?.addEventListener('ended', () => {
    if (phase.value === 'recording') stop()
  })

  timer = setInterval(() => { durationMs.value = elapsed() }, 500)
  snapshotTimer = setInterval(captureFrame, SNAPSHOT_MS)
  setTimeout(captureFrame, 800)
  startRecognition()
  liveSummary.value = null
  liveSummaryAt.value = ''
  startLiveSummaryLoop()
}

function startRecognition() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition
  if (!SR || !micStream) {
    asrWarning.value = asrWarning.value || '当前浏览器不支持实时转写：本次只根据幻灯片生成笔记。'
    return
  }
  try {
    recognition = new SR()
    recognition.lang = 'zh-CN'
    recognition.continuous = true
    recognition.interimResults = true
    recognition.onresult = e => {
      let interim = ''
      for (let i = e.resultIndex; i < e.results.length; i++) {
        const r = e.results[i]
        const text = (r[0]?.transcript || '').trim()
        if (r.isFinal) {
          if (text) {
            const end = elapsed()
            transcript.value.push({
              start_ms: lastEndMs,
              end_ms: Math.max(end, lastEndMs + 200),
              text,
            })
            lastEndMs = Math.max(end, lastEndMs + 200)
          }
        } else {
          interim += text
        }
      }
      interimText.value = interim
    }
    recognition.onerror = e => {
      if (e.error && !['no-speech', 'aborted'].includes(e.error)) {
        asrWarning.value = '实时转写中断，仍会继续录屏；停止后会尽量用已有文字。'
      }
    }
    recognition.onend = () => {
      if (phase.value === 'recording' && !stopping) {
        try { recognition.start() } catch { /* 浏览器可能拒绝立即重启 */ }
      }
    }
    recognition.start()
  } catch {
    asrWarning.value = '实时转写启动失败：本次只根据幻灯片生成笔记。'
  }
}

function captureFrame() {
  if (phase.value !== 'recording') return
  const v = previewVideo.value
  if (!v || !v.videoWidth) return
  const maxW = 1280
  const scale = Math.min(1, maxW / v.videoWidth)
  const w = Math.max(320, Math.round(v.videoWidth * scale))
  const h = Math.max(180, Math.round(v.videoHeight * scale))
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const ctx = canvas.getContext('2d')
  ctx.drawImage(v, 0, 0, w, h)
  const hash = dHash(canvas)
  if (lastHash && hamming(hash, lastHash) < 10) return
  lastHash = hash
  slides.value.push({
    ts_ms: elapsed(),
    image_url: canvas.toDataURL('image/jpeg', 0.72),
    width: w,
    height: h,
  })
  if (slides.value.length > MAX_SLIDES) {
    // 保留开头 + 最近；中间均匀抽样到 MAX_SLIDES。
    const first = slides.value[0]
    const rest = slides.value.slice(1)
    const step = Math.max(1, Math.ceil(rest.length / (MAX_SLIDES - 1)))
    slides.value = [first, ...rest.filter((_, i) => i % step === 0)].slice(0, MAX_SLIDES)
  }
}

// 9×8 灰度差分哈希：只用来判断“这一帧是不是又换页了”，不追求精确。
function dHash(canvas) {
  const small = document.createElement('canvas')
  small.width = 9
  small.height = 8
  const ctx = small.getContext('2d')
  ctx.drawImage(canvas, 0, 0, 9, 8)
  const data = ctx.getImageData(0, 0, 9, 8).data
  const gray = []
  for (let i = 0; i < data.length; i += 4) {
    gray.push(data[i] * 0.299 + data[i + 1] * 0.587 + data[i + 2] * 0.114)
  }
  let bits = ''
  for (let y = 0; y < 8; y++) {
    for (let x = 0; x < 8; x++) {
      bits += gray[y * 9 + x] > gray[y * 9 + x + 1] ? '1' : '0'
    }
  }
  return bits
}

function hamming(a, b) {
  let n = 0
  const len = Math.min(a.length, b.length)
  for (let i = 0; i < len; i++) if (a[i] !== b[i]) n++
  return n
}

async function stop() {
  if (phase.value !== 'recording' || stopping) return
  stopping = true
  durationMs.value = elapsed()
  phase.value = 'processing'
  processingText.value = '正在理解幻灯片…'
  clearTimers()

  if (recognition) {
    try { recognition.stop() } catch {}
  }
  if (recorder && recorder.state !== 'inactive') {
    try { recorder.stop() } catch {}
  }
  cleanupTracks()

  const allSlides = [...importedSlides.value, ...slides.value]
  if (!transcript.value.length && !allSlides.length) {
    phase.value = 'error'
    errorMsg.value = '没有录到屏幕文字或声音。请确认共享了正确的窗口，并允许麦克风权限。'
    return
  }

  await runAnalysis({
    duration: durationMs.value,
    transcriptList: transcript.value,
    slideList: allSlides,
  })
}

function strippedNotes() {
  const copy = JSON.parse(JSON.stringify(notes.value || {}))
  for (const s of (copy.slides || [])) delete s.image_url
  return copy
}

async function persistSession() {
  if (!authStore.user?.id || !notes.value) return
  sessionId.value = ''
  sessionSaved.value = false
  saveError.value = ''
  try {
    const res = await saveClassSession(authStore.user.id, {
      title: title.value.trim() || '随堂记录',
      duration_ms: durationMs.value,
      transcript: transcript.value,
      slides: (notes.value.slides || []).map(s => ({
        index: s.index, ts_ms: s.ts_ms, title: s.title,
      })),
      materials: materials.value.map(m => ({
        name: m.name, kind: m.kind, chars: m.chars,
      })),
      notes: strippedNotes(),
      live_summary: liveSummary.value,
      thumbnail: notes.value.slides?.[0]?.image_url || '',
    })
    const s = res?.session
    sessionId.value = s?.id || ''
    sessionSaved.value = !!sessionId.value
    if (s) {
      sessionVersion.value = s.version || 1
      sessionUpdatedAt.value = s.updated_at || ''
      sessionSource.value = s.source || 'web'
      sessionCorrections.value = s.corrections || {}
    }
    if (sessionId.value) {
      router.replace({ query: { ...route.query, session: sessionId.value } })
    }
  } catch (e) {
    saveError.value = e?.response?.data?.detail || '历史记录保存失败'
  }
}

function applySession(s) {
  if (!s) return
  title.value = s.title || title.value
  durationMs.value = s.duration_ms || 0
  transcript.value = s.transcript || []
  materials.value = (s.materials || []).map(m => ({ ...m, text: '' }))
  notes.value = s.notes || {}
  liveSummary.value = s.live_summary || null
  sessionId.value = s.id || sessionId.value
  sessionVersion.value = s.version || 1
  sessionUpdatedAt.value = s.updated_at || ''
  sessionSource.value = s.source || 'web'
  sessionCorrections.value = s.corrections || {}
  sessionSaved.value = true
  saveError.value = ''
}

async function loadSavedSession() {
  const id = Array.isArray(route.query.session) ? route.query.session[0] : route.query.session
  if (!id || !authStore.user?.id) return
  try {
    const res = await getClassSession(authStore.user.id, id)
    const s = res?.session
    if (!s) return
    applySession(s)
    phase.value = 'done'
  } catch (e) {
    ElMessage.warning(e?.response?.data?.detail || '这条随堂记录读取失败')
  }
}

function fmtDateTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return `${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function sourceLabel(source) {
  return ({ app: '手机 App', desktop: '桌面 App', web: '网页' })[source] || source || ''
}

function conflictText(e) {
  return e?.response?.data?.detail || '另一台设备已修改这条记录'
}

/** 遇到 409：重新加载最新版，或把本地改动另存为副本。 */
async function handleConflict(local = {}) {
  try {
    await ElMessageBox.confirm(
      `${conflictText(local.error)}。重新加载会放弃本地改动；另存副本会保留你的改动并新建一条记录，原记录不受影响。`,
      '版本冲突',
      {
        type: 'warning',
        confirmButtonText: '重新加载最新版',
        cancelButtonText: '另存为副本',
        distinguishCancelAndClose: true,
      },
    )
    await loadSavedSession()
    ElMessage.success('已加载最新版')
  } catch (action) {
    if (action === 'cancel') await saveAsCopy(local)
  }
}

async function saveAsCopy(local = {}) {
  if (!sessionId.value || !authStore.user?.id) return
  try {
    const res = await copyClassSession(authStore.user.id, sessionId.value, {
      title: `${local.title || title.value || '随堂记录'}（副本）`,
      transcript: local.transcript ?? transcript.value,
      notes: local.notes ?? notes.value,
      corrections: local.corrections ?? sessionCorrections.value,
      source: 'web',
    })
    const s = res?.session
    if (!s?.id) throw new Error('副本没有返回会话')
    applySession(s)
    router.replace({ query: { ...route.query, session: s.id } })
    ElMessage.success('本地改动已另存为副本')
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '另存副本失败')
  }
}

/** 保存转写修改；409 时保留本次修改用于另存副本。 */
async function persistTranscript(nextTranscript, corrections) {
  if (!sessionId.value || !authStore.user?.id) return false
  try {
    const res = await patchClassSession(authStore.user.id, sessionId.value, {
      base_version: sessionVersion.value,
      transcript: nextTranscript,
      corrections,
    })
    applySession(res?.session)
    ElMessage.success('已保存；点「重新生成笔记」让笔记使用修正后的内容')
    return true
  } catch (e) {
    if (e?.response?.status === 409) {
      await handleConflict({
        transcript: nextTranscript,
        corrections,
        error: e,
      })
      return false
    }
    ElMessage.error(e?.response?.data?.detail || '保存失败')
    return false
  }
}

async function editSegment(index) {
  const seg = transcript.value[index]
  if (!seg || !sessionId.value) return
  let value = ''
  try {
    const r = await ElMessageBox.prompt(
      '改正专业术语、错字或漏字；保存后可选「重新生成笔记」。',
      '修改这一段转写',
      {
        confirmButtonText: '保存',
        cancelButtonText: '取消',
        inputType: 'textarea',
        inputValue: seg.text || '',
        inputValidator: v => (String(v || '').trim() ? true : '转写不能为空'),
      },
    )
    value = String(r.value || '').trim()
  } catch {
    return
  }
  const nextTranscript = transcript.value.map((s, i) =>
    i === index ? { ...s, text: value } : s,
  )
  const corrections = {
    ...(sessionCorrections.value || {}),
    transcript_edited: true,
    edited_at: new Date().toISOString(),
  }
  await persistTranscript(nextTranscript, corrections)
}

/** 用修正后的转写重生成笔记；若期间别处改过，保留分析结果供另存副本。 */
async function regenerateFromCorrections() {
  if (!sessionId.value || regenBusy.value || !authStore.user?.id) return
  regenBusy.value = true
  const corrections = {
    ...(sessionCorrections.value || {}),
    regenerated_at: new Date().toISOString(),
  }
  try {
    const analysis = await reanalyzeClassSession(authStore.user.id, sessionId.value, {
      title: title.value,
      duration_ms: durationMs.value,
      transcript: transcript.value,
    })
    try {
      const res = await patchClassSession(authStore.user.id, sessionId.value, {
        base_version: sessionVersion.value,
        notes: analysis,
        status: 'ready',
        corrections: {
          ...corrections,
          regenerated_at: new Date().toISOString(),
        },
      })
      applySession(res?.session)
      ElMessage.success('已用修正后的转写重新生成笔记')
    } catch (e) {
      if (e?.response?.status === 409) {
        await handleConflict({
          transcript: transcript.value,
          notes: analysis,
          corrections,
          error: e,
        })
        return
      }
      throw e
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || e?.message || '重新生成失败')
  } finally {
    regenBusy.value = false
  }
}

/** 导出 Markdown：笔记 + 转写全文，端上直接下载，不经过后端。 */
function exportMarkdown() {
  const n = notes.value || {}
  const lines = []
  const name = n.title || title.value || '随堂记录'
  lines.push(`# ${name}`, '')
  if (durationMs.value) lines.push(`时长：${fmt(durationMs.value)}`)
  lines.push(`导出时间：${new Date().toLocaleString('zh-CN')}`)
  lines.push('')
  if (n.summary) lines.push('## 总结', '', n.summary, '')
  if (n.outline?.length) lines.push('## 提纲', '', ...n.outline.map(o => `- ${o}`), '')
  if (n.chapters?.length) {
    lines.push('## 章节', '')
    for (const c of n.chapters) {
      lines.push(`- ${fmt(c.start_ms)} ${c.title}${c.summary ? `：${c.summary}` : ''}`)
    }
    lines.push('')
  }
  if (n.todos?.length) lines.push('## 课后待办', '', ...n.todos.map((t, i) => `${i + 1}. ${t}`), '')
  if (n.knowledge_points?.length) {
    lines.push('## 知识点', '')
    for (const k of n.knowledge_points) {
      const tag = [k.category, k.sub_category].filter(Boolean).join(' · ')
      lines.push(`- ${k.name}${tag ? `（${tag}）` : ''}`)
    }
    lines.push('')
  }
  for (const s of (n.slides || [])) {
    lines.push(`## 第 ${s.index} 页${s.title ? ` · ${s.title}` : ''}`, '')
    if (s.summary) lines.push(s.summary, '')
    for (const p of (s.points || [])) {
      lines.push(`- ${fmt(p.start_ms)} ${p.text}`)
    }
    if (s.terms?.length) {
      lines.push('', ...s.terms.map(t => `- **${t.term}**${t.explain ? `：${t.explain}` : ''}`))
    }
    if (s.questions?.length) lines.push('', ...s.questions.map((q, i) => `${i + 1}. ${q}`))
    lines.push('')
  }
  if (transcript.value.length) {
    lines.push('## 转写原文', '')
    for (const t of transcript.value) lines.push(`- ${fmt(t.start_ms)} ${t.text}`)
    lines.push('')
  }
  const blob = new Blob([lines.join('\n')], { type: 'text/markdown;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `${name.replace(/[\\/:*?"<>|]/g, '-')}.md`
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

onMounted(loadSavedSession)

async function runAnalysis({ duration, transcriptList, slideList }) {
  phase.value = 'processing'
  processingText.value = '正在理解幻灯片…'
  clearInterval(progressTimer)
  progressTimer = setInterval(() => {
    if (processingText.value === '正在理解幻灯片…') processingText.value = '正在对齐讲解与幻灯片…'
    else if (processingText.value === '正在对齐讲解与幻灯片…') processingText.value = '正在生成笔记…'
  }, 7000)

  try {
    const res = await analyzeClassSession(authStore.user.id, {
      title: title.value.trim() || '随堂记录',
      duration_ms: duration,
      transcript: transcriptList,
      slides: slideList,
      materials: materials.value.map(m => ({ name: m.name, kind: m.kind, text: m.text })),
    })
    notes.value = res || {}
    questionResult.value = null
    comicResult.value = null
    phase.value = 'done'
    if (res?.analysis_status === 'fallback') {
      ElMessage.warning('AI 分析暂时不可用，已用原文生成可读笔记')
    }
    await persistSession()
  } catch (e) {
    phase.value = 'error'
    errorMsg.value = e?.response?.data?.detail || e?.message || '生成失败，请稍后重试'
  } finally {
    clearInterval(progressTimer)
    progressTimer = null
  }
}

async function analyzeMaterialsOnly() {
  if (!materials.value.length && !importedSlides.value.length) return
  if (!authStore.user?.id) {
    ElMessage.warning('登录后才能使用随堂记录')
    return
  }
  if (!title.value.trim()) title.value = '随堂记录 · 本课资料'
  durationMs.value = 0
  await runAnalysis({
    duration: 0,
    transcriptList: [],
    slideList: [...importedSlides.value],
  })
}

function seek(ms) {
  const v = player.value
  if (!v || !videoUrl.value) return
  v.currentTime = Math.max(0, (ms || 0) / 1000)
  v.play().catch(() => {})
}

function reset() {
  clearTimers()
  cleanupTracks()
  try { recorder?.stop() } catch {}
  if (recognition) { try { recognition.abort() } catch {} }
  if (videoUrl.value) URL.revokeObjectURL(videoUrl.value)
  videoUrl.value = ''
  transcript.value = []
  slides.value = []
  interimText.value = ''
  notes.value = {}
  durationMs.value = 0
  errorMsg.value = ''
  asrWarning.value = ''
  questionResult.value = null
  comicResult.value = null
  liveSummary.value = null
  liveSummaryAt.value = ''
  sessionId.value = ''
  sessionSaved.value = false
  saveError.value = ''
  sessionVersion.value = 1
  sessionUpdatedAt.value = ''
  sessionSource.value = 'web'
  sessionCorrections.value = {}
  regenBusy.value = false
  materials.value = []
  importedSlides.value = []
  phase.value = 'idle'
}

function clearTimers() {
  if (timer) { clearInterval(timer); timer = null }
  if (snapshotTimer) { clearInterval(snapshotTimer); snapshotTimer = null }
  if (progressTimer) { clearInterval(progressTimer); progressTimer = null }
  if (liveSummaryTimer) { clearInterval(liveSummaryTimer); liveSummaryTimer = null }
}

function cleanupTracks() {
  displayStream?.getTracks().forEach(t => t.stop())
  micStream?.getTracks().forEach(t => t.stop())
  displayStream = null
  micStream = null
  if (previewVideo.value) previewVideo.value.srcObject = null
}

onBeforeUnmount(() => {
  clearTimers()
  cleanupTracks()
  if (recognition) { try { recognition.abort() } catch {} }
  if (videoUrl.value) URL.revokeObjectURL(videoUrl.value)
})
</script>

<style scoped>
.cr-page { max-width: 1100px; margin: 0 auto; padding: 28px 24px 80px; color: var(--text-primary); }
.cr-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.cr-head h2 { font-size: 22px; margin: 0 0 6px; }
.cr-head p { margin: 0; font-size: 13px; color: var(--text-secondary); line-height: 1.6; }
.cr-privacy { font-size: 11px; color: var(--text-muted); border: 1px solid var(--line-soft); border-radius: 999px; padding: 5px 10px; white-space: nowrap; }
.cr-card { padding: 22px; border-radius: 18px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 4%, transparent); backdrop-filter: blur(20px); }
.cr-start { max-width: 640px; display: flex; flex-direction: column; gap: 10px; }
.cr-label { font-size: 12px; color: var(--text-secondary); }
.cr-input { padding: 11px 13px; border-radius: 11px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 3%, transparent); color: var(--text-primary); font-size: 14px; font-family: inherit; outline: none; }
.cr-input:focus { border-color: var(--brand); }
.cr-tips { margin: 6px 0; padding-left: 18px; font-size: 12.5px; color: var(--text-secondary); line-height: 1.9; }
.cr-primary { align-self: flex-start; padding: 11px 24px; border: none; border-radius: 11px; background: var(--brand); color: var(--brand-on); font-size: 14px; font-weight: 600; cursor: pointer; font-family: inherit; }
.cr-primary:hover { filter: brightness(1.05); }
.cr-primary.small { padding: 8px 15px; font-size: 12.5px; }
.cr-primary:disabled, .cr-ghost:disabled { opacity: .45; cursor: not-allowed; }
.cr-material-head { display: flex; align-items: baseline; gap: 10px; margin-top: 8px; }
.cr-material-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.cr-material-list { display: flex; gap: 6px; flex-wrap: wrap; }
.cr-material-chip { display: inline-flex; align-items: center; gap: 5px; max-width: 100%; padding: 4px 7px 4px 10px; border-radius: 999px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 4%, transparent); font-size: 11px; color: var(--text-secondary); }
.cr-material-chip em { font-style: normal; color: var(--text-muted); font-size: 10px; }
.cr-chip-x { border: none; background: transparent; color: var(--text-muted); cursor: pointer; font-size: 13px; line-height: 1; padding: 0 2px; }
.cr-start-actions { display: flex; gap: 10px; align-items: center; flex-wrap: wrap; margin-top: 4px; }
.cr-continue { margin: 4px 0 18px; padding: 14px; border-radius: 14px; border: 1px solid color-mix(in srgb, var(--brand) 28%, var(--line-soft)); background: color-mix(in srgb, var(--brand) 5%, transparent); }
.cr-continue-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; flex-wrap: wrap; }
.cr-continue-head h3 { margin: 0 0 4px; font-size: 14px; }
.cr-continue-head .cr-muted { margin: 0; }
.cr-continue-actions { display: flex; gap: 8px; flex-wrap: wrap; }
.cr-kps { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 10px; }
.cr-kp { display: inline-flex; align-items: baseline; gap: 5px; padding: 4px 9px; border-radius: 8px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 4%, transparent); font-size: 11px; }
.cr-kp b { color: var(--text-primary); font-weight: 600; }
.cr-kp em { font-style: normal; color: var(--text-muted); font-size: 10px; }
.cr-action-result { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; margin-top: 10px; padding-top: 9px; border-top: 1px dashed var(--line-soft); font-size: 12px; color: var(--text-secondary); }
.cr-action-result.comic { flex-direction: column; align-items: stretch; gap: 6px; }
.cr-comic-row { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.cr-link { color: var(--brand); text-decoration: none; font-size: 11.5px; }
.cr-link:hover { text-decoration: underline; }
.cr-ghost { padding: 7px 12px; border-radius: 9px; border: 1px solid var(--line-soft); background: transparent; color: var(--text-secondary); font-size: 12px; cursor: pointer; font-family: inherit; }
.cr-ghost.small { padding: 5px 9px; font-size: 11px; }
.cr-error { color: #f56c6c; font-size: 12.5px; }
.cr-warn { color: #e6a23c; font-size: 12px; }
.cr-muted { color: var(--text-muted); font-size: 11.5px; line-height: 1.6; }
.cr-record-bar { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 12px 16px; border-radius: 14px; border: 1px solid rgba(245,108,108,.35); background: rgba(245,108,108,.07); margin-bottom: 14px; }
.cr-dot { width: 9px; height: 9px; border-radius: 50%; background: #f56c6c; box-shadow: 0 0 0 5px rgba(245,108,108,.12); animation: cr-pulse 1.4s infinite; }
@keyframes cr-pulse { 50% { opacity: .35; } }
.cr-time { font-family: ui-monospace, monospace; font-size: 14px; color: var(--text-primary); }
.cr-count { font-size: 11px; color: var(--text-muted); }
.cr-stop { margin-left: auto; padding: 8px 16px; border: none; border-radius: 9px; background: #f56c6c; color: #fff; font-size: 13px; font-weight: 600; cursor: pointer; font-family: inherit; }
.cr-record-grid { display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(280px, .7fr); gap: 14px; }
.cr-preview { position: relative; border-radius: 14px; overflow: hidden; border: 1px solid var(--line-soft); background: #000; min-height: 220px; }
.cr-preview video { width: 100%; height: 100%; object-fit: contain; display: block; }
.cr-preview-tag { position: absolute; left: 10px; top: 10px; padding: 3px 8px; border-radius: 999px; background: rgba(0,0,0,.55); color: #fff; font-size: 10px; }
.cr-live { border-radius: 14px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 3%, transparent); padding: 13px; min-height: 220px; display: flex; flex-direction: column; }
.cr-live h3 { margin: 0 0 8px; font-size: 13px; }
.cr-live-list { overflow-y: auto; max-height: 300px; font-size: 12px; line-height: 1.7; }
.cr-live-row { display: flex; gap: 8px; padding: 4px 0; border-bottom: 1px solid rgba(128,128,128,.08); }
.cr-live-time { flex-shrink: 0; font-family: ui-monospace, monospace; font-size: 10px; color: var(--text-muted); padding-top: 2px; }
.cr-interim { color: var(--text-muted); }
.cr-live-empty { color: var(--text-muted); font-size: 12px; line-height: 1.7; padding-top: 8px; }
.cr-live-summary { margin-top: 12px; padding: 13px 15px; border-radius: 14px; border: 1px solid color-mix(in srgb, var(--brand) 25%, var(--line-soft)); background: color-mix(in srgb, var(--brand) 4%, transparent); }
.cr-live-summary-head { display: flex; align-items: center; gap: 9px; flex-wrap: wrap; margin-bottom: 6px; }
.cr-live-summary-head h3 { margin: 0; font-size: 13px; }
.cr-live-summary-head .cr-ghost { margin-left: auto; }
.cr-live-summary-body p { margin: 0 0 6px; font-size: 12.5px; line-height: 1.7; color: var(--text-primary); }
.cr-live-summary-body ul { margin: 0; padding-left: 18px; font-size: 12px; line-height: 1.75; color: var(--text-secondary); }
.cr-live-keywords { display: flex; gap: 5px; flex-wrap: wrap; margin-top: 7px; }
.cr-processing { max-width: 560px; text-align: center; display: flex; flex-direction: column; align-items: center; gap: 8px; }
.cr-spinner { width: 34px; height: 34px; border-radius: 50%; border: 3px solid color-mix(in srgb, var(--brand) 20%, transparent); border-top-color: var(--brand); animation: cr-spin .9s linear infinite; }
@keyframes cr-spin { to { transform: rotate(360deg); } }
.cr-result-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 12px; margin-bottom: 14px; }
.cr-result-head h2 { margin: 0 0 5px; font-size: 20px; }
.cr-result-actions { display: flex; gap: 8px; flex-wrap: wrap; justify-content: flex-end; }
.cr-transcript { margin: 0 0 16px; padding: 10px 14px; border: 1px solid var(--line-soft); border-radius: 14px; background: color-mix(in srgb, var(--surface, #fff) 3%, transparent); }
.cr-transcript summary { cursor: pointer; font-size: 12.5px; font-weight: 600; color: var(--text-primary); }
.cr-transcript summary .cr-muted { margin-left: 4px; font-weight: 400; }
.cr-tr-list { margin-top: 10px; max-height: 320px; overflow: auto; }
.cr-tr-row { display: flex; align-items: flex-start; gap: 10px; padding: 7px 0; border-top: 1px solid color-mix(in srgb, var(--line-soft) 55%, transparent); }
.cr-tr-row:first-child { border-top: 0; }
.cr-tr-time { flex-shrink: 0; width: 44px; font-family: ui-monospace, monospace; font-size: 11px; color: var(--brand); }
.cr-tr-text { flex: 1; min-width: 0; font-size: 12.5px; line-height: 1.65; color: var(--text-secondary); word-break: break-word; }
.cr-video { margin-bottom: 16px; border-radius: 14px; overflow: hidden; border: 1px solid var(--line-soft); background: #000; }
.cr-video video { width: 100%; max-height: 460px; display: block; }
.cr-video .cr-muted { padding: 7px 12px; margin: 0; background: rgba(0,0,0,.3); }
.cr-summary-main { margin: 0 0 14px; padding: 13px 15px; border-radius: 13px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 3.5%, transparent); font-size: 13px; line-height: 1.8; color: var(--text-primary); }
.cr-chapters { display: flex; flex-direction: column; gap: 6px; margin-bottom: 12px; }
.cr-chapter { display: flex; align-items: baseline; gap: 8px; flex-wrap: wrap; font-size: 12px; color: var(--text-secondary); }
.cr-chapter b { color: var(--text-primary); font-size: 12.5px; }
.cr-todos { margin-bottom: 14px; padding: 11px 13px; border-radius: 12px; border: 1px dashed color-mix(in srgb, var(--brand) 35%, var(--line-soft)); background: color-mix(in srgb, var(--brand) 4%, transparent); }
.cr-todo { font-size: 12px; line-height: 1.8; color: var(--text-secondary); }
.cr-outline { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 16px; }
.cr-outline-title { font-size: 12px; color: var(--text-secondary); margin-right: 4px; }
.cr-chip { font-size: 11px; color: var(--text-secondary); border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 4%, transparent); border-radius: 999px; padding: 4px 10px; }
.cr-note { border: 1px solid var(--line-soft); border-radius: 16px; background: color-mix(in srgb, var(--surface, #fff) 3.5%, transparent); backdrop-filter: blur(18px); padding: 16px; margin-bottom: 14px; }
.cr-note-head { display: flex; align-items: center; gap: 9px; margin-bottom: 10px; }
.cr-page-no { font-size: 10px; color: var(--brand); border: 1px solid color-mix(in srgb, var(--brand) 40%, transparent); background: color-mix(in srgb, var(--brand) 10%, transparent); border-radius: 999px; padding: 3px 8px; white-space: nowrap; }
.cr-note-head h3 { margin: 0; font-size: 15px; flex: 1; }
.cr-note-body { display: grid; grid-template-columns: minmax(0, .9fr) minmax(0, 1.1fr); gap: 14px; }
.cr-slide { border-radius: 10px; overflow: hidden; background: #000; align-self: start; }
.cr-slide img { width: 100%; display: block; object-fit: contain; }
.cr-summary { margin: 0 0 9px; font-size: 13px; line-height: 1.7; color: var(--text-primary); }
.cr-points { margin: 0; padding: 0; list-style: none; display: flex; flex-direction: column; gap: 6px; }
.cr-points li { display: flex; align-items: flex-start; gap: 8px; font-size: 12.5px; line-height: 1.65; color: var(--text-secondary); }
.cr-anchor { flex-shrink: 0; border: none; background: color-mix(in srgb, var(--brand) 10%, transparent); color: var(--brand); border-radius: 6px; padding: 2px 6px; font-family: ui-monospace, monospace; font-size: 10px; cursor: pointer; }
.cr-uncertain { flex-shrink: 0; font-size: 9.5px; color: #e6a23c; border: 1px solid rgba(230,162,60,.35); border-radius: 999px; padding: 1px 6px; }
.cr-terms { margin-top: 10px; display: flex; flex-direction: column; gap: 4px; font-size: 11.5px; color: var(--text-secondary); }
.cr-term b { color: var(--text-primary); }
.cr-questions { margin-top: 10px; border-top: 1px dashed var(--line-soft); padding-top: 8px; }
.cr-q-title { display: block; font-size: 11px; color: var(--brand); margin-bottom: 4px; }
.cr-q { font-size: 12px; line-height: 1.7; color: var(--text-secondary); }
.cr-empty { padding: 30px; text-align: center; color: var(--text-muted); font-size: 13px; }
@media (max-width: 760px) {
  .cr-page { padding: 18px 14px 60px; }
  .cr-head { flex-direction: column; gap: 8px; }
  .cr-record-grid, .cr-note-body { grid-template-columns: 1fr; }
  .cr-privacy { align-self: flex-start; }
}
</style>
