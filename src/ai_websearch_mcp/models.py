"""Stable response models exposed by the MCP tools."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


def _drop_none(data: Dict[str, Any]) -> Dict[str, Any]:
    return {key: value for key, value in data.items() if value is not None}


@dataclass(frozen=True)
class SearchResult:
    title: str
    url: str
    snippet: str
    rank: int
    provider: str
    published_date: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _drop_none(
            {
                "title": self.title,
                "url": self.url,
                "snippet": self.snippet,
                "rank": self.rank,
                "provider": self.provider,
                "published_date": self.published_date,
            }
        )


@dataclass(frozen=True)
class FetchedDocument:
    url: str
    final_url: str
    title: str
    content: str
    content_type: str
    truncated: bool
    provider: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "final_url": self.final_url,
            "title": self.title,
            "content": self.content,
            "content_type": self.content_type,
            "truncated": self.truncated,
            "provider": self.provider,
        }


@dataclass(frozen=True)
class AnswerWithCitations:
    answer: str
    citations: List[Dict[str, Any]]
    provider: str
    search_results: List[SearchResult] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "answer": self.answer,
            "citations": self.citations,
            "provider": self.provider,
            "search_results": [result.to_dict() for result in self.search_results],
        }


@dataclass(frozen=True)
class ProviderStatus:
    name: str
    tier: str
    available: bool
    missing_env: List[str]
    capabilities: List[str]
    last_error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return _drop_none(
            {
                "name": self.name,
                "tier": self.tier,
                "available": self.available,
                "missing_env": self.missing_env,
                "capabilities": self.capabilities,
                "last_error": self.last_error,
            }
        )


@dataclass(frozen=True)
class ToolError:
    code: str
    message: str
    action: str
    provider: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "success": False,
            "error": _drop_none(
                {
                    "code": self.code,
                    "message": self.message,
                    "action": self.action,
                    "provider": self.provider,
                }
            ),
        }


class ProviderError(Exception):
    """Provider failure that can be safely returned to an agent."""

    def __init__(
        self,
        code: str,
        message: str,
        action: str,
        *,
        provider: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.error = ToolError(code=code, message=message, action=action, provider=provider)

