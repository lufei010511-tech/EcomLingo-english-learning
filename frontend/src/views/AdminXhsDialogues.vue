<template>
  <div class="admin-xhs page-shell admin-lib-page">
    <AppTopBar title="小红书对话同步" show-back :nickname="nickname" @back="goBack" />
    <main class="admin-main">
      <!-- 1. 扫码登录 -->
      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">小红书扫码登录</h2>
        <p class="wp-muted sm">
          后端会把 MCP 返回的二维码转成 <strong>PNG</strong>，用小红书 App 扫描即可；若已登录会提示无需扫码。
        </p>
        <button type="button" class="wp-btn-ghost" :disabled="qrBusy" @click="refreshLoginQr">
          {{ qrBusy ? '获取中…' : '刷新登录二维码' }}
        </button>
        <p v-if="qrErr" class="admin-err qr-err">{{ qrErr }}</p>
        <img v-if="qrUrl" :src="qrUrl" alt="小红书登录二维码" class="xhs-qr" />
        <p class="wp-muted sm qr-hint">
          也可在服务器配置环境变量 <code>XHS_PUBLIC_QR_TOKEN</code> 后，用浏览器直接打开：
          <code>/api/v1/xhs-login/qr.png?token=你的密钥</code>（勿暴露到公网）。
        </p>
      </section>

      <!-- 2. MCP 拉取笔记 -->
      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">MCP 服务（拉取小红书学习笔记）</h2>
        <p class="wp-muted sm">
          请先在本机运行
          <a href="https://github.com/xpzouying/xiaohongshu-mcp" target="_blank" rel="noopener">xiaohongshu-mcp</a>
          并完成登录；默认 API
          <code>{{ health?.base_url || '—' }}</code>
        </p>
        <p class="wp-muted sm">
          连通：
          <strong :class="health?.reachable ? 'ok' : 'bad'">{{
            health ? (health.reachable ? '是' : '否') : '…'
          }}</strong>
        </p>
        <div class="sync-form">
          <label class="sync-field sync-field-row">
            <span class="sync-label">同步方式</span>
            <div class="sync-radio-group">
              <label class="sync-radio">
                <input v-model="syncForm.list_source" type="radio" value="profile" />
                用户主页（userId + 主页 xsec_token）
              </label>
              <label class="sync-radio">
                <input v-model="syncForm.list_source" type="radio" value="search" />
                关键词搜索（只填搜索词）
              </label>
            </div>
          </label>
          <template v-if="syncForm.list_source === 'profile'">
            <p class="wp-muted sm sync-mode-hint">
              打开该用户小红书主页，从地址栏复制 <code>xsec_token=</code> 后的参数；userId 为链接里
              <code>profile/</code> 后一段。
            </p>
            <label class="sync-field">
              <span class="sync-label">小红书 userId</span>
              <input
                v-model.trim="syncForm.target_user_id"
                type="text"
                class="sync-input"
                placeholder="profile/ 后的用户 ID"
                autocomplete="off"
              />
            </label>
            <label class="sync-field">
              <span class="sync-label">主页 xsec_token</span>
              <textarea
                v-model="syncForm.profile_xsec_token"
                class="sync-input sync-textarea"
                rows="2"
                placeholder="从浏览器地址栏复制 xsec_token= 后的整段"
                spellcheck="false"
              />
            </label>
          </template>
          <template v-else>
            <p class="wp-muted sm sync-mode-hint">
              用 MCP 搜索关键词；仅填搜索词时拉第一页全部卡片。若填写 userId/昵称可只采该博主（见文档）。
            </p>
            <label class="sync-field">
              <span class="sync-label">搜索关键词</span>
              <input
                v-model="syncForm.search_keyword"
                type="text"
                class="sync-input"
                placeholder="例如：Ryan外企口语；多个词用逗号分隔"
                autocomplete="off"
              />
            </label>
          </template>
          <label class="sync-field">
            <span class="sync-label">一次拉取条数（上限）</span>
            <input
              v-model.number="syncForm.fetch_limit"
              type="number"
              min="1"
              max="100"
              class="sync-input sync-input-narrow"
            />
            <span class="wp-muted sm sync-inline-hint"
              >只负责拉取入库；识别请用下方「一键 OCR」或单条按钮</span
            >
          </label>
          <label class="sync-field sync-field-row">
            <span class="sync-label">时间顺序</span>
            <select v-model="syncForm.time_order" class="sync-select">
              <option value="desc">新 → 旧（逆序）</option>
              <option value="asc">旧 → 新（正序）</option>
            </select>
          </label>
        </div>
        <button type="button" class="wp-btn-sync" :disabled="syncBusy" @click="doSync">
          {{ syncBusy ? '拉取中…' : '一键拉取' }}
        </button>
        <p v-if="syncMsg" class="sync-msg">{{ syncMsg }}</p>
      </section>

      <!-- 3. 同步任务 -->
      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">最近同步任务</h2>
        <ul class="run-list">
          <li v-for="r in runs" :key="r.id" class="run-li">
            <span class="run-id">#{{ r.id }}</span>
            <span :class="'run-st run-' + r.status">{{ r.status }}</span>
            <span class="wp-muted sm run-stats">{{ formatRunStats(r) }}</span>
            <button type="button" class="linkish linkish-del" @click="deleteRun(r.id)">删除</button>
            <span v-if="r.error_message" class="run-err">{{ r.error_message }}</span>
          </li>
        </ul>
      </section>

      <!-- 4. 笔记列表（分页） -->
      <section class="admin-card editorial-shadow">
        <h2 class="wp-section-title admin-title">笔记列表</h2>
        <p class="wp-muted sm note-list-hint">
          共 {{ notesTotal }} 条，每页 {{ notesLimit }} 条
        </p>
        <div class="note-list-toolbar">
          <button type="button" class="wp-btn-ghost danger-ghost" :disabled="bulkBusy" @click="purgeAllNotes">
            {{ bulkBusy ? '处理中…' : '一键删除全部笔记' }}
          </button>
          <button type="button" class="wp-btn-ghost" :disabled="bulkBusy" @click="ocrAllNotes">
            {{ bulkBusy ? 'OCR 中…' : '一键 OCR（非 ocr_done 逐条）' }}
          </button>
        </div>
        <p v-if="bulkMsg" class="sync-msg">{{ bulkMsg }}</p>
        <div v-if="listErr" class="admin-err">{{ listErr }}</div>
        <ul v-else class="note-admin-list">
          <li v-for="n in notes" :key="n.id" class="note-admin-li">
            <div class="note-admin-head">
              <strong>{{ n.title }}</strong>
              <span class="wp-muted sm">{{ n.note_id }}</span>
            </div>
            <div class="note-admin-actions">
              <span class="dlg-badge" :class="'st-' + n.sync_status">{{ n.sync_status }}</span>
              <button type="button" class="linkish" @click="openDetail(n.id)">查看</button>
              <button
                type="button"
                class="linkish"
                :disabled="ocrBusyById[n.id]"
                @click="runOcr(n.id)"
              >
                {{ ocrBusyById[n.id] ? 'OCR 识别中…' : ocrButtonLabel(n.sync_status) }}
              </button>
              <button type="button" class="linkish" @click="toggleHide(n)">
                {{ n.is_hidden ? '显示' : '隐藏' }}
              </button>
              <button type="button" class="linkish linkish-del" @click="deleteNote(n)">删除</button>
            </div>
            <p v-if="n.error_message" class="note-err">{{ n.error_message }}</p>
          </li>
        </ul>
        <div v-if="!listErr && notesTotal > notesLimit" class="note-pager">
          <button type="button" :disabled="notesSkip <= 0 || notesLoading" @click="notesPrevPage">
            上一页
          </button>
          <span class="wp-muted sm note-pager-info">
            {{ notesRangeText }}
          </span>
          <button
            type="button"
            :disabled="notesSkip + notesLimit >= notesTotal || notesLoading"
            @click="notesNextPage"
          >
            下一页
          </button>
        </div>
      </section>
    </main>

    <!-- 笔记详情（查看正文 / 图片 / 轮次 / OCR） -->
    <div v-if="detailOpen" class="detail-mask" @click.self="closeDetail">
      <div class="detail-panel editorial-shadow" role="dialog" aria-modal="true">
        <div class="detail-head">
          <h3 class="detail-title">{{ detail?.title || '笔记详情' }}</h3>
          <button type="button" class="detail-close" @click="closeDetail">关闭</button>
        </div>
        <div v-if="detailLoading" class="detail-loading wp-muted">加载中…</div>
        <div v-else-if="detailErr" class="detail-loading admin-err">{{ detailErr }}</div>
        <div v-else-if="detail" class="detail-body">
          <p v-if="detail && ocrBusyById[detail.id]" class="detail-ocr-toast">
            OCR 识别中，请稍候…
          </p>
          <p class="detail-meta wp-muted sm">
            笔记 ID：{{ detail.note_id }} · 状态
            <span class="dlg-badge" :class="'st-' + detail.sync_status">{{ detail.sync_status }}</span>
            · {{ detail.is_hidden ? '已隐藏' : '可见' }}
          </p>
          <p v-if="detail.error_message" class="note-err">{{ detail.error_message }}</p>
          <section v-if="detail.desc" class="detail-block">
            <h4 class="detail-h4">正文摘要</h4>
            <pre class="detail-desc">{{ detail.desc }}</pre>
          </section>
          <section v-if="detail.image_urls?.length" class="detail-block">
            <h4 class="detail-h4">图片（{{ detail.image_urls.length }}）</h4>
            <div class="detail-img-grid">
              <a
                v-for="(u, idx) in detail.image_urls"
                :key="idx"
                :href="u"
                target="_blank"
                rel="noopener"
                class="detail-img-wrap"
              >
                <img :src="u" :alt="'图' + (idx + 1)" loading="lazy" class="detail-img" />
              </a>
            </div>
          </section>
          <section v-if="detail.turns?.length" class="detail-block">
            <h4 class="detail-h4">对话轮次（{{ detail.turns.length }}）</h4>
            <ul class="detail-turns">
              <li v-for="t in detail.turns" :key="t.turn_index" class="detail-turn">
                <strong>{{ t.speaker || '—' }}</strong>
                <p v-if="t.text_zh" class="turn-zh">{{ t.text_zh }}</p>
                <p v-if="t.text_en" class="turn-en wp-muted">{{ t.text_en }}</p>
              </li>
            </ul>
          </section>
          <section v-if="detail.ocr_raw?.length" class="detail-block">
            <h4 class="detail-h4">OCR 按图</h4>
            <div v-for="(block, idx) in detail.ocr_raw" :key="idx" class="ocr-block">
              <p class="wp-muted sm ocr-idx">第 {{ idx + 1 }} 张</p>
              <p v-if="block.error" class="note-err">{{ block.error }}</p>
              <pre v-else-if="block.text" class="ocr-text">{{ block.text }}</pre>
            </div>
          </section>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useUserStore } from '../store/user'
