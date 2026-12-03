<script setup>
import { computed, ref } from 'vue'

/* ---------------- 固定配置（页面上的文案都写死，不来自用户输入） ---------------- */
const TOTAL_STUDENTS = 40
const TYPE_HOME = '个人主页'
const TYPE_CHAT = '聊天机器人'
const TYPE_OTHER = '其他'
const TYPE_OPTIONS = [TYPE_HOME, TYPE_CHAT, TYPE_OTHER]
const GUIDE_URL = 'https://github.com/a76854/vue-demo'
const NOTICE_HTML =
  '本周作业统一提交到这块板子上：把<strong>学号、姓名、项目地址</strong>填好就能上榜，' +
  '类型选错可以在自己的记录上删除后重填。<strong>截止时间：本周五 23:59</strong>，过时不候。'

const today = new Date().toLocaleDateString('zh-CN')

/* ---------------- 提交记录 ---------------- */
const records = ref([])
const nextId = ref(1)

/* ---------------- 表单 ---------------- */
const form = ref({ studentId: '', name: '', url: '', type: TYPE_HOME, note: '' })
const errors = ref({ studentId: '', name: '', url: '' })

/* ---------------- 统计：全部由 records 派生 ---------------- */
const submitted = computed(() => records.value.length)
const remaining = computed(() => Math.max(TOTAL_STUDENTS - submitted.value, 0))
const rate = computed(() => Math.min(100, Math.round((submitted.value / TOTAL_STUDENTS) * 100)))

const typeCounts = computed(() => {
  const counts = { [TYPE_HOME]: 0, [TYPE_CHAT]: 0, [TYPE_OTHER]: 0 }
  records.value.forEach((record) => {
    if (counts[record.type] !== undefined) counts[record.type] += 1
  })
  return counts
})

/* ---------------- 交互 ---------------- */
function submitForm() {
  errors.value = {
    studentId: form.value.studentId ? '' : '请填写学号',
    name: form.value.name ? '' : '请填写姓名',
    url: form.value.url ? '' : '请填写项目地址',
  }
  if (errors.value.studentId || errors.value.name || errors.value.url) return

  records.value.push({
    id: nextId.value++,
    studentId: form.value.studentId,
    name: form.value.name,
    url: form.value.url,
    type: form.value.type,
    note: form.value.note.trim(),
  })

  form.value = { studentId: '', name: '', url: '', type: TYPE_HOME, note: '' }
  errors.value = { studentId: '', name: '', url: '' }
}

function removeRecord(id) {
  records.value = records.value.filter((record) => record.id !== id)
}

function clearRecords() {
  if (records.value.length === 0) return
  if (confirm('确定要清空全部提交记录吗？此操作不可撤销。')) {
    records.value = []
  }
}
</script>

