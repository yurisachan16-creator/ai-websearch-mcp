import pytest

from ai_websearch_mcp.config import AppConfig, ProviderConfig
from ai_websearch_mcp.models import AnswerWithCitations, FetchedDocument, SearchResult, ToolError
from ai_websearch_mcp.providers.base import BaseProvider, ProviderCapability
from ai_websearch_mcp.providers.registry import ProviderRegistry
from ai_websearch_mcp.server import mcp
from ai_websearch_mcp.tools import web_answer, web_fetch, web_search


class SearchOnlyProvider(BaseProvider):
    name = "search-only"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH}
    required_env = ()

    async def search(self, query, *, limit=5, locale=None, recency_days=None, domains=None):
        return [
            SearchResult(
                title=f"Result for {query}",
                url="https://example.com",
                snippet="Example snippet",
                rank=1,
                provider=self.name,
            )
        ]


class FullProvider(BaseProvider):
    name = "full"
    tier = "core"
    capabilities = {
        ProviderCapability.SEARCH,
        ProviderCapability.FETCH,
        ProviderCapability.ANSWER,
    }
    required_env = ()

    async def search(self, query, *, limit=5, locale=None, recency_days=None, domains=None):
        return [
            SearchResult(
                title="Full result",
                url="https://example.com/doc",
                snippet="Full snippet",
                rank=1,
                provider=self.name,
            )
        ]

    async def fetch(self, urls, *, max_chars=8000, render_js=False):
        return [
            FetchedDocument(
                url=urls[0],
                final_url=urls[0],
                title="Fetched",
                content="Document content",
                content_type="text/html",
                truncated=False,
                provider=self.name,
            )
        ]

    async def answer(self, query, *, max_sources=5, citations_required=True):
        return AnswerWithCitations(
            answer=f"Answer for {query}",
            citations=[{"url": "https://example.com/doc", "title": "Fetched"}],
            provider=self.name,
            search_results=[],
        )


@pytest.mark.asyncio
async def test_mcp_exposes_clean_tool_names():
    tools = await mcp.list_tools()

    assert [tool.name for tool in tools] == [
        "web_search",
        "web_fetch",
        "web_answer",
        "provider_status",
    ]


@pytest.mark.asyncio
async def test_registry_auto_selects_first_available_capable_provider():
    registry = ProviderRegistry([SearchOnlyProvider(), FullProvider()])

    provider = registry.select("auto", ProviderCapability.FETCH)

    assert provider.name == "full"


@pytest.mark.asyncio
async def test_registry_does_not_select_disabled_provider():
    config = AppConfig(providers={"search-only": ProviderConfig(name="search-only", enabled=False)})
    registry = ProviderRegistry([SearchOnlyProvider(config)])

    payload = await web_search("python mcp", registry=registry)

    assert payload["success"] is False
    assert payload["error"]["code"] == "no_provider_available"


@pytest.mark.asyncio
async def test_web_search_returns_normalized_results():
    registry = ProviderRegistry([SearchOnlyProvider()])

    payload = await web_search("python mcp", registry=registry)

    assert payload["success"] is True
    assert payload["results"][0]["provider"] == "search-only"


@pytest.mark.asyncio
async def test_unsupported_capability_returns_structured_error():
    registry = ProviderRegistry([SearchOnlyProvider()])

    payload = await web_fetch(["https://example.com"], provider="search-only", registry=registry)

    assert payload == ToolError(
        code="unsupported_capability",
        message="Provider 'search-only' does not support fetch.",
        action="Choose a provider with fetch capability or call provider_status.",
        provider="search-only",
    ).to_dict()


@pytest.mark.asyncio
async def test_web_answer_uses_answer_capability():
    registry = ProviderRegistry([FullProvider()])

    payload = await web_answer("what changed?", registry=registry)

    assert payload["success"] is True
    assert payload["answer"]["provider"] == "full"
