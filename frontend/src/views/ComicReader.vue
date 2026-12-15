<template>
  <div class="comic-reader">
    <div v-if="backdropUrl" class="cr-backdrop" :style="{ backgroundImage: `url(${backdropUrl})` }"></div>
    <div v-if="backdropUrl" class="cr-backdrop-shade"></div>
    <div class="cr-topbar" :class="{ compact: scrolled }">
      <button class="cr-back" @click="goBack">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6"/></svg>
        {{ isSectionMode ? '返回书目' : '漫画库' }}
      </button>
      <div class="cr-head">
        <h1>{{ book?.title || book?.knowledge_name || '知识漫画' }}</h1>
        <p v-if="book">
          <template v-if="isSectionMode">{{ book.book_title }} · {{ book.chapter_title }}</template>
          <template v-else>{{ book.knowledge_name }}</template>
          <span v-if="book.page_count"> · {{ book.page_count }} 页</span>
          <span v-if="book.style"> · {{ styleName }}</span>
        </p>
      </div>
      <button
        class="cr-export"
        :disabled="exportingPdf || book?.status !== 'ready'"
        @click="exportPdf"
      >{{ exportingPdf ? `导出中… ${exportDone}/${exportTotal}` : '导出 PDF' }}</button>
      <div class="cr-progress"><i :style="{ width: progress + '%' }"></i></div>
    </div>

    <div v-if="loading" class="cr-state">
      <span class="cr-spinner"></span>
      <p>正在打开这一话…</p>
    </div>

    <div v-else-if="errorMsg" class="cr-state">
      <h2>这一话打不开</h2>
      <p>{{ errorMsg }}</p>
      <div class="cr-state-actions">
        <button class="cr-btn" @click="load(true)">重试</button>
        <button class="cr-btn primary" @click="goBack">返回漫画库</button>
      </div>
    </div>

    <div v-else-if="book && (book.status === 'generating' || book.status === 'pending')" class="cr-state cr-wait">
      <div class="cr-wait-art">
        <span></span><span></span><span></span>
      </div>
      <h2>正在画这一话…</h2>
      <p>{{ waited }} 秒 · {{ book.page_count || (isSectionMode ? 5 : 10) }} 页大约需要 {{ isSectionMode ? '2–5' : '6–12' }} 分钟，可以先离开再回来</p>
      <div class="cr-state-actions">
        <button class="cr-btn" @click="load(false)">刷新</button>
        <button class="cr-btn primary" @click="goBack">先去别处</button>
      </div>
    </div>

    <div v-else-if="book && book.status === 'failed'" class="cr-state">
      <h2>这一话没画成</h2>
      <p class="cr-error-text">{{ book.error || '生成失败，请稍后重试' }}</p>
      <div class="cr-state-actions">
        <button class="cr-btn primary" :disabled="retrying" @click="retry">{{ retrying ? '重新排队…' : '重试' }}</button>
        <button class="cr-btn" @click="goBack">返回漫画库</button>
      </div>
    </div>

    <div v-else-if="book" ref="readerBodyRef" class="cr-body">
      <div class="cr-intro" :class="{ 'has-cover': !!book.cover_url }">
        <img v-if="book.cover_url" class="cr-cover" :src="book.cover_url" alt="" />
        <div v-if="book.cover_url" class="cr-cover-shade"></div>
        <div class="cr-intro-inner">
          <div class="cr-kicker">{{ isSectionMode ? (book.section_kind === 'prologue' ? '序章' : '考纲漫画') : '知识漫画' }}</div>
          <h2>{{ book.title || book.knowledge_name }}</h2>
          <p>{{ book.script?.logline || book.summary || book.knowledge_name }}</p>
          <div class="cr-tags">
            <span v-if="isSectionMode">{{ book.chapter_title }}</span>
            <span>{{ styleName }}</span>
            <span v-if="!isSectionMode">{{ layoutName }}</span>
            <span>{{ angleName }}</span>
            <span>{{ pages.length }} 页 / {{ panelCount }} 格</span>
            <span>约 {{ readingMinutes }} 分钟</span>
            <span>点气泡朗读</span>
          </div>
        </div>
      </div>

      <section
        v-for="page in pages" :key="page.page"
        class="cr-page" :data-page="page.page"
      >
        <div class="cr-page-head">
          <span v-if="page.beat" class="cr-beat">{{ beatName(page.beat) }}</span>
          <span class="cr-page-idx">第 {{ page.page }} 页 / {{ pages.length }}</span>
        </div>
        <div
          v-for="(row, ri) in page.rows" :key="ri"
          class="cr-row" :class="{ split: row.length > 1 }"
        >
          <div
            v-for="pi in row" :key="pi"
            class="cr-panel" :style="panelStyle(page.panels[pi], pi)"
          >
            <img
              :src="page.panels[pi].image_url"
              :alt="page.panels[pi].scene || '漫画分镜'"
              loading="lazy"
            />
            <span v-if="page.panels[pi].placeholder" class="cr-placeholder">占位图 · 可重试</span>
            <div
              v-for="(b, bi) in page.panels[pi].bubbles" :key="bi"
              class="cr-bubble"
              :class="[b.type, 'tail-' + b.tail, { playing: playingKey === bubbleKey(page.page, pi, bi) }]"
              :style="bubbleStyle(b, bi)"
              @click="speak(b, page.page, pi, bi)"
            >
              <span
                v-if="b.type !== 'caption' && b.type !== 'sfx'"
                class="cr-speaker" :style="{ color: b.color }"
              >{{ b.name }}</span>
              <span class="cr-text">{{ b.text }}</span>
            </div>
          </div>
        </div>
        <div class="cr-page-num">{{ page.page }}</div>
      </section>

      <section v-if="points.length || questions.length" class="cr-card">
        <div class="cr-kicker">本话知识卡</div>
        <h2>{{ book.knowledge_card?.title || book.knowledge_name }}</h2>
        <ul class="cr-points">
          <li v-for="(p, i) in points" :key="i">{{ p }}</li>
        </ul>

        <div v-if="questions.length" class="cr-quiz">
          <h3>自测 · {{ questions.length }} 题</h3>
          <div class="cr-score">
            <span>已答 {{ answeredCount }} / {{ questions.length }}</span>
            <b v-if="answeredCount === questions.length">答对 {{ correctCount }} 题</b>
            <span v-else>点选项即时判对错</span>
          </div>
          <div v-for="(qq, qi) in questions" :key="qi" class="cr-q">
            <p class="cr-q-title">{{ qi + 1 }}. {{ qq.q }}</p>
            <div class="cr-options">
              <button
                v-for="(o, oi) in qq.options" :key="oi"
                class="cr-option"
                :class="{
                  correct: answered[qi] != null && oi === qq.answer,
                  wrong: answered[qi] === oi && oi !== qq.answer,
                }"
                :disabled="answered[qi] != null"
                @click="answer(qi, oi)"
              >
                <b>{{ 'ABCD'[oi] }}</b><span>{{ o }}</span>
              </button>
            </div>
            <p v-if="answered[qi] != null" class="cr-explain">
              {{ answered[qi] === qq.answer ? '答对了。' : '再看一眼：' }}{{ qq.explain }}
            </p>
          </div>
        </div>

        <div class="cr-actions">
          <button class="cr-btn" @click="goBack">{{ isSectionMode ? '返回书目' : '返回漫画库' }}</button>
          <button class="cr-btn" :disabled="exportingPdf" @click="exportPdf">{{ exportingPdf ? `导出中… ${exportDone}/${exportTotal}` : '导出 PDF' }}</button>
          <button v-if="!isSectionMode" class="cr-btn primary" @click="openGenAgain">再生成一本</button>
        </div>
      </section>

      <p class="cr-foot">
        本话由 AI 生成 · 画面不含文字 · 气泡/对白单独渲染 · 点任意气泡可朗读
      </p>
    </div>
  </div>
