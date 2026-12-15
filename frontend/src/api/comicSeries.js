import request from '@/utils/request'

// ============================================================
// 考纲漫画书（2026-11-24）：书 → 章 → 节
// 节是最小生成/阅读单位；ensure 只排队。
// ============================================================

export function ensureSeries(data) {
  return request.post('/comic/series/ensure', data).then(res => res.data)
}

export function getSeriesLibrary(params = {}) {
  return request.get('/comic/series', { params }).then(res => res.data)
}

export function getSeriesDetail(id) {
  return request.get(`/comic/series/${id}`).then(res => res.data)
}

export function recordSeriesView(id) {
  return request.post(`/comic/series/${id}/view`).then(res => res.data).catch(() => null)
}

export function getSectionDetail(id) {
  return request.get(`/comic/sections/${id}`).then(res => res.data)
}

export function ensureSection(id) {
  return request.post(`/comic/sections/${id}/ensure`).then(res => res.data)
}

export function retrySection(id) {
  return request.post(`/comic/sections/${id}/retry`).then(res => res.data)
}

export function recordSectionView(id) {
  return request.post(`/comic/sections/${id}/view`).then(res => res.data).catch(() => null)
}
