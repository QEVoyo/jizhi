<template>
  <div class="share-page">
    <div class="share-bg"></div>

    <header class="share-nav">
      <a class="share-brand" href="/login">
        <img src="/logo.png" alt="基智" />
        <span>基智</span>
      </a>
      <span class="share-nav-tip">来自好友的分享</span>
    </header>

    <main class="share-main">
      <div v-if="loading" class="share-skeleton">
        <div class="sk sk-type"></div>
        <div class="sk sk-title"></div>
        <div class="sk sk-line"></div>
        <div class="sk sk-box"></div>
        <div class="sk sk-box short"></div>
      </div>

      <div v-else-if="error" class="share-error">
        <div class="share-error-mark">!</div>
        <h1>这个分享打不开</h1>
        <p>{{ error }}</p>
        <a class="share-btn primary" href="/login">了解基智</a>
      </div>

      <template v-else-if="data">
        <div class="share-head">
          <span class="share-type">{{ typeLabel }}</span>
          <h1>{{ data.title }}</h1>
          <p class="share-meta">{{ typeDescription }}</p>
        </div>

        <div v-if="isWeChat" class="share-wechat">
          微信内不能直接安装 Android 包：点右上角「···」→ 在浏览器中打开，再点下载。
        </div>

        <section class="share-body">
          <ShareQuestion
            v-if="data.type === 'question'"
            :question="data.content"
          />

          <template v-else-if="data.type === 'question_set'">
            <div class="share-set-meta">
              共 {{ data.content.question_count || 0 }} 道题
              <span v-if="data.content.shown_count < data.content.question_count">
                · 展示前 {{ data.content.shown_count }} 道
              </span>
              <span v-if="data.content.description"> · {{ data.content.description }}</span>
            </div>
            <div class="share-q-list">
              <ShareQuestion
                v-for="(q, i) in data.content.questions || []"
                :key="q.id || i"
                :question="q"
                compact
              />
            </div>
            <p v-if="!(data.content.questions || []).length" class="share-empty">
              题集里暂时没有可展示的题目。
            </p>
          </template>

          <template v-else-if="data.type === 'comic_book' || data.type === 'comic_section'">
            <div v-if="comicStatus !== 'ready' && !comicPages.length" class="share-wait">
              漫画师还在画这一话，完成后再打开这个链接就能看。
            </div>
            <template v-else>
              <div class="share-comic-meta">
                <span v-if="data.content.series_title">{{ data.content.series_title }}</span>
                <span v-if="data.content.chapter_title"> · {{ data.content.chapter_title }}</span>
                <span> · {{ comicPages.length }} 页</span>
              </div>

              <div class="share-comic">
                <div v-for="page in comicPages" :key="page.page" class="comic-page">
                  <div class="comic-page-head">
                    <span v-if="page.beat" class="comic-beat">{{ beatLabel(page.beat) }}</span>
                    <span class="comic-page-idx">第 {{ page.page }} 页 / {{ comicPages.length }}</span>
                  </div>
                  <div
                    v-for="(row, ri) in pageRows(page)"
                    :key="ri"
                    class="comic-row"
                    :class="{ split: row.length > 1 }"
                  >
                    <div
                      v-for="pi in row"
                      :key="pi"
                      class="comic-panel"
                      :style="panelStyle(page.panels && page.panels[pi])"
                    >
                      <img
                        v-if="page.panels && page.panels[pi] && page.panels[pi].image_url"
                        :src="page.panels[pi].image_url"
                        alt=""
                        loading="lazy"
                      />
                      <div v-else class="comic-panel-empty">画面生成中</div>
                      <div
                        v-for="(b, bi) in (page.panels && page.panels[pi] && page.panels[pi].bubbles) || []"
                        :key="bi"
                        class="comic-bubble"
                        :class="b.type || 'speech'"
                        :style="bubbleStyle(b)"
                      >
                        <span
                          v-if="b.name && b.type !== 'caption' && b.type !== 'sfx'"
                          class="comic-speaker"
                          :style="{ color: b.color || '#3556d8' }"
                        >{{ b.name }}</span>
                        <span>{{ b.text }}</span>
                      </div>
                    </div>
                  </div>
                </div>
              </div>

              <div v-if="cardPoints.length || cardQuestions.length" class="share-card">
                <h2>{{ data.content.knowledge_card?.title || '本话知识卡' }}</h2>
                <ul v-if="cardPoints.length" class="share-points">
                  <li v-for="(p, i) in cardPoints" :key="i">{{ p }}</li>
                </ul>
                <div v-if="cardQuestions.length" class="share-quiz">
                  <h3>自测 · {{ cardQuestions.length }} 题</h3>
                  <ShareQuestion
                    v-for="(q, i) in cardQuestions"
                    :key="i"
                    :question="cardQuestion(q)"
                    compact
                  />
                </div>
              </div>
            </template>
          </template>

          <template v-else-if="data.type === 'video'">
            <div
              v-if="data.content.status === 'ready' && data.content.audio_url"
              class="share-video"
            >
              <VideoLessonPlayer :video="data.content" :autoplay="false" />
            </div>
            <div v-else class="share-wait">
              视频还在生成，稍后再打开这个链接。
            </div>
            <div v-if="data.content.script_text" class="share-script">
              <h2>讲稿</h2>
              <p>{{ data.content.script_text }}</p>
            </div>
          </template>

          <template v-else-if="data.type === 'classroom_note'">
            <div class="share-note">
              <p class="share-note-summary">{{ data.content.summary }}</p>
              <div v-if="noteOutline.length" class="share-chips">
                <span v-for="(o, i) in noteOutline" :key="i">{{ o }}</span>
              </div>
              <div v-if="noteKps.length" class="share-card">
                <h2>本课知识点</h2>
                <div class="share-kps">
                  <span v-for="(k, i) in noteKps" :key="i">{{ k }}</span>
                </div>
              </div>
              <div v-if="noteTodos.length" class="share-card">
                <h2>课后待办</h2>
                <ol class="share-todos">
                  <li v-for="(t, i) in noteTodos" :key="i">{{ t }}</li>
                </ol>
              </div>
              <p class="share-note-tip">
                只分享笔记摘要，不含录音、转写原文与现场照片。
              </p>
            </div>
          </template>
        </section>
      </template>
    </main>

    <footer class="share-cta">
      <div class="share-cta-text">
        <b>在基智里继续学</b>
        <span>笔记、题库、漫画与学习计划都在 App 里</span>
      </div>
      <div class="share-cta-actions">
        <a class="share-btn primary" :href="androidUrl">下载 Android 版</a>
        <a class="share-btn" :href="windowsUrl">Windows 版</a>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute } from 'vue-router'