</template>

<script setup>
import { computed, nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { comicTTS, getComicBook, recordComicView, retryComic } from '@/api/comic'
import { getSectionDetail, recordSectionView, retrySection } from '@/api/comicSeries'

const route = useRoute()
const router = useRouter()

const book = ref(null)
const loading = ref(true)
const errorMsg = ref('')
const retrying = ref(false)
const progress = ref(0)
const scrolled = ref(false)
const playingKey = ref('')
const answered = ref([])
const waited = ref(0)
const readerBodyRef = ref(null)
const exportingPdf = ref(false)
const exportDone = ref(0)
const exportTotal = ref(0)

const ttsCache = new Map()
let audioEl = null
let pollTimer = null
let waitedTimer = null
let viewRecorded = false
let prefetched = false
let revealObserver = null

const isSectionMode = computed(() => route.name === 'ComicSectionReader')
const backdropUrl = computed(() => book.value?.backdrop_url || '')
const pages = computed(() => Array.isArray(book.value?.pages) ? book.value.pages : [])
const points = computed(() => book.value?.knowledge_card?.points || [])
const questions = computed(() => book.value?.knowledge_card?.questions || [])
const panelCount = computed(() => pages.value.reduce((n, p) => n + (p.panels?.length || 0), 0))
const readingMinutes = computed(() => Math.max(3, Math.round(pages.value.length * 0.55 + questions.value.length * 0.6)))
const answeredCount = computed(() => answered.value.filter(v => v != null).length)
const correctCount = computed(() => questions.value.reduce(
  (n, q, i) => n + (answered.value[i] === q.answer ? 1 : 0), 0,
))

const STYLE_NAMES = {
  jp_school: '日系校园', ligne_claire: '法式清晰线', cn_ink: '国风水墨',
  kr_webtoon: '韩式条漫', picture_book: '暖色绘本', american: '美漫英雄',
  pixel: '像素漫画', whiteboard: '简笔白板',
}
const LAYOUT_NAMES = {
  L1: '四格起承转合', L2: '大建立+双反应', L3: '问题-尝试-失败-提示-成功',
  L4: '全宽揭示', L5: '左右分屏对比', L6: '图解插入', auto: '自动节奏',
}
const ANGLE_NAMES = {
  story: '故事引入', concept: '概念拆解', pitfall: '易错对比',
  example: '例题演示', mnemonic: '记忆口诀', exam: '考试视角',
}
const BEAT_NAMES = {
  hook: '钩子', setup: '情境', attempt: '尝试', explain: '讲解', detail: '细节',
  example: '例题', pitfall: '易错', transfer: '变式', mnemonic: '口诀', recap: '收束',
}

const styleName = computed(() => STYLE_NAMES[book.value?.style] || book.value?.style || '画风')
const layoutName = computed(() => LAYOUT_NAMES[book.value?.layout] || book.value?.layout || '排版')
const angleName = computed(() => ANGLE_NAMES[book.value?.angle] || book.value?.angle || '讲解')
function beatName(key) {
  return BEAT_NAMES[key] || ''
}

async function load(showLoading = true) {
  if (showLoading) loading.value = true
  errorMsg.value = ''
  try {
    if (isSectionMode.value) {
      const data = await getSectionDetail(route.params.id)
      if (!data) {
        errorMsg.value = '这一节不存在或已被删除'
        stopPoll()
        return
      }
      const s = data.series || {}
      const c = data.chapter || {}
      book.value = {
        id: data.id,
        title: data.title || '这一节',
        knowledge_name: s.title || s.syllabus_name || '考纲漫画书',
        book_title: s.title || s.syllabus_name || '',
        chapter_title: c.title || '',
        section_title: data.title || '',
        section_kind: data.kind || 'section',
        series_id: s.id || '',
        summary: data.summary || '',
        status: data.status || 'pending',
        error: data.error || '',
        page_count: data.page_count || (data.pages || []).length,
        style: s.style || '',
        layout: 'auto',
        angle: s.angle || '',
        pages: data.pages || [],
        script: data.script || {},
        knowledge_card: data.knowledge_card || {},
        cover_url: data.cover_url || c.backdrop_url || s.cover_url || '',
        backdrop_url: c.backdrop_url || '',
      }
      document.title = `${data.title || '漫画节'} · ${s.title || '考纲漫画书'}`
      if (data.status === 'ready') {
        stopPoll()
        if (!viewRecorded) {
          viewRecorded = true
          recordSectionView(data.id)
        }
        prefetchTTS()
        nextTick(() => setupReveal())
      } else if (data.status === 'generating' || data.status === 'pending') {
        startPoll()
      } else {
        stopPoll()
      }
      return
    }

    const data = await getComicBook(route.params.id)
    if (!data) {
      errorMsg.value = '漫画不存在或已被删除'
      stopPoll()
      return
    }
    book.value = data
    document.title = `${data.title || data.knowledge_name || '知识漫画'} · 漫画库`
    if (data.status === 'ready') {
      stopPoll()
      if (!viewRecorded) {
        viewRecorded = true
        recordComicView(data.id)
      }
      prefetchTTS()
      nextTick(() => setupReveal())
    } else if (data.status === 'generating') {
      startPoll()
    } else {
      stopPoll()
    }
  } catch (e) {
    // 轮询期间的瞬时网络错误不要打断「生成中」页面；下一次轮询会自己恢复
    if (!showLoading && (book.value?.status === 'generating' || book.value?.status === 'pending')) {
      console.warn('[comic] poll failed, keep waiting:', e)
    } else if (e?.response?.status === 404) {
      errorMsg.value = '内容不存在或已被删除'
    } else {
      errorMsg.value = e?.response?.data?.detail || '加载失败，请检查网络后重试'
    }
  } finally {
    loading.value = false
  }
}

function startPoll() {
  if (pollTimer) return
  waited.value = 0
  waitedTimer = setInterval(() => { waited.value += 1 }, 1000)
  pollTimer = setInterval(() => {
    if (document.hidden) return
    load(false)
  }, 5000)
}
function stopPoll() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
  if (waitedTimer) { clearInterval(waitedTimer); waitedTimer = null }
}

