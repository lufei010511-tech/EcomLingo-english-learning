<template>
  <div class="mastered-sent page-shell">
    <AppTopBar show-back title="已掌握句子" :nickname="nickname" @back="goBack" />

    <main class="ms-main">
      <section class="ms-head">
        <p class="wp-muted ms-desc">
          与听说页「<strong>太简单</strong>」<strong>联动</strong>：标记后句子进入本列表，并不再参与常规的「新句 / 复习」分配（与词库「已掌握」逻辑一致）。可在下方移回常规队列。
        </p>
      </section>

      <section class="ms-toolbar editorial-shadow">
        <div class="ms-search-wrap">
          <span class="material-symbols-outlined ms-search-ic">search</span>
          <input v-model="q" class="ms-search" type="search" placeholder="搜索英文或中文…" />
        </div>
        <button
          type="button"
          class="ms-primary"
          :disabled="!selectedIds.length || busy"
          @click="batchUnmaster"
        >
          <span class="material-symbols-outlined">restart_alt</span>
          批量移回队列
        </button>
      </section>

      <div class="ms-batch-bar">
        <label class="ms-check-label">
          <input type="checkbox" :checked="allSelected" @change="toggleAll" />
          <span>全选 ({{ filtered.length }} 条)</span>
        </label>
      </div>

      <div v-if="loading" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="list.length === 0" class="wp-center">
        <p class="wp-muted">暂无已掌握句子</p>
        <router-link to="/speaking" class="ms-link">去听说练习</router-link>
      </div>
      <div v-else-if="filtered.length === 0" class="wp-center wp-muted">无匹配结果</div>

      <div v-else class="ms-list">
        <div v-for="item in filtered" :key="item.sentence_id" class="ms-item editorial-shadow">
          <div class="ms-check-col">
            <input
              type="checkbox"
              :checked="selected.has(item.sentence_id)"
              @change="toggleOne(item.sentence_id, $event.target.checked)"
            />
          </div>
          <div class="ms-body">
            <p class="ms-en">{{ item.english }}</p>
            <p lang="zh-CN" class="ms-zh">{{ item.chinese }}</p>
            <div class="ms-meta">
              <span class="ms-tag">{{ item.scene }}</span>
              <span class="ms-stat">难度 {{ item.difficulty }} · 练 {{ item.practice_count }} 次</span>
            </div>
            <button
              type="button"
              class="ms-btn-unmaster"
              :disabled="busy"
              @click="unmasterOne(item.sentence_id)"
            >
              移回队列
            </button>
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
import { getMasteredSentences, unmasterSentencesBatch } from '../api/speaking'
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
      (x.english && x.english.toLowerCase().includes(s)) ||
      (x.chinese && x.chinese.toLowerCase().includes(s)) ||
      (x.scene && x.scene.toLowerCase().includes(s))
  )
})

const selectedIds = computed(() => Array.from(selected.value))

const allSelected = computed(
  () => filtered.value.length > 0 && filtered.value.every((x) => selected.value.has(x.sentence_id))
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
    selected.value = new Set(filtered.value.map((x) => x.sentence_id))
  } else {
    selected.value = new Set()
  }
}

async function load() {
  loading.value = true
  try {
    list.value = await getMasteredSentences()
  } catch {
    list.value = []
  } finally {
    loading.value = false
  }
}

async function unmasterOne(sentenceId) {
  busy.value = true
  try {
    const { updated } = await unmasterSentencesBatch([sentenceId])
    if (updated > 0) {
      list.value = list.value.filter((x) => x.sentence_id !== sentenceId)
      const next = new Set(selected.value)
      next.delete(sentenceId)
      selected.value = next
    } else {
      alert('未找到已掌握记录')
    }
  } catch (e) {
    alert(e.message || '操作失败')
  } finally {
    busy.value = false
  }
}

async function batchUnmaster() {
  if (!selectedIds.value.length) return
  if (!confirm(`将选中的 ${selectedIds.value.length} 条移回常规队列？`)) return
  busy.value = true
  try {
    await unmasterSentencesBatch(selectedIds.value)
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
.ms-main {
  padding-top: 8px;
  padding-bottom: 16px;
}

.ms-desc {
  font-size: 14px;
  line-height: 1.55;
  margin-bottom: 18px;
}

.ms-desc :deep(strong) {
  color: var(--wp-primary);
}

.ms-toolbar {
  padding: 14px;
  margin-bottom: 18px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-surface);
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.ms-search-wrap {
  position: relative;
  margin-bottom: 12px;
}

.ms-search-ic {
  position: absolute;
  left: 14px;
  top: 50%;
  transform: translateY(-50%);
  color: var(--wp-outline);
  font-size: 22px;
  pointer-events: none;
}

.ms-search {
  width: 100%;
  padding: 12px 14px 12px 44px;
  border: none;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  font-size: 15px;
  outline: none;
  box-shadow: inset 0 0 0 1px rgba(191, 201, 195, 0.35);
}

.ms-primary {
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

.ms-primary:disabled {
  opacity: 0.45;
}

.ms-batch-bar {
  padding: 0 4px 12px;
  font-size: 13px;
}

.ms-check-label {
  display: flex;
  align-items: center;
  gap: 10px;
  font-weight: 600;
  font-size: 12px;
  cursor: pointer;
}

.ms-check-label input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.wp-center {
  text-align: center;
  padding: 32px 12px;
}

.ms-link {
  display: inline-block;
  margin-top: 12px;
  font-weight: 700;
  color: var(--wp-primary);
}

.ms-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.ms-item {
  display: flex;
  gap: 12px;
  padding: 16px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-surface);
  border: 1px solid rgba(191, 201, 195, 0.2);
}

.ms-check-col {
  padding-top: 4px;
}

.ms-check-col input {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.ms-body {
  flex: 1;
  min-width: 0;
}

.ms-en {
  font-size: 14px;
  font-weight: 600;
  line-height: 1.45;
  color: var(--wp-on-surface-variant);
  margin-bottom: 6px;
}

.ms-zh {
  font-size: 13px;
  line-height: 1.5;
  color: var(--wp-on-surface);
  margin-bottom: 10px;
}

.ms-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 10px;
}

.ms-tag {
  font-size: 10px;
  font-weight: 800;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--wp-secondary-container);
  color: #324b44;
}

.ms-stat {
  font-size: 11px;
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.ms-btn-unmaster {
  padding: 8px 14px;
  border-radius: var(--wp-radius-lg);
  background: rgba(6, 78, 59, 0.1);
  color: var(--wp-primary);
  font-size: 12px;
  font-weight: 800;
  border: 1px solid rgba(6, 78, 59, 0.25);
}

.ms-btn-unmaster:disabled {
  opacity: 0.45;
}
</style>