<template>
  <div class="board">
    <!-- 1. 页头与提示 -->
    <header class="hero">
      <p class="eyebrow">{{ today }}</p>
      <h1 class="title">班级作业提交板</h1>
      <p class="course">Web 前端开发 · 个人主页</p>

      <div class="notice">
        <p class="notice-text" v-html="NOTICE_HTML"></p>
        <a class="notice-link" :href="GUIDE_URL" target="_blank" rel="noopener">查看提交说明 →</a>
      </div>
    </header>

    <!-- 2. 统计与进度 -->
    <section class="panel">
      <div class="panel-head">
        <h2 class="panel-title">提交进度</h2>
        <span class="meta">总人数 {{ TOTAL_STUDENTS }}</span>
      </div>

      <div class="stat-row">
        <div class="stat">
          <span class="stat-num">{{ submitted }}</span>
          <span class="stat-label">已提交</span>
        </div>
        <div class="stat">
          <span class="stat-num">{{ remaining }}</span>
          <span class="stat-label">未提交</span>
        </div>
        <div class="stat">
          <span class="stat-num">{{ rate }}%</span>
          <span class="stat-label">完成率</span>
        </div>
      </div>

      <div class="progress" role="progressbar" aria-valuemin="0" aria-valuemax="100" :aria-valuenow="rate">
        <div
          class="progress-fill"
          :class="{ doing: rate > 0 && rate < 100, done: rate >= 100 }"
          :style="{ width: rate + '%' }"
        ></div>
      </div>

      <p class="status" v-if="submitted === 0">还没有人提交，来抢第一个位置吧。</p>
      <p class="status" v-else-if="submitted < TOTAL_STUDENTS">正在收集中，还差 {{ remaining }} 人。</p>
      <p class="status status-done" v-else>全班 40 人全部提交完成，辛苦了。</p>

      <p class="hint" v-show="submitted > 0">已有人提交，下面的名单会实时更新。</p>
    </section>

    <!-- 3. 按作业类型统计 -->
    <section class="panel">
      <div class="panel-head">
        <h2 class="panel-title">按作业类型统计</h2>
        <span class="meta">个人主页 / 聊天机器人 / 其他</span>
      </div>

      <div class="type-row">
        <div class="type-card type-card-home">
          <span class="type-name">个人主页</span>
          <span class="type-num">{{ typeCounts[TYPE_HOME] }}</span>
        </div>
        <div class="type-card type-card-chat">
          <span class="type-name">聊天机器人</span>
          <span class="type-num">{{ typeCounts[TYPE_CHAT] }}</span>
        </div>
        <div class="type-card type-card-other">
          <span class="type-name">其他</span>
          <span class="type-num">{{ typeCounts[TYPE_OTHER] }}</span>
        </div>
      </div>
    </section>

    <!-- 4. 提交表单 -->
    <section class="panel">
      <div class="panel-head">
        <h2 class="panel-title">提交作业</h2>
        <span class="meta">带 <em class="req">*</em> 为必填</span>
      </div>

      <form class="form" @submit.prevent="submitForm">
        <div class="grid">
          <div class="field">
            <label class="label" for="student-id">学号 <em class="req">*</em></label>
            <input
              id="student-id"
              class="control"
              type="text"
              v-model.trim="form.studentId"
              placeholder="例如 2023012345"
              :class="{ invalid: errors.studentId }"
            />
            <p class="error" v-if="errors.studentId">{{ errors.studentId }}</p>
          </div>

          <div class="field">
            <label class="label" for="student-name">姓名 <em class="req">*</em></label>
            <input
              id="student-name"
              class="control"
              type="text"
              v-model.trim="form.name"
              placeholder="例如 小明"
              :class="{ invalid: errors.name }"
            />
            <p class="error" v-if="errors.name">{{ errors.name }}</p>
          </div>

          <div class="field">
            <label class="label" for="project-url">项目地址 <em class="req">*</em></label>
            <input
              id="project-url"
              class="control"
              type="text"
              v-model.trim="form.url"
              placeholder="https://github.com/你的账号/项目"
              :class="{ invalid: errors.url }"
            />
            <p class="error" v-if="errors.url">{{ errors.url }}</p>
          </div>

          <div class="field">
            <label class="label" for="project-type">作业类型</label>
            <select id="project-type" class="control" v-model="form.type">
              <option v-for="item in TYPE_OPTIONS" :key="item" :value="item">{{ item }}</option>
            </select>
          </div>

          <div class="field field-full">
            <label class="label" for="project-note">备注</label>
            <textarea
              id="project-note"
              class="control textarea"
              rows="3"
              maxlength="100"
              v-model="form.note"
              placeholder="选填，例如「部署在 Vercel」「课题换了」"
            ></textarea>
            <p class="counter">{{ form.note.length }}/100</p>
          </div>
        </div>

        <div class="actions">
          <button class="btn primary" type="submit">提交作业</button>
        </div>
      </form>
    </section>

    <!-- 5. 记录列表 -->
    <section class="panel">
      <div class="panel-head">
        <h2 class="panel-title">
          提交记录
          <span class="count">{{ records.length }}</span>
        </h2>
        <button class="btn ghost" type="button" @click="clearRecords">清空</button>
      </div>

      <ul class="record-list" v-if="records.length">
        <li class="record" v-for="record in records" :key="record.id">
          <div class="record-body">
            <div class="record-top">
              <span class="student-id">{{ record.studentId }}</span>
              <span class="student-name">{{ record.name }}</span>
              <span
                class="badge"
                :class="{
                  'badge-home': record.type === TYPE_HOME,
                  'badge-chat': record.type === TYPE_CHAT,
                  'badge-other': record.type === TYPE_OTHER,
                }"
              >{{ record.type }}</span>
            </div>
            <a class="record-url" :href="record.url" target="_blank" rel="noopener">{{ record.url }}</a>
            <p class="record-note" v-if="record.note">{{ record.note }}</p>
          </div>
          <button class="btn danger" type="button" @click="removeRecord(record.id)">删除</button>
        </li>
      </ul>
      <p class="empty" v-else>暂无提交记录</p>
    </section>

    <footer class="foot">提交记录只保留在当前页面，刷新后会清空。</footer>
  </div>
