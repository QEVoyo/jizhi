<template>
  <section class="wf-card">
    <div class="card-head">
      <h2 class="card-title">工作流编排</h2>
      <span class="card-head-note">Agent 团队 · DAG · 校验 · 轨迹</span>
    </div>
    <p class="card-desc">
      三条模板共用同一个执行器：依赖完成即启动，不等整层；每步都写轨迹与 A2A 消息。
      下面可以用 dry-run 跑一遍，不花钱、不写题。
    </p>

    <!-- 运行指标 -->
    <div v-if="metrics" class="metric-row">
      <span class="m-chip">近 {{ metrics.days }} 天 run <b>{{ metrics.total }}</b></span>
      <span v-if="metrics.active" class="m-chip">进行中 <b>{{ metrics.active }}</b></span>
      <span class="m-chip">成功率 <b>{{ metrics.success_rate == null ? '—' : metrics.success_rate + '%' }}</b></span>
      <span v-if="metrics.verification_pass_rate != null" class="m-chip">
        验收通过率 <b>{{ metrics.verification_pass_rate }}%</b>
      </span>
      <span v-if="metrics.cache_hit_rate != null" class="m-chip">
        缓存命中 <b>{{ metrics.cache_hit_rate }}%</b>
      </span>
      <span v-if="metrics.model_calls" class="m-chip">
        模型调用 <b>{{ metrics.model_calls }}</b> 次
      </span>
      <span v-if="metrics.reasoning_tokens" class="m-chip">
        思考 token <b>{{ metrics.reasoning_tokens }}</b>
      </span>
      <span v-if="metrics.degraded_rate != null" class="m-chip">
        降级率 <b>{{ metrics.degraded_rate }}%</b>
      </span>
      <span v-if="metrics.steps_total" class="m-chip">
        节点 <b>{{ metrics.steps_total }}</b>
      </span>
      <span class="m-chip">P95 <b>{{ metrics.p95_latency_ms == null ? '—' : metrics.p95_latency_ms + 'ms' }}</b></span>
      <span class="m-chip">成本 <b>¥{{ metrics.cost }}</b></span>
    </div>

    <!-- 工作流卡片 -->
    <div class="wf-grid">
      <article v-for="w in workflows" :key="w.key" class="wf-item" :class="{ planned: w.status !== 'ready' }">
        <header class="wf-head">
          <div>
            <h3 class="wf-name">{{ w.name }}</h3>
            <span class="wf-key">{{ w.key }}</span>
          </div>
          <span class="wf-status" :class="w.status">{{ w.status === 'ready' ? '可运行' : '规划中' }}</span>
        </header>
        <p class="wf-desc">{{ w.description }}</p>
        <div v-if="w.key === 'tuning_debate'" class="wf-nodes">
          <span class="wf-node">取证</span>
          <span class="wf-arrow">→</span>
          <span class="wf-node wf-node-fan">四路并行</span>
          <span class="wf-arrow">→</span>
          <span class="wf-node">主控裁决</span>
        </div>
        <div v-else class="wf-nodes">
          <template v-for="(n, i) in w.nodes" :key="n.key">
            <span class="wf-node" :class="nodeClass(w.key, n.key)">{{ nodeLabel(n.key) }}</span>
            <span v-if="i < w.nodes.length - 1" class="wf-arrow">→</span>
          </template>
        </div>
        <button
          v-if="w.status === 'ready'"
          class="wf-run"
          :disabled="running"
          @click="startDryRun(w)"
        >
          {{ running ? '运行中…' : 'dry-run 跑一遍' }}
        </button>
        <button
          v-if="w.key === 'question_gen' || w.key === 'question_gen_quick'"
          class="wf-run wf-real"
          :disabled="running"
          @click="startRealRun(w)"
        >
          {{ w.key === 'question_gen_quick' ? '真实快速出题' : '真实团队出题' }}
        </button>
        <button
          v-if="businessLink(w)"
          class="wf-run wf-real"
          @click="openResult(businessLink(w).to)"
        >
          {{ businessLink(w).label }}
        </button>
        <button
          v-if="w.key === 'tuning_debate'"
          class="wf-run wf-room"
          @click="openDebateRoom"
        >
          打开真实圆桌
        </button>
      </article>
    </div>

    <!-- 实时轨迹 -->
    <div v-if="run" class="wf-live">
      <div class="live-head">
        <span class="live-title">{{ run.run.title || ('运行 ' + shortId(run.run.run_id || run.run.id)) }}</span>
        <span class="live-status" :class="run.run.status">{{ statusText(run.run.status) }}</span>
        <span v-if="run.run.progress != null" class="live-meta">{{ run.run.progress }}%</span>
        <span v-if="run.run.latency_ms" class="live-meta">{{ run.run.latency_ms }}ms</span>
      </div>
      <div class="live-steps">
        <div v-for="s in run.steps" :key="s.id" class="live-step" :class="s.status">
          <span class="dot"></span>
          <span class="s-key">{{ s.node_key }}</span>
          <span class="s-agent">{{ s.agent_key }}</span>
          <span class="s-status">{{ s.status }}</span>
          <button v-if="canForkStep(s)" class="step-fork"
                  :disabled="!!forkingNode" @click="forkFrom(s.node_key)">
            {{ forkingNode === s.node_key ? '分叉中…' : '分叉' }}
          </button>
        </div>
        <p v-if="!run.steps.length" class="live-empty">等待节点启动…</p>
      </div>
      <div v-if="verification" class="live-verify">
        <div class="verify-head">
          <span class="verify-verdict" :class="verdictClass">{{ verdictText }}</span>
          <span class="verify-title">验收结论</span>
          <span class="verify-meta">验收规则 v{{ verification.verifier_version || 1 }}</span>
        </div>
        <div v-for="c in verifyChecks" :key="c.name" class="verify-check">
          <span class="dot" :class="{ ok: c.ok }"></span>
          <span class="verify-name">{{ c.name }}</span>
          <span class="verify-detail">{{ c.detail }}</span>
        </div>
      </div>
      <div v-if="comparison && comparison.items.length > 1" class="live-compare">
        <div class="compare-head">
          同源运行
          <span class="m-chip">{{ comparison.items.length }} 个</span>
          <button class="compare-export" @click="compareSortDelta = !compareSortDelta">
            {{ compareSortDelta ? '按时间' : '按差价' }}
          </button>
          <button class="compare-export" @click="exportComparison">导出 CSV</button>
        </div>
        <div v-for="r in comparisonItems" :key="r.id" class="compare-row"
             :class="{ current: r.is_current }" @click="openRun(r.id)">
          <span class="compare-time">{{ fmtTime(r.created_at) }}</span>
          <span class="compare-status" :class="r.status">{{ statusText(r.status) }}</span>
          <span class="compare-verdict" :class="r.verdict">
            {{ VERDICT_TEXT[r.verdict] || r.verdict || '—' }}
            <i v-if="r.verdict_changed" class="compare-changed">变</i>
          </span>
          <span class="compare-cost" :class="{ best: isBestCost(r) }">
            ¥{{ r.cost }}
            <i v-if="r.delta_cost" class="compare-delta"
               :class="deltaClass(r.delta_cost)">{{ fmtDelta(r.delta_cost, 4) }}{{
                 currentComparison ? fmtPct(r.delta_cost, currentComparison.cost) : ''
               }}</i>
          </span>
          <span class="compare-latency" :class="{ best: isBestLatency(r) }">
            {{ r.latency_ms ? r.latency_ms + 'ms' : '—' }}
            <i v-if="r.delta_latency_ms && r.latency_ms" class="compare-delta"
               :class="deltaClass(r.delta_latency_ms)">
              {{ fmtDelta(r.delta_latency_ms, 0, 'ms') }}{{
                currentComparison ? fmtPct(r.delta_latency_ms, currentComparison.latency_ms) : ''
              }}
            </i>
          </span>
          <span class="compare-open">{{ r.is_current ? '当前' : '打开' }}</span>
        </div>
      </div>
      <div v-if="messages.length" class="live-msgs">
        <div v-for="m in messages" :key="m.id || m.seq" class="live-msg">
          <b>{{ m.from_agent }}</b>
          <span class="msg-kind">{{ m.kind }}</span>
          <span class="msg-text">{{ m.content }}</span>
        </div>
      </div>
      <details v-if="runEvents.length" class="live-events" open>
        <summary class="live-events-head">
          思考与执行轨迹
          <span class="m-chip">{{ runEvents.length }} 条</span>
          <span v-if="thoughtCount" class="m-chip">思考 {{ thoughtCount }} 次</span>
        </summary>
        <div class="live-event-filters">
          <button v-for="f in EVENT_FILTERS" :key="f.key"
                  class="ev-filter" :class="{ active: eventFilter === f.key }"
                  @click="eventFilter = f.key">
            {{ f.label }}
            <span v-if="eventCount(f.key)" class="ev-filter-count">{{ eventCount(f.key) }}</span>
          </button>
        </div>
        <button v-if="canLoadOlder" class="ev-more" :disabled="loadingOlder"
                @click="loadOlderEvents">
          {{ loadingOlder ? '加载中…' : '加载更早的事件' }}
        </button>
        <div class="live-event-list">
          <div v-for="e in filteredEvents" :key="e.id"
               class="live-event" :class="'sev-' + eventSeverity(e)">
            <span class="ev-type">{{ eventLabel(e.type) }}</span>
            <span v-if="e.node_key" class="ev-node">{{ e.node_key }}</span>
            <span class="ev-text">{{ eventText(e) }}</span>
            <button v-if="e.type === 'model/thinking' && e.payload?.reasoning"
                    class="ev-full" @click.stop="showThinking(e)">全文</button>
          </div>
        </div>
        <p v-if="!filteredEvents.length" class="live-empty">这个分类下暂无事件。</p>
      </details>
      <p v-if="run.run.error" class="live-error">{{ run.run.error }}</p>
      <p v-if="run.run.output?.message" class="live-final">{{ run.run.output.message }}</p>
      <p v-if="run.run.status === 'completed' && run.run.output?.set_id" class="live-final">
        已加入资源库「我的题集」，刷新资源库即可看到。
      </p>
      <div v-if="run.run.link || canRetry" class="live-actions">
        <button v-if="run.run.link" class="primary" @click="openResult(run.run.link)">{{ resultLabel }}</button>
        <button v-if="run.run.output?.set_id" class="ghost" @click="openResult('/resource-lib')">
          去资源库
        </button>
        <button v-if="canResume" class="ghost" :disabled="resuming"
                @click="retryRunAction(true)">
          {{ resuming ? '正在续跑…' : `从断点续跑（跳过 ${resumeNodes.length} 步）` }}
        </button>
        <button v-else-if="canRetry" class="ghost" :disabled="resuming"
                @click="retryRunAction(false)">
          {{ resuming ? '正在重试…' : '重试' }}
        </button>
      </div>
    </div>
  </section>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getWorkflows, createRun, getRun, getRunMetrics, retryRun, forkRun,
  getRunEventHistory, getRunComparison,
} from '@/api/agents'
import { openAgentPanel } from '@/stores/agentPanel'