import { fetchWithAuth } from '../api/request'
import {
  deleteXhsNote,
  deleteXhsSyncRun,
  getAdminXhsNote,
  getAdminXhsNotes,
  getXhsMcpHealth,
  getXhsSyncRuns,
  postXhsDialogueSync,
  postXhsNoteHidden,
  postXhsOcrAllNotes,
  postXhsPurgeAllNotes,
  postXhsRetryOcr
} from '../api/dialogues'
import AppTopBar from '../components/AppTopBar.vue'

const router = useRouter()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const health = ref(null)
const syncBusy = ref(false)
const syncMsg = ref('')
const syncForm = ref({
  list_source: 'profile',
  target_user_id: '',
  profile_xsec_token: '',
  search_keyword: '',
  fetch_limit: 10,
  time_order: 'desc'
})
const bulkBusy = ref(false)
const bulkMsg = ref('')
const runs = ref([])
const notes = ref([])
const listErr = ref('')
const notesTotal = ref(0)
const notesSkip = ref(0)
const notesLimit = 15
const notesLoading = ref(false)
/** 单条 OCR 进行中（note_db_id -> true） */
const ocrBusyById = ref({})

const notesRangeText = computed(() => {
  if (!notesTotal.value) return '—'
  const from = notesSkip.value + 1
  const to = Math.min(notesSkip.value + notes.value.length, notesTotal.value)
  return `第 ${from}–${to} 条 / 共 ${notesTotal.value} 条`
})

