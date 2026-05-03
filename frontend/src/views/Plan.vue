<template>
  <div class="plan page-shell">
    <AppTopBar show-back :nickname="nickname" @back="goBack" />

    <main class="plan-main">
      <div class="wp-plan-head">
        <h2 class="wp-page-title wp-plan-title">学习计划</h2>
        <p class="wp-muted">优化您的课程，实现专业提升。</p>
      </div>

      <div v-if="loading" class="wp-center wp-muted">加载中…</div>

      <div v-else class="wp-plan-sections">
        <section class="wp-plan-card accent editorial-shadow">
          <div class="wp-plan-sec-h">
            <span class="material-symbols-outlined">timer</span>
            <h3 class="wp-section-title">每日学习时长</h3>
          </div>
          <div class="wp-range-wrap">
            <input
              v-model.number="plan.daily_minutes"
              class="wp-range"
              type="range"
              min="10"
              max="30"
              step="5"
            />
            <div class="wp-range-labels">
              <span>10 分钟</span>
              <span>15</span>
              <span>20</span>
              <span>25</span>
              <span>30</span>
            </div>
          </div>
          <div class="wp-estimate editorial-shadow">
            <div>
              <p class="wp-est-label">预计产出</p>
              <p class="wp-est-val">约 {{ estimatedWords }} 词/日</p>
              <p v-if="planFromApi" class="wp-est-sub wp-muted sm">
                系统估算：新词约 {{ planFromApi.estimated_new_words }} · 复习约
                {{ planFromApi.estimated_review_words }} / 日（30% 复习 / 70% 新词）
              </p>
            </div>
            <span class="material-symbols-outlined wp-est-ic">trending_up</span>
          </div>
        </section>

        <section class="wp-plan-card editorial-shadow">
          <div class="wp-plan-sec-h">
            <span class="material-symbols-outlined">hub</span>
            <h3 class="wp-section-title">学习场景</h3>
          </div>
          <p class="wp-muted sm wp-sec-desc">
            登录时选择的业务方向（1～3 个），与管理员在环境变量中配置的选项一致；保存后全站学习入口将按此生效。
          </p>
          <div class="wp-chips">
            <button
              v-for="s in availableLearningScenes"
              :key="s"
              type="button"
              :class="['wp-chip-scene', { on: plan.learning_scenes.includes(s) }]"
              @click="toggleLearningScene(s)"
            >
              {{ s }}
            </button>
          </div>
          <p class="wp-hint-note">已选 {{ plan.learning_scenes.length }} / 3（至少 1 个）</p>
        </section>

        <section class="wp-plan-card editorial-shadow">
          <div class="wp-plan-sec-h">
            <span class="material-symbols-outlined">category</span>
            <h3 class="wp-section-title">偏好词库场景</h3>
          </div>
          <p class="wp-muted sm wp-sec-desc">
            选中的场景会优先抽新词；不选则各场景均衡。若偏好场景已学完，系统会从相近或其它剩余新词多的场景补充。
          </p>
          <div class="wp-chips">
            <button
              v-for="c in WORD_CATEGORIES"
              :key="c"
              type="button"
              :class="['wp-chip-scene', { on: plan.preferred_categories.includes(c) }]"
              @click="toggleCategory(c)"
            >
              {{ c }}
            </button>
          </div>
        </section>

        <section v-if="sceneStats.length" class="wp-plan-card editorial-shadow">
          <div class="wp-plan-sec-h">
            <span class="material-symbols-outlined">insights</span>
            <h3 class="wp-section-title">各场景剩余新词</h3>
          </div>
          <p class="wp-muted sm wp-sec-desc">便于扩展偏好场景或了解学习进度。</p>
          <ul class="wp-scene-stat-list">
            <li v-for="s in sceneStats" :key="s.category" class="wp-scene-stat-row">
              <span class="wp-scene-stat-cat">{{ s.category }}</span>
              <span class="wp-scene-stat-n">{{ s.new_remaining }} 个待学</span>
            </li>
          </ul>
        </section>

        <section class="wp-plan-card editorial-shadow">
          <div class="wp-plan-sec-h">
            <span class="material-symbols-outlined">calendar_month</span>
            <h3 class="wp-section-title">每周学习计划</h3>
          </div>
          <div class="wp-chips">
            <button
              v-for="(d, i) in dayNames"
              :key="i"
              type="button"
              :class="['wp-chip-day', { on: plan.study_days?.includes(i) }]"
              @click="toggleDay(i)"
            >
              {{ d }}
            </button>
          </div>
          <p class="wp-hint-note">默认情况下，学习环节针对工作日进行优化。</p>
        </section>

        <footer class="wp-plan-save">
          <button type="button" class="wp-save-btn" @click="save">
            <span class="material-symbols-outlined">save</span>
            保存计划
          </button>
        </footer>
      </div>
    </main>

  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { getPlan, savePlan } from '../api/plan'
