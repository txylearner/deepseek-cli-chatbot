# DeepSeek Agent 聊天应用（Vue 3 + FastAPI）

第八次作业：把聊天机器人升级成**能调用搜索工具的 Agent**，并为它重写一套带路由与状态管理的 Vue 前端。
第 2～7 次的演进（CLI → FastAPI → SQLite → ORM → Vue → 提交板）保留在仓库历史里。

- `backend/`：FastAPI + SQLAlchemy + SQLite；新增 `search_web` 工具与 `POST /agent` 最多 5 轮的循环
- `frontend/`：Vue 3 + Vite + Vue Router + Pinia + Naive UI；`/chat/:sessionId?`、`/about` 与 404 页

后端是一个标准的 **src 布局** Python 项目：`backend/src/chatbot/` 是包，`backend/tests/` 与它平级，
`backend/pyproject.toml` 是唯一配置源；先 `pip install -e ".[dev]"` 才能 import（不再用 `pythonpath` 兜底）。

## 快速开始

### 1. 后端（8000）

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env        # 填 CHATBOT_API_KEY
python -m uvicorn chatbot.app:app --reload --port 8000
```

- 接口文档：<http://127.0.0.1:8000/docs>
- 健康检查：<http://127.0.0.1:8000/health>

### 2. 前端（开发 5173）

```powershell
cd frontend
npm install
npm run dev                        # http://localhost:5173
```

开发期 Vite 把 `/api` 原样转发到 `127.0.0.1:8000`（见 `vite.config.js`），前端只认一个 base，不需要 rewrite。

### 3. 生产（8000 同时托管前后端）

```powershell
cd frontend
npm run build                      # 产物在 frontend/dist
cd ../backend
python -m uvicorn chatbot.app:app --host 127.0.0.1 --port 8000
```

打开 <http://127.0.0.1:8000> 就是新界面；`/chat/u1` 这类深链由后端回退到 `index.html`，刷新不会 404。
还没 `npm run build` 时，8000 会自动退回旧的单文件聊天页，保证服务可用。

也可以直接 `.start.ps1` 一键起后端 + 前端开发服务器。

## 目录结构

```text
第8次作业/
├── backend/                    # Python 项目根（src 布局）
│   ├── pyproject.toml          # 元数据 / 依赖 / entry / pytest / ruff / mypy
│   ├── src/chatbot/
│   │   ├── api/                # Controller：chat / sessions / study / system / agent
│   │   ├── services/           # Service：chat_service / agent_service / agent_loop
│   │   ├── repositories/       # Repository：session_repository / search_repository
│   │   ├── models/schemas.py   # Pydantic 出入参
│   │   ├── core/               # config / exceptions / prompts / clock
│   │   ├── db/ llm/            # ORM 引擎与模型客户端（llm/tools.py 放工具 schema）
│   │   └── app.py              # 应用装配（create_app / app）
│   ├── tests/unit/             # Agent 循环、搜索归一化等纯逻辑
│   ├── tests/integration/      # 接口链路（TestClient）
│   └── webui/                  # 旧聊天页源码，作为 dist 缺失时的兜底
├── frontend/                   # Vue 3 工程
│   └── src/
│       ├── api/                # client.js（统一 base/错误）+ stream.js
│       ├── stores/             # chat.js（会话/消息/Agent）、ui.js（主题/侧栏）
│       ├── router/index.js     # 三个路由，视图全部懒加载
│       ├── views/              # ChatView / SessionsView（/about）/ NotFoundView
│       └── components/         # 侧栏、头部、消息、气泡、输入、空状态、AgentSteps
├── docs/images/                # 截图（设计说明书用）
└── README.md
```

## 接口

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/agent` | Agent 循环，返回 `reply + steps + sources` |
| POST | `/chat` | 一问一答（原有） |
| POST | `/chat/stream` | 流式回复（原有） |
| GET | `/sessions`、`/sessions/overview`、`/sessions/{id}/messages?keyword=` | 会话与历史（原有） |
| DELETE | `/sessions/{id}` | 删除会话（原有） |
| POST | `/study/word` | 单词讲解（原有） |
| GET | `/health`、`/docs`、`/openapi.json` | 系统 |

所有接口在 `/api` 前缀下再挂一份（`/api/agent`、`/api/sessions` …，不重复进 OpenAPI），
这样开发代理和生产托管用同一个 base。

## Agent 怎么跑

```text
用户问题
  → 模型（带 search_web 工具定义）
  → 有 tool_calls：Repository 调 DeepSeek 搜索，结果作为 role=tool 追加
  → 再次请求模型
  → 没有 tool_calls：得到最终回答，写库并返回
  → 最多 5 轮；超出后追加“直接回答”指令，去掉 tools 再请求一次
```

- 搜索失败不 500：`SearchError` 被循环捕获，以 `{"error": ...}` 交给模型，由模型降级回答；
- 来源按 URL 去重，`summary` 截断到 500 字，`count` 夹到 1–5；
- 一轮成功才写历史，失败不留半轮；
- 未知工具、坏 JSON 参数都不抛异常。

## 测试

```powershell
cd backend
python -m pytest -q          # 71 条，全部离线（假模型 + 替身搜索）
```

`tests/unit` 覆盖 Agent 循环与搜索结果归一化；`tests/integration` 覆盖接口、事务、会话与静态托管。

## 两个 PR

| 分支 | 内容 |
| --- | --- |
| `feat/agent-loop` | 后端：搜索仓库、Agent 循环、`/agent`、`/api` 别名、离线测试 |
| `feat/vue-ui` | 前端：Router + Pinia + 三个视图 + Agent UI；后端托管 `frontend/dist` 与深链回退 |

## 几个有意的取舍

- **第二页用 `/about`**：作业允许 `/sessions` 或 `/about`，而 `/sessions` 是后端接口路径；
  生产环境前端与接口同源，访问 `/sessions` 会先命中 API，所以管理页放在 `/about`。
- **错误体保持 `{"detail": ...}`**：课程书里讲了统一信封 `{code,data,msg}`，但第八次作业把响应形状写死了，
  这里以作业验收为准，只保留“全局异常处理器统一收敛”的做法。
- **保持 JavaScript**：作业与既有工程都是 JS，不引入 TypeScript 迁移成本。
- **`backend/` 作为 Python 项目根**：等价于书里的 `myproject/`，包在 `backend/src/chatbot/`，符合 src 布局。

## 仓库卫生

`.gitignore` 已忽略 `node_modules/`、`dist/`、`.env`、`*.db`、`__pycache__/`。
