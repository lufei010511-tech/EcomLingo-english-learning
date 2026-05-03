import { api } from './request'

/** 生成试卷（需登录）；题型与题量自选 */
export function postExamPaper(body) {
  return api.post('/exam/paper', body)
}

/** 兼容：仅词汇题 */
export function getVocabExam(limit = 10) {
  return api.get(`/exam/vocab?limit=${limit}`)
}

/** 提交成绩；detailJson 为错题摘要 JSON 字符串 */
export function submitExam(correctCount, totalCount, paperType = 'mixed', detailJson = null) {
  return api.post('/exam/submit', {
    correct_count: correctCount,
    total_count: totalCount,
    paper_type: paperType,
    detail_json: detailJson
  })
}

export function getLatestResult() {
  return api.get('/exam/latest')
}
