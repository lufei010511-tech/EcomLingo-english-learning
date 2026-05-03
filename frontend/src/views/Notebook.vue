<template>
  <div class="notebook page-shell">
    <AppTopBar show-back :nickname="nickname" @back="goBack" />

    <main class="nb-main">
      <section class="nb-head">
        <h2 class="wp-page-title nb-title">生词本</h2>
        <div class="nb-page-hint">
          <p>
            精进专业词汇；可批量移入「今日学习队列」，与词汇页 SRS 使用同一张学习记录表。
          </p>
          <p>
            <span class="nb-page-hint-k">加入入口：</span>
            词汇学习页点「我不认识」会自动加入生词本；阶段性自测完成后可「词汇错题加入生词本」；今日学习总结单条或「全部加入生词本」。
          </p>
        </div>
        <p class="nb-mastered-link">
          <router-link to="/mastered-words">已掌握单词</router-link>
          <span class="wp-muted"> · </span>
          <router-link to="/mastered-sentences">已掌握句子</router-link>
          <span class="wp-muted"> · 与「太简单」联动，可移回队列</span>
        </p>
      </section>

      <section class="nb-toolbar editorial-shadow">
        <div class="nb-search-wrap">
          <span class="material-symbols-outlined nb-search-ic">search</span>
          <input v-model="q" class="nb-search" type="search" placeholder="搜索您的词汇表…" />
        </div>
        <div class="nb-toolbar-actions">
          <button type="button" class="nb-primary" :disabled="!selectedIds.length" @click="batchStudy">
            <span class="material-symbols-outlined">autorenew</span>
            移至学习队列
          </button>
          <button type="button" class="nb-danger-ic" :disabled="!selectedIds.length" @click="batchDelete">
            <span class="material-symbols-outlined">delete_sweep</span>
          </button>
        </div>
      </section>

      <div class="nb-batch-bar">
        <label class="nb-check-label">
          <input type="checkbox" :checked="allSelected" @change="toggleAll" />
          <span>全选 ({{ filtered.length }} 个单词)</span>
        </label>
        <span class="nb-sort">排序: <b>最近</b></span>
      </div>

      <div v-if="loading" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="list.length === 0" class="wp-center">
        <p class="wp-muted">暂无生词</p>
        <router-link to="/" class="nb-link">去学习</router-link>
      </div>
      <div v-else-if="filtered.length === 0" class="wp-center wp-muted">无匹配结果</div>

      <div v-else class="nb-list">
        <div v-for="item in filtered" :key="item.word_id" class="nb-item editorial-shadow">
          <div class="nb-check-col">
            <input
              type="checkbox"
              :checked="selected.has(item.word_id)"
              @change="toggleOne(item.word_id, $event.target.checked)"
            />
          </div>
          <div class="nb-body">
            <div class="nb-col-word">
              <h3 class="font-headline nb-word">{{ item.word }}</h3>
              <p v-if="item.phonetic" class="nb-ipa">{{ item.phonetic }}</p>
            </div>
            <div class="nb-col-mean">
              <p class="nb-mean">{{ item.meaning }}</p>
              <div v-if="item.category" class="nb-tags">
                <span class="nb-tag">{{ item.category }}</span>
              </div>
            </div>
            <div class="nb-col-actions">
              <button type="button" class="nb-icon-act" aria-label="加入学习" @click="addToStudy(item.word_id)">
                <span class="material-symbols-outlined">school</span>
              </button>
              <button type="button" class="nb-icon-act del" aria-label="删除" @click="remove(item.word_id)">
                <span class="material-symbols-outlined">delete</span>
              </button>
            </div>
          </div>
        </div>
      </div>

      <section class="nb-promo">
        <div class="nb-promo-dark editorial-shadow">
          <h4 class="font-headline">掌握您的学习路径</h4>
          <p>将单词转入学习队列后，可在「学习」中按间隔复习巩固。</p>
          <router-link to="/" class="nb-promo-btn">开始复习环节</router-link>
        </div>
        <div class="nb-promo-side editorial-shadow">
          <span class="material-symbols-outlined nb-insights">insights</span>
          <h5 class="font-headline">本周进度</h5>
          <p class="nb-promo-num">+{{ list.length }}</p>
          <p class="nb-promo-cap">已收录单词</p>
        </div>
      </section>
    </main>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { getNotebook, batchRemove, addWordsToStudy } from '../api/notebook'