const detailOpen = ref(false)
const detailLoading = ref(false)
const detailErr = ref('')
const detail = ref(null)

const qrBusy = ref(false)
const qrUrl = ref('')
const qrErr = ref('')

function revokeQrBlob() {
  if (qrUrl.value && qrUrl.value.startsWith('blob:')) {
    URL.revokeObjectURL(qrUrl.value)
  }
  qrUrl.value = ''
}

async function refreshLoginQr() {
  qrErr.value = ''
  revokeQrBlob()
  qrBusy.value = true
  try {
    const res = await fetchWithAuth('/admin/xhs-dialogues/login-qrcode', { method: 'GET' })
    if (!res.ok) {
      let msg = res.statusText || '获取失败'
      const text = await res.text()
      try {
        const j = JSON.parse(text)
        if (typeof j?.detail === 'string') msg = j.detail
      } catch {
        /* ignore */
      }
      throw new Error(msg)
    }
    const blob = await res.blob()
    qrUrl.value = URL.createObjectURL(blob)
  } catch (e) {
    qrErr.value = e?.message || '获取二维码失败'
  } finally {
    qrBusy.value = false
  }
}

function goBack() {
  router.back()
}

async function loadHealth() {
  try {
    health.value = await getXhsMcpHealth()
  } catch {
    health.value = { reachable: false, base_url: '' }
  }
}

