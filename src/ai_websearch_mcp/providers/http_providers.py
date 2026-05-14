"""HTTP-backed provider implementations."""

from __future__ import annotations

import re
from typing import Iterable, List, Optional, Sequence
from urllib.parse import urljoin

import httpx
from bs4 import BeautifulSoup

from ai_websearch_mcp.config import AppConfig
from ai_websearch_mcp.models import AnswerWithCitations, FetchedDocument, ProviderError, SearchResult
from ai_websearch_mcp.providers.base import BaseProvider, ProviderCapability
from ai_websearch_mcp.security import (
    UrlRejected,
    validate_public_hostname_resolution,
    validate_public_http_url,
)


class BraveProvider(BaseProvider):
    name = "brave"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH}
    required_env = ("BRAVE_SEARCH_API_KEY",)

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        del recency_days, domains
        params = {"q": query, "count": min(limit, 20)}
        if locale:
            params["country"] = locale.split("-")[-1].lower()
        data = await _get_json(
            "https://api.search.brave.com/res/v1/web/search",
            params=params,
            headers={"X-Subscription-Token": self.config.provider_api_key(self.name) or ""},
            provider=self.name,
        )
        return [
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                snippet=str(item.get("description", "")),
                rank=index + 1,
                provider=self.name,
            )
            for index, item in enumerate((data.get("web") or {}).get("results", [])[:limit])
        ]


class TavilyProvider(BaseProvider):
    name = "tavily"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH, ProviderCapability.FETCH, ProviderCapability.ANSWER}
    required_env = ("TAVILY_API_KEY",)

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        payload = {
            "api_key": self.config.provider_api_key(self.name),
            "query": query,
            "max_results": min(limit, 20),
            "include_raw_content": False,
        }
        if domains:
            payload["include_domains"] = list(domains)
        if recency_days:
            payload["time_range"] = "week" if recency_days <= 7 else "month"
        del locale
        data = await _post_json("https://api.tavily.com/search", payload=payload, provider=self.name)
        return [
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                snippet=str(item.get("content", "")),
                rank=index + 1,
                provider=self.name,
                published_date=item.get("published_date"),
            )
            for index, item in enumerate(data.get("results", [])[:limit])
        ]

    async def fetch(
        self,
        urls: Sequence[str],
        *,
        max_chars: int = 8000,
        render_js: bool = False,
    ) -> List[FetchedDocument]:
        del render_js
        data = await _post_json(
            "https://api.tavily.com/extract",
            payload={"api_key": self.config.provider_api_key(self.name), "urls": list(urls)},
            provider=self.name,
        )
        documents = []
        for item in data.get("results", []):
            content = str(item.get("raw_content") or item.get("content") or "")
            documents.append(_document_from_text(item.get("url", ""), item.get("url", ""), "", content, max_chars, self.name))
        return documents

    async def answer(
        self,
        query: str,
        *,
        max_sources: int = 5,
        citations_required: bool = True,
    ) -> AnswerWithCitations:
        del citations_required
        results = await self.search(query, limit=max_sources)
        return AnswerWithCitations(
            answer="\n".join(result.snippet for result in results if result.snippet),
            citations=[{"url": result.url, "title": result.title} for result in results],
            provider=self.name,
            search_results=results,
        )


class ExaProvider(BaseProvider):
    name = "exa"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH, ProviderCapability.FETCH}
    required_env = ("EXA_API_KEY",)

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        del locale, recency_days, domains
        data = await _post_json(
            "https://api.exa.ai/search",
            payload={"query": query, "numResults": limit, "contents": {"highlights": True}},
            headers={"x-api-key": self.config.provider_api_key(self.name) or ""},
            provider=self.name,
        )
        return [
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                snippet=" ".join(item.get("highlights") or []),
                rank=index + 1,
                provider=self.name,
                published_date=item.get("publishedDate"),
            )
            for index, item in enumerate(data.get("results", [])[:limit])
        ]

    async def fetch(
        self,
        urls: Sequence[str],
        *,
        max_chars: int = 8000,
        render_js: bool = False,
    ) -> List[FetchedDocument]:
        del render_js
        data = await _post_json(
            "https://api.exa.ai/contents",
            payload={"urls": list(urls), "text": True},
            headers={"x-api-key": self.config.provider_api_key(self.name) or ""},
            provider=self.name,
        )
        return [
            _document_from_text(
                str(item.get("url", "")),
                str(item.get("url", "")),
                str(item.get("title", "")),
                str(item.get("text", "")),
                max_chars,
                self.name,
            )
            for item in data.get("results", [])
        ]


