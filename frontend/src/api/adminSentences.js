import { api } from './request'

export function previewAdminSentences(body) {
  return api.post('/admin/sentences/preview', body)
}

export function importAdminSentences(body) {
  return api.post('/admin/sentences/import', body)
}

export function getAdminSentenceList(skip = 0, limit = 30) {
  return api.get(`/admin/sentences/list?skip=${skip}&limit=${limit}`)
}

export function deleteAdminSentence(sentenceId) {
  return api.delete(`/admin/sentences/${sentenceId}`)
}
