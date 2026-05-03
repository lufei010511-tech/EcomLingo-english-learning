<template>
  <div class="login">
    <div class="login-card editorial-shadow">
      <div class="login-brand">
        <span class="login-logo" aria-hidden="true">
          <AppBrandLogo />
        </span>
        <h1 class="wp-page-title login-title">{{ APP_NAME }}</h1>
        <p class="login-tagline">{{ APP_TAGLINE }}</p>
      </div>

      <!-- 步骤 1：登录（验证码 / 密码）或注册（验证码 + 密码） -->
      <template v-if="!sceneStep">
        <div class="login-tabs" role="tablist">
          <button
            type="button"
            :class="['login-tab', { on: mode === 'login' }]"
            @click="mode = 'login'"
          >
            登录
          </button>
          <button
            type="button"
            :class="['login-tab', { on: mode === 'register' }]"
            @click="mode = 'register'"
          >
            注册
          </button>
        </div>
        <div v-if="mode === 'login'" class="login-method-tabs" role="tablist">
          <button
            type="button"
            :class="['login-method-tab', { on: loginMethod === 'otp' }]"
            @click="loginMethod = 'otp'"
          >
            验证码
          </button>
          <button
            type="button"
            :class="['login-method-tab', { on: loginMethod === 'password' }]"
            @click="loginMethod = 'password'"
          >
            密码
          </button>
        </div>
        <p class="login-sub">
          {{
            mode === 'register'
              ? '验证邮箱后设置昵称与密码完成注册'
              : loginMethod === 'otp'
                ? '使用已注册邮箱收取验证码登录'
                : '使用邮箱与登录密码'
          }}
        </p>
        <form class="login-form" @submit.prevent="submitAuth">
          <div class="login-field">
            <label class="login-label" for="login-email">邮箱</label>
            <input
              id="login-email"
              v-model="email"
              type="email"
              class="login-input"
              placeholder="name@example.com"
              maxlength="255"
              autocomplete="email"
            />
          </div>
          <template v-if="mode === 'login' && loginMethod === 'password'">
            <div class="login-field">
              <label class="login-label" for="login-password">密码</label>
              <input
                id="login-password"
                v-model="loginPassword"
                type="password"
                class="login-input"
                placeholder="请输入密码"
                maxlength="128"
                autocomplete="current-password"
              />
            </div>
          </template>
          <template v-else>
            <div class="login-field">
              <label class="login-label" for="login-code">验证码</label>
              <div class="login-code-row">
                <input
                  id="login-code"
                  v-model="code"
                  type="text"
                  class="login-input login-code-input"
                  placeholder="6 位数字"
                  maxlength="12"
                  inputmode="numeric"
                  autocomplete="one-time-code"
                />
                <button
                  type="button"
                  class="login-btn-code"
                  :disabled="sendBusy || sendCooldown > 0"
                  @click="sendCode"
                >
                  {{ sendCooldown > 0 ? `${sendCooldown}s` : sendBusy ? '发送中…' : '发送验证码' }}
                </button>
              </div>
              <p class="login-field-hint">验证码将发至上方邮箱，请查收收件箱或垃圾箱</p>
            </div>
          </template>
          <div v-if="mode === 'register'" class="login-field">
            <label class="login-label" for="login-nickname">昵称</label>
            <input
              id="login-nickname"
              v-model="regUsername"
              type="text"
              class="login-input"
              placeholder="显示名，全站唯一"
              maxlength="64"
              autocomplete="username"
            />
          </div>
          <template v-if="mode === 'register'">
            <div class="login-field">
              <label class="login-label" for="reg-password">登录密码</label>
              <input
                id="reg-password"
                v-model="regPassword"
                type="password"
                class="login-input"
                placeholder="至少 8 位"
                maxlength="128"
                autocomplete="new-password"
              />
            </div>
            <div class="login-field">
              <label class="login-label" for="reg-password2">确认密码</label>
              <input
                id="reg-password2"
                v-model="regPassword2"
                type="password"
                class="login-input"
                placeholder="再次输入密码"
                maxlength="128"
                autocomplete="new-password"
              />
            </div>
          </template>
          <p v-if="error" class="login-err">{{ error }}</p>
          <button type="submit" class="login-btn" :disabled="authSubmitting">
            {{ authSubmitting ? '提交中…' : mode === 'login' ? '登录' : '注册并登录' }}
          </button>
        </form>
      </template>

      <!-- 步骤 2：学习场景 1～3 -->
      <template v-else>
        <p class="login-sub">选择学习场景（1～3 个）</p>
        <p class="login-hint wp-muted sm">由管理员配置，将用于后续个性化学习路径</p>
        <div v-if="sceneLoadError" class="login-err">{{ sceneLoadError }}</div>
        <div v-else-if="sceneLoading" class="login-muted">加载可选场景…</div>
        <div v-else class="login-scene-chips">
          <button
            v-for="s in availableScenes"
            :key="s"
            type="button"
            :class="['login-chip', { on: selectedScenes.includes(s) }]"
            @click="toggleScene(s)"
          >
            {{ s }}
          </button>
        </div>
        <p v-if="!sceneLoading && !sceneLoadError" class="login-count wp-muted sm">
          已选 {{ selectedScenes.length }} / 3（至少 1 个）
        </p>
        <p v-if="sceneError" class="login-err">{{ sceneError }}</p>
        <div class="login-form login-scene-actions">
          <button
            type="button"
            class="login-btn secondary"
            :disabled="sceneSubmitting"
            @click="goBackToAuth"
          >
            上一步
          </button>
          <button
            type="button"
            class="login-btn"
            :disabled="sceneLoading || !!sceneLoadError || sceneSubmitting || selectedScenes.length < 1"
            @click="submitScenes"
          >
            {{ sceneSubmitting ? '保存中…' : '进入学习' }}
          </button>
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { useStudyStore } from '../store/study'
import { getPlan, saveLearningScenes } from '../api/plan'
import { sendAuthCode, loginWithEmail, loginWithPassword, registerWithEmail } from '../api/auth'
import { APP_NAME, APP_TAGLINE } from '../constants/branding'
import AppBrandLogo from '../components/AppBrandLogo.vue'

