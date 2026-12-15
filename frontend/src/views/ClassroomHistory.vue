<!-- 随堂记录 · 历史列表（2026-12-07） -->
<template>
  <div class="ch-page">
    <header class="ch-head">
      <div>
        <h2>随堂记录历史</h2>
        <p>同一账号的手机与电脑都能打开；改转写、导出 Markdown，版本冲突会提示。</p>
      </div>
      <router-link class="ch-back" to="/classroom">← 回到随堂记录</router-link>
    </header>

    <div v-if="loading" class="ch-state">加载中…</div>
    <div v-else-if="error" class="ch-state ch-error">
      <p>{{ error }}</p>
      <button class="ch-btn" @click="load">重试</button>
    </div>
    <div v-else-if="!items.length" class="ch-state">
      <p>还没有随堂记录</p>
      <router-link class="ch-btn" to="/classroom">去录一节 →</router-link>
    </div>

    <div v-else class="ch-list">
      <div
        v-for="s in items"
        :key="s.id"
        class="ch-card"
        @click="open(s.id)"
      >
        <div class="ch-thumb">
          <img v-if="s.thumbnail" :src="s.thumbnail" alt="" />
          <span v-else class="ch-thumb-ph">随堂</span>
        </div>
        <div class="ch-info">
          <h3>{{ s.title || '随堂记录' }}</h3>
          <p>
            {{ fmtDate(s.updated_at || s.created_at) }} · {{ fmtDuration(s.duration_ms) }}
            <span v-if="s.version"> · v{{ s.version }}</span>
            <span v-if="s.source"> · {{ sourceLabel(s.source) }}</span>
          </p>
        </div>
        <button class="ch-del" title="删除" @click.stop="remove(s)">删除</button>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { deleteClassSession, listClassSessions } from '@/api/classroom'

const authStore = useAuthStore()
const router = useRouter()

const loading = ref(true)
const error = ref('')
const items = ref([])

async function load() {
  if (!authStore.user?.id) {
    loading.value = false
    error.value = '登录后才能查看历史记录'
    return
  }
  loading.value = true
  error.value = ''
  try {
    const res = await listClassSessions(authStore.user.id, 60)
    items.value = res?.items || []
  } catch (e) {
    error.value = e?.response?.data?.detail || '历史记录读取失败'
  } finally {
    loading.value = false
  }
}

function open(id) {
  router.push({ path: '/classroom', query: { session: id } })
}

async function remove(s) {
  try {
    await ElMessageBox.confirm(`删除「${s.title || '随堂记录'}」？`, '删除随堂记录', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
    await deleteClassSession(authStore.user.id, s.id)
    items.value = items.value.filter(x => x.id !== s.id)
    ElMessage.success('已删除')
  } catch (e) {
    if (e !== 'cancel') ElMessage.error(e?.response?.data?.detail || '删除失败')
  }
}

function fmtDate(iso) {
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

function fmtDuration(ms) {
  const n = Math.max(0, Math.floor((ms || 0) / 1000))
  return `${Math.floor(n / 60)} 分 ${n % 60} 秒`
}

function sourceLabel(source) {
  return ({ app: '手机 App', desktop: '桌面 App', web: '网页' })[source] || source || ''
}

onMounted(load)
</script>

<style scoped>
.ch-page { max-width: 960px; margin: 0 auto; padding: 28px 24px 80px; color: var(--text-primary); }
.ch-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 16px; margin-bottom: 18px; }
.ch-head h2 { font-size: 22px; margin: 0 0 6px; }
.ch-head p { margin: 0; font-size: 13px; color: var(--text-secondary); }
.ch-back { font-size: 12px; color: var(--text-secondary); text-decoration: none; border: 1px solid var(--line-soft); border-radius: 999px; padding: 6px 11px; white-space: nowrap; }
.ch-back:hover { color: var(--brand); }
.ch-state { padding: 40px 20px; text-align: center; color: var(--text-muted); font-size: 13px; }
.ch-error { color: #f56c6c; }
.ch-btn { display: inline-block; margin-top: 12px; padding: 8px 16px; border-radius: 9px; border: 1px solid var(--line-soft); background: transparent; color: var(--brand); font-size: 12px; text-decoration: none; cursor: pointer; font-family: inherit; }
.ch-list { display: flex; flex-direction: column; gap: 10px; }
.ch-card { display: flex; align-items: center; gap: 12px; padding: 13px; border-radius: 14px; border: 1px solid var(--line-soft); background: color-mix(in srgb, var(--surface, #fff) 3.5%, transparent); backdrop-filter: blur(18px); cursor: pointer; transition: all .25s ease; }
.ch-card:hover { border-color: color-mix(in srgb, var(--brand) 35%, var(--line-soft)); transform: translateY(-1px); }
.ch-thumb { width: 112px; height: 63px; flex-shrink: 0; border-radius: 9px; overflow: hidden; background: #000; display: flex; align-items: center; justify-content: center; }
.ch-thumb img { width: 100%; height: 100%; object-fit: contain; }
.ch-thumb-ph { font-size: 11px; color: rgba(255,255,255,.6); }
.ch-info { flex: 1; min-width: 0; }
.ch-info h3 { margin: 0 0 4px; font-size: 14px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.ch-info p { margin: 0; font-size: 11px; color: var(--text-muted); }
.ch-del { flex-shrink: 0; border: 1px solid var(--line-soft); background: transparent; color: var(--text-muted); border-radius: 8px; padding: 5px 9px; font-size: 11px; cursor: pointer; font-family: inherit; }
.ch-del:hover { color: #f56c6c; border-color: rgba(245,108,108,.35); }
@media (max-width: 600px) {
  .ch-page { padding: 18px 14px 60px; }
  .ch-head { flex-direction: column; gap: 8px; }
  .ch-thumb { width: 84px; height: 47px; }
}
</style>