const props = defineProps({
  userId: { type: String, default: '' },
  focusRunId: { type: String, default: '' },
})

const router = useRouter()
const workflows = ref([])
const metrics = ref(null)
const running = ref(false)
const resuming = ref(false)
const forkingNode = ref('')
const olderEvents = ref([])
const olderExhausted = ref(false)
const loadingOlder = ref(false)
const comparison = ref(null)
const compareSortDelta = ref(false)
const comparisonItems = computed(() => {
  const items = [...(comparison.value?.items || [])]
  if (compareSortDelta.value) {
    items.sort((a, b) => (b.delta_cost || 0) - (a.delta_cost || 0))
  }
  return items
})
const currentComparison = computed(() =>
  (comparison.value?.items || []).find(r => r.is_current) || null)
const comparisonLoadedFor = ref('')
const run = ref(null)
let timer = null
let pollToken = 0

const messages = computed(() => (run.value?.messages || []).slice(-12))
// 事件 = 轮询 bundle（最近 200 条）+ 手动加载的更早分页；按 id 去重排序。
const allEvents = computed(() => {
  const map = new Map()
  for (const e of [...olderEvents.value, ...(run.value?.events || [])]) {
    map.set(e.id ?? `${e.type}-${e.created_at}`, e)
  }
  return [...map.values()].sort((a, b) => Number(a.id || 0) - Number(b.id || 0))
})
const runEvents = computed(() => allEvents.value.slice(-40))
const canLoadOlder = computed(() => {
  if (olderExhausted.value) return false
  if (olderEvents.value.length > 0) return true
  return Boolean(run.value?.events_has_more)
})
const thoughtCount = computed(
  () => allEvents.value.filter(e => e.type === 'model/thinking').length)

