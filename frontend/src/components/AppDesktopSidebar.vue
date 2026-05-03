<template>
  <aside class="app-desktop-sidebar" aria-label="主导航">
    <router-link to="/" class="app-desktop-sidebar__brand">
      <span class="app-desktop-sidebar__logo" aria-hidden="true">
        <AppBrandLogo />
      </span>
      <span class="app-desktop-sidebar__title">{{ APP_NAME }}</span>
    </router-link>
    <nav class="app-desktop-sidebar__nav">
      <router-link
        to="/"
        class="app-desktop-sidebar__link"
        :class="{ 'is-active': tab === 'study' }"
      >
        <span class="material-symbols-outlined" :style="fill(tab === 'study')">menu_book</span>
        <span>词汇</span>
      </router-link>
      <router-link
        to="/speaking"
        class="app-desktop-sidebar__link"
        :class="{ 'is-active': tab === 'practice' }"
      >
        <span class="material-symbols-outlined" :style="fill(tab === 'practice')">mic</span>
        <span>听说</span>
      </router-link>
      <router-link
        to="/dialogues"
        class="app-desktop-sidebar__link"
        :class="{ 'is-active': tab === 'dialogues' }"
      >
        <span class="material-symbols-outlined" :style="fill(tab === 'dialogues')">forum</span>
        <span>对话</span>
      </router-link>
      <router-link to="/me" class="app-desktop-sidebar__link" :class="{ 'is-active': tab === 'me' }">
        <span class="material-symbols-outlined" :style="fill(tab === 'me')">person</span>
        <span>我的</span>
      </router-link>
    </nav>
    <div class="app-desktop-sidebar__footer">
      <router-link to="/plan" class="app-desktop-sidebar__sub">学习计划</router-link>
      <router-link to="/exam" class="app-desktop-sidebar__sub">阶段性自测</router-link>
    </div>
  </aside>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { APP_NAME } from '../constants/branding'
import AppBrandLogo from './AppBrandLogo.vue'

const route = useRoute()

const tab = computed(() => {
  const p = route.path
  if (p === '/' || p === '/summary') return 'study'
  if (p.startsWith('/speaking')) return 'practice'
  if (p.startsWith('/dialogues')) return 'dialogues'
  if (p.startsWith('/me')) return 'me'
  return ''
})

function fill(on) {
  return on ? { fontVariationSettings: "'FILL' 1" } : {}
}
</script>

<style scoped>
.app-desktop-sidebar__brand {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px 18px 24px;
  border-bottom: 1px solid rgba(191, 201, 195, 0.35);
  color: var(--wp-primary-ink);
  text-decoration: none;
  transition: background 0.15s;
}

.app-desktop-sidebar__brand:hover {
  background: rgba(6, 78, 59, 0.04);
}

.app-desktop-sidebar__logo {
  width: 36px;
  height: 36px;
  flex-shrink: 0;
}

.app-desktop-sidebar__title {
  font-family: var(--font-app);
  font-size: 1rem;
  font-weight: 800;
  letter-spacing: -0.02em;
  line-height: 1.25;
}

.app-desktop-sidebar__nav {
  display: flex;
  flex-direction: column;
  gap: 6px;
  padding: 16px 12px;
  flex: 1;
}

.app-desktop-sidebar__link {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 14px;
  border-radius: var(--wp-radius-lg);
  font-size: var(--text-body);
  font-weight: 700;
  color: rgba(0, 53, 39, 0.72);
  text-decoration: none;
  transition:
    background 0.15s,
    color 0.15s;
}

.app-desktop-sidebar__link:hover {
  background: rgba(6, 78, 59, 0.06);
  color: var(--wp-primary-ink);
}

.app-desktop-sidebar__link.is-active {
  background: linear-gradient(145deg, var(--wp-primary), #0a6b52);
  color: #fff;
  box-shadow: 0 4px 16px rgba(6, 78, 59, 0.26);
}

.app-desktop-sidebar__link .material-symbols-outlined {
  font-size: 22px;
}

.app-desktop-sidebar__footer {
  padding: 12px 16px 20px;
  border-top: 1px solid rgba(191, 201, 195, 0.3);
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.app-desktop-sidebar__sub {
  font-size: var(--text-caption);
  font-weight: 600;
  color: var(--wp-on-surface-variant);
  padding: 8px 10px;
  border-radius: 8px;
  text-decoration: none;
}

.app-desktop-sidebar__sub:hover {
  background: rgba(6, 78, 59, 0.06);
  color: var(--wp-primary);
}
</style>