async function retry() {
  if (retrying.value || !book.value) return
  retrying.value = true
  try {
    if (isSectionMode.value) await retrySection(book.value.id)
    else await retryComic(book.value.id)
    await load(false)
    startPoll()
  } catch (e) {
    errorMsg.value = e?.response?.data?.detail || '重试失败'
  } finally {
    retrying.value = false
  }
}

function panelStyle(p, index = 0) {
  const w = Number(p?.w) || 1024
  const h = Number(p?.h) || 768
  return { aspectRatio: `${w} / ${h}`, '--pi': index }
}

function bubbleStyle(b, index = 0) {
  const box = b?.box || { x: 0.04, y: 0.04, w: 0.44, h: 0.22 }
  const top = Math.max(0, box.y) * 100
  return {
    left: `${Math.max(0, box.x) * 100}%`,
    top: `${top}%`,
    width: `${Math.min(1, Math.max(0.18, box.w)) * 100}%`,
    maxHeight: `${Math.max(18, 100 - top - 1)}%`,
    '--accent': b?.color || '#f0c450',
    '--bi': index,
  }
}

function setupReveal() {
  const root = readerBodyRef.value
  if (!root) return
  if (revealObserver) {
    revealObserver.disconnect()
    revealObserver = null
  }
  const els = root.querySelectorAll('.cr-page')
  if (!els.length) return
  const reduce = typeof window !== 'undefined' && window.matchMedia
    && window.matchMedia('(prefers-reduced-motion: reduce)').matches
  if (reduce || typeof IntersectionObserver === 'undefined') {
    root.classList.remove('reveal-ready')
    els.forEach(el => el.classList.add('in'))
    return
  }
  root.classList.add('reveal-ready')
  revealObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (!entry.isIntersecting) return
      entry.target.classList.add('in')
      revealObserver && revealObserver.unobserve(entry.target)
    })
  }, { threshold: 0.1, rootMargin: '0px 0px -6% 0px' })
  els.forEach(el => revealObserver.observe(el))
}

function bubbleKey(page, panel, bubble) {
  return `${book.value?.id || 'b'}:${page}:${panel}:${bubble}`
}