// 轨迹筛选（2026-12-02）：与后端 `/trajectory` 的 phase 口径一致。
const eventFilter = ref('all')
const EVENT_FILTERS = [
  { key: 'all', label: '全部' },
  { key: 'thinking', label: '思考' },
  { key: 'model', label: '模型' },
  { key: 'tool', label: '工具' },
  { key: 'context', label: '上下文' },
  { key: 'verify', label: '验收' },
  { key: 'step', label: '节点' },
]
const EVENT_PHASE = {
  'run/start': 'run', 'run/end': 'run', 'recovery/marked': 'run',
  'step/start': 'step', 'step/end': 'step',
  'model/call': 'model', 'model/thinking': 'thinking', 'tool/call': 'tool',
  'context/assembled': 'context', 'context/compacted': 'context',
  'verify/result': 'verify', 'route/decision': 'route',
}
function phaseOf(type) {
  return EVENT_PHASE[type] || 'other'
}
function eventSeverity(e) {
  const p = e?.payload || {}
  if (p.status === 'failed' || p.verdict === 'fail' || p.verdict === 'error') {
    return 'error'
  }
  if (['cancelled', 'skipped'].includes(p.status)
      || ['partial', 'aborted'].includes(p.verdict)
      || p.over_budget || p.error) {
    return 'warn'
  }
  return 'ok'
}
function eventCount(key) {
  if (key === 'all') return allEvents.value.length
  return allEvents.value.filter(e => phaseOf(e.type) === key).length
}
const filteredEvents = computed(() => {
  const list = eventFilter.value === 'all'
    ? allEvents.value
    : allEvents.value.filter(e => phaseOf(e.type) === eventFilter.value)
  return list.slice(-60)
})
// 运行级验收结论（2026-12-02）：后端收尾写 agent_runs.verification。
const verification = computed(() => run.value?.run?.verification || null)
const verifyChecks = computed(() => (verification.value?.checks || []).slice(0, 6))
const VERDICT_TEXT = {
  pass: '通过', partial: '部分通过', fail: '未通过',
  unverified: '未验证', error: '校验异常', aborted: '已中止',
}
const verdictText = computed(
  () => VERDICT_TEXT[verification.value?.verdict] || verification.value?.verdict || '')
const verdictClass = computed(() => verification.value?.verdict || '')

// 断点续跑（2026-12-02）：失败/取消的 run 若有已完成节点，可跳过它们重跑。
const resumeNodes = computed(() => {
  const r = run.value?.run
  if (!r || !['failed', 'cancelled'].includes(r.status)) return []
  const cp = r.checkpoint
  return cp && Array.isArray(cp.done_nodes) ? cp.done_nodes : []
})
const canResume = computed(() => resumeNodes.value.length > 0)
const canRetry = computed(() => {
  const status = run.value?.run?.status
  return ['failed', 'cancelled'].includes(status)
})
// 同源对比：成本/耗时最低的一次标绿（至少 2 个可比项才标）。
const compareBest = computed(() => {
  const items = comparison.value?.items || []
  const costs = items.map(i => Number(i.cost) || 0).filter(c => c > 0)
  const lats = items.map(i => Number(i.latency_ms) || 0).filter(v => v > 0)
  return {
    cost: costs.length > 1 ? Math.min(...costs) : null,
    latency: lats.length > 1 ? Math.min(...lats) : null,
  }
})
function isBestCost(r) {
  return compareBest.value.cost != null
    && Math.abs((Number(r.cost) || 0) - compareBest.value.cost) < 1e-9
}
function isBestLatency(r) {
  return compareBest.value.latency != null
    && (Number(r.latency_ms) || 0) === compareBest.value.latency
}
function fmtDelta(value, digits = 0, unit = '') {
  const n = Number(value) || 0
  if (!n) return ''
  return `${n > 0 ? '+' : ''}${n.toFixed(digits)}${unit}`
}
function deltaClass(value) {
  const n = Number(value) || 0
  if (!n) return ''
  // 成本/耗时/tokens 都是「越高越差」
  return n > 0 ? 'worse' : 'better'
}
const resultLabel = computed(() => {
  const link = String(run.value?.run?.link || '')
  return link.includes('/set-detail') ? '打开题集' : '查看结果'
})

