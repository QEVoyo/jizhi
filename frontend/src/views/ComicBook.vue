<template>
  <div class="comic-book">
    <div class="cb-topbar">
      <button class="cb-back" @click="$router.push('/comic-square')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M15 18l-6-6 6-6"/></svg>
        漫画书库
      </button>
      <div class="cb-head">
        <h1>{{ series?.title || '考纲漫画书' }}</h1>
        <p v-if="series">{{ series.syllabus_name }} · {{ series.chapter_count }} 章 / {{ series.section_count }} 节</p>
      </div>
      <button class="cb-refresh" @click="reload">刷新</button>
    </div>

    <div v-if="loading" class="cb-state">
      <span class="cb-spinner"></span>
      <p>正在打开这本书…</p>
    </div>

    <div v-else-if="errorMsg" class="cb-state">
      <h2>这本书打不开</h2>
      <p>{{ errorMsg }}</p>
      <button class="cb-btn primary" @click="reload">重试</button>
    </div>

    <template v-else-if="series">
      <section class="cb-hero">
        <img v-if="series.cover_url" class="cb-hero-bg" :src="series.cover_url" alt="" />
        <div class="cb-hero-shade"></div>
        <div class="cb-hero-inner">
          <img v-if="series.cover_url" class="cb-cover" :src="series.cover_url" :alt="series.title" />
          <div class="cb-hero-text">
            <span class="cb-kicker">{{ series.syllabus_name }} · 考纲漫画书</span>
            <h2>{{ series.title }}</h2>
            <p v-if="series.subtitle" class="cb-sub">{{ series.subtitle }}</p>
            <p class="cb-synopsis">{{ series.synopsis || series.story_goal }}</p>
            <div class="cb-tags">
              <span>{{ styleName }}</span>
              <span>{{ angleName }}</span>
              <span>{{ series.section_count || 0 }} 节</span>
              <span>已生成 {{ series.ready_sections || 0 }} 节</span>
            </div>
            <div class="cb-hero-actions">
              <button class="cb-btn primary" :disabled="!continueSection" @click="read(continueSection)">
                {{ continueSection ? '继续阅读' : '暂无已生成章节' }}
              </button>
              <button class="cb-btn" @click="reload">刷新进度</button>
            </div>
          </div>
        </div>
      </section>

      <div class="cb-progress">
        <i :style="{ width: progress + '%' }"></i>
      </div>

      <section v-if="prologue" class="cb-prologue">
        <div class="cb-prologue-head">
          <span class="cb-ch-no">序章</span>
          <h3>{{ prologue.title }}</h3>
          <span class="cb-prologue-p">{{ prologue.summary }}</span>
        </div>
        <div v-for="sec in (prologue.sections || [])" :key="sec.id" class="cb-section-row">
          <div class="cb-sec-main">
            <span class="cb-sec-no">0</span>
            <div>
              <div class="cb-sec-title">{{ sec.title }}</div>
              <div class="cb-sec-kps">{{ sec.summary }}</div>
            </div>
          </div>
          <div class="cb-sec-side">
            <span class="cb-sec-status" :class="'st-' + sec.status">{{ sectionStatus(sec) }}</span>
            <button
              class="cb-sec-btn" :class="{ primary: sec.status === 'ready' }"
              :disabled="busy[sec.id] || sec.status === 'generating'"
              @click="sectionAction(sec)"
            >{{ busy[sec.id] ? '排队中…' : actionLabel(sec) }}</button>
          </div>
        </div>
      </section>

      <section class="cb-toc">
        <div class="cb-toc-head">
          <h2>目录</h2>
          <span>{{ chapters.length }} 章 · {{ series.section_count || 0 }} 节</span>
        </div>

        <article v-for="ch in chapters" :key="ch.id" class="cb-chapter">
          <header class="cb-chapter-head">
            <div class="cb-chapter-title">
              <span class="cb-ch-no">第 {{ ch.chapter_no }} 章</span>
              <h3>{{ ch.title }}</h3>
              <p>{{ ch.summary }}</p>
            </div>
            <div class="cb-chapter-meta">
              <span>{{ ch.ready_sections || 0 }} / {{ ch.section_count || 0 }} 节</span>
              <i><b :style="{ width: chapterProgress(ch) + '%' }"></b></i>
            </div>
          </header>

          <div class="cb-sections">
            <div v-for="sec in (ch.sections || [])" :key="sec.id" class="cb-section-row">
              <div class="cb-sec-main">
                <span class="cb-sec-no">{{ sec.section_no }}</span>
                <div>
                  <div class="cb-sec-title">{{ sec.title }}</div>
                  <div class="cb-sec-kps">{{ kpNames(sec) }}</div>
                </div>
              </div>
              <div class="cb-sec-side">
                <span class="cb-sec-status" :class="'st-' + sec.status">{{ sectionStatus(sec) }}</span>
                <button
                  class="cb-sec-btn" :class="{ primary: sec.status === 'ready' }"
                  :disabled="busy[sec.id] || sec.status === 'generating'"
                  @click="sectionAction(sec)"
                >{{ busy[sec.id] ? '排队中…' : actionLabel(sec) }}</button>
              </div>
            </div>
          </div>
        </article>
      </section>

      <p class="cb-foot">
        知识点只在旁白里讲解；角色对白负责故事。章节点开再生成，每章共用一张模糊底图。
      </p>
    </template>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ensureSection, getSeriesDetail, recordSeriesView, retrySection } from '@/api/comicSeries'

