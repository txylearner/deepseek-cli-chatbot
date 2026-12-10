"""搜索仓库：结果归一化、参数夹取、异常翻译。"""

from __future__ import annotations

import httpx
import pytest

from chatbot.core.exceptions import SearchError
from chatbot.repositories.search_repository import (
    DeepSeekSearchRepository,
    clamp_count,
    normalize_results,
)


class FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200) -> None:
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self) -> None:
        if self.status_code < 400:
            return
        request = httpx.Request("POST", "https://example.test/search")
        response = httpx.Response(self.status_code, request=request)
        raise httpx.HTTPStatusError("boom", request=request, response=response)

    def json(self) -> dict:
        return self._payload


def test_normalize_dedupes_by_url_and_truncates_summary() -> None:
    items = [
        {"title": "A", "url": "https://a.example", "summary": "x" * 800},
        {"title": "A 重复", "url": "https://a.example", "summary": "dup"},
        {"title": "没有链接", "url": "", "summary": "skip"},
        {"title": "C", "url": "https://c.example", "summary": "c"},
    ]

    results = normalize_results(items, limit=2)

    assert [item.url for item in results] == ["https://a.example", "https://c.example"]
    assert len(results[0].summary) == 500
    assert results[0].title == "A"


def test_clamp_count_keeps_value_in_range() -> None:
    assert clamp_count(None) == 3
    assert clamp_count("not-a-number") == 3
    assert clamp_count(0) == 1
    assert clamp_count(9) == 5
    assert clamp_count("2") == 2


def test_search_posts_expected_payload(monkeypatch) -> None:
    captured: dict = {}

    def fake_post(url: str, **kwargs):
        captured["url"] = url
        captured.update(kwargs)
        return FakeResponse(
            {
                "results": [
                    {"title": "A", "url": "https://a.example", "summary": "sa"},
                    {"title": "B", "url": "https://b.example", "summary": "sb"},
                    {"title": "C", "url": "https://c.example", "summary": "sc"},
                ]
            }
        )

    monkeypatch.setattr("chatbot.repositories.search_repository.httpx.post", fake_post)
    repository = DeepSeekSearchRepository(
        "sk-test", url="https://example.test/search", timeout=5.0
    )

    results = repository.search("DeepSeek", 2)

    assert captured["url"] == "https://example.test/search"
    assert captured["json"] == {"query": "DeepSeek", "count": 2, "need_content": False}
    assert captured["headers"]["Authorization"] == "Bearer sk-test"
    assert captured["timeout"] == 5.0
    assert [item.url for item in results] == ["https://a.example", "https://b.example"]


def test_network_error_is_wrapped_as_search_error(monkeypatch) -> None:
    def boom(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr("chatbot.repositories.search_repository.httpx.post", boom)
    repository = DeepSeekSearchRepository("sk-test", url="https://example.test/search")

    with pytest.raises(SearchError) as excinfo:
        repository.search("DeepSeek")

    assert "ConnectError" in str(excinfo.value)


def test_blank_query_returns_empty_without_request(monkeypatch) -> None:
    def fail(*args, **kwargs):
        raise AssertionError("空关键词不应该发请求")

    monkeypatch.setattr("chatbot.repositories.search_repository.httpx.post", fail)
    repository = DeepSeekSearchRepository("sk-test", url="https://example.test/search")

    assert repository.search("   ") == []


def test_missing_api_key_is_a_search_error() -> None:
    repository = DeepSeekSearchRepository("  ", url="https://example.test/search")

    with pytest.raises(SearchError):
        repository.search("DeepSeek")