const router = useRouter()
const route = useRoute()
const userStore = useUserStore()
const studyStore = useStudyStore()

const mode = ref('login')
/** 登录：验证码 / 密码 */
const loginMethod = ref('password')
const email = ref('')
const code = ref('')
const loginPassword = ref('')
const regUsername = ref('')
const regPassword = ref('')
const regPassword2 = ref('')
const error = ref('')
const sendBusy = ref(false)
const sendCooldown = ref(0)
let cooldownTimer = null
const authSubmitting = ref(false)

const sceneStep = ref(false)
const sceneLoading = ref(false)
const sceneLoadError = ref('')
const sceneError = ref('')
const sceneSubmitting = ref(false)
const selectedScenes = ref([])

const availableScenes = computed(() => userStore.availableLearningScenes || [])

function tickCooldown() {
  if (sendCooldown.value <= 0) {
    if (cooldownTimer) clearInterval(cooldownTimer)
    cooldownTimer = null
    return
  }
  sendCooldown.value -= 1
}

async function sendCode() {
  error.value = ''
  if (mode.value === 'login' && loginMethod.value === 'password') {
    error.value = '密码登录无需发送验证码，请切换到「验证码」'
    return
  }
  const em = email.value.trim()
  if (!em) {
    error.value = '请填写邮箱'
    return
  }
  sendBusy.value = true
  try {
    await sendAuthCode(em, mode.value === 'login' ? 'login' : 'register')
    sendCooldown.value = 60
    if (cooldownTimer) clearInterval(cooldownTimer)
    cooldownTimer = setInterval(tickCooldown, 1000)
  } catch (e) {
    error.value = e?.message || '发送失败'
  } finally {
    sendBusy.value = false
  }
}

async function afterAuthOk() {
  if (studyStore.queueForUser !== userStore.nickname) {
    studyStore.resetSession()
  }
  await userStore.refreshLearningProfile()
  if (userStore.learningScenes.length > 0) {
    const redirect = route.query.redirect
    router.replace(redirect && String(redirect).startsWith('/') ? redirect : '/')
    return
  }
  await loadSceneOptions()
  selectedScenes.value = []
  sceneStep.value = true
}

async function submitAuth() {
  error.value = ''
  const em = email.value.trim()
  if (!em) {
    error.value = '请填写邮箱'
    return
  }
  if (mode.value === 'login' && loginMethod.value === 'password') {
    const pwd = loginPassword.value
    if (!pwd) {
      error.value = '请填写密码'
      return
    }
    authSubmitting.value = true
    try {
      const data = await loginWithPassword({ email: em, password: pwd })
      userStore.setSessionFromAuth(data)
      await afterAuthOk()
    } catch (e) {
      error.value = e?.message || '登录失败，请重试'
    } finally {
      authSubmitting.value = false
    }
    return
  }
  const c = code.value.trim()
  if (!c) {
    error.value = '请填写验证码'
    return
  }
  if (mode.value === 'register') {
    const un = regUsername.value.trim()
    if (!un) {
      error.value = '请填写昵称'
      return
    }
    const rp = regPassword.value.trim()
    const rp2 = regPassword2.value.trim()
    if (!rp || rp.length < 8) {
      error.value = '请设置至少 8 位密码'
      return
    }
    if (rp !== rp2) {
      error.value = '两次输入的密码不一致'
      return
    }
  }
  authSubmitting.value = true
  try {
    let data
    if (mode.value === 'login') {
      data = await loginWithEmail({ email: em, code: c })
    } else {
      data = await registerWithEmail({
        email: em,
        code: c,
        username: regUsername.value.trim(),
        password: regPassword.value.trim()
      })
    }
    userStore.setSessionFromAuth(data)
    await afterAuthOk()
  } catch (e) {
    error.value = e?.message || '登录失败，请重试'
  } finally {
    authSubmitting.value = false
  }
}

