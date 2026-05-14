"""Configuration loading for the WebSearch MCP server."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Mapping, Optional

try:  # Python 3.11+
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - only used on Python 3.10
    import tomli as tomllib  # type: ignore


ENV_BY_PROVIDER = {
    "anthropic": "ANTHROPIC_API_KEY",
    "brave": "BRAVE_SEARCH_API_KEY",
    "exa": "EXA_API_KEY",
    "firecrawl": "FIRECRAWL_API_KEY",
    "linkup": "LINKUP_API_KEY",
    "openai": "OPENAI_API_KEY",
    "parallel": "PARALLEL_API_KEY",
    "perplexity": "PERPLEXITY_API_KEY",
    "searchapi": "SEARCHAPI_API_KEY",
    "searxng": "SEARXNG_URL",
    "serpapi": "SERPAPI_API_KEY",
    "serper": "SERPER_API_KEY",
    "tavily": "TAVILY_API_KEY",
}


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    enabled: bool = True


@dataclass(frozen=True)
class AppConfig:
    default_search_provider: str = "auto"
    default_fetch_provider: str = "auto"
    default_answer_provider: str = "auto"
    request_timeout_seconds: float = 15.0
    max_download_bytes: int = 2_000_000
    providers: Dict[str, ProviderConfig] = field(default_factory=dict)

    @classmethod
    def load(
        cls,
        *,
        env: Optional[Mapping[str, str]] = None,
        config_path: Optional[Path] = None,
    ) -> "AppConfig":
        environment = env or os.environ
        path = config_path or _config_path_from_env(environment)
        raw = _load_toml(path) if path else {}
        provider_entries = raw.get("providers", {}) if isinstance(raw.get("providers"), dict) else {}

        providers: Dict[str, ProviderConfig] = {}
        for name, env_key in ENV_BY_PROVIDER.items():
            file_cfg = provider_entries.get(name, {})
            if not isinstance(file_cfg, dict):
                file_cfg = {}
            env_value = environment.get(env_key)
            providers[name] = ProviderConfig(
                name=name,
                api_key=(env_value or file_cfg.get("api_key") or "").strip() or None,
                base_url=(file_cfg.get("base_url") or environment.get(f"{env_key}_URL") or "").strip()
                or None,
                enabled=bool(file_cfg.get("enabled", True)),
            )

        return cls(
            default_search_provider=str(raw.get("default_search_provider", "auto")),
            default_fetch_provider=str(raw.get("default_fetch_provider", "auto")),
            default_answer_provider=str(raw.get("default_answer_provider", "auto")),
            request_timeout_seconds=float(raw.get("request_timeout_seconds", 15.0)),
            max_download_bytes=int(raw.get("max_download_bytes", 2_000_000)),
            providers=providers,
        )

    def provider_api_key(self, provider: str) -> Optional[str]:
        cfg = self.providers.get(provider)
        return cfg.api_key if cfg else None

    def provider_base_url(self, provider: str) -> Optional[str]:
        cfg = self.providers.get(provider)
        return cfg.base_url if cfg else None


def _config_path_from_env(env: Mapping[str, str]) -> Optional[Path]:
    value = env.get("AI_WEBSEARCH_CONFIG", "").strip()
    if value:
        return Path(value).expanduser()
    default_path = Path.home() / ".config" / "ai-websearch-mcp" / "config.toml"
    return default_path if default_path.exists() else None


def _load_toml(path: Path) -> Dict[str, object]:
    with path.open("rb") as handle:
        return tomllib.load(handle)

