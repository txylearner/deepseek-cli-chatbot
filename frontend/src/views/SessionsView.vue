<script setup>
import { computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { NButton, NEmpty, NPopconfirm } from 'naive-ui'
import { MessageSquare, Plus, Trash2 } from 'lucide-vue-next'

import { useChatStore } from '@/stores/chat'
import { formatRelative } from '@/utils/format'

const chat = useChatStore()
const router = useRouter()
const sessions = computed(() => chat.sessions)

onMounted(() => chat.loadSessions())

function open(id) {
  router.push({ name: 'chat', params: { sessionId: id } })
}

async function create() {
  const id = chat.newSession()
  await router.push({ name: 'chat', params: { sessionId: id } })
}

async function remove(id) {
  await chat.removeSession(id)
}
</script>

<template>
  <div class="sessions">
    <div class="inner">
      <header class="head">
        <div>
          <h1>会话管理</h1>
          <p>共 {{ sessions.length }} 个会话。打开后继续对话；删除会连同历史消息一起删除。</p>
        </div>
        <n-button type="primary" @click="create">
          <template #icon><Plus :size="15" /></template>
          新建会话
        </n-button>
      </header>

      <n-empty v-if="!sessions.length && !chat.loading" description="还没有会话，先创建一个" class="empty">
        <template #extra>
          <n-button size="small" @click="create">新建会话</n-button>
        </template>
      </n-empty>

      <div v-else class="grid">
        <article v-for="item in sessions" :key="item.id" class="card" @click="open(item.id)">
          <div class="card-top">
            <span class="avatar"><MessageSquare :size="15" /></span>
            <span class="count">{{ item.messageCount }} 条消息</span>
          </div>
          <h2 class="title">{{ item.title }}</h2>
          <p class="meta">最近更新：{{ formatRelative(item.updatedAt) || '—' }}</p>
          <div class="actions" @click.stop>
            <n-button size="small" @click="open(item.id)">打开</n-button>
            <n-popconfirm @positive-click="remove(item.id)">
              <template #trigger>
                <n-button size="small" quaternary type="error">
                  <template #icon><Trash2 :size="14" /></template>
                  删除
                </n-button>
              </template>
              删除后聊天记录不可恢复，确定吗？
            </n-popconfirm>
          </div>
        </article>
      </div>

      <footer class="about">
        <strong>关于</strong>
        <span>会话数据存在后端 SQLite；本页由 Vue Router + Pinia 驱动，接口统一走 /api，刷新不会丢。</span>
      </footer>
    </div>
  </div>
</template>

<style scoped>
.sessions {
  flex: 1;
  min-height: 0;
  overflow-y: auto;
  padding: 30px 24px 40px;
}

.inner {
  max-width: 920px;
  margin: 0 auto;
}

.head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  margin-bottom: 22px;
}

.head h1 {
  font-size: 19px;
  font-weight: 650;
  letter-spacing: -0.01em;
}

.head p {
  margin-top: 6px;
  font-size: 12px;
  color: var(--text-3);
}

.empty {
  margin-top: 60px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(260px, 1fr));
  gap: 14px;
}

.card {
  padding: 16px 16px 12px;
  border-radius: 14px;
  border: 1px solid var(--border);
  background: var(--panel-solid);
  cursor: pointer;
  transition: border-color 0.15s ease, transform 0.15s ease, box-shadow 0.15s ease;
}

.card:hover {
  transform: translateY(-2px);
  border-color: rgba(124, 92, 255, 0.35);
  box-shadow: var(--shadow);
}

.card-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.avatar {
  display: grid;
  place-items: center;
  width: 30px;
  height: 30px;
  border-radius: 10px;
  color: #fff;
  background: linear-gradient(135deg, var(--accent), var(--accent-2));
  box-shadow: 0 8px 18px var(--accent-glow);
}

.count {
  font-size: 10.5px;
  color: var(--text-3);
}

.title {
  margin-top: 12px;
  font-size: 13.5px;
  font-weight: 620;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.meta {
  margin-top: 4px;
  font-size: 11px;
  color: var(--text-3);
}

.actions {
  display: flex;
  justify-content: flex-end;
  gap: 6px;
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid var(--border);
}

.about {
  display: flex;
  gap: 10px;
  align-items: baseline;
  margin-top: 28px;
  padding-top: 16px;
  border-top: 1px solid var(--border);
  font-size: 11.5px;
  color: var(--text-3);
}

.about strong {
  flex: 0 0 auto;
  color: var(--text-2);
}

@media (max-width: 640px) {
  .sessions {
    padding: 20px 14px 32px;
  }
  .head {
    flex-direction: column;
  }
}
</style>