const route = useRoute()
const router = useRouter()

const series = ref(null)
const loading = ref(true)
const errorMsg = ref('')
const busy = ref({})
let pollTimer = null
let viewRecorded = false

const STYLE_NAMES = {
  jp_school: '日系校园', ligne_claire: '法式清晰线', cn_ink: '国风水墨',
  kr_webtoon: '韩式条漫', picture_book: '暖色绘本', american: '美漫英雄',
  pixel: '像素漫画', whiteboard: '简笔白板',
}
const ANGLE_NAMES = {
  story: '故事引入', concept: '概念拆解', pitfall: '易错对比',
  example: '例题演示', mnemonic: '记忆口诀', exam: '考试视角',
}
const styleName = computed(() => STYLE_NAMES[series.value?.style] || series.value?.style || '画风')
const angleName = computed(() => ANGLE_NAMES[series.value?.angle] || series.value?.angle || '故事')

const chapters = computed(() => (series.value?.chapters || []).filter(c => c.chapter_no > 0))
const prologue = computed(() => (series.value?.chapters || []).find(c => c.chapter_no === 0) || null)
const allSections = computed(() => (series.value?.chapters || []).flatMap(c => c.sections || []))
const continueSection = computed(() => {
  const ordered = [...(prologue.value?.sections || []), ...chapters.value.flatMap(c => c.sections || [])]
  return ordered.find(s => s.status === 'ready') || null
})
const progress = computed(() => {
  const total = Math.max(1, series.value?.section_count || 0)
  return Math.min(100, Math.round((series.value?.ready_sections || 0) / total * 100))
})

function chapterProgress(ch) {
  return Math.min(100, Math.round((ch.ready_sections || 0) / Math.max(1, ch.section_count || 0) * 100))
}
function sectionStatus(sec) {
  return { ready: '可阅读', generating: '生成中', failed: '失败', pending: '待生成' }[sec.status] || sec.status
}
function actionLabel(sec) {
  if (sec.status === 'ready') return '阅读'
  if (sec.status === 'failed') return '重试'
  if (sec.status === 'generating') return '生成中…'
  return '生成本节'
}
function kpNames(sec) {
  const names = (sec.knowledge_points || []).map(k => k.name).filter(Boolean)
  if (!names.length) return '序章 / 过渡'
  return names.slice(0, 2).join(' · ') + (names.length > 2 ? ` +${names.length - 2}` : '')
}

