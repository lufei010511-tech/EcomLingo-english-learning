import { api } from './request'

export function getDialogueNotes(skip = 0, limit = 30) {
  return api.get(`/dialogues/notes?skip=${skip}&limit=${limit}`)
}

export function getDialogueNote(noteDbId) {
  return api.get(`/dialogues/notes/${noteDbId}`)
}

/** 学习队列：下一篇未标记已学完的对话（需登录 X-Nickname） */
export function getDialogueStudyNext() {
  return api.get('/dialogues/study/next')
}

/** 将某篇标记为已学完 */
export function postDialogueStudyComplete(noteDbId) {
  return api.post(`/dialogues/study/complete/${noteDbId}`, {})
}

export function postXhsDialogueSync(body = {}) {
  return api.post('/admin/xhs-dialogues/sync', body)
}

export function postXhsPurgeAllNotes(confirm = true) {
  return api.post('/admin/xhs-dialogues/notes/purge-all', { confirm })
}

export function postXhsOcrAllNotes() {
  return api.post('/admin/xhs-dialogues/notes/ocr-all', {})
}

export function getXhsMcpHealth() {
  return api.get('/admin/xhs-dialogues/health')
}

export function getAdminXhsNotes(skip = 0, limit = 50) {
  return api.get(`/admin/xhs-dialogues/notes?skip=${skip}&limit=${limit}`)
}

export function getAdminXhsNote(noteDbId) {
  return api.get(`/admin/xhs-dialogues/notes/${noteDbId}`)
}

export function postXhsRetryOcr(noteDbId) {
  return api.post(`/admin/xhs-dialogues/notes/${noteDbId}/retry-ocr`, {})
}

export function postXhsNoteHidden(noteDbId, hidden) {
  return api.post(`/admin/xhs-dialogues/notes/${noteDbId}/hidden`, { hidden })
}

export function getXhsSyncRuns(limit = 20) {
  return api.get(`/admin/xhs-dialogues/sync-runs?limit=${limit}`)
}

export function deleteXhsNote(noteDbId) {
  return api.delete(`/admin/xhs-dialogues/notes/${noteDbId}`)
}

export function deleteXhsSyncRun(runId) {
  return api.delete(`/admin/xhs-dialogues/sync-runs/${runId}`)
}
