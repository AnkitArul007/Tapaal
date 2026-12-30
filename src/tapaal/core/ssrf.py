"""URL, DNS, and IP validation helpers to guard outgoing webhook requests against SSRF."""

import asyncio
import ipaddress
import socket
from collections.abc import Awaitable, Callable, Sequence
from urllib.parse import SplitResult, urlsplit

from tapaal.core.errors import InvalidDestinationUrlError

ALLOWED_SCHEMES = frozenset({"http", "https"})
BLOCKED_HOSTNAMES = frozenset(
    {"localhost", "metadata", "metadata.google.internal", "instance-data"}
)
BLOCKED_HOSTNAME_SUFFIXES = (".localhost", ".local", ".internal")

type IPAddress = ipaddress.IPv4Address | ipaddress.IPv6Address
type HostResolver = Callable[[str, int], Awaitable[Sequence[str]]]


def is_public_ip(ip: IPAddress) -> bool:
    """Return True only if ``ip`` is a globally routable unicast address."""
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None and not is_public_ip(ip.ipv4_mapped):
            return False
        if ip.sixtofour is not None and not is_public_ip(ip.sixtofour):
            return False
        if ip.teredo is not None:
            server, client = ip.teredo
            if not (is_public_ip(server) and is_public_ip(client)):
                return False

    return ip.is_global and not (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def _is_obscured_numeric_host(host: str) -> bool:
    """Detect non-standard IPv4 encodings (integer, hex, octal, short-form like ``127.1``)."""
    parts = host.split(".")
    if not parts:
        return False
    for part in parts:
        if not part:
            return True
        if part.isdigit():
            continue
        if (
            part.startswith("0x")
            and len(part) > 2
            and all(c in "0123456789abcdef" for c in part[2:])
        ):
            continue
        return False
    return True


def parse_and_validate_url_syntax(url: str) -> tuple[SplitResult, str]:
    """Validate URL syntax (scheme, host, port, no credentials) and return ``(parsed, host)``."""
    if not url or any(ord(ch) <= 0x20 or ord(ch) == 0x7F for ch in url):
        raise InvalidDestinationUrlError(
            "Destination URL must not be empty or contain whitespace or control characters"
        )

    parsed = urlsplit(url)
    if parsed.scheme.lower() not in ALLOWED_SCHEMES:
        raise InvalidDestinationUrlError("Destination URL scheme must be http or https")

    if parsed.username is not None or parsed.password is not None:
        raise InvalidDestinationUrlError("Destination URL must not contain embedded credentials")

    try:
        port = parsed.port
    except ValueError as exc:
        raise InvalidDestinationUrlError("Destination URL contains an invalid port") from exc
    if port == 0:
        raise InvalidDestinationUrlError("Destination URL port cannot be 0")

    raw_host = parsed.hostname
    if not raw_host:
        raise InvalidDestinationUrlError("Destination URL must include a valid host")

    host = raw_host.rstrip(".").lower()
    if not host:
        raise InvalidDestinationUrlError("Destination URL must include a valid host")

    return parsed, host


def validate_destination_url(url: str, *, allow_private: bool = False) -> str:
    """Validate ``url`` for outbound delivery, blocking private/loopback/link-local targets."""
    _, host = parse_and_validate_url_syntax(url)

    ip_candidate = host.partition("%")[0]
    parsed_ip: IPAddress | None = None
    try:
        parsed_ip = ipaddress.ip_address(ip_candidate)
    except ValueError:
        if _is_obscured_numeric_host(ip_candidate):
            raise InvalidDestinationUrlError(
                "Non-standard numeric/hex/octal IP literals are not allowed"
            ) from None

    if allow_private:
        return url

    if parsed_ip is not None:
        if not is_public_ip(parsed_ip):
            raise InvalidDestinationUrlError(
                f"Destination IP '{host}' is private, loopback, link-local, or reserved"
            )
        return url

    if host in BLOCKED_HOSTNAMES or host.endswith(BLOCKED_HOSTNAME_SUFFIXES):
        raise InvalidDestinationUrlError(
            f"Destination host '{host}' is private or local and not allowed"
        )

    return url


async def system_host_resolver(host: str, port: int) -> list[str]:
    """Resolve ``host`` via the event loop's ``getaddrinfo`` and return unique IP strings."""
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except OSError as exc:
        raise InvalidDestinationUrlError(f"Could not resolve destination host '{host}'") from exc

    seen: dict[str, None] = {}
    for info in infos:
        raw_addr = str(info[4][0]).partition("%")[0]
        seen.setdefault(raw_addr, None)
    return list(seen)


async def resolve_and_validate_destination_url(
    url: str,
    *,
    allow_private: bool = False,
    resolver: HostResolver = system_host_resolver,
) -> list[IPAddress]:
    """Validate URL syntax, resolve DNS at connect time, and block non-public resolved IPs."""
    parsed, host = parse_and_validate_url_syntax(url)
    validate_destination_url(url, allow_private=allow_private)

    ip_candidate = host.partition("%")[0]
    try:
        literal_ip = ipaddress.ip_address(ip_candidate)
    except ValueError:
        literal_ip = None

    if literal_ip is not None:
        return [literal_ip]

    if allow_private:
        return []

    port = parsed.port or (443 if parsed.scheme.lower() == "https" else 80)
    raw_ips = await resolver(host, port)
    if not raw_ips:
        raise InvalidDestinationUrlError(f"Destination host '{host}' resolved to no addresses")

    resolved: list[IPAddress] = []
    for raw_ip in raw_ips:
        try:
            ip = ipaddress.ip_address(raw_ip.partition("%")[0])
        except ValueError as exc:
            raise InvalidDestinationUrlError(
                f"Destination host '{host}' resolved to invalid IP '{raw_ip}'"
            ) from exc
        if not is_public_ip(ip):
            raise InvalidDestinationUrlError(
                f"Destination host '{host}' resolved to non-public IP '{ip}'"
            )
        resolved.append(ip)

    return resolved
