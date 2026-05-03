<template>
  <div class="me page-shell">
    <AppTopBar :nickname="nickname" />

    <main class="me-main">
      <section class="me-profile editorial-shadow">
        <div class="me-avatar-lg">{{ initial }}</div>
        <div>
          <h2 class="wp-page-title me-name">{{ nickname }}</h2>
          <p v-if="userStore.email" class="wp-muted sm me-email">{{ userStore.email }}</p>
          <p class="wp-muted">{{ APP_NAME }} — 每天进步一点点</p>
        </div>
      </section>

      <nav v-if="isAdmin" class="me-menu editorial-shadow me-admin-block">
        <p class="me-admin-label">管理员功能</p>
        <router-link to="/admin/words" class="me-item">
          <span class="material-symbols-outlined">library_add</span>
          <span class="me-item-mid">
            <span class="me-item-title">词库调整</span>
            <span v-if="usersFinishedWordLibrary > 0" class="me-lib-hint">
              有 {{ usersFinishedWordLibrary }} 位用户已学完当前词库，建议扩充
            </span>
          </span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/admin/sentences" class="me-item">
          <span class="material-symbols-outlined">subtitles</span>
          <span class="me-item-mid">
            <span class="me-item-title">语句库调整</span>
            <span v-if="usersFinishedSentenceLibrary > 0" class="me-lib-hint">
              有 {{ usersFinishedSentenceLibrary }} 位用户已练完全部语句，建议扩充
            </span>
          </span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/admin/users-progress" class="me-item">
          <span class="material-symbols-outlined">monitoring</span>
          <span class="me-item-mid">
            <span class="me-item-title">用户学习进度</span>
          </span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/admin/xhs-dialogues" class="me-item">
          <span class="material-symbols-outlined">sync</span>
          <span class="me-item-mid">
            <span class="me-item-title">小红书对话同步</span>
          </span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
      </nav>

      <nav class="me-menu editorial-shadow">
        <router-link to="/public-words" class="me-item">
          <span class="material-symbols-outlined">public</span>
          <span>公共词库</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/notebook" class="me-item">
          <span class="material-symbols-outlined">style</span>
          <span>生词本</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/plan" class="me-item">
          <span class="material-symbols-outlined">event_note</span>
          <span>学习计划</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/mastered-words" class="me-item">
          <span class="material-symbols-outlined">verified</span>
          <span>已掌握单词</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/mastered-sentences" class="me-item">
          <span class="material-symbols-outlined">closed_caption</span>
          <span>已掌握句子</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <router-link to="/exam" class="me-item">
          <span class="material-symbols-outlined">quiz</span>
          <span>阶段性自测</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </router-link>
        <button type="button" class="me-item" @click="switchUser">
          <span class="material-symbols-outlined">logout</span>
          <span>切换账号</span>
          <span class="material-symbols-outlined me-chev">chevron_right</span>
        </button>
      </nav>
    </main>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { APP_NAME } from '../constants/branding'
import { useStudyStore } from '../store/study'
import { getAdminStats } from '../api/adminWords'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const router = useRouter()
const userStore = useUserStore()
const studyStore = useStudyStore()
const nickname = computed(() => userStore.nickname || '同学')
const initial = computed(() => nickname.value.trim().slice(0, 1).toUpperCase())
const isAdmin = computed(() => userStore.isAdmin)

const usersFinishedWordLibrary = ref(0)
const usersFinishedSentenceLibrary = ref(0)

async function loadLibraryAlerts() {
  if (!isAdmin.value) return
  try {
    const s = await getAdminStats()
    usersFinishedWordLibrary.value = Number(s.users_finished_word_library) || 0
    usersFinishedSentenceLibrary.value = Number(s.users_finished_sentence_library) || 0
  } catch {
    usersFinishedWordLibrary.value = 0
    usersFinishedSentenceLibrary.value = 0
  }
}

onMounted(() => {
  loadLibraryAlerts()
})

watch(isAdmin, (v) => {
  if (v) loadLibraryAlerts()
})

function switchUser() {
  studyStore.resetSession()
  userStore.logout()
  router.replace('/login')
}
</script>

<style scoped>
.me-main {
  padding-top: 12px;
  padding-bottom: 16px;
}

.me-profile {
  display: flex;
  align-items: center;
  gap: 18px;
  padding: 22px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  margin-bottom: 22px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.me-avatar-lg {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: linear-gradient(145deg, var(--wp-primary), #0a7c5f);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-app);
  font-size: var(--text-title);
  font-weight: 800;
  border: 3px solid rgba(6, 78, 59, 0.2);
}

.me-name {
  margin-bottom: 4px;
}

.me-email {
  margin: 0 0 4px;
}

.me-admin-block {
  margin-bottom: 16px;
}

.me-admin-label {
  margin: 0;
  padding: 10px 16px 6px;
  font-size: var(--text-caption);
  font-weight: 800;
  color: var(--wp-primary);
  letter-spacing: 0.02em;
}

.me-menu {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  overflow: hidden;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.me-item {
  display: flex;
  align-items: center;
  gap: 14px;
  width: 100%;
  padding: 14px 16px;
  border-bottom: 1px solid var(--wp-surface-low);
  font-size: var(--text-body);
  font-weight: 600;
  text-align: left;
  color: inherit;
  background: none;
  transition: background 0.15s ease;
}

@media (hover: hover) {
  .me-item:hover {
    background: rgba(6, 78, 59, 0.045);
  }
}

.me-item:last-child {
  border-bottom: none;
}

.me-item .material-symbols-outlined:first-child {
  color: var(--wp-primary);
  font-size: 24px;
}

/* 第二列（标题或 me-item-mid）占满中间区域，右侧对齐 chevron */
.me-item > span:nth-child(2) {
  flex: 1;
  min-width: 0;
}

.me-item-mid {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: row;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px 10px;
}

.me-item-title {
  font-weight: 600;
  flex-shrink: 0;
}

.me-lib-hint {
  font-size: 11px;
  font-weight: 700;
  line-height: 1.35;
  color: #b45309;
  text-align: right;
  flex: 1 1 8rem;
  min-width: 0;
}

.me-chev {
  color: var(--wp-outline);
  font-size: 22px;
}
</style>
