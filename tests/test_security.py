import socket

import httpx
import pytest
import respx

from ai_websearch_mcp.models import ProviderError
from ai_websearch_mcp.providers.http_providers import _native_fetch
from ai_websearch_mcp.security import (
    UrlRejected,
    validate_public_hostname_resolution,
    validate_public_http_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "file:///etc/passwd",
        "data:text/plain,hello",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://10.0.0.1/private",
        "http://172.16.0.1/private",
        "http://192.168.1.1/private",
        "http://[::1]/",
    ],
)
def test_validate_public_http_url_rejects_private_and_non_http_urls(url):
    with pytest.raises(UrlRejected):
        validate_public_http_url(url)


def test_validate_public_http_url_accepts_public_https_url():
    assert validate_public_http_url("https://example.com/docs?q=web") == "https://example.com/docs?q=web"


def test_validate_public_hostname_resolution_rejects_private_dns(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("127.0.0.1", 80))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)

    with pytest.raises(UrlRejected):
        validate_public_hostname_resolution("https://example.com/")


@pytest.mark.asyncio
async def test_native_fetch_rejects_redirect_to_private_host_before_following(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 443))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    with respx.mock:
        respx.get("https://example.com/start").mock(
            return_value=httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})
        )

        with pytest.raises(ProviderError) as error:
            await _native_fetch(
                "https://example.com/start",
                max_chars=1000,
                provider="native",
                max_download_bytes=1000,
                timeout=1,
            )

    assert error.value.error.code == "unsafe_url"


@pytest.mark.asyncio
async def test_native_fetch_enforces_max_download_bytes(monkeypatch):
    def fake_getaddrinfo(*args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, 0, "", ("93.184.216.34", 443))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)
    with respx.mock:
        respx.get("https://example.com/large").mock(
            return_value=httpx.Response(200, headers={"content-type": "text/html"}, text="x" * 128)
        )

        with pytest.raises(ProviderError) as error:
            await _native_fetch(
                "https://example.com/large",
                max_chars=1000,
                provider="native",
                max_download_bytes=32,
                timeout=1,
            )

    assert error.value.error.code == "response_too_large"
