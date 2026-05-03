<template>
  <div class="speaking page-shell has-floating-actions">
    <AppTopBar :title="topBarTitle" :nickname="nickname" />
    <div class="wp-toolbar speak-toolbar">
      <button type="button" class="wp-link" @click="switchUser">切换账号</button>
    </div>

    <main class="wp-speak-main">
      <div v-if="loading" class="wp-center wp-muted speak-cn-muted">加载场景句…</div>

      <div
        v-else-if="speakDailyComplete"
        class="wp-center wp-done speak-cn-muted"
      >
        <h2 class="wp-page-title wp-done-title speak-cn">今日听说任务完成</h2>
        <p class="wp-muted speak-cn">已完成今日目标 <strong>{{ speakTarget }}</strong> 句练习</p>
        <div class="wp-done-btns">
          <button type="button" class="wp-btn-primary" @click="goSpeakingSummary">查看句子总结</button>
          <button type="button" class="wp-btn-outline" @click="onContinueSpeaking">继续练习</button>
        </div>
      </div>

      <template v-else>
        <div v-if="apiError" class="speak-api-bar speak-cn">
          <span class="speak-api-text">未连上后端，当前为示例句。请确认服务已启动（如 localhost:8000）后重试。</span>
          <button type="button" class="speak-api-retry" @click="load">重试</button>
        </div>

        <template v-if="sentence">
        <div
          v-if="sentence.daily_meta && sentence.sentence_id > 0"
          class="wp-learn-intro editorial-shadow speak-cn"
        >
          <p class="wp-learn-intro-line">
            <span class="wp-learn-intro-head">
              <span class="wp-learn-intro-kicker">今日任务</span>
              <span v-if="speakTaskAccountLabel" class="wp-learn-intro-account">（{{ speakTaskAccountLabel }}）</span>
            </span>
            共 <strong>{{ sentence.daily_meta.target_total }}</strong> 句：复习
            <strong>{{ sentence.daily_meta.planned_review_slots }}</strong> · 新学
            <strong>{{ sentence.daily_meta.planned_new_slots }}</strong>
          </p>
          <p v-if="sentence.daily_meta.review_loop_mode" class="wp-learn-intro-tag">循环复习模式（随机抽句）</p>
        </div>

        <section v-if="sentence.daily_meta && sentence.sentence_id > 0" class="wp-daily speak-daily">
          <div class="wp-daily-row">
            <div>
              <span class="wp-daily-head">每日目标</span>
              <p class="font-headline wp-daily-num">
                {{ speakDone }} <span class="wp-daily-total">/ {{ speakTarget }}</span>
              </p>
              <p class="wp-daily-progress-detail speak-cn">
                今日进度 · 复习 <strong>{{ sentence.daily_meta.served_review_today }}</strong> · 新学
                <strong>{{ sentence.daily_meta.served_new_today }}</strong>
              </p>
            </div>
            <span v-if="speakTarget > 0" class="wp-daily-pct">已完成 {{ speakPct }}%</span>
          </div>
          <div class="wp-progress-track">
            <div class="wp-progress-fill" :style="{ width: speakPct + '%' }" />
          </div>
        </section>

        <div class="wp-scenario speak-scenario-block">
          <div class="wp-scenario-tags">
            <span class="wp-learn-chip wp-learn-chip--scene speak-cn">{{ scenarioLabel }}</span>
            <span v-if="difficultyLabel != null" class="wp-learn-chip wp-learn-chip--diff speak-cn"
              >难度 {{ difficultyLabel }}</span
            >
            <span v-if="sentence.queue_role === 'review'" class="wp-learn-chip wp-learn-chip--review speak-cn"
              >复习</span
            >
            <span v-else-if="sentence.queue_role === 'new'" class="wp-learn-chip wp-learn-chip--new speak-cn"
              >新学</span
            >
            <span v-else-if="sentence.queue_role === 'loop'" class="wp-learn-chip wp-learn-chip--loop speak-cn"
              >循环</span
            >
          </div>
          <h2 lang="zh-CN" class="font-headline wp-scenario-title speak-cn-title">
            <template v-for="(seg, i) in headlineParts" :key="i">
              <span v-if="seg.type === 'text'">{{ seg.v }}</span>
              <span v-else class="wp-kw">{{ seg.v }}</span>
            </template>
          </h2>
        </div>

        <div class="wp-reveal-card editorial-shadow">
          <div class="speak-memorize-row">
            <div class="speak-memorize-actions">
              <button type="button" class="wp-btn-reveal speak-cn speak-memorize-main" @click="onMemorizeToggle">
                <span class="material-symbols-outlined">{{
                  memorizedForRecord ? (revealed ? 'expand_less' : 'expand_more') : 'psychology'
                }}</span>
                {{ memorizeButtonLabel }}
              </button>
              <button type="button" class="wp-icon-round" aria-label="朗读英文" @click="playEnglish">
                <span class="material-symbols-outlined">volume_up</span>
              </button>
            </div>
            <p class="speak-memorize-hint speak-cn">
              点「我记住了」后将收起英文与中文释义；可再次点击展开查看。录音为可选，也可不录直接点「下一个」。
            </p>
          </div>
          <button
            v-if="sentence.sentence_id > 0"
            type="button"
            class="wp-simple-pill speak-cn"
            :disabled="markSimpleBusy"
            @click="onMarkTooSimple"
          >
            标记为太简单
          </button>

          <div v-show="revealed" class="wp-reveal-body speak-reveal-body">
            <p class="wp-en-line">{{ sentence.english }}</p>
            <p lang="zh-CN" class="wp-zh-line speak-cn-body">{{ sentence.chinese }}</p>
            <div v-if="keywordCards.length" class="wp-kw-grid">
              <div v-for="(k, idx) in keywordCards" :key="idx" class="wp-kw-card">
                <span class="wp-kw-idx speak-cn">词项 {{ String(idx + 1).padStart(2, '0') }}</span>
                <p class="wp-kw-term">{{ k.term }}</p>
                <p v-if="k.desc" lang="zh-CN" class="wp-kw-desc speak-cn-body">{{ k.desc }}</p>
              </div>
            </div>
          </div>
        </div>

        <div v-show="memorizedForRecord" class="wp-compare editorial-shadow">
          <h3 lang="zh-CN" class="wp-compare-h speak-cn">
            <span class="wp-dot" /> 分析与对比
          </h3>
          <div class="wp-compare-rows">
            <div class="wp-compare-row">
              <div class="wp-compare-left">
                <span class="material-symbols-outlined wp-ic-p">record_voice_over</span>
                <span class="wp-compare-label speak-cn">原始录音</span>
              </div>
              <button type="button" class="wp-play" aria-label="播放原句" @click="playEnglish">
                <span class="material-symbols-outlined filled">play_circle</span>
              </button>
            </div>
            <div class="wp-compare-row">
              <div class="wp-compare-left">
                <span class="material-symbols-outlined wp-ic-t">mic</span>
                <span class="wp-compare-label speak-cn">你的录音</span>
                <span v-if="userBlobUrl" class="wp-acc speak-cn">
                  <template v-if="scorePending">评分中…</template>
                  <template v-else>发音相似度 {{ mockAccuracy }}%（估算）</template>
                </span>
                <p v-if="userBlobUrl && !scorePending" class="speak-score-note speak-cn">根据时长、音量与波形特征估算，非语音识别引擎。</p>
              </div>
              <button
                type="button"
                class="wp-play tertiary"
                :disabled="!userBlobUrl || userPlayBusy"
                aria-label="播放我的录音"
                @click="playUser"
              >
                <span class="material-symbols-outlined filled">play_circle</span>
              </button>
            </div>
          </div>
        </div>
        </template>
      </template>
    </main>

    <div v-show="!loading && !speakDailyComplete && memorizedForRecord" class="wp-mic-wrap">
      <div class="wp-mic-glow" :class="{ recording: isRecording }" />
      <button
        type="button"
        class="wp-mic speak-mic-touch"
        :class="{ recording: isRecording }"
        aria-label="长按录音"
        @pointerdown.prevent="onMicDown"
        @pointerup="onMicUp"
        @pointerleave="onMicUp"
        @pointercancel="onMicCancel"
        @contextmenu.prevent
        @selectstart.prevent
        @dragstart.prevent
      >
        <span class="material-symbols-outlined filled big speak-mic-icon" aria-hidden="true">mic</span>
      </button>
      <p class="wp-mic-hint speak-cn">{{ isRecording ? '松开结束' : '长按录音（可选）' }}</p>
    </div>

    <footer
      v-show="!loading && !speakDailyComplete && sentence && sentence.sentence_id > 0"
      class="speak-next-footer"
    >
      <button
        type="button"
        class="speak-next-btn"
        :disabled="!memorizedForRecord || nextBusy"
        @click="onNextSentence"
      >
        {{ nextBusy ? '提交中…' : '下一个' }}
      </button>
    </footer>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { useStudyStore } from '../store/study'
