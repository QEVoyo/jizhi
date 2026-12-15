<template>
  <div class="comic-square">
    <div class="cs-topbar">
      <button class="glass-btn back-btn" @click="$router.push('/home')">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <path d="M15 18l-6-6 6-6"/>
        </svg>
        返回主界面
      </button>
      <div class="cs-title-wrap">
        <h1>漫画书库</h1>
        <p>考纲就是一本漫画书 · 序章 / 章 / 节 · 知识点走旁白</p>
      </div>
      <div class="cs-actions">
        <button class="glass-btn" :class="{ spinning: refreshing }" @click="reload">刷新</button>
        <button class="cs-primary" @click="openGen">+ 生成一本漫画书</button>
      </div>
    </div>

    <div class="cs-tabs">
      <button class="on">考纲书架</button>
      <span class="cs-spacer"></span>
      <span class="cs-count">{{ items.length }} 本</span>
    </div>

    <div class="cs-grid">
      <template v-if="loading">
        <div v-for="i in 8" :key="'sk' + i" class="cs-card cs-sk">
          <div class="cs-cover sk"></div>
          <div class="cs-info">
            <div class="sk sk-line w70"></div>
            <div class="sk sk-line w45"></div>
          </div>
        </div>
      </template>

      <div v-for="b in items" :key="b.id" class="cs-card" @click="openBook(b)">
        <div class="cs-cover">
          <img v-if="b.cover_url" :src="b.cover_url" :alt="b.title" loading="lazy" />
          <div v-else class="cs-cover-fallback">
            <span>{{ (b.title || b.syllabus_name || '?').slice(0, 1) }}</span>
          </div>
          <div class="cs-cover-shade"></div>
          <span class="cs-status" :class="statusClass(b)">{{ statusLabel(b) }}</span>
          <span class="cs-style">{{ b.syllabus_name }}</span>
        </div>
        <div class="cs-info">
          <div class="cs-name">{{ b.title || b.syllabus_name }}</div>
          <div class="cs-sub">{{ b.subtitle || b.synopsis || '考纲漫画书' }}</div>
          <div class="cs-progress"><i :style="{ width: progressOf(b) + '%' }"></i></div>
          <div class="cs-meta">
            <span>{{ b.chapter_count || 0 }} 章</span>
            <span>{{ b.ready_sections || 0 }} / {{ b.section_count || 0 }} 节</span>
            <span>{{ b.views_count || 0 }} 次</span>
          </div>
        </div>
      </div>

      <div v-if="!loading && !items.length" class="cs-empty">
        <div class="cs-empty-icon">▤</div>
        <p>还没有漫画书。选一个考纲，生成第一本。</p>
        <button class="cs-primary" @click="openGen">生成第一本</button>
      </div>
    </div>

    <p class="cs-foot">
      一本书 = 一个考纲：序章 + 按维度分章，章下按题库小节分节；节是最小生成单位。
      知识点只出现在旁白里，角色对白负责故事。
    </p>

    <div v-if="genVisible" class="cs-modal" @click.self="closeGen">
      <div class="cs-dialog">
        <div class="cs-dialog-head">
          <div>
            <h2>生成一本考纲漫画书</h2>
            <p>建书会先生成目录、封面和序章；章节点开再生成，避免一次烧掉整本图。</p>
          </div>
          <button class="cs-close" @click="closeGen">×</button>
        </div>

        <label class="cs-field">
          <span>考纲 <i>*</i></span>
          <select v-model="form.syllabus_id">
            <option v-for="s in syllabi" :key="s.id" :value="s.id">{{ s.name }}</option>
          </select>
        </label>
        <label class="cs-field">
          <span>画风</span>
          <select v-model="form.style">
            <option v-for="s in (pools?.styles || [])" :key="s.key" :value="s.key">{{ s.name }} · {{ s.desc }}</option>
          </select>
        </label>
        <label class="cs-field">
          <span>故事角度</span>
          <select v-model="form.angle">
            <option v-for="a in (pools?.angles || [])" :key="a.key" :value="a.key">{{ a.name }} · {{ a.desc }}</option>
          </select>
        </label>

        <div class="cs-dialog-actions">
          <button class="glass-btn" @click="closeGen">取消</button>
          <button class="cs-primary" :disabled="submitting || !form.syllabus_id" @click="submitGen">
            {{ submitting ? '正在建书…' : '建书并生成序章' }}
          </button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { getComicPools } from '@/api/comic'
