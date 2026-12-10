"""Agent 业务：校验输入、读历史、调循环、成功后原子地写回一问一答。

事务边界与 /chat 一致：模型调用在事务之外，成功后才用一个事务把
“用户消息 + 最终回复”一起写入；任何失败都不留半轮历史。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from openai import OpenAI

from ..core.config import Settings
from ..core.exceptions import (
    ChatbotError,
    EmptyFieldError,
    EmptyReplyError,
    ModelCallError,
    ServiceUnavailableError,
)
from ..core.prompts import AGENT_SYSTEM_PROMPT
from ..llm.deepseek import build_client
from ..repositories.search_repository import DeepSeekSearchRepository, SearchRepository
from ..repositories.session_repository import SessionRepository
from .agent_loop import AgentRun, run_agent


@dataclass
class AgentResult:
    session_id: str
    reply: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)


class AgentService:
    def __init__(
        self,
        repository: SessionRepository,
        settings: Settings,
        client: OpenAI | None = None,
        search: SearchRepository | None = None,
    ) -> None:
        self._repository = repository
        self._settings = settings
        self._client = client
        self._search = search

    def run(self, session_id: str, message: str) -> AgentResult:
        session_id, message = self._clean(session_id, message)
        self._ensure_configured()

        messages: list[dict[str, Any]] = [
            {"role": "system", "content": AGENT_SYSTEM_PROMPT},
            *(self._repository.messages(session_id) or []),
            {"role": "user", "content": message},
        ]

        try:
            run = self._run_loop(messages)
        except ChatbotError:
            raise
        except Exception as exc:  # noqa: BLE001 - 统一转 502，不泄露上游细节
            raise ModelCallError(f"Agent 调用失败：{type(exc).__name__}") from exc

        reply = (run.reply or "").strip()
        if not reply:
            raise EmptyReplyError("模型没有返回内容")

        self._repository.append_turn(session_id, message, reply)
        return AgentResult(
            session_id=session_id,
            reply=reply,
            steps=list(run.steps),
            sources=list(run.sources),
        )

    def _run_loop(self, messages: list[dict[str, Any]]) -> AgentRun:
        return run_agent(
            messages,
            client=self._client or build_client(self._settings),
            model=self._settings.model,
            search=self._search or self._default_search(),
            temperature=self._settings.temperature,
            max_steps=self._settings.agent_max_steps,
        )

    def _default_search(self) -> SearchRepository:
        return DeepSeekSearchRepository.from_settings(self._settings)

    def _ensure_configured(self) -> None:
        """Key 没配就明确告诉调用方，而不是等模型调用炸出一堆栈。"""
        if not self._settings.api_key_value.strip():
            raise ServiceUnavailableError("未配置模型 API Key")

    @staticmethod
    def _clean(session_id: str, message: str) -> tuple[str, str]:
        session_id = session_id.strip()
        message = message.strip()
        if not session_id:
            raise EmptyFieldError("session_id 不能为空")
        if not message:
            raise EmptyFieldError("message 不能为空")
        return session_id, message