import { getSentence, markSpeakingSentenceSimple, recordSentencePractice } from '../api/speaking'
import { getRecorderMimeType, scoreRecording } from '../utils/speakingRecordScore'
import { APP_NAME } from '../constants/branding'
import { useMinWidthMedia } from '../composables/useMinWidthMedia'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const userStore = useUserStore()
const studyStore = useStudyStore()
const router = useRouter()
const nickname = computed(() => userStore.nickname || '同学')
const isDesktopLayout = useMinWidthMedia(960)
const topBarTitle = computed(() => (isDesktopLayout.value ? '听说' : APP_NAME))

function switchUser() {
  studyStore.resetSession()
  userStore.logout()
  router.replace('/login')
}

/** 听说今日任务/进度绑定的后端账号（与 X-Nickname 一致） */
const speakTaskAccountLabel = computed(() => {
  const fu = (sentence.value?.for_user || '').trim()
  if (fu) return fu
  return (userStore.nickname || '').trim()
})

const sentence = ref(null)
const loading = ref(true)
/** 是否展开英文/中文释义区块 */
const revealed = ref(false)
/** 已点「我记住了，去录音」后才可录音与点「下一个」 */
const memorizedForRecord = ref(false)
const nextBusy = ref(false)
/** 为 true 表示最近一次拉取失败，句子为本地示例 */
const apiError = ref(false)