const EVENT_LABELS = {
  'run/start': '开始',
  'run/end': '结束',
  'step/start': '节点开始',
  'step/end': '节点结束',
  'model/call': '模型调用',
  'model/thinking': '思考',
  'tool/call': '工具',
  'context/assembled': '上下文',
  'context/compacted': '压缩',
  'verify/result': '验收',
  'route/decision': '路由',
  'recovery/marked': '恢复',
}
function eventLabel(type) {
  return EVENT_LABELS[type] || type
}
function eventText(e) {
  const p = e?.payload || {}
  switch (e?.type) {
    case 'model/thinking':
      return p.preview || `${p.chars || 0} 字思考（未留存全文）`
    case 'model/call': {
      const tok = `${p.prompt_tokens || 0}+${p.completion_tokens || 0} tok`
      const cache = p.cache_hit_tokens ? ` · 缓存命中 ${p.cache_hit_tokens}` : ''
      const cost = p.cost ? ` · ¥${p.cost}` : ''
      return `${p.model || p.provider || ''} · ${p.purpose || ''} · ${tok}${cache}${cost}`
    }
    case 'tool/call':
      return `${p.tool || ''} · ${p.status || ''}${p.latency_ms ? ` · ${p.latency_ms}ms` : ''}${p.error ? ` · ${p.error}` : ''}`
    case 'context/assembled':
      return `上下文 ${p.total_tokens || 0}/${p.max_tokens || '?'} tok${p.over_budget ? ' · 超预算' : ''}`
    case 'context/compacted': {
      if (p.reason === 'llm_summary') {
        return `上下文摘要 · ${p.source_chars || 0}→${p.summary_chars || 0} 字`
      }
      const dropped = (p.dropped || []).length
      const trimmed = (p.trimmed || []).length
      return `上下文压缩 · 丢弃 ${dropped} 段，截断 ${trimmed} 段`
    }
    case 'verify/result': {
      const n = (p.checks || []).length
      return `${p.verdict || ''}${n ? ` · ${n} 项检查` : ''}`
    }
    case 'step/end':
      return `${p.status || ''}${p.degraded ? ' · 降级' : ''}${p.latency_ms ? ` · ${p.latency_ms}ms` : ''}`
    case 'step/start':
      return `${p.agent || ''}`
    case 'run/start':
      return `${p.workflow_key || ''} · ${p.mode || ''}`
    case 'run/end':
      return `${p.status || ''}${p.latency_ms ? ` · ${p.latency_ms}ms` : ''}`
    case 'recovery/marked':
      return `${p.previous_status || 'running'} → ${p.action || '已标记'}`
    default:
      return typeof p === 'object' ? JSON.stringify(p).slice(0, 120) : String(p)
  }
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"]/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;',
  }[c]))
}

function showThinking(e) {
  const text = String(e?.payload?.reasoning || '')
  if (!text) return
  ElMessageBox.alert(
    `<pre style="white-space:pre-wrap;word-break:break-word;max-height:50vh;` +
    `overflow:auto;font-size:12px;line-height:1.65;margin:0">${escapeHtml(text)}</pre>`,
    '思考全文（仅运行所有者可见）',
    { dangerouslyUseHTMLString: true, confirmButtonText: '关闭' },
  )
}

async function load() {
  try {
    workflows.value = await getWorkflows()
  } catch (e) {
    console.error('[workflow] workflows:', e)
  }
  await loadMetrics()
}

async function loadMetrics() {
  if (!props.userId) return
  try {
    metrics.value = await getRunMetrics(props.userId)
  } catch (e) {
    metrics.value = null
  }
}

onMounted(load)
watch(() => props.userId, (v) => { if (v) loadMetrics() })
// 任务页点击某条 run 时，复用这里的轨迹视图（不再造第二套详情页）。
// 历史任务打开时不再重复弹「任务完成」——只在本次亲眼看到它从未结束变成结束时才弹。
watch(() => props.focusRunId, (id) => {
  if (id && props.userId) poll(id, { label: '任务', notify: false })
})
onBeforeUnmount(() => {
  pollToken += 1
  if (timer) clearInterval(timer)
  timer = null
})

function openDebateRoom() {
  window.dispatchEvent(new CustomEvent('open-debate-room'))
}

async function startDryRun(w) {
  if (!props.userId || running.value) return
  running.value = true
  run.value = null
  try {
    const created = await createRun({
      workflow_key: w.key,
      mode: 'auto',
      input: { topic: '函数单调性', count: 3, dry_run: true },
    }, props.userId)
    openAgentPanel(created.run_id)
    poll(created.run_id)
  } catch (e) {
    running.value = false
    ElMessage.error(e?.response?.data?.detail || '试跑失败（先执行 agent_orchestration.sql）')
  }
}