</template>

<style scoped>
.board {
  width: min(720px, calc(100% - 32px));
  margin: 0 auto;
  padding: 44px 0 64px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* ---------- 页头 ---------- */
.hero {
  padding: 4px 2px 0;
}

.eyebrow {
  margin: 0;
  font-size: 12.5px;
  letter-spacing: 0.08em;
  color: var(--muted);
}

.title {
  margin: 6px 0 2px;
  font-size: 30px;
  line-height: 1.25;
  letter-spacing: -0.01em;
}

.course {
  margin: 0;
  font-size: 14px;
  font-weight: 600;
  color: var(--accent-strong);
}

.notice {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 16px;
  justify-content: space-between;
  margin-top: 18px;
  padding: 14px 16px;
  border: 1px solid var(--accent-border);
  border-radius: 14px;
  background: var(--accent-soft);
}

.notice-text {
  margin: 0;
  flex: 1 1 260px;
  font-size: 13.5px;
  line-height: 1.7;
  color: var(--text-2);
}

.notice-text :deep(strong) {
  color: var(--accent-strong);
}

.notice-link {
  font-size: 13px;
  font-weight: 600;
  color: var(--accent-strong);
  text-decoration: none;
  border-bottom: 1px dashed currentColor;
  transition: color 0.18s ease, opacity 0.18s ease;
}

.notice-link:hover {
  color: var(--accent);
  opacity: 0.85;
}

/* ---------- 卡片 ---------- */
.panel {
  padding: 20px 22px;
  border: 1px solid var(--line);
  border-radius: 16px;
  background: var(--surface);
  box-shadow: var(--shadow);
}

.panel-head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
}

.panel-title {
  margin: 0;
  font-size: 15px;
  font-weight: 650;
}

.meta {
  font-size: 12px;
  color: var(--muted);
}

/* ---------- 统计 ---------- */
.stat-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin: 16px 0 14px;
}

.stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: 10px 14px;
  border-radius: 12px;
  background: var(--surface-2);
}

.stat-num {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.3;
  font-variant-numeric: tabular-nums;
}

.stat-label {
  font-size: 12px;
  color: var(--muted);
}

