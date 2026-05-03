<template>
  <div class="admin-users page-shell admin-lib-page">
    <AppTopBar title="用户学习进度" show-back :nickname="nickname" @back="goBack">
      <template #actions>
        <button
          type="button"
          class="export-xlsx-btn"
          :disabled="exportBusy"
          @click="onExportExcel"
        >
          {{ exportBusy ? '导出中…' : '导出 Excel' }}
        </button>
      </template>
    </AppTopBar>

    <main class="admin-main">
      <section v-if="analytics" class="admin-card editorial-shadow analytics-card">
        <h2 class="wp-section-title admin-title">全站定量分析</h2>
        <p class="wp-muted sm">{{ analytics.note }}</p>
        <div class="analytics-grid">
          <div class="an-pill">
            <span class="an-num">{{ analytics.total_users }}</span>
            <span class="an-lab">注册用户</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.users_with_word_activity }}</span>
            <span class="an-lab">有过词学习</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.avg_words_learned }}</span>
            <span class="an-lab">人均已学词（有记录用户）</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.avg_words_mastered }}</span>
            <span class="an-lab">人均已掌握词</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.avg_sentence_distinct_practiced }}</span>
            <span class="an-lab">人均已练不同句（练过句的用户）</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.total_exam_submits }}</span>
            <span class="an-lab">自测提交总次数</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.avg_exam_score ?? '—' }}</span>
            <span class="an-lab">全站自测均分</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.dialogue_marked_done_total ?? 0 }}</span>
            <span class="an-lab">对话已学完(有效笔记)</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.users_with_dialogue_activity ?? 0 }}</span>
            <span class="an-lab">有过对话已学完</span>
          </div>
          <div class="an-pill">
            <span class="an-num">{{ analytics.avg_dialogue_completions_per_user ?? 0 }}</span>
            <span class="an-lab">人均对话已学完</span>
          </div>
        </div>
        <h3 class="an-subh">已学用户 · 掌握占已学比例分布</h3>
        <div class="bucket-list">
          <div v-for="b in analytics.mastery_buckets" :key="b.label" class="bucket-row">
            <span class="bucket-lab">{{ b.label }}</span>
            <div class="bucket-bar">
              <div
                class="bucket-fill"
                :style="{ width: bucketWidthPct(b.user_count) + '%' }"
              />
            </div>
            <span class="bucket-cnt">{{ b.user_count }} 人</span>
          </div>
        </div>
      </section>

      <section v-if="trendPoints.length" class="admin-card editorial-shadow trend-card">
        <div class="trend-head">
          <h2 class="wp-section-title admin-title">学习趋势</h2>
          <div class="trend-controls">
            <label class="trend-ctl">
              <span>范围</span>
              <select v-model="trendUserKey" class="trend-select" @change="fetchTrends">
                <option value="">全站合计</option>
                <option v-for="p in pickerItems" :key="p.user_id" :value="String(p.user_id)">
                  {{ p.nickname }} (#{{ p.user_id }})
                </option>
              </select>
            </label>
            <label class="trend-ctl">
              <span>天数</span>
              <select v-model.number="trendDays" class="trend-select" @change="fetchTrends">
                <option :value="7">7 天</option>
                <option :value="14">14 天</option>
                <option :value="30">30 天</option>
              </select>
            </label>
          </div>
        </div>
        <p class="wp-muted sm trend-scope">
          {{
            trendUserKey === ''
              ? '当前为全站按 UTC 日聚合'
              : `用户 #${trendMeta.user_id} ${trendMeta.nickname || ''}`
          }}
        </p>
        <p class="wp-muted sm trend-note">{{ trendNote }}</p>
        <div class="trend-legend">
          <span class="trend-leg vocab"><i /> 词汇活跃</span>
          <span class="trend-leg speak"><i /> 听说更新</span>
          <span class="trend-leg exam"><i /> 自测提交</span>
        </div>
        <div class="trend-explain" lang="zh-CN">
          <p class="trend-explain-lead">
            下图<strong>不是打分</strong>，纵轴表示<strong>当天发生的条数/次数</strong>（按
            <strong>UTC 自然日</strong>切分）。折线越高，说明该日对应行为越活跃；三条线可分别看出「背单词」「练句子」「提交阶段性自测」的节奏。
          </p>
          <ul class="trend-explain-list">
            <li>
              <strong class="ex-vocab">词汇活跃</strong>：统计当日有多少条<strong>单词学习记录</strong>的「最近答题/操作时间」落在当天（如作答、标记太简单等会刷新该时间）。反映<strong>词库 SRS 侧的使用强度</strong>，不代表正确率或掌握程度。
            </li>
            <li>
              <strong class="ex-speak">听说更新</strong>：统计当日有多少条<strong>句子练习记录</strong>的「最近练习时间」落在当天。每条记录对应用户练过的一个句子；同一天对同一句多次练习通常仍计为<strong>一条记录被更新</strong>，因此更贴近「当天有多少句被练到」，而非精确点击次数。
            </li>
            <li>
              <strong class="ex-exam">自测提交</strong>：统计当日<strong>完成并提交阶段性自测</strong>的次数（每次提交算 1 次；可含词汇/听力/翻译混合卷）。得分、均分、通过率、最近卷型见下方「学习数据」表。
            </li>
          </ul>
        </div>
        <div class="trend-chart-wrap">
          <svg
            class="trend-svg"
            :viewBox="`0 0 ${chartW} ${chartH}`"
            preserveAspectRatio="xMidYMid meet"
          >
            <g class="trend-grid">
              <line
                v-for="(gy, gi) in gridYs"
                :key="'g' + gi"
                :x1="padL"
                :y1="gy"
                :x2="chartW - padR"
                :y2="gy"
              />
            </g>
            <polyline class="trend-line trend-line--vocab" :points="vocabLinePoints" fill="none" />
            <polyline class="trend-line trend-line--speak" :points="speakLinePoints" fill="none" />
            <polyline class="trend-line trend-line--exam" :points="examLinePoints" fill="none" />
            <g class="trend-dots">
              <circle
                v-for="(p, i) in dotCoordsVocab"
                :key="'v' + i"
                :cx="p.x"
                :cy="p.y"
                r="3.5"
                class="dot-vocab"
              />
              <circle
                v-for="(p, i) in dotCoordsSpeak"
                :key="'s' + i"
                :cx="p.x"
                :cy="p.y"
                r="3.5"
                class="dot-speak"
              />
              <circle
                v-for="(p, i) in dotCoordsExam"
                :key="'e' + i"
                :cx="p.x"
                :cy="p.y"
                r="3.5"
                class="dot-exam"
              />
            </g>
          </svg>
        </div>
        <div class="trend-x-labels">
          <span v-for="(lb, i) in xLabels" :key="i" class="trend-x-lb">{{ lb }}</span>
        </div>
      </section>

      <section class="admin-card editorial-shadow">
        <div class="sec-head">
          <h2 class="wp-section-title admin-title">学习数据</h2>
          <div class="pager">
            <button type="button" :disabled="skip <= 0 || loading" @click="prevPage">上一页</button>
            <span class="pager-info">{{ pageLabel }}</span>
            <button type="button" :disabled="skip + limit >= total || loading" @click="nextPage">
              下一页
            </button>
          </div>
        </div>
        <p v-if="libWords != null && libSent != null" class="wp-muted sm lib-summary">
          全库：<strong>词库 {{ libWords }}</strong> 条 · <strong>语句 {{ libSent }}</strong> 句。下表含词库 SRS、听说、阶段性自测、<strong>对话已学完</strong>（与登录昵称绑定）及扩展指标。
        </p>
        <p class="wp-muted sm export-hint">
          「导出 Excel」将下载完整工作簿：说明、全站分析（含掌握度柱状图）、全站 7/14/30 天趋势（每日数据 + 折线图）、用户索引、全部用户学习进度明细（与下表列一致，并含最近自测 UTC 时间）。
        </p>
        <p class="wp-muted sm lib-legend">
          <strong>词库「待复习」</strong>：该用户已学过、未标记「已掌握」、且记忆曲线约定的下次复习日
          <strong>不晚于当天</strong>的单词数量（与「词汇」页今日到期复习队列一致；日期按<strong>服务器日历日</strong>）。
          <strong>自测「最近时间」</strong>为<strong>北京时间（东八区）</strong>；「最近题」为整场<strong>答对数/总题数</strong>（非仅词汇题）。
        </p>

        <div v-if="errMsg" class="admin-err editorial-shadow">{{ errMsg }}</div>

        <div v-else class="admin-table-wrap tall">
          <table class="admin-table admin-table-progress">
            <thead>
              <tr class="grp-row">
                <th rowspan="2" class="th-nick">昵称</th>
                <th colspan="4" class="th-grp th-words">词库（SRS）</th>
                <th colspan="5" class="th-grp th-sents">语句（听说）</th>
                <th colspan="8" class="th-grp th-exam">阶段性自测</th>
                <th colspan="2" class="th-grp th-dlg">对话（小红书）</th>
                <th colspan="11" class="th-grp th-extend">扩展指标</th>
              </tr>
              <tr class="sub-row">
                <th>已学</th>
                <th>已掌握</th>
                <th>待复习</th>
                <th>剩余新词</th>
                <th>已练句</th>
                <th>剩余句</th>
                <th>练习次数</th>
                <th>句掌握</th>
                <th>全练完</th>
                <th>次数</th>
                <th>均分</th>
                <th>≥80%</th>
                <th>最近得分</th>
                <th>最近卷型</th>
                <th>最近题</th>
                <th>最高</th>
                <th>最近时间(北京)</th>
                <th>已学完篇</th>
                <th>最近学完(北京)</th>
                <th>生词本</th>
                <th>词7d</th>
                <th>词30d</th>
                <th>句7d</th>
                <th>句30d</th>
                <th>词库%</th>
                <th>掌握/学%</th>
                <th>学习天</th>
                <th>连续</th>
                <th>句库%</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="r in items" :key="r.user_id">
                <td class="cell-zh cell-nick">{{ r.nickname }}</td>
                <td class="cell-meta">{{ r.words_learned }}</td>
                <td class="cell-meta">{{ r.words_mastered }}</td>
                <td class="cell-meta">{{ r.due_reviews_today }}</td>
                <td class="cell-meta">{{ r.new_words_remaining }}</td>
                <td class="cell-meta">{{ r.sentences_practiced_distinct }}</td>
                <td class="cell-meta">{{ r.sentences_new_remaining }}</td>
                <td class="cell-meta">{{ r.sentence_practice_opens }}</td>
                <td class="cell-meta">{{ r.sentences_mastered }}</td>
                <td class="cell-meta">
                  <span v-if="r.sentences_all_practiced" class="badge ok">是</span>
                  <span v-else class="badge muted">否</span>
                </td>
                <td class="cell-meta">{{ r.exam_attempts }}</td>
                <td class="cell-meta">{{ formatScore(r.exam_avg_score) }}</td>
                <td class="cell-meta">{{ formatPct(r.exam_pass_rate_pct) }}</td>
                <td class="cell-meta">{{ formatScore(r.exam_last_score) }}</td>
                <td class="cell-meta cell-zh">{{ formatPaperType(r.exam_last_paper_type) }}</td>
                <td class="cell-meta">{{ formatExamLastRatio(r) }}</td>
                <td class="cell-meta">{{ formatScore(r.exam_best_score) }}</td>
                <td class="cell-time">{{ r.exam_last_at_beijing || '—' }}</td>
                <td class="cell-meta">{{ r.dialogues_completed_count ?? 0 }}</td>
                <td class="cell-time">{{ r.dialogues_last_completed_at_beijing || '—' }}</td>
                <td class="cell-meta">{{ r.notebook_words ?? 0 }}</td>
                <td class="cell-meta">{{ r.words_active_7d ?? 0 }}</td>
                <td class="cell-meta">{{ r.words_active_30d ?? 0 }}</td>
                <td class="cell-meta">{{ r.sentences_active_7d ?? 0 }}</td>
                <td class="cell-meta">{{ r.sentences_active_30d ?? 0 }}</td>
                <td class="cell-meta">{{ formatPct(r.vocab_library_completion_pct) }}</td>
                <td class="cell-meta">{{ formatPct(r.mastered_of_learned_pct) }}</td>
                <td class="cell-meta">{{ r.study_distinct_days ?? 0 }}</td>
                <td class="cell-meta">{{ r.study_streak_days ?? 0 }}</td>
                <td class="cell-meta">{{ formatPct(r.sentence_library_completion_pct) }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <p v-if="!loading && !items.length && !errMsg" class="wp-muted sm">暂无用户数据。</p>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import {
  getAdminUserLearningProgress,
  getAdminLearningTrends,
  getAdminUserPicker,
  getAdminLearningAnalytics,
  downloadAdminLearningProgressExcel
} from '../api/adminUsers'
import AppTopBar from '../components/AppTopBar.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const skip = ref(0)
const limit = 30
const total = ref(0)
const items = ref([])
const libWords = ref(null)
const libSent = ref(null)
const loading = ref(false)
const errMsg = ref('')
const trendPoints = ref([])
const trendNote = ref('')
const trendUserKey = ref('')
const trendDays = ref(14)
const trendMeta = ref({ user_id: null, nickname: '' })
const pickerItems = ref([])
const analytics = ref(null)
const bucketMax = ref(1)
const exportBusy = ref(false)

const chartW = 320
const chartH = 140
const padL = 28
const padR = 12
const padT = 12
const padB = 22

const pageLabel = computed(() => {
  if (!items.value.length) return `0 / ${total.value}`
  const from = skip.value + 1
  const to = skip.value + items.value.length
  return `${from}-${to} / ${total.value}`
})

function goBack() {
  router.back()
}

async function onExportExcel() {
  if (exportBusy.value) return
  exportBusy.value = true
  try {
    await downloadAdminLearningProgressExcel()
  } catch (e) {
    alert(e?.message || '导出失败')
  } finally {
    exportBusy.value = false
  }
}

function formatScore(v) {
  if (v == null || v === '') return '—'
  const n = Number(v)
  if (!Number.isFinite(n)) return '—'
  return Number.isInteger(n) ? String(n) : n.toFixed(1)
}

/** 最近一场自测：答对/总题（整场，含听力/翻译） */
function formatExamLastRatio(r) {
  const c = r.exam_last_vocab_correct
  const t = r.exam_last_vocab_total
  if (c == null || t == null) return '—'
  return `${c}/${t}`
}

function formatPaperType(pt) {
  if (pt == null || pt === '') return '—'
  const m = {
    vocab: '词汇',
    listening: '听力',
    translation: '翻译',
    mixed: '综合',
    empty: '—'
  }
  return m[String(pt)] || String(pt)
}

function formatPct(v) {
  if (v == null || v === '') return '—'
  const n = Number(v)
  if (!Number.isFinite(n)) return '—'
  return `${n}%`
}

function bucketWidthPct(cnt) {
  const m = bucketMax.value || 1
  return Math.min(100, Math.round((100 * cnt) / m))
}

const vocabVals = computed(() => trendPoints.value.map((p) => Number(p.vocab_answer_events) || 0))
const speakVals = computed(() => trendPoints.value.map((p) => Number(p.sentence_practice_rows) || 0))
const examVals = computed(() => trendPoints.value.map((p) => Number(p.exam_submits) || 0))

const chartMax = computed(() => {
  const m = Math.max(1, ...vocabVals.value, ...speakVals.value, ...examVals.value)
  return m
})

const innerW = computed(() => chartW - padL - padR)
const innerH = computed(() => chartH - padT - padB)

const gridYs = computed(() => {
  const h = innerH.value
  const t = padT
  return [t + h * 0.5, t + h]
})

function yFor(v) {
  const h = innerH.value
  const max = chartMax.value
  const t = padT
  if (max <= 0) return t + h
  return t + h - (v / max) * h
}

const vocabLinePoints = computed(() => {
  const n = vocabVals.value.length
  if (!n) return ''
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return vocabVals.value
    .map((v, i) => `${padL + i * step},${yFor(v)}`)
    .join(' ')
})

const speakLinePoints = computed(() => {
  const n = speakVals.value.length
  if (!n) return ''
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return speakVals.value
    .map((v, i) => `${padL + i * step},${yFor(v)}`)
    .join(' ')
})

const examLinePoints = computed(() => {
  const n = examVals.value.length
  if (!n) return ''
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return examVals.value
    .map((v, i) => `${padL + i * step},${yFor(v)}`)
    .join(' ')
})

const dotCoordsVocab = computed(() => {
  const n = vocabVals.value.length
  if (!n) return []
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return vocabVals.value.map((v, i) => ({ x: padL + i * step, y: yFor(v) }))
})

const dotCoordsSpeak = computed(() => {
  const n = speakVals.value.length
  if (!n) return []
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return speakVals.value.map((v, i) => ({ x: padL + i * step, y: yFor(v) }))
})

const dotCoordsExam = computed(() => {
  const n = examVals.value.length
  if (!n) return []
  const w = innerW.value
  const step = n > 1 ? w / (n - 1) : 0
  return examVals.value.map((v, i) => ({ x: padL + i * step, y: yFor(v) }))
})

const xLabels = computed(() =>
  trendPoints.value.map((p) => {
    const s = p.date || ''
    const parts = s.split('-')
    if (parts.length >= 3) return `${parts[1]}/${parts[2]}`
    return s.slice(5)
  })
)

async function fetchTrends() {
  try {
    const uid = trendUserKey.value === '' ? null : Number(trendUserKey.value)
    const data = await getAdminLearningTrends(trendDays.value, uid)
    trendPoints.value = Array.isArray(data.points) ? data.points : []
    trendNote.value = data.note || ''
    trendMeta.value = {
      user_id: data.user_id ?? null,
      nickname: data.nickname || ''
    }
  } catch {
    trendPoints.value = []
    trendNote.value = ''
  }
}

async function fetchPicker() {
  try {
    const data = await getAdminUserPicker(400)
    pickerItems.value = Array.isArray(data.items) ? data.items : []
  } catch {
    pickerItems.value = []
  }
}

async function fetchAnalytics() {
  try {
    const data = await getAdminLearningAnalytics()
    analytics.value = data
    const buckets = data.mastery_buckets || []
    bucketMax.value = Math.max(1, ...buckets.map((b) => b.user_count || 0))
  } catch {
    analytics.value = null
  }
}

async function fetchList() {
  loading.value = true
  errMsg.value = ''
  try {
    const data = await getAdminUserLearningProgress(skip.value, limit)
    total.value = data.total ?? 0
    libWords.value = data.words_library_total ?? null
    libSent.value = data.sentences_library_total ?? null
    items.value = Array.isArray(data.items) ? data.items : []
  } catch (e) {
    errMsg.value = e.message || '加载失败'
    items.value = []
    libWords.value = null
    libSent.value = null
  } finally {
    loading.value = false
  }
}

function prevPage() {
  skip.value = Math.max(0, skip.value - limit)
  fetchList()
}

function nextPage() {
  if (skip.value + limit >= total.value) return
  skip.value += limit
  fetchList()
}

onMounted(() => {
  fetchPicker()
  fetchAnalytics()
  fetchTrends()
  fetchList()
})
</script>

<style scoped>
.admin-main {
  padding-top: 8px;
  padding-bottom: 32px;
}

.trend-card {
  margin-bottom: 18px;
}

.trend-note {
  margin-bottom: 10px;
  line-height: 1.45;
}

.trend-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 14px;
  margin-bottom: 10px;
  font-size: 12px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
}

.trend-leg {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}

.trend-leg i {
  display: inline-block;
  width: 18px;
  height: 3px;
  border-radius: 2px;
}

.trend-leg.vocab i {
  background: var(--wp-primary);
}

.trend-leg.speak i {
  background: var(--wp-tertiary);
}

.trend-chart-wrap {
  width: 100%;
  overflow-x: auto;
  -webkit-overflow-scrolling: touch;
}

.trend-svg {
  width: 100%;
  min-width: 280px;
  height: auto;
  max-height: 200px;
}

.trend-grid line {
  stroke: rgba(191, 201, 195, 0.45);
  stroke-width: 1;
  stroke-dasharray: 4 4;
}

.trend-line {
  stroke-width: 2.25;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.trend-line--vocab {
  stroke: var(--wp-primary);
}

.trend-line--speak {
  stroke: var(--wp-tertiary);
}

.dot-vocab {
  fill: var(--wp-primary);
}

.dot-speak {
  fill: var(--wp-tertiary);
}

.trend-x-labels {
  display: flex;
  justify-content: space-between;
  padding: 4px 0 0;
  margin-left: 20px;
  margin-right: 4px;
}

.trend-x-lb {
  font-size: 10px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  flex: 1;
  text-align: center;
  min-width: 0;
}

.lib-summary {
  margin-bottom: 12px;
  line-height: 1.5;
}

.lib-summary strong {
  color: var(--wp-primary);
}

.lib-legend {
  margin-top: 8px;
  margin-bottom: 4px;
  line-height: 1.55;
  font-size: 12px;
}

.lib-legend strong {
  color: var(--wp-on-surface);
}

.admin-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 22px 18px;
  margin-bottom: 20px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.admin-title {
  font-size: 1.15rem;
  font-weight: 800;
}

.sec-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 12px;
}

.pager {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* 顶栏右侧：椭圆形胶囊按钮，紧邻头像左侧 */
.export-xlsx-btn {
  flex-shrink: 0;
  padding: 6px 16px;
  min-height: 34px;
  border-radius: 999px;
  border: 1px solid var(--wp-primary);
  background: var(--wp-primary);
  color: var(--wp-on-primary);
  font-size: 12px;
  font-weight: 700;
  font-family: var(--font-app);
  line-height: 1.2;
  white-space: nowrap;
  cursor: pointer;
  -webkit-tap-highlight-color: transparent;
}

.export-xlsx-btn:active:not(:disabled) {
  opacity: 0.92;
  transform: scale(0.98);
}

.export-xlsx-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.export-hint {
  margin-top: 8px;
  line-height: 1.45;
}

.pager button {
  padding: 8px 14px;
  border-radius: var(--wp-radius-lg);
  border: 1px solid var(--wp-outline-variant);
  background: var(--wp-surface-high);
  font-size: 13px;
  font-weight: 600;
}

.pager button:disabled {
  opacity: 0.45;
}

.pager-info {
  font-size: 13px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
}

.admin-err {
  margin: 14px 0;
  padding: 12px 14px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-error-soft);
  color: #7f1d1d;
  font-size: 14px;
}

.admin-table-wrap {
  margin-top: 16px;
  overflow-x: auto;
  border-radius: var(--wp-radius-lg);
  border: 1px solid rgba(191, 201, 195, 0.25);
  -webkit-overflow-scrolling: touch;
}

.admin-table-wrap.tall {
  max-height: none;
}

.analytics-card {
  margin-bottom: 18px;
}

.analytics-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
  gap: 10px;
  margin: 14px 0 18px;
}