async function startRealRun(w) {
  if (!props.userId || running.value) return
  const quick = w.key === 'question_gen_quick'
  const count = quick ? 2 : 3
  const label = quick ? '快速出题' : '团队出题'
  let topic = ''
  try {
    const res = await ElMessageBox.prompt(
      `输入要出的知识点。会真实调用模型、写入题库并生成资源库题集，预计 ${quick ? '2–4' : '5–8'} 次调用。`,
      quick ? '真实快速出题' : '真实团队出题',
      {
        inputValue: '函数单调性',
        confirmButtonText: '下一步',
        cancelButtonText: '取消',
        inputPattern: /\S+/,
        inputErrorMessage: '请输入知识点',
      },
    )
    topic = String(res.value || '').trim()
  } catch { return }
  if (!topic) return
  try {
    await ElMessageBox.confirm(
      (quick
        ? `快速模式：跳过规划与检索，围绕「${topic}」出 ${count} 道选择题。`
        : `围绕「${topic}」出 ${count} 道选择题，团队会规划、检索、校验并修复。`)
      + '会真实调用模型、写入题库并生成资源库题集，确定开始？',
      '确认真实运行',
      { type: 'warning', confirmButtonText: '开始', cancelButtonText: '取消' },
    )
  } catch { return }

  running.value = true
  run.value = null
  try {
    const created = await createRun({
      workflow_key: w.key,
      mode: quick ? 'quick' : 'auto',
      input: {
        topic,
        count,
        question_type: '选择题',
        difficulty: '中等',
        // 智能体中心出的题也要能在资源库找到：
        // run 收尾时后端把这些题打包成题集，并写 output.set_id / run.link。
        create_set: true,
        set_name: `${label} · ${topic}`,
        set_description: `智能体中心 · ${w.name} · ${count} 道`,
      },
    }, props.userId)
    openAgentPanel(created.run_id)
    poll(created.run_id, { label })
  } catch (e) {
    running.value = false
    ElMessage.error(e?.response?.data?.detail || '启动失败（先执行 agent_orchestration.sql）')
  }
}

function stopPoll(token) {
  if (token !== pollToken) return
  pollToken += 1
  if (timer) clearInterval(timer)
  timer = null
}

function poll(runId, { label = 'dry-run', notify = true } = {}) {
  if (timer) clearInterval(timer)
  timer = null
  olderEvents.value = []
  olderExhausted.value = false
  comparison.value = null
  comparisonLoadedFor.value = ''
  const token = ++pollToken
  let sawActive = false

  const tick = async () => {
    if (token !== pollToken) return
    try {
      const bundle = await getRun(runId, props.userId)
      if (token !== pollToken) return
      run.value = bundle
      const status = bundle?.run?.status
      if (!['completed', 'failed', 'cancelled'].includes(status)) sawActive = true
      if (['completed', 'failed', 'cancelled'].includes(status)
          && comparisonLoadedFor.value !== runId) {
        comparisonLoadedFor.value = runId
        loadComparison(runId)
      }
      if (['completed', 'failed', 'cancelled'].includes(status)) {
        stopPoll(token)
        running.value = false
        loadMetrics()
        if (notify && sawActive) {
          if (status === 'completed') ElMessage.success(`${label}完成`)
          else if (status === 'failed') {
            ElMessage.error(bundle.run.error || `${label}失败`)
          }
        }
      }
    } catch (e) {
      if (token !== pollToken) return
      stopPoll(token)
      running.value = false
      ElMessage.error('读取运行状态失败')
    }
  }
  tick()
  timer = setInterval(tick, 1000)
}

function canForkStep(step) {
  const r = run.value?.run
  if (!r || !['completed', 'failed', 'cancelled'].includes(r.status)) return false
  return step?.status === 'completed'
}

async function forkFrom(nodeKey) {
  const r = run.value?.run
  if (!r?.id || !nodeKey || forkingNode.value) return
  forkingNode.value = nodeKey
  try {
    const res = await forkRun(r.id, props.userId, nodeKey)
    if (!res?.run_id) throw new Error('未返回新任务')
    ElMessage.success(`已从「${nodeKey}」分叉重跑`)
    openAgentPanel(res.run_id)
    poll(res.run_id, { label: '分叉' })
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '分叉失败')
  } finally {
    forkingNode.value = ''
  }
}

async function loadOlderEvents() {
  const r = run.value?.run
  if (!r?.id || loadingOlder.value) return
  const ids = allEvents.value
    .map(e => Number(e.id) || 0)
    .filter(Boolean)
  if (!ids.length) return
  const earliest = Math.min(...ids)
  loadingOlder.value = true
  try {
    const res = await getRunEventHistory(r.id, props.userId, {
      beforeId: earliest, limit: 200,
    })
    const rows = res?.events || []
    if (rows.length) {
      const seen = new Set(olderEvents.value.map(e => e.id))
      olderEvents.value = [...rows.filter(e => !seen.has(e.id)), ...olderEvents.value]
        .sort((a, b) => Number(a.id || 0) - Number(b.id || 0))
    }
    if (!res?.has_more || rows.length === 0) olderExhausted.value = true
  } catch (e) {
    ElMessage.error('加载更早事件失败')
  } finally {
    loadingOlder.value = false
  }
}

async function loadComparison(runId) {
  try {
    const data = await getRunComparison(runId, props.userId)
    if (comparisonLoadedFor.value !== runId) return
    comparison.value = (data?.items || []).length > 1 ? data : null
  } catch (e) {
    // 对比是附加信息，拉取失败不影响主流程
    comparison.value = null
  }
}

function openRun(id) {
  if (!id || id === run.value?.run?.id) return
  openAgentPanel(id)
  poll(id, { notify: false })
}

function fmtTime(value) {
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  return d.toLocaleString('zh-CN', {
    month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit',
  })
}

function fmtPct(delta, base) {
  if (!base || base <= 0) return ''
  const pct = (delta / base) * 100
  return ` (${pct > 0 ? '+' : ''}${pct.toFixed(0)}%)`
}

