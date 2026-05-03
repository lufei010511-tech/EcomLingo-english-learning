<template>
  <div class="study page-shell has-floating-actions">
    <AppTopBar :title="topBarTitle" :nickname="nickname" />

    <div v-if="error" class="wp-toast-err">
      {{ error }}
      <button type="button" class="wp-retry" @click="restart">重试</button>
    </div>

    <div v-if="queueMeta && queue.length" class="wp-learn-intro editorial-shadow">
      <p class="wp-learn-intro-line">
        <span class="wp-learn-intro-head">
          <span class="wp-learn-intro-kicker">今日任务</span>
          <span v-if="taskAccountLabel" class="wp-learn-intro-account">（{{ taskAccountLabel }}）</span>
        </span>
        共 <strong>{{ queueMeta.target_total }}</strong> 词：复习
        <strong>{{ queueMeta.actual_review_in_queue }}</strong> · 新学
        <strong>{{ queueMeta.actual_new_in_queue }}</strong>
      </p>
      <p
        v-if="queueMeta.review_loop_mode"
        class="wp-learn-intro-tag"
        title="在已学词中按掌握度优先补足今日队列，或您已学完词库今日仅循环复习时出现"
      >
        循环复习模式（薄弱词优先）
      </p>
      <p
        v-if="queueMeta.due_review_backlog > queueMeta.actual_review_in_queue"
        class="wp-learn-intro-backlog"
      >
        您有 {{ queueMeta.due_review_backlog }} 个单词待复习，今日已优先安排最薄弱的一批；可适当增加每日学习量。
      </p>
      <p v-if="queueMeta.hint" class="wp-learn-intro-hint">{{ queueMeta.hint }}</p>
    </div>

    <div v-if="loading && !queue.length && !error" class="wp-center">
      <div class="wp-spinner" />
      <p class="wp-muted">正在加载今日词库…</p>
    </div>

    <div v-else-if="!current && queue.length > 0" class="wp-center wp-done">
      <h2 class="wp-page-title wp-done-title">今日学习完成</h2>
      <p class="wp-muted">共学习 {{ progress.learned }} 个单词，用时 {{ progress.minutes }} 分钟</p>
      <div class="wp-done-btns">
        <button type="button" class="wp-btn-primary" @click="goSummary">查看总结</button>
        <button type="button" class="wp-btn-outline" @click="restart">再学一轮</button>
      </div>
    </div>

    <template v-else-if="current">
      <section class="wp-daily">
        <div class="wp-daily-row">
          <div>
            <span class="wp-daily-head">每日目标</span>
            <p class="font-headline wp-daily-num">
              {{ progress.learned }} <span class="wp-daily-total">/ {{ total || '—' }}</span>
            </p>
            <p class="wp-daily-progress-detail">
              今日进度 · 复习 <strong>{{ progressReview }}</strong> · 新学 <strong>{{ progressNew }}</strong>
            </p>
          </div>
          <span v-if="total" class="wp-daily-pct">已完成 {{ dailyPct }}%</span>
        </div>
        <div class="wp-progress-track">
          <div class="wp-progress-fill" :style="{ width: dailyPct + '%' }" />
        </div>
      </section>

      <div class="study-scroll">
        <div class="wp-word-card editorial-shadow">
          <div class="wp-word-deco" />
          <div class="wp-word-inner">
            <span v-if="current.category" class="wp-learn-chip wp-learn-chip--scene">{{ current.category }}</span>
            <span v-if="current.queue_role === 'review'" class="wp-learn-chip wp-learn-chip--review">复习</span>
            <span v-else-if="current.queue_role === 'new'" class="wp-learn-chip wp-learn-chip--new">新学</span>
            <h2 class="font-headline wp-word-title">{{ current.word }}</h2>
            <p v-if="current.phonetic" class="wp-ipa">{{ current.phonetic }}</p>
            <p v-if="meaningShort" class="wp-word-sub">({{ meaningShort }})</p>
            <button type="button" class="wp-speak" aria-label="发音" @click="speak">
              <span class="material-symbols-outlined" style="font-variation-settings: 'FILL' 1">volume_up</span>
              <span>发音</span>
            </button>
            <button
              type="button"
              class="wp-simple-pill"
              :disabled="loading || answered"
              @click="onTooSimple"
            >
              标记为太简单
            </button>
          </div>
        </div>

        <Transition name="fade">
          <section v-if="vagueMode" class="wp-vague">
            <p class="wp-vague-title">根据例句回想释义</p>
            <p class="wp-vague-sent">{{ current.example || current.word }}</p>
            <div class="wp-vague-actions">
              <button type="button" class="wp-mini unknown" @click="answerVague('forgot')" :disabled="loading">没想起来</button>
              <button type="button" class="wp-mini known" @click="answerVague('remembered')" :disabled="loading">想起来了</button>
            </div>
          </section>
        </Transition>

        <p v-show="!vagueMode" class="wp-notebook-hint wp-muted sm">
          点「我不认识」将自动把本词加入生词本，便于稍后复习。
        </p>

        <div v-show="!vagueMode" class="wp-hints">
          <div class="wp-hint-card">
            <h4 class="font-headline wp-hint-h">定义</h4>
            <p class="wp-hint-body wp-hint-cn">{{ current.meaning }}</p>
          </div>
          <div class="wp-hint-card wp-hint-sec">
            <h4 class="font-headline wp-hint-h2">例句</h4>
            <p v-if="current.example" class="wp-hint-body wp-hint-en">{{ current.example }}</p>
            <p v-if="current.example_zh" class="wp-hint-zh">{{ current.example_zh }}</p>
            <p v-if="!current.example && !current.example_zh" class="wp-muted">暂无例句</p>
          </div>
        </div>

        <p v-if="answered" class="wp-recorded">已记录 · 点击下方继续</p>
      </div>

      <!-- 底部三键 / 下一题 -->
      <div class="wp-study-footer">
        <template v-if="!answered && !vagueMode">
          <div class="wp-triple">
            <button type="button" class="wp-tile err" :disabled="loading" @click="answer('unknown')">
              <span class="material-symbols-outlined">sentiment_very_dissatisfied</span>
              <span>我不认识</span>
            </button>
            <button type="button" class="wp-tile neu" :disabled="loading" @click="vagueMode = true">
              <span class="material-symbols-outlined">sentiment_neutral</span>
              <span>模糊回忆</span>
            </button>
            <button type="button" class="wp-tile ok" :disabled="loading" @click="answer('known')">
              <span class="material-symbols-outlined" style="font-variation-settings: 'FILL' 1">check_circle</span>
              <span>我认识</span>
            </button>
          </div>
        </template>
        <template v-else-if="answered">
          <button type="button" class="wp-btn-primary wp-next-full" @click="goNext" :disabled="loading">
            下一个单词
          </button>
        </template>
        <template v-else>
          <button type="button" class="wp-btn-ghost" @click="vagueMode = false">返回全览</button>
        </template>
      </div>
    </template>

    <AppBottomNav />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useStudyStore } from '../store/study'
