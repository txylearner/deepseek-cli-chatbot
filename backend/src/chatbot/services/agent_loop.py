"""Agent 循环：一个不碰 HTTP、不碰数据库的纯函数。

为什么单独拆出来：
    循环只依赖三个外部东西——模型客户端、工具定义、搜索仓库；
    把这三样当参数传进来，就能在单元测试里完整验证
    “工具调用 → 结果回传 → 最终回答 → 轮数封顶”的全部路径。

协议约定：
    - 模型返回 tool_calls 时，逐个执行，把结果作为 role="tool" 追加；
    - 没有任何 tool_calls 时，就是最终回答；
    - 最多 max_steps 轮，超出后追加“直接回答”指令再请求一次（不带 tools）。
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

from ..llm.tools import SEARCH_WEB, TOOLS
from ..repositories.search_repository import (
    DEFAULT_COUNT,
    SearchRepository,
    SearchResult,
    clamp_count,
)

FORCE_ANSWER_PROMPT = "请基于已有的搜索结果直接回答，不要再调用工具。"


@dataclass
class AgentRun:
    """一次 Agent 运行的产物：最终回答 + 过程 + 来源。"""

    reply: str
    steps: list[dict[str, Any]] = field(default_factory=list)
    sources: list[dict[str, str]] = field(default_factory=list)


def run_agent(
    messages: list[dict[str, Any]],
    *,
    client: Any,
    model: str,
    search: SearchRepository,
    temperature: float = 0.7,
    max_steps: int = 5,
    tools: list[dict[str, object]] | None = None,
) -> AgentRun:
    """跑完整个工具循环，返回最终回答与过程记录。"""
    conversation: list[dict[str, Any]] = list(messages)
    steps: list[dict[str, Any]] = []
    sources: dict[str, dict[str, str]] = {}
    tool_spec = TOOLS if tools is None else tools

    for _ in range(max(1, max_steps)):
        response = client.chat.completions.create(
            model=model,
            messages=conversation,
            tools=tool_spec,
            tool_choice="auto",
            temperature=temperature,
        )
        message = response.choices[0].message
        conversation.append(_assistant_message(message))

        calls = list(getattr(message, "tool_calls", None) or [])
        if not calls:
            return AgentRun(
                reply=_content(message), steps=steps, sources=list(sources.values())
            )

        for call in calls:
            content, step, found = _run_tool(call, search)
            if step is not None:
                steps.append(step)
            for item in found:
                sources.setdefault(item.url, {"title": item.title, "url": item.url})
            conversation.append(
                {"role": "tool", "tool_call_id": call.id, "content": content}
            )

    # 轮数封顶：再请求一次，但这次不给工具，逼模型基于已有结果收口
    conversation.append({"role": "user", "content": FORCE_ANSWER_PROMPT})
    final = client.chat.completions.create(
        model=model,
        messages=conversation,
        temperature=temperature,
    )
    return AgentRun(
        reply=_content(final.choices[0].message),
        steps=steps,
        sources=list(sources.values()),
    )


def _run_tool(
    call: Any, search: SearchRepository
) -> tuple[str, dict[str, Any] | None, list[SearchResult]]:
    """执行一个 tool_call，返回（回传给模型的 JSON、步骤、命中的来源）。"""
    function = getattr(call, "function", None)
    name = getattr(function, "name", "")
    args = _parse_args(getattr(function, "arguments", ""))

    if name != SEARCH_WEB:
        return _dump({"error": f"未知工具：{name}"}), None, []

    query = str(args.get("query") or "").strip()
    count = clamp_count(args.get("count", DEFAULT_COUNT))

    try:
        results = search.search(query, count) if query else []
        error = ""
    except Exception as exc:  # noqa: BLE001 - 工具失败要降级，不能中断整轮
        results, error = [], f"{type(exc).__name__}: {exc}"

    if error:
        # 把错误当成工具结果交给模型，由模型决定怎么向用户解释
        return _dump({"error": error}), _step(query, 0), []

    payload = [
        {"title": item.title, "url": item.url, "summary": item.summary}
        for item in results
    ]
    return _dump(payload), _step(query, len(results)), results


def _step(query: str, count: int) -> dict[str, Any]:
    return {"type": "search", "query": query, "count": count}


def _assistant_message(message: Any) -> dict[str, Any]:
    """把 SDK 的 message 对象转成可再次发送的 dict（只保留协议字段）。"""
    payload: dict[str, Any] = {
        "role": "assistant",
        "content": getattr(message, "content", None) or "",
    }
    calls = getattr(message, "tool_calls", None) or []
    if calls:
        payload["tool_calls"] = [
            {
                "id": getattr(call, "id", ""),
                "type": "function",
                "function": {
                    "name": getattr(getattr(call, "function", None), "name", ""),
                    "arguments": getattr(
                        getattr(call, "function", None), "arguments", ""
                    ),
                },
            }
            for call in calls
        ]
    return payload


def _parse_args(raw: Any) -> dict[str, Any]:
    """模型的参数是 JSON 字符串，坏了就当空参数，不让它炸掉整轮。"""
    try:
        parsed = json.loads(raw or "{}")
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _content(message: Any) -> str:
    return str(getattr(message, "content", None) or "")


def _dump(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False)
