"""搜索数据源：Repository 层对“外部搜索”的抽象。

分层规则（与 Controller / Service / Repository 一致）：
    路由   只做 HTTP 翻译；
    Service 负责业务规则（去重、截断、降级说话方式）；
    Repository 只负责“数据从哪来”——这里是 DeepSeek 搜索接口。

失败处理：底层异常统一翻译成 SearchError 抛出，由 Agent 循环捕获后
作为工具结果回传给模型（搜索失败不能变成 500）。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import httpx

from ..core.config import Settings, get_settings
from ..core.exceptions import SearchError

DEFAULT_COUNT = 3
MAX_COUNT = 5
MAX_SUMMARY_CHARS = 500


@dataclass(frozen=True)
class SearchResult:
    """一条搜索结果的领域形态：与外部 JSON 字段解耦。"""

    title: str
    url: str
    summary: str


class SearchRepository(Protocol):
    """数据源抽象：换 Tavily / Bing / Serper 只需实现同一个方法。"""

    def search(self, query: str, count: int = DEFAULT_COUNT) -> list[SearchResult]: ...


def clamp_count(value: Any, default: int = DEFAULT_COUNT) -> int:
    """模型给的 count 不可信：解析失败用默认值，超出范围夹到 1..5。"""
    try:
        number = int(value)
    except (TypeError, ValueError):
        number = default
    return max(1, min(number, MAX_COUNT))


def normalize_results(items: Any, limit: int = DEFAULT_COUNT) -> list[SearchResult]:
    """外部结果 → 领域对象：丢无 url、按 url 去重、截断 summary、限制条数。"""
    results: list[SearchResult] = []
    seen: set[str] = set()
    for item in items or []:
        if not isinstance(item, dict):
            continue
        url = str(item.get("url") or "").strip()
        if not url or url in seen:
            continue
        seen.add(url)
        results.append(
            SearchResult(
                title=str(item.get("title") or "").strip(),
                url=url,
                summary=str(item.get("summary") or "").strip()[:MAX_SUMMARY_CHARS],
            )
        )
        if len(results) >= limit:
            break
    return results


class DeepSeekSearchRepository:
    """调 DeepSeek 搜索接口，把网页结果整理成 SearchResult。"""

    def __init__(self, api_key: str, *, url: str, timeout: float = 15.0) -> None:
        self._api_key = (api_key or "").strip()
        self._url = url
        self._timeout = timeout

    @classmethod
    def from_settings(cls, settings: Settings) -> "DeepSeekSearchRepository":
        return cls(
            settings.api_key_value,
            url=settings.search_url,
            timeout=settings.search_timeout,
        )

    def search(self, query: str, count: int = DEFAULT_COUNT) -> list[SearchResult]:
        keyword = (query or "").strip()
        if not keyword:
            return []
        if not self._api_key:
            raise SearchError("未配置搜索密钥")
        limit = clamp_count(count)
        try:
            response = httpx.post(
                self._url,
                headers={"Authorization": f"Bearer {self._api_key}"},
                json={"query": keyword, "count": limit, "need_content": False},
                timeout=self._timeout,
            )
            response.raise_for_status()
            payload = response.json()
        except Exception as exc:  # noqa: BLE001 - 网络/解析错误一律视为数据源失败
            raise SearchError(f"{type(exc).__name__}: {exc}") from exc

        items = payload.get("results", []) if isinstance(payload, dict) else []
        return normalize_results(items, limit=limit)


def search_web(query: str, count: int = DEFAULT_COUNT) -> list[SearchResult]:
    """稳定接缝：换搜索供应商时只改这里，Agent 循环与提示词都不用动。"""
    return DeepSeekSearchRepository.from_settings(get_settings()).search(query, count)