const scenarioLabel = computed(() => sentence.value?.scene || '场景练习')

const difficultyLabel = computed(() => {
  const d = sentence.value?.difficulty
  if (d == null || d === '') return null
  const n = Number(d)
  return Number.isFinite(n) ? n : null
})

const markSimpleBusy = ref(false)
/** 今日目标已达成后，用户点「继续练习」则仍显示练习页 */
const speakContinueAfterDone = ref(false)

const speakTarget = computed(() => {
  const t = sentence.value?.daily_meta?.target_total
  return typeof t === 'number' && t > 0 ? t : 0
})

const speakDone = computed(() => {
  const m = sentence.value?.daily_meta
  if (!m) return 0
  return (m.served_review_today || 0) + (m.served_new_today || 0)
})

const speakPct = computed(() => {
  const t = speakTarget.value
  if (!t) return 0
  return Math.min(100, Math.round((speakDone.value / t) * 100))
})

const memorizeButtonLabel = computed(() => {
  if (!memorizedForRecord.value) return '我记住了，去录音'
  return revealed.value ? '收起释义' : '展开查看释义'
})

function onMemorizeToggle() {
  if (!memorizedForRecord.value) {
    memorizedForRecord.value = true
    revealed.value = false
  } else {
    revealed.value = !revealed.value
  }
}

async function onNextSentence() {
  const id = sentence.value?.sentence_id
  const role = sentence.value?.queue_role
  if (!id || !memorizedForRecord.value || nextBusy.value) return
  nextBusy.value = true
  try {
    await recordSentencePractice(id, role)
    await load()
  } catch (e) {
    alert(e?.message || '提交失败，请重试')
  } finally {
    nextBusy.value = false
  }
}

const speakDailyComplete = computed(() => {
  if (speakContinueAfterDone.value) return false
  const s = sentence.value
  if (!s || !s.daily_meta || s.sentence_id <= 0 || apiError.value) return false
  const t = speakTarget.value
  if (t <= 0) return false
  return speakDone.value >= t
})