function stopAudio() {
  if (audioEl) {
    try { audioEl.pause(); audioEl.currentTime = 0 } catch (e) { /* ignore */ }
  }
  if (typeof window !== 'undefined' && window.speechSynthesis) {
    try { window.speechSynthesis.cancel() } catch (e) { /* ignore */ }
  }
  playingKey.value = ''
}

function playAudio(url, b, key) {
  if (!audioEl) audioEl = new Audio()
  audioEl.src = url
  audioEl.onended = () => { if (playingKey.value === key) playingKey.value = '' }
  audioEl.onerror = () => browserSpeak(b, key)
  audioEl.play().catch(() => browserSpeak(b, key))
}

const VOICE_TUNE = {
  warm_female: { pitch: 1.05, rate: 0.95 },
  clear_female: { pitch: 1.16, rate: 1.0 },
  bright_male: { pitch: 0.86, rate: 1.05 },
  narrator: { pitch: 0.95, rate: 0.9 },
}

function browserSpeak(b, key) {
  if (typeof window === 'undefined' || !window.speechSynthesis) {
    playingKey.value = ''
    return
  }
  try {
    const utter = new SpeechSynthesisUtterance(b.text || '')
    utter.lang = 'zh-CN'
    const tune = VOICE_TUNE[b.voice_key] || VOICE_TUNE.narrator
    utter.pitch = tune.pitch
    utter.rate = tune.rate
    utter.onend = () => { if (playingKey.value === key) playingKey.value = '' }
    utter.onerror = () => { if (playingKey.value === key) playingKey.value = '' }
    window.speechSynthesis.speak(utter)
  } catch (e) {
    playingKey.value = ''
  }
}

async function speak(b, page, panel, index) {
  const key = bubbleKey(page, panel, index)
  if (playingKey.value === key) { stopAudio(); return }
  stopAudio()
  playingKey.value = key
  const cached = ttsCache.get(key)
  if (cached) { playAudio(cached, b, key); return }
  try {
    const res = await comicTTS({
      text: b.text,
      voice_key: b.voice_key || 'warm_female',
      emotion: b.emotion || 'neutral',
    })
    if (res?.audio_url) {
      ttsCache.set(key, res.audio_url)
      playAudio(res.audio_url, b, key)
    } else {
      browserSpeak(b, key)
    }
  } catch (e) {
    browserSpeak(b, key)
  }
}

async function prefetchTTS() {
  if (prefetched) return
  prefetched = true
  const jobs = []
  for (const page of pages.value.slice(0, 2)) {
    for (let pi = 0; pi < (page.panels || []).length; pi++) {
      const bubbles = page.panels[pi].bubbles || []
      for (let bi = 0; bi < bubbles.length; bi++) {
        jobs.push({ b: bubbles[bi], key: bubbleKey(page.page, pi, bi) })
        if (jobs.length >= 6) break
      }
      if (jobs.length >= 6) break
    }
    if (jobs.length >= 6) break
  }
  for (const job of jobs) {
    try {
      const res = await comicTTS({
        text: job.b.text,
        voice_key: job.b.voice_key || 'warm_female',
        emotion: job.b.emotion || 'neutral',
      })
      if (res?.audio_url) ttsCache.set(job.key, res.audio_url)
    } catch (e) { /* 预取失败不影响阅读 */ }
  }
}

function answer(qi, oi) {
  if (answered.value[qi] != null) return
  answered.value[qi] = oi
}

function onScroll() {
  const doc = document.documentElement
  const max = Math.max(1, doc.scrollHeight - doc.clientHeight)
  progress.value = Math.min(100, Math.max(0, Math.round((window.scrollY || doc.scrollTop || 0) / max * 100)))
  scrolled.value = (window.scrollY || doc.scrollTop || 0) > 40
}