async function loadRuns() {
  try {
    runs.value = await getXhsSyncRuns(15)
  } catch {
    runs.value = []
  }
}

async function loadNotes() {
  listErr.value = ''
  notesLoading.value = true
  try {
    const data = await getAdminXhsNotes(notesSkip.value, notesLimit)
    notes.value = data.items || []
    notesTotal.value = data.total ?? 0
  } catch (e) {
    listErr.value = e?.message || '加载失败'
    notes.value = []
  } finally {
    notesLoading.value = false
  }
}

function notesPrevPage() {
  if (notesSkip.value <= 0) return
  notesSkip.value = Math.max(0, notesSkip.value - notesLimit)
  loadNotes()
}

function notesNextPage() {
  if (notesSkip.value + notesLimit >= notesTotal.value) return
  notesSkip.value += notesLimit
  loadNotes()
}

function buildSyncPayload() {
  let lim = Number(syncForm.value.fetch_limit)
  if (!Number.isFinite(lim) || lim < 1) lim = 1
  if (lim > 100) lim = 100
  const base = {
    fetch_limit: lim,
    time_order: syncForm.value.time_order === 'asc' ? 'asc' : 'desc'
  }
  if (syncForm.value.list_source === 'search') {
    return {
      ...base,
      list_source: 'search',
      search_keywords: (syncForm.value.search_keyword || '').trim(),
      profile_xsec_token: '',
      target_user_id: '',
      target_nickname: null,
      apply_note_title_filter: false
    }
  }
  return {
    ...base,
    list_source: 'profile',
    target_user_id: (syncForm.value.target_user_id || '').trim(),
    profile_xsec_token: (syncForm.value.profile_xsec_token || '').trim(),
    search_keywords: '',
    target_nickname: null
  }
}

function formatRunStats(r) {
  const parts = []
  if (r.notes_list_total != null && r.notes_list_total !== r.notes_fetched) {
    parts.push(`主页 ${r.notes_list_total} 条`)
  }
  parts.push(`本次拉取 ${r.notes_fetched} 条`)
  if (r.fetch_limit_applied != null) parts.push(`拉取上限 ${r.fetch_limit_applied}`)
  parts.push(`新入库 ${r.notes_new}`)
  let s = parts.join(' · ')
  if (r.notes_new === 0 && r.status === 'ok') {
    s += '（本次拉取范围内无未入库笔记）'
  }
  return s
}

