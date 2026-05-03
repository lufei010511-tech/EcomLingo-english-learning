import { api } from './request'

export function getPlan() {
  return api.get('/plan')
}

export function savePlan(payload) {
  return api.post('/plan', payload)
}

/** 登录引导：仅提交 1～3 个学习场景 */
export function saveLearningScenes(learningScenes) {
  return api.post('/plan/learning-scenes', { learning_scenes: learningScenes })
}