function goSpeakingSummary() {
  router.push('/speaking/summary')
}

function onContinueSpeaking() {
  speakContinueAfterDone.value = true
  load()
}

function segmentHeadline(text) {
  if (!text) return []
  const re = /([A-Za-z][A-Za-z0-9]{1,})/g
  const parts = []
  let last = 0
  let m
  while ((m = re.exec(text)) !== null) {
    if (m.index > last) parts.push({ type: 'text', v: text.slice(last, m.index) })
    parts.push({ type: 'kw', v: m[1] })
    last = m.index + m[1].length
  }
  if (last < text.length) parts.push({ type: 'text', v: text.slice(last) })
  return parts.length ? parts : [{ type: 'text', v: text }]
}

const headlineParts = computed(() => segmentHeadline(sentence.value?.chinese || ''))

function parseKeywordHint(hint) {
  if (!hint) return []
  const chunks = hint.split(/[,;\n]/).map((x) => x.trim()).filter(Boolean)
  return chunks.map((part) => {
    const iEq = part.indexOf('=')
    if (iEq !== -1) {
      return { term: part.slice(0, iEq).trim(), desc: part.slice(iEq + 1).trim() }
    }
    // 常见 AI 文案：英文术语 + 全角/半角冒号 + 中文释义（无 = 时勿按空格截断英文）
    const colon = part.match(/^(.+?)\s*[：:]\s*(.+)$/s)
    if (colon) {
      return { term: colon[1].trim(), desc: colon[2].trim() }
    }
    return { term: part, desc: '' }
  })
}

const keywordCards = computed(() => parseKeywordHint(sentence.value?.keyword_hint))

let mediaRecorder = null
const chunks = ref([])
const userBlobUrl = ref(null)
const isRecording = ref(false)
let recordTimer = null
let holdStart = 0
/** 同一次触摸 touch+pointer 只响应一轮，避免重复开录 */
let micPointerActive = false

/** 启发式「发音相似度」得分，见 utils/speakingRecordScore */
const mockAccuracy = ref(0)
const scorePending = ref(false)
const userPlayBusy = ref(false)

const fallbackSentence = {
  sentence_id: 0,
  english: 'What is the MOQ for this SKU?',
  chinese: '此 SKU 的 MOQ 是多少？',
  keyword_hint: 'MOQ = Minimum Order Quantity (最小起订量), SKU = Stock Keeping Unit (库存量单位)',
  scene: '供应链管理',
  difficulty: 2,
  review_mode: false,
  sentences_total: 0,
  sentences_practiced_distinct: 0,
  sentences_mastered_distinct: 0,
  queue_role: 'new',
  daily_meta: null,
  for_user: ''
}

async function load() {
  stopRecord()
  cleanupBlob()
  loading.value = true
  apiError.value = false
  const me = (userStore.nickname || '').trim()
  try {
    let data = null
    for (let attempt = 0; attempt < 2; attempt++) {
      data = await getSentence()
      const fu = (data?.for_user || '').trim()
      if (fu && me && fu !== me) {
        continue
      }
      break
    }
    const fu = (data?.for_user || '').trim()
    if (fu && me && fu !== me) {
      throw new Error('返回数据与当前登录昵称不一致')
    }
    sentence.value = { ...data }
    memorizedForRecord.value = false
    // 每次进入本句：默认展开英文/中文释义（复习/新学/循环一致；点「我记住了」后会收起）
    revealed.value = data.sentence_id > 0
    const m = data?.daily_meta
    if (m && typeof m.target_total === 'number' && m.target_total > 0) {
      const done = (m.served_review_today || 0) + (m.served_new_today || 0)
      if (done < m.target_total) speakContinueAfterDone.value = false
    }
    /* 今日进度仅在点「下一个」或「太简单」时由后端 /practice、/mark-simple 计入，进入本页不再预扣次数 */
  } catch {
    apiError.value = true
    sentence.value = { ...fallbackSentence }
    memorizedForRecord.value = false
    revealed.value = false
  } finally {
    loading.value = false
  }
}

watch(
  () => userStore.nickname,
  (n, prev) => {
    if (prev !== undefined && n && prev && n !== prev) {
      sentence.value = null
      load()
    }
  }
)