import ShareQuestion from '@/components/ShareQuestion.vue'
import VideoLessonPlayer from '@/components/VideoLessonPlayer.vue'
import { getShare, recordShareView } from '@/api/share'

const route = useRoute()
const loading = ref(true)
const error = ref('')
const data = ref(null)
let robotsMeta = null
let previousRobots = ''

const API_BASE = 'https://api.jizhi-learn.com'
const FALLBACK_ANDROID = `${API_BASE}/download/JIZHI-android.apk`
const FALLBACK_WINDOWS = `${API_BASE}/download/JIZHI-app.zip`

const ua = navigator.userAgent || ''
const isWeChat = /MicroMessenger/i.test(ua)

const TYPE_LABELS = {
  question: '题目分享',
  question_set: '题集分享',
  comic_book: '漫画分享',
  comic_section: '漫画分享',
  video: '视频分享',
  classroom_note: '课堂笔记分享',
}

const TYPE_DESCRIPTIONS = {
  question: '来自基智题库的一道题；先作答，再看解析。',
  question_set: '一组按知识点整理的练习；可逐题作答与查看解析。',
  comic_book: '知识点漫画；画面与对白分开渲染，可逐页阅读。',
  comic_section: '考纲漫画的一节；可逐页阅读。',
  video: '知识点讲解；可播放音轨与查看讲稿。',
  classroom_note: '课堂笔记摘要；不含录音与转写原文。',
}

