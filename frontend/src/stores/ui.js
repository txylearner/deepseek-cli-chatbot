/** 界面状态：主题与侧栏开合。与业务数据分开，避免 store 越养越大。 */

import { computed, ref, watch } from 'vue'
import { defineStore } from 'pinia'

const STORAGE_KEY = 'chat-ui-theme'

function initialTheme() {
  const requested = new URLSearchParams(location.search).get('theme')
  if (requested === 'light' || requested === 'dark') return requested
  const stored = localStorage.getItem(STORAGE_KEY)
  return stored === 'light' ? 'light' : 'dark'
}

export const useUiStore = defineStore('ui', () => {
  const theme = ref(initialTheme())
  const sidebarOpen = ref(false)
  const isDark = computed(() => theme.value === 'dark')

  watch(
    theme,
    (value) => {
      localStorage.setItem(STORAGE_KEY, value)
      document.documentElement.dataset.theme = value
    },
    { immediate: true },
  )

  function toggleTheme() {
    theme.value = isDark.value ? 'light' : 'dark'
  }

  function toggleSidebar(open) {
    sidebarOpen.value = typeof open === 'boolean' ? open : !sidebarOpen.value
  }

  return { theme, isDark, sidebarOpen, toggleTheme, toggleSidebar }
})