import AppTopBar from '../components/AppTopBar.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

function goBack() {
  router.push('/me')
}

const list = ref([])
const loading = ref(true)
const q = ref('')
const selected = ref(new Set())

const filtered = computed(() => {
  const s = q.value.trim().toLowerCase()
  if (!s) return list.value
  return list.value.filter(
    (x) =>
      x.word.toLowerCase().includes(s) ||
      (x.meaning && x.meaning.toLowerCase().includes(s)) ||
      (x.category && x.category.toLowerCase().includes(s))
  )
})

const selectedIds = computed(() => Array.from(selected.value))

const allSelected = computed(
  () => filtered.value.length > 0 && filtered.value.every((x) => selected.value.has(x.word_id))
)

function toggleOne(id, on) {
  const next = new Set(selected.value)
  if (on) next.add(id)
  else next.delete(id)
  selected.value = next
}

function toggleAll(e) {
  if (e.target.checked) {
    selected.value = new Set(filtered.value.map((x) => x.word_id))
  } else {
    selected.value = new Set()
  }
}

async function load() {
  try {
    list.value = await getNotebook()
  } catch {
    list.value = []
  } finally {
    loading.value = false
  }
}

async function remove(wordId) {
  try {
    await batchRemove([wordId])
    list.value = list.value.filter((x) => x.word_id !== wordId)
    const next = new Set(selected.value)
    next.delete(wordId)
    selected.value = next
  } catch {}
}

async function addToStudy(wordId) {
  try {
    await addWordsToStudy([wordId])
    router.push('/')
  } catch {}
}

async function batchStudy() {
  if (!selectedIds.value.length) return
  try {
    await addWordsToStudy(selectedIds.value)
    router.push('/')
  } catch {}
}

async function batchDelete() {
  if (!selectedIds.value.length) return
  if (!confirm(`确定删除选中的 ${selectedIds.value.length} 个词？`)) return
  try {
    await batchRemove(selectedIds.value)
    const rm = new Set(selectedIds.value)
    list.value = list.value.filter((x) => !rm.has(x.word_id))
    selected.value = new Set()
  } catch {}
}

onMounted(load)
</script>

<style scoped>
.nb-main {
  padding-top: 8px;
  padding-bottom: 16px;
}

.nb-title {
  margin-bottom: 6px;
}

.nb-head {
  margin-bottom: 22px;
}

.nb-page-hint {
  margin-top: 4px;
  max-width: 40rem;
  font-size: 10px;
  line-height: 1.45;
  color: var(--wp-on-surface-variant);
}

.nb-page-hint p {
  margin: 0 0 5px;
}

.nb-page-hint p:last-child {
  margin-bottom: 0;
}

.nb-page-hint-k {
  font-weight: 600;
  color: var(--wp-on-surface-variant);
}

.nb-mastered-link {
  margin-top: 10px;
  font-size: 14px;
}

.nb-mastered-link a {
  font-weight: 700;
  color: var(--wp-primary);
}

.nb-toolbar {
  position: sticky;
  top: 56px;
  z-index: 40;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 14px;
  margin-bottom: 18px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.nb-search-wrap {
  position: relative;
  margin-bottom: 12px;
}

.nb-search-ic {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--wp-outline);
  font-size: 22px;
  pointer-events: none;
}

.nb-search {
  width: 100%;
  padding: 12px 14px 12px 44px;
  border: none;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  font-size: 15px;
  outline: none;
  box-shadow: inset 0 0 0 1px rgba(191, 201, 195, 0.35);
}

