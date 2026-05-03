import { createRouter, createWebHistory } from 'vue-router'
import { useUserStore } from '../store/user'
import { APP_NAME } from '../constants/branding'

const routes = [
  { path: '/login', name: 'Login', component: () => import('../views/Login.vue'), meta: { title: '登录', public: true } },
  { path: '/', name: 'Study', component: () => import('../views/Study.vue'), meta: { title: '词汇' } },
  { path: '/summary', name: 'Summary', component: () => import('../views/Summary.vue'), meta: { title: '今日总结' } },
  { path: '/notebook', name: 'Notebook', component: () => import('../views/Notebook.vue'), meta: { title: '生词本' } },
  {
    path: '/mastered-words',
    name: 'MasteredWords',
    component: () => import('../views/MasteredWords.vue'),
    meta: { title: '已掌握单词' }
  },
  {
    path: '/mastered-sentences',
    name: 'MasteredSentences',
    component: () => import('../views/MasteredSentences.vue'),
    meta: { title: '已掌握句子' }
  },
  { path: '/speaking', name: 'Speaking', component: () => import('../views/Speaking.vue'), meta: { title: '听说' } },
  {
    path: '/speaking/summary',
    name: 'SpeakingSummary',
    component: () => import('../views/SpeakingSummary.vue'),
    meta: { title: '今日句子总结' }
  },
  { path: '/plan', name: 'Plan', component: () => import('../views/Plan.vue'), meta: { title: '学习计划' } },
  { path: '/exam', name: 'Exam', component: () => import('../views/Exam.vue'), meta: { title: '阶段性自测' } },
  {
    path: '/dialogues',
    name: 'DialogueList',
    component: () => import('../views/DialogueList.vue'),
    meta: { title: '对话' }
  },
  {
    path: '/dialogues/:id',
    name: 'DialogueDetail',
    component: () => import('../views/DialogueDetail.vue'),
    meta: { title: '对话详情' }
  },
  { path: '/me', name: 'Me', component: () => import('../views/Me.vue'), meta: { title: '我的' } },
  {
    path: '/public-words',
    name: 'PublicWordBank',
    component: () => import('../views/PublicWordBank.vue'),
    meta: { title: '公共词库' }
  },
  {
    path: '/admin/words',
    name: 'AdminWords',
    component: () => import('../views/AdminWords.vue'),
    meta: { title: '词库调整', adminOnly: true }
  },
  {
    path: '/admin/sentences',
    name: 'AdminSentences',
    component: () => import('../views/AdminSentences.vue'),
    meta: { title: '语句库调整', adminOnly: true }
  },
  {
    path: '/admin/users-progress',
    name: 'AdminUserProgress',
    component: () => import('../views/AdminUserProgress.vue'),
    meta: { title: '用户学习进度', adminOnly: true }
  },
  {
    path: '/admin/xhs-dialogues',
    name: 'AdminXhsDialogues',
    component: () => import('../views/AdminXhsDialogues.vue'),
    meta: { title: '小红书对话同步', adminOnly: true }
  }
]

const router = createRouter({ history: createWebHistory(), routes })

router.beforeEach(async (to) => {
  const user = useUserStore()
  if (!to.meta.public && !user.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  if (!to.meta.public && user.isLoggedIn && (user.token || '').trim() && !(user.nickname || '').trim()) {
    try {
      await user.refreshAuthProfile()
    } catch {
      user.logout()
      return { path: '/login', query: { redirect: to.fullPath } }
    }
  }
  if (to.meta.adminOnly && !user.isAdmin) {
    return { path: '/me' }
  }
  // 已登录用户访问登录页：未完成场景选择时允许停留（needScenes=1）
  if (to.path === '/login' && user.isLoggedIn && to.query.needScenes !== '1') {
    return { path: '/' }
  }
  // 必须已选 1～3 个学习场景后才能进入应用（除登录页）
  if (!to.meta.public && user.isLoggedIn && to.path !== '/login') {
    if (!user.learningProfileReady) {
      try {
        await user.refreshLearningProfile()
      } catch {
        return { path: '/login', query: { redirect: to.fullPath } }
      }
    }
    if (user.learningScenes.length === 0) {
      return {
        path: '/login',
        query: { needScenes: '1', redirect: to.fullPath }
      }
    }
  }
})

router.afterEach((to) => {
  document.title = to.meta?.title ? `${to.meta.title} · ${APP_NAME}` : APP_NAME
})

export default router
