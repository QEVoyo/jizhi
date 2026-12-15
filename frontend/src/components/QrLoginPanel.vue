<template>
  <div class="qr-login-panel">
    <div class="qr-card">
      <div v-if="loading" class="qr-placeholder">
        <span class="qr-spinner"></span>
        <span>正在生成二维码…</span>
      </div>
      <img
        v-else-if="qrImage"
        :src="qrImage"
        alt="扫码登录二维码"
        class="qr-image"
      />
      <div v-else class="qr-placeholder qr-error">
        {{ error || '二维码暂时不可用' }}
      </div>
      <div class="qr-status" :class="statusClass">{{ statusText }}</div>
    </div>

    <div class="qr-actions">
      <el-button text size="small" :disabled="loading" @click="refresh">
        刷新二维码
      </el-button>
      <span class="qr-countdown">{{ countdownText }}</span>
    </div>

    <p class="qr-tip">
      打开手机基智 App，点「扫一扫」扫描上方二维码，在手机上确认登录。
    </p>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, ref } from 'vue'
import { createQrLogin, pollQrLogin } from '@/api/auth'

const emit = defineEmits(['success'])

const loading = ref(true)
const error = ref('')
const qrImage = ref('')
const qrId = ref('')
const pollToken = ref('')
const status = ref('pending')
const expiresAt = ref(0)
const remaining = ref(0)

let pollTimer = null
let countdownTimer = null

const statusText = computed(() => {
  switch (status.value) {
    case 'scanned':
      return '已扫码，请在手机上确认'
    case 'approved':
      return '登录成功，正在进入…'
    case 'rejected':
      return '已在手机上取消，请刷新重试'
    case 'expired':
      return '二维码已过期，请刷新'
    case 'consumed':
      return '二维码已使用，请刷新'
    default:
      return '请用基智 App 扫码'
  }
})

const statusClass = computed(() => ({
  scanned: status.value === 'scanned',
  error:
    status.value === 'rejected' ||
    status.value === 'expired' ||
    status.value === 'consumed',
}))

const countdownText = computed(() => {
  if (remaining.value <= 0) return '已过期'
  return `${remaining.value}s 后过期`
})

function stopTimers() {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
}

function tickCountdown() {
  remaining.value = Math.max(
    0,
    Math.ceil((expiresAt.value - Date.now()) / 1000),
  )
}

async function start() {
  stopTimers()
  loading.value = true
  error.value = ''
  qrImage.value = ''
  status.value = 'pending'
  try {
    const res = await createQrLogin({ device_name: '网页版' })
    qrImage.value = res.qr_image || ''
    qrId.value = res.qr_id || ''
    pollToken.value = res.poll_token || ''
    const parsed = Date.parse(res.expires_at || '')
    expiresAt.value = Number.isFinite(parsed)
      ? parsed
      : Date.now() + 120 * 1000
    remaining.value = Math.max(
      0,
      Math.ceil((expiresAt.value - Date.now()) / 1000),
    )
    if (!qrImage.value || !qrId.value || !pollToken.value) {
      throw new Error('二维码数据不完整')
    }
    loading.value = false
    countdownTimer = setInterval(tickCountdown, 1000)
    pollTimer = setInterval(poll, 2000)
  } catch (e) {
    loading.value = false
    error.value =
      e?.response?.data?.detail || e?.message || '二维码生成失败，请刷新'
  }
}

async function poll() {
  if (!qrId.value || !pollToken.value) return
  if (['approved', 'rejected', 'expired', 'consumed'].includes(status.value)) {
    stopTimers()
    return
  }
  if (remaining.value <= 0) {
    status.value = 'expired'
    stopTimers()
    return
  }
  try {
    const res = await pollQrLogin(qrId.value, pollToken.value)
    status.value = res.status || 'pending'
    if (status.value === 'approved') {
      stopTimers()
      emit('success', res)
    } else if (['rejected', 'expired', 'consumed'].includes(status.value)) {
      stopTimers()
    }
  } catch (e) {
    if (e?.response?.status === 404) {
      status.value = 'expired'
      stopTimers()
    }
    // 网络抖动：下一轮继续
  }
}

function refresh() {
  start()
}

start()

onBeforeUnmount(stopTimers)
</script>

<style scoped>
.qr-login-panel {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;
  padding: 6px 0 2px;
}
.qr-card {
  width: 224px;
  padding: 13px;
  border-radius: 18px;
  background: var(--card-bg, rgba(255, 255, 255, 0.85));
  border: 1px solid var(--border-color, rgba(0, 0, 0, 0.08));
  box-shadow: var(--shadow, 0 8px 28px rgba(0, 0, 0, 0.08));
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.qr-image {
  display: block;
  width: 196px;
  height: 196px;
  border-radius: 10px;
  background: #fff;
  object-fit: contain;
}
.qr-placeholder {
  width: 196px;
  height: 196px;
  border-radius: 10px;
  background: color-mix(in srgb, var(--text-primary, #1a1a2e) 5%, transparent);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 10px;
  font-size: 12px;
  color: var(--text-muted, #888);
  text-align: center;
  padding: 12px;
  box-sizing: border-box;
}
.qr-error {
  color: var(--danger, #d64545);
}
.qr-spinner {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  border: 2px solid color-mix(in srgb, var(--brand, #409eff) 25%, transparent);
  border-top-color: var(--brand, #409eff);
  animation: qr-spin 0.8s linear infinite;
}
@keyframes qr-spin {
  to { transform: rotate(360deg); }
}
.qr-status {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-secondary, #4a4a6a);
  text-align: center;
  min-height: 20px;
}
.qr-status.scanned {
  color: var(--brand, #409eff);
}
.qr-status.error {
  color: var(--danger, #d64545);
}
.qr-actions {
  display: flex;
  align-items: center;
  gap: 14px;
}
.qr-countdown {
  font-size: 11px;
  color: var(--text-muted, #888);
}
.qr-tip {
  max-width: 280px;
  margin: 0;
  font-size: 12px;
  line-height: 1.65;
  color: var(--text-muted, #888);
  text-align: center;
}
</style>
