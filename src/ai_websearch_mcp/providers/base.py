"""Provider interfaces and shared helpers."""

from __future__ import annotations

from enum import Enum
from typing import Iterable, List, Optional, Sequence

from ai_websearch_mcp.config import AppConfig
from ai_websearch_mcp.models import (
    AnswerWithCitations,
    FetchedDocument,
    ProviderStatus,
    SearchResult,
)


class ProviderCapability(str, Enum):
    SEARCH = "search"
    FETCH = "fetch"
    ANSWER = "answer"


class BaseProvider:
    name = "base"
    tier = "experimental"
    capabilities: set[ProviderCapability] = set()
    required_env: Sequence[str] = ()

    def __init__(self, config: Optional[AppConfig] = None) -> None:
        self.config = config or AppConfig.load()
        self.last_error: Optional[str] = None

    def missing_env(self) -> List[str]:
        cfg = self.config.providers.get(self.name)
        if cfg and not cfg.enabled:
            return []
        return [env for env in self.required_env if not _env_value(self.config, self.name, env)]

    def available(self) -> bool:
        cfg = self.config.providers.get(self.name)
        if cfg and not cfg.enabled:
            return False
        return not self.missing_env()

    def disabled_reason(self) -> Optional[str]:
        cfg = self.config.providers.get(self.name)
        if cfg and not cfg.enabled:
            return "disabled in config"
        return None

    def status(self) -> ProviderStatus:
        capability_order = [
            ProviderCapability.SEARCH,
            ProviderCapability.FETCH,
            ProviderCapability.ANSWER,
        ]
        return ProviderStatus(
            name=self.name,
            tier=self.tier,
            available=self.available(),
            missing_env=self.missing_env(),
            capabilities=[
                capability.value for capability in capability_order if capability in self.capabilities
            ],
            last_error=self.last_error or self.disabled_reason(),
        )

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        raise NotImplementedError

    async def fetch(
        self,
        urls: Sequence[str],
        *,
        max_chars: int = 8000,
        render_js: bool = False,
    ) -> List[FetchedDocument]:
        raise NotImplementedError

    async def answer(
        self,
        query: str,
        *,
        max_sources: int = 5,
        citations_required: bool = True,
    ) -> AnswerWithCitations:
        raise NotImplementedError


def _env_value(config: AppConfig, provider_name: str, env_name: str) -> Optional[str]:
    if env_name == "SEARXNG_URL":
        return config.provider_base_url(provider_name) or config.provider_api_key(provider_name)
    return config.provider_api_key(provider_name)