.progress {
  height: 10px;
  border-radius: 999px;
  background: var(--surface-3);
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  width: 0;
  border-radius: inherit;
  background: linear-gradient(90deg, #6366f1, #8b5cf6);
  transition: width 0.45s cubic-bezier(0.22, 0.61, 0.36, 1);
}

.progress-fill.doing {
  background: linear-gradient(90deg, #6366f1, #3b82f6);
}

.progress-fill.done {
  background: linear-gradient(90deg, #10b981, #059669);
}

.status {
  margin: 12px 0 0;
  font-size: 13px;
  color: var(--text-2);
}

.status-done {
  color: #047857;
  font-weight: 600;
}

.hint {
  margin: 6px 0 0;
  font-size: 12.5px;
  color: var(--muted);
}

/* ---------- 类型统计 ---------- */
.type-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 10px;
  margin-top: 14px;
}

.type-card {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding: 12px 16px;
  border-radius: 12px;
  background: var(--surface-2);
  border-left: 3px solid #6366f1;
}

.type-card-chat {
  border-left-color: #0ea5e9;
}

.type-card-other {
  border-left-color: #f59e0b;
}

.type-name {
  font-size: 12.5px;
  color: var(--muted);
}

.type-num {
  font-size: 22px;
  font-weight: 700;
  line-height: 1.3;
  font-variant-numeric: tabular-nums;
}

/* ---------- 表单 ---------- */
.form {
  margin-top: 16px;
}

.grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px 16px;
}

.field {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.field-full {
  grid-column: 1 / -1;
}

.label {
  font-size: 13px;
  font-weight: 600;
  color: var(--text);
}

.req {
  font-style: normal;
  color: #dc2626;
}

.control {
  width: 100%;
  padding: 10px 12px;
  font: inherit;
  font-size: 14px;
  color: var(--text);
  background: var(--input-bg);
  border: 1px solid var(--line-strong);
  border-radius: 10px;
  transition: border-color 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease;
}

.control:hover {
  border-color: var(--accent-border);
}

.control:focus {
  outline: none;
  border-color: var(--accent);
  background: var(--surface);
  box-shadow: 0 0 0 3px var(--accent-ring);
}

.control.invalid {
  border-color: #dc2626;
  box-shadow: 0 0 0 3px rgba(220, 38, 38, 0.14);
}

.textarea {
  min-height: 78px;
  resize: vertical;
  line-height: 1.65;
}

.error {
  margin: 0;
  font-size: 12.5px;
  color: #dc2626;
}

.counter {
  margin: 0;
  font-size: 12px;
  text-align: right;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.actions {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

/* ---------- 按钮 ---------- */
.btn {
  padding: 9px 16px;
  font: inherit;
  font-size: 13.5px;
  font-weight: 600;
  border: 1px solid transparent;
  border-radius: 10px;
  cursor: pointer;
  transition: background-color 0.18s ease, border-color 0.18s ease, color 0.18s ease,
    box-shadow 0.18s ease, transform 0.12s ease;
}

.btn:active {
  transform: translateY(1px);
}

.btn.primary {
  color: #fff;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  box-shadow: 0 8px 18px rgba(99, 102, 241, 0.24);
}

.btn.primary:hover {
  filter: brightness(1.06);
}

.btn.primary:focus-visible {
  outline: none;
  box-shadow: 0 0 0 3px var(--accent-ring);
}

.btn.ghost {
  color: var(--text-2);
  background: transparent;
  border-color: var(--line-strong);
}

.btn.ghost:hover {
  color: var(--text);
  background: var(--surface-2);
}

.btn.danger {
  padding: 6px 10px;
  color: #dc2626;
  background: transparent;
}

.btn.danger:hover {
  background: rgba(220, 38, 38, 0.08);
}

/* ---------- 记录列表 ---------- */
.count {
  display: inline-block;
  min-width: 20px;
  margin-left: 6px;
  padding: 1px 7px;
  font-size: 12px;
  font-weight: 600;
  text-align: center;
  color: var(--accent-strong);
  background: var(--accent-soft);
  border-radius: 999px;
}

.record-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  margin: 14px 0 0;
  padding: 0;
  list-style: none;
}

.record {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  justify-content: space-between;
  padding: 14px 16px;
  border: 1px solid transparent;
  border-radius: 12px;
  background: var(--surface-2);
  transition: background-color 0.18s ease, border-color 0.18s ease;
}

.record:hover {
  background: var(--surface);
  border-color: var(--line-strong);
}

.record-body {
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-width: 0;
}

.record-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}

.student-id {
  font-size: 13px;
  color: var(--muted);
  font-variant-numeric: tabular-nums;
}

.student-name {
  font-size: 14.5px;
  font-weight: 650;
}

.badge {
  padding: 2px 8px;
  font-size: 12px;
  color: #4338ca;
  background: #eef2ff;
  border-radius: 999px;
}

.badge-chat {
  color: #0e7490;
  background: #ecfeff;
}

.badge-other {
  color: #92400e;
  background: #fef3c7;
}

.record-url {
  max-width: 100%;
  overflow: hidden;
  font-size: 13px;
  color: var(--accent-strong);
  text-decoration: none;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.record-url:hover {
  text-decoration: underline;
}

.record-note {
  margin: 0;
  font-size: 13px;
  color: var(--text-2);
  overflow-wrap: anywhere;
}

.empty {
  margin: 16px 0 0;
  padding: 26px 0;
  font-size: 13.5px;
  text-align: center;
  color: var(--muted);
  border: 1px dashed var(--line-strong);
  border-radius: 12px;
}

.foot {
  padding-top: 4px;
  font-size: 12px;
  text-align: center;
  color: var(--muted);
}

/* ---------- 窄屏 ---------- */
@media (max-width: 620px) {
  .board {
    width: calc(100% - 24px);
    padding: 28px 0 48px;
  }

  .title {
    font-size: 24px;
  }

  .panel {
    padding: 16px;
    border-radius: 14px;
  }

  .grid {
    grid-template-columns: 1fr;
  }

  .stat-num,
  .type-num {
    font-size: 20px;
  }

  .record {
    flex-direction: column;
  }

  .record > .btn.danger {
    align-self: flex-end;
  }
}
</style>