async function onMarkTooSimple() {
  const id = sentence.value?.sentence_id
  if (!id) return
  markSimpleBusy.value = true
  try {
    await markSpeakingSentenceSimple(id, sentence.value?.queue_role)
    await load()
  } catch (e) {
    alert(e.message || '操作失败')
  } finally {
    markSimpleBusy.value = false
  }
}

function playEnglish() {
  const t = sentence.value?.english
  if (!t || !('speechSynthesis' in window)) return
  const u = new SpeechSynthesisUtterance(t)
  u.lang = 'en-US'
  window.speechSynthesis.cancel()
  window.speechSynthesis.speak(u)
}

let userAudio = null
async function playUser() {
  const url = userBlobUrl.value
  if (!url || userPlayBusy.value) return
  userPlayBusy.value = true
  try {
    if (userAudio) {
      userAudio.pause()
      userAudio.src = ''
      userAudio = null
    }
    const audio = new Audio()
    audio.preload = 'auto'
    audio.playsInline = true
    audio.setAttribute('playsinline', 'true')
    audio.setAttribute('webkit-playsinline', 'true')
    audio.src = url
    userAudio = audio
    audio.onended = () => {
      userPlayBusy.value = false
    }
    audio.onerror = () => {
      userPlayBusy.value = false
    }
    await audio.play()
  } catch {
    userPlayBusy.value = false
    alert('无法播放本机录音：请确认系统已允许媒体播放，或尝试使用 Chrome / 升级系统。')
  }
}

function cleanupBlob() {
  if (userBlobUrl.value) {
    URL.revokeObjectURL(userBlobUrl.value)
    userBlobUrl.value = null
  }
  scorePending.value = false
  mockAccuracy.value = 0
}

async function startRecord() {
  if (!navigator.mediaDevices?.getUserMedia) return
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
    chunks.value = []
    const mimeOpt = getRecorderMimeType()
    mediaRecorder = mimeOpt
      ? new MediaRecorder(stream, { mimeType: mimeOpt })
      : new MediaRecorder(stream)
    mediaRecorder.ondataavailable = (e) => {
      if (e.data.size) chunks.value.push(e.data)
    }
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((tr) => tr.stop())
      cleanupBlob()
      const blobType = mediaRecorder?.mimeType || mimeOpt || 'audio/webm'
      const blob = new Blob(chunks.value, { type: blobType })
      if (blob.size > 0) {
        userBlobUrl.value = URL.createObjectURL(blob)
        scorePending.value = true
        try {
          mockAccuracy.value = await scoreRecording(blob, sentence.value?.english || '')
        } finally {
          scorePending.value = false
        }
      }
      mediaRecorder = null
    }
    mediaRecorder.start()
    isRecording.value = true
  } catch {
    /* 无麦克风权限时忽略 */
  }
}

function stopRecord() {
  if (mediaRecorder && mediaRecorder.state !== 'inactive') {
    mediaRecorder.stop()
  }
  isRecording.value = false
}

function onMicDown(e) {
  if (e?.pointerType === 'mouse' && e.buttons !== 1) return
  if (micPointerActive) return
  micPointerActive = true
  holdStart = Date.now()
  recordTimer = window.setTimeout(() => {
    recordTimer = null
    startRecord()
  }, 280)
}

function onMicUp() {
  micPointerActive = false
  if (recordTimer) {
    clearTimeout(recordTimer)
    recordTimer = null
    return
  }
  if (isRecording.value) stopRecord()
}

function onMicCancel() {
  micPointerActive = false
  if (recordTimer) {
    clearTimeout(recordTimer)
    recordTimer = null
  }
  if (isRecording.value) stopRecord()
}

onMounted(load)
onUnmounted(() => {
  if (recordTimer) clearTimeout(recordTimer)
  stopRecord()
  if (userAudio) {
    userAudio.pause()
    userAudio.src = ''
    userAudio = null
  }
  cleanupBlob()
})
</script>

<style scoped>
.speak-toolbar {
  margin-bottom: 0;
}

.speak-daily {
  margin-top: 4px;
}