class FirecrawlProvider(BaseProvider):
    name = "firecrawl"
    tier = "core"
    capabilities = {ProviderCapability.SEARCH, ProviderCapability.FETCH}
    required_env = ("FIRECRAWL_API_KEY",)

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        del locale, recency_days, domains
        data = await _post_json(
            "https://api.firecrawl.dev/v2/search",
            payload={"query": query, "limit": limit},
            headers={"Authorization": f"Bearer {self.config.provider_api_key(self.name) or ''}"},
            provider=self.name,
        )
        raw = data.get("data") or data.get("results") or []
        return [
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                snippet=str(item.get("description") or item.get("content") or ""),
                rank=index + 1,
                provider=self.name,
            )
            for index, item in enumerate(raw[:limit])
        ]

    async def fetch(
        self,
        urls: Sequence[str],
        *,
        max_chars: int = 8000,
        render_js: bool = False,
    ) -> List[FetchedDocument]:
        documents = []
        for url in urls:
            data = await _post_json(
                "https://api.firecrawl.dev/v2/scrape",
                payload={"url": validate_public_http_url(url), "formats": ["markdown"], "waitFor": 1000 if render_js else 0},
                headers={"Authorization": f"Bearer {self.config.provider_api_key(self.name) or ''}"},
                provider=self.name,
            )
            payload = data.get("data") if isinstance(data.get("data"), dict) else data
            content = str(payload.get("markdown") or payload.get("content") or "")
            metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
            documents.append(
                _document_from_text(
                    url,
                    str(metadata.get("sourceURL") or url),
                    str(metadata.get("title") or ""),
                    content,
                    max_chars,
                    self.name,
                )
            )
        return documents


class SearXNGProvider(BaseProvider):
    name = "searxng"
    tier = "local"
    capabilities = {ProviderCapability.SEARCH}
    required_env = ("SEARXNG_URL",)

    async def search(
        self,
        query: str,
        *,
        limit: int = 5,
        locale: Optional[str] = None,
        recency_days: Optional[int] = None,
        domains: Optional[Iterable[str]] = None,
    ) -> List[SearchResult]:
        del recency_days, domains
        base_url = (self.config.provider_base_url(self.name) or self.config.provider_api_key(self.name) or "").rstrip("/")
        params = {"q": query, "format": "json"}
        if locale:
            params["language"] = locale
        data = await _get_json(f"{base_url}/search", params=params, provider=self.name)
        raw = sorted(data.get("results", []), key=lambda item: float(item.get("score", 0)), reverse=True)
        return [
            SearchResult(
                title=str(item.get("title", "")),
                url=str(item.get("url", "")),
                snippet=str(item.get("content", "")),
                rank=index + 1,
                provider=self.name,
            )
            for index, item in enumerate(raw[:limit])
        ]


class NativeFetchProvider(BaseProvider):
    name = "native"
    tier = "local"
    capabilities = {ProviderCapability.FETCH}
    required_env = ()

    async def fetch(
        self,
        urls: Sequence[str],
        *,
        max_chars: int = 8000,
        render_js: bool = False,
    ) -> List[FetchedDocument]:
        if render_js:
            raise ProviderError(
                "unsupported_capability",
                "Native fetch does not execute JavaScript.",
                "Use Firecrawl for JS-rendered pages or call web_fetch with render_js=false.",
                provider=self.name,
            )
        documents = []
        for url in urls:
            documents.append(
                await _native_fetch(
                    url,
                    max_chars=max_chars,
                    provider=self.name,
                    max_download_bytes=self.config.max_download_bytes,
                    timeout=self.config.request_timeout_seconds,
                )
            )
        return documents


class StubAnswerProvider(BaseProvider):
    """Answer-provider placeholder for APIs with model-generated cited answers."""

    def __init__(
        self,
        name: str,
        env: str,
        *,
        tier: str = "answer",
        config: Optional[AppConfig] = None,
    ) -> None:
        self.name = name
        self.required_env = (env,)
        self.tier = tier
        self.capabilities = {ProviderCapability.ANSWER}
        super().__init__(config)

    async def answer(
        self,
        query: str,
        *,
        max_sources: int = 5,
        citations_required: bool = True,
    ) -> AnswerWithCitations:
        del query, max_sources, citations_required
        raise ProviderError(
            "provider_not_implemented",
            f"Provider '{self.name}' is registered as an answer provider but not implemented in v0.1.",
            "Use tavily for a simple cited answer today, or contribute this provider adapter.",
            provider=self.name,
        )


class ExperimentalSearchProvider(BaseProvider):
    def __init__(self, name: str, env: str, *, config: Optional[AppConfig] = None) -> None:
        self.name = name
        self.required_env = (env,)
        self.tier = "experimental"
        self.capabilities = {ProviderCapability.SEARCH}
        super().__init__(config)

    async def search(self, *args, **kwargs) -> List[SearchResult]:  # type: ignore[override]
        raise ProviderError(
            "provider_not_implemented",
            f"Provider '{self.name}' is tracked for comparison but not implemented in v0.1.",
            "Use a core provider or contribute an adapter that passes the provider contract tests.",
            provider=self.name,
        )