import { ensureSeries, getSeriesLibrary } from '@/api/comicSeries'
import { listSyllabi } from '@/api/subjectPlan'

const router = useRouter()
const authStore = useAuthStore()
const uid = computed(() => authStore.user?.id || '')

const items = ref([])
const loading = ref(true)
const refreshing = ref(false)
const pools = ref(null)
const syllabi = ref([])

const genVisible = ref(false)
const submitting = ref(false)
const form = reactive({
  syllabus_id: '',
  style: '',
  angle: '',
})

function statusLabel(b) {
  if (b.status === 'failed') return '建书失败'
  if (!b.ready_sections) return '待生成'
  if ((b.ready_sections || 0) < (b.section_count || 0)) return '连载中'
  return '已完结'
}
function statusClass(b) {
  if (b.status === 'failed') return 'st-failed'
  if ((b.ready_sections || 0) < (b.section_count || 0)) return 'st-generating'
  return 'st-ready'
}
function progressOf(b) {
  const total = Math.max(1, b.section_count || 0)
  return Math.min(100, Math.round((b.ready_sections || 0) / total * 100))
}

async function load() {
  try {
    const res = await getSeriesLibrary({ limit: 72 })
    items.value = res.items || []
  } catch (e) {
    console.error('[comic-series] load:', e)
    items.value = []
  } finally {
    loading.value = false
    refreshing.value = false
  }
}
async function reload() {
  refreshing.value = true
  await load()
}

async function loadPools() {
  if (pools.value && syllabi.value.length) return
  try {
    const [p, s] = await Promise.all([getComicPools(), listSyllabi(uid.value)])
    pools.value = p
    syllabi.value = s?.syllabi || []
    form.style = form.style || p?.defaults?.style || 'ligne_claire'
    form.angle = form.angle || p?.defaults?.angle || 'story'
    form.syllabus_id = form.syllabus_id || syllabi.value[0]?.id || ''
  } catch (e) {
    console.error('[comic-series] pools:', e)
  }
}

function openGen() {
  genVisible.value = true
  loadPools()
}
function closeGen() {
  if (submitting.value) return
  genVisible.value = false
}

async function submitGen() {
  if (submitting.value) return
  if (!form.syllabus_id) {
    ElMessage.warning('请选择考纲')
    return
  }
  submitting.value = true
  try {
    const res = await ensureSeries({
      syllabus_id: form.syllabus_id,
      style: form.style,
      angle: form.angle,
      user_id: uid.value,
    })
    const series = res?.series
    if (series?.id) {
      ElMessage.success('目录、封面和序章已开始生成')
      router.push(`/comic/book/${series.id}`)
    } else {
      ElMessage.error('建书返回异常')
    }
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '建书失败，请稍后重试')
  } finally {
    submitting.value = false
  }
}

function openBook(b) {
  router.push(`/comic/book/${b.id}`)
}

onMounted(load)
</script>

