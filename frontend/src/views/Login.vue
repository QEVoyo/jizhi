<template>
  <div class="login-page">
    <BubbleBackground />
    <div class="login-container">
      <!-- 桌面版没有落地页可回（守卫会把 / 弹回本页），这个按钮会是死的 -->
      <div v-if="!isDesktop" class="login-back" @click="$router.push('/')">
        <i class="fas fa-arrow-left"></i> 返回首页
      </div>

      <div class="login-header">
        <div class="login-brand">
          <img src="/logo.png" alt="基智" class="login-logo-img" />
          <h1>基智</h1>
        </div>
        <p>多智能体学习助手</p>
      </div>

      <el-tabs v-model="activeTab" class="login-tabs">
        <!-- ===== 用户登录 ===== -->
        <el-tab-pane name="user">
          <template #label>
            <span class="login-tab-label">
              <i class="fas fa-user"></i> 用户登录
            </span>
          </template>
          <el-form @submit.prevent="handleUserLogin">
            <el-form-item>
              <el-input
                v-model="userForm.loginInput"
                placeholder="账号 / 邮箱"
                size="large"
                prefix-icon="User"
              />
            </el-form-item>
            <el-form-item>
              <el-input
                v-model="userForm.password"
                type="password"
                placeholder="密码"
                size="large"
                prefix-icon="Lock"
                @keyup.enter="handleUserLogin"
              />
            </el-form-item>
            <el-form-item>
              <el-checkbox v-model="userRememberMe">记住我</el-checkbox>
            </el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="userLoading"
              @click="handleUserLogin"
              class="submit-btn"
            >
              {{ userLoading ? '登录中...' : '登 录' }}
            </el-button>
          </el-form>
          <div v-if="userError" class="error-msg">{{ userError }}</div>
        </el-tab-pane>

        <!-- ===== 扫码登录 ===== -->
        <el-tab-pane name="qr">
          <template #label>
            <span class="login-tab-label">
              <i class="fas fa-qrcode"></i> 扫码登录
            </span>
          </template>
          <QrLoginPanel
            v-if="activeTab === 'qr'"
            @success="handleQrSuccess"
          />
        </el-tab-pane>

        <!-- ===== 管理员登录 ===== -->
        <el-tab-pane name="admin">
          <template #label>
            <span class="admin-tab-label">
              <i class="fas fa-shield-halved"></i> 管理员登录
            </span>
          </template>
          <el-form @submit.prevent="handleAdminLogin">
            <el-form-item>
              <el-input
                v-model="adminForm.loginInput"
                placeholder="管理员账号 / 邮箱"
                size="large"
                prefix-icon="User"
              />
            </el-form-item>
            <el-form-item>
              <el-input
                v-model="adminForm.password"
                type="password"
                placeholder="密码"
                size="large"
                prefix-icon="Lock"
                @keyup.enter="handleAdminLogin"
              />
            </el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="adminLoading"
              @click="handleAdminLogin"
              class="submit-btn admin-btn"
            >
              {{ adminLoading ? '验证中...' : '管理员登录' }}
            </el-button>
          </el-form>
          <div v-if="adminError" class="error-msg">{{ adminError }}</div>
        </el-tab-pane>

        <!-- ===== 用户注册 ===== -->
        <el-tab-pane name="register">
          <template #label>
            <span class="login-tab-label">
              <i class="fas fa-user-plus"></i> 用户注册
            </span>
          </template>
          <el-form @submit.prevent="handleRegister">
            <el-form-item>
              <el-input
                v-model="registerForm.email"
                placeholder="邮箱"
                size="large"
                prefix-icon="Message"
              />
            </el-form-item>
            <el-form-item>
              <div class="captcha-row">
                <el-input
                  v-model="registerForm.code"
                  placeholder="验证码"
                  size="large"
                  prefix-icon="Key"
                  class="captcha-input"
                />
                <el-button
                  size="large"
                  :loading="sendingCode"
                  :disabled="codeCountdown > 0 || !registerForm.email"
                  @click="handleSendCode"
                  class="captcha-btn"
                >
                  {{ codeCountdown > 0 ? `${codeCountdown}s` : '获取验证码' }}
                </el-button>
              </div>
            </el-form-item>
            <el-form-item>
              <el-input
                v-model="registerForm.password"
                type="password"
                placeholder="密码（至少6位）"
                size="large"
                prefix-icon="Lock"
              />
            </el-form-item>
            <el-form-item>
              <el-input
                v-model="registerForm.confirmPassword"
                type="password"
                placeholder="确认密码"
                size="large"
                prefix-icon="Lock"
              />
            </el-form-item>
            <el-form-item class="agree-form-item">
              <div class="agree-row" :class="{ warn: agreeWarn }">
                <el-checkbox v-model="agreeService" @change="agreeWarn = false" />
                <span class="agree-text">我已阅读并同意</span>
                <button type="button" class="agree-link" @click="openLegal('service')">《用户服务协议》</button>
              </div>
              <div class="agree-row" :class="{ warn: agreeWarn }">
                <el-checkbox v-model="agreePrivacy" @change="agreeWarn = false" />
                <span class="agree-text">我已阅读并同意</span>
                <button type="button" class="agree-link" @click="openLegal('privacy')">《隐私政策》</button>
                <span class="agree-text">（含课堂录音、拍照、AI 处理与离线缓存说明）</span>
              </div>
              <div class="agree-row" :class="{ warn: agreeWarn }">
                <el-checkbox v-model="agreeAdult" @change="agreeWarn = false" />
                <span class="agree-text">我已年满 18 周岁，或已取得监护人同意（未满 14 周岁由监护人代为注册）</span>
              </div>
              <div class="agree-hint">课堂录音、拍照等敏感信息会在首次使用时单独征求同意</div>
              <div v-if="agreeWarn" class="agree-warn">请先分别勾选同意两份协议，并确认年龄与监护人同意，再获取验证码</div>
            </el-form-item>
            <el-button
              type="primary"
              size="large"
              :loading="registerLoading"
              @click="handleRegister"
              class="submit-btn"
            >
              {{ registerLoading ? '注册中...' : '注 册' }}
            </el-button>
          </el-form>
          <div v-if="registerMsg" class="success-msg">{{ registerMsg }}</div>
          <div v-if="registerError" class="error-msg">{{ registerError }}</div>
        </el-tab-pane>
      </el-tabs>
    </div>

    <LegalDialog v-model="legalVisible" :type="legalType" @agree="onLegalAgree" />
  </div>