async function loadSceneOptions() {
  sceneLoading.value = true
  sceneLoadError.value = ''
  try {
    const p = await getPlan()
    userStore.applyLearningProfileFromPlan(p)
    const opts = p.available_learning_scenes || []
    if (!opts.length) {
      sceneLoadError.value = '管理员未配置学习场景，请联系管理员设置 LEARNING_SCENE_OPTIONS'
    }
  } catch (e) {
    sceneLoadError.value = e?.message || '无法加载场景配置，请检查网络与后端服务'
    userStore.resetLearningProfile()
  } finally {
    sceneLoading.value = false
  }
}

function toggleScene(s) {
  const i = selectedScenes.value.indexOf(s)
  if (i >= 0) {
    if (selectedScenes.value.length <= 1) return
    selectedScenes.value.splice(i, 1)
  } else {
    if (selectedScenes.value.length >= 3) return
    selectedScenes.value.push(s)
  }
}

function goBackToAuth() {
  sceneStep.value = false
  sceneError.value = ''
  selectedScenes.value = []
}

async function submitScenes() {
  sceneError.value = ''
  const sel = [...selectedScenes.value]
  if (sel.length < 1 || sel.length > 3) {
    sceneError.value = '请选择 1～3 个场景'
    return
  }
  sceneSubmitting.value = true
  try {
    const p = await saveLearningScenes(sel)
    userStore.applyLearningProfileFromPlan(p)
    const redirect = route.query.redirect
    router.replace(redirect && String(redirect).startsWith('/') ? redirect : '/')
  } catch (e) {
    sceneError.value = e?.message || '保存失败，请重试'
  } finally {
    sceneSubmitting.value = false
  }
}

async function enterSceneStepFromGuard() {
  sceneStep.value = true
  selectedScenes.value = []
  await loadSceneOptions()
}

watch(
  () => [route.query.needScenes, userStore.isLoggedIn],
  () => {
    if (route.query.needScenes === '1' && userStore.isLoggedIn) {
      enterSceneStepFromGuard()
    }
  },
  { immediate: true }
)

onUnmounted(() => {
  if (cooldownTimer) clearInterval(cooldownTimer)
})
</script>

<style scoped>
.login {
  min-height: 100dvh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px 20px;
  padding-bottom: calc(24px + var(--safe-bottom));
  background: linear-gradient(160deg, #f8faf6 0%, #e7ece7 100%);
}

.login-card {
  width: 100%;
  max-width: 380px;
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl);
  padding: 40px 28px;
  border: 1px solid rgba(191, 201, 195, 0.35);
}

@media (min-width: 960px) {
  .login-card {
    max-width: 440px;
    padding: 48px 40px;
    box-shadow: 0 16px 48px -8px rgba(6, 78, 59, 0.1);
  }
}

.login-brand {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 12px;
}

.login-logo {
  width: 52px;
  height: 52px;
  margin-bottom: 12px;
}

.login-title {
  text-align: center;
  margin-bottom: 4px;
}

.login-tagline {
  text-align: center;
  font-size: var(--text-caption);
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  letter-spacing: 0.04em;
}

.login-tabs {
  display: flex;
  gap: 0;
  padding: 4px;
  margin-bottom: 12px;
  border-radius: 14px;
  background: rgba(6, 78, 59, 0.07);
  border: 1px solid rgba(191, 201, 195, 0.4);
}

.login-tab {
  flex: 1;
  padding: 10px 12px;
  border-radius: 11px;
  border: none;
  background: transparent;
  font-family: var(--font-app);
  font-weight: 800;
  font-size: var(--text-body);
  color: var(--wp-on-surface-variant);
  transition:
    background 0.2s ease,
    color 0.2s ease,
    box-shadow 0.2s ease;
}

.login-tab.on {
  color: var(--wp-primary);
  background: var(--wp-surface);
  box-shadow: 0 2px 10px rgba(6, 78, 59, 0.12);
}

@media (hover: hover) {
  .login-tab:not(.on):hover {
    color: var(--wp-primary-ink);
    background: rgba(255, 255, 255, 0.45);
  }
}

.login-method-tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 10px;
  justify-content: center;
}

