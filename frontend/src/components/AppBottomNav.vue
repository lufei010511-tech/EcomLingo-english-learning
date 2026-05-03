<template>
  <div class="wp-bottom-nav-outer">
    <nav class="wp-bottom-nav" aria-label="主导航">
    <router-link
      to="/"
      class="wp-nav-item"
      :class="{ 'is-active': tab === 'study' }"
    >
      <span class="material-symbols-outlined" :style="fill(tab === 'study')">menu_book</span>
      <span class="wp-nav-label">词汇</span>
    </router-link>
    <router-link
      to="/speaking"
      class="wp-nav-item"
      :class="{ 'is-active': tab === 'practice' }"
    >
      <span class="material-symbols-outlined" :style="fill(tab === 'practice')">mic</span>
      <span class="wp-nav-label">听说</span>
    </router-link>
    <router-link
      to="/dialogues"
      class="wp-nav-item"
      :class="{ 'is-active': tab === 'dialogues' }"
    >
      <span class="material-symbols-outlined" :style="fill(tab === 'dialogues')">forum</span>
      <span class="wp-nav-label">对话</span>
    </router-link>
    <router-link
      to="/me"
      class="wp-nav-item"
      :class="{ 'is-active': tab === 'me' }"
    >
      <span class="material-symbols-outlined" :style="fill(tab === 'me')">person</span>
      <span class="wp-nav-label">我的</span>
    </router-link>
    </nav>
  </div>
</template>

<script setup>
import { useRoute } from 'vue-router'
import { computed } from 'vue'

const route = useRoute()

const tab = computed(() => {
  const p = route.path
  if (p === '/' || p === '/summary') return 'study'
  if (p.startsWith('/speaking')) return 'practice'
  if (p.startsWith('/dialogues')) return 'dialogues'
  if (p.startsWith('/me')) return 'me'
  return 'study'
})

function fill(on) {
  return on ? { fontVariationSettings: "'FILL' 1" } : {}
}
</script>