const typeLabel = computed(() => TYPE_LABELS[data.value?.type] || '基智分享')
const typeDescription = computed(
  () => TYPE_DESCRIPTIONS[data.value?.type] || '来自基智的一份学习内容。',
)

const androidUrl = computed(() => data.value?.app?.android || FALLBACK_ANDROID)
const windowsUrl = computed(() => data.value?.app?.windows || FALLBACK_WINDOWS)

const comicPages = computed(() => {
  const pages = data.value?.content?.pages
  return Array.isArray(pages) ? pages : []
})
const comicStatus = computed(() => String(data.value?.content?.status || ''))

const cardPoints = computed(() => {
  const points = data.value?.content?.knowledge_card?.points
  return Array.isArray(points) ? points.map(p => String(p)) : []
})
const cardQuestions = computed(() => {
  const questions = data.value?.content?.knowledge_card?.questions
  return Array.isArray(questions) ? questions : []
})

const noteOutline = computed(() => {
  const list = data.value?.content?.outline
  return Array.isArray(list) ? list.map(o => String(o)) : []
})
const noteKps = computed(() => {
  const list = data.value?.content?.knowledge_points
  if (!Array.isArray(list)) return []
  return list
    .map(k => (typeof k === 'string' ? k : k?.name))
    .filter(Boolean)
    .map(k => String(k))
})
const noteTodos = computed(() => {
  const list = data.value?.content?.todos
  return Array.isArray(list) ? list.map(t => String(t)) : []
})

onMounted(async () => {
  // 分享页可能是课堂笔记摘要，不让搜索引擎收录。
  robotsMeta = document.querySelector('meta[name="robots"]')
  if (robotsMeta) {
    previousRobots = robotsMeta.getAttribute('content') || ''
    robotsMeta.setAttribute('content', 'noindex, nofollow')
  } else {
    robotsMeta = document.createElement('meta')
    robotsMeta.setAttribute('name', 'robots')
    robotsMeta.setAttribute('content', 'noindex, nofollow')
    robotsMeta.dataset.jzShare = '1'
    document.head.appendChild(robotsMeta)
  }

  try {
    data.value = await getShare(route.params.token)
    document.title = `${data.value.title || '分享'} · 基智`
    recordShareView(route.params.token)
  } catch (e) {
    error.value =
      e?.response?.status === 404
        ? '这个分享已失效，或链接不完整。'
        : '网络不太好，请稍后再试。'
  } finally {
    loading.value = false
  }
})

onBeforeUnmount(() => {
  if (!robotsMeta) return
  if (robotsMeta.dataset.jzShare === '1') {
    robotsMeta.remove()
  } else {
    robotsMeta.setAttribute('content', previousRobots)
  }
  robotsMeta = null
})

function pageRows(page) {
  if (Array.isArray(page?.rows) && page.rows.length) return page.rows
  const panels = Array.isArray(page?.panels) ? page.panels : []
  return panels.map((_, i) => [i])
}

function panelStyle(panel) {
  const w = Number(panel?.w) || 4
  const h = Number(panel?.h) || 3
  return { aspectRatio: `${w} / ${h}` }
}

function bubbleStyle(bubble) {
  const box = bubble?.box || {}
  const x = Number(box.x)
  const y = Number(box.y)
  const w = Number(box.w)
  return {
    left: `${(Number.isFinite(x) ? x : 0.04) * 100}%`,
    top: `${(Number.isFinite(y) ? y : 0.04) * 100}%`,
    width: `${(Number.isFinite(w) ? w : 0.44) * 100}%`,
  }
}