.login-method-tab {
  padding: 8px 16px;
  border-radius: 999px;
  border: 1px solid rgba(191, 201, 195, 0.55);
  background: var(--wp-surface-low);
  font-family: var(--font-app);
  font-weight: 700;
  font-size: var(--text-caption);
  color: var(--wp-on-surface-variant);
  transition:
    background 0.2s ease,
    border-color 0.2s ease,
    color 0.2s ease;
}

.login-method-tab.on {
  border-color: var(--wp-primary);
  color: var(--wp-primary);
  background: rgba(6, 78, 59, 0.08);
}

.login-sub {
  text-align: center;
  color: var(--wp-on-surface-variant);
  font-size: var(--text-body-lg);
  margin-bottom: 12px;
}

.login-hint {
  text-align: center;
  margin-bottom: 20px;
  line-height: 1.45;
}

.login-muted {
  text-align: center;
  color: var(--wp-on-surface-variant);
  font-size: 14px;
  padding: 16px 0;
}

.login-form {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.login-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.login-label {
  font-family: var(--font-app);
  font-size: var(--text-caption);
  font-weight: 700;
  color: var(--wp-on-surface-variant);
  letter-spacing: 0.02em;
}

.login-field-hint {
  margin: 0;
  font-family: var(--font-app);
  font-size: var(--text-overline);
  font-weight: 600;
  line-height: 1.45;
  color: var(--wp-outline);
}

.login-code-row {
  display: flex;
  gap: 10px;
  align-items: stretch;
}

.login-code-input {
  flex: 1;
  min-width: 0;
}

.login-btn-code {
  flex-shrink: 0;
  padding: 0 14px;
  border-radius: var(--wp-radius-lg);
  border: 2px solid rgba(6, 78, 59, 0.25);
  background: var(--wp-surface-high);
  font-family: var(--font-app);
  font-weight: 800;
  font-size: var(--text-caption);
  color: var(--wp-primary);
  white-space: nowrap;
}

.login-btn-code:disabled {
  opacity: 0.55;
}

.login-scene-actions {
  margin-top: 8px;
  flex-direction: row;
  flex-wrap: wrap;
}

.login-scene-actions .login-btn {
  flex: 1;
  min-width: 120px;
}

.login-input {
  width: 100%;
  height: 52px;
  padding: 0 18px;
  font-family: var(--font-app);
  font-size: var(--text-body-lg);
  font-weight: 600;
  color: var(--wp-on-surface);
  border: 1px solid rgba(191, 201, 195, 0.8);
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  outline: none;
  transition:
    box-shadow 0.2s,
    border-color 0.2s;
}

.login-input::placeholder {
  color: var(--wp-outline);
  font-weight: 500;
}

.login-input:focus {
  border-color: var(--wp-primary);
  box-shadow: 0 0 0 3px rgba(6, 78, 59, 0.15);
}

.login-err {
  font-family: var(--font-app);
  font-size: var(--text-caption);
  font-weight: 600;
  line-height: 1.45;
  color: var(--wp-error);
}

.login-btn {
  height: 48px;
  border-radius: var(--wp-radius-xl);
  background: linear-gradient(90deg, var(--wp-primary), #0a6b52);
  color: #fff;
  font-family: var(--font-app);
  font-size: var(--text-body-lg);
  font-weight: 800;
  box-shadow: 0 8px 24px rgba(6, 78, 59, 0.22);
}

.login-btn.secondary {
  background: var(--wp-surface-high);
  color: var(--wp-primary);
  box-shadow: none;
  border: 2px solid rgba(6, 78, 59, 0.2);
}

.login-btn:disabled {
  opacity: 0.65;
}

@media (hover: hover) {
  .login-btn:not(:disabled):hover {
    filter: brightness(1.05);
  }

  .login-btn.secondary:not(:disabled):hover {
    filter: none;
    background: rgba(6, 78, 59, 0.06);
  }

  .login-btn-code:not(:disabled):hover {
    background: var(--wp-mint-soft);
    border-color: rgba(6, 78, 59, 0.35);
  }
}

.login-scene-chips {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.login-chip {
  width: 100%;
  padding: 14px 16px;
  border-radius: var(--wp-radius-lg);
  border: 2px solid rgba(191, 201, 195, 0.6);
  background: var(--wp-surface-low);
  font-size: var(--text-body);
  font-weight: 700;
  color: var(--wp-on-surface);
  text-align: center;
  transition:
    border-color 0.15s,
    background 0.15s;
}

.login-chip.on {
  border-color: var(--wp-primary);
  background: rgba(6, 78, 59, 0.08);
  color: var(--wp-primary);
}

.login-count {
  text-align: center;
  margin-top: 12px;
}

.sm {
  font-size: 13px;
}
</style>