.wp-speak-main {
  padding-top: 8px;
  /* 底栏「下一个」+ Tab + 麦克风（麦克风整体上移避免与「下一个」重叠） */
  padding-bottom: calc(240px + var(--safe-bottom));
}

.wp-center {
  text-align: center;
  padding: 40px;
}

.speak-scenario-block {
  margin-top: 4px;
  margin-bottom: 8px;
  padding: 18px 0 22px;
}

.wp-scenario-tags {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  margin-bottom: 18px;
}

.wp-scenario-tags .wp-learn-chip.speak-cn {
  font-size: 10px;
  padding: 5px 10px;
  margin-bottom: 0;
}

.wp-scenario-title {
  font-weight: 800;
  line-height: 1.58;
  letter-spacing: 0.01em;
}

/* 中文场景标题：行距与段落感加强，英文关键词仍内联高亮 */
.wp-scenario-title.speak-cn-title {
  font-size: clamp(0.95rem, 3.75vw, 1.22rem);
  margin: 0;
  padding: 4px 2px 8px;
}

.wp-scenario-title.speak-cn-title .wp-kw {
  margin: 0 0.12em;
  padding-bottom: 2px;
}

.wp-kw {
  color: var(--wp-primary);
  text-decoration: underline;
  text-decoration-color: var(--wp-secondary-container);
  text-decoration-thickness: 4px;
  text-underline-offset: 4px;
}

.speak-reveal-body {
  min-width: 0;
}

.wp-reveal-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 28px 22px;
  border-left: 4px solid var(--wp-primary);
  margin-bottom: 22px;
  min-width: 0;
}

.wp-reveal-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-start;
  align-items: center;
  margin-bottom: 12px;
  gap: 10px;
}

.wp-reveal-card .wp-simple-pill {
  margin-bottom: 16px;
}

.wp-btn-reveal {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  border-radius: var(--wp-radius-lg);
  background: linear-gradient(90deg, var(--wp-primary), #0a6b52);
  color: #fff;
  font-family: var(--font-app);
  font-weight: 700;
  box-shadow: 0 8px 24px rgba(6, 78, 59, 0.2);
}

.wp-btn-reveal.speak-cn {
  font-size: 11px;
  padding: 8px 12px;
}

.wp-icon-round {
  width: 48px;
  height: 48px;
  border-radius: 999px;
  background: var(--wp-surface-high);
  color: var(--wp-primary);
  display: flex;
  align-items: center;
  justify-content: center;
}

.wp-en-line {
  font-size: 1rem;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  line-height: 1.45;
  margin-bottom: 10px;
}

.wp-zh-line {
  color: var(--wp-on-surface);
  line-height: 1.55;
  padding-bottom: 16px;
  margin-bottom: 16px;
  border-bottom: 1px solid rgba(191, 201, 195, 0.35);
}

.wp-zh-line.speak-cn-body {
  font-size: 0.78rem;
}

.wp-kw-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 12px;
  min-width: 0;
}

@media (min-width: 640px) {
  .wp-kw-grid {
    grid-template-columns: 1fr 1fr;
  }
}

.wp-kw-card {
  padding: 14px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  min-width: 0;
}

.wp-kw-idx {
  font-weight: 800;
  letter-spacing: 0.1em;
  color: var(--wp-tertiary);
  display: block;
  margin-bottom: 4px;
}

.wp-kw-idx.speak-cn {
  font-size: 9px;
  color: var(--wp-tertiary);
}

.wp-kw-term {
  font-family: var(--font-app);
  font-weight: 800;
  font-size: 1.05rem;
  margin: 0;
  white-space: normal;
  overflow-wrap: anywhere;
  word-break: break-word;
  line-height: 1.4;
  max-width: 100%;
}

.wp-kw-desc {
  color: var(--wp-on-surface-variant);
  margin-top: 4px;
}

.wp-kw-desc.speak-cn-body {
  font-size: 11px;
  line-height: 1.5;
}

.wp-compare {
  background: rgba(231, 233, 229, 0.45);
  backdrop-filter: blur(8px);
  border-radius: var(--wp-radius-xl);
  padding: 22px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.wp-compare-h {
  display: flex;
  align-items: center;
  gap: 8px;
  font-weight: 800;
  letter-spacing: 0.08em;
  color: var(--wp-on-surface-variant);
  margin-bottom: 12px;
}

.wp-compare-h.speak-cn {
  font-size: 10px;
}

.wp-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: var(--wp-primary);
}

