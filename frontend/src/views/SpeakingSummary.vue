<template>
  <div class="speaking-summary page-shell">
    <AppTopBar show-back :nickname="nickname" @back="goBack" />

    <main class="ssum-main">
      <section class="ssum-hero">
        <h2 class="wp-page-title ssum-title">今日句子总结</h2>
        <p v-if="dayLabel" class="wp-muted">北京时间 {{ dayLabel }} · 以下为今日在听说中练习过的句子</p>
        <p v-else class="wp-muted">以下为今日在听说中练习过的句子</p>
      </section>

      <div v-if="loading" class="wp-center">
        <div class="wp-spinner" />
        <p class="wp-muted">加载中…</p>
      </div>

      <template v-else>
        <div v-if="!items.length" class="wp-center ssum-empty">
          <p class="wp-muted">今日暂无已记录的听说练习。</p>
          <p class="wp-muted sm">完成句子练习后会出现在此列表（按北京时间统计）。</p>
          <button type="button" class="ssum-primary" @click="goSpeaking">去听说练习</button>
        </div>

        <template v-else>
          <div class="ssum-bento editorial-shadow">
            <div class="ssum-tile">
              <span class="ssum-tile-k">今日练习句数</span>
              <p class="font-headline ssum-tile-v">{{ items.length }}</p>
            </div>
            <div class="ssum-tile">
              <span class="ssum-tile-k">累计练习次数</span>
              <p class="font-headline ssum-tile-v">{{ totalOpens }}</p>
            </div>
          </div>

          <h3 class="font-headline ssum-list-title">句子列表</h3>

          <div class="ssum-card editorial-shadow">
            <div
              v-for="(row, i) in items"
              :key="row.sentence_id"
              class="ssum-row"
              :class="{ last: i === items.length - 1 }"
            >
              <div class="ssum-row-body">
                <div class="ssum-row-top">
                  <span v-if="row.scene" class="ssum-scene">{{ row.scene }}</span>
                  <span v-if="row.practice_count > 1" class="ssum-cnt">练 {{ row.practice_count }} 次</span>
                </div>
                <p class="ssum-en">{{ row.english }}</p>
                <p lang="zh-CN" class="ssum-zh">{{ row.chinese }}</p>
              </div>
            </div>
          </div>

          <div class="ssum-footer">
            <button type="button" class="ssum-primary wide" @click="goSpeaking">返回听说练习</button>
          </div>
        </template>
      </template>
    </main>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { getSpeakingTodaySummary } from '../api/speaking'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const loading = ref(true)
const items = ref([])
const dayLabel = ref('')

const totalOpens = computed(() =>
  items.value.reduce((s, r) => s + (Number(r.practice_count) || 1), 0)
)

async function fetchSummary() {
  loading.value = true
  try {
    const data = await getSpeakingTodaySummary()
    items.value = Array.isArray(data.items) ? data.items : []
    dayLabel.value = (data.day_label || '').trim()
  } catch {
    items.value = []
    dayLabel.value = ''
  } finally {
    loading.value = false
  }
}

function goBack() {
  router.back()
}

function goSpeaking() {
  router.push('/speaking')
}

onMounted(() => {
  fetchSummary()
})
</script>

<style scoped>
.ssum-main {
  padding-top: 8px;
  padding-bottom: 24px;
}

.ssum-title {
  margin-bottom: 6px;
}

.ssum-hero .sm {
  font-size: 12px;
  margin-top: 8px;
}

.ssum-empty .sm {
  font-size: 13px;
  margin-top: 6px;
  margin-bottom: 20px;
}

.ssum-bento {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
  margin-bottom: 24px;
  padding: 16px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.ssum-tile {
  padding: 12px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
}

.ssum-tile-k {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.08em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
  display: block;
  margin-bottom: 8px;
}

.ssum-tile-v {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 900;
  color: var(--wp-primary);
}

.ssum-list-title {
  font-size: var(--text-heading);
  margin-bottom: 14px;
}

.ssum-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  overflow: hidden;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.ssum-row {
  padding: 16px;
  border-bottom: 1px solid var(--wp-surface-low);
}

.ssum-row.last {
  border-bottom: none;
}

.ssum-row-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.ssum-scene {
  font-size: 10px;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  padding: 4px 8px;
  border-radius: 6px;
  background: var(--wp-surface-high);
  color: var(--wp-on-surface-variant);
}

.ssum-cnt {
  font-size: 11px;
  font-weight: 700;
  color: var(--wp-tertiary, #006494);
}

.ssum-en {
  font-size: 0.95rem;
  font-weight: 600;
  line-height: 1.45;
  color: var(--wp-on-surface-variant);
  margin: 0 0 6px;
}

.ssum-zh {
  font-size: 0.88rem;
  line-height: 1.5;
  color: var(--wp-on-surface);
  margin: 0;
}

.ssum-footer {
  margin-top: 28px;
  text-align: center;
}

.ssum-primary {
  padding: 12px 22px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-primary);
  color: var(--wp-on-primary);
  font-family: var(--font-app);
  font-size: var(--text-body);
  font-weight: 700;
  box-shadow: 0 4px 20px -2px rgba(0, 53, 39, 0.12);
}

.ssum-primary.wide {
  width: 100%;
  padding: 16px;
  font-size: 1.05rem;
}
</style>
