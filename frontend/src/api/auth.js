import request from '@/utils/request'

export function login(loginInput, password) {
  const payload = { login_input: loginInput, password }
  console.log('=== 登录请求体 ===', payload)
  return request.post('/auth/login', payload)
    .then(res => {
      console.log('=== 登录响应 ===', res.data)
      return res.data
    })
}

// 注册：必须携带两份协议的同意标记与版本号（后端会校验并留痕）
export function register(data) {
  return request.post('/auth/register', data)
    .then(res => res.data)
}

export function updateNickname(userId, nickname) {
  return request.put('/auth/update-nickname', { user_id: userId, nickname })
    .then(res => res.data)
}

export function updateBio(userId, bio) {
  return request.put('/auth/update-bio', { user_id: userId, bio })
    .then(res => res.data)
}

export function uploadAvatar(userId, file) {
  const formData = new FormData()
  formData.append('file', file)
  return request.post(`/auth/upload-avatar/${userId}`, formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  }).then(res => res.data)
}

export function updateStatus(userId, status) {
  return request.put('/auth/status', null, {
    params: { user_id: userId, status }
  }).then(res => res.data)
}

export function updateLearningInfo(data) {
  return request.put('/auth/update-learning-info', {
    user_id: data.user_id,
    learning_stage: data.learning_stage || '',
    grade: data.grade || '',
    major: data.major || '',
    learning_goal: data.learning_goal || '',
    difficulty_preference: data.difficulty_preference || '',
    learning_style: data.learning_style || '',
    daily_study_time: data.daily_study_time || ''
  }).then(res => res.data)
}

export function getUserInfo() {
  return Promise.resolve({ success: true, user: null })
}

// ===== 账号主题定制（2026-09-02：品牌色 + 字体方案，跨设备同步） =====
export function getUserTheme(userId) {
  return request.get(`/auth/theme/${userId}`).then(res => res.data).catch(() => null)
}

export function updateUserTheme(userId, data) {
  return request.put('/auth/theme', { user_id: userId, ...data }).then(res => res.data)
}

// ===== 扫码登录（2026-12-11）=====
// 电脑 / 网页创建二维码；手机 App 扫码确认；电脑轮询拿凭证。
export function createQrLogin(data = {}) {
  return request.post('/auth/qr-login/create', data).then(res => res.data)
}

export function pollQrLogin(qrId, pollToken) {
  return request.get(`/auth/qr-login/${qrId}`, {
    params: { poll_token: pollToken }
  }).then(res => res.data)
}
