import request from '@/utils/request'

/** 随堂记录：屏幕关键帧 + 带时间戳的转写 → 按页笔记。 */
export function analyzeClassSession(userId, payload) {
  return request.post('/classroom/analyze', payload, {
    params: { user_id: userId },
    timeout: 300000,
  }).then(res => res.data)
}

/** 课中实时纪要：最近一段转写 → 短摘要，约每 2 分钟刷新。 */
export function liveClassSummary(userId, payload) {
  return request.post('/classroom/live-summary', payload, {
    params: { user_id: userId },
    timeout: 90000,
  }).then(res => res.data)
}

/** 解析本课资料（PPT / PDF / Word / Excel / 文本 / 图片），只返回文本。 */
export function parseClassMaterial(userId, file) {
  const form = new FormData()
  form.append('file', file)
  return request.post('/classroom/material', form, {
    params: { user_id: userId },
    timeout: 180000,
    headers: { 'Content-Type': 'multipart/form-data' },
  }).then(res => res.data)
}

/** 按笔记里的知识点生成题目并打包成题集。 */
export function generateClassQuestions(userId, payload) {
  return request.post('/classroom/actions/questions', payload, {
    params: { user_id: userId },
    timeout: 240000,
  }).then(res => res.data)
}

/** 按笔记里的知识点排队生成漫画（复用漫画库 ensure）。 */
export function generateClassComics(userId, payload) {
  return request.post('/classroom/actions/comics', payload, {
    params: { user_id: userId },
    timeout: 120000,
  }).then(res => res.data)
}

/** 保存 / 读取 / 删除随堂记录会话。 */
export function saveClassSession(userId, payload) {
  return request.post('/classroom/sessions', payload, {
    params: { user_id: userId },
    timeout: 60000,
  }).then(res => res.data)
}

export function listClassSessions(userId, limit = 20) {
  return request.get('/classroom/sessions', {
    params: { user_id: userId, limit },
  }).then(res => res.data)
}

export function getClassSession(userId, sessionId) {
  return request.get(`/classroom/sessions/${sessionId}`, {
    params: { user_id: userId },
  }).then(res => res.data)
}

export function deleteClassSession(userId, sessionId) {
  return request.delete(`/classroom/sessions/${sessionId}`, {
    params: { user_id: userId },
  }).then(res => res.data)
}

/** 带版本号的增量更新；版本不匹配返回 409。 */
export function patchClassSession(userId, sessionId, payload) {
  return request.patch(`/classroom/sessions/${sessionId}`, payload, {
    params: { user_id: userId },
    timeout: 60000,
  }).then(res => res.data)
}

/** 版本冲突时的「另存副本」：复制当前会话，可带上本地修改。 */
export function copyClassSession(userId, sessionId, payload = {}) {
  return request.post(`/classroom/sessions/${sessionId}/copy`, payload, {
    params: { user_id: userId },
    timeout: 60000,
  }).then(res => res.data)
}

/** 用修正后的转写 / 术语重新生成笔记。 */
export function reanalyzeClassSession(userId, sessionId, payload = {}) {
  return request.post(`/classroom/sessions/${sessionId}/reanalyze`, payload, {
    params: { user_id: userId },
    timeout: 180000,
  }).then(res => res.data)
}

export function listClassSessionVersions(userId, sessionId, limit = 20) {
  return request.get(`/classroom/sessions/${sessionId}/versions`, {
    params: { user_id: userId, limit },
  }).then(res => res.data)
}