import { getSceneStats } from '../api/study'
import { WORD_CATEGORIES } from '../constants/wordCategories'
import AppTopBar from '../components/AppTopBar.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

function goBack() {
  router.push('/me')
}

const dayNames = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const plan = reactive({
  daily_minutes: 20,
  study_days: [0, 1, 2, 3, 4],
  preferred_categories: [],
  learning_scenes: []
})
const loading = ref(true)
/** 最近一次从服务端拉取的计划（用于展示估算字段） */
const planFromApi = ref(null)
const sceneStats = ref([])

const availableLearningScenes = computed(
  () => planFromApi.value?.available_learning_scenes || []
)

const estimatedWords = computed(() => Math.round(plan.daily_minutes * 0.75))

async function load() {
  try {
    const data = await getPlan()
    planFromApi.value = data
    plan.daily_minutes = data.daily_minutes
    plan.study_days = (data.study_days ?? [1, 2, 3, 4, 5]).map((d) => d - 1)
    plan.preferred_categories = Array.isArray(data.preferred_categories)
      ? [...data.preferred_categories]
      : []
    plan.learning_scenes = Array.isArray(data.learning_scenes) ? [...data.learning_scenes] : []
  } catch {
    planFromApi.value = null
    plan.daily_minutes = 20
    plan.study_days = [0, 1, 2, 3, 4]
    plan.preferred_categories = []
    plan.learning_scenes = []
  }
  try {
    sceneStats.value = await getSceneStats()
  } catch {
    sceneStats.value = []
  } finally {
    loading.value = false
  }
}

function toggleDay(i) {
  const idx = plan.study_days.indexOf(i)
  if (idx >= 0) plan.study_days.splice(idx, 1)
  else plan.study_days.push(i)
  plan.study_days.sort((a, b) => a - b)
}

function toggleCategory(c) {
  const idx = plan.preferred_categories.indexOf(c)
  if (idx >= 0) plan.preferred_categories.splice(idx, 1)
  else plan.preferred_categories.push(c)
}

function toggleLearningScene(s) {
  const idx = plan.learning_scenes.indexOf(s)
  if (idx >= 0) {
    if (plan.learning_scenes.length <= 1) return
    plan.learning_scenes.splice(idx, 1)
  } else {
    if (plan.learning_scenes.length >= 3) return
    plan.learning_scenes.push(s)
  }
}

async function save() {
  if (plan.learning_scenes.length < 1 || plan.learning_scenes.length > 3) {
    alert('请在学习场景中选择 1～3 个')
    return
  }
  try {
    const days = plan.study_days.map((d) => d + 1)
    const data = await savePlan({
      daily_minutes: plan.daily_minutes,
      study_days: days,
      preferred_categories: [...plan.preferred_categories],
      learning_scenes: [...plan.learning_scenes]
    })
    userStore.applyLearningProfileFromPlan(data)
    await load()
    alert('已保存')
  } catch {
    alert('保存失败')
  }
}