import { useUserStore } from '../store/user'
import { addToNotebook } from '../api/notebook'
import { APP_NAME } from '../constants/branding'
import { useMinWidthMedia } from '../composables/useMinWidthMedia'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'

const store = useStudyStore()
const userStore = useUserStore()
const router = useRouter()

const nickname = computed(() => userStore.nickname || '同学')
const isDesktopLayout = useMinWidthMedia(960)
const topBarTitle = computed(() => (isDesktopLayout.value ? '词汇' : APP_NAME))

const loading = computed(() => store.loading)
const error = ref(null)
watch(() => store.error, (v) => {
  error.value = v
})

const queue = computed(() => store.queue)
const queueMeta = computed(() => store.queueMeta)
const current = computed(() => store.current)
const total = computed(() => store.total)
const progress = computed(() => store.progress)
/** 今日进度：本轮已完成的「复习 / 新学」条数（与底部答题进度一致） */
const progressNew = computed(() => store.learnedNew)
const progressReview = computed(() => Math.max(0, store.learned - store.learnedNew))
const answered = computed(() => store.answered)
const vagueMode = ref(false)

/** 与队列数据绑定的账号（后端 for_user，与当前登录昵称一致） */
const taskAccountLabel = computed(() => {
  const u = (store.queueForUser || userStore.nickname || '').trim()
  return u || ''
})

