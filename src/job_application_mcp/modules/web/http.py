"""Bounded public HTTP retrieval for web imports."""

import ipaddress
import socket
from urllib.parse import urljoin, urlsplit

import httpx


def validate_public_url(url: str) -> None:
    """Reject non-public destinations and URLs containing credentials."""
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.port not in {None, 80, 443}
    ):
        raise ValueError("Bitte eine öffentliche HTTP- oder HTTPS-URL angeben.")
    try:
        addresses = socket.getaddrinfo(
            parsed.hostname, parsed.port or (443 if parsed.scheme == "https" else 80),
            type=socket.SOCK_STREAM,
        )
    except socket.gaierror as error:
        raise ValueError(f"Hostname konnte nicht aufgelöst werden: {parsed.hostname}") from error
    if not addresses or any(
        not (ipaddress.ip_address(address[4][0]).is_global)
        or ipaddress.ip_address(address[4][0]).is_multicast
        for address in addresses
    ):
        raise ValueError("Zugriff auf nicht öffentliche Netzwerkadressen ist gesperrt.")


def fetch_public_page(
    url: str, *, allowed_host: str | None = None,
    user_agent: str = "job-application-mcp/0.1",
) -> httpx.Response:
    """Validate each redirect and limit the number of requests."""
    for _ in range(5):
        validate_public_url(url)
        if allowed_host and urlsplit(url).hostname != allowed_host:
            raise ValueError("Weiterleitung außerhalb der Unternehmenswebsite gesperrt.")
        response = httpx.get(
            url,
            follow_redirects=False,
            timeout=20,
            headers={"User-Agent": user_agent},
        )
        if response.is_redirect:
            location = response.headers.get("location")
            if not location:
                raise ValueError("Weiterleitung ohne Zieladresse.")
            url = urljoin(url, location)
            continue
        response.raise_for_status()
        if len(response.content) > 5_000_000:
            raise ValueError("Die Webseite überschreitet die maximale Größe von 5 MB.")
        return response
    raise ValueError("Zu viele Weiterleitungen.")
