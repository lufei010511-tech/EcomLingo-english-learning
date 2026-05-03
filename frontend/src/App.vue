<template>
  <div class="app">
    <AppDesktopSidebar v-if="showAppChrome" />
    <div class="app-main" :class="{ 'app-main--with-sidebar': showAppChrome }">
      <RouterView v-slot="{ Component }">
        <Transition name="fade" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import AppDesktopSidebar from './components/AppDesktopSidebar.vue'

const route = useRoute()
/** 登录页不显示桌面侧栏；其余已登录可访问页显示（由路由守卫保证） */
const showAppChrome = computed(() => route.meta.public !== true)
</script>

<style scoped>
.app {
  min-height: 100vh;
}

.app-main {
  min-height: 100dvh;
}
.fade-enter-active,
.fade-leave-active {
  transition:
    opacity 0.22s ease,
    transform 0.22s ease;
}
.fade-enter-from,
.fade-leave-to {
  opacity: 0;
  transform: translateY(6px);
}
@media (prefers-reduced-motion: reduce) {
  .fade-enter-active,
  .fade-leave-active {
    transition: opacity 0.15s ease;
  }
  .fade-enter-from,
  .fade-leave-to {
    transform: none;
  }
}
</style>
