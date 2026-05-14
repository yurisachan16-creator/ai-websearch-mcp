import os

from ai_websearch_mcp.config import AppConfig
from ai_websearch_mcp.models import ProviderStatus, SearchResult, ToolError


def test_search_result_serializes_to_agent_friendly_shape():
    result = SearchResult(
        title="Tavily Docs",
        url="https://docs.tavily.com",
        snippet="Search API documentation",
        rank=1,
        provider="tavily",
        published_date="2026-05-01",
    )

    assert result.to_dict() == {
        "title": "Tavily Docs",
        "url": "https://docs.tavily.com",
        "snippet": "Search API documentation",
        "rank": 1,
        "provider": "tavily",
        "published_date": "2026-05-01",
    }


def test_tool_error_has_stable_code_message_and_action():
    error = ToolError(
        code="missing_api_key",
        message="BRAVE_SEARCH_API_KEY is not configured.",
        action="Set BRAVE_SEARCH_API_KEY or choose another provider.",
        provider="brave",
    )

    assert error.to_dict()["error"] == {
        "code": "missing_api_key",
        "message": "BRAVE_SEARCH_API_KEY is not configured.",
        "action": "Set BRAVE_SEARCH_API_KEY or choose another provider.",
        "provider": "brave",
    }


def test_config_env_overrides_file(tmp_path, monkeypatch):
    config_file = tmp_path / "config.toml"
    config_file.write_text(
        """
default_search_provider = "exa"
default_fetch_provider = "firecrawl"

[providers.brave]
api_key = "from-file"
enabled = true
""",
        encoding="utf-8",
    )
    monkeypatch.setenv("AI_WEBSEARCH_CONFIG", str(config_file))
    monkeypatch.setenv("BRAVE_SEARCH_API_KEY", "from-env")

    config = AppConfig.load()

    assert config.default_search_provider == "exa"
    assert config.default_fetch_provider == "firecrawl"
    assert config.provider_api_key("brave") == "from-env"


def test_provider_status_reports_missing_env():
    status = ProviderStatus(
        name="tavily",
        tier="core",
        available=False,
        missing_env=["TAVILY_API_KEY"],
        capabilities=["search", "fetch"],
        last_error=None,
    )

    assert status.to_dict()["missing_env"] == ["TAVILY_API_KEY"]
