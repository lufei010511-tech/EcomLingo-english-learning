import { api } from './request'

export function getNotebook() {
  return api.get('/notebook')
}

export function addToNotebook(wordId) {
  return api.post('/notebook/add', { word_id: wordId })
}

/** 批量加入生词本（含从未学习过的词） */
export function batchAddToNotebook(wordIds) {
  return api.post('/notebook/batch-add', { word_ids: wordIds })
}

/** 从英文文本匹配词库词条后加入生词本（听说例句等） */
export function addNotebookFromEnglish(text) {
  return api.post('/notebook/add-from-english', { text: text || '' })
}

export function batchRemove(wordIds) {
  return api.post('/notebook/batch-remove', { word_ids: wordIds })
}

export function addWordsToStudy(wordIds) {
  return api.post('/notebook/add-to-study', { word_ids: wordIds })
}