const dailyPct = computed(() => {
  const t = total.value
  if (!t) return 0
  return Math.min(100, Math.round((progress.value.learned / t) * 100))
})

const meaningShort = computed(() => {
  const m = current.value?.meaning
  if (!m) return ''
  const s = m.trim()
  if (s.length <= 36) return s
  return s.slice(0, 34) + '…'
})

function speak() {
  store.speak()
}

async function answer(result) {
  const ok = await store.answer(result)
  if (result === 'unknown' && ok) {
    const wid = store.current?.word_id
    if (wid) {
      try {
        await addToNotebook(wid)
      } catch {
        /* 生词本接口失败不阻断学习流程 */
      }
    }
  }
}

async function answerVague(result) {
  await store.answer(result)
  vagueMode.value = false
}

function goNext() {
  vagueMode.value = false
  store.next()
  if (store.current) store.speak()
}

function goSummary() {
  router.push('/summary')
}

async function restart() {
  await store.fetchQueue()
  if (store.current) store.speak()
}

async function onTooSimple() {
  await store.markSimple()
  if (store.current) store.speak()
}

const congratsKey = `wp_study_all_learned_${new Date().toDateString()}`
watch(
  queueMeta,
  (m) => {
    if (!m?.all_words_in_library_learned) return
    try {
      if (sessionStorage.getItem(congratsKey)) return
      sessionStorage.setItem(congratsKey, '1')
      alert(
        m.hint ||
          '恭喜！您已完成当前词库所有单词的学习，系统将为您循环复习已学内容。欢迎联系管理员扩充词库。'
      )
    } catch {
      /* ignore */
    }
  },
  { immediate: true }
)

function vocabMountAutoplayKey() {
  const n = (userStore.nickname || '').trim() || 'guest'
  return `wp_vocab_mount_autoplay_${n}`
}

watch(
  () => userStore.nickname,
  async (n, prev) => {
    if (prev !== undefined && n && prev && String(n).trim() !== String(prev).trim()) {
      store.resetSession()
      await store.fetchQueue()
    }
  }
)

onMounted(async () => {
  const me = (userStore.nickname || '').trim()
  if (
    store.queue.length > 0 &&
    store.queueForUser &&
    me &&
    store.queueForUser !== me
  ) {
    store.resetSession()
  }
  if (store.queue.length === 0) await store.fetchQueue()
  // 同一会话内首次进入词汇页自动发音；再次进入本页需手动点「发音」
  if (store.current) {
    try {
      if (sessionStorage.getItem(vocabMountAutoplayKey()) !== '1') {
        store.speak()
        sessionStorage.setItem(vocabMountAutoplayKey(), '1')
      }
    } catch {
      store.speak()
    }
  }
})
</script>

<style scoped>
.study {
  padding-top: 0;
}

.wp-toast-err {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-error-soft);
  color: #7f1d1d;
  font-size: 14px;
  margin-bottom: 12px;
}

