<template>
  <div class="exam page-shell" :class="{ 'exam-active': started && !showResult && questions.length }">
    <template v-if="!started || showResult || !questions.length">
      <AppTopBar show-back :nickname="nickname" @back="goBack" />
    </template>

    <header v-else class="wp-exam-header">
      <div class="wp-exam-header-inner">
        <button type="button" class="wp-icon-btn" aria-label="结束" @click="confirmExit">
          <span class="material-symbols-outlined">close</span>
        </button>
        <div class="wp-exam-header-brand">
          <span class="wp-exam-header-logo" aria-hidden="true">
            <AppBrandLogo />
          </span>
          <h1 class="wp-brand">{{ APP_NAME }}</h1>
        </div>
        <div class="wp-timer-pill">
          <span class="material-symbols-outlined filled-sm">timer</span>
          <span class="font-headline wp-timer-text">{{ timeDisplay }}</span>
        </div>
        <div class="wp-avatar sm">{{ initial }}</div>
      </div>
    </header>

    <main class="exam-main">
      <div v-if="!started" class="wp-exam-start">
        <p class="font-headline wp-start-title">阶段性自测</p>
        <p class="wp-muted">
          词汇题来自「学习」记录（近 30 天优先、薄弱优先）；听力/翻译仅来自「听说」中你练过的句子。请勾选题型与题量后开始。
        </p>

        <div class="wp-exam-types editorial-shadow">
          <label class="wp-type-row">
            <input v-model="cfg.include_vocab" type="checkbox" />
            <span>词汇（英文词 → 四选一中文释义）</span>
            <input v-model.number="cfg.vocab_count" class="wp-count-input" type="number" min="0" max="30" />
            <span class="wp-count-label">题</span>
          </label>
          <label class="wp-type-row">
            <input v-model="cfg.include_listening" type="checkbox" />
            <span>听力填空（听/读句子，填缺失词）</span>
            <input v-model.number="cfg.listening_count" class="wp-count-input" type="number" min="0" max="20" />
            <span class="wp-count-label">题</span>
          </label>
          <label class="wp-type-row">
            <input v-model="cfg.include_translation" type="checkbox" />
            <span>场景翻译（中文 → 英文）</span>
            <input v-model.number="cfg.translation_count" class="wp-count-input" type="number" min="0" max="20" />
            <span class="wp-count-label">题</span>
          </label>
        </div>

        <p v-if="configError" class="wp-config-err">{{ configError }}</p>
        <button type="button" class="wp-cta" :disabled="paperLoading" @click="start">
          {{ paperLoading ? '生成试卷中…' : '开始考试' }}
        </button>
        <p class="wp-latest">
          最近成绩：
          <template v-if="latest?.has_record">
            {{ latestScoreDisplay }}%
            <span v-if="latest.paper_type" class="wp-latest-type">（{{ paperTypeLabel(latest.paper_type) }}）</span>
            <span v-if="latest.taken_at_beijing" class="wp-latest-time">（{{ latest.taken_at_beijing }} 北京）</span>
          </template>
          <template v-else>暂无成绩</template>
        </p>
      </div>

      <div v-else-if="questions.length === 0 && !showResult" class="wp-center wp-muted">
        {{ emptyMessage || '暂无题目：请先在「学习」记单词，并在「听说」练句子后再试。' }}
      </div>

      <template v-else-if="questions.length && !showResult">
        <div class="wp-exam-progress">
          <div>
            <p class="wp-kicker">{{ currentQtypeLabel }}</p>
            <div class="wp-progress-line">
              <span class="font-headline wp-q-num">第 {{ currentIndex + 1 }} 题</span>
              <span class="font-headline wp-q-total">共 {{ questions.length }} 题</span>
            </div>
          </div>
          <div class="wp-bar-wrap">
            <div class="wp-bar-fill" :style="{ width: progressPct + '%' }" />
          </div>
        </div>

        <!-- 词汇 -->
        <template v-if="qtype === 'vocab'">
          <section class="wp-q-area">
            <div class="wp-q-accent" />
            <h2 class="font-headline wp-q-title">
              <span class="wp-q-word">"{{ current?.word }}"</span> 的正确定义是？
            </h2>
            <p class="wp-q-sub">
              {{
                current?.category
                  ? `选择「${current.category}」场景中最准确的术语释义。`
                  : '选择跨境业务场景中最准确的术语释义。'
              }}
            </p>
          </section>
          <div class="wp-options">
            <button
              v-for="(opt, i) in current?.options"
              :key="i"
              type="button"
              class="wp-opt"
              :class="{
                selected: selected === i,
                correct: showFeedback && opt === current?.answer,
                wrong: showFeedback && selected === i && opt !== current?.answer
              }"
              @click="select(i)"
            >
              <div class="wp-opt-inner">
                <span class="wp-opt-letter">{{ letter(i) }}</span>
                <span class="wp-opt-text">{{ opt }}</span>
              </div>
              <span v-if="showFeedback && opt === current?.answer" class="material-symbols-outlined wp-check filled">check_circle</span>
            </button>
          </div>
        </template>

        <!-- 听力填空 -->
        <template v-else-if="qtype === 'listening'">
          <section class="wp-q-area">
            <div class="wp-q-accent" />
            <h2 class="font-headline wp-q-title">听力填空</h2>
            <p class="wp-q-sub">点击「朗读」听完整句，在横线处填入所缺英文词（可只听或对照句子）。</p>
            <p class="wp-listen-display font-headline">{{ current?.display_text }}</p>
            <button type="button" class="wp-read-aloud" @click="playListening">
              <span class="material-symbols-outlined">volume_up</span>
              朗读
            </button>
            <label class="wp-fill-label">你的答案</label>
            <input
              v-model="textAnswer"
              class="wp-text-input"
              type="text"
              autocomplete="off"
              placeholder="英文单词"
              :readonly="showFeedback"
            />
            <p v-if="current?.hint" class="wp-q-sub wp-hint-line">{{ current.hint }}</p>
            <button
              v-if="current?.answer"
              type="button"
              class="wp-link-lexicon"
              @click="listeningLexiconOpen = !listeningLexiconOpen"
            >
              <span class="material-symbols-outlined">menu_book</span>
              {{ listeningLexiconOpen ? '收起释义' : '查看所填词释义' }}
            </button>
            <div v-show="listeningLexiconOpen" class="wp-listen-lex editorial-shadow">
              <template v-if="current?.answer_has_lexicon">
                <p v-if="current.answer_phonetic" class="wp-tip-p">
                  音标 <span class="wp-phonetic">{{ current.answer_phonetic }}</span>
                </p>
                <p class="wp-tip-p">
                  <strong>{{ current.answer }}</strong>
                  <span class="wp-muted">（{{ current.answer_category || '词库' }}）</span>：{{ current.answer_meaning }}
                </p>
                <p v-if="current.answer_example_zh" class="wp-tip-p">例（中）：{{ current.answer_example_zh }}</p>
                <p v-if="current.answer_example" class="wp-tip-p wp-hint-en">例（英）：{{ current.answer_example }}</p>
              </template>
              <template v-else>
                <p class="wp-tip-p">
                  词库中暂无「<strong>{{ current?.answer }}</strong>」的独立词条，请结合全句与上方句子提示理解。
                </p>
              </template>
            </div>
          </section>
          <div v-show="showFeedback" class="wp-tip editorial-shadow">
            <div class="wp-tip-h">
              <span class="material-symbols-outlined">check_circle</span>
              <h4 class="font-headline">{{ listeningOk ? '正确' : '参考答案' }}</h4>
            </div>
            <p class="wp-tip-p">
              正确答案：<strong>{{ current?.answer }}</strong>
              <template v-if="!listeningOk && textAnswer.trim()">；你填的：{{ textAnswer.trim() }}</template>
            </p>
            <p v-if="current?.answer_has_lexicon && current?.answer_meaning" class="wp-tip-p">
              释义：{{ current.answer_meaning }}
              <template v-if="current.answer_example_zh">；{{ current.answer_example_zh }}</template>
            </p>
            <p v-if="current?.full_text" class="wp-tip-p wp-full-sentence">全句：{{ current.full_text }}</p>
          </div>
        </template>

        <!-- 场景翻译 -->
        <template v-else-if="qtype === 'translation'">
          <section class="wp-q-area">
            <div class="wp-q-accent" />
            <h2 class="font-headline wp-q-title">场景翻译</h2>
            <p class="wp-q-sub">{{ current?.scene || '请将下列中文译为地道英文。' }}</p>
            <p class="wp-trans-zh font-headline">{{ current?.chinese }}</p>
            <label class="wp-fill-label">英文翻译</label>
            <textarea
              v-model="textAnswer"
              class="wp-text-input wp-textarea"
              rows="3"
              autocomplete="off"
              placeholder="输入英文（大意正确即可）"
              :readonly="showFeedback"
            />
          </section>
          <div v-show="showFeedback" class="wp-tip editorial-shadow">
            <div class="wp-tip-h">
              <span class="material-symbols-outlined">translate</span>
              <h4 class="font-headline">{{ translationOk ? '正确' : '参考译文' }}</h4>
            </div>
            <p class="wp-tip-p"><strong>{{ current?.answer_en }}</strong></p>
            <p v-if="!translationOk && textAnswer.trim()" class="wp-tip-p">你的译文：{{ textAnswer.trim() }}</p>
          </div>
        </template>

        <div v-show="showFeedback && qtype === 'vocab'" class="wp-tip editorial-shadow">
          <div class="wp-tip-h">
            <span class="material-symbols-outlined">lightbulb</span>
            <h4 class="font-headline">专业贴士</h4>
          </div>
          <p class="wp-tip-p">{{ current?.tip || '结合业务场景理解术语，比死记硬背更利于长期记忆。' }}</p>
        </div>
      </template>

      <div v-else-if="showResult" class="wp-result">
        <h2 class="font-headline wp-result-title">考试完成</h2>
        <div class="wp-score">{{ score }}%</div>
        <p class="wp-muted">正确 {{ correctCount }} / {{ resultTotal }} 题</p>
        <p v-if="wrongWordIds.length" class="wp-wrong-hint wp-muted">
          词汇错题 <strong>{{ wrongWordIds.length }}</strong> 道，可一键加入生词本
        </p>
        <ul v-if="wrongItems.length" class="wp-wrong-list">
          <li v-for="(w, i) in wrongItems" :key="i" class="wp-wrong-li">
            <span class="wp-wrong-tag">{{ wrongQtypeLabel(w.qtype) }}</span>
            <span class="wp-wrong-body">{{ w.prompt }}</span>
            <span v-if="w.user_answer" class="wp-wrong-ua">你的：{{ w.user_answer }}</span>
          </li>
        </ul>
        <button
          v-if="wrongWordIds.length && !examNotebookDone"
          type="button"
          class="wp-cta wp-cta-secondary"
          :disabled="examNotebookBusy"
          @click="addWrongToNotebook"
        >
          {{ examNotebookBusy ? '加入中…' : '词汇错题加入生词本' }}
        </button>
        <button type="button" class="wp-cta" @click="restartConfig">再考一次</button>
      </div>
    </main>

    <footer v-if="started && questions.length && !showResult" class="wp-exam-footer">
      <div class="wp-exam-footer-inner">
        <button type="button" class="wp-foot-skip" @click="skipQuestion">跳过</button>
        <button type="button" class="wp-foot-next" :disabled="footerNextDisabled" @click="onNextFooter">
          {{ showFeedback ? '下一题' : '确认' }}
        </button>
      </div>
    </footer>

  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { postExamPaper, submitExam, getLatestResult } from '../api/exam'