</template>

<script setup>
import { ref, reactive, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useSessionStore } from '@/stores/session'
import { ElMessage } from 'element-plus'
import BubbleBackground from '@/components/BubbleBackground.vue'
import LegalDialog from '@/components/LegalDialog.vue'
import QrLoginPanel from '@/components/QrLoginPanel.vue'
import { recordAction } from '@/api/career'
import { LEGAL_VERSION } from '@/utils/legalDocs'
import { isDesktop } from '@/desktop'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const sessionStore = useSessionStore()

const activeTab = ref(route.query.tab === 'register' ? 'register' : 'user')
const userLoading = ref(false)
const adminLoading = ref(false)
const registerLoading = ref(false)
const userError = ref('')
const adminError = ref('')
const registerError = ref('')
const registerMsg = ref('')
const userRememberMe = ref(false)

// 注册协议：服务协议 / 隐私政策 / 年龄与监护人确认必须分别主动勾选
// （默认不勾选，合规红线，勿改为 true）
const agreeService = ref(false)
const agreePrivacy = ref(false)
const agreeAdult = ref(false)
const agreeWarn = ref(false)

const allAgreed = () => agreeService.value && agreePrivacy.value && agreeAdult.value
const legalVisible = ref(false)
const legalType = ref('service')

function openLegal(type) {
  legalType.value = type
  legalVisible.value = true
}

function onLegalAgree() {
  if (legalType.value === 'privacy') {
    agreePrivacy.value = true
  } else {
    agreeService.value = true
  }
  agreeWarn.value = false
}

// 登录后回到守卫记下的目标页（如 /qa 提问被拦下来的场景）。
// 只接受站内绝对路径，拒绝 //evil.com 这类协议相对地址。
function postLoginTarget() {
  const r = route.query.redirect
  return typeof r === 'string' && r.startsWith('/') && !r.startsWith('//') ? r : '/home'
}