async function load(showLoading = true) {
  if (showLoading) loading.value = true
  errorMsg.value = ''
  try {
    const data = await getSeriesDetail(route.params.id)
    if (!data) {
      errorMsg.value = '这本漫画书不存在'
      return
    }
    series.value = data
    document.title = `${data.title || '考纲漫画书'} · 漫画书库`
    if (!viewRecorded) {
      viewRecorded = true
      recordSeriesView(data.id)
    }
    maybePoll()
  } catch (e) {
    errorMsg.value = e?.response?.status === 404
      ? '这本漫画书不存在'
      : (e?.response?.data?.detail || '加载失败，请检查网络后重试')
  } finally {
    loading.value = false
  }
}

function maybePoll() {
  const generating = allSections.value.some(s => s.status === 'generating')
  const prologueWarming = (prologue.value?.sections || []).some(
    s => s.status === 'pending' && !(series.value?.ready_sections || 0),
  )
  if (generating || prologueWarming) startPoll()
  else stopPoll()
}
function startPoll() {
  if (pollTimer) return
  pollTimer = setInterval(() => {
    if (!document.hidden) load(false)
  }, 5000)
}
function stopPoll() {
  if (pollTimer) { clearInterval(pollTimer); pollTimer = null }
}

async function sectionAction(sec) {
  if (busy.value[sec.id]) return
  if (sec.status === 'ready') {
    read(sec)
    return
  }
  busy.value = { ...busy.value, [sec.id]: true }
  try {
    if (sec.status === 'failed') {
      await retrySection(sec.id)
      ElMessage.success('已重新排队')
    } else {
      await ensureSection(sec.id)
      ElMessage.success('已排队，正在生成这一节')
    }
    await load(false)
    startPoll()
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '排产失败，请稍后重试')
  } finally {
    const next = { ...busy.value }
    delete next[sec.id]
    busy.value = next
  }
}

function read(sec) {
  if (!sec) return
  if (sec.status !== 'ready') {
    sectionAction(sec)
    return
  }
  router.push(`/comic/section/${sec.id}`)
}

function reload() {
  load(false)
}

onMounted(() => load(true))
onBeforeUnmount(() => {
  stopPoll()
  document.title = '基智 · 多智能体学习平台'
})
</script>

