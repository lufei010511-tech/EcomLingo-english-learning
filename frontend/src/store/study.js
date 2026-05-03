import { defineStore } from 'pinia'
import { getStudyQueue, markTooSimple, submitAnswer } from '../api/study'
import { useUserStore } from './user'

export const useStudyStore = defineStore('study', {
  state: () => ({
    queue: [],
    queueMeta: null,
    /** 与当前 queue/meta 对应的后端用户名，用于与登录昵称对齐，避免串号 */
    queueForUser: '',
    currentIndex: 0,
    learned: 0,
    learnedNew: 0,
    learnedWords: [],
    startTime: null,
    loading: false,
    error: null,
    answered: false
  }),

  getters: {
    current: (state) => state.queue[state.currentIndex] || null,
    total: (state) => state.queue.length,
    progress: (state) => ({
      learned: state.learned,
      newWords: state.learnedNew,
      minutes: state.startTime ? Math.max(1, Math.floor((Date.now() - state.startTime) / 60000)) : 0
    })
  },

  actions: {
    /** 登录或切换昵称时调用，清空词汇页会话，避免沿用上一位用户的进度与队列 */
    resetSession() {
      this.queue = []
      this.queueMeta = null
      this.queueForUser = ''
      this.currentIndex = 0
      this.learned = 0
      this.learnedNew = 0
      this.learnedWords = []
      this.startTime = null
      this.error = null
      this.answered = false
    },

    async fetchQueue() {
      this.loading = true
      this.error = null
      const userStore = useUserStore()
      const me = (userStore.nickname || '').trim()
      try {
        let data = null
        for (let attempt = 0; attempt < 2; attempt++) {
          data = await getStudyQueue()
          const fu = (data?.for_user || '').trim()
          if (fu && me && fu !== me) {
            continue
          }
          break
        }
        const fu = (data?.for_user || '').trim()
        if (fu && me && fu !== me) {
          throw new Error('返回数据与当前账号不一致，请重新登录后重试')
        }
        this.queue = Array.isArray(data.items) ? data.items : []
        this.queueMeta = data.meta || null
        this.queueForUser = fu || me
        this.currentIndex = 0
        this.learned = 0
        this.learnedNew = 0
        this.learnedWords = []
        this.startTime = Date.now()
        return this.queue.length
      } catch (e) {
        this.error = e.message || '加载失败，请确认后端已启动'
        this.queue = []
        this.queueMeta = null
        this.queueForUser = ''
        return 0
      } finally {
        this.loading = false
      }
    },

    /** @returns {Promise<boolean>} 是否已成功提交到后端 */
    async answer(result) {
      if (!this.current) return false
      this.loading = true
      this.answered = true
      try {
        await submitAnswer(this.current.word_id, result)
        this.error = null
        this.learned += 1
        if (this.current.queue_role === 'new') this.learnedNew += 1
        this.learnedWords.push({ ...this.current })
        return true
      } catch (e) {
        this.error = e.message || '提交失败'
        return false
      } finally {
        this.loading = false
      }
    },

    next() {
      this.currentIndex += 1
      this.answered = false
    },

    speak() {
      const w = this.current?.word
      if (!w || !('speechSynthesis' in window)) return
      const u = new SpeechSynthesisUtterance(w)
      u.lang = 'en-US'
      u.rate = 0.9
      window.speechSynthesis.cancel()
      window.speechSynthesis.speak(u)
    },

    async markSimple() {
      if (!this.current) return
      this.loading = true
      this.error = null
      try {
        await markTooSimple(this.current.word_id)
        this.learned += 1
        if (this.current.queue_role === 'new') this.learnedNew += 1
        this.learnedWords.push({ ...this.current })
        this.next()
      } catch (e) {
        this.error = e.message || '操作失败'
      } finally {
        this.loading = false
      }
    }
  }
})
