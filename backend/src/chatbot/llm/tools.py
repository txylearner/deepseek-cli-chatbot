"""给模型看的工具定义（OpenAI tools 协议）。

工具 schema 属于“模型协议”的一部分，所以放在 llm/ 层：
Service 只关心“调用哪个工具、怎么处理结果”，不关心 JSON Schema 长什么样。
"""

from __future__ import annotations

SEARCH_WEB = "search_web"

SEARCH_WEB_TOOL: dict[str, object] = {
    "type": "function",
    "function": {
        "name": SEARCH_WEB,
        "description": "当需要最新信息、事实核查或用户要求联网搜索时，搜索互联网。",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "搜索关键词"},
                "count": {"type": "integer", "description": "返回结果数量，默认 3"},
            },
            "required": ["query"],
        },
    },
}

TOOLS: list[dict[str, object]] = [SEARCH_WEB_TOOL]
