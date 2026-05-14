"""MCP stdio server entry point."""

from __future__ import annotations

from typing import List, Optional

from mcp.server.fastmcp import FastMCP

from ai_websearch_mcp.tools import provider_status, web_answer, web_fetch, web_search

mcp = FastMCP("ai-websearch-mcp")


@mcp.tool(name="web_search")
async def web_search_tool(
    query: str,
    provider: str = "auto",
    limit: int = 5,
    locale: Optional[str] = None,
    recency_days: Optional[int] = None,
    domains: Optional[List[str]] = None,
) -> dict:
    """Search the web and return normalized title/url/snippet results."""
    return await web_search(
        query,
        provider=provider,
        limit=limit,
        locale=locale,
        recency_days=recency_days,
        domains=domains,
    )


@mcp.tool(name="web_fetch")
async def web_fetch_tool(
    urls: List[str],
    provider: str = "auto",
    max_chars: int = 8000,
    render_js: bool = False,
) -> dict:
    """Fetch URLs and return normalized markdown/text documents."""
    return await web_fetch(urls, provider=provider, max_chars=max_chars, render_js=render_js)


@mcp.tool(name="web_answer")
async def web_answer_tool(
    query: str,
    provider: str = "auto",
    max_sources: int = 5,
    citations_required: bool = True,
) -> dict:
    """Return a cited answer from providers that support answer generation."""
    return await web_answer(
        query,
        provider=provider,
        max_sources=max_sources,
        citations_required=citations_required,
    )


@mcp.tool(name="provider_status")
async def provider_status_tool(include_live_check: bool = False) -> dict:
    """Report provider tiers, capabilities, and missing configuration."""
    return await provider_status(include_live_check=include_live_check)


def run_stdio() -> None:
    mcp.run(transport="stdio")