async function doSync() {
  if (syncForm.value.list_source === 'search') {
    if (!(syncForm.value.search_keyword || '').trim()) {
      syncMsg.value = '请填写搜索关键词'
      return
    }
  } else {
    const uid = (syncForm.value.target_user_id || '').trim()
    const xsec = (syncForm.value.profile_xsec_token || '').trim()
    if (!uid) {
      syncMsg.value = '请填写小红书 userId'
      return
    }
    if (!xsec) {
      syncMsg.value = '请填写主页 xsec_token'
      return
    }
  }
  syncBusy.value = true
  syncMsg.value = ''
  try {
    const r = await postXhsDialogueSync(buildSyncPayload())
    syncMsg.value = `任务 #${r.id}：${r.status}。${formatRunStats(r)}`
    await loadRuns()
    notesSkip.value = 0
    await loadNotes()
  } catch (e) {
    syncMsg.value = e?.message || '拉取失败'
  } finally {
    syncBusy.value = false
  }
}

async function purgeAllNotes() {
  if (!window.confirm('确定删除库内全部小红书笔记及对话轮次？不可恢复。')) return
  if (!window.confirm('再次确认：将清空所有笔记数据。')) return
  bulkBusy.value = true
  bulkMsg.value = ''
  try {
    const r = await postXhsPurgeAllNotes(true)
    bulkMsg.value = `已删除 ${r.deleted} 条笔记`
    notesSkip.value = 0
    await loadNotes()
  } catch (e) {
    alert(e?.message || '删除失败')
  } finally {
    bulkBusy.value = false
  }
}

async function ocrAllNotes() {
  if (
    !window.confirm(
      '对全部「尚未 ocr_done」的笔记按顺序逐条识别（含 pending_ocr / failed / partial 等）？可能较耗时。'
    )
  )
    return
  bulkBusy.value = true
  bulkMsg.value = ''
  try {
    const r = await postXhsOcrAllNotes()
    bulkMsg.value = r.message || `已处理 ${r.processed} 条`
    await loadNotes()
    if (detailOpen.value && detail.value?.id) {
      await openDetail(detail.value.id)
    }
  } catch (e) {
    alert(e?.message || 'OCR 失败')
  } finally {
    bulkBusy.value = false
  }
}

function ocrButtonLabel(status) {
  if (status === 'pending_ocr') return '执行 OCR'
  return '重试 OCR'
}

async function openDetail(noteDbId) {
  detailOpen.value = true
  detailLoading.value = true
  detailErr.value = ''
  detail.value = null
  try {
    detail.value = await getAdminXhsNote(noteDbId)
  } catch (e) {
    detailErr.value = e?.message || '加载失败'
  } finally {
    detailLoading.value = false
  }
}

function closeDetail() {
  detailOpen.value = false
  detail.value = null
  detailErr.value = ''
}

async function runOcr(id) {
  try {
    ocrBusyById.value = { ...ocrBusyById.value, [id]: true }
    await postXhsRetryOcr(id)
    await loadNotes()
    if (detailOpen.value && detail.value?.id === id) {
      await openDetail(id)
    }
  } catch (e) {
    alert(e?.message || '失败')
  } finally {
    const next = { ...ocrBusyById.value }
    delete next[id]
    ocrBusyById.value = next
  }
}

async function deleteNote(n) {
  if (!window.confirm(`确定删除笔记「${n.title?.slice(0, 40) || n.note_id}」？不可恢复。`)) return
  try {
    await deleteXhsNote(n.id)
    await loadNotes()
    if (!notes.value.length && notesSkip.value > 0) {
      notesSkip.value = Math.max(0, notesSkip.value - notesLimit)
      await loadNotes()
    }
  } catch (e) {
    alert(e?.message || '删除失败')
  }
}