def default_providers(config: AppConfig) -> List[BaseProvider]:
    return [
        BraveProvider(config),
        TavilyProvider(config),
        ExaProvider(config),
        FirecrawlProvider(config),
        NativeFetchProvider(config),
        SearXNGProvider(config),
        StubAnswerProvider("openai", "OPENAI_API_KEY", config=config),
        StubAnswerProvider("anthropic", "ANTHROPIC_API_KEY", config=config),
        StubAnswerProvider("perplexity", "PERPLEXITY_API_KEY", config=config),
        StubAnswerProvider("linkup", "LINKUP_API_KEY", config=config),
        ExperimentalSearchProvider("parallel", "PARALLEL_API_KEY", config=config),
        ExperimentalSearchProvider("serper", "SERPER_API_KEY", config=config),
        ExperimentalSearchProvider("serpapi", "SERPAPI_API_KEY", config=config),
        ExperimentalSearchProvider("searchapi", "SEARCHAPI_API_KEY", config=config),
    ]


async def _get_json(url: str, *, provider: str, params: Optional[dict] = None, headers: Optional[dict] = None) -> dict:
    async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
        response = await client.get(url, params=params, headers=headers)
    return _json_or_provider_error(response, provider)


async def _post_json(url: str, *, payload: dict, provider: str, headers: Optional[dict] = None) -> dict:
    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        response = await client.post(url, json=payload, headers=headers)
    return _json_or_provider_error(response, provider)


def _json_or_provider_error(response: httpx.Response, provider: str) -> dict:
    if response.status_code == 401:
        raise ProviderError("unauthorized", f"{provider} rejected the API key.", "Check the provider API key.", provider=provider)
    if response.status_code == 429:
        raise ProviderError("rate_limited", f"{provider} rate limited the request.", "Wait, lower concurrency, or switch provider.", provider=provider)
    if response.status_code >= 400:
        raise ProviderError("provider_http_error", f"{provider} returned HTTP {response.status_code}.", "Check provider_status and provider docs.", provider=provider)
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError("invalid_json", f"{provider} returned invalid JSON.", "Retry or switch provider.", provider=provider) from exc


async def _native_fetch(
    url: str,
    *,
    max_chars: int,
    provider: str,
    max_download_bytes: int,
    timeout: float,
) -> FetchedDocument:
    try:
        safe_url = validate_public_http_url(url)
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
            response, final_url, body = await _safe_get_with_redirects(
                client,
                safe_url,
                max_download_bytes=max_download_bytes,
                provider=provider,
            )
    except UrlRejected as exc:
        raise ProviderError("unsafe_url", str(exc), "Use a public http(s) URL.", provider=provider) from exc
    if response.status_code >= 400:
        raise ProviderError("fetch_failed", f"HTTP {response.status_code} fetching {safe_url}.", "Check the URL or choose another fetch provider.", provider=provider)
    content_type = response.headers.get("content-type", "").split(";")[0] or "application/octet-stream"
    if not (content_type.startswith("text/") or content_type in {"application/xhtml+xml", "application/xml"}):
        raise ProviderError("unsupported_content_type", f"Unsupported content type: {content_type}.", "Use a provider that can extract this file type.", provider=provider)
    encoding = response.encoding or "utf-8"
    html = body.decode(encoding, errors="replace")
    text = _html_to_text(html)
    return _document_from_text(safe_url, final_url, _html_title(html), text, max_chars, provider, content_type=content_type)


async def _safe_get_with_redirects(
    client: httpx.AsyncClient,
    url: str,
    *,
    max_download_bytes: int,
    provider: str,
    max_redirects: int = 5,
) -> tuple[httpx.Response, str, bytes]:
    current_url = url
    for _ in range(max_redirects + 1):
        current_url = validate_public_http_url(current_url)
        validate_public_hostname_resolution(current_url)
        async with client.stream("GET", current_url, headers={"User-Agent": "ai-websearch-mcp/0.1"}) as response:
            if 300 <= response.status_code < 400 and response.headers.get("location"):
                current_url = validate_public_http_url(urljoin(str(response.url), response.headers["location"]))
                continue
            return response, validate_public_http_url(str(response.url)), await _read_limited(response, max_download_bytes)
    raise ProviderError("too_many_redirects", f"Too many redirects fetching {url}.", "Check the URL or choose another fetch provider.", provider=provider)


async def _read_limited(response: httpx.Response, max_download_bytes: int) -> bytes:
    body = bytearray()
    async for chunk in response.aiter_bytes():
        body.extend(chunk)
        if len(body) > max_download_bytes:
            raise ProviderError("response_too_large", "Response exceeded max_download_bytes.", "Lower max_chars or choose a fetch provider that can extract the page.")
    return bytes(body)


def _html_to_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text("\n").splitlines() if line.strip()]
    return "\n".join(lines)


def _html_title(html: str) -> str:
    match = re.search(r"<title[^>]*>(.*?)</title>", html, flags=re.IGNORECASE | re.DOTALL)
    if not match:
        return ""
    return BeautifulSoup(match.group(1), "html.parser").get_text(" ", strip=True)


def _document_from_text(
    url: str,
    final_url: str,
    title: str,
    content: str,
    max_chars: int,
    provider: str,
    *,
    content_type: str = "text/markdown",
) -> FetchedDocument:
    truncated = len(content) > max_chars
    if truncated:
        content = content[:max_chars] + "\n...[truncated]"
    return FetchedDocument(
        url=url,
        final_url=final_url,
        title=title,
        content=content,
        content_type=content_type,
        truncated=truncated,
        provider=provider,
    )
