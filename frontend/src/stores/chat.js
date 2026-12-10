/**
 * 会话与聊天的唯一真相入口。
 *
 * 三层边界（与 Pinia 的三层模型一致）：
 *   State   会话列表、当前会话、消息、发送中、错误、Agent 过程
 *   Getter  由 State 派生的只读值（标题、条数、筛选后的会话）
 *   Action  唯一写入口：组件不直接改 messages/sessions
 *
 * 前端状态只是缓存，后端 SQLite 才是真相：刷新后以重新拉取为准。
 */

import { computed, reactive, ref } from 'vue'
import { defineStore } from 'pinia'

import { api } from '@/api/client'
import { streamChat } from '@/api/stream'
import { nowClock } from '@/utils/format'

const AGENT_KEY = 'chat-agent-mode'

function newId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID()
  }
  return 'web-' + Math.random().toString(36).slice(2, 10)
}

/** 把不同来源的错误翻译成用户能看懂的一句话（按状态码分流）。 */
function describeError(error) {
  if (!error) return '请求失败'
  const status = error.status || 0
  if (status === 404) return '会话不存在（可能已被删除）'
  if (status === 502) return '模型服务暂时不可用，请稍后重试'
  if (status === 503) return '服务端未配置密钥，请检查 backend/.env'
  if (status >= 500) return '服务开小差了，请稍后重试'
  if (status >= 400) return error.message || '请求失败'
  return '后端未连接，检查 127.0.0.1:8000 是否已启动'
}

export const useChatStore = defineStore('chat', () => {
  const sessions = ref([])
  const activeId = ref('')
  const messages = ref([])
  const loading = ref(false)
  const sending = ref(false)
  const error = ref('')
  const online = ref(true)
  const agentMode = ref(localStorage.getItem(AGENT_KEY) === '1')
  const steps = ref([])
  const sources = ref([])
  const search = ref('')

  // 序号牌：切换会话时丢弃迟到的旧响应（竞态）
  let sequence = 0
  let controller = null

  const activeSession = computed(
    () => sessions.value.find((item) => item.id === activeId.value) || null,
  )
  const title = computed(() => activeSession.value?.title || '新的对话')
  const subtitle = computed(() => {
    const first = messages.value.find((item) => item.role === 'user')
    return first ? first.content.slice(0, 40) : '与 DeepSeek 实时对话'
  })
  const messageCount = computed(() => messages.value.length)
  const filteredSessions = computed(() => {
    const keyword = search.value.trim().toLowerCase()
    if (!keyword) return sessions.value
    return sessions.value.filter((item) => item.title.toLowerCase().includes(keyword))
  })
  const hasTrace = computed(() => steps.value.length > 0 || sources.value.length > 0)

  async function loadSessions() {
    try {
      const data = await api.overview()
      sessions.value = (data.sessions || []).map((item) => ({
        id: item.id,
        title: item.title || '新的对话',
        messageCount: item.message_count,
        updatedAt: item.updated_at,
      }))
      online.value = true
    } catch (reason) {
      online.value = false
      error.value = describeError(reason)
    }
  }

  async function loadMessages(id) {
    const token = ++sequence
    activeId.value = id
    loading.value = true
    error.value = ''
    // 切换会话时清掉上一轮的 Agent 过程，避免“张冠李戴”
    steps.value = []
    sources.value = []
    try {
      const data = await api.listMessages(id)
      if (token !== sequence) return
      messages.value = (data.messages || []).map((item) => ({
        role: item.role,
        content: item.content,
      }))
      online.value = true
    } catch (reason) {
      if (token !== sequence) return
      messages.value = []
      if (reason.status === 404) return
      online.value = false
      error.value = describeError(reason)
    } finally {
      if (token === sequence) loading.value = false
    }
  }

  /** 本地草稿会话：第一次发送时后端才真正创建。 */
  function newSession() {
    activeId.value = newId()
    messages.value = []
    steps.value = []
    sources.value = []
    error.value = ''
    loading.value = false
    return activeId.value
  }

  async function removeSession(id) {
    await api.deleteSession(id)
    sessions.value = sessions.value.filter((item) => item.id !== id)
    if (activeId.value === id) {
      activeId.value = ''
      messages.value = []
      steps.value = []
      sources.value = []
    }
  }

  async function send(text) {
    const content = String(text || '').trim()
    if (!content || sending.value) return
    if (!activeId.value) newSession()
    const id = activeId.value

    messages.value.push({ role: 'user', content, time: nowClock() })
    const assistant = reactive({ role: 'assistant', content: '', time: '', streaming: true })
    messages.value.push(assistant)

    sending.value = true
    error.value = ''
    steps.value = []
    sources.value = []
    controller = new AbortController()

    try {
      if (agentMode.value) {
        const data = await api.agent(id, content, controller.signal)
        assistant.content = data.reply || ''
        steps.value = data.steps || []
        sources.value = data.sources || []
      } else {
        await streamChat({
          sessionId: id,
          message: content,
          signal: controller.signal,
          onDelta: (_chunk, answer) => {
            assistant.content = answer
          },
        })
      }
      assistant.streaming = false
      assistant.time = nowClock()
      online.value = true
      await loadSessions()
      return true
    } catch (reason) {
      assistant.streaming = false
      if (reason.name === 'AbortError') {
        assistant.time = nowClock()
        if (!assistant.content) messages.value.pop()
        return true
      }
      if (!assistant.content) {
        // 整轮失败：撤掉用户与助手两条，输入内容由界面回填
        messages.value.splice(messages.value.length - 2, 2)
      } else {
        assistant.content += '\n\n（连接中断，回复可能不完整）'
      }
      online.value = false
      error.value = describeError(reason)
      return false
    } finally {
      sending.value = false
      controller = null
    }
  }

  function stop() {
    controller?.abort()
  }

  function toggleAgent() {
    agentMode.value = !agentMode.value
    localStorage.setItem(AGENT_KEY, agentMode.value ? '1' : '0')
  }

  return {
    // state
    sessions,
    activeId,
    messages,
    loading,
    sending,
    error,
    online,
    agentMode,
    steps,
    sources,
    search,
    // getters
    activeSession,
    title,
    subtitle,
    messageCount,
    filteredSessions,
    hasTrace,
    // actions
    loadSessions,
    loadMessages,
    newSession,
    removeSession,
    send,
    stop,
    toggleAgent,
  }
})
