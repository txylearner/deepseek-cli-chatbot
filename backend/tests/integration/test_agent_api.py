"""POST /agent：工具调用、降级、错误码、历史落库与 /api 别名。"""

from __future__ import annotations

from chatbot.repositories.search_repository import SearchResult
from tests.harness import completion, message, tool_call


def _script(client, *responses) -> None:
    """往假客户端里追加脚本化响应。"""
    client.completions.responses.extend(responses)


def test_agent_tool_call_returns_steps_and_sources(agent_api, fake_agent_client, fake_search) -> None:
    fake_search.results = [
        SearchResult("A", "https://a.example", "sa"),
        SearchResult("B", "https://b.example", "sb"),
    ]
    _script(
        fake_agent_client,
        completion(message(tool_calls=[tool_call(arguments='{"query": "DeepSeek 新模型"}')])),
        completion(message(content="根据搜索结果，……")),
    )

    response = agent_api.post(
        "/agent", json={"session_id": "u1", "message": "最近 DeepSeek 有什么新模型？"}
    )

    assert response.status_code == 200
    body = response.json()
    assert body["session_id"] == "u1"
    assert body["reply"] == "根据搜索结果，……"
    assert body["steps"] == [{"type": "search", "query": "DeepSeek 新模型", "count": 2}]
    assert body["sources"] == [
        {"title": "A", "url": "https://a.example"},
        {"title": "B", "url": "https://b.example"},
    ]
    assert fake_search.calls == [("DeepSeek 新模型", 3)]

    history = agent_api.get("/sessions/u1/messages").json()["messages"]
    assert [(item["role"], item["content"]) for item in history] == [
        ("user", "最近 DeepSeek 有什么新模型？"),
        ("assistant", "根据搜索结果，……"),
    ]


def test_agent_degrades_when_search_fails(agent_api, fake_agent_client, fake_search) -> None:
    fake_search.error = RuntimeError("search down")
    _script(
        fake_agent_client,
        completion(message(tool_calls=[tool_call()])),
        completion(message(content="搜索暂时不可用，我先直接回答。")),
    )

    response = agent_api.post("/agent", json={"session_id": "u1", "message": "查一下"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "搜索暂时不可用，我先直接回答。"
    assert body["steps"] == [{"type": "search", "query": "DeepSeek 新模型", "count": 0}]
    assert body["sources"] == []
    tool_message = [
        item for item in fake_agent_client.completions.calls[1]["messages"] if item["role"] == "tool"
    ][0]
    assert "search down" in tool_message["content"]


def test_agent_without_tool_calls_writes_one_turn(agent_api, fake_agent_client, fake_search) -> None:
    _script(fake_agent_client, completion(message(content="直接回答")))

    response = agent_api.post("/agent", json={"session_id": "u2", "message": "你好"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "直接回答"
    assert body["steps"] == []
    assert body["sources"] == []
    assert fake_search.calls == []
    assert len(agent_api.get("/sessions/u2/messages").json()["messages"]) == 2


def test_agent_model_failure_returns_502_without_half_turn(agent_api, fake_agent_client) -> None:
    # 不塞脚本：假客户端会抛 AssertionError，模拟上游失败
    response = agent_api.post("/agent", json={"session_id": "u3", "message": "你好"})

    assert response.status_code == 502
    assert "Agent" in response.json()["detail"]
    assert agent_api.get("/sessions").json()["sessions"] == []


def test_agent_rejects_empty_message(agent_api) -> None:
    response = agent_api.post("/agent", json={"session_id": "u1", "message": "   "})

    assert response.status_code == 400
    assert response.json()["detail"] == "message 不能为空"
    assert agent_api.get("/sessions").json()["sessions"] == []


def test_agent_response_never_leaks_api_key(agent_api, fake_agent_client) -> None:
    _script(fake_agent_client, completion(message(content="ok")))

    response = agent_api.post("/agent", json={"session_id": "u1", "message": "hi"})

    assert "sk-test" not in response.text
    assert "DEEPSEEK" not in response.text.upper()


def test_agent_stops_after_max_steps(agent_api, fake_agent_client, fake_search) -> None:
    fake_search.results = [SearchResult("A", "https://a.example", "s")]
    _script(
        fake_agent_client,
        *[completion(message(tool_calls=[tool_call()])) for _ in range(5)],
    )
    _script(fake_agent_client, completion(message(content="基于已有结果回答")))

    response = agent_api.post("/agent", json={"session_id": "u1", "message": "一直查"})

    assert response.status_code == 200
    body = response.json()
    assert body["reply"] == "基于已有结果回答"
    assert len(body["steps"]) == 5
    assert len(fake_search.calls) == 5
    # 来源去重：5 轮查到同一条
    assert body["sources"] == [{"title": "A", "url": "https://a.example"}]


def test_api_prefix_alias_is_available(agent_api, fake_agent_client) -> None:
    _script(fake_agent_client, completion(message(content="走 /api 前缀")))

    assert agent_api.get("/api/health").json()["status"] == "ok"
    response = agent_api.post("/api/agent", json={"session_id": "u1", "message": "hi"})

    assert response.status_code == 200
    assert response.json()["reply"] == "走 /api 前缀"