import { batchAddToNotebook } from '../api/notebook'
import AppTopBar from '../components/AppTopBar.vue'
import { APP_NAME } from '../constants/branding'
import AppBrandLogo from '../components/AppBrandLogo.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')
const initial = computed(() => nickname.value.trim().slice(0, 1).toUpperCase())

const cfg = ref({
  include_vocab: true,
  include_listening: true,
  include_translation: true,
  vocab_count: 10,
  listening_count: 5,
  translation_count: 5
})

const started = ref(false)
const showResult = ref(false)
const questions = ref([])
const currentIndex = ref(0)
const selected = ref(null)
const textAnswer = ref('')
const correctCount = ref(0)
const latest = ref(null)
const timer = ref(null)
const timeLeft = ref(300)
const showFeedback = ref(false)
const resultTotal = ref(0)
const wrongWordIds = ref([])
const wrongItems = ref([])
const examNotebookBusy = ref(false)
const examNotebookDone = ref(false)
const paperLoading = ref(false)
const emptyMessage = ref('')
const paperTypeFromServer = ref('mixed')
const configError = ref('')
/** 听力题：是否展开「所填词」词库释义 */
const listeningLexiconOpen = ref(false)

const current = computed(() => questions.value[currentIndex.value])
const qtype = computed(() => (current.value?.qtype || 'vocab'))

