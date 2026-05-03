<template>
  <div class="pwb page-shell">
    <AppTopBar show-back :nickname="nickname" @back="goBack" />

    <main class="pwb-main">
      <section class="pwb-head">
        <h2 class="wp-page-title">公共词库</h2>
        <p class="wp-muted sm">
          所有人可见、可学。提交后写入全站词库（类目「公共词库」），也会在您选了学习场景时优先进入今日新词候选。
          若该英文已在系统词库中，会改为标为「公共词库」，并采用您填写的中文释义。
        </p>
      </section>

      <section class="pwb-form editorial-shadow">
        <h3 class="pwb-subh">添加词条</h3>
        <label class="pwb-field">
          <span>英文</span>
          <input v-model="formWord" type="text" maxlength="100" placeholder="如 SKU、trade-off" autocomplete="off" />
        </label>
        <label class="pwb-field">
          <span>中文释义</span>
          <textarea v-model="formZh" rows="2" maxlength="2000" placeholder="中文含义或简短解释" />
        </label>
        <p v-if="formErr" class="pwb-err">{{ formErr }}</p>
        <button type="button" class="pwb-submit" :disabled="submitting" @click="submit">
          {{ submitting ? '提交中…' : '提交到公共词库' }}
        </button>
      </section>

      <section class="pwb-list-head">
        <h3 class="pwb-subh">词表（{{ total }} 条）</h3>
        <button type="button" class="pwb-refresh" :disabled="loading" @click="reload">刷新</button>
      </section>

      <div v-if="loading && items.length === 0" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="!loading && items.length === 0" class="wp-center wp-muted">暂无词条，欢迎第一个添加</div>
      <ul v-else class="pwb-list">
        <li v-for="it in items" :key="it.id" class="pwb-item editorial-shadow">
          <div class="pwb-word">{{ it.word }}</div>
          <p class="pwb-mean">{{ it.meaning }}</p>
          <p v-if="it.contributor_nickname" class="pwb-by wp-muted sm">
            由 {{ it.contributor_nickname }} 添加
          </p>
        </li>
      </ul>

      <div v-if="hasMore" class="pwb-more-wrap">
        <button type="button" class="pwb-more" :disabled="loading" @click="loadMore">
          {{ loading ? '加载中…' : '加载更多' }}
        </button>
      </div>
    </main>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { getPublicWords, createPublicWord } from '../api/publicWords'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const formWord = ref('')
const formZh = ref('')
const formErr = ref('')
const submitting = ref(false)

const items = ref([])
const total = ref(0)
const skip = ref(0)
const limit = 30
const loading = ref(false)

const hasMore = computed(() => items.value.length < total.value)

function goBack() {
  router.back()
}

async function fetchPage(append) {
  loading.value = true
  formErr.value = ''
  try {
    const data = await getPublicWords(append ? skip.value : 0, limit)
    total.value = Number(data.total) || 0
    const chunk = Array.isArray(data.items) ? data.items : []
    if (append) {
      items.value = items.value.concat(chunk)
    } else {
      items.value = chunk
      skip.value = 0
    }
    skip.value = items.value.length
  } catch (e) {
    formErr.value = e?.message || '加载失败'
  } finally {
    loading.value = false
  }
}

function reload() {
  skip.value = 0
  fetchPage(false)
}

function loadMore() {
  if (hasMore.value && !loading.value) fetchPage(true)
}

async function submit() {
  formErr.value = ''
  const w = (formWord.value || '').trim()
  const z = (formZh.value || '').trim()
  if (!w || !z) {
    formErr.value = '请填写英文与中文释义'
    return
  }
  submitting.value = true
  try {
    await createPublicWord({ word: w, meaning_zh: z })
    formWord.value = ''
    formZh.value = ''
    await fetchPage(false)
  } catch (e) {
    formErr.value = e?.message || '提交失败'
  } finally {
    submitting.value = false
  }
}

onMounted(() => {
  fetchPage(false)
})
</script>

<style scoped>
.pwb-main {
  padding-top: 12px;
  padding-bottom: 24px;
}

.pwb-head {
  margin-bottom: 18px;
}

.pwb-subh {
  margin: 0 0 12px;
  font-size: var(--text-body);
  font-weight: 800;
  color: var(--wp-primary);
}

.pwb-form {
  padding: 18px;
  margin-bottom: 22px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.pwb-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 14px;
  font-size: var(--text-caption);
  font-weight: 700;
  color: var(--wp-outline);
}

.pwb-field input,
.pwb-field textarea {
  font-family: var(--font-app);
  font-size: var(--text-body);
  padding: 10px 12px;
  border-radius: 12px;
  border: 1px solid rgba(191, 201, 195, 0.45);
  background: var(--wp-surface-low);
  color: inherit;
}

.pwb-field textarea {
  resize: vertical;
  min-height: 52px;
}

.pwb-err {
  color: #b91c1c;
  font-size: var(--text-caption);
  margin: 0 0 10px;
}

.pwb-submit {
  width: 100%;
  padding: 12px;
  border: none;
  border-radius: 14px;
  font-weight: 800;
  font-size: var(--text-body);
  background: linear-gradient(145deg, var(--wp-primary), #0a7c5f);
  color: #fff;
  cursor: pointer;
}

.pwb-submit:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.pwb-list-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.pwb-refresh {
  padding: 8px 14px;
  border-radius: 12px;
  border: 1px solid rgba(191, 201, 195, 0.45);
  background: var(--wp-surface);
  font-weight: 700;
  font-size: var(--text-caption);
  cursor: pointer;
}

.pwb-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.pwb-item {
  padding: 14px 16px;
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.25);
  background: var(--wp-surface);
}

.pwb-word {
  font-family: var(--font-app);
  font-size: var(--text-title);
  font-weight: 800;
  margin-bottom: 6px;
}

.pwb-mean {
  margin: 0;
  font-size: var(--text-body);
  line-height: 1.45;
}

.pwb-by {
  margin: 8px 0 0;
}

.pwb-more-wrap {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}

.pwb-more {
  padding: 10px 24px;
  border-radius: 14px;
  border: 1px solid rgba(191, 201, 195, 0.45);
  background: var(--wp-surface);
  font-weight: 700;
  cursor: pointer;
}
</style>
