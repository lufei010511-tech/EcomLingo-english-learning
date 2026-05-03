import { api } from './request'

/** 今日队列；兼容旧版「顶层为数组」的响应，统一为 { items, meta } */
export async function getStudyQueue() {
  const data = await api.get('/study/queue')
  if (Array.isArray(data)) {
    return { items: data, meta: null }
  }
  return data
}

export function getSceneStats() {
  return api.get('/study/scene-stats')
}

/** 已掌握单词列表 */
export function getMasteredWords() {
  return api.get('/study/mastered-words')
}

/** 取消掌握并重新进入今日复习队列（可传多个 id） */
export function unmasterWordsBatch(wordIds) {
  return api.post('/study/unmaster-batch', { word_ids: wordIds })
}

export function submitAnswer(wordId, result) {
  return api.post('/study/answer', {
    word_id: wordId,
    result: result
  })
}

export function markTooSimple(wordId) {
  return api.post('/study/mark-simple', { word_id: wordId })
}