const score = computed(() =>
  resultTotal.value > 0 ? Math.round((correctCount.value / resultTotal.value) * 100) : 0
)

const latestScoreDisplay = computed(() => {
  const s = latest.value?.score
  if (s == null || Number.isNaN(Number(s))) return '—'
  return Number.isInteger(s) ? s : Number(s).toFixed(1).replace(/\.0$/, '')
})

const timeDisplay = computed(() => {
  const s = Math.max(0, timeLeft.value)
  const m = Math.floor(s / 60)
  const r = s % 60
  return `${String(m).padStart(2, '0')}:${String(r).padStart(2, '0')}`
})

const progressPct = computed(() => {
  const n = questions.value.length
  if (!n) return 0
  return Math.round(((currentIndex.value + 1) / n) * 100)
})

const currentQtypeLabel = computed(() => {
  const t = qtype.value
  if (t === 'listening') return '听力填空'
  if (t === 'translation') return '场景翻译'
  return '词汇四选一'
})

const listeningOk = computed(() => {
  const q = current.value
  if (!q || q.qtype !== 'listening' || !showFeedback.value) return false
  return listeningMatch(q.answer, textAnswer.value)
})

const translationOk = computed(() => {
  const q = current.value
  if (!q || q.qtype !== 'translation' || !showFeedback.value) return false
  return translationMatch(q.answer_en, textAnswer.value)
})

