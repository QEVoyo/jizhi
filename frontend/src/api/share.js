import request from '@/utils/request'

// 分享链接（2026-12-11）
// 公开读取不需要登录；创建 / 列表 / 撤销需要登录。
export function createShare(userId, data) {
  return request.post('/share/links', data, {
    params: { user_id: userId },
  }).then(res => res.data)
}

export function listShares(userId) {
  return request.get('/share/links', {
    params: { user_id: userId },
  }).then(res => res.data)
}

export function revokeShare(userId, id) {
  return request.delete(`/share/links/${id}`, {
    params: { user_id: userId },
  }).then(res => res.data)
}

export function getShare(token) {
  return request.get(`/share/${token}`).then(res => res.data)
}

export function recordShareView(token) {
  return request.post(`/share/${token}/view`).catch(() => null)
}
