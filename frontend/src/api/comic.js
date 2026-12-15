import request from '@/utils/request'

// ============================================================
// 漫画库（知识漫画，2026-11-23）
// 生成是异步的：ensure 只占位排队，前端轮询 library/status。
// ============================================================

export function ensureComic(data) {
  return request.post('/comic/ensure', data).then(res => res.data)
}

export function getComicLibrary(params = {}) {
  return request.get('/comic/library', { params }).then(res => res.data)
}

export function getComicBook(id) {
  return request.get(`/comic/books/${id}`).then(res => res.data)
}

export function getComicStatus(params) {
  return request.get('/comic/status', { params }).then(res => res.data)
}

export function recordComicView(id) {
  return request.post(`/comic/books/${id}/view`).then(res => res.data).catch(() => null)
}

export function retryComic(id) {
  return request.post(`/comic/books/${id}/retry`).then(res => res.data)
}

export function getComicPools() {
  return request.get('/comic/pools').then(res => res.data)
}

export function comicTTS(data) {
  return request.post('/comic/tts', data).then(res => res.data)
}