.wp-compare-rows {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.wp-compare-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-lg);
}

.wp-compare-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 10px;
  row-gap: 6px;
}

.wp-ic-p {
  color: var(--wp-primary);
  font-size: 22px;
}

.wp-ic-t {
  color: var(--wp-tertiary);
  font-size: 22px;
}

.wp-compare-label {
  font-weight: 600;
}

.wp-compare-label.speak-cn {
  font-size: 12px;
}

.wp-acc {
  font-weight: 700;
  padding: 4px 11px;
  border-radius: 999px;
  background: rgba(79, 126, 140, 0.12);
  color: var(--wp-tertiary);
  line-height: 1.35;
  letter-spacing: 0.02em;
}

.wp-acc.speak-cn {
  font-size: 12px;
}

.speak-score-note {
  flex-basis: 100%;
  margin: 2px 0 0;
  padding-left: calc(22px + 10px);
  font-size: 11px;
  line-height: 1.45;
  color: var(--wp-muted, #6b7280);
  max-width: none;
}

.speak-score-note.speak-cn {
  font-size: 10px;
}

.wp-play {
  color: var(--wp-primary);
  padding: 8px;
  border-radius: 999px;
}

.wp-play.tertiary {
  color: var(--wp-tertiary);
}

.wp-play:disabled {
  opacity: 0.35;
}

.material-symbols-outlined.filled {
  font-variation-settings: 'FILL' 1, 'wght' 400, 'GRAD' 0, 'opsz' 24;
  font-size: 28px;
}

.material-symbols-outlined.big {
  font-size: 32px;
}

.speak-memorize-row {
  margin-bottom: 12px;
}

.speak-memorize-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.speak-memorize-main {
  flex: 1 1 200px;
  min-width: 0;
  justify-content: center;
}

.speak-memorize-hint {
  margin: 10px 0 0;
  font-size: 11px;
  line-height: 1.45;
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.speak-next-footer {
  position: fixed;
  left: 0;
  right: 0;
  bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + var(--wp-above-bottom-nav-gap));
  z-index: 42;
  padding: 10px 16px calc(10px + env(safe-area-inset-bottom, 0px));
  background: var(--wp-surface);
  border-top: 1px solid rgba(191, 201, 195, 0.35);
  box-shadow: 0 -6px 24px rgba(15, 23, 42, 0.06);
}

.speak-next-btn {
  width: 100%;
  padding: 14px 20px;
  border-radius: var(--wp-radius-xl);
  background: linear-gradient(90deg, var(--wp-primary), #0a6b52);
  color: #fff;
  font-family: var(--font-app);
  font-size: 16px;
  font-weight: 800;
  box-shadow: 0 4px 16px rgba(6, 78, 59, 0.2);
}

.speak-next-btn:disabled {
  opacity: 0.42;
  cursor: not-allowed;
}

@media (max-width: 959px) {
  .speak-next-footer {
    background: transparent;
    border-top: none;
    box-shadow: none;
  }

  .speak-next-btn {
    background: transparent;
    color: var(--wp-primary);
    border: 2px solid var(--wp-primary);
    box-shadow: none;
  }

  .speak-next-btn:disabled {
    border-color: var(--wp-outline-variant);
    color: var(--wp-outline);
    background: transparent;
  }
}

/* PC：底栏仅占据主内容区 + 与移动端一致的描边「下一个」（无底栏实色条） */
@media (min-width: 960px) {
  .speak-next-footer {
    left: 240px;
    right: 0;
    bottom: 28px;
    display: flex;
    justify-content: center;
    padding: 10px 32px;
    box-sizing: border-box;
    background: transparent;
    border-top: none;
    box-shadow: none;
  }

  .speak-next-btn {
    width: 100%;
    max-width: min(720px, calc(100vw - 240px - 64px));
    background: transparent;
    color: var(--wp-primary);
    border: 2px solid var(--wp-primary);
    box-shadow: none;
  }

  .speak-next-btn:disabled {
    border-color: var(--wp-outline-variant);
    color: var(--wp-outline);
    background: transparent;
  }
}

.wp-mic-wrap {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  /* 约为「下一个」条高度 + 间距，避免滚动/固定时与底栏重合 */
  bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + 104px + var(--wp-above-bottom-nav-gap));
  z-index: 45;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 8px;
  pointer-events: none;
}

@media (min-width: 960px) {
  .wp-mic-wrap {
    left: calc(240px + (100vw - 240px) / 2);
    /* 下一个条约 56px + padding + 与麦克区间距 */
    bottom: calc(28px + 88px + 32px);
  }
}

.wp-mic-wrap .wp-mic {
  pointer-events: auto;
  /* 移动端：禁止长按出现系统选中文本/放大镜/菜单 */
  -webkit-user-select: none;
  user-select: none;
  -webkit-touch-callout: none;
  touch-action: none;
  -webkit-tap-highlight-color: transparent;
}

.speak-mic-icon {
  pointer-events: none;
  user-select: none;
  -webkit-user-select: none;
}

.wp-mic-glow {
  position: absolute;
  width: 120px;
  height: 120px;
  border-radius: 50%;
  background: rgba(6, 78, 59, 0.1);
  filter: blur(16px);
  transition: background 0.3s;
}

.wp-mic-glow.recording {
  background: rgba(6, 78, 59, 0.22);
  animation: pulse 1.2s ease-in-out infinite;
}

@keyframes pulse {
  50% {
    transform: scale(1.08);
  }
}

.wp-mic {
  position: relative;
  width: 68px;
  height: 68px;
  border-radius: 50%;
  background: linear-gradient(180deg, var(--wp-primary), #0a6b52);
  color: #fff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 12px 40px rgba(6, 78, 59, 0.35);
  transition: transform 0.15s;
}

.wp-mic.recording {
  transform: scale(1.05);
}

.wp-mic:active {
  transform: scale(0.92);
}

.wp-mic-hint {
  font-weight: 700;
  color: var(--wp-primary);
  pointer-events: none;
}

.wp-mic-hint.speak-cn {
  font-size: 11px;
}

.speak-cn-muted {
  font-size: 13px;
}

.wp-learn-intro.speak-cn {
  font-size: 12px;
}

/* 后端未连通提示 */
.speak-api-bar {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  margin-bottom: 14px;
  border-radius: var(--wp-radius-lg);
  background: rgba(186, 26, 26, 0.07);
  border: 1px solid rgba(186, 26, 26, 0.22);
}

.speak-api-text {
  flex: 1;
  font-size: 11px;
  line-height: 1.45;
  color: #7f1d1d;
}

.speak-api-retry {
  flex-shrink: 0;
  padding: 5px 12px;
  border-radius: 8px;
  background: var(--wp-primary);
  color: #fff;
  font-size: 11px;
  font-weight: 700;
}

.speak-api-retry:active {
  opacity: 0.9;
}

@media (max-width: 480px) {
  .speak-scenario-block {
    padding: 16px 0 20px;
  }

  .wp-scenario-title.speak-cn-title {
    font-size: clamp(0.9rem, 3.6vw, 1.1rem);
    line-height: 1.6;
  }

  .wp-zh-line.speak-cn-body {
    font-size: 0.74rem;
  }

  .wp-kw-desc.speak-cn-body {
    font-size: 10px;
  }
}

.wp-done-title {
  margin-bottom: 8px;
}

.wp-done-btns {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  justify-content: center;
  margin-top: 20px;
}

.wp-btn-primary {
  padding: 12px 22px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-primary);
  color: var(--wp-on-primary);
  font-family: var(--font-app);
  font-size: var(--text-body);
  font-weight: 700;
  box-shadow: 0 4px 20px -2px rgba(0, 53, 39, 0.12);
}

.wp-btn-outline {
  padding: 12px 22px;
  border-radius: var(--wp-radius-xl);
  border: 2px solid var(--wp-primary);
  color: var(--wp-primary);
  background: transparent;
  font-family: var(--font-app);
  font-size: var(--text-body);
  font-weight: 700;
}
</style>