// 验证码相关
const sendingCode = ref(false)
const codeCountdown = ref(0)
let countdownTimer = null

// 用户登录表单
const userForm = reactive({
  loginInput: '',
  password: ''
})

// 管理员登录表单
const adminForm = reactive({
  loginInput: '',
  password: ''
})

// 注册表单
const registerForm = reactive({
  email: '',
  password: '',
  confirmPassword: '',
  code: ''
})

// ===== 发送验证码 =====
async function handleSendCode() {
  const email = registerForm.email.trim()
  if (!email) { ElMessage.warning('请先填写邮箱'); return }
  if (!email.includes('@')) { ElMessage.warning('邮箱格式不正确'); return }
  // 协议是获取验证码的前置条件：没勾选就一个请求都不发
  if (!allAgreed()) {
    agreeWarn.value = true
    ElMessage.warning('请先分别勾选同意两份协议，并确认年龄与监护人同意')
    // 勾选框挪到了确认密码下面，点验证码时把它滚到视线里
    document.querySelector('.agree-form-item')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    return
  }

  sendingCode.value = true
  try {
    const baseUrl = import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000'
    const res = await fetch(`${baseUrl}/auth/send-code?email=${encodeURIComponent(email)}`, { method: 'POST' })
    const data = await res.json()
    if (data.success) {
      ElMessage.success('验证码已发送，请查收邮箱')
      codeCountdown.value = 60
      if (countdownTimer) clearInterval(countdownTimer)
      countdownTimer = setInterval(() => {
        codeCountdown.value--
        if (codeCountdown.value <= 0) { clearInterval(countdownTimer); countdownTimer = null }
      }, 1000)
    } else {
      ElMessage.error(data.message || '发送失败')
    }
  } catch (error) {
    ElMessage.error('发送验证码失败')
  } finally {
    sendingCode.value = false
  }
}

// ===== 用户登录 =====
async function handleUserLogin() {
  if (!userForm.loginInput || !userForm.password) {
    userError.value = '请输入账号/邮箱和密码'
    return
  }
  userError.value = ''
  userLoading.value = true

  const result = await authStore.login(userForm.loginInput, userForm.password, userRememberMe.value)
  userLoading.value = false

  if (result && result.success) {
    sessionStore.createSession('新对话')
    try { await recordAction(result.user?.id || authStore.user?.id, 'login') } catch (e) {}
    ElMessage.success('登录成功！')
    router.push(postLoginTarget())
  } else {
    userError.value = result?.message || '登录失败'
  }
}

// ===== 扫码登录 =====
async function handleQrSuccess(payload) {
  const result = await authStore.loginWithQr(payload)
  if (result && result.success) {
    sessionStore.createSession('新对话')
    try { await recordAction(result.user?.id || authStore.user?.id, 'login') } catch (e) {}
    ElMessage.success('扫码登录成功！')
    router.push(postLoginTarget())
  } else {
    ElMessage.error(result?.message || '扫码登录失败')
  }
}

// ===== 管理员登录 =====
async function handleAdminLogin() {
  if (!adminForm.loginInput || !adminForm.password) {
    adminError.value = '请输入管理员账号/邮箱和密码'
    return
  }
  adminError.value = ''
  adminLoading.value = true

  const result = await authStore.login(adminForm.loginInput, adminForm.password, false)
  adminLoading.value = false

  if (result && result.success) {
    if (!authStore.user?.is_admin) {
      // 不是管理员，清除登录态
      await authStore.logout()
      adminError.value = '该账号无管理员权限'
      return
    }
    sessionStore.createSession('新对话')
    try { await recordAction(result.user?.id || authStore.user?.id, 'login') } catch (e) {}
    ElMessage.success('管理员登录成功！')
    router.push('/admin')
  } else {
    adminError.value = result?.message || '登录失败'
  }
}

