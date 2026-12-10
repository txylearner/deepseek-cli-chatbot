"""应用装配：创建 FastAPI、注册路由与异常处理、挂载前端页面。

这个文件只做“组装”，不含业务逻辑：
    api/            路由
    services/       业务
    repositories/   存储
    llm/            模型调用
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .api.router import router as api_router
from .core.config import get_settings
from .core.exceptions import ChatbotError
from .repositories.session_repository import SQLiteSessionRepository

STATIC_DIR = Path(__file__).resolve().parent / "static"
# 仓库根 = backend/src/chatbot/app.py 往上四层；Vue 构建产物在 frontend/dist
FRONTEND_DIST = Path(__file__).resolve().parents[3] / "frontend" / "dist"


def resolve_frontend_dir() -> Path | None:
    """优先用 Vue 构建产物；没构建就返回 None，退回旧的单文件聊天页。

    可用 CHATBOT_FRONTEND_DIST 指向别处（测试与部署都用得上）。
    """
    configured = os.getenv("CHATBOT_FRONTEND_DIST")
    candidate = Path(configured) if configured else FRONTEND_DIST
    return candidate if (candidate / "index.html").is_file() else None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """启动时准备好的仓库；测试里会提前注入临时仓库。"""
    if app.state.repository is None:
        app.state.repository = SQLiteSessionRepository(get_settings().db_path)
    yield


def create_app(*, frontend_dir: Path | None = None) -> FastAPI:
    application = FastAPI(
        title="DeepSeek 对话机器人 API",
        description="分层架构的 HTTP 聊天服务，会话数据持久化到 SQLite。",
        version=__version__,
        lifespan=lifespan,
    )

    # 全局状态挂在 app.state：仓库、模型客户端与搜索仓库都从这里注入
    application.state.repository = None
    application.state.model_client = None
    application.state.search_repository = None

    application.include_router(api_router)
    # 同一套接口再挂一份 /api 前缀：前端开发期走 Vite 代理 /api（不必 rewrite），
    # 生产期由同一个服务托管静态页，两种环境用同一个 base，减少一类联调错误。
    # include_in_schema=False：OpenAPI 里仍只出现一份契约。
    application.include_router(api_router, prefix="/api", include_in_schema=False)

    @application.exception_handler(ChatbotError)
    def handle_chatbot_error(request: Request, exc: ChatbotError) -> JSONResponse:
        """把领域异常统一翻译成 {"detail": ...}，状态码由异常自己决定。"""
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.message})

    # 挂载必须放在所有路由之后：接口优先匹配，剩下的才去找静态页面
    dist = frontend_dir if frontend_dir is not None else resolve_frontend_dir()
    if dist is not None and (dist / "index.html").is_file():
        assets = dist / "assets"
        if assets.is_dir():
            application.mount(
                "/assets", StaticFiles(directory=str(assets)), name="assets"
            )

        @application.get("/{full_path:path}", include_in_schema=False)
        def spa_fallback(full_path: str) -> FileResponse:
            """history 模式回退：能命中的静态文件照常返回，其余交给 index.html。"""
            root = dist.resolve()
            candidate = (root / full_path).resolve()
            if full_path and root in candidate.parents and candidate.is_file():
                return FileResponse(candidate)
            return FileResponse(root / "index.html")

    else:
        # 兜底：还没 npm run build 时，8000 仍然能打开旧的单文件聊天页
        application.mount(
            "/", StaticFiles(directory=STATIC_DIR, html=True), name="frontend"
        )
    return application


app = create_app()
