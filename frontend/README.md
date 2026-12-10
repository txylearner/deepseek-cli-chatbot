# frontend —— Vue 3 聊天界面（Router + Pinia）

第八次作业的前端：会话、聊天、Agent 过程与来源都在这一套界面里。
页面切换交给 Vue Router，跨组件状态交给 Pinia，接口统一走 `/api`。

## 命令

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173（需先启动后端 8000）
npm run build    # 产物在 dist/，由 FastAPI 在 8000 端口托管
npm run preview
```

开发期 `vite.config.js` 把 `/api` 原样转发到 `http://127.0.0.1:8000`，不做 rewrite；
接口地址来自 `VITE_API_BASE`，默认 `/api`（`import.meta.env.VITE_API_BASE ?? '/api'`）。
需要指向别的后端时，复制 `.env.local` 并写 `VITE_API_BASE=http://127.0.0.1:8000/api`（该文件已被忽略）。

## 路由

| 路径 | 视图 | 说明 |
| --- | --- | --- |
| `/` | — | 重定向到 `/chat` |
| `/chat/:sessionId?` | `ChatView` | 不带参数时自动跳到最近会话或新建草稿；刷新深链不 404 |
| `/about` | `SessionsView` | 会话管理 + 关于（作业允许 `/sessions` 或 `/about`，见根 README 的取舍说明） |
| `/:pathMatch(.*)*` | `NotFoundView` | 404 页 |

视图全部用 `() => import(...)` 懒加载，构建时会按路由拆 chunk。

## 状态（Pinia）

| store | 内容 |
| --- | --- |
| `stores/chat.js` | State：会话、当前会话、消息、loading/error/sending、agentMode、steps/sources；Getter：标题、条数、筛选后的会话；Action：`loadSessions / loadMessages / newSession / removeSession / send / stop / toggleAgent` |
| `stores/ui.js` | 主题（深/浅，写 localStorage）与侧栏开合 |

约定：**组件不直接改 state**，一律调 Action；前端状态只是缓存，刷新以后端为准。
切换会话时用「序号牌」丢弃迟到的旧响应，避免 A 会话的结果盖到 B 会话上。

## 目录

```text
src/
├── main.js                 # createApp + Pinia + Router
├── App.vue                 # 顶部导航（router-link）+ <router-view> + Naive UI Provider
├── theme.js                # Naive UI 主题变量（亮/暗）
├── assets/main.css         # 设计变量与全局样式
├── api/client.js           # 统一 base、统一错误（ApiError.status）、各接口
├── api/stream.js           # /chat/stream 逐块读取
├── stores/chat.js          # 会话 / 消息 / Agent 过程
├── stores/ui.js            # 主题 / 侧栏
├── router/index.js         # 路由表
├── views/
│   ├── ChatView.vue        # 侧栏 + 头部 + 消息 + Agent 开关 + 输入框 + 错误条
│   ├── SessionsView.vue    # 会话卡片：打开 / 删除 / 新建 + 关于
│   └── NotFoundView.vue    # 404
└── components/
    ├── AppSidebar.vue      # 会话列表、搜索、新建、主题
    ├── ChatHeader.vue      # 标题、消息数、删除确认
    ├── MessageList.vue     # 骨架屏 / 空状态 / 气泡 / Agent 过程插槽
    ├── MessageBubble.vue   # 气泡、代码块、复制、流式光标
    ├── ChatComposer.vue    # 输入区：Enter 发送、Shift+Enter 换行、生成中变「停止」
    ├── EmptyState.vue      # 空状态与示例话题
    └── AgentSteps.vue      # steps（已搜索：关键词 + 条数）与 sources（可点击链接）
```

## 交互要点

- **Agent 开关**：关闭时走 `/chat/stream`（流式），开启时走 `/agent`（整包返回）；
- **等待提示**：Agent 运行期间先显示「正在思考…」，1.8 秒后切「正在搜索…」；
- **过程与来源**：响应里的 `steps` / `sources` 渲染在最后一条回复下方，来源链接新窗口打开；
- **停止**：两种模式都用 `AbortController`，已生成的内容保留；
- **错误分流**：404 提示会话不存在，502/503 提示服务异常，网络错误提示后端未连接；重试按钮只在可重试时给；
- **自动滚动**：新消息或 Agent 过程出现时滚到底部；
- **窄屏**：≤960px 侧栏变抽屉，输入区与提示条收窄。

## 对接的接口

| 前端动作 | 接口 |
| --- | --- |
| 会话列表 | `GET /api/sessions/overview` |
| 打开会话 | `GET /api/sessions/{id}/messages` |
| 普通发送 | `POST /api/chat/stream` |
| Agent 发送 | `POST /api/agent` |
| 删除会话 | `DELETE /api/sessions/{id}` |
| 连接状态 | 任一请求成功即在线，失败切红并提示 |
