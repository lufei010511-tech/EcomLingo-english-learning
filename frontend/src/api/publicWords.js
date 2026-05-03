import { api } from './request'

export function getPublicWords(skip = 0, limit = 30) {
  const q = new URLSearchParams({ skip: String(skip), limit: String(limit) })
  return api.get(`/public-words?${q.toString()}`)
}

export function createPublicWord(body) {
  return api.post('/public-words', body)
}