<style scoped>
.comic-book {
  min-height: 100vh; background:
    radial-gradient(1100px 460px at 50% -8%, rgba(129,140,248,.12), transparent 60%),
    #0b0a0d;
  color: #f7e9c8; padding-bottom: 70px;
}
.cb-topbar {
  position: sticky; top: 0; z-index: 20;
  display: flex; align-items: center; gap: 16px;
  padding: 12px max(16px, calc((100vw - 980px) / 2)) 11px;
  background: rgba(10,9,12,.78); backdrop-filter: blur(14px);
  border-bottom: 1px solid rgba(255,255,255,.07);
}
.cb-back {
  display: inline-flex; align-items: center; gap: 5px; flex-shrink: 0;
  background: transparent; border: 1px solid rgba(255,255,255,.12); border-radius: 8px;
  color: #c8b98f; font-family: inherit; font-size: 12px; padding: 6px 10px; cursor: pointer;
}
.cb-back:hover { color: #f0c450; border-color: rgba(240,196,80,.4); }
.cb-back svg { width: 14px; height: 14px; }
.cb-head h1 { margin: 0; font-size: 15px; color: #f7e9c8; }
.cb-head p { margin: 2px 0 0; font-size: 10.5px; color: #a99a78; }
.cb-refresh {
  margin-left: auto; border: 1px solid rgba(240,196,80,.3); background: rgba(240,196,80,.07);
  color: #f0c450; border-radius: 8px; padding: 6px 10px; font-family: inherit; font-size: 11px; cursor: pointer;
}
.cb-state { min-height: 70vh; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 10px; text-align: center; padding: 80px 20px; }
.cb-state h2 { margin: 0; font-size: 20px; }
.cb-state p { margin: 0; color: #c8b98f; font-size: 12.5px; line-height: 1.7; }
.cb-spinner { width: 30px; height: 30px; border-radius: 50%; border: 2px solid rgba(240,196,80,.2); border-top-color: #f0c450; animation: cb-spin .9s linear infinite; }
@keyframes cb-spin { to { transform: rotate(360deg); } }

.cb-hero {
  position: relative; max-width: 980px; margin: 22px auto 0; overflow: hidden;
  border-radius: 18px; border: 1px solid rgba(255,255,255,.08);
}
.cb-hero-bg {
  position: absolute; inset: -30px; width: calc(100% + 60px); height: calc(100% + 60px);
  object-fit: cover; filter: blur(26px) brightness(.45) saturate(.9); transform: scale(1.08);
}
.cb-hero-shade {
  position: absolute; inset: 0;
  background:
    linear-gradient(180deg, rgba(11,10,13,.25) 0%, rgba(11,10,13,.65) 55%, #0b0a0d 100%),
    radial-gradient(110% 90% at 50% 0%, transparent 35%, rgba(11,10,13,.55) 100%);
}
.cb-hero-inner {
  position: relative; z-index: 2; display: flex; gap: 24px; align-items: flex-end;
  padding: 34px 34px 28px;
}
.cb-cover {
  width: 190px; aspect-ratio: 3 / 4; object-fit: cover; border-radius: 12px; flex-shrink: 0;
  border: 1px solid rgba(255,255,255,.16); box-shadow: 0 18px 50px rgba(0,0,0,.55);
}
.cb-hero-text { min-width: 0; padding-bottom: 4px; }
.cb-kicker {
  display: inline-block; font-size: 10.5px; letter-spacing: 1.5px; color: #f0c450;
  border: 1px solid rgba(240,196,80,.32); border-radius: 999px; padding: 3px 10px;
  background: rgba(240,196,80,.06);
}
.cb-hero-text h2 { margin: 12px 0 4px; font-size: 30px; letter-spacing: .5px; text-shadow: 0 2px 18px rgba(0,0,0,.65); }
.cb-sub { margin: 0 0 6px; font-size: 14px; color: #e9dcc0; }
.cb-synopsis { margin: 0; max-width: 640px; font-size: 12.5px; line-height: 1.75; color: #c8b98f; text-shadow: 0 1px 10px rgba(0,0,0,.6); }
.cb-tags { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 12px; }
.cb-tags span {
  font-size: 10px; color: #c8b98f; border: 1px solid rgba(255,255,255,.12);
  background: rgba(255,255,255,.04); border-radius: 999px; padding: 3px 8px;
}
.cb-hero-actions { display: flex; gap: 8px; margin-top: 14px; flex-wrap: wrap; }
.cb-btn {
  border: 1px solid rgba(255,255,255,.14); background: rgba(255,255,255,.04);
  color: #c8b98f; border-radius: 9px; padding: 8px 15px; font-family: inherit; font-size: 12px; cursor: pointer;
}
.cb-btn:hover { color: #f7e9c8; border-color: rgba(240,196,80,.4); }
.cb-btn.primary { color: #f0c450; border-color: rgba(240,196,80,.45); background: rgba(240,196,80,.1); font-weight: 700; }
.cb-btn:disabled { opacity: .5; cursor: not-allowed; }

.cb-progress { max-width: 980px; height: 4px; margin: 12px auto 0; background: rgba(255,255,255,.06); border-radius: 2px; overflow: hidden; }
.cb-progress i { display: block; height: 100%; background: linear-gradient(90deg, #818cf8, #f0c450); border-radius: 2px; }

.cb-prologue, .cb-toc { max-width: 980px; margin: 22px auto 0; }
.cb-prologue {
  padding: 16px 18px; border: 1px solid rgba(240,196,80,.22); border-radius: 14px;
  background: linear-gradient(160deg, rgba(240,196,80,.07), rgba(16,14,19,.4));
}
.cb-prologue-head { display: flex; align-items: baseline; gap: 10px; flex-wrap: wrap; margin-bottom: 8px; }
.cb-prologue-head h3 { margin: 0; font-size: 18px; }
.cb-prologue-p { font-size: 11.5px; color: #a99a78; }
.cb-toc-head { display: flex; align-items: baseline; gap: 12px; margin: 0 2px 10px; }
.cb-toc-head h2 { margin: 0; font-size: 20px; }
.cb-toc-head span { font-size: 11px; color: #8f8268; }
.cb-chapter {
  margin-bottom: 16px; border: 1px solid rgba(255,255,255,.09); border-radius: 14px;
  background: linear-gradient(160deg, #151219, #100e13); overflow: hidden;
}
.cb-chapter-head {
  display: flex; justify-content: space-between; gap: 16px; padding: 16px 18px 12px;
  border-bottom: 1px solid rgba(255,255,255,.06);
}
.cb-chapter-title { min-width: 0; }
.cb-chapter-title h3 { margin: 6px 0 4px; font-size: 18px; }
.cb-chapter-title p { margin: 0; font-size: 11.5px; line-height: 1.7; color: #a99a78; }
.cb-ch-no { font-size: 10px; letter-spacing: 1px; color: #f0c450; border: 1px solid rgba(240,196,80,.3); background: rgba(240,196,80,.07); border-radius: 999px; padding: 2px 8px; }
.cb-chapter-meta { flex-shrink: 0; text-align: right; font-size: 10.5px; color: #8f8268; }
.cb-chapter-meta i { display: block; width: 120px; height: 4px; background: rgba(255,255,255,.08); border-radius: 2px; margin-top: 7px; overflow: hidden; }
.cb-chapter-meta b { display: block; height: 100%; background: linear-gradient(90deg, #818cf8, #f0c450); border-radius: 2px; }
.cb-sections { padding: 6px 10px 10px; }
.cb-section-row {
  display: flex; align-items: center; justify-content: space-between; gap: 14px;
  padding: 9px 8px; border-bottom: 1px dashed rgba(255,255,255,.06);
}
.cb-section-row:last-child { border-bottom: none; }
.cb-sec-main { display: flex; align-items: flex-start; gap: 10px; min-width: 0; }
.cb-sec-no {
  flex-shrink: 0; width: 22px; height: 22px; border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  border: 1px solid rgba(240,196,80,.26); color: #f0c450; font-size: 10px;
}
.cb-sec-title { font-size: 13px; font-weight: 600; color: #f0e6cf; }
.cb-sec-kps { margin-top: 2px; font-size: 10.5px; color: #8f8268; line-height: 1.5; }
.cb-sec-side { display: flex; align-items: center; gap: 8px; flex-shrink: 0; }
.cb-sec-status { font-size: 10px; color: #8f8268; }
.cb-sec-status.st-ready { color: #7ee2a8; }
.cb-sec-status.st-generating { color: #f0c450; }
.cb-sec-status.st-failed { color: #ff8a78; }
.cb-sec-btn {
  border: 1px solid rgba(255,255,255,.13); background: rgba(255,255,255,.04);
  color: #c8b98f; border-radius: 8px; padding: 5px 10px; font-family: inherit; font-size: 11px; cursor: pointer;
}
.cb-sec-btn:hover:not(:disabled) { border-color: rgba(240,196,80,.42); color: #f7e9c8; }
.cb-sec-btn.primary { color: #f0c450; border-color: rgba(240,196,80,.4); background: rgba(240,196,80,.09); font-weight: 700; }
.cb-sec-btn:disabled { opacity: .5; cursor: not-allowed; }

.cb-foot { max-width: 980px; margin: 26px auto 0; text-align: center; font-size: 10.5px; color: #7d725c; line-height: 1.8; }

@media (max-width: 720px) {
  .cb-hero-inner { flex-direction: column; align-items: flex-start; padding: 24px 18px 20px; }
  .cb-cover { width: 130px; }
  .cb-hero-text h2 { font-size: 24px; }
  .cb-chapter-head { flex-direction: column; }
  .cb-chapter-meta { text-align: left; }
  .cb-section-row { align-items: flex-start; }
  .cb-sec-side { flex-direction: column; align-items: flex-end; }
}
</style>