function cardQuestion(q) {
  const answerRaw = q?.answer
  const answer =
    typeof answerRaw === 'number'
      ? String.fromCharCode(65 + answerRaw)
      : String(answerRaw ?? '')
  return {
    question_type: 'choice',
    title: q?.q || '',
    options: q?.options || [],
    answer,
    explanation: q?.explain || '',
  }
}

const BEAT_LABELS = {
  hook: '钩子',
  setup: '建立',
  attempt: '尝试',
  explain: '讲解',
  detail: '细节',
  example: '例题',
  pitfall: '易错',
  transfer: '迁移',
  mnemonic: '口诀',
  recap: '收束',
}

function beatLabel(beat) {
  return BEAT_LABELS[beat] || beat
}
</script>

<style scoped>
.share-page {
  --s-bg: #0b1020;
  --s-text: #eef3ff;
  --s-text2: #c3cde6;
  --s-text3: #8c98b8;
  --s-brand: #8ab4ff;
  --s-brand2: #3b82f6;
  --s-brand3: #6366f1;
  --s-glass: rgba(255, 255, 255, 0.085);
  --s-glass2: rgba(255, 255, 255, 0.045);
  --s-line: rgba(255, 255, 255, 0.1);
  --s-ok: #4ade80;
  --s-warn: #fbbf24;
  --s-danger: #f87171;
  min-height: 100vh;
  position: relative;
  padding-bottom: 126px;
  color: var(--s-text);
  font-family: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif;
  overflow-x: hidden;
  background: var(--s-bg);
}
.share-page ::selection {
  background: rgba(59, 130, 246, 0.45);
  color: #fff;
}
.share-page::-webkit-scrollbar {
  width: 10px;
}
.share-page::-webkit-scrollbar-thumb {
  background: rgba(255, 255, 255, 0.14);
  border-radius: 10px;
}
.share-bg {
  position: fixed;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background:
    radial-gradient(58% 48% at 86% -8%, rgba(99, 102, 241, 0.42), transparent 64%),
    radial-gradient(45% 40% at 2% 108%, rgba(56, 189, 248, 0.22), transparent 62%),
    radial-gradient(42% 36% at 48% 8%, rgba(168, 139, 250, 0.18), transparent 66%),
    radial-gradient(30% 30% at 18% 42%, rgba(244, 114, 182, 0.08), transparent 70%),
    linear-gradient(180deg, #121b30 0%, #0b1020 48%, #070b14 100%);
}
.share-bg::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.026) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.026) 1px, transparent 1px);
  background-size: 46px 46px;
  mask-image: radial-gradient(72% 58% at 50% 26%, #000 0%, transparent 78%);
  -webkit-mask-image: radial-gradient(72% 58% at 50% 26%, #000 0%, transparent 78%);
}
.share-bg::after {
  content: "";
  position: absolute;
  inset: 0;
  background:
    radial-gradient(75% 60% at 50% 0%, transparent 40%, rgba(0, 0, 0, 0.28) 100%),
    linear-gradient(180deg, transparent 60%, rgba(0, 0, 0, 0.35) 100%);
}
.share-page > :not(.share-bg) {
  position: relative;
  z-index: 1;
}
.share-nav {
  position: sticky;
  top: 0;
  z-index: 30;
  max-width: 920px;
  margin: 0 auto;
  padding: 16px 22px 12px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: linear-gradient(180deg, rgba(10, 15, 30, 0.72), rgba(10, 15, 30, 0.28));
  backdrop-filter: blur(26px) saturate(1.4);
  -webkit-backdrop-filter: blur(26px) saturate(1.4);
  border-bottom: 1px solid rgba(255, 255, 255, 0.07);
}
.share-brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  text-decoration: none;
  color: var(--s-text);
  font-weight: 800;
  font-size: 17px;
  letter-spacing: 1.5px;
}
.share-brand img {
  width: 36px;
  height: 36px;
  object-fit: contain;
  filter: drop-shadow(0 6px 18px rgba(59, 130, 246, 0.42));
}
.share-nav-tip {
  font-size: 12px;
  color: var(--s-text3);
  letter-spacing: 0.5px;
}
.share-main {
  max-width: 880px;
  margin: 0 auto;
  padding: 16px 22px 34px;
  animation: share-rise 0.55s cubic-bezier(0.2, 0.8, 0.2, 1) both;
}
@keyframes share-rise {
  from {
    opacity: 0;
    transform: translateY(14px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}
.share-head {
  text-align: center;
  padding: 22px 8px 20px;
}
.share-type {
  display: inline-block;
  font-size: 11.5px;
  font-weight: 700;
  letter-spacing: 1px;
  color: #b9d2ff;
  background: rgba(138, 180, 255, 0.12);
  border: 1px solid rgba(138, 180, 255, 0.26);
  border-radius: 999px;
  padding: 6px 14px;
  margin-bottom: 12px;
  box-shadow: 0 0 28px rgba(59, 130, 246, 0.18);
}
.share-head h1 {
  margin: 0 0 9px;
  font-size: clamp(23px, 5vw, 33px);
  line-height: 1.35;
  font-weight: 800;
  letter-spacing: 0.4px;
  color: #f6f9ff;
  text-shadow: 0 14px 46px rgba(59, 130, 246, 0.22);
}
.share-meta {
  margin: 0;
  font-size: 13px;
  color: var(--s-text3);
}
.share-wechat {
  margin: 0 auto 16px;
  max-width: 740px;
  padding: 12px 16px;
  border-radius: 14px;
  background: rgba(251, 191, 36, 0.09);
  border: 1px solid rgba(251, 191, 36, 0.22);
  color: #f5cf72;
  font-size: 12.5px;
  line-height: 1.6;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.08);
}
.share-body {
  max-width: 780px;
  margin: 0 auto;
}
.share-skeleton {
  max-width: 740px;
  margin: 36px auto;
  display: grid;
  gap: 13px;
}
.sk {
  border-radius: 14px;
  background: linear-gradient(90deg, rgba(255, 255, 255, 0.055) 25%, rgba(255, 255, 255, 0.12) 37%, rgba(255, 255, 255, 0.055) 63%);
  background-size: 400% 100%;
  animation: sk 1.3s ease infinite;
}
.sk-type { width: 112px; height: 26px; border-radius: 999px; }
.sk-title { width: 68%; height: 36px; }
.sk-line { width: 44%; height: 16px; }
.sk-box { height: 128px; }
.sk-box.short { height: 86px; }
@keyframes sk {
  0% { background-position: 100% 50%; }
  100% { background-position: 0 50%; }
}
.share-error {
  max-width: 540px;
  margin: 78px auto;
  text-align: center;
  padding: 32px 24px;
  border-radius: 24px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.1), rgba(255, 255, 255, 0.035));
  border: 1px solid rgba(255, 255, 255, 0.1);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.12), 0 28px 70px rgba(0, 0, 0, 0.36);
  backdrop-filter: blur(26px) saturate(1.35);
  -webkit-backdrop-filter: blur(26px) saturate(1.35);
}
.share-error-mark {
  width: 48px;
  height: 48px;
  margin: 0 auto 15px;
  border-radius: 50%;
  background: rgba(248, 113, 113, 0.12);
  border: 1px solid rgba(248, 113, 113, 0.28);
  color: #ff9d9d;
  font-size: 24px;
  font-weight: 800;
  line-height: 46px;
  box-shadow: 0 0 28px rgba(248, 113, 113, 0.16);
}
.share-error h1 {
  margin: 0 0 8px;
  font-size: 21px;
  color: var(--s-text);
}
.share-error p {
  margin: 0 0 20px;
  font-size: 13.5px;
  color: var(--s-text3);
  line-height: 1.7;
}
.share-set-meta {
  margin: 0 0 13px;
  font-size: 12.5px;
  color: var(--s-text3);
}
.share-q-list {
  display: grid;
  gap: 14px;
}
.share-empty {
  padding: 26px;
  text-align: center;
  font-size: 13px;
  color: var(--s-text3);
}
.share-wait {
  padding: 50px 22px;
  text-align: center;
  font-size: 14px;
  color: var(--s-text2);
  border-radius: 24px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.085), rgba(255, 255, 255, 0.03));
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1), 0 24px 60px rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(24px) saturate(1.3);
  -webkit-backdrop-filter: blur(24px) saturate(1.3);
}
.share-comic-meta {
  margin: 0 0 13px;
  font-size: 12.5px;
  color: var(--s-text3);
}
.share-comic {
  display: grid;
  gap: 18px;
}
.comic-page {
  padding: 11px;
  border-radius: 24px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.095), rgba(255, 255, 255, 0.03));
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.11), 0 28px 64px rgba(0, 0, 0, 0.32);
  backdrop-filter: blur(24px) saturate(1.3);
  -webkit-backdrop-filter: blur(24px) saturate(1.3);
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}
.comic-page:hover {
  transform: translateY(-2px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.13), 0 34px 76px rgba(0, 0, 0, 0.38);
}
.comic-page-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 3px 5px 9px;
  font-size: 11px;
  color: var(--s-text3);
}
.comic-beat {
  padding: 2px 9px;
  border-radius: 999px;
  background: rgba(138, 180, 255, 0.12);
  border: 1px solid rgba(138, 180, 255, 0.2);
  color: #b9d2ff;
  font-weight: 600;
}
.comic-row {
  display: flex;
  gap: 5px;
  margin-bottom: 5px;
}
.comic-row:last-child {
  margin-bottom: 0;
}
.comic-panel {
  position: relative;
  flex: 1;
  min-width: 0;
  overflow: hidden;
  border-radius: 12px;
  background: rgba(255, 255, 255, 0.045);
}
.comic-panel img {
  display: block;
  width: 100%;
  height: 100%;
  object-fit: contain;
}
.comic-panel-empty {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  font-size: 11px;
  color: var(--s-text3);
}
.comic-bubble {
  position: absolute;
  z-index: 2;
  padding: 5px 8px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid rgba(10, 16, 32, 0.55);
  font-size: clamp(8px, 1.8vw, 12px);
  line-height: 1.3;
  color: #121a2c;
  font-weight: 600;
  word-break: break-word;
  box-shadow: 0 6px 18px rgba(0, 0, 0, 0.25);
}
.comic-bubble.caption {
  background: rgba(255, 247, 218, 0.96);
  border-radius: 4px;
  font-weight: 500;
}
.comic-bubble.shout {
  background: #fff3b0;
  font-weight: 800;
}
.comic-bubble.thought {
  border-style: dashed;
  border-radius: 999px;
}
.comic-bubble.sfx {
  background: transparent;
  border: 0;
  box-shadow: none;
  color: #fff;
  font-size: clamp(12px, 3vw, 22px);
  font-weight: 900;
  text-shadow: 1px 2px 5px rgba(0, 0, 0, 0.8);
  text-align: center;
}
.comic-speaker {
  display: block;
  font-size: 0.72em;
  font-weight: 800;
  margin-bottom: 1px;
}
.share-card {
  margin-top: 18px;
  padding: 20px;
  border-radius: 24px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.09), rgba(255, 255, 255, 0.03));
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.11), 0 24px 60px rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(24px) saturate(1.3);
  -webkit-backdrop-filter: blur(24px) saturate(1.3);
}
.share-card h2 {
  margin: 0 0 11px;
  font-size: 17px;
  color: var(--s-text);
}
.share-card h3 {
  margin: 17px 0 11px;
  font-size: 13.5px;
  color: var(--s-text2);
}
.share-points {
  margin: 0;
  padding-left: 20px;
  font-size: 13.5px;
  line-height: 1.85;
  color: var(--s-text2);
}
.share-quiz {
  display: grid;
  gap: 11px;
}
.share-script {
  margin-top: 18px;
  padding: 20px;
  border-radius: 24px;
  background: linear-gradient(150deg, rgba(255, 255, 255, 0.09), rgba(255, 255, 255, 0.03));
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.11), 0 24px 60px rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(24px) saturate(1.3);
  -webkit-backdrop-filter: blur(24px) saturate(1.3);
}
.share-script h2 {
  margin: 0 0 9px;
  font-size: 16px;
  color: var(--s-text);
}
.share-script p {
  margin: 0;
  font-size: 13.5px;
  line-height: 1.9;
  color: var(--s-text2);
  white-space: pre-wrap;
}
.share-video {
  border-radius: 24px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.04);
  border: 1px solid rgba(255, 255, 255, 0.09);
  box-shadow: 0 28px 70px rgba(0, 0, 0, 0.35);
}
.share-note-summary {
  margin: 0 0 18px;
  font-size: 16.5px;
  line-height: 1.9;
  color: #f2f6ff;
  white-space: pre-wrap;
  text-shadow: 0 8px 30px rgba(59, 130, 246, 0.12);
}
.share-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 16px;
}
.share-chips span,
.share-kps span {
  font-size: 12px;
  padding: 6px 11px;
  border-radius: 999px;
  background: rgba(138, 180, 255, 0.11);
  border: 1px solid rgba(138, 180, 255, 0.2);
  color: #b9d2ff;
}
.share-kps {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.share-todos {
  margin: 0;
  padding-left: 20px;
  font-size: 13.5px;
  line-height: 1.85;
  color: var(--s-text2);
}
.share-note-tip {
  margin: 18px 0 0;
  font-size: 11.5px;
  color: var(--s-text3);
}
.share-cta {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 40;
  display: flex;
  align-items: center;
  gap: 18px;
  flex-wrap: wrap;
  justify-content: space-between;
  padding: 13px max(22px, calc((100vw - 880px) / 2));
  background: linear-gradient(180deg, rgba(10, 15, 30, 0.62), rgba(7, 10, 20, 0.9));
  border-top: 1px solid rgba(255, 255, 255, 0.08);
  backdrop-filter: blur(28px) saturate(1.4);
  -webkit-backdrop-filter: blur(28px) saturate(1.4);
  box-shadow: 0 -20px 50px rgba(0, 0, 0, 0.28);
}
.share-cta-text {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}
.share-cta-text b {
  font-size: 14px;
  color: var(--s-text);
  letter-spacing: 0.3px;
}
.share-cta-text span {
  font-size: 11.5px;
  color: var(--s-text3);
}
.share-cta-actions {
  display: flex;
  gap: 9px;
  flex-wrap: wrap;
}
.share-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 11px 18px;
  border-radius: 13px;
  border: 1px solid rgba(255, 255, 255, 0.12);
  background: rgba(255, 255, 255, 0.06);
  color: var(--s-text);
  font-size: 13px;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  backdrop-filter: blur(18px);
  -webkit-backdrop-filter: blur(18px);
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.1);
  transition: transform 0.18s ease, filter 0.18s ease, box-shadow 0.18s ease;
}
.share-btn.primary {
  background: linear-gradient(135deg, #4f8dff, #3b82f6 52%, #6366f1);
  border-color: rgba(255, 255, 255, 0.2);
  color: #fff;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.3), 0 12px 30px rgba(59, 130, 246, 0.35);
}
.share-btn:hover {
  transform: translateY(-1px);
  filter: brightness(1.06);
}
.share-btn:active {
  transform: translateY(0) scale(0.99);
}
@media (max-width: 640px) {
  .share-main {
    padding: 10px 15px 26px;
  }
  .share-nav {
    padding: 13px 17px 10px;
  }
  .share-nav-tip {
    display: none;
  }
  .share-head {
    padding: 18px 4px 16px;
  }
  .share-cta {
    padding: 11px 15px calc(11px + env(safe-area-inset-bottom));
    gap: 10px;
  }
  .share-cta-text span {
    display: none;
  }
  .share-cta-actions {
    width: 100%;
  }
  .share-cta-actions .share-btn {
    flex: 1;
    padding: 12px 10px;
  }
  .share-page {
    padding-bottom: 138px;
  }
  .comic-page,
  .share-card,
  .share-script,
  .share-wait {
    border-radius: 20px;
  }
}

/* ===== 弹性布局（2026-12-11）：组件随容器拉伸 / 收缩，不靠固定宽度 ===== */
.share-page,
.share-page *,
.share-page *::before,
.share-page *::after {
  box-sizing: border-box;
}
.share-main {
  width: min(880px, calc(100% - 44px));
  max-width: none;
}
.share-body {
  width: min(100%, 780px);
  max-width: none;
}
.share-skeleton {
  width: min(740px, calc(100% - 30px));
  max-width: none;
}
.share-wechat,
.share-error {
  width: min(740px, calc(100% - 30px));
  max-width: none;
}
.share-error {
  width: min(540px, calc(100% - 30px));
}
.share-wait,
.share-card,
.share-script,
.share-note-summary,
.comic-page,
.sq {
  width: 100%;
  min-width: 0;
}
.share-head h1,
.share-note-summary,
.share-script p,
.share-points,
.share-todos,
.sq-stem,
.sq-answer,
.sq-option span {
  overflow-wrap: anywhere;
}
.share-q-list {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 340px), 1fr));
}
.share-cta-actions {
  flex: 1 1 auto;
}
.share-cta-actions .share-btn {
  flex: 1 1 150px;
  min-height: 44px;
}
.share-btn {
  min-height: 42px;
}
.sq-option {
  min-height: 46px;
}
.sq-option span {
  min-width: 0;
}
.comic-row {
  min-width: 0;
}
.comic-panel {
  flex: 1 1 0;
  min-width: 0;
}
.comic-bubble {
  max-width: calc(100% - 10px);
  overflow-wrap: anywhere;
}
.share-chips span,
.share-kps span {
  max-width: 100%;
  overflow-wrap: anywhere;
}
@media (min-width: 900px) {
  .share-main {
    width: min(980px, calc(100% - 64px));
  }
  .share-body {
    width: min(860px, 100%);
  }
}
@media (max-width: 520px) {
  .share-main {
    width: calc(100% - 28px);
    padding-inline: 0;
  }
  .share-nav {
    padding-inline: 15px;
  }
  .share-cta-actions {
    flex-direction: column;
  }
  .share-cta-actions .share-btn {
    flex: 1 1 auto;
    width: 100%;
  }
  .share-q-list {
    grid-template-columns: 1fr;
  }
}


/* 弹性动效：轻微回弹，不做夸张弹簧 */
@keyframes share-rise {
  0% { opacity: 0; transform: translateY(18px) scale(0.985); }
  68% { opacity: 1; transform: translateY(-2px) scale(1.002); }
  100% { opacity: 1; transform: translateY(0) scale(1); }
}
.share-main {
  animation: share-rise 0.62s cubic-bezier(0.22, 1.15, 0.36, 1) both;
}
.share-btn,
.sq-option,
.sq-reveal {
  transition-timing-function: cubic-bezier(0.22, 1.1, 0.36, 1);
}
.share-btn:active,
.sq-reveal:active {
  transform: translateY(0) scale(0.97);
}
.sq-option:active:not(:disabled) {
  transform: scale(0.99);
}

</style>
