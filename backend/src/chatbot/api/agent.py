"""Agent 接口：Controller 层只做 HTTP 翻译。

业务在 services/agent_service.py，搜索在 repositories/search_repository.py，
这里不写业务逻辑，只负责请求体 → Service → 响应模型。
"""

from __future__ import annotations

from fastapi import APIRouter, Depends

from ..models.schemas import AgentRequest, AgentResponse, AgentSource, AgentStep
from ..services.agent_service import AgentService
from .deps import get_agent_service

router = APIRouter(tags=["Agent"])


@router.post(
    "/agent",
    response_model=AgentResponse,
    summary="Agent：可调用搜索工具的多轮循环",
)
def agent(
    payload: AgentRequest,
    service: AgentService = Depends(get_agent_service),
) -> AgentResponse:
    result = service.run(payload.session_id, payload.message)
    return AgentResponse(
        session_id=result.session_id,
        reply=result.reply,
        steps=[AgentStep(**step) for step in result.steps],
        sources=[AgentSource(**source) for source in result.sources],
    )
