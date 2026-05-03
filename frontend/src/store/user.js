import { defineStore } from 'pinia'

const TOKEN_KEY = 'crossborder_token'
const LEGACY_NICK_KEY = 'crossborder_nickname'

export const useUserStore = defineStore('user', {
  state: () => ({
    token: (() => {
      try {
        return localStorage.getItem(TOKEN_KEY) || ''
      } catch {
        return ''
      }
    })(),
    email: '',
    nickname: '',
    isAdmin: false,
    /** 是否已从 /plan 拉取过学习场景状态（用于路由守卫） */
    learningProfileReady: false,
    /** 用户已选学习场景（1～3）；未完成选择时为空数组 */
    learningScenes: [],
    /** 管理员配置的候选场景 */
    availableLearningScenes: []
  }),

  getters: {
    isLoggedIn: (state) => !!(state.token || '').trim(),
    needsLearningSceneSelection: (state) =>
      state.learningProfileReady && (state.learningScenes || []).length === 0
  },

  actions: {
    /** 登录/注册成功后写入（含 JWT 与用户信息） */
    setSessionFromAuth(data) {
      const t = (data?.access_token || '').trim()
      const u = data?.user || {}
      if (!t) return false
      this.token = t
      this.email = (u.email || '').trim()
      this.nickname = (u.username || '').trim()
      this.isAdmin = !!u.is_admin
      try {
        localStorage.setItem(TOKEN_KEY, t)
        localStorage.removeItem(LEGACY_NICK_KEY)
      } catch {
        /* ignore */
      }
      this.resetLearningProfile()
      return true
    },

    async refreshAuthProfile() {
      const { getAuthMe } = await import('../api/auth')
      const u = await getAuthMe()
      this.email = (u.email || '').trim()
      this.nickname = (u.username || '').trim()
      this.isAdmin = !!u.is_admin
    },

    logout() {
      this.token = ''
      this.email = ''
      this.nickname = ''
      this.isAdmin = false
      try {
        localStorage.removeItem(TOKEN_KEY)
        localStorage.removeItem(LEGACY_NICK_KEY)
      } catch {
        /* ignore */
      }
      this.resetLearningProfile()
    },

    resetLearningProfile() {
      this.learningProfileReady = false
      this.learningScenes = []
      this.availableLearningScenes = []
    },

    /** 从服务端同步学习场景；登录后或保存场景后调用 */
    async refreshLearningProfile() {
      const { getPlan } = await import('../api/plan')
      const p = await getPlan()
      this.availableLearningScenes = Array.isArray(p.available_learning_scenes)
        ? [...p.available_learning_scenes]
        : []
      this.learningScenes = Array.isArray(p.learning_scenes) ? [...p.learning_scenes] : []
      this.learningProfileReady = true
    },

    applyLearningProfileFromPlan(p) {
      if (!p) return
      this.availableLearningScenes = Array.isArray(p.available_learning_scenes)
        ? [...p.available_learning_scenes]
        : []
      this.learningScenes = Array.isArray(p.learning_scenes) ? [...p.learning_scenes] : []
      this.learningProfileReady = true
    }
  }
})