.an-pill {
  padding: 10px 12px;
  border-radius: 12px;
  background: var(--wp-surface-low);
  border: 1px solid rgba(6, 78, 59, 0.1);
}

.an-num {
  display: block;
  font-size: 1.1rem;
  font-weight: 900;
  color: var(--wp-primary);
  font-variant-numeric: tabular-nums;
}

.an-lab {
  font-size: 10px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  line-height: 1.35;
}

.an-subh {
  font-size: 13px;
  font-weight: 800;
  margin: 12px 0 8px;
}

.bucket-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.bucket-row {
  display: grid;
  grid-template-columns: 56px 1fr 48px;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}

.bucket-lab {
  font-weight: 700;
  color: var(--wp-on-surface-variant);
}

.bucket-bar {
  height: 8px;
  border-radius: 4px;
  background: rgba(0, 0, 0, 0.06);
  overflow: hidden;
}

.bucket-fill {
  height: 100%;
  border-radius: 4px;
  background: linear-gradient(90deg, var(--wp-primary), #0a7c5f);
  min-width: 2px;
}

.bucket-cnt {
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}

.trend-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.trend-controls {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
}

.trend-ctl {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 11px;
  font-weight: 700;
  color: var(--wp-on-surface-variant);
}

.trend-select {
  min-width: 160px;
  padding: 8px 10px;
  border-radius: 10px;
  border: 1px solid var(--wp-outline);
  background: var(--wp-surface-low);
  font-size: 13px;
  font-weight: 600;
}

.trend-scope {
  margin-bottom: 6px;
}

.trend-explain {
  margin: 12px 0 14px;
  padding: 12px 14px;
  border-radius: 12px;
  background: var(--wp-surface-low);
  border: 1px solid rgba(191, 201, 195, 0.4);
  font-size: 12px;
  line-height: 1.55;
  color: var(--wp-on-surface);
}

.trend-explain-lead {
  margin: 0 0 10px;
  color: var(--wp-on-surface-variant);
}

.trend-explain-lead strong {
  color: var(--wp-on-surface);
}

.trend-explain-list {
  margin: 0;
  padding-left: 1.15rem;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.trend-explain-list li {
  margin: 0;
}

.trend-explain-list .ex-vocab {
  color: var(--wp-primary);
}

.trend-explain-list .ex-speak {
  color: var(--wp-tertiary);
}

.trend-explain-list .ex-exam {
  color: #b45309;
}

.trend-leg.exam i {
  background: #b45309;
}

.trend-line--exam {
  stroke: #b45309;
}

.dot-exam {
  fill: #b45309;
}

.admin-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  min-width: 1480px;
}

.admin-table th,
.admin-table td {
  padding: 8px 6px;
  text-align: center;
  border-bottom: 1px solid rgba(191, 201, 195, 0.2);
  vertical-align: middle;
}

.admin-table .th-nick {
  text-align: left;
  padding-left: 10px;
  min-width: 72px;
  background: var(--wp-surface-low);
}

.admin-table .grp-row th {
  font-size: 11px;
  letter-spacing: 0.04em;
}

.th-grp {
  font-weight: 800;
  color: #fff;
}

.th-words {
  background: linear-gradient(180deg, #0d5c48, #064e3b);
}

.th-sents {
  background: linear-gradient(180deg, #1d6a8a, #0f4c66);
}

.th-exam {
  background: linear-gradient(180deg, #6b4f1d, #4a3a16);
}

.th-dlg {
  background: linear-gradient(180deg, #5b2c6f, #3d1f4d);
}

.th-extend {
  background: linear-gradient(180deg, #374151, #1f2937);
}

.sub-row th {
  font-size: 10px;
  font-weight: 700;
  color: var(--wp-on-surface-variant);
  background: var(--wp-surface-high);
  white-space: nowrap;
}

.cell-nick {
  text-align: left;
  padding-left: 10px;
  font-weight: 600;
}

.cell-meta {
  font-variant-numeric: tabular-nums;
}

.cell-time {
  font-size: 11px;
  color: var(--wp-on-surface-variant);
  white-space: nowrap;
}

.badge {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 800;
}

.badge.ok {
  background: rgba(6, 78, 59, 0.15);
  color: var(--wp-primary);
}

.badge.muted {
  background: rgba(0, 0, 0, 0.06);
  color: var(--wp-on-surface-variant);
}
</style>
