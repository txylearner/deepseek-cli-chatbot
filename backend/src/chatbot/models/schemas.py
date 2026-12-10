"""API 数据模型与消息结构。

Pydantic 模型负责请求体校验与响应序列化；
Message 是仓库与模型之间传递的统一消息形状。
"""

from __future__ import annotations

from pydantic import BaseModel, Field

Message = dict[str, str]


class ChatRequest(BaseModel):
    session_id: str = Field(description="由调用方提供的会话 ID")
    message: str = Field(description="用户这一轮说的话")


class ChatResponse(BaseModel):
    session_id: str
    reply: str


class AgentRequest(ChatRequest):
    """与 /chat 相同的请求体；单独声明是为了在 OpenAPI 里区分用途。"""


class AgentStep(BaseModel):
    """一次工具调用：前端据此展示“正在/已经搜索了什么”。"""

    type: str = "search"
    query: str = ""
    count: int = 0


class AgentSource(BaseModel):
    """可点击的来源链接；同一个 URL 只出现一次。"""

    title: str = ""
    url: str


class AgentResponse(BaseModel):
    session_id: str
    reply: str
    steps: list[AgentStep] = Field(default_factory=list)
    sources: list[AgentSource] = Field(default_factory=list)


class SessionOverview(BaseModel):
    id: str
    title: str = ""
    message_count: int = 0
    updated_at: str


class SessionOverviewResponse(BaseModel):
    sessions: list[SessionOverview]


class WordRequest(BaseModel):
    word: str = Field(description="要讲解的英语单词")


class WordResponse(BaseModel):
    word: str
    explanation: str