async function handleRegister() {
  const { email, password, confirmPassword, code } = registerForm
  if (!allAgreed()) {
    agreeWarn.value = true
    registerError.value = '请先分别勾选同意两份协议，并确认年龄与监护人同意'
    return
  }
  if (!email || !password || !code) {
    registerError.value = '请填写完整信息'
    return
  }
  if (!email.includes('@')) {
    registerError.value = '邮箱格式不正确'
    return
  }
  if (password.length < 6) {
    registerError.value = '密码至少6位'
    return
  }
  if (password !== confirmPassword) {
    registerError.value = '两次密码不一致'
    return
  }
  registerError.value = ''
  registerMsg.value = ''
  registerLoading.value = true

  const result = await authStore.register({
    email: email,
    password: password,
    code: code,
    nickname: '',
    agreed_service: true,
    agreed_privacy: true,
    adult_confirmed: true,
    legal_version: LEGAL_VERSION
  })

  registerLoading.value = false

  if (result.success) {
    registerMsg.value = '🎉 注册成功！请前往登录'
    registerForm.email = ''
    registerForm.password = ''
    registerForm.confirmPassword = ''
    registerForm.code = ''
    agreeService.value = false
    agreePrivacy.value = false
    agreeAdult.value = false
    agreeWarn.value = false
    // 切换到登录 Tab
    setTimeout(() => {
      activeTab.value = 'user'
    }, 1500)
  } else {
    registerError.value = result.message || '注册失败'
  }
}

// 组件卸载时清除定时器
onUnmounted(() => {
  if (countdownTimer) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
})
</script>

<style scoped>
.login-page {
  height: calc(100vh - var(--jz-top, 0px));
  overflow-y: auto;
  overflow-x: hidden;
  display: flex;
  align-items: center;
  justify-content: center;
  position: relative;
}