async function deleteRun(id) {
  if (!window.confirm(`确定删除同步任务 #${id}？`)) return
  try {
    await deleteXhsSyncRun(id)
    await loadRuns()
  } catch (e) {
    alert(e?.message || '删除失败')
  }
}

async function toggleHide(n) {
  try {
    await postXhsNoteHidden(n.id, !n.is_hidden)
    n.is_hidden = !n.is_hidden
  } catch (e) {
    alert(e?.message || '失败')
  }
}

onMounted(async () => {
  await loadHealth()
  await loadRuns()
  await loadNotes()
})

onUnmounted(() => {
  revokeQrBlob()
})
</script>

<style scoped>
.admin-main {
  padding-top: 8px;
  padding-bottom: 24px;
}

.ok {
  color: var(--wp-primary);
}

.bad {
  color: var(--wp-error);
}

.wp-btn-sync {
  margin-top: 12px;
  padding: 10px 20px;
  border-radius: 999px;
  border: none;
  background: var(--wp-primary);
  color: var(--wp-on-primary);
  font-weight: 700;
  cursor: pointer;
}

.wp-btn-sync:disabled {
  opacity: 0.55;
}

.wp-btn-ghost {
  margin-top: 10px;
  padding: 8px 16px;
  border-radius: 999px;
  border: 1px solid var(--wp-outline);
  background: transparent;
  color: var(--wp-primary);
  font-weight: 700;
  cursor: pointer;
}

.wp-btn-ghost:disabled {
  opacity: 0.55;
}

.xhs-qr {
  display: block;
  max-width: min(280px, 100%);
  margin-top: 14px;
  border-radius: var(--wp-radius-lg);
  border: 1px solid var(--wp-outline-variant);
}

.qr-err {
  margin-top: 10px;
  font-size: 13px;
}

.qr-hint {
  margin-top: 14px;
  line-height: 1.45;
}

.sync-msg {
  margin-top: 10px;
  font-size: 13px;
  color: var(--wp-on-surface-variant);
}

.sync-form {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-width: 420px;
}

.sync-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
  font-size: 13px;
}

.sync-field-row {
  flex-direction: row;
  flex-wrap: wrap;
  align-items: flex-start;
  gap: 10px;
}

.sync-radio-group {
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 13px;
  font-weight: 600;
}

.sync-radio {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  cursor: pointer;
  font-weight: 600;
}

.sync-radio input {
  margin-top: 3px;
}

.sync-mode-hint {
  margin: -4px 0 8px;
  line-height: 1.45;
}

.sync-label {
  font-weight: 700;
  color: var(--wp-on-surface-variant);
}

.sync-input,
.sync-select {
  padding: 8px 12px;
  border-radius: var(--wp-radius-lg);
  border: 1px solid var(--wp-outline-variant);
  background: var(--wp-surface);
  font-size: 14px;
}

.sync-textarea {
  resize: vertical;
  min-height: 52px;
  font-family: ui-monospace, monospace;
  font-size: 12px;
  line-height: 1.4;
}

.sync-input-narrow {
  max-width: 96px;
}

.sync-inline-hint {
  margin-left: 8px;
}

.note-list-toolbar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 12px;
}

.danger-ghost {
  border-color: rgba(185, 28, 28, 0.45);
  color: var(--wp-error);
}

.linkish-del {
  color: var(--wp-error);
}

.dlg-badge.st-pending_ocr {
  background: rgba(180, 83, 9, 0.15);
  color: #b45309;
}

.run-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.run-li {
  padding: 10px 0;
  border-bottom: 1px solid var(--wp-outline-variant);
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
}

.run-err {
  width: 100%;
  font-size: 12px;
  color: var(--wp-error);
}

.run-stats {
  line-height: 1.45;
}

.run-st.run-ok {
  color: var(--wp-primary);
  font-weight: 700;
}

.note-admin-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.note-admin-li {
  padding: 14px 0;
  border-bottom: 1px solid var(--wp-outline-variant);
}

.note-admin-actions {
  margin-top: 8px;
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  align-items: center;
}

.linkish {
  border: none;
  background: none;
  color: var(--wp-primary);
  font-weight: 600;
  cursor: pointer;
  padding: 0;
  font-size: 13px;
}