.wp-retry {
  flex-shrink: 0;
  padding: 6px 12px;
  background: var(--wp-error);
  color: #fff;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 600;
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

.study-scroll {
  padding-bottom: 12px;
}

.wp-word-card {
  position: relative;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 24px 18px;
  border: 1px solid rgba(191, 201, 195, 0.35);
  overflow: hidden;
  margin-bottom: 24px;
}

.wp-word-deco {
  position: absolute;
  inset: 0;
  pointer-events: none;
  background:
    radial-gradient(circle at 100% 0%, rgba(6, 78, 59, 0.06), transparent 45%),
    radial-gradient(circle at 0% 100%, rgba(79, 126, 140, 0.06), transparent 45%);
}

.wp-word-inner {
  position: relative;
  z-index: 1;
  text-align: center;
}

.wp-word-inner .wp-learn-chip {
  margin-bottom: 20px;
}

.wp-word-title {
  font-family: var(--font-app);
  font-size: var(--text-display);
  font-weight: 800;
  letter-spacing: -0.03em;
  line-height: 1.05;
  margin-bottom: 8px;
}

.wp-ipa {
  font-size: 0.8rem;
  color: var(--wp-primary);
  font-style: italic;
  font-weight: 600;
  margin-bottom: 6px;
}

.wp-word-sub {
  font-size: 0.95rem;
  color: var(--wp-on-surface-variant);
  font-weight: 500;
  margin-bottom: 20px;
}

.wp-speak {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 10px 20px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  color: var(--wp-primary);
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  margin-bottom: 12px;
  transition: background 0.15s;
}

.wp-speak:active {
  background: var(--wp-surface-high);
}

.wp-notebook-hint {
  margin: 0 4px 14px;
  font-size: 12px;
  line-height: 1.45;
  text-align: center;
}

.wp-hints {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

@media (min-width: 640px) {
  .wp-hints {
    flex-direction: row;
  }
  .wp-hint-card {
    flex: 1;
  }
}

.wp-hint-card {
  padding: 20px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  border-left: 4px solid rgba(6, 78, 59, 0.25);
}

.wp-hint-sec {
  border-left-color: rgba(78, 99, 92, 0.35);
}

.wp-hint-h,
.wp-hint-h2 {
  font-size: 12px;
  font-weight: 800;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  margin-bottom: 8px;
}

.wp-hint-h {
  color: var(--wp-primary);
}

.wp-hint-h2 {
  color: #4d635c;
}

.wp-hint-body {
  line-height: 1.55;
  color: var(--wp-on-surface-variant);
}

.wp-hint-cn {
  font-size: 13px;
}

.wp-hint-en {
  font-size: 13px;
}

.wp-hint-zh {
  font-size: 12px;
  color: var(--wp-on-surface-variant);
  margin-top: 8px;
  opacity: 0.92;
}

.wp-vague {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 20px;
  border: 1px solid rgba(191, 201, 195, 0.4);
  margin-bottom: 16px;
}

.wp-vague-title {
  font-size: 13px;
  color: var(--wp-on-surface-variant);
  margin-bottom: 10px;
}

.wp-vague-sent {
  font-size: 16px;
  line-height: 1.55;
  margin-bottom: 16px;
}

.wp-vague-actions {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;
}

.wp-mini {
  padding: 12px;
  border-radius: var(--wp-radius-lg);
  font-weight: 700;
  font-size: 14px;
}

.wp-mini.unknown {
  background: rgba(186, 26, 26, 0.08);
  color: #991b1b;
}

.wp-mini.known {
  background: rgba(6, 78, 59, 0.1);
  color: var(--wp-primary);
}

.wp-recorded {
  text-align: center;
  font-size: 14px;
  font-weight: 600;
  color: var(--wp-primary);
  margin-top: 16px;
}

.wp-study-footer {
  position: fixed;
  left: 50%;
  transform: translateX(-50%);
  bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + 8px + var(--wp-above-bottom-nav-gap));
  width: 100%;
  max-width: 480px;
  padding: 0 20px;
  z-index: 40;
  box-sizing: border-box;
}

/* PC：侧栏 240px 后主内容区水平居中，footer 应对齐主栏中心而非整屏 50% */
@media (min-width: 960px) {
  .wp-study-footer {
    left: calc(240px + (100vw - 240px) / 2);
    transform: translateX(-50%);
    width: min(720px, calc(100vw - 240px - 64px));
    max-width: none;
    padding: 0 32px;
    bottom: 28px;
  }
}

.wp-triple {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}

.wp-tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 12px 6px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-surface);
  border: 1px solid rgba(191, 201, 195, 0.45);
  box-shadow: 0 8px 32px -4px rgba(0, 33, 25, 0.06);
  font-family: var(--font-app);
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
  transition: transform 0.12s;
}

.wp-tile:active:not(:disabled) {
  transform: scale(0.98);
}

.wp-tile:disabled {
  opacity: 0.45;
}

.wp-tile.err {
  border-color: rgba(186, 26, 26, 0.25);
  color: #b91c1c;
}

.wp-tile.ok {
  border: none;
  background: linear-gradient(145deg, var(--wp-primary), #0a6b52);
  color: #fff;
}

.wp-tile.ok .material-symbols-outlined {
  color: #fff;
}

.wp-tile .material-symbols-outlined {
  font-size: 22px;
}

.wp-next-full {
  width: 100%;
  padding: 14px;
  font-size: 14px;
}

.wp-btn-ghost {
  width: 100%;
  padding: 12px;
  font-size: 14px;
  font-weight: 600;
  color: var(--wp-on-surface-variant);
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}
</style>