async function exportPdf() {
  if (exportingPdf.value) return
  if (!book.value || book.value.status !== 'ready') {
    ElMessage.info('这一话还在生成，完成后再导出')
    return
  }
  const root = readerBodyRef.value
  if (!root) return
  exportingPdf.value = true
  // 导出时强制显示所有分镜/气泡，别让入场动画把截图截在半透明状态
  root.classList.add('cr-exporting')
  root.querySelectorAll('.cr-page').forEach(el => el.classList.add('in'))
  let cardActions = null
  let prevActionsDisplay = ''
  try {
    // 大库只在导出时按需加载，避免拖慢阅读器首屏
    const [{ default: html2canvas }, { default: jsPDF }, { withNormalizedColors }, desktop] = await Promise.all([
      import('html2canvas'),
      import('jspdf'),
      import('@/utils/exportColor'),
      import('@/desktop'),
    ])
    // 等所有分镜图解码完成，否则 PDF 里会出现空白格。
    // ⚠️ 分镜图是 loading="lazy"，屏幕外的图不会自己加载；导出前必须强制 eager，
    //    否则这里的 Promise 永远不 resolve（2026-11-23 实际测试：24 张只加载了 7 张）。
    const imgs = Array.from(root.querySelectorAll('.cr-panel img, .cr-cover'))
    await Promise.all(imgs.map(async img => {
      img.loading = 'eager'
      if (img.complete && img.naturalWidth > 0) return
      const src = img.getAttribute('src')
      try {
        img.removeAttribute('src')
        img.setAttribute('src', src || '')
      } catch (e) { /* ignore */ }
      await Promise.race([
        new Promise(resolve => {
          img.addEventListener('load', resolve, { once: true })
          img.addEventListener('error', resolve, { once: true })
        }),
        new Promise(resolve => setTimeout(resolve, 8000)),
      ])
    }))
    // 章级底图：固定画进每一页 PDF；先转成 JPEG，jsPDF 不直接吃 WebP。
    let backdropData = ''
    if (book.value?.backdrop_url) {
      backdropData = await new Promise((resolve) => {
        const img = new Image()
        img.crossOrigin = 'anonymous'
        img.onload = () => {
          try {
            const c = document.createElement('canvas')
            c.width = img.naturalWidth || 1280
            c.height = img.naturalHeight || 720
            c.getContext('2d').drawImage(img, 0, 0, c.width, c.height)
            resolve(c.toDataURL('image/jpeg', 0.86))
          } catch (e) { resolve('') }
        }
        img.onerror = () => resolve('')
        img.src = book.value.backdrop_url
      })
    }
    const sections = []
    const intro = root.querySelector('.cr-intro')
    if (intro) sections.push({ el: intro, cover: true })
    root.querySelectorAll('.cr-page').forEach(el => sections.push({ el, cover: false }))
    const card = root.querySelector('.cr-card')
    if (card) {
      // 知识卡里的「返回/导出/再生成」是阅读器操作，不该出现在 PDF 里
      cardActions = card.querySelector('.cr-actions')
      if (cardActions) {
        prevActionsDisplay = cardActions.style.display
        cardActions.style.display = 'none'
      }
      sections.push({ el: card, cover: false })
    }
    if (!sections.length) throw new Error('没有可导出的内容')
    exportTotal.value = sections.length
    exportDone.value = 0

    const pdf = new jsPDF('p', 'mm', 'a4')
    const pw = pdf.internal.pageSize.getWidth()
    const ph = pdf.internal.pageSize.getHeight()
    const margin = 8
    const cw = pw - margin * 2
    const ch = ph - margin * 2
    let pageNo = 0
    for (let i = 0; i < sections.length; i++) {
      const { el, cover } = sections[i]
      const canvas = await withNormalizedColors(el, () => html2canvas(el, {
        scale: 1.5,
        useCORS: true,
        backgroundColor: backdropData ? null : '#0b0a0d',
        logging: false,
      }))
      let w = cw
      let h = canvas.height * w / canvas.width
      if (h > ch) {
        h = ch
        w = canvas.width * h / canvas.height
      }
      exportDone.value = i + 1
      if (i > 0) pdf.addPage()
      if (backdropData) {
        // 16:9 模糊底图按 cover 铺满 A4，再压一层暗色；每页固定同一张。
        const s = Math.max(pw / 1280, ph / 720)
        pdf.addImage(
          backdropData, 'JPEG',
          (pw - 1280 * s) / 2, (ph - 720 * s) / 2, 1280 * s, 720 * s,
        )
        pdf.setFillColor(11, 10, 13)
        pdf.setGState(pdf.GState({ opacity: 0.72 }))
        pdf.rect(0, 0, pw, ph, 'F')
        pdf.setGState(pdf.GState({ opacity: 1 }))
      } else {
        pdf.setFillColor(11, 10, 13)
        pdf.rect(0, 0, pw, ph, 'F')
      }
      pdf.addImage(
        backdropData ? canvas.toDataURL('image/png') : canvas.toDataURL('image/jpeg', 0.92),
        backdropData ? 'PNG' : 'JPEG',
        margin + (cw - w) / 2, margin + (ch - h) / 2, w, h,
      )
      if (!cover) {
        pageNo += 1
        pdf.setFontSize(9)
        pdf.setTextColor(200, 185, 143)
        pdf.text(String(pageNo), pw - margin, ph - 3.5, { align: 'right' })
      }
    }
    const name = `${book.value.title || book.value.knowledge_name || '知识漫画'}.pdf`
    if (desktop.isDesktop) {
      const ok = await desktop.saveDataUrlNative(pdf.output('dataurlstring'), name)
      ElMessage[ok ? 'success' : 'info'](ok ? 'PDF 已保存' : '已取消保存')
    } else {
      pdf.save(name)
      ElMessage.success('PDF 已导出')
    }
  } catch (e) {
    console.error('[comic] export pdf:', e)
    ElMessage.error('导出 PDF 失败，请稍后重试')
  } finally {
    if (cardActions) cardActions.style.display = prevActionsDisplay
    root.classList.remove('cr-exporting')
    exportingPdf.value = false
    exportDone.value = 0
    exportTotal.value = 0
  }
}

function goBack() {
  if (isSectionMode.value && book.value?.series_id) {
    router.push(`/comic/book/${book.value.series_id}`)
    return
  }
  router.push('/comic-square')
}

function openGenAgain() {
  if (isSectionMode.value && book.value?.series_id) {
    router.push(`/comic/book/${book.value.series_id}`)
    return
  }
  router.push({
    path: '/comic-square',
    query: {
      kp: book.value?.knowledge_key || '',
      name: book.value?.knowledge_name || '',
      subject: book.value?.subject || '',
      gen: '1',
    },
  })
}

onMounted(async () => {
  window.addEventListener('scroll', onScroll, { passive: true })
  await load(true)
  onScroll()
})
onBeforeUnmount(() => {
  window.removeEventListener('scroll', onScroll)
  if (revealObserver) { revealObserver.disconnect(); revealObserver = null }
  stopPoll()
  stopAudio()
  document.title = '基智 · 多智能体学习平台'
})
</script>