const footerNextDisabled = computed(() => {
  if (showFeedback.value) return false
  if (qtype.value === 'vocab') return selected.value === null
  return !textAnswer.value.trim()
})

function letter(i) {
  return String.fromCharCode(65 + i)
}

function paperTypeLabel(pt) {
  const m = { vocab: '词汇', listening: '听力', translation: '翻译', mixed: '综合' }
  return m[pt] || pt || '综合'
}

function wrongQtypeLabel(t) {
  if (t === 'listening') return '听力'
  if (t === 'translation') return '翻译'
  return '词汇'
}

function normEn(s) {
  return String(s || '')
    .toLowerCase()
    .trim()
    .replace(/[^\w\s]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim()
}

function levenshtein(s, t) {
  const m = s.length
  const n = t.length
  if (!m) return n
  if (!n) return m
  const rows = Array.from({ length: m + 1 }, () => Array(n + 1).fill(0))
  for (let i = 0; i <= m; i++) rows[i][0] = i
  for (let j = 0; j <= n; j++) rows[0][j] = j
  for (let i = 1; i <= m; i++) {
    for (let j = 1; j <= n; j++) {
      const cost = s[i - 1] === t[j - 1] ? 0 : 1
      rows[i][j] = Math.min(rows[i - 1][j] + 1, rows[i][j - 1] + 1, rows[i - 1][j - 1] + cost)
    }
  }
  return rows[m][n]
}

/** 与后端 translation_match 接近：归一化后相似度 ≥ 0.88 */
function translationMatch(reference, user) {
  const a = normEn(reference)
  const b = normEn(user)
  if (!b) return false
  if (a === b) return true
  const mx = Math.max(a.length, b.length)
  if (!mx) return true
  const dist = levenshtein(a, b)
  return 1 - dist / mx >= 0.88
}

function listeningMatch(answer, user) {
  return normEn(answer) === normEn(user)
}

function validateConfig() {
  const c = cfg.value
  const v = c.include_vocab && c.vocab_count > 0
  const l = c.include_listening && c.listening_count > 0
  const t = c.include_translation && c.translation_count > 0
  if (!v && !l && !t) {
    return '请至少勾选一种题型，且题数大于 0'
  }
  return ''
}

async function load() {
  try {
    const data = await getLatestResult()
    if (data && typeof data.has_record === 'boolean') {
      latest.value = data
    } else if (data && data.score != null) {
      latest.value = {
        has_record: true,
        score: data.score,
        vocab_correct: data.vocab_correct,
        vocab_total: data.vocab_total,
        paper_type: data.paper_type
      }
    } else {
      latest.value = { has_record: false }
    }
  } catch {
    latest.value = { has_record: false }
  }
}

function pushWrongWordId(wordId) {
  if (wordId == null) return
  const id = Number(wordId)
  if (!Number.isFinite(id)) return
  if (wrongWordIds.value.includes(id)) return
  wrongWordIds.value = [...wrongWordIds.value, id]
}

function recordWrong(q, userAnswer, skipped) {
  if (!q) return
  const qt = q.qtype || 'vocab'
  let prompt = ''
  if (qt === 'vocab') prompt = q.word || ''
  else if (qt === 'listening') prompt = q.display_text || q.full_text || ''
  else prompt = q.chinese || ''
  const ua = skipped ? '(跳过)' : userAnswer ?? ''
  const ca = qt === 'vocab' ? q.answer : qt === 'listening' ? q.answer : q.answer_en
  wrongItems.value = [
    ...wrongItems.value,
    {
      qtype: qt,
      word_id: q.word_id ?? null,
      sentence_id: q.sentence_id ?? null,
      prompt,
      user_answer: ua,
      correct_answer: ca
    }
  ]
  if (qt === 'vocab' && q.word_id != null) pushWrongWordId(q.word_id)
}

function gradeCurrentQuestion() {
  const q = current.value
  if (!q) return
  const qt = q.qtype || 'vocab'
  if (qt === 'vocab') {
    if (selected.value === null) return
    const ok = q.options[selected.value] === q.answer
    if (ok) correctCount.value++
    else recordWrong(q, q.options[selected.value], false)
    return
  }
  const raw = textAnswer.value.trim()
  if (!raw) return
  if (qt === 'listening') {
    if (listeningMatch(q.answer, raw)) correctCount.value++
    else recordWrong(q, raw, false)
  } else if (qt === 'translation') {
    if (translationMatch(q.answer_en, raw)) correctCount.value++
    else recordWrong(q, raw, false)
  }
}

function playListening() {
  const q = current.value
  if (!q || q.qtype !== 'listening') return
  try {
    window.speechSynthesis.cancel()
    const u = new SpeechSynthesisUtterance(q.full_text || q.display_text || '')
    u.lang = 'en-US'
    window.speechSynthesis.speak(u)
  } catch {
    /* ignore */
  }
}

async function start() {
  configError.value = validateConfig()
  if (configError.value) return

  paperLoading.value = true
  emptyMessage.value = ''
  let timeLimitSec = 300
  try {
    const body = {
      include_vocab: cfg.value.include_vocab,
      include_listening: cfg.value.include_listening,
      include_translation: cfg.value.include_translation,
      vocab_count: Math.max(0, Number(cfg.value.vocab_count) || 0),
      listening_count: Math.max(0, Number(cfg.value.listening_count) || 0),
      translation_count: Math.max(0, Number(cfg.value.translation_count) || 0)
    }
    const res = await postExamPaper(body)
    const qs = res?.questions || []
    const rawLim = Number(res?.time_limit_sec)
    paperTypeFromServer.value = res?.paper_type || 'mixed'
    if (!qs.length) {
      emptyMessage.value = '未生成题目，请调整题型或先学习/练习。'
      questions.value = []
      started.value = true
      paperLoading.value = false
      return
    }
    questions.value = qs
    timeLimitSec =
      Number.isFinite(rawLim) && rawLim > 0 ? rawLim : Math.min(1500, Math.max(300, qs.length * 30))
  } catch (e) {
    alert(e?.message || '生成试卷失败，请登录后重试')
    paperLoading.value = false
    return
  }
  paperLoading.value = false

  showResult.value = false
  showFeedback.value = false
  wrongWordIds.value = []
  wrongItems.value = []
  examNotebookDone.value = false
  examNotebookBusy.value = false
  started.value = true
  currentIndex.value = 0
  selected.value = null
  textAnswer.value = ''
  correctCount.value = 0
  timeLeft.value = timeLimitSec

  if (timer.value) clearInterval(timer.value)
  timer.value = setInterval(() => {
    timeLeft.value--
    if (timeLeft.value <= 0) finish()
  }, 1000)
}

function select(i) {
  if (showFeedback.value) return
  selected.value = i
}

function skipQuestion() {
  const q = current.value
  if (q) recordWrong(q, '', true)
  showFeedback.value = false
  selected.value = null
  textAnswer.value = ''
  currentIndex.value++
  if (currentIndex.value >= questions.value.length) finish()
}

function onNextFooter() {
  if (!showFeedback.value) {
    if (qtype.value === 'vocab') {
      if (selected.value === null) return
    } else if (!textAnswer.value.trim()) {
      return
    }
    showFeedback.value = true
    return
  }
  gradeCurrentQuestion()
  showFeedback.value = false
  selected.value = null
  textAnswer.value = ''
  currentIndex.value++
  if (currentIndex.value >= questions.value.length) finish()
}

function tryFinishGradeOpenQuestion() {
  const total = questions.value.length
  if (!total || currentIndex.value >= total || !current.value) return
  const q = current.value
  const qt = q.qtype || 'vocab'
  if (qt === 'vocab') {
    if (selected.value !== null) gradeCurrentQuestion()
    return
  }
  if (textAnswer.value.trim()) gradeCurrentQuestion()
  else recordWrong(q, '', true)
}

async function finish() {
  if (timer.value) {
    clearInterval(timer.value)
    timer.value = null
  }
  const total = questions.value.length
  resultTotal.value = total > 0 ? total : 0
  tryFinishGradeOpenQuestion()
  const snapshot = total > 0 ? questions.value.slice() : []
  if (total > 0) {
    try {
      const served_vocab_word_ids = snapshot
        .filter((q) => (q.qtype || 'vocab') === 'vocab' && q.word_id != null)
        .map((q) => Number(q.word_id))
        .filter((id) => Number.isFinite(id))
      const served_sentence_ids = [
        ...new Set(
          snapshot
            .filter((q) => q.sentence_id != null)
            .map((q) => Number(q.sentence_id))
            .filter((id) => Number.isFinite(id))
        )
      ]
      const detail = JSON.stringify({
        wrong_vocab_word_ids: wrongWordIds.value,
        wrong_items: wrongItems.value,
        served_vocab_word_ids,
        served_sentence_ids
      })
      await submitExam(
        correctCount.value,
        total,
        paperTypeFromServer.value || 'mixed',
        detail
      )
    } catch {
      /* ignore */
    }
  }
  showResult.value = true
  questions.value = []
  showFeedback.value = false
  selected.value = null
  textAnswer.value = ''
  await load()
}

async function addWrongToNotebook() {
  if (!wrongWordIds.value.length || examNotebookBusy.value) return
  examNotebookBusy.value = true
  try {
    const data = await batchAddToNotebook(wrongWordIds.value)
    const n = data?.updated ?? 0
    examNotebookDone.value = true
    alert(`已将 ${n} 个词汇错题加入生词本（可在「生词本」中查看）`)
  } catch (e) {
    alert(e.message || '加入失败')
  } finally {
    examNotebookBusy.value = false
  }
}

function confirmExit() {
  if (confirm('确定结束考试？当前进度将按已作答情况提交。')) {
    finish()
  }
}

function restartConfig() {
  showResult.value = false
  started.value = false
  questions.value = []
  load()
}

function goBack() {
  if (timer.value) {
    clearInterval(timer.value)
    timer.value = null
  }
  router.push('/me')
}

watch(currentIndex, () => {
  listeningLexiconOpen.value = false
  try {
    window.speechSynthesis.cancel()
  } catch {
    /* ignore */
  }
})

onMounted(load)
onUnmounted(() => {
  if (timer.value) clearInterval(timer.value)
  try {
    window.speechSynthesis.cancel()
  } catch {
    /* ignore */
  }
})
</script>

<style scoped>
.exam {
  padding-top: 0;
}

.exam-active {
  padding-bottom: calc(88px + var(--safe-bottom));
}

.exam-main {
  padding-top: 8px;
  padding-bottom: 24px;
}

.wp-exam-header {
  position: sticky;
  top: 0;
  z-index: 50;
  margin-left: -20px;
  margin-right: -20px;
  padding: 8px 16px;
  background: rgba(248, 250, 246, 0.95);
  backdrop-filter: blur(12px);
  border-bottom: 1px solid rgba(191, 201, 195, 0.3);
  box-shadow: 0 1px 0 rgba(0, 0, 0, 0.03);
}

.wp-exam-header-inner {
  display: flex;
  align-items: center;
  gap: 8px;
  max-width: 480px;
  margin: 0 auto;
}

.wp-exam-header-brand {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  gap: 8px;
}

.wp-exam-header-logo {
  width: 28px;
  height: 28px;
  flex-shrink: 0;
}

.wp-exam-header-inner .wp-brand {
  flex: 1;
  min-width: 0;
  font-size: 1rem;
}

.wp-timer-pill {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 999px;
  background: #ffdbcf;
  border: 1px solid rgba(123, 38, 0, 0.08);
  color: #5c1f00;
}

.filled-sm {
  font-variation-settings: 'FILL' 1;
  font-size: 18px;
}

.wp-timer-text {
  font-size: 15px;
  font-weight: 800;
  font-variant-numeric: tabular-nums;
}

.wp-exam-start,
.wp-result {
  text-align: center;
  padding: 40px 12px 32px;
}

.wp-start-title {
  font-size: 1.25rem;
  font-weight: 800;
  margin-bottom: 8px;
}

.wp-exam-types {
  text-align: left;
  max-width: 22rem;
  margin: 20px auto 0;
  padding: 16px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-surface);
  border: 1px solid rgba(191, 201, 195, 0.35);
}

