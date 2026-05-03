<template>
  <div class="admin-words page-shell admin-lib-page">
    <AppTopBar title="词库调整" show-back :nickname="nickname" @back="goBack" />

    <main class="admin-main">
      <section class="admin-card stats editorial-shadow">
        <h2 class="wp-section-title admin-title">词库概览</h2>
        <div class="stat-row">
          <div class="stat-pill">
            <span class="stat-num">{{ wordStat ?? '—' }}</span>
            <span class="stat-label">词库条数</span>
          </div>
          <button type="button" class="stat-refresh" :disabled="statsLoading" @click="refreshWordStat">
            {{ statsLoading ? '…' : '刷新' }}
          </button>
        </div>
      </section>

      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">词库生成（通义千问）</h2>
        <p class="wp-muted sm">输入主题与条数，由通义千问生成词条；预览无误后再写入词库。</p>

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
            <span>词库类型 / 主题</span>
            <input
              v-model.trim="theme"
              type="text"
              class="admin-input"
              placeholder="如：产品经理、跨境电商"
              maxlength="80"
            />
          </label>
          <label class="admin-label">
            <span>本批生成条数（5～5000）</span>
            <input v-model.number="batchSize" type="number" min="5" max="5000" class="admin-input" />
          </label>
          <p class="wp-muted sm">上限 5000；单次过大可能导致模型超时或输出截断，请视情况分批。</p>
          <div class="admin-actions">
            <button type="button" class="wp-btn-primary" :disabled="loading || !theme" @click="onPreview">
              {{ loading ? '生成中…' : '生成预览' }}
            </button>
          </div>
        </div>
      </section>

      <section v-if="errorMsg" class="admin-err editorial-shadow">{{ errorMsg }}</section>

      <section v-if="previewItems.length" class="admin-card editorial-shadow">
        <div class="admin-preview-head">
          <h3 class="wp-section-title">预览（{{ previewItems.length }} 条）</h3>
          <button type="button" class="wp-btn-outline" :disabled="importing" @click="onImport">
            {{ importing ? '写入中…' : '确认写入词库' }}
          </button>
        </div>
        <div class="admin-table-wrap">
          <table class="admin-table table-fixed">
            <colgroup>
              <col class="col-wp-en" />
              <col class="col-wp-zh" />
              <col class="col-wp-meta" />
              <col class="col-wp-meta" />
            </colgroup>
            <thead>
              <tr>
                <th>英文（词）</th>
                <th>中文（释义）</th>
                <th>分类</th>
                <th>难度</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(row, i) in previewItems" :key="i">
                <td class="cell-en">{{ row.word }}</td>
                <td class="cell-zh">{{ row.definition || row.meaning }}</td>
                <td class="cell-meta">{{ row.category }}</td>
                <td class="cell-meta">{{ row.difficulty }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="importResult" class="admin-result wp-muted sm">
          新增 {{ importResult.added }}，更新 {{ importResult.updated }}，跳过无效 {{ importResult.skipped }}
        </p>
      </section>

      <section class="admin-card editorial-shadow">
        <div class="sec-head">
          <h2 class="wp-section-title admin-title">词库管理</h2>
          <div class="pager">
            <button type="button" :disabled="wordSkip <= 0 || listLoading" @click="prevWord">上一页</button>
            <span class="pager-info">{{ wordSkip + 1 }}-{{ wordEnd }} / {{ wordTotal }}</span>
            <button type="button" :disabled="wordSkip + wordLimit >= wordTotal || listLoading" @click="nextWord">
              下一页
            </button>
          </div>
        </div>
        <div class="admin-table-wrap tall">
          <table class="admin-table table-fixed">
            <colgroup>
              <col class="col-wm-id" />
              <col class="col-wm-en" />
              <col class="col-wm-zh" />
              <col class="col-wm-meta" />
              <col class="col-wm-meta" />
              <col class="col-wm-act" />
            </colgroup>
            <thead>
              <tr>
                <th>ID</th>
                <th>英文（词）</th>
                <th>中文（释义）</th>
                <th>分类</th>
                <th>难度</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="w in wordItems" :key="w.id">
                <td class="cell-id">{{ w.id }}</td>
                <td class="cell-en">{{ w.word }}</td>
                <td class="cell-zh">{{ w.meaning }}</td>
                <td class="cell-meta">{{ w.category }}</td>
                <td class="cell-meta">{{ w.difficulty }}</td>
                <td class="cell-act">
                  <button type="button" class="btn-danger" @click="removeWord(w.id)">删除</button>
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
import {
  previewAdminWords,
  importAdminWords,
  getAdminStats,
  getAdminWordList,
  deleteAdminWord
} from '../api/adminWords'
import { allocateBatchByWeights, redistributeWeightsOnChange } from '../utils/difficultyMix'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const wordStat = ref(0)
const statsLoading = ref(false)
const theme = ref('跨境电商')
const batchSize = ref(20)
/** 难度 1～5 相对权重（滑块 0～100） */
const difficultyWeights = ref([20, 20, 20, 20, 20])
const loading = ref(false)
const importing = ref(false)
const errorMsg = ref('')
const previewItems = ref([])
const importResult = ref(null)

const wordLimit = 20
const wordSkip = ref(0)
const wordTotal = ref(0)
const wordItems = ref([])
const listLoading = ref(false)

const wordEnd = computed(() => Math.min(wordSkip.value + wordItems.value.length, wordTotal.value))

const plannedDifficultySummary = computed(() => {
  const n = Math.min(5000, Math.max(5, Number(batchSize.value) || 0))
  const alloc = allocateBatchByWeights(n, difficultyWeights.value)
  return alloc.map((c, i) => (c > 0 ? `难${i + 1}：${c} 条` : null)).filter(Boolean).join('，')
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

async function refreshWordStat() {
  statsLoading.value = true
  try {
    const s = await getAdminStats()
    wordStat.value = s.word_total
  } catch {
    wordStat.value = '—'
  } finally {
    statsLoading.value = false
  }
}

async function loadWords() {
  listLoading.value = true
  try {
    const res = await getAdminWordList(wordSkip.value, wordLimit)
    wordTotal.value = res.total
    wordItems.value = res.items || []
  } catch {
    wordItems.value = []
  } finally {
    listLoading.value = false
  }
}

function prevWord() {
  wordSkip.value = Math.max(0, wordSkip.value - wordLimit)
  loadWords()
}
function nextWord() {
  wordSkip.value += wordLimit
  loadWords()
}

async function onPreview() {
  errorMsg.value = ''
  importResult.value = null
  loading.value = true
  try {
    const res = await previewAdminWords({
      theme: theme.value,
      batch_size: batchSize.value,
      difficulty_weights: difficultyWeights.value.map((x) => Number(x) || 0)
    })
    previewItems.value = Array.isArray(res.items) ? res.items : []
    if (!previewItems.value.length) errorMsg.value = '未解析到词条，请重试或调小条数。'
  } catch (e) {
    previewItems.value = []
    errorMsg.value = e.message || '生成失败'
  } finally {
    loading.value = false
  }
}

async function onImport() {
  if (!previewItems.value.length) return
  errorMsg.value = ''
  importing.value = true
  try {
    const res = await importAdminWords({ items: previewItems.value })
    importResult.value = res
    await refreshWordStat()
    await loadWords()
  } catch (e) {
    errorMsg.value = e.message || '写入失败'
  } finally {
    importing.value = false
  }
}

async function removeWord(id) {
  if (!confirm(`确定删除词条 #${id}？将同步清除用户对该词的学习记录。`)) return
  try {
    await deleteAdminWord(id)
    await refreshWordStat()
    await loadWords()
  } catch (e) {
    errorMsg.value = e.message || '删除失败'
  }
}

onMounted(async () => {
  await refreshWordStat()
  await loadWords()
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
  margin-top: 14px;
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
  color: var(--wp-on-surface);
}

.admin-input {
  border: 1px solid var(--wp-outline);
  border-radius: 10px;
  padding: 8px 10px;
  font-size: 13px;
  background: var(--wp-surface-low);
}

.admin-actions {
  margin-top: 4px;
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

.wp-btn-primary {
  width: 100%;
  border: none;
  border-radius: 12px;
  padding: 10px 14px;
  font-weight: 700;
  font-size: 14px;
  color: #fff;
  background: linear-gradient(145deg, var(--wp-primary), #0a7c5f);
  cursor: pointer;
}

.wp-btn-primary:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.admin-err {
  padding: 12px 14px;
  border-radius: var(--wp-radius-xl);
  background: rgba(180, 40, 40, 0.08);
  color: #a32020;
  font-size: 14px;
  margin-bottom: 16px;
}

.admin-preview-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.admin-preview-head h3 {
  font-size: 0.9rem;
  margin: 0;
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
  cursor: not-allowed;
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
  max-height: 52vh;
  overflow-y: auto;
}

.admin-table-wrap.tall {
  max-height: 48vh;
}

/* 英文列 / 中文列等宽 */
.table-fixed {
  table-layout: fixed;
  width: 100%;
}

/* 预览：英文/中文加宽、等宽 */
.col-wp-en,
.col-wp-zh {
  width: 45%;
}
.col-wp-meta {
  width: 5%;
}

/* 管理列表：英文/中文加宽、等宽 */
.col-wm-id {
  width: 40px;
}
.col-wm-en,
.col-wm-zh {
  width: 38%;
}
.col-wm-meta {
  width: 7%;
}
.col-wm-act {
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
  font-weight: 700;
}

.cell-zh {
  color: var(--wp-on-surface-variant);
}

.cell-id,
.cell-meta,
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
  margin-top: 10px;
}
</style>
