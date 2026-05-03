import { api } from './request'

export function getSentence() {
  return api.get('/speaking/next')
}

export function recordSentencePractice(sentenceId, queueRole) {
  const body = { sentence_id: sentenceId }
  if (queueRole) body.queue_role = queueRole
  return api.post('/speaking/practice', body)
}

export function markSpeakingSentenceSimple(sentenceId, queueRole) {
  const body = { sentence_id: sentenceId }
  if (queueRole) body.queue_role = queueRole
  return api.post('/speaking/mark-simple', body)
}

export function getMasteredSentences() {
  return api.get('/speaking/mastered-sentences')
}

/** 今日（服务端按北京时间）已练习的句子列表，用于「今日句子总结」 */
export function getSpeakingTodaySummary() {
  return api.get('/speaking/today-summary')
}

export function unmasterSentencesBatch(sentenceIds) {
  return api.post('/speaking/unmaster-sentences-batch', { sentence_ids: sentenceIds })
}
