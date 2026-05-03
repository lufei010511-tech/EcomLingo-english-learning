<template>
  <header class="wp-topbar">
    <div class="wp-topbar-left">
      <button
        v-if="showBack"
        type="button"
        class="wp-icon-btn"
        aria-label="返回"
        @click="$emit('back')"
      >
        <span class="material-symbols-outlined">{{ backIcon }}</span>
      </button>
      <div class="wp-brand-wrap" :class="{ 'wp-brand-wrap--home': !showBack }">
        <span class="wp-brand-logo-mark" aria-hidden="true">
          <AppBrandLogo />
        </span>
        <h1 class="wp-brand">{{ title }}</h1>
      </div>
    </div>
    <div class="wp-topbar-right">
      <div v-if="$slots.actions" class="wp-topbar-actions">
        <slot name="actions" />
      </div>
      <button type="button" class="wp-avatar-btn" aria-label="我的" @click="goMe">
        <div class="wp-avatar" :title="nickname">{{ initial }}</div>
      </button>
    </div>
  </header>
</template>

<script setup>
import { computed } from 'vue'
import { useRouter } from 'vue-router'
import { APP_NAME } from '../constants/branding'
import AppBrandLogo from './AppBrandLogo.vue'

const props = defineProps({
  title: { type: String, default: APP_NAME },
  showBack: { type: Boolean, default: false },
  backIcon: { type: String, default: 'arrow_back' },
  nickname: { type: String, default: '' }
})

defineEmits(['back'])

const router = useRouter()
const initial = computed(() => {
  const n = (props.nickname || '学').trim()
  return n.slice(0, 1).toUpperCase()
})

function goMe() {
  router.push('/me')
}
</script>