.wp-type-row {
  display: grid;
  grid-template-columns: auto 1fr auto auto;
  align-items: center;
  gap: 8px 10px;
  padding: 10px 0;
  border-bottom: 1px solid rgba(191, 201, 195, 0.25);
  font-size: 14px;
  cursor: pointer;
}

.wp-type-row:last-child {
  border-bottom: none;
}

.wp-type-row input[type='checkbox'] {
  width: 18px;
  height: 18px;
  accent-color: var(--wp-primary);
}

.wp-count-input {
  width: 48px;
  padding: 6px 8px;
  border-radius: 8px;
  border: 1px solid rgba(191, 201, 195, 0.6);
  font-family: var(--font-app);
  font-weight: 700;
  text-align: center;
}

.wp-count-label {
  font-size: 13px;
  color: var(--wp-on-surface-variant);
}

.wp-config-err {
  color: #b91c1c;
  font-size: 14px;
  margin-top: 12px;
}

.wp-cta {
  margin-top: 24px;
  padding: 14px 40px;
  border-radius: var(--wp-radius-xl);
  background: linear-gradient(90deg, var(--wp-primary), #0a6b52);
  color: #fff;
  font-family: var(--font-app);
  font-size: 16px;
  font-weight: 800;
  box-shadow: 0 8px 24px rgba(6, 78, 59, 0.2);
  border: none;
  cursor: pointer;
}

.wp-cta:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}

