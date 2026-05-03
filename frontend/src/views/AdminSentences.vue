<template>
  <div class="admin-sentences page-shell admin-lib-page">
    <AppTopBar title="语句库调整" show-back :nickname="nickname" @back="goBack" />

    <main class="admin-main">
      <section class="admin-card stats editorial-shadow">
        <h2 class="wp-section-title admin-title">语句库概览</h2>
        <div class="stat-row">
          <div class="stat-pill">
            <span class="stat-num">{{ sentenceStat ?? '—' }}</span>
            <span class="stat-label">语句库条数</span>
          </div>
          <button type="button" class="stat-refresh" :disabled="statsLoading" @click="refreshSentenceStat">
            {{ statsLoading ? '…' : '刷新' }}
          </button>
        </div>
      </section>

      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">语句生成（通义千问）</h2>
        <p class="wp-muted sm">输入主题与句数 → 生成预览 → 确认后写入语句库。</p>
        <div class="admin-form">
          <div class="admin-diff-mix">
            <span class="admin-diff-mix-title">难度占比（1～5 档，合计固定 100%，拖动一档会自动调整其余档位）</span>
            <div class="admin-diff-sliders">
              <label v-for="lv in 5" :key="lv" class="admin-diff-row">
                <span class="admin-diff-lab">难度 {{ lv }}</span>
                <input
                  :value="difficultyWeights[lv - 1]"
                  type="range"
                  min="0"
                  max="100"
                  step="1"
                  class="admin-diff-range"
                  @input="onDiffSliderInput(lv - 1, $event)"
                />
                <span class="admin-diff-val">{{ difficultyWeights[lv - 1] }}%</span>
              </label>
            </div>
            <p class="admin-diff-sum">合计 <strong>{{ difficultySum }}</strong>%</p>
            <button type="button" class="admin-diff-reset" @click="resetDifficultyUniform">均匀分配（各 20%）</button>
            <p class="wp-muted sm admin-diff-plan">本批预计：{{ plannedDifficultySummary }}</p>
          </div>
          <label class="admin-label">
            <span>语句库类型 / 主题</span>
            <input
              v-model.trim="theme"
              type="text"
              class="admin-input"
              placeholder="如：产品经理、跨境电商"
              maxlength="80"
            />
          </label>
          <label class="admin-label">
            <span>本批生成句数（3～5000）</span>
            <input v-model.number="batchSize" type="number" min="3" max="5000" class="admin-input" />
          </label>
          <p class="wp-muted sm">上限 5000；单次过大可能导致模型超时或输出截断，请视情况分批。</p>
          <button
            type="button"
            class="wp-btn-primary"
            :disabled="genLoading || !theme"
            @click="onPreview"
          >
            {{ genLoading ? '生成中…' : '生成预览' }}
          </button>
        </div>
      </section>

      <section v-if="errorMsg" class="admin-err editorial-shadow">{{ errorMsg }}</section>

      <section v-if="previewItems.length" class="admin-card editorial-shadow">
        <div class="admin-preview-head">
          <h3 class="wp-section-title">预览（{{ previewItems.length }} 句）</h3>
          <button type="button" class="wp-btn-outline" :disabled="importing" @click="onImport">
            {{ importing ? '写入中…' : '确认写入语句库' }}
          </button>
        </div>
        <div class="admin-table-wrap">
          <table class="admin-table table-fixed">
            <colgroup>
              <col class="col-en-prev" />
              <col class="col-zh-prev" />
              <col class="col-scene-prev" />
              <col class="col-diff-prev" />
            </colgroup>
            <thead>
              <tr>
                <th>英文</th>
                <th>中文</th>
                <th>场景</th>
                <th>难度</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in previewItems" :key="i">
                <td class="cell-en">{{ row.english }}</td>
                <td class="cell-zh">{{ row.chinese }}</td>
                <td class="cell-scene">{{ row.scene }}</td>
                <td class="cell-meta">{{ row.difficulty ?? '—' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="importResult" class="admin-result wp-muted sm">
          已写入 {{ importResult.added }} 句，跳过无效 {{ importResult.skipped }}
        </p>
      </section>

      <section class="admin-card editorial-shadow">
        <div class="sec-head">
          <h2 class="wp-section-title admin-title">语句库管理</h2>
          <div class="pager">
            <button type="button" :disabled="sentSkip <= 0 || listLoading" @click="prevSent">上一页</button>
            <span class="pager-info">{{ sentSkip + 1 }}-{{ sentEnd }} / {{ sentTotal }}</span>
            <button type="button" :disabled="sentSkip + sentLimit >= sentTotal || listLoading" @click="nextSent">
              下一页
            </button>
          </div>
        </div>
        <div class="admin-table-wrap tall">
          <table class="admin-table table-fixed">
            <colgroup>
              <col class="col-id" />
              <col class="col-en" />
              <col class="col-zh" />
              <col class="col-scene" />
              <col class="col-diff" />
              <col class="col-act" />
            </colgroup>
            <thead>
              <tr>
                <th>ID</th>
                <th>英文</th>
                <th>中文</th>
                <th>场景</th>
                <th>难度</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="s in sentenceItems" :key="s.id">
                <td class="cell-id">{{ s.id }}</td>
                <td class="cell-en">{{ s.english }}</td>
                <td class="cell-zh">{{ s.chinese }}</td>
                <td class="cell-scene">{{ s.scene }}</td>
                <td class="cell-meta">{{ s.difficulty }}</td>
                <td class="cell-act">
                  <button type="button" class="btn-danger" @click="removeSentence(s.id)">删除</button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </section>
    </main>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'
import { getAdminStats } from '../api/adminWords'
import {
  previewAdminSentences,
  importAdminSentences,
  getAdminSentenceList,
  deleteAdminSentence
} from '../api/adminSentences'
import { allocateBatchByWeights, redistributeWeightsOnChange } from '../utils/difficultyMix'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const sentenceStat = ref(0)
const statsLoading = ref(false)
const theme = ref('跨境电商')
const batchSize = ref(15)
const difficultyWeights = ref([20, 20, 20, 20, 20])
const genLoading = ref(false)
const importing = ref(false)
const errorMsg = ref('')
const previewItems = ref([])
const importResult = ref(null)

const sentLimit = 20
const sentSkip = ref(0)
const sentTotal = ref(0)
const sentenceItems = ref([])
const listLoading = ref(false)

const sentEnd = computed(() => Math.min(sentSkip.value + sentenceItems.value.length, sentTotal.value))

const plannedDifficultySummary = computed(() => {
  const n = Math.min(5000, Math.max(3, Number(batchSize.value) || 0))
  const alloc = allocateBatchByWeights(n, difficultyWeights.value)
  return alloc.map((c, i) => (c > 0 ? `难${i + 1}：${c} 句` : null)).filter(Boolean).join('，')
})

const difficultySum = computed(() => difficultyWeights.value.reduce((a, b) => a + b, 0))

function onDiffSliderInput(index, e) {
  const v = Number(e.target.value)
  difficultyWeights.value = redistributeWeightsOnChange(difficultyWeights.value, index, v)
}

function resetDifficultyUniform() {
  difficultyWeights.value = [20, 20, 20, 20, 20]
}

function goBack() {
  router.push('/me')
}

async function refreshSentenceStat() {
  statsLoading.value = true
  try {
    const s = await getAdminStats()
    sentenceStat.value = s.sentence_total
  } catch {
    sentenceStat.value = '—'
  } finally {
    statsLoading.value = false
  }
}

async function loadSentences() {
  listLoading.value = true
  try {
    const res = await getAdminSentenceList(sentSkip.value, sentLimit)
    sentTotal.value = res.total
    sentenceItems.value = res.items || []
  } catch {
    sentenceItems.value = []
  } finally {
    listLoading.value = false
  }
}

function prevSent() {
  sentSkip.value = Math.max(0, sentSkip.value - sentLimit)
  loadSentences()
}
function nextSent() {
  sentSkip.value += sentLimit
  loadSentences()
}

async function onPreview() {
  errorMsg.value = ''
  importResult.value = null
  genLoading.value = true
  try {
    const res = await previewAdminSentences({
      theme: theme.value,
      batch_size: batchSize.value,
      difficulty_weights: difficultyWeights.value.map((x) => Number(x) || 0)
    })
    previewItems.value = Array.isArray(res.items) ? res.items : []
    if (!previewItems.value.length) errorMsg.value = '未解析到句子，请重试。'
  } catch (e) {
    previewItems.value = []
    errorMsg.value = e.message || '生成失败'
  } finally {
    genLoading.value = false
  }
}

async function onImport() {
  if (!previewItems.value.length) return
  errorMsg.value = ''
  importing.value = true
  try {
    const res = await importAdminSentences({ items: previewItems.value })
    importResult.value = res
    await refreshSentenceStat()
    await loadSentences()
  } catch (e) {
    errorMsg.value = e.message || '写入失败'
  } finally {
    importing.value = false
  }
}

async function removeSentence(id) {
  if (!confirm(`确定删除语句 #${id}？`)) return
  try {
    await deleteAdminSentence(id)
    await refreshSentenceStat()
    await loadSentences()
  } catch (e) {
    errorMsg.value = e.message || '删除失败'
  }
}

onMounted(async () => {
  await refreshSentenceStat()
  await loadSentences()
})
</script>

<style scoped>
.admin-main {
  padding-top: 8px;
  padding-bottom: 16px;
}

.admin-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 16px 14px;
  margin-bottom: 14px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.admin-lib-page .admin-title {
  margin-bottom: 6px;
}

.stat-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
  margin-top: 10px;
}

.stat-pill {
  display: flex;
  flex-direction: column;
  padding: 12px 18px;
  border-radius: 12px;
  background: var(--wp-surface-low);
  border: 1px solid rgba(6, 78, 59, 0.12);
}

.stat-num {
  font-family: var(--font-app);
  font-size: var(--text-heading);
  font-weight: 900;
  color: var(--wp-primary);
}

.stat-label {
  font-size: 11px;
  color: var(--wp-on-surface-variant);
  margin-top: 2px;
}

.stat-refresh {
  margin-left: auto;
  padding: 8px 14px;
  border-radius: 10px;
  border: 1px solid var(--wp-outline);
  background: var(--wp-surface);
  font-weight: 700;
  font-size: 13px;
}

.admin-form {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.admin-label {
  display: flex;
  flex-direction: column;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
}

.admin-input {
  border: 1px solid var(--wp-outline);
  border-radius: 10px;
  padding: 8px 10px;
  font-size: 13px;
  background: var(--wp-surface-low);
}

.wp-btn-primary {
  border: none;
  border-radius: 12px;
  padding: 10px 14px;
  font-weight: 800;
  font-size: 14px;
  color: #fff;
  background: linear-gradient(145deg, var(--wp-primary), #0a7c5f);
  cursor: pointer;
}

.wp-btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.admin-diff-mix {
  padding: 12px;
  border-radius: 12px;
  background: var(--wp-surface-low);
  border: 1px solid rgba(191, 201, 195, 0.35);
}

.admin-diff-mix-title {
  display: block;
  font-size: 12px;
  font-weight: 700;
  color: var(--wp-on-surface);
  margin-bottom: 10px;
}

.admin-diff-sliders {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.admin-diff-row {
  display: grid;
  grid-template-columns: 52px 1fr 28px;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}

.admin-diff-lab {
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.admin-diff-range {
  width: 100%;
  accent-color: var(--wp-primary);
}

.admin-diff-val {
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
  color: var(--wp-tertiary, #2d6a4f);
}

.admin-diff-sum {
  margin: 8px 0 0;
  font-size: 12px;
  color: var(--wp-on-surface-variant);
}

.admin-diff-sum strong {
  color: var(--wp-primary);
  font-variant-numeric: tabular-nums;
}

.admin-diff-reset {
  margin-top: 10px;
  padding: 6px 12px;
  border-radius: 8px;
  border: 1px dashed var(--wp-outline);
  background: transparent;
  font-size: 12px;
  font-weight: 600;
  color: var(--wp-primary);
  cursor: pointer;
}

.admin-diff-plan {
  margin-top: 8px;
  margin-bottom: 0;
  line-height: 1.4;
}

.admin-err {
  padding: 12px 14px;
  border-radius: var(--wp-radius-xl);
  background: rgba(180, 40, 40, 0.08);
  color: #a32020;
  font-size: 14px;
  margin-bottom: 14px;
}

.admin-preview-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.admin-preview-head h3 {
  margin: 0;
  font-size: 0.9rem;
}

.wp-btn-outline {
  flex-shrink: 0;
  border: 1px solid var(--wp-primary);
  color: var(--wp-primary);
  background: transparent;
  border-radius: 10px;
  padding: 8px 12px;
  font-weight: 700;
  font-size: 13px;
  cursor: pointer;
}

.wp-btn-outline:disabled {
  opacity: 0.5;
}

.sec-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-bottom: 10px;
}

.pager {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}

.pager button {
  padding: 6px 10px;
  border-radius: 8px;
  border: 1px solid var(--wp-outline);
  background: var(--wp-surface-low);
  font-weight: 600;
}

.pager-info {
  color: var(--wp-on-surface-variant);
  min-width: 100px;
  text-align: center;
}

.admin-table-wrap {
  overflow-x: auto;
  max-height: 40vh;
  overflow-y: auto;
}

.admin-table-wrap.tall {
  max-height: 48vh;
}

/* 英文 / 中文列等宽 */
.table-fixed {
  table-layout: fixed;
  width: 100%;
}

.col-id {
  width: 40px;
}
/* 预览：英文/中文加宽等宽 */
.col-en-prev,
.col-zh-prev {
  width: 42%;
}
.col-scene-prev {
  width: 8%;
}
.col-diff-prev {
  width: 8%;
}

.col-en {
  width: 36%;
}
.col-zh {
  width: 36%;
}
.col-scene {
  width: 9%;
}
.col-diff {
  width: 7%;
}
.col-act {
  width: 56px;
}

.admin-table {
  border-collapse: collapse;
  font-size: 11px;
}

.admin-table th,
.admin-table td {
  border-bottom: 1px solid var(--wp-surface-low);
  padding: 6px 6px;
  text-align: left;
  vertical-align: top;
}

.admin-table th {
  position: sticky;
  top: 0;
  background: var(--wp-surface);
  font-weight: 700;
}

.cell-en,
.cell-zh {
  word-break: break-word;
  overflow-wrap: anywhere;
}

.cell-en {
  font-weight: 600;
}

.cell-zh {
  color: var(--wp-on-surface-variant);
}

.cell-scene {
  color: var(--wp-on-surface-variant);
  word-break: break-word;
}

.cell-meta {
  font-variant-numeric: tabular-nums;
  text-align: center;
}

.cell-id,
.cell-act {
  font-variant-numeric: tabular-nums;
}

.cell-act {
  text-align: center;
  vertical-align: middle;
}

.btn-danger {
  border: none;
  background: rgba(180, 40, 40, 0.12);
  color: #a32020;
  font-weight: 700;
  font-size: 10px;
  padding: 3px 6px;
  border-radius: 6px;
  cursor: pointer;
}

.admin-result {
  margin-top: 8px;
}
</style>
