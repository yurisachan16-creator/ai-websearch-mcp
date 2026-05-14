from ai_websearch_mcp.doctor import build_doctor_report
from ai_websearch_mcp.models import AnswerWithCitations, FetchedDocument, SearchResult
from ai_websearch_mcp.providers.base import BaseProvider, ProviderCapability
from ai_websearch_mcp.providers.registry import ProviderRegistry


class SearchOnlyProvider(BaseProvider):
    name = "search-only"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH}
    required_env = ()


class FullProvider(BaseProvider):
    name = "full"
    tier = "core"
    capabilities = {
        ProviderCapability.SEARCH,
        ProviderCapability.FETCH,
        ProviderCapability.ANSWER,
    }
    required_env = ()


def test_doctor_report_summarizes_configured_providers():
    registry = ProviderRegistry([SearchOnlyProvider(), FullProvider()])

    report = build_doctor_report(registry=registry)

    assert "AI WebSearch MCP Doctor" in report
    assert "search-only" in report
    assert "full" in report
    assert "search, fetch, answer" in report
