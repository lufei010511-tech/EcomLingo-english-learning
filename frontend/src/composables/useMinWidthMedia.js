import { ref, onMounted, onUnmounted } from 'vue'

/** 与 global.css 中 PC 侧栏断点一致（min-width: 960px） */
function readMatch(minPx) {
  return typeof window !== 'undefined' && window.matchMedia(`(min-width: ${minPx}px)`).matches
}

export function useMinWidthMedia(minPx) {
  const matches = ref(readMatch(minPx))
  let mq
  let onChange
  onMounted(() => {
    mq = window.matchMedia(`(min-width: ${minPx}px)`)
    onChange = () => {
      matches.value = mq.matches
    }
    onChange()
    mq.addEventListener('change', onChange)
  })
  onUnmounted(() => {
    if (mq && onChange) mq.removeEventListener('change', onChange)
  })
  return matches
}