.wp-wrong-hint {
  margin: 14px 16px 0;
  font-size: 14px;
  line-height: 1.5;
  max-width: 22rem;
}

.wp-wrong-list {
  list-style: none;
  padding: 0 12px;
  margin: 16px auto 0;
  max-width: 24rem;
  text-align: left;
}

.wp-wrong-li {
  font-size: 13px;
  line-height: 1.45;
  padding: 10px 12px;
  margin-bottom: 8px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-high);
  border: 1px solid rgba(191, 201, 195, 0.35);
}

.wp-wrong-tag {
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  background: rgba(6, 78, 59, 0.12);
  color: var(--wp-primary);
  margin-right: 8px;
  vertical-align: top;
}

.wp-wrong-body {
  display: inline;
  word-break: break-word;
}

.wp-wrong-ua {
  display: block;
  margin-top: 6px;
  color: var(--wp-on-surface-variant);
}

.wp-cta-secondary {
  background: transparent;
  color: var(--wp-primary);
  border: 2px solid var(--wp-primary);
  box-shadow: none;
}

.wp-result .wp-cta-secondary {
  margin-top: 18px;
}

.wp-result .wp-cta:not(.wp-cta-secondary) {
  margin-top: 12px;
}

.wp-latest {
  margin-top: 20px;
  font-size: 14px;
  color: var(--wp-on-surface-variant);
}

