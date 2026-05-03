<template>
  <div class="summary page-shell">
    <AppTopBar show-back :nickname="nickname" @back="goBack" />

    <main class="sum-main">
      <section class="sum-hero">
        <h2 class="wp-page-title sum-title">今日学习总结</h2>
        <p class="wp-muted">表现出色。这是您今日的学习情报简报。</p>
      </section>

      <div class="sum-bento">
        <div class="sum-tile editorial-shadow">
          <div class="sum-tile-h">
            <span class="material-symbols-outlined filled">auto_stories</span>
            <span class="sum-tile-label">掌握单词</span>
          </div>
          <div class="sum-tile-val">
            <span class="font-headline num">{{ learnedWords.length }}</span>
            <span class="unit">个</span>
          </div>
        </div>
        <div class="sum-tile editorial-shadow">
          <div class="sum-tile-h">
            <span class="material-symbols-outlined filled">timer</span>
            <span class="sum-tile-label">专注时长</span>
          </div>
          <div class="sum-tile-val">
            <span class="font-headline num">{{ minutes }}</span>
            <span class="unit">分钟</span>
          </div>
        </div>
      </div>

      <div class="sum-list-head">
        <h3 class="font-headline">核心词汇</h3>
        <button type="button" class="sum-add-all" :disabled="!learnedWords.length || addingAll" @click="addAll">
          <span class="material-symbols-outlined">add_circle</span>
          全部加入生词本
        </button>
      </div>

      <div class="sum-card editorial-shadow">
        <div
          v-for="(item, i) in learnedWords"
          :key="item.word_id"
          class="sum-row"
          :class="{ last: i === learnedWords.length - 1 }"
        >
          <div class="sum-letter">{{ item.word?.charAt(0) || '?' }}</div>
          <div class="sum-row-body">
            <div class="sum-row-top">
              <h4 class="font-headline sum-w">{{ item.word }}</h4>
              <span v-if="item.category" class="sum-cat">{{ item.category }}</span>
            </div>
            <p v-if="item.example" class="sum-ex-en">{{ item.example }}</p>
            <p class="sum-mean">
              <strong class="sum-line-zh">{{ item.meaning }}</strong>
            </p>
          </div>
          <button
            type="button"
            class="sum-bookmark"
            :disabled="added.has(item.word_id)"
            aria-label="加入生词本"
            @click="addToNotebook(item.word_id)"
          >
            <span class="material-symbols-outlined">{{ added.has(item.word_id) ? 'bookmark_added' : 'bookmark' }}</span>
          </button>
        </div>
      </div>

      <div class="sum-footer">
        <button type="button" class="sum-done" @click="goHome">完成学习</button>
        <p class="wp-muted foot-note">总结已归档至我的学习历史</p>
      </div>
    </main>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useStudyStore } from '../store/study'
import { useUserStore } from '../store/user'
import { addToNotebook as addWordToNotebook } from '../api/notebook'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const router = useRouter()
const store = useStudyStore()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const learnedWords = computed(() => store.learnedWords)
const minutes = computed(() => store.progress?.minutes ?? 0)
const added = ref(new Set())
const addingAll = ref(false)

async function addToNotebook(wordId) {
  try {
    await addWordToNotebook(wordId)
    added.value.add(wordId)
    added.value = new Set(added.value)
  } catch {}
}

async function addAll() {
  if (!learnedWords.value.length) return
  addingAll.value = true
  try {
    for (const w of learnedWords.value) {
      if (added.value.has(w.word_id)) continue
      await addWordToNotebook(w.word_id)
      added.value.add(w.word_id)
    }
    added.value = new Set(added.value)
  } catch {
  } finally {
    addingAll.value = false
  }
}

function goBack() {
  router.back()
}

function goHome() {
  router.push('/')
}

onMounted(() => {
  if (learnedWords.value.length === 0) router.replace('/')
})
</script>

<style scoped>
.sum-main {
  padding-top: 8px;
  padding-bottom: 24px;
}

.sum-title {
  margin-bottom: 6px;
}

.sum-bento {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 28px;
}

.sum-tile {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 22px 18px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.sum-tile-h {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 14px;
  color: var(--wp-primary);
}

.sum-tile-h .filled {
  font-variation-settings: 'FILL' 1;
  font-size: 22px;
}

.sum-tile-label {
  font-size: var(--text-overline);
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
}

.sum-tile-val {
  display: flex;
  align-items: baseline;
  gap: 4px;
}

.sum-tile-val .num {
  font-size: var(--text-title);
  font-weight: 900;
  letter-spacing: -0.02em;
}

.sum-tile-val .unit {
  font-size: var(--text-body);
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.sum-list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 16px;
  padding: 0 2px;
}

.sum-list-head h3 {
  font-size: var(--text-heading);
  font-weight: 800;
}

.sum-add-all {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 800;
  color: var(--wp-primary);
  padding: 6px 0;
}

.sum-add-all:disabled {
  opacity: 0.45;
}

.sum-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  overflow: hidden;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.sum-row {
  display: flex;
  align-items: flex-start;
  gap: 14px;
  padding: 18px 16px;
  border-bottom: 1px solid var(--wp-surface-low);
  transition: background 0.15s;
}

.sum-row.last {
  border-bottom: none;
}

.sum-row:hover {
  background: var(--wp-surface-low);
}

.sum-letter {
  width: 40px;
  height: 40px;
  flex-shrink: 0;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-high);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-app);
  font-weight: 800;
  color: var(--wp-primary);
}

.sum-row-body {
  flex: 1;
  min-width: 0;
}

.sum-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 4px;
}

.sum-w {
  font-size: 1.05rem;
  font-weight: 800;
}

.sum-cat {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--wp-surface-high);
  color: var(--wp-on-surface-variant);
}

.sum-mean {
  font-size: 12px;
  line-height: 1.5;
  color: var(--wp-on-surface-variant);
}

.sum-ex-en {
  font-size: 11px;
  color: var(--wp-on-surface-variant);
  line-height: 1.4;
  margin-bottom: 4px;
}

.sum-line-zh {
  color: var(--wp-primary);
  font-weight: 700;
  font-size: 13px;
}

.sum-bookmark {
  flex-shrink: 0;
  padding: 8px;
  color: var(--wp-outline);
  border-radius: 10px;
  opacity: 0.85;
}

.sum-row:hover .sum-bookmark {
  opacity: 1;
  color: var(--wp-primary);
}

.sum-bookmark:disabled {
  color: var(--wp-primary);
  opacity: 1;
}

.sum-footer {
  margin-top: 36px;
  text-align: center;
}

.sum-done {
  width: 100%;
  padding: 16px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-primary);
  color: #fff;
  font-family: var(--font-app);
  font-size: 1.05rem;
  font-weight: 800;
  box-shadow: 0 4px 20px -2px rgba(0, 53, 39, 0.12);
}

.sum-done:active {
  transform: scale(0.99);
}

.foot-note {
  margin-top: 14px;
  font-size: 13px;
}
</style>
