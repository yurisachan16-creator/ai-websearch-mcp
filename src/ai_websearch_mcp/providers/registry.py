"""Provider registry and auto-selection."""

from __future__ import annotations

from typing import Iterable, List, Optional

from ai_websearch_mcp.config import AppConfig
from ai_websearch_mcp.models import ProviderError
from ai_websearch_mcp.providers.base import BaseProvider, ProviderCapability


class ProviderRegistry:
    def __init__(self, providers: Iterable[BaseProvider]) -> None:
        self.providers = {provider.name: provider for provider in providers}

    @classmethod
    def default(cls, config: Optional[AppConfig] = None) -> "ProviderRegistry":
        from ai_websearch_mcp.providers.http_providers import default_providers

        cfg = config or AppConfig.load()
        return cls(default_providers(cfg))

    def select(self, provider: str, capability: ProviderCapability) -> BaseProvider:
        if provider and provider != "auto":
            selected = self.providers.get(provider)
            if selected is None:
                raise ProviderError(
                    "unknown_provider",
                    f"Provider '{provider}' is not registered.",
                    "Call provider_status to see available providers.",
                    provider=provider,
                )
            if capability not in selected.capabilities:
                raise ProviderError(
                    "unsupported_capability",
                    f"Provider '{provider}' does not support {capability.value}.",
                    f"Choose a provider with {capability.value} capability or call provider_status.",
                    provider=provider,
                )
            if not selected.available():
                missing = ", ".join(selected.missing_env())
                raise ProviderError(
                    "missing_api_key",
                    f"Provider '{provider}' is missing required configuration: {missing}.",
                    f"Set {missing} or choose another provider.",
                    provider=provider,
                )
            return selected

        for candidate in self.providers.values():
            if capability in candidate.capabilities and candidate.available():
                return candidate

        raise ProviderError(
            "no_provider_available",
            f"No available provider supports {capability.value}.",
            "Configure a provider key or install a local provider, then call provider_status.",
        )

    def statuses(self) -> List[dict]:
        return [provider.status().to_dict() for provider in self.providers.values()]