.linkish:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.note-list-hint {
  margin: 0 0 10px;
}

.note-pager {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 12px;
  margin-top: 16px;
  flex-wrap: wrap;
}

.note-pager button {
  padding: 8px 14px;
  border-radius: var(--wp-radius-lg);
  border: 1px solid var(--wp-outline);
  background: var(--wp-surface);
  font-weight: 600;
}

.note-pager button:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

.detail-ocr-toast {
  margin: 0 0 12px;
  padding: 10px 12px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-primary-soft);
  color: var(--wp-primary);
  font-weight: 700;
  font-size: 14px;
}

.note-err {
  font-size: 12px;
  color: var(--wp-error);
  margin-top: 6px;
}

.dlg-badge {
  font-size: 10px;
  font-weight: 700;
  padding: 4px 8px;
  border-radius: 999px;
  background: var(--wp-surface-high);
}

.admin-err {
  color: var(--wp-error);
  font-size: 14px;
}

code {
  font-size: 12px;
  word-break: break-all;
}

.detail-mask {
  position: fixed;
  inset: 0;
  z-index: 2000;
  background: rgba(0, 0, 0, 0.45);
  display: flex;
  align-items: flex-end;
  justify-content: center;
  padding: 0;
  box-sizing: border-box;
}

@media (min-width: 600px) {
  .detail-mask {
    align-items: center;
    padding: 24px;
  }
}

.detail-panel {
  width: 100%;
  max-width: 520px;
  max-height: min(92vh, 720px);
  background: var(--wp-surface);
  border-radius: var(--wp-radius-xl) var(--wp-radius-xl) 0 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  border: 1px solid var(--wp-outline-variant);
}

@media (min-width: 600px) {
  .detail-panel {
    border-radius: var(--wp-radius-xl);
    max-height: 85vh;
  }
}

.detail-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 12px;
  padding: 14px 16px;
  border-bottom: 1px solid var(--wp-outline-variant);
  flex-shrink: 0;
}

.detail-title {
  margin: 0;
  font-size: var(--text-subheading);
  line-height: 1.35;
  flex: 1;
  min-width: 0;
}

.detail-close {
  flex-shrink: 0;
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid var(--wp-outline);
  background: var(--wp-surface);
  font-weight: 700;
  cursor: pointer;
}

.detail-loading {
  padding: 24px 16px;
  text-align: center;
}

.detail-body {
  padding: 12px 16px 24px;
  overflow-y: auto;
  -webkit-overflow-scrolling: touch;
}

.detail-meta {
  margin: 0 0 10px;
  line-height: 1.5;
}

.detail-body > .detail-ocr-toast + .detail-meta {
  margin-top: 0;
}

.detail-block {
  margin-top: 16px;
}

.detail-h4 {
  margin: 0 0 8px;
  font-size: var(--text-body);
  font-weight: 800;
  color: var(--wp-primary);
}

.detail-desc {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-family: inherit;
  font-size: 14px;
  line-height: 1.55;
  color: var(--wp-on-surface);
}

.detail-img-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.detail-img-wrap {
  display: block;
  border-radius: var(--wp-radius-lg);
  overflow: hidden;
  border: 1px solid var(--wp-outline-variant);
  aspect-ratio: 3 / 4;
  background: var(--wp-surface-low);
}

.detail-img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}

.detail-turns {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.detail-turn {
  padding: 10px 12px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
  border: 1px solid var(--wp-outline-variant);
}

.detail-turn p {
  margin: 6px 0 0;
  font-size: 14px;
  line-height: 1.45;
}

.turn-en {
  font-size: 13px;
}

.ocr-block {
  margin-bottom: 12px;
  padding: 10px;
  border-radius: var(--wp-radius-lg);
  background: var(--wp-surface-low);
}

.ocr-idx {
  margin: 0 0 6px;
}

.ocr-text {
  margin: 0;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 12px;
  line-height: 1.45;
  max-height: 200px;
  overflow-y: auto;
}
</style>