function exportComparison() {
  const items = comparisonItems.value
  if (!items.length) return
  const header = ['创建时间', '状态', '验收', '成本(元)', '耗时(ms)',
    '调用次数', 'tokens', '标题', 'run_id',
    '成本差(元)', '耗时差(ms)', 'tokens差', '验收变化']
  const rows = items.map(r => [
    r.created_at, r.status, r.verdict, r.cost, r.latency_ms,
    r.llm_calls, r.tokens, r.title, r.id,
    r.delta_cost, r.delta_latency_ms, r.delta_tokens,
    r.verdict_changed ? '是' : '',
  ])
  const csv = [header, ...rows].map(row => row.map(value => {
    const text = String(value ?? '')
    return `"${text.replace(/"/g, '""')}"`
  }).join(',')).join('\r\n')
  const blob = new Blob(['﻿' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = '同源运行对比.csv'
  a.click()
  URL.revokeObjectURL(url)
}

async function retryRunAction(fromCheckpoint) {
  const r = run.value?.run
  if (!r?.id || resuming.value) return
  resuming.value = true
  try {
    const res = await retryRun(r.id, props.userId, fromCheckpoint)
    if (!res?.run_id) throw new Error('未返回新任务')
    ElMessage.success(fromCheckpoint
      ? `已从断点续跑（跳过 ${resumeNodes.value.length} 步）`
      : '已重新排队')
    openAgentPanel(res.run_id)
    poll(res.run_id, { label: fromCheckpoint ? '续跑' : '重试' })
  } catch (e) {
    ElMessage.error(e?.response?.data?.detail || '重试失败')
  } finally {
    resuming.value = false
  }
}

function openResult(link) {
  if (link) router.push(link)
}

// 这些工作流的真实入口在业务页，不在智能体中心重复造一套表单。
// 给一个明确的业务页按钮，避免「只有 dry-run，找不到真入口」。
const BUSINESS_LINKS = {
  exam_analysis: { to: '/subject-plan', label: '去真题卷交卷' },
  exam_gen: { to: '/subject-plan', label: '去考纲页 AI 出卷' },
  exam_video: { to: '/subject-plan', label: '交卷后生成讲评' },
}

function businessLink(w) {
  return BUSINESS_LINKS[w.key] || null
}

const NODE_LABELS = {
  plan: '规划',
  retrieve: '检索',
  generate: '生成',
  verify: '校验',
  verify_semantic: '语义复核',
  repair: '修复',
  verify_retry: '复检',
  persist: '落库',
  aggregate: '汇总',
  parse: '解析',
  evaluate: '评估',
  evidence: '取证',
  data: '数据',
  judge: '裁决',
  xiaoji: '小基',
}

function nodeLabel(key) {
  return NODE_LABELS[key] || key
}

function nodeClass(wfKey, nodeKey) {
  if (!run.value || run.value.run?.workflow_key !== wfKey) return ''
  const s = (run.value.steps || []).find(x => x.node_key === nodeKey)
  return s ? s.status : ''
}

function statusText(s) {
  return {
    queued: '排队中', paused: '已暂停', running: '运行中',
    awaiting_confirm: '待确认', confirmed: '已确认',
    completed: '已完成', failed: '失败', cancelled: '已取消',
  }[s] || s
}

function shortId(id) {
  return id ? String(id).slice(0, 8) : '—'
}
</script>

<style scoped>
.wf-card {
  background: color-mix(in srgb, var(--surface, #ffffff) 4%, transparent);
  border: 1px solid rgba(255, 255, 255, .06);
  border-radius: 16px;
  padding: 20px 22px;
  backdrop-filter: blur(20px);
  margin-bottom: 18px;
}
[data-theme="dark"] .wf-card {
  background: color-mix(in srgb, var(--surface, #ffffff) 2%, transparent);
}
.card-head { display: flex; align-items: center; justify-content: space-between; }
.card-title { font-size: 16px; font-weight: 700; color: var(--text-primary); margin: 0; }
.card-head-note { font-size: 11px; color: var(--text-muted); }
.card-desc { font-size: 12px; color: var(--text-muted); margin: 6px 0 14px; line-height: 1.6; }

.metric-row { display: flex; gap: 8px; flex-wrap: wrap; margin-bottom: 14px; }
.m-chip {
  font-size: 11.5px; color: var(--text-secondary);
  background: color-mix(in srgb, var(--surface, #ffffff) 5%, transparent);
  border: 1px solid rgba(255, 255, 255, .06);
  padding: 4px 10px; border-radius: 10px;
}
.m-chip b { color: var(--text-primary); font-variant-numeric: tabular-nums; }

.wf-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
.wf-item {
  border: 1px solid rgba(255, 255, 255, .06);
  background: color-mix(in srgb, var(--surface, #ffffff) 3%, transparent);
  border-radius: 14px; padding: 14px 16px;
}
.wf-item.planned { opacity: .62; }
.wf-head { display: flex; align-items: flex-start; justify-content: space-between; gap: 8px; }
.wf-name { font-size: 14px; font-weight: 700; color: var(--text-primary); margin: 0; }
.wf-key { font-size: 11px; color: var(--text-muted); font-family: ui-monospace, monospace; }
.wf-status { font-size: 11px; padding: 2px 8px; border-radius: 10px; }
.wf-status.ready { color: #0ca30c; background: rgba(12, 163, 12, .10); }
.wf-status.planned { color: var(--text-muted); background: rgba(128, 128, 128, .12); }
.wf-desc { font-size: 12px; color: var(--text-muted); margin: 8px 0 10px; line-height: 1.55; }
.wf-nodes { display: flex; align-items: center; gap: 4px; flex-wrap: wrap; }
.wf-node {
  font-size: 11px; padding: 2px 8px; border-radius: 8px;
  color: var(--text-secondary); background: rgba(128, 128, 128, .10);
}
.wf-node-fan { color: #d48806; background: rgba(250, 178, 25, .12); }
.wf-node.running { color: #d48806; background: rgba(250, 178, 25, .14); }
.wf-node.completed { color: #0ca30c; background: rgba(12, 163, 12, .12); }
.wf-node.failed { color: #f56c6c; background: rgba(245, 108, 108, .12); }
.wf-node.cancelled { color: #f56c6c; background: rgba(245, 108, 108, .08); }
.wf-node.skipped { color: var(--text-muted); background: rgba(128, 128, 128, .08); }
.wf-arrow { font-size: 11px; color: var(--text-muted); }
.wf-run {
  margin-top: 12px; padding: 6px 14px; border-radius: 8px; font-size: 12px;
  cursor: pointer; font-family: inherit; font-weight: 600;
  border: 1px solid color-mix(in srgb, var(--brand) 40%, transparent);
  background: color-mix(in srgb, var(--brand) 15%, transparent);
  color: var(--brand-bright); transition: all .2s ease;
}
.wf-run:hover:not(:disabled) { background: color-mix(in srgb, var(--brand) 25%, transparent); }
.wf-run:disabled { opacity: .5; cursor: not-allowed; }
.wf-room {
  margin-top: 6px;
  border-color: color-mix(in srgb, #f2c94c 46%, transparent);
  background: color-mix(in srgb, #f2c94c 12%, transparent);
}
.wf-room:hover { background: color-mix(in srgb, #f2c94c 22%, transparent); }
.wf-real {
  margin-top: 6px;
  border-color: color-mix(in srgb, #30d158 44%, transparent);
  background: color-mix(in srgb, #30d158 11%, transparent);
}
.wf-real:hover { background: color-mix(in srgb, #30d158 20%, transparent); }

.wf-live {
  margin-top: 14px; border-top: 1px solid rgba(255, 255, 255, .07);
  padding-top: 12px;
}
.live-head { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.live-title { font-size: 13px; font-weight: 600; color: var(--text-primary); font-family: ui-monospace, monospace; }
.live-status { font-size: 11px; padding: 2px 8px; border-radius: 10px; background: rgba(128, 128, 128, .12); color: var(--text-secondary); }
.live-status.running { color: #d48806; background: rgba(250, 178, 25, .14); }
.live-status.completed { color: #0ca30c; background: rgba(12, 163, 12, .12); }
.live-status.failed { color: #f56c6c; background: rgba(245, 108, 108, .12); }
.live-meta { font-size: 11px; color: var(--text-muted); }
.live-steps { display: flex; flex-direction: column; gap: 6px; margin-top: 10px; }
.live-step { display: flex; align-items: center; gap: 8px; font-size: 12px; color: var(--text-secondary); }
.live-step .dot { width: 7px; height: 7px; border-radius: 50%; background: rgba(128, 128, 128, .4); }
.live-step.running .dot { background: #d48806; box-shadow: 0 0 0 3px rgba(250, 178, 25, .18); }
.live-step.completed .dot { background: #0ca30c; }
.live-step.failed .dot { background: #f56c6c; }
.s-key { width: 80px; font-family: ui-monospace, monospace; color: var(--text-primary); }
.s-agent { width: 90px; color: var(--text-muted); }
.s-status { color: var(--text-muted); }
.step-fork {
  margin-left: auto; padding: 1px 5px; border: 0; background: transparent;
  font-family: inherit; font-size: 10px; color: var(--brand-bright);
  cursor: pointer; opacity: .8;
}
.step-fork:hover { opacity: 1; text-decoration: underline; }
.step-fork:disabled { cursor: default; opacity: .45; text-decoration: none; }
.live-empty { font-size: 12px; color: var(--text-muted); }
.live-verify {
  margin-top: 10px; padding: 9px 11px; border-radius: 10px;
  background: rgba(128, 128, 128, .06);
  border: 1px solid rgba(128, 128, 128, .12);
}
.verify-head { display: flex; align-items: center; gap: 8px; }
.verify-title { font-size: 12.5px; font-weight: 600; color: var(--text-primary); }
.verify-meta { margin-left: auto; font-size: 10.5px; color: var(--text-muted); }
.verify-verdict {
  font-size: 11px; padding: 2px 8px; border-radius: 10px;
  background: rgba(128, 128, 128, .14); color: var(--text-secondary);
}
.verify-verdict.pass { color: #0ca30c; background: rgba(12, 163, 12, .12); }
.verify-verdict.partial { color: #d48806; background: rgba(250, 178, 25, .14); }
.verify-verdict.fail,
.verify-verdict.error { color: #f56c6c; background: rgba(245, 108, 108, .12); }
.verify-check {
  display: flex; align-items: center; gap: 8px; margin-top: 6px;
  font-size: 11.5px; color: var(--text-secondary);
}
.verify-check .dot { width: 7px; height: 7px; border-radius: 50%; background: #f56c6c; flex: 0 0 auto; }
.verify-check .dot.ok { background: #0ca30c; }
.verify-name { font-family: ui-monospace, monospace; color: var(--text-primary); }
.verify-detail { color: var(--text-muted); }
.live-compare {
  margin-top: 10px; padding: 9px 11px; border-radius: 10px;
  background: rgba(128, 128, 128, .06);
  border: 1px solid rgba(128, 128, 128, .12);
}
.compare-head {
  display: flex; align-items: center; gap: 8px;
  font-size: 12.5px; font-weight: 600; color: var(--text-primary);
}
.compare-export {
  margin-left: auto; padding: 2px 8px; border-radius: 6px;
  border: 1px solid rgba(128, 128, 128, .24); background: transparent;
  color: var(--text-muted); font-family: inherit; font-size: 10.5px;
  cursor: pointer;
}
.compare-export:hover { color: var(--text-secondary); }
.compare-row {
  display: flex; align-items: center; gap: 8px; margin-top: 6px;
  padding: 4px 6px; border-radius: 7px; cursor: pointer;
  font-size: 11px; color: var(--text-secondary);
}
.compare-row:hover { background: rgba(128, 128, 128, .08); }
.compare-row.current {
  cursor: default;
  background: color-mix(in srgb, var(--brand) 9%, transparent);
}
.compare-time {
  flex: 0 0 96px; color: var(--text-muted);
  font-family: ui-monospace, monospace;
}
.compare-status { flex: 0 0 54px; }
.compare-status.completed { color: #0ca30c; }
.compare-status.failed { color: #f56c6c; }
.compare-status.running { color: #d48806; }
.compare-verdict { flex: 0 0 82px; color: var(--text-muted); }
.compare-verdict.pass { color: #0ca30c; }
.compare-verdict.partial { color: #d48806; }
.compare-verdict.fail,
.compare-verdict.error { color: #f56c6c; }
.compare-changed {
  font-style: normal; font-size: 9px; color: #d48806;
  margin-left: 3px;
}
.compare-cost, .compare-latency { flex: 0 0 96px; color: var(--text-muted); }
.compare-cost.best, .compare-latency.best {
  color: #0ca30c; font-weight: 600;
}
.compare-delta {
  font-style: normal; font-size: 9.5px; margin-left: 3px;
}
.compare-delta.worse { color: #f56c6c; }
.compare-delta.better { color: #0ca30c; }
.compare-open { margin-left: auto; color: var(--brand-bright); font-weight: 600; }
.compare-row.current .compare-open { color: var(--text-muted); }
.live-msgs { margin-top: 10px; display: flex; flex-direction: column; gap: 5px; }
.live-msg { font-size: 12px; color: var(--text-secondary); line-height: 1.55; }
.live-msg b { color: var(--text-primary); margin-right: 6px; }
.msg-kind {
  font-size: 10px; color: var(--text-muted); background: rgba(128, 128, 128, .1);
  padding: 1px 6px; border-radius: 6px; margin-right: 6px;
}
.msg-text { color: var(--text-secondary); }
.live-events { margin-top: 10px; }
.live-events-head {
  cursor: pointer; font-size: 12.5px; color: var(--text-primary);
  display: flex; align-items: center; gap: 8px; list-style: none;
}
.live-events-head::-webkit-details-marker { display: none; }
.live-event-filters {
  display: flex; gap: 6px; flex-wrap: wrap; margin-top: 8px;
}
.ev-filter {
  font-size: 11px; font-family: inherit; cursor: pointer;
  padding: 3px 9px; border-radius: 999px;
  color: var(--text-muted);
  border: 1px solid rgba(128, 128, 128, .22);
  background: transparent;
  transition: color .15s, border-color .15s, background .15s;
}
.ev-filter:hover { color: var(--text-secondary); }
.ev-filter.active {
  color: var(--brand-bright);
  border-color: color-mix(in srgb, var(--brand) 44%, transparent);
  background: color-mix(in srgb, var(--brand) 12%, transparent);
}
.ev-filter-count { margin-left: 4px; opacity: .75; }
.ev-more {
  margin-top: 7px; padding: 3px 10px; border-radius: 999px;
  font-family: inherit; font-size: 11px; cursor: pointer;
  color: var(--text-muted); background: transparent;
  border: 1px dashed rgba(128, 128, 128, .3);
}
.ev-more:hover { color: var(--text-secondary); }
.ev-more:disabled { cursor: default; opacity: .55; }
.live-event-list {
  margin-top: 6px; display: flex; flex-direction: column; gap: 4px;
  max-height: 220px; overflow: auto;
}
.live-event {
  display: flex; gap: 8px; font-size: 11.5px; line-height: 1.5;
  padding: 4px 8px; border-radius: 8px; background: rgba(128, 128, 128, .06);
}
.live-event.sev-error { background: rgba(245, 108, 108, .10); }
.live-event.sev-error .ev-type { color: #f56c6c; }
.live-event.sev-warn { background: rgba(250, 178, 25, .09); }
.live-event.sev-warn .ev-type { color: #d48806; }
.ev-full {
  margin-left: auto; padding: 1px 6px; border-radius: 6px;
  border: 1px solid rgba(128, 128, 128, .24); background: transparent;
  color: var(--brand-bright); font-family: inherit; font-size: 10px;
  cursor: pointer; flex: 0 0 auto;
}
.ev-full:hover { border-color: var(--brand); }
.ev-type {
  flex: 0 0 64px; color: var(--brand-bright); font-weight: 600;
}
.ev-node {
  flex: 0 0 70px; color: var(--text-muted); font-family: ui-monospace, monospace;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.ev-text {
  color: var(--text-secondary); white-space: pre-wrap; word-break: break-word;
}
.live-final {
  margin-top: 10px; font-size: 13px; color: var(--text-primary);
  background: color-mix(in srgb, var(--brand) 8%, transparent);
  border-radius: 10px; padding: 8px 12px;
}
.live-error {
  margin-top: 10px; font-size: 12.5px; color: #f56c6c; line-height: 1.55;
  background: rgba(245, 108, 108, .08); border-radius: 10px; padding: 8px 12px;
}
.live-actions { margin-top: 10px; display: flex; gap: 8px; flex-wrap: wrap; }
.live-actions button {
  font-size: 12px; font-family: inherit; cursor: pointer; font-weight: 600;
  padding: 6px 14px; border-radius: 8px; color: var(--brand-bright);
  border: 1px solid color-mix(in srgb, var(--brand) 40%, transparent);
  background: color-mix(in srgb, var(--brand) 13%, transparent);
}
</style>