.wp-latest-type {
  font-weight: 700;
  color: var(--wp-primary);
}

.wp-latest-time {
  display: block;
  margin-top: 6px;
  font-size: 12px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
}

.wp-center {
  text-align: center;
  padding: 48px 16px;
}

.wp-kicker {
  font-size: 11px;
  font-weight: 800;
  letter-spacing: 0.12em;
  text-transform: uppercase;
  color: var(--wp-primary);
  margin-bottom: 6px;
}

.wp-exam-progress {
  margin-bottom: 28px;
}

.wp-progress-line {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.wp-q-num {
  font-size: 1.45rem;
  font-weight: 800;
}

.wp-q-total {
  font-size: 1.05rem;
  color: rgba(63, 73, 68, 0.55);
  font-weight: 600;
}

.wp-bar-wrap {
  margin-top: 12px;
  height: 6px;
  border-radius: 999px;
  background: var(--wp-surface-high);
  overflow: hidden;
}

.wp-bar-fill {
  height: 100%;
  background: var(--wp-primary);
  border-radius: 999px;
  transition: width 0.2s ease;
}

.wp-q-area {
  position: relative;
  margin-bottom: 24px;
  padding-left: 12px;
}

.wp-q-accent {
  position: absolute;
  left: 0;
  top: 0;
  bottom: 0;
  width: 4px;
  border-radius: 4px;
  background: var(--wp-primary);
  opacity: 0.25;
}

.wp-q-title {
  font-size: clamp(1.05rem, 4vw, 1.35rem);
  font-weight: 800;
  line-height: 1.3;
  margin-bottom: 8px;
}

.wp-q-word {
  color: var(--wp-primary);
  font-style: italic;
}

.wp-q-sub {
  font-size: 0.9rem;
  color: var(--wp-on-surface-variant);
}

.wp-listen-display {
  margin: 16px 0 12px;
  font-size: 1.05rem;
  line-height: 1.45;
  color: #1a2e28;
}

.wp-read-aloud {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  border-radius: var(--wp-radius-lg);
  border: 1px solid var(--wp-primary);
  background: rgba(158, 247, 219, 0.2);
  color: var(--wp-primary);
  font-family: var(--font-app);
  font-weight: 800;
  font-size: 14px;
  cursor: pointer;
  margin-bottom: 16px;
}

.wp-link-lexicon {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  margin-top: 10px;
  padding: 8px 14px;
  border: none;
  border-radius: var(--wp-radius-lg);
  background: transparent;
  color: var(--wp-primary);
  font-family: var(--font-app);
  font-weight: 800;
  font-size: 14px;
  cursor: pointer;
  text-decoration: underline;
  text-underline-offset: 3px;
}

.wp-link-lexicon .material-symbols-outlined {
  font-size: 20px;
  text-decoration: none;
}

.wp-listen-lex {
  margin-top: 14px;
  padding: 16px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-mint-soft, #ecfdf5);
  border: 1px solid rgba(6, 78, 59, 0.12);
  text-align: left;
}

.wp-phonetic {
  font-family: var(--font-app), system-ui, sans-serif;
  font-weight: 600;
}

.wp-hint-en {
  font-style: italic;
  color: #2d4a42;
}

.wp-fill-label {
  display: block;
  font-size: 12px;
  font-weight: 800;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--wp-on-surface-variant);
  margin-bottom: 8px;
}