<style scoped>
.comic-square {
  min-height: 100vh;
  max-width: 1240px;
  margin: 0 auto;
  padding: 24px 34px 64px;
  color: var(--text-primary);
  box-sizing: border-box;
}
.glass-btn {
  display: inline-flex; align-items: center; gap: 6px;
  border: 1px solid var(--border-color); background: color-mix(in srgb, var(--surface, #fff) 4%, transparent);
  color: var(--text-secondary); border-radius: 9px; padding: 7px 12px;
  font-size: 12px; font-family: inherit; cursor: pointer; transition: all .2s ease;
}
.glass-btn:hover { color: var(--text-primary); border-color: color-mix(in srgb, var(--brand) 38%, var(--border-color)); }
.back-btn svg { width: 15px; height: 15px; }
.cs-topbar { display: flex; align-items: flex-start; gap: 18px; margin-bottom: 18px; }
.cs-title-wrap h1 { margin: 0; font-size: 27px; letter-spacing: .5px; }
.cs-title-wrap p { margin: 6px 0 0; font-size: 13px; color: var(--text-secondary); }
.cs-actions { margin-left: auto; display: flex; gap: 8px; align-items: center; }
.cs-primary {
  border: 1px solid color-mix(in srgb, var(--brand) 45%, transparent);
  background: color-mix(in srgb, var(--brand) 18%, transparent);
  color: var(--brand-bright, var(--text-primary)); border-radius: 10px;
  padding: 8px 15px; font-size: 12.5px; font-weight: 700; font-family: inherit;
  cursor: pointer; transition: all .2s ease;
}
.cs-primary:hover { transform: translateY(-1px); background: color-mix(in srgb, var(--brand) 28%, transparent); }
.cs-primary:disabled { opacity: .55; cursor: not-allowed; transform: none; }
.spinning { animation: cs-spin 1s linear infinite; }
@keyframes cs-spin { to { transform: rotate(360deg); } }

.cs-tabs { display: flex; align-items: center; gap: 18px; border-bottom: 1px solid var(--border-color); margin-bottom: 14px; }
.cs-tabs button {
  position: relative; background: transparent; border: none; color: var(--text-secondary);
  font-family: inherit; font-size: 13.5px; padding: 9px 2px 11px; cursor: pointer;
}
.cs-tabs button.on { color: var(--text-primary); font-weight: 700; }
.cs-tabs button.on::after {
  content: ''; position: absolute; left: 0; right: 0; bottom: -1px; height: 2px;
  background: var(--brand); border-radius: 2px;
}
.cs-spacer { flex: 1; }
.cs-count { font-size: 12px; color: var(--text-muted); }

.cs-grid {
  display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px;
  align-items: start;
}
.cs-card {
  border: 1px solid var(--border-color); border-radius: 14px; overflow: hidden;
  background: color-mix(in srgb, var(--surface, #fff) 4%, transparent);
  cursor: pointer; transition: transform .2s ease, border-color .2s ease, box-shadow .2s ease;
}
.cs-card:hover { transform: translateY(-3px); border-color: color-mix(in srgb, var(--brand) 35%, var(--border-color)); box-shadow: 0 14px 34px rgba(0,0,0,.22); }
.cs-cover { position: relative; aspect-ratio: 3 / 4; background: #17141a; overflow: hidden; }
.cs-cover img { width: 100%; height: 100%; object-fit: cover; display: block; transition: transform .35s ease; }
.cs-card:hover .cs-cover img { transform: scale(1.035); }
.cs-cover-fallback {
  width: 100%; height: 100%; display: flex; align-items: center; justify-content: center;
  background: radial-gradient(circle at 30% 25%, rgba(129,140,248,.35), transparent 55%),
              linear-gradient(145deg, #1e1a25, #0f0d13);
  color: rgba(247,233,200,.8); font-size: 56px; font-weight: 800;
}
.cs-cover-shade { position: absolute; inset: 0; background: linear-gradient(to top, rgba(8,7,10,.72), transparent 45%); }
.cs-status {
  position: absolute; left: 9px; top: 9px; z-index: 2;
  font-size: 10.5px; padding: 3px 7px; border-radius: 999px; font-weight: 700;
  background: rgba(8,7,10,.72); border: 1px solid rgba(255,255,255,.14); color: #f7e9c8;
}
.cs-status.st-ready { color: #7ee2a8; border-color: rgba(126,226,168,.4); }
.cs-status.st-generating { color: #f0c450; border-color: rgba(240,196,80,.4); }
.cs-status.st-failed { color: #ff8a78; border-color: rgba(255,138,120,.4); }
.cs-style {
  position: absolute; left: 9px; bottom: 9px; z-index: 2; font-size: 10px;
  padding: 3px 7px; border-radius: 6px; background: rgba(8,7,10,.72);
  border: 1px solid rgba(255,255,255,.12); color: rgba(247,233,200,.9);
}
.cs-info { padding: 11px 12px 13px; }
.cs-name { font-size: 14.5px; font-weight: 700; line-height: 1.35; }
.cs-sub { font-size: 11.5px; color: var(--text-secondary); margin-top: 3px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.cs-progress { height: 4px; border-radius: 2px; background: rgba(255,255,255,.08); margin-top: 9px; overflow: hidden; }
.cs-progress i { display: block; height: 100%; background: linear-gradient(90deg, #818cf8, #f0c450); border-radius: 2px; }
.cs-meta { display: flex; gap: 10px; margin-top: 8px; font-size: 10.5px; color: var(--text-muted); }
.cs-empty {
  grid-column: 1 / -1; text-align: center; padding: 70px 20px; color: var(--text-secondary);
}
.cs-empty-icon { font-size: 42px; color: color-mix(in srgb, var(--brand) 55%, var(--text-muted)); margin-bottom: 10px; }
.cs-empty p { font-size: 13px; margin: 0 0 16px; }
.cs-foot { margin-top: 26px; text-align: center; font-size: 11px; color: var(--text-muted); line-height: 1.8; }

.cs-sk { pointer-events: none; }
.sk { background: linear-gradient(90deg, rgba(255,255,255,.04), rgba(255,255,255,.09), rgba(255,255,255,.04)); background-size: 200% 100%; animation: cs-shimmer 1.4s ease infinite; }
.sk-line { height: 10px; border-radius: 5px; margin: 8px 0; }
.w70 { width: 70%; }
.w45 { width: 45%; }
@keyframes cs-shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

.cs-modal {
  position: fixed; inset: 0; z-index: 260; display: flex; align-items: center; justify-content: center;
  background: rgba(4,4,7,.72); backdrop-filter: blur(4px); padding: 20px;
}
.cs-dialog {
  width: min(620px, 100%); max-height: 88vh; overflow-y: auto;
  background: #141117; border: 1px solid rgba(240,196,80,.28); border-radius: 16px;
  padding: 20px 22px 18px; box-shadow: 0 26px 80px rgba(0,0,0,.5);
}
.cs-dialog-head { display: flex; gap: 12px; align-items: flex-start; margin-bottom: 14px; }
.cs-dialog-head h2 { margin: 0; font-size: 20px; color: #f7e9c8; }
.cs-dialog-head p { margin: 5px 0 0; font-size: 12px; color: #c8b98f; line-height: 1.6; }
.cs-close { margin-left: auto; background: transparent; border: none; color: #c8b98f; font-size: 22px; cursor: pointer; line-height: 1; }
.cs-close:hover { color: #f0c450; }
.cs-field { display: flex; flex-direction: column; gap: 6px; margin-bottom: 11px; }
.cs-field span { font-size: 11.5px; color: #c8b98f; }
.cs-field i { color: #e07a64; font-style: normal; }
.cs-field input, .cs-field select {
  border: 1px solid rgba(255,255,255,.12); border-radius: 9px; padding: 9px 11px;
  background: #0f0d13; color: #f7e9c8; font-family: inherit; font-size: 12.5px; outline: none;
}
.cs-field input:focus, .cs-field select:focus { border-color: rgba(240,196,80,.5); }
.cs-dialog-actions { display: flex; justify-content: flex-end; gap: 8px; margin-top: 16px; }
.cs-dialog-actions .glass-btn { color: #c8b98f; border-color: rgba(255,255,255,.14); }

@media (max-width: 720px) {
  .comic-square { padding: 16px 14px 46px; }
  .cs-topbar { flex-wrap: wrap; }
  .cs-actions { width: 100%; justify-content: flex-end; }
  .cs-grid { grid-template-columns: repeat(auto-fill, minmax(160px, 1fr)); gap: 11px; }
}
</style>
