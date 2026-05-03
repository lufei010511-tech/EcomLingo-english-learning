<template>
  <div class="dialogues page-shell">
    <AppTopBar title="对话详情" :nickname="nickname" />
    <main class="dlg-main">
      <div v-if="loading" class="wp-center wp-muted">加载中…</div>
      <div v-else-if="err" class="admin-err editorial-shadow">{{ err }}</div>
      <DialogueNoteView v-else-if="note" :note="note" />
    </main>
    <AppBottomNav />
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { useUserStore } from '../store/user'
import { getDialogueNote } from '../api/dialogues'
import AppTopBar from '../components/AppTopBar.vue'
import AppBottomNav from '../components/AppBottomNav.vue'
import DialogueNoteView from '../components/DialogueNoteView.vue'

const route = useRoute()
const userStore = useUserStore()
const nickname = computed(() => userStore.nickname || '同学')

const loading = ref(true)
const err = ref('')
const note = ref(null)

async function load() {
  const id = Number(route.params.id)
  if (!Number.isFinite(id)) {
    err.value = '无效 ID'
    loading.value = false
    return
  }
  loading.value = true
  err.value = ''
  try {
    note.value = await getDialogueNote(id)
  } catch (e) {
    err.value = e?.message || '加载失败'
    note.value = null
  } finally {
    loading.value = false
  }
}

onMounted(load)
watch(() => route.params.id, load)
</script>

<style scoped>
.dlg-main {
  padding-top: 8px;
  padding-bottom: calc(var(--wp-tab-h) + var(--safe-bottom) + 24px);
}

.admin-err {
  padding: 12px;
  border-radius: var(--wp-radius-lg);
  color: var(--wp-error);
}
</style>
