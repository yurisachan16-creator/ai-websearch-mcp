"""Security checks for fetching untrusted URLs."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit, urlunsplit


class UrlRejected(ValueError):
    """Raised when a URL is unsafe to fetch."""


def validate_public_http_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"}:
        raise UrlRejected("Only http and https URLs are allowed.")
    if not parsed.hostname:
        raise UrlRejected("URL must include a hostname.")

    hostname = parsed.hostname.strip().lower()
    if hostname in {"localhost", "localhost.localdomain"} or hostname.endswith(".localhost"):
        raise UrlRejected("Localhost URLs are not allowed.")

    try:
        ip = ipaddress.ip_address(hostname.strip("[]"))
    except ValueError:
        ip = None

    if ip and not ip.is_global:
        raise UrlRejected("Private, loopback, multicast, and link-local IPs are not allowed.")

    cleaned = urlunsplit((parsed.scheme, parsed.netloc, parsed.path or "/", parsed.query, ""))
    return cleaned


def validate_public_hostname_resolution(url: str) -> None:
    parsed = urlsplit(url)
    hostname = parsed.hostname
    if not hostname:
        raise UrlRejected("URL must include a hostname.")

    try:
        addresses = socket.getaddrinfo(hostname, parsed.port or _default_port(parsed.scheme), type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise UrlRejected(f"Could not resolve hostname: {hostname}.") from exc

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])
        if not ip.is_global:
            raise UrlRejected("Hostname resolves to a private, loopback, multicast, or link-local IP.")


def _default_port(scheme: str) -> int:
    return 443 if scheme == "https" else 80