.login-container {
  position: relative;
  z-index: 10;
  width: 420px;
  padding: 40px 36px 36px;
  background: color-mix(in srgb, var(--surface, #ffffff) 6%, transparent);
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  border-radius: 20px;
  border: 1px solid var(--line-soft);
  box-shadow: 0 8px 40px rgba(0, 0, 0, 0.04), inset 0 0 60px rgba(255, 255, 255, 0.02);
}

[data-theme="dark"] .login-container {
  background: var(--well);
  border-color: rgba(255, 255, 255, 0.06);
}

.login-back {
  position: absolute;
  top: 14px;
  left: 18px;
  font-size: 13px;
  color: var(--text-muted);
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  align-items: center;
  gap: 6px;
  z-index: 20;
}
.login-back:hover {
  color: var(--text-primary);
  transform: translateX(-2px);
}

.login-header {
  text-align: center;
  margin-bottom: 24px;
}

.login-brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
}

.login-logo-img {
  width: 32px;
  height: 32px;
  object-fit: contain;
  display: block;
}

.login-header h1 {
  font-size: 26px;
  font-weight: 700;
  color: var(--text-primary);
  margin: 0;
}

.login-header p {
  color: var(--text-secondary);
  font-size: 14px;
  margin-top: 2px;
  opacity: 0.6;
}

.login-tabs :deep(.el-tabs__header) {
  margin-bottom: 20px;
  border: none;
}
.login-tabs :deep(.el-tabs__item) {
  font-size: 15px;
  color: var(--text-secondary);
}
.login-tabs :deep(.el-tabs__item.is-active) {
  color: var(--text-primary);
}
.login-tabs :deep(.el-tabs__active-bar) {
  background: var(--text-primary);
}
.login-tabs :deep(.el-tabs__item:hover) {
  color: var(--text-primary);
}

.submit-btn {
  width: 100%;
  margin-top: 4px;
  background: rgba(128, 128, 128, 0.08) !important;
  border: 1px solid rgba(128, 128, 128, 0.12) !important;
  color: var(--text-primary) !important;
  border-radius: 12px !important;
  transition: all 0.3s ease !important;
}
.submit-btn:hover {
  background: rgba(128, 128, 128, 0.14) !important;
  transform: translateY(-2px);
  box-shadow: 0 4px 20px rgba(0, 0, 0, 0.06);
}
.submit-btn:active {
  transform: translateY(0px);
}

/* 管理员按钮金色调 */
.admin-btn {
  background: rgba(245, 158, 11, 0.12) !important;
  border: 1px solid rgba(245, 158, 11, 0.2) !important;
  color: color-mix(in srgb, #f59e0b 70%, var(--text-primary)) !important;
}
.admin-btn:hover {
  background: rgba(245, 158, 11, 0.2) !important;
  box-shadow: 0 4px 20px rgba(245, 158, 11, 0.12);
}

/* 管理员 Tab 标签样式 */
.login-tab-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.login-tab-label i {
  font-size: 13px;
  opacity: 0.72;
}
.login-tabs :deep(.el-tabs__item.is-active) .login-tab-label i {
  opacity: 1;
}
.admin-tab-label {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.admin-tab-label i {
  font-size: 13px;
  color: color-mix(in srgb, #f59e0b 70%, var(--text-primary));
}

.error-msg {
  color: #f56c6c;
  font-size: 13px;
  margin-top: 10px;
  text-align: center;
}
.success-msg {
  color: color-mix(in srgb, #67c23a 65%, var(--text-primary));
  font-size: 13px;
  margin-top: 10px;
  text-align: center;
}

/* ===== 注册协议勾选（默认不勾选） ===== */
.agree-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
  width: 100%;
  font-size: 12.5px;
  line-height: 1.7;
  color: var(--text-secondary);
}
.agree-row :deep(.el-checkbox) {
  margin-right: 0;
  height: auto;
}
.agree-row.warn { color: #f56c6c; }
.agree-text { color: var(--text-secondary); }
.agree-link {
  padding: 0;
  border: 0;
  background: none;
  cursor: pointer;
  color: var(--brand);
  font: inherit;
}
.agree-link:hover { text-decoration: underline; }
.agree-hint {
  font-size: 11.5px;
  color: var(--text-muted);
  margin-top: 2px;
}
.agree-warn {
  font-size: 12px;
  color: #f56c6c;
  margin-top: 3px;
}
.agree-form-item { margin-bottom: 12px; }
.agree-form-item :deep(.el-form-item__content) { line-height: 1.6; }

/* ✅ 验证码行 */
.captcha-row {
  display: flex;
  gap: 10px;
  width: 100%;
}
.captcha-input {
  flex: 1;
}
.captcha-btn {
  flex-shrink: 0;
  width: 130px;
  background: rgba(128, 128, 128, 0.06) !important;
  border: 1px solid rgba(128, 128, 128, 0.10) !important;
  color: var(--text-primary) !important;
  border-radius: 12px !important;
}
.captcha-btn:hover:not(:disabled) {
  background: rgba(128, 128, 128, 0.12) !important;
}
.captcha-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

:deep(.el-input__wrapper) {
  background: rgba(128, 128, 128, 0.05) !important;
  border: 1px solid rgba(128, 128, 128, 0.08) !important;
  border-radius: 12px !important;
  box-shadow: inset 0 1px 4px rgba(0, 0, 0, 0.02) !important;
}
:deep(.el-input__wrapper:hover) {
  border-color: rgba(128, 128, 128, 0.15) !important;
}
:deep(.el-input__wrapper.is-focus) {
  border-color: rgba(128, 128, 128, 0.2) !important;
  box-shadow: inset 0 1px 8px rgba(0, 0, 0, 0.04) !important;
}
:deep(.el-input__inner) {
  color: var(--text-primary) !important;
}
:deep(.el-input__prefix) {
  color: var(--text-muted) !important;
}

:deep(.el-checkbox__inner) {
  background: color-mix(in srgb, var(--surface, #ffffff) 8%, transparent) !important;
  border-color: rgba(128, 128, 128, 0.3) !important;
  transition: all 0.3s ease !important;
}
:deep(.el-checkbox__inner:hover) {
  border-color: rgba(128, 128, 128, 0.5) !important;
}
:deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background: var(--brand) !important;
  border-color: var(--brand) !important;
}
:deep(.el-checkbox__input.is-checked .el-checkbox__inner::after) {
  border-color: var(--brand-on) !important;
}
:deep(.el-checkbox__label) {
  color: var(--text-secondary) !important;
}

[data-theme="dark"] :deep(.el-checkbox__inner) {
  background: color-mix(in srgb, var(--surface, #ffffff) 4%, transparent) !important;
  border-color: var(--line) !important;
}
[data-theme="dark"] :deep(.el-checkbox__inner:hover) {
  border-color: var(--line-strong) !important;
}
[data-theme="dark"] :deep(.el-checkbox__input.is-checked .el-checkbox__inner) {
  background: var(--brand) !important;
  border-color: var(--brand) !important;
}
</style>