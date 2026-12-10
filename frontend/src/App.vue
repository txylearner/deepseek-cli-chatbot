<script setup>
import { computed } from 'vue'
import { RouterLink, RouterView } from 'vue-router'
import { darkTheme, NConfigProvider, NMessageProvider } from 'naive-ui'
import { Moon, Sparkles, Sun } from 'lucide-vue-next'

import { createThemeOverrides } from './theme'
import { useUiStore } from './stores/ui'

const ui = useUiStore()
const themeOverrides = computed(() => createThemeOverrides(ui.isDark))
</script>

<template>
  <n-config-provider :theme="ui.isDark ? darkTheme : null" :theme-overrides="themeOverrides">
    <n-message-provider :max="2" placement="top-right">
      <div class="app">
        <nav class="topnav">
          <router-link to="/chat" class="brand">
            <span class="brand-mark"><Sparkles :size="15" /></span>
            <span class="brand-text">DeepSeek Agent</span>
          </router-link>

          <div class="nav-links">
            <router-link to="/chat" class="nav-link" active-class="active">聊天</router-link>
            <router-link to="/about" class="nav-link" active-class="active">会话</router-link>
          </div>

          <span class="nav-spacer" />
          <span class="nav-tag">Vue 3 · Router · Pinia</span>
          <button
            class="icon-btn"
            :aria-label="ui.isDark ? '切换到浅色' : '切换到深色'"
            @click="ui.toggleTheme()"
          >
            <Sun v-if="ui.isDark" :size="16" />
            <Moon v-else :size="16" />
          </button>
        </nav>

        <main class="page">
          <router-view />
        </main>
      </div>
    </n-message-provider>
  </n-config-provider>
</template>

<style scoped>
.app {
  position: relative;
  z-index: 1;
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}

.topnav {
  display: flex;
  align-items: center;
  gap: 14px;
  flex: 0 0 auto;
  height: 56px;
  padding: 0 20px;
  border-bottom: 1px solid var(--border);
  background: rgba(8, 10, 16, 0.55);
  backdrop-filter: blur(14px);
}

html[data-theme='light'] .topnav {
  background: rgba(255, 255, 255, 0.72);
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 9px;
  color: var(--text);
  text-decoration: none;
}

.brand-mark {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 10px;
  color: #fff;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 8px 20px var(--accent-glow);
}

.brand-text {
  font-size: 13px;
  font-weight: 650;
  letter-spacing: -0.01em;
}

.nav-links {
  display: flex;
  gap: 4px;
  margin-left: 6px;
}

.nav-link {
  padding: 6px 12px;
  border-radius: 9px;
  font-size: 12.5px;
  color: var(--text-2);
  text-decoration: none;
  transition: background-color 0.15s ease, color 0.15s ease;
}

.nav-link:hover {
  background: var(--panel-2);
  color: var(--text);
}

.nav-link.active {
  color: var(--text);
  background: var(--accent-soft);
}

.nav-spacer {
  flex: 1;
}

.nav-tag {
  font-size: 10.5px;
  color: var(--text-3);
}

.page {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  position: relative;
}

@media (max-width: 640px) {
  .nav-tag {
    display: none;
  }
  .topnav {
    padding: 0 12px;
    gap: 8px;
  }
}
</style>
