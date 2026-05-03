import { api } from './request'

/** 通义千问生成预览（需管理员 X-Nickname） */
export function previewAdminWords(body) {
  return api.post('/admin/words/preview', body)
}

/** 确认后写入词库 */
export function importAdminWords(body) {
  return api.post('/admin/words/import', body)
}

export function getAdminStats() {
  return api.get('/admin/stats')
}

export function getAdminWordList(skip = 0, limit = 30) {
  return api.get(`/admin/words/list?skip=${skip}&limit=${limit}`)
}

export function deleteAdminWord(wordId) {
  return api.delete(`/admin/words/${wordId}`)
}