onMounted(() => {
  load()
})
</script>

<style scoped>
.plan-main {
  padding-top: 8px;
  padding-bottom: 24px;
}

.wp-plan-head {
  margin-bottom: 28px;
}

.wp-plan-title {
  margin-bottom: 6px;
}

.wp-center {
  text-align: center;
  padding: 40px;
}

.wp-plan-card {
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 28px 22px;
  margin-bottom: 22px;
  border: 1px solid rgba(191, 201, 195, 0.25);
}

.wp-plan-card.accent {
  border-left: 4px solid var(--wp-primary);
}

.wp-plan-sec-h {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 22px;
  color: var(--wp-primary);
}

.wp-range-wrap {
  padding-top: 8px;
}

.wp-range-labels {
  display: flex;
  justify-content: space-between;
  margin-top: 12px;
  font-size: var(--text-overline);
  font-weight: 700;
  letter-spacing: 0.06em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
}

.wp-estimate {
  margin-top: 28px;
  padding: 22px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.wp-est-label {
  font-size: var(--text-overline);
  font-weight: 800;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--wp-on-surface-variant);
  margin-bottom: 4px;
}

.wp-est-val {
  font-family: var(--font-app);
  font-size: var(--text-title);
  font-weight: 800;
  color: var(--wp-primary);
}

.wp-est-sub {
  margin-top: 10px;
  line-height: 1.45;
  max-width: 280px;
}

.wp-sec-desc {
  margin-bottom: 14px;
  line-height: 1.45;
}

.wp-chip-scene {
  padding: 10px 14px;
  border-radius: var(--wp-radius-lg);
  border: 2px solid var(--wp-outline-variant);
  font-size: var(--text-caption);
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  background: var(--wp-surface);
  transition: all 0.15s;
}

.wp-chip-scene.on {
  border-color: var(--wp-primary);
  background: rgba(6, 78, 59, 0.08);
  color: var(--wp-primary);
  font-weight: 700;
}

.wp-scene-stat-list {
  list-style: none;
  margin: 0;
  padding: 0;
}

.wp-scene-stat-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 0;
  border-bottom: 1px solid rgba(191, 201, 195, 0.25);
  font-size: var(--text-body);
}

.wp-scene-stat-row:last-child {
  border-bottom: 0;
}

.wp-scene-stat-cat {
  font-weight: 600;
}

.wp-scene-stat-n {
  font-size: var(--text-caption);
  color: var(--wp-on-surface-variant);
  font-weight: 600;
}

.wp-est-ic {
  font-size: 2.25rem;
  opacity: 0.2;
  color: var(--wp-primary);
}

.wp-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.wp-chip-day {
  padding: 12px 18px;
  border-radius: var(--wp-radius-lg);
  border: 2px solid var(--wp-outline-variant);
  font-size: var(--text-body);
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  background: var(--wp-surface);
  transition: all 0.15s;
}

.wp-chip-day.on {
  border-color: var(--wp-primary);
  background: rgba(6, 78, 59, 0.08);
  color: var(--wp-primary);
  font-weight: 700;
}

.wp-hint-note {
  margin-top: 14px;
  font-size: var(--text-caption);
  font-style: italic;
  color: var(--wp-on-surface-variant);
}

.wp-muted.sm {
  font-size: 13px;
  margin-top: 2px;
}

.wp-plan-save {
  padding: 16px 0 32px;
  display: flex;
  justify-content: center;
}

.wp-save-btn {
  width: 100%;
  max-width: 280px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 16px 28px;
  border-radius: var(--wp-radius-xl);
  background: var(--wp-primary);
  color: #fff;
  font-family: var(--font-app);
  font-size: var(--text-subheading);
  font-weight: 800;
  box-shadow: 0 8px 24px rgba(6, 78, 59, 0.2);
}

.wp-save-btn:active {
  transform: scale(0.98);
}
</style>
