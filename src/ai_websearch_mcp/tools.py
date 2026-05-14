"""Tool functions shared by the MCP server, CLI, and tests."""

from __future__ import annotations

from typing import Iterable, Optional, Sequence

from ai_websearch_mcp.models import ProviderError
from ai_websearch_mcp.providers.base import ProviderCapability
from ai_websearch_mcp.providers.registry import ProviderRegistry


async def web_search(
    query: str,
    *,
    provider: str = "auto",
    limit: int = 5,
    locale: Optional[str] = None,
    recency_days: Optional[int] = None,
    domains: Optional[Iterable[str]] = None,
    registry: Optional[ProviderRegistry] = None,
) -> dict:
    registry = registry or ProviderRegistry.default()
    try:
        selected = registry.select(provider, ProviderCapability.SEARCH)
        results = await selected.search(
            query,
            limit=_bounded_int(limit, default=5, minimum=1, maximum=20),
            locale=locale,
            recency_days=recency_days,
            domains=domains,
        )
        return {"success": True, "provider": selected.name, "results": [r.to_dict() for r in results]}
    except ProviderError as exc:
        return exc.error.to_dict()
    except Exception as exc:  # noqa: BLE001 - tools must not crash the MCP server
        return {
            "success": False,
            "error": {
                "code": "tool_failed",
                "message": str(exc),
                "action": "Check provider_status and retry with a different provider.",
                "provider": provider if provider != "auto" else None,
            },
        }


async def web_fetch(
    urls: Sequence[str],
    *,
    provider: str = "auto",
    max_chars: int = 8000,
    render_js: bool = False,
    registry: Optional[ProviderRegistry] = None,
) -> dict:
    registry = registry or ProviderRegistry.default()
    try:
        selected = registry.select(provider, ProviderCapability.FETCH)
        documents = await selected.fetch(
            urls,
            max_chars=_bounded_int(max_chars, default=8000, minimum=500, maximum=50_000),
            render_js=render_js,
        )
        return {
            "success": True,
            "provider": selected.name,
            "documents": [document.to_dict() for document in documents],
        }
    except ProviderError as exc:
        return exc.error.to_dict()
    except Exception as exc:  # noqa: BLE001
        return {
            "success": False,
            "error": {
                "code": "tool_failed",
                "message": str(exc),
                "action": "Check the URL, provider configuration, and provider_status.",
                "provider": provider if provider != "auto" else None,
            },
        }


async def web_answer(
    query: str,
    *,
    provider: str = "auto",
    max_sources: int = 5,
    citations_required: bool = True,
    registry: Optional[ProviderRegistry] = None,
) -> dict:
    registry = registry or ProviderRegistry.default()
    try:
        selected = registry.select(provider, ProviderCapability.ANSWER)
        answer = await selected.answer(
            query,
            max_sources=_bounded_int(max_sources, default=5, minimum=1, maximum=10),
            citations_required=citations_required,
        )
        return {"success": True, "answer": answer.to_dict()}
    except ProviderError as exc:
        return exc.error.to_dict()
    except Exception as exc:  # noqa: BLE001
        return {
            "success": False,
            "error": {
                "code": "tool_failed",
                "message": str(exc),
                "action": "Retry with a different answer provider or call web_search instead.",
                "provider": provider if provider != "auto" else None,
            },
        }


async def provider_status(
    *,
    include_live_check: bool = False,
    registry: Optional[ProviderRegistry] = None,
) -> dict:
    del include_live_check
    registry = registry or ProviderRegistry.default()
    return {"success": True, "providers": registry.statuses()}


def _bounded_int(value: object, *, default: int, minimum: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        parsed = default
    return min(max(parsed, minimum), maximum)

