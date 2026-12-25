from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse, urlunparse

from relayforge.config import Settings, get_settings
from relayforge.connectors.errors import SSRF, VALIDATION, ConnectorError

BLOCKED_HOSTS = {
    "metadata.google.internal",
    "metadata.google.com",
    "instance-data",
}
METADATA_IPS = {
    ipaddress.ip_address("169.254.169.254"),
    ipaddress.ip_address("169.254.170.2"),
}


@dataclass(frozen=True)
class ResolvedDestination:
    url: str
    hostname: str
    port: int
    scheme: str
    addresses: tuple[str, ...]
    pinned_url: str
    host_header: str


def _is_blocked_ip(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return bool(
        address.is_private
        or address.is_loopback
        or address.is_link_local
        or address.is_multicast
        or address.is_reserved
        or address.is_unspecified
        or address in METADATA_IPS
    )


def _allowlisted(hostname: str, port: int, settings: Settings) -> bool:
    if settings.is_production:
        return False
    allowed = {item.strip().lower() for item in settings.connector_dev_allowlist.split(",") if item.strip()}
    candidates = {hostname.lower(), f"{hostname.lower()}:{port}"}
    return bool(candidates & allowed)


def _resolve_addresses(hostname: str, port: int) -> list[ipaddress.IPv4Address | ipaddress.IPv6Address]:
    try:
        return [ipaddress.ip_address(hostname)]
    except ValueError:
        try:
            infos = socket.getaddrinfo(hostname, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise ConnectorError(VALIDATION, "Destination hostname could not be resolved.") from exc
        addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = []
        seen: set[str] = set()
        for info in infos:
            address = ipaddress.ip_address(info[4][0])
            key = str(address)
            if key not in seen:
                seen.add(key)
                addresses.append(address)
        return addresses


def _validate_addresses(
    hostname: str,
    port: int,
    addresses: list[ipaddress.IPv4Address | ipaddress.IPv6Address],
    settings: Settings,
) -> None:
    if not addresses:
        raise ConnectorError(VALIDATION, "Destination hostname could not be resolved.")
    allow = _allowlisted(hostname, port, settings)
    for address in addresses:
        if address in METADATA_IPS:
            raise ConnectorError(SSRF, "Cloud metadata destinations are not allowed.")
        if _is_blocked_ip(address) and not allow:
            raise ConnectorError(SSRF, "Private, loopback, and link-local destinations are not allowed.")


def _pinned_netloc(address: ipaddress.IPv4Address | ipaddress.IPv6Address, port: int, scheme: str) -> str:
    default_port = 443 if scheme == "https" else 80
    host = f"[{address}]" if address.version == 6 else str(address)
    if port == default_port:
        return host
    return f"{host}:{port}"


def resolve_destination(url: str, settings: Settings | None = None) -> ResolvedDestination:
    settings = settings or get_settings()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ConnectorError(SSRF, "Only HTTP and HTTPS destinations are allowed.")
    if parsed.username or parsed.password:
        raise ConnectorError(SSRF, "Destination URLs must not include credentials.")
    hostname = parsed.hostname
    if not hostname:
        raise ConnectorError(VALIDATION, "Destination URL is missing a hostname.")
    if hostname.lower() in BLOCKED_HOSTS:
        raise ConnectorError(SSRF, "Cloud metadata destinations are not allowed.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    addresses = _resolve_addresses(hostname, port)
    _validate_addresses(hostname, port, addresses, settings)
    pinned = urlunparse(parsed._replace(netloc=_pinned_netloc(addresses[0], port, parsed.scheme)))
    default_port = 443 if parsed.scheme == "https" else 80
    host_header = hostname if port == default_port else f"{hostname}:{port}"
    return ResolvedDestination(
        url=url,
        hostname=hostname,
        port=port,
        scheme=parsed.scheme,
        addresses=tuple(str(item) for item in addresses),
        pinned_url=pinned,
        host_header=host_header,
    )


def resolve_and_validate(url: str, settings: Settings | None = None) -> str:
    return resolve_destination(url, settings).url


def validate_redirect(url: str, settings: Settings | None = None) -> str:
    return resolve_and_validate(url, settings)


def validate_host(hostname: str, port: int, settings: Settings | None = None) -> None:
    settings = settings or get_settings()
    if not hostname:
        raise ConnectorError(VALIDATION, "Destination hostname is required.")
    if hostname.lower() in BLOCKED_HOSTS:
        raise ConnectorError(SSRF, "Cloud metadata destinations are not allowed.")
    addresses = _resolve_addresses(hostname, port)
    _validate_addresses(hostname, port, addresses, settings)
