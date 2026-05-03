<template>
  <div class="dnv-root">
    <p v-if="sceneCount > 1" class="dlg-scene-badge wp-muted sm">
      场景 {{ sceneIndex + 1 }} / {{ sceneCount }} · 本段 {{ currentTurns.length }} 轮
    </p>
    <p v-else-if="contentTurns.length" class="dlg-scene-badge wp-muted sm">共 {{ contentTurns.length }} 轮对话</p>
    <p v-else-if="(note.turns || []).length" class="wp-muted sm dlg-empty-hint">
      本笔记台词里未识别到对话轮次（推广文案已隐藏）。可在管理端检查 OCR 结果。
    </p>
    <p v-else class="wp-muted sm dlg-empty-hint">暂无对话内容，请先完成同步与 OCR。</p>
    <p v-if="currentTurns.length" class="phase-tip wp-muted sm">
      <template v-if="phase === 0">第 1 步：先通读本场景中文台词</template>
      <template v-else-if="phase === 1">第 2 步：查看英文</template>
      <template v-else>第 3 步：中英文对照复习</template>
    </p>
    <section class="dlg-turns">
      <div v-for="t in currentTurns" :key="t.turn_index" class="dlg-turn editorial-shadow">
        <div class="dlg-sp">{{ t.speaker || '—' }}</div>
        <p v-if="phase !== 1 && t.text_zh" class="dlg-zh" lang="zh-CN">{{ t.text_zh }}</p>
        <p v-if="phase !== 0 && t.text_en" class="dlg-en">{{ t.text_en }}</p>
      </div>
    </section>
    <div v-if="sceneCount > 1" class="dlg-scene-nav editorial-shadow">
      <button
        type="button"
        class="phase-btn phase-btn-ghost"
        :disabled="sceneIndex <= 0"
        @click="prevScene"
      >
        上一场景
      </button>
      <button
        type="button"
        class="phase-btn phase-btn-primary"
        :disabled="sceneIndex >= sceneCount - 1"
        @click="nextScene"
      >
        下一场景
      </button>
    </div>
    <div v-if="currentTurns.length" class="dlg-phase-bar editorial-shadow">
      <template v-if="phase === 0">
        <button type="button" class="phase-btn phase-btn-primary" @click="phase = 1">查看英文</button>
      </template>
      <template v-else-if="phase === 1">
        <button type="button" class="phase-btn phase-btn-ghost" @click="phase = 0">返回只看中文</button>
        <button type="button" class="phase-btn phase-btn-primary" @click="phase = 2">中英文对照</button>
      </template>
      <template v-else>
        <button type="button" class="phase-btn phase-btn-ghost" @click="phase = 0">只看中文</button>
        <button type="button" class="phase-btn phase-btn-ghost" @click="phase = 1">只看英文</button>
      </template>
    </div>
  </div>
</template>

<script setup>
import { computed, ref, watch } from 'vue'

const props = defineProps({
  note: { type: Object, required: true }
})

const phase = ref(0)
const sceneIndex = ref(0)

watch(
  () => props.note?.id,
  () => {
    phase.value = 0
    sceneIndex.value = 0
  }
)