<style scoped>
.comic-reader {
  position: relative;
  min-height: 100vh;
  background:
    radial-gradient(1200px 500px at 50% -10%, rgba(129,140,248,.10), transparent 60%),
    #0b0a0d;
  color: #f7e9c8;
  padding-bottom: 1px;
}
.cr-backdrop {
  position: fixed; inset: -60px; z-index: 0; pointer-events: none;
  background-size: cover; background-position: center;
  filter: blur(8px) brightness(.8); opacity: .92;
}
.cr-backdrop-shade {
  position: fixed; inset: 0; z-index: 0; pointer-events: none;
  background: linear-gradient(180deg, rgba(11,10,13,.52) 0%, rgba(11,10,13,.78) 55%, #0b0a0d 100%);
}
.cr-topbar {
  position: fixed; top: 0; left: 0; right: 0; z-index: 40;
  display: flex; align-items: center; gap: 18px;
  padding: 12px max(18px, calc((100vw - 900px) / 2)) 11px;
  background: rgba(10,9,12,.72); backdrop-filter: blur(14px);
  border-bottom: 1px solid rgba(255,255,255,.07);
  transition: padding .2s ease, background .2s ease;
}
.cr-topbar.compact { padding-top: 8px; padding-bottom: 8px; background: rgba(10,9,12,.9); }
.cr-back {
  display: inline-flex; align-items: center; gap: 5px; flex-shrink: 0;
  background: transparent; border: 1px solid rgba(255,255,255,.12); border-radius: 8px;
  color: #c8b98f; font-family: inherit; font-size: 12px; padding: 6px 10px; cursor: pointer;
}
.cr-back:hover { color: #f0c450; border-color: rgba(240,196,80,.4); }
.cr-back svg { width: 14px; height: 14px; }
.cr-head { min-width: 0; }
.cr-head h1 { margin: 0; font-size: 15px; font-weight: 700; color: #f7e9c8; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cr-head p { margin: 2px 0 0; font-size: 10.5px; color: #a99a78; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cr-export {
  margin-left: auto; flex-shrink: 0; white-space: nowrap;
  border: 1px solid rgba(240,196,80,.35); background: rgba(240,196,80,.08);
  color: #f0c450; border-radius: 8px; padding: 6px 10px;
  font-family: inherit; font-size: 11px; font-weight: 700; cursor: pointer;
  transition: all .16s ease;
}
.cr-export:hover:not(:disabled) { background: rgba(240,196,80,.16); border-color: rgba(240,196,80,.55); }
.cr-export:disabled { opacity: .45; cursor: not-allowed; }
.cr-progress { position: absolute; left: 0; right: 0; bottom: -1px; height: 2px; background: rgba(255,255,255,.05); }
.cr-progress i { display: block; height: 100%; width: 0; background: linear-gradient(90deg, #818cf8, #f0c450); transition: width .15s linear; }

.cr-body { position: relative; z-index: 1; max-width: 780px; margin: 0 auto; padding: 88px 14px 70px; }
.cr-intro { position: relative; text-align: center; padding: 18px 12px 26px; }
.cr-intro.has-cover {
  min-height: 320px; display: flex; align-items: flex-end; justify-content: center;
  padding: 120px 18px 26px; overflow: hidden; border-radius: 16px;
  border: 1px solid rgba(255,255,255,.08); margin-bottom: 6px;
}
.cr-cover { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; z-index: 0; }
.cr-cover-shade {
  position: absolute; inset: 0; z-index: 1;
  background:
    linear-gradient(180deg, rgba(11,10,13,.02) 0%, rgba(11,10,13,.45) 52%, #0b0a0d 100%),
    radial-gradient(120% 90% at 50% 0%, transparent 35%, rgba(11,10,13,.55) 100%);
}
.cr-intro-inner { position: relative; z-index: 2; width: 100%; }
.cr-intro.has-cover h2 { text-shadow: 0 2px 18px rgba(0,0,0,.65); }
.cr-intro.has-cover p { text-shadow: 0 1px 10px rgba(0,0,0,.7); }
.cr-kicker {
  display: inline-block; font-size: 10.5px; letter-spacing: 2px; color: #f0c450;
  border: 1px solid rgba(240,196,80,.32); border-radius: 999px; padding: 3px 10px;
  background: rgba(240,196,80,.06);
}
.cr-intro h2 { margin: 12px 0 6px; font-size: 24px; color: #f7e9c8; letter-spacing: .5px; }
.cr-intro p { margin: 0 auto; max-width: 560px; font-size: 12.5px; line-height: 1.7; color: #c8b98f; }
.cr-tags { display: flex; gap: 6px; justify-content: center; flex-wrap: wrap; margin-top: 12px; }
.cr-tags span {
  font-size: 10px; color: #c8b98f; border: 1px solid rgba(255,255,255,.1);
  background: rgba(255,255,255,.035); border-radius: 999px; padding: 3px 8px;
}

.cr-page { margin: 0 0 18px; position: relative; }
.cr-page-head { display: flex; align-items: center; justify-content: space-between; margin: 18px 2px 7px; }
.cr-page:first-of-type .cr-page-head { margin-top: 6px; }
.cr-beat {
  font-size: 10px; letter-spacing: 1px; color: #f0c450;
  border: 1px solid rgba(240,196,80,.3); background: rgba(240,196,80,.07);
  border-radius: 999px; padding: 2px 9px;
}
.cr-page-idx { font-size: 10px; color: #8f8268; font-variant-numeric: tabular-nums; }
.cr-row { display: grid; grid-template-columns: 1fr; gap: 7px; margin-bottom: 7px; }
.cr-row.split { grid-template-columns: 1fr 1fr; }
.cr-panel {
  position: relative; overflow: hidden; border-radius: 10px;
  background: #151219; border: 1px solid rgba(255,255,255,.07);
  container-type: inline-size;
}
.cr-panel img { display: block; width: 100%; height: 100%; object-fit: cover; }
.cr-panel { transition: opacity .45s ease, transform .45s cubic-bezier(.2,.7,.3,1); transition-delay: calc(var(--pi, 0) * 55ms); }
.reveal-ready .cr-page:not(.in) .cr-panel { opacity: 0; transform: translateY(14px); }
.reveal-ready .cr-page.in .cr-panel { opacity: 1; transform: none; }
.reveal-ready .cr-page.in .cr-bubble {
  animation: cr-bubble-in .3s ease backwards;
  animation-delay: calc(var(--bi, 0) * 65ms + 130ms);
}
@keyframes cr-bubble-in {
  from { opacity: 0; transform: translateY(6px) scale(.96); }
  to { opacity: 1; transform: none; }
}
.cr-exporting .cr-page .cr-panel,
.cr-exporting .cr-page .cr-bubble {
  opacity: 1 !important; transform: none !important;
  transition: none !important; animation: none !important;
}
@media (prefers-reduced-motion: reduce) {
  .reveal-ready .cr-page:not(.in) .cr-panel { opacity: 1; transform: none; }
  .reveal-ready .cr-page.in .cr-bubble { animation: none; }
}
.cr-placeholder {
  position: absolute; left: 8px; top: 8px; z-index: 3;
  font-size: 9px; padding: 2px 6px; border-radius: 5px;
  color: #ffb3a6; background: rgba(10,9,12,.72); border: 1px solid rgba(224,80,48,.5);
}
.cr-page-num {
  position: absolute; right: 8px; bottom: 8px; z-index: 3;
  min-width: 22px; height: 22px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  background: rgba(10,9,12,.78); border: 1px solid rgba(240,196,80,.28);
  color: #f0c450; font-size: 10px; font-variant-numeric: tabular-nums;
}

.cr-bubble {
  position: absolute; z-index: 4; box-sizing: border-box;
  background: #fffdf6; color: #1b1712;
  border: 2px solid #1c1814; border-radius: 14px;
  padding: 5px 8px 6px; line-height: 1.35;
  font-weight: 600; cursor: pointer;
  box-shadow: 0 7px 20px rgba(0,0,0,.35);
  transition: transform .16s ease, box-shadow .16s ease;
  font-size: clamp(11px, 2.15cqw, 18px);
  overflow-wrap: anywhere;
}
.cr-bubble:hover { transform: translateY(-2px) scale(1.015); }
.cr-bubble.playing { box-shadow: 0 0 0 3px rgba(240,196,80,.7), 0 0 26px rgba(240,196,80,.35); }
.cr-speaker { display: block; font-size: .72em; font-weight: 800; margin-bottom: 1px; opacity: .92; }
.cr-text { display: block; }
.cr-bubble.caption {
  background: rgba(18,15,12,.88); color: #f7e9c8;
  border-color: rgba(240,196,80,.5); border-radius: 6px;
  font-weight: 500; font-size: clamp(10px, 1.9cqw, 15px);
}
.cr-bubble.thought { border-style: dashed; border-radius: 22px; }
.cr-bubble.whisper { border-style: dashed; font-style: italic; opacity: .93; }
.cr-bubble.shout { border-color: #e05030; color: #7a1c10; font-weight: 800; }
.cr-bubble.sfx {
  background: transparent; border: none; box-shadow: none;
  color: #f0c450; text-shadow: 0 2px 0 #2b1d00, 0 0 14px rgba(240,196,80,.5);
  font-weight: 900; font-size: clamp(18px, 4.2cqw, 34px); text-align: center;
}
.cr-bubble.tail-bottom::after {
  content: ''; position: absolute; left: 50%; bottom: -9px; transform: translateX(-50%);
  border-left: 8px solid transparent; border-right: 8px solid transparent;
  border-top: 10px solid #fffdf6;
}
.cr-bubble.tail-left::after {
  content: ''; position: absolute; left: -9px; top: 42%;
  border-top: 7px solid transparent; border-bottom: 7px solid transparent;
  border-right: 10px solid #fffdf6;
}
.cr-bubble.tail-right::after {
  content: ''; position: absolute; right: -9px; top: 42%;
  border-top: 7px solid transparent; border-bottom: 7px solid transparent;
  border-left: 10px solid #fffdf6;
}
.cr-bubble.caption::after, .cr-bubble.sfx::after, .cr-bubble.tail-none::after { display: none; }
.cr-bubble.thought::after {
  content: ''; position: absolute; left: 50%; bottom: -13px; transform: translateX(-50%);
  width: 7px; height: 7px; border-radius: 50%; background: #fffdf6;
  box-shadow: 10px 7px 0 -1px #fffdf6, 17px 13px 0 -2px #fffdf6;
}

.cr-card {
  margin-top: 28px; padding: 22px 22px 20px;
  border-radius: 16px; border: 1px solid rgba(240,196,80,.22);
  background:
    radial-gradient(600px 200px at 0% 0%, rgba(240,196,80,.08), transparent 60%),
    linear-gradient(160deg, #17131a, #100e13);
}
.cr-card > h2 { margin: 10px 0 12px; font-size: 20px; color: #f7e9c8; }
.cr-points { margin: 0 0 18px; padding-left: 20px; color: #e9dcc0; font-size: 13px; line-height: 1.9; }
.cr-points li::marker { color: #f0c450; }
.cr-quiz { border-top: 1px solid rgba(255,255,255,.08); padding-top: 16px; }
.cr-quiz h3 { margin: 0 0 12px; font-size: 14px; color: #f0c450; }
.cr-score {
  display: flex; justify-content: space-between; align-items: center; gap: 10px;
  margin: -4px 0 12px; padding: 7px 10px;
  border: 1px solid rgba(240,196,80,.16); border-radius: 8px;
  background: rgba(240,196,80,.05); font-size: 11.5px; color: #c8b98f;
}
.cr-score b { color: #f0c450; }
.cr-q { margin-bottom: 16px; }
.cr-q-title { margin: 0 0 8px; font-size: 13px; line-height: 1.65; color: #f0e6cf; }
.cr-options { display: grid; grid-template-columns: 1fr 1fr; gap: 7px; }
.cr-option {
  display: flex; align-items: flex-start; gap: 7px; text-align: left;
  border: 1px solid rgba(255,255,255,.12); border-radius: 9px;
  background: rgba(255,255,255,.03); color: #d9cba9;
  padding: 8px 10px; font-family: inherit; font-size: 12px; line-height: 1.45; cursor: pointer;
  transition: all .16s ease;
}
.cr-option:hover:not(:disabled) { border-color: rgba(240,196,80,.42); color: #f7e9c8; }
.cr-option b { color: #f0c450; flex-shrink: 0; }
.cr-option.correct { border-color: rgba(83,215,105,.65); background: rgba(83,215,105,.1); color: #b9f3c3; }
.cr-option.wrong { border-color: rgba(224,80,48,.6); background: rgba(224,80,48,.1); color: #ffb3a6; }
.cr-option:disabled { cursor: default; }
.cr-explain { margin: 8px 0 0; font-size: 11.5px; line-height: 1.65; color: #c8b98f; }
.cr-actions { display: flex; justify-content: center; gap: 9px; margin-top: 20px; flex-wrap: wrap; }
.cr-btn {
  border: 1px solid rgba(255,255,255,.14); background: rgba(255,255,255,.035);
  color: #c8b98f; border-radius: 9px; padding: 8px 15px; font-family: inherit;
  font-size: 12px; cursor: pointer; transition: all .18s ease;
}
.cr-btn:hover { color: #f7e9c8; border-color: rgba(240,196,80,.4); }
.cr-btn.primary { color: #f0c450; border-color: rgba(240,196,80,.42); background: rgba(240,196,80,.09); font-weight: 700; }
.cr-btn:disabled { opacity: .55; cursor: not-allowed; }
.cr-foot { text-align: center; font-size: 10.5px; color: #7d725c; margin-top: 26px; line-height: 1.7; }

.cr-state {
  position: relative; z-index: 1;
  min-height: 100vh; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 10px; padding: 100px 20px 60px; text-align: center;
}
.cr-state h2 { margin: 6px 0 0; font-size: 20px; color: #f7e9c8; }
.cr-state p { margin: 0; max-width: 480px; font-size: 12.5px; line-height: 1.75; color: #c8b98f; }
.cr-state-actions { display: flex; gap: 9px; margin-top: 12px; flex-wrap: wrap; justify-content: center; }
.cr-error-text { color: #ff9b8a !important; word-break: break-word; }
.cr-spinner {
  width: 30px; height: 30px; border-radius: 50%;
  border: 2px solid rgba(240,196,80,.2); border-top-color: #f0c450;
  animation: cr-spin .9s linear infinite;
}
@keyframes cr-spin { to { transform: rotate(360deg); } }
.cr-wait-art { display: flex; gap: 7px; align-items: flex-end; height: 46px; }
.cr-wait-art span {
  display: block; width: 18px; border-radius: 4px;
  background: linear-gradient(180deg, rgba(129,140,248,.75), rgba(240,196,80,.55));
  animation: cr-bounce 1.1s ease-in-out infinite;
}
.cr-wait-art span:nth-child(1) { height: 22px; animation-delay: 0s; }
.cr-wait-art span:nth-child(2) { height: 38px; animation-delay: .12s; }
.cr-wait-art span:nth-child(3) { height: 28px; animation-delay: .24s; }
@keyframes cr-bounce { 0%, 100% { transform: scaleY(.72); opacity: .7; } 50% { transform: scaleY(1); opacity: 1; } }

@media (max-width: 640px) {
  .cr-body { padding: 80px 7px 50px; }
  .cr-topbar { padding-left: 10px; padding-right: 10px; gap: 9px; }
  .cr-head h1 { font-size: 13px; }
  .cr-export { font-size: 10px; padding: 5px 7px; }
  .cr-intro h2 { font-size: 20px; }
  .cr-intro.has-cover { min-height: 250px; padding: 84px 12px 20px; }
  .cr-page-head { margin: 14px 4px 6px; }
  .cr-page-idx { font-size: 9.5px; }
  .cr-options { grid-template-columns: 1fr; }
  .cr-card { padding: 18px 14px; }
  .cr-row { gap: 5px; margin-bottom: 5px; }
  .cr-bubble { border-width: 1.5px; padding: 4px 6px 5px; }
  .cr-page-num { right: 5px; bottom: 5px; }
}
</style>