.nb-search:focus {
  box-shadow: inset 0 0 0 2px var(--wp-primary);
}

.nb-toolbar-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.nb-primary {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 12px 16px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-primary);
  color: #fff;
  font-size: 14px;
  font-weight: 700;
}

.nb-primary:disabled {
  opacity: 0.45;
}

.nb-danger-ic {
  width: 48px;
  height: 48px;
  flex-shrink: 0;
  border-radius: var(--wp-radius-lg);
  border: 1px solid rgba(191, 201, 195, 0.35);
  color: var(--wp-error);
  display: flex;
  align-items: center;
  justify-content: center;
}

.nb-danger-ic:disabled {
  opacity: 0.35;
}

.nb-batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px 12px;
  font-size: 13px;
  color: var(--wp-on-surface-variant);
}

.nb-check-label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  font-size: 12px;
  cursor: pointer;
}

.nb-check-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.nb-sort b {
  color: var(--wp-primary);
}

.wp-center {
  text-align: center;
  padding: 32px 12px;
}

.nb-link {
  display: inline-block;
  margin-top: 12px;
  font-weight: 700;
  color: var(--wp-primary);
}

.nb-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.nb-item {
  display: flex;
  gap: 12px;
  padding: 18px 16px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.2);
  transition: background 0.2s;
}

.nb-item:hover {
  background: var(--wp-surface-low);
}

.nb-check-col {
  padding-top: 4px;
}

.nb-check-col input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.nb-body {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 720px) {
  .nb-body {
    grid-template-columns: minmax(100px, 1fr) 3fr auto;
    align-items: start;
  }
}

.nb-word {
  font-size: 1.15rem;
  font-weight: 800;
}

.nb-ipa {
  font-size: 12px;
  color: var(--wp-primary);
  font-style: italic;
  font-weight: 600;
  margin-top: 2px;
}

.nb-mean {
  font-size: 14px;
  line-height: 1.55;
  color: var(--wp-on-surface-variant);
}

.nb-tags {
  margin-top: 10px;
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}

.nb-tag {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--wp-secondary-container);
  color: #324b44;
}

.nb-col-actions {
  display: flex;
  gap: 4px;
  justify-content: flex-end;
}

.nb-icon-act {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  color: var(--wp-outline);
  display: flex;
  align-items: center;
  justify-content: center;
}

.nb-icon-act.del:hover {
  color: var(--wp-error);
}

.nb-promo {
  margin-top: 36px;
  display: grid;
  grid-template-columns: 1fr;
  gap: 18px;
}

@media (min-width: 900px) {
  .nb-promo {
    grid-template-columns: 2fr 1fr;
  }
}

.nb-promo-dark {
  position: relative;
  overflow: hidden;
  background: #2e312f;
  color: #9ef7db;
  border-radius: var(--wp-radius-xl);
  padding: 28px;
}

.nb-promo-dark h4 {
  font-size: 1.35rem;
  margin-bottom: 12px;
  color: #fff;
}

.nb-promo-dark p {
  font-size: 14px;
  line-height: 1.6;
  opacity: 0.88;
  max-width: 320px;
  margin-bottom: 18px;
}

.nb-promo-btn {
  display: inline-block;
  padding: 12px 22px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-primary-container);
  color: #fff;
  font-weight: 800;
  font-size: 14px;
}

.nb-promo-side {
  text-align: center;
  padding: 28px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-surface-high);
}

.nb-insights {
  font-size: 2.5rem;
  color: var(--wp-primary);
  margin-bottom: 10px;
}

.nb-promo-num {
  font-size: 1.6rem;
  font-weight: 900;
  font-family: var(--font-app);
  color: var(--wp-primary);
  margin-top: 8px;
}

.nb-promo-cap {
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
  margin-top: 6px;
}
</style>
