<template>
  <div class="dialogues page-shell dlg-page--with-next">
    <AppTopBar title="对话" :nickname="nickname" />
    <main class="dlg-main">
      <p class="wp-muted sm dlg-intro">
        内容来自小红书图文笔记（管理员识别后展示）；仅供学习参考，版权归原博主所有。每次展示一篇，点「下一个」将本篇标记为已学完。
      </p>
      <div v-if="loading" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="err" class="admin-err editorial-shadow">{{ err }}</div>
      <template v-else-if="allDone">
        <div class="dlg-done editorial-shadow">
          <template v-if="meta.total_eligible === 0">
            <p class="dlg-done-title">暂无可学对话</p>
            <p class="wp-muted sm">请管理员同步小红书笔记并完成识别（OCR）后再来。</p>
          </template>
          <template v-else>
            <p class="dlg-done-title">🎉 本轮已全部学完</p>
            <p class="wp-muted sm">
              共 {{ meta.total_eligible }} 篇已全部标记为已学完。有新笔记同步后可继续学习。
            </p>
          </template>
          <router-link to="/me" class="dlg-link-me wp-muted sm">返回「我的」</router-link>
        </div>
      </template>
      <template v-else-if="note">
        <p class="dlg-progress wp-muted sm">
          进度：已学 {{ meta.learned_count }} / {{ meta.total_eligible }} · 未学剩余约
          {{ meta.remaining_count }} 篇（含当前篇）
        </p>
        <DialogueNoteView :key="note.id" :note="note" />
        <div class="dlg-next-bar editorial-shadow">
          <button
            type="button"
            class="next-btn next-btn-primary"
            :disabled="nextBusy"
            @click="completeAndNext"
          >
            {{ nextBusy ? '保存中…' : '下一个（本篇已学完）' }}
          </button>
        </div>
      </template>
      <p v-else class="wp-muted wp-center">暂无可学对话，请管理员同步并完成 OCR。</p>
    </main>
    <AppBottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { useUserStore } from '../store/user'
import { getDialogueStudyNext, postDialogueStudyComplete } from '../api/dialogues'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'
import DialogueNoteView from '../components/DialogueNoteView.vue'

const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const loading = ref(true)
const err = ref('')
const note = ref(null)
const allDone = ref(false)
const meta = ref({
  total_eligible: 0,
  learned_count: 0,
  remaining_count: 0
})
const nextBusy = ref(false)

async function loadNext() {
  loading.value = true
  err.value = ''
  try {
    const data = await getDialogueStudyNext()
    meta.value = {
      total_eligible: data.total_eligible ?? 0,
      learned_count: data.learned_count ?? 0,
      remaining_count: data.remaining_count ?? 0
    }
    if (data.all_done || !data.note) {
      note.value = null
      allDone.value = true
    } else {
      allDone.value = false
      note.value = data.note
    }
  } catch (e) {
    err.value = e?.message || '加载失败'
    note.value = null
    allDone.value = false
  } finally {
    loading.value = false
  }
}

async function completeAndNext() {
  if (!note.value?.id || nextBusy.value) return
  nextBusy.value = true
  err.value = ''
  try {
    await postDialogueStudyComplete(note.value.id)
    await loadNext()
  } catch (e) {
    err.value = e?.message || '标记失败'
  } finally {
    nextBusy.value = false
  }
}

onMounted(loadNext)
</script>

<style scoped>
.dlg-main {
  padding-top: 8px;
  /* 移动：步骤条在文档流内，仅给底部「下一个」sticky + Tab 留白 */
  padding-bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + var(--wp-above-bottom-nav-gap) + 120px);
}

.dlg-intro {
  margin-bottom: 16px;
  line-height: 1.5;
}

.dlg-progress {
  margin: 0 0 12px;
  font-weight: 600;
}

.dlg-done {
  padding: 20px 16px;
  border-radius: var(--wp-radius-xl);
  border: 1px solid var(--wp-outline-variant);
  text-align: center;
}

.dlg-done-title {
  font-size: var(--text-subheading);
  font-weight: 800;
  margin: 0 0 10px;
}

.dlg-link-me {
  display: inline-block;
  margin-top: 12px;
}

.dlg-next-bar {
  position: sticky;
  bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + var(--wp-above-bottom-nav-gap) + 8px);
  margin-top: 20px;
  padding: 12px 0;
  z-index: 20;
  background: transparent;
  border: none;
  border-radius: var(--wp-radius-xl);
  box-shadow: none;
}

.dlg-next-bar.editorial-shadow {
  box-shadow: none;
}

.next-btn {
  width: 100%;
  padding: 14px 18px;
  border-radius: 999px;
  font-weight: 800;
  font-size: 15px;
  cursor: pointer;
  border: 2px solid var(--wp-primary);
  background: transparent;
  color: var(--wp-primary);
}

.next-btn-primary {
  background: transparent;
  color: var(--wp-primary);
}

.next-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
  border-color: var(--wp-outline-variant);
  color: var(--wp-outline);
  background: transparent;
}

@media (min-width: 960px) {
  .dlg-main {
    padding-bottom: calc(28px + 180px);
  }

  .dlg-next-bar {
    bottom: 28px;
  }
}

/* PC 列表：步骤条与「下一个」双 sticky，步骤条叠在上层 */
@media (min-width: 960px) {
  .dlg-page--with-next :deep(.dlg-phase-bar) {
    bottom: calc(28px + var(--dlg-next-bar-stack) + 10px);
  }
}

.admin-err {
  padding: 12px;
  border-radius: var(--wp-radius-lg);
  color: var(--wp-error);
  font-size: 14px;
}
</style>
