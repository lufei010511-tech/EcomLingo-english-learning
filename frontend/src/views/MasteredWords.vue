<template>
  <div class="mastered page-shell">
    <AppTopBar show-back title="已掌握单词" :nickname="nickname" @back="goBack" />

    <main class="mw-main">
      <section class="mw-head">
        <p class="wp-muted mw-desc">
          与学习中「<strong>标记为太简单</strong>」<strong>联动</strong>：该操作会将单词记为「已掌握」。此外，若在复习中达到系统阈值（如连续掌握且间隔足够长），也会自动进入本列表。
          已掌握词默认不再进入每日队列；可在下方移回学习队列，下次复习将设为今日。
        </p>
      </section>

      <section class="mw-toolbar editorial-shadow">
        <div class="mw-search-wrap">
          <span class="material-symbols-outlined mw-search-ic">search</span>
          <input v-model="q" class="mw-search" type="search" placeholder="搜索单词或释义…" />
        </div>
        <button
          type="button"
          class="mw-primary"
          :disabled="!selectedIds.length || busy"
          @click="batchUnmaster"
        >
          <span class="material-symbols-outlined">restart_alt</span>
          批量移回队列
        </button>
      </section>

      <div class="mw-batch-bar">
        <label class="mw-check-label">
          <input type="checkbox" :checked="allSelected" @change="toggleAll" />
          <span>全选 ({{ filtered.length }} 个)</span>
        </label>
      </div>

      <div v-if="loading" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="list.length === 0" class="wp-center">
        <p class="wp-muted">暂无已掌握单词</p>
        <router-link to="/" class="mw-link">去学习</router-link>
      </div>
      <div v-else-if="filtered.length === 0" class="wp-center wp-muted">无匹配结果</div>

      <div v-else class="mw-list">
        <div v-for="item in filtered" :key="item.word_id" class="mw-item editorial-shadow">
          <div class="mw-check-col">
            <input
              type="checkbox"
              :checked="selected.has(item.word_id)"
              @change="toggleOne(item.word_id, $event.target.checked)"
            />
          </div>
          <div class="mw-body">
            <div class="mw-col-word">
              <h3 class="font-headline mw-word">{{ item.word }}</h3>
              <p v-if="item.phonetic" class="mw-ipa">{{ item.phonetic }}</p>
            </div>
            <div class="mw-col-mean">
              <p class="mw-mean">{{ item.meaning }}</p>
              <div class="mw-meta-row">
                <span v-if="item.category" class="mw-tag">{{ item.category }}</span>
                <span class="mw-stat"
                  >复习 {{ item.repetitions }} 次 · 间隔 {{ item.review_interval }} 天</span
                >
              </div>
            </div>
            <div class="mw-col-actions">
              <button
                type="button"
                class="mw-btn-unmaster"
                :disabled="busy"
                @click="unmasterOne(item.word_id)"
              >
                移回队列
              </button>
            </div>
          </div>
        </div>
      </div>
    </main>

  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { getMasteredWords, unmasterWordsBatch } from '../api/study'
import AppTopBar from '../components/AppTopBar.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const list = ref([])
const loading = ref(true)
const busy = ref(false)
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

function goBack() {
  router.push('/me')
}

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
  loading.value = true
  try {
    list.value = await getMasteredWords()
  } catch {
    list.value = []
  } finally {
    loading.value = false
  }
}

async function unmasterOne(wordId) {
  busy.value = true
  try {
    const { updated } = await unmasterWordsBatch([wordId])
    if (updated > 0) {
      list.value = list.value.filter((x) => x.word_id !== wordId)
      const next = new Set(selected.value)
      next.delete(wordId)
      selected.value = next
    } else {
      alert('该词未处于已掌握状态或不存在')
    }
  } catch (e) {
    alert(e.message || '操作失败')
  } finally {
    busy.value = false
  }
}

async function batchUnmaster() {
  if (!selectedIds.value.length) return
  if (!confirm(`将选中的 ${selectedIds.value.length} 个词移回学习队列？`)) return
  busy.value = true
  try {
    const { updated } = await unmasterWordsBatch(selectedIds.value)
    if (updated === 0) {
      alert('没有可移回的词（可能已不是已掌握状态）')
    }
    await load()
    selected.value = new Set()
  } catch (e) {
    alert(e.message || '操作失败')
  } finally {
    busy.value = false
  }
}

onMounted(load)
</script>

<style scoped>
.mastered {
  padding-top: 0;
}

.mw-main {
  padding-top: 8px;
  padding-bottom: 16px;
}

.mw-desc {
  font-size: 14px;
  line-height: 1.55;
  margin-bottom: 18px;
}

.mw-toolbar {
  position: sticky;
  top: 56px;
  z-index: 40;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 14px;
  margin-bottom: 18px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.mw-search-wrap {
  position: relative;
  margin-bottom: 12px;
}

.mw-search-ic {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--wp-outline);
  font-size: 22px;
  pointer-events: none;
}

.mw-search {
  width: 100%;
  padding: 12px 14px 12px 44px;
  border: none;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  font-size: 15px;
  outline: none;
  box-shadow: inset 0 0 0 1px rgba(191, 201, 195, 0.35);
}

.mw-search:focus {
  box-shadow: inset 0 0 0 2px var(--wp-primary);
}

.mw-primary {
  width: 100%;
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

.mw-primary:disabled {
  opacity: 0.45;
}

.mw-batch-bar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 4px 12px;
  font-size: 13px;
  color: var(--wp-on-surface-variant);
}

.mw-check-label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
  letter-spacing: 0.04em;
  font-size: 12px;
  cursor: pointer;
}

.mw-check-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.wp-center {
  text-align: center;
  padding: 32px 12px;
}

.mw-link {
  display: inline-block;
  margin-top: 12px;
  font-weight: 700;
  color: var(--wp-primary);
}

.mw-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.mw-item {
  display: flex;
  gap: 12px;
  padding: 18px 16px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.2);
}

.mw-check-col {
  padding-top: 4px;
}

.mw-check-col input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.mw-body {
  flex: 1;
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 720px) {
  .mw-body {
    grid-template-columns: minmax(100px, 1fr) 2fr auto;
    align-items: start;
  }
}

.mw-word {
  font-size: 1.15rem;
  font-weight: 800;
}

.mw-ipa {
  font-size: 12px;
  color: var(--wp-primary);
  font-style: italic;
  font-weight: 600;
  margin-top: 2px;
}

.mw-mean {
  font-size: 14px;
  line-height: 1.55;
  color: var(--wp-on-surface-variant);
}

.mw-meta-row {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.mw-tag {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--wp-secondary-container);
  color: #324b44;
}

.mw-stat {
  font-size: 11px;
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.mw-col-actions {
  display: flex;
  justify-content: flex-end;
}

.mw-btn-unmaster {
  padding: 10px 16px;
  border-radius: var(--wp-radius-lg);
  background: rgba(6, 78, 59, 0.1);
  color: var(--wp-primary);
  font-size: 13px;
  font-weight: 800;
  border: 1px solid rgba(6, 78, 59, 0.25);
}

.mw-btn-unmaster:disabled {
  opacity: 0.45;
}
</style>
