"""Agent 循环的纯逻辑：工具调用、降级、坏参数、轮数封顶。"""

from __future__ import annotations

from chatbot.repositories.search_repository import SearchResult
from chatbot.services.agent_loop import FORCE_ANSWER_PROMPT, run_agent
from tests.harness import (
    FakeAgentClient,
    FakeSearchRepository,
    completion,
    message,
    tool_call,
)

BASE_MESSAGES = [
    {"role": "system", "content": "系统提示"},
    {"role": "user", "content": "最近 DeepSeek 有什么新模型？"},
]


def _run(client: FakeAgentClient, search: FakeSearchRepository, **kwargs):
    return run_agent(BASE_MESSAGES, client=client, model="deepseek-chat", search=search, **kwargs)


def test_tool_call_then_final_answer() -> None:
    client = FakeAgentClient(
        [
            completion(message(tool_calls=[tool_call(arguments='{"query": "DeepSeek 新模型"}')])),
            completion(message(content="根据搜索结果，……")),
        ]
    )
    search = FakeSearchRepository(
        [SearchResult("A", "https://a.example", "sa"), SearchResult("B", "https://b.example", "sb")]
    )

    run = _run(client, search)

    assert run.reply == "根据搜索结果，……"
    assert run.steps == [{"type": "search", "query": "DeepSeek 新模型", "count": 2}]
    assert [item["url"] for item in run.sources] == ["https://a.example", "https://b.example"]
    assert search.calls == [("DeepSeek 新模型", 3)]

    first_call, second_call = client.completions.calls
    assert first_call["tools"][0]["function"]["name"] == "search_web"
    assert first_call["tool_choice"] == "auto"
    # 第二次请求里必须带上 role="tool" 的结果，否则模型看不到搜索内容
    tool_messages = [m for m in second_call["messages"] if m["role"] == "tool"]
    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_1"
    assert "https://a.example" in tool_messages[0]["content"]


def test_search_failure_is_reported_back_to_the_model() -> None:
    client = FakeAgentClient(
        [
            completion(message(tool_calls=[tool_call()])),
            completion(message(content="抱歉，搜索暂时不可用，我先按已有知识回答。")),
        ]
    )
    search = FakeSearchRepository(error=RuntimeError("boom"))

    run = _run(client, search)

    assert run.reply.startswith("抱歉")
    assert run.steps == [{"type": "search", "query": "DeepSeek 新模型", "count": 0}]
    assert run.sources == []
    tool_message = [m for m in client.completions.calls[1]["messages"] if m["role"] == "tool"][0]
    assert "boom" in tool_message["content"]


def test_no_tool_calls_returns_directly() -> None:
    client = FakeAgentClient([completion(message(content="直接回答"))])
    search = FakeSearchRepository()

    run = _run(client, search)

    assert run.reply == "直接回答"
    assert run.steps == []
    assert run.sources == []
    assert search.calls == []
    assert len(client.completions.calls) == 1


def test_max_steps_forces_final_answer_without_tools() -> None:
    responses = [completion(message(tool_calls=[tool_call()])) for _ in range(5)]
    responses.append(completion(message(content="基于已有结果收口")))
    client = FakeAgentClient(responses)
    search = FakeSearchRepository([SearchResult("A", "https://a.example", "s")])

    run = _run(client, search, max_steps=5)

    assert len(client.completions.calls) == 6
    assert len(run.steps) == 5
    assert run.reply == "基于已有结果收口"
    final_call = client.completions.calls[-1]
    assert "tools" not in final_call
    assert final_call["messages"][-1] == {"role": "user", "content": FORCE_ANSWER_PROMPT}


def test_broken_arguments_and_unknown_tool_do_not_crash() -> None:
    client = FakeAgentClient(
        [
            completion(
                message(
                    tool_calls=[
                        tool_call(call_id="c1", arguments="{not-json"),
                        tool_call(call_id="c2", name="delete_everything"),
                    ]
                )
            ),
            completion(message(content="ok")),
        ]
    )
    search = FakeSearchRepository()

    run = _run(client, search)

    assert run.reply == "ok"
    assert run.steps == [{"type": "search", "query": "", "count": 0}]
    assert search.calls == []
    tool_messages = [m for m in client.completions.calls[1]["messages"] if m["role"] == "tool"]
    assert len(tool_messages) == 2
    assert any("未知工具" in m["content"] for m in tool_messages)


def test_multiple_tool_calls_in_one_message() -> None:
    client = FakeAgentClient(
        [
            completion(
                message(
                    tool_calls=[
                        tool_call(call_id="c1", arguments='{"query": "A", "count": 9}'),
                        tool_call(call_id="c2", arguments='{"query": "B"}'),
                    ]
                )
            ),
            completion(message(content="两个都查了")),
        ]
    )
    search = FakeSearchRepository([SearchResult("A", "https://a.example", "s")])

    run = _run(client, search)

    assert run.reply == "两个都查了"
    assert [step["query"] for step in run.steps] == ["A", "B"]
    # count 被夹到 1..5：模型给的 9 不会原样透传
    assert search.calls[0] == ("A", 5)