function isPromoTurn(t) {
  const z = `${t.text_zh || ''}${t.text_en || ''}`
  const hashes = (z.match(/#/g) || []).length
  const topicMarks = (z.match(/\[话题\]/g) || []).length
  if (topicMarks >= 2 || hashes >= 3) return true
  if (
    /打卡来啦|职场英语.*打卡|评论区一起|期待听见你的声音|点个关注|私信我|加微信/i.test(z) &&
    (hashes >= 1 || topicMarks >= 1)
  ) {
    return true
  }
  return false
}

function isSceneBreakTurn(t) {
  const zh = (t.text_zh || '').trim()
  const sp = (t.speaker || '').trim()
  if (
    /^(场景|情景|Situation|Scenario|PART\s*\d|Dialogue\s*\d|第[一二三四五六七八九十0-9]+(场景|段|幕))/i.test(zh)
  ) {
    return true
  }
  if (/^(场景|情景)/i.test(sp)) return true
  return false
}

function splitIntoScenes(turns) {
  if (!turns.length) return []
  const scenes = []
  let cur = []
  for (const t of turns) {
    if (cur.length && isSceneBreakTurn(t)) {
      scenes.push(cur)
      cur = []
    }
    cur.push(t)
  }
  if (cur.length) scenes.push(cur)
  const CHUNK = 6
  if (scenes.length === 1 && turns.length > CHUNK) {
    const chunked = []
    for (let i = 0; i < turns.length; i += CHUNK) {
      chunked.push(turns.slice(i, i + CHUNK))
    }
    return chunked
  }
  return scenes.length ? scenes : [turns]
}

const contentTurns = computed(() => {
  const raw = props.note?.turns || []
  return raw.filter((t) => !isPromoTurn(t))
})

const scenes = computed(() => splitIntoScenes(contentTurns.value))
const sceneCount = computed(() => scenes.value.length)

const currentTurns = computed(() => {
  const list = scenes.value
  if (!list.length) return []
  const i = Math.min(Math.max(0, sceneIndex.value), list.length - 1)
  return list[i] || []
})

function prevScene() {
  if (sceneIndex.value > 0) sceneIndex.value -= 1
}

function nextScene() {
  if (sceneIndex.value < sceneCount.value - 1) sceneIndex.value += 1
}
</script>

<style scoped>
.dnv-root {
  min-height: 40px;
}

.dlg-empty-hint {
  margin: 12px 0;
  line-height: 1.5;
}

.dlg-scene-badge {
  margin: 0 0 8px;
  font-weight: 600;
}

.dlg-turns {
  margin-top: 12px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}

.dlg-turn {
  padding: 14px 16px;
  border-radius: var(--wp-radius-xl);
  border: 1px solid var(--wp-outline-variant);
}

.dlg-sp {
  font-size: var(--text-overline);
  font-weight: 800;
  letter-spacing: 0.08em;
  color: var(--wp-primary);
  margin-bottom: 8px;
}

.dlg-zh {
  margin: 0 0 8px;
  font-size: var(--text-body);
  line-height: 1.5;
}

.dlg-en {
  margin: 0;
  font-size: var(--text-body);
  line-height: 1.45;
  color: var(--wp-on-surface-variant);
}

.phase-tip {
  margin: 4px 0 0;
  font-weight: 600;
}

.dlg-scene-nav {
  margin-top: 16px;
  padding: 12px 0;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--wp-radius-xl);
}

.dlg-scene-nav .phase-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

/* 移动端：随文档流排在对话轮次下方，避免 sticky 与卡片白底叠层导致按钮被裁切/遮挡 */
.dlg-phase-bar {
  position: relative;
  margin-top: 20px;
  margin-bottom: 4px;
  padding: 12px 0;
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  justify-content: center;
  background: transparent;
  border: none;
  border-radius: var(--wp-radius-xl);
  z-index: 1;
  box-shadow: none;
}

.phase-btn {
  padding: 10px 18px;
  border-radius: 999px;
  font-weight: 700;
  font-size: 14px;
  cursor: pointer;
  border: 2px solid var(--wp-primary);
  background: transparent;
  color: var(--wp-primary);
}

.phase-btn-primary {
  background: transparent;
  color: var(--wp-primary);
  border: 2px solid var(--wp-primary);
}

.phase-btn-ghost {
  background: transparent;
  color: var(--wp-primary);
  border: 2px solid rgba(6, 78, 59, 0.45);
}

.phase-btn:disabled {
  border-color: var(--wp-outline-variant);
  color: var(--wp-outline);
  background: transparent;
}

.dlg-scene-nav.editorial-shadow {
  box-shadow: none;
}

@media (min-width: 960px) {
  .dlg-phase-bar {
    position: sticky;
    /* 详情页：贴近主区底缘；列表页带「下一个」时由父级 :deep 提高 bottom */
    bottom: 28px;
    margin-top: 16px;
    margin-bottom: 0;
    z-index: 25;
  }
}
</style>