.wp-text-input {
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
  padding: 14px 16px;
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.55);
  font-family: var(--font-app);
  font-size: 16px;
}

.wp-textarea {
  resize: vertical;
  min-height: 88px;
}

.wp-hint-line {
  margin-top: 12px;
}

.wp-trans-zh {
  margin: 12px 0 8px;
  font-size: 1.1rem;
  line-height: 1.5;
  color: #1a2e28;
}

.wp-full-sentence {
  margin-top: 8px;
  font-size: 13px;
  opacity: 0.9;
}

.wp-options {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
}

@media (min-width: 640px) {
  .wp-options {
    grid-template-columns: 1fr 1fr;
  }
}

.wp-opt {
  position: relative;
  text-align: left;
  padding: 22px;
  border-radius: var(--wp-radius-xl);
  border: 1px solid rgba(191, 201, 195, 0.45);
  background: var(--wp-surface);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.04);
  transition: border-color 0.15s, box-shadow 0.15s;
}

.wp-opt.selected {
  border: 2px solid var(--wp-primary);
  background: rgba(158, 247, 219, 0.25);
  box-shadow: 0 4px 16px rgba(6, 78, 59, 0.08);
}

.wp-opt.correct {
  border-color: var(--wp-primary);
}

.wp-opt.wrong {
  border-color: rgba(186, 26, 26, 0.45);
}

.wp-opt-inner {
  display: flex;
  align-items: flex-start;
  gap: 14px;
}

.wp-opt-letter {
  flex-shrink: 0;
  width: 32px;
  height: 32px;
  border-radius: 8px;
  background: var(--wp-surface-high);
  display: flex;
  align-items: center;
  justify-content: center;
  font-family: var(--font-app);
  font-weight: 800;
  color: var(--wp-on-surface-variant);
}

.wp-opt.selected .wp-opt-letter {
  background: var(--wp-primary);
  color: #fff;
}

.wp-opt-text {
  font-size: 0.9rem;
  font-weight: 500;
  line-height: 1.35;
}

.wp-opt.selected .wp-opt-text {
  font-weight: 700;
}

.wp-check {
  position: absolute;
  top: 16px;
  right: 16px;
  color: var(--wp-primary);
  font-size: 24px;
}

.wp-check.filled {
  font-variation-settings: 'FILL' 1;
}

.wp-tip {
  margin-top: 28px;
  padding: 22px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-mint-soft, #ecfdf5);
  border: 1px solid rgba(6, 78, 59, 0.12);
}

.wp-tip-h {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 10px;
  color: var(--wp-primary);
}

.wp-tip-h h4 {
  font-size: 1.05rem;
}

.wp-tip-p {
  font-size: 14px;
  line-height: 1.65;
  color: #324b43;
}

.wp-result-title {
  font-size: 1.5rem;
  margin-bottom: 8px;
}

.wp-score {
  font-size: clamp(2rem, 9vw, 2.5rem);
  font-weight: 900;
  font-family: var(--font-app);
  color: var(--wp-primary);
  margin: 16px 0;
}

.wp-exam-footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: 0;
  z-index: 55;
  background: var(--wp-surface);
  border-top: 1px solid rgba(191, 201, 195, 0.35);
  padding: 16px 20px calc(16px + var(--safe-bottom));
}

.wp-exam-footer-inner {
  max-width: 480px;
  margin: 0 auto;
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
}

.wp-foot-skip {
  padding: 10px 16px;
  font-family: var(--font-app);
  font-weight: 700;
  color: var(--wp-on-surface-variant);
}

.wp-foot-next {
  padding: 12px 28px;
  border-radius: var(--wp-radius-xl);
  background: linear-gradient(90deg, var(--wp-primary), #0a6b52);
  color: #fff;
  font-family: var(--font-app);
  font-weight: 800;
  font-size: 15px;
  box-shadow: 0 6px 20px rgba(6, 78, 59, 0.2);
}

.wp-foot-next:disabled {
  opacity: 0.45;
}
</style>
