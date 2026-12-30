import asyncio
import ipaddress
import socket
from typing import Any

import pytest

from tapaal.core.errors import InvalidDestinationUrlError
from tapaal.core.ssrf import (
    resolve_and_validate_destination_url,
    system_host_resolver,
    validate_destination_url,
)

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    "url",
    [
        "https://hooks.example.com/webhooks/tapaal",
        "http://example.org:8080/in?env=prod",
        "https://93.184.216.34/callback",
        "https://[2606:2800:220:1:248:1893:25c8:1946]:8443/hook",
        "https://sub.domain.example.co.in.",
    ],
)
def test_allows_public_urls(url: str) -> None:
    assert validate_destination_url(url) == url


@pytest.mark.parametrize(
    "url",
    [
        "",
        "ftp://example.com/hook",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "example.com/missing-scheme",
        "https:///missing-host",
        "https://./dot-only",
        "https://user:secret@example.com/hook",
        "https://user@example.com/hook",
        "https://example.com:0/hook",
        "https://example.com:99999/hook",
        "https://example.com/has space",
        "https://example.com/crlf\r\ninjection",
    ],
)
def test_rejects_invalid_syntax(url: str) -> None:
    with pytest.raises(InvalidDestinationUrlError):
        validate_destination_url(url, allow_private=True)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:3000/webhooks",
        "http://api.localhost/webhooks",
        "http://metadata.google.internal/computeMetadata/v1/",
        "http://metadata/latest/",
        "http://billing.internal/hook",
        "http://nas.local/hook",
        "http://127.0.0.1:8000/hook",
        "http://127.0.0.53/hook",
        "http://10.0.0.12/hook",
        "http://172.16.10.5/hook",
        "http://192.168.1.20/hook",
        "http://169.254.169.254/latest/meta-data/",
        "http://100.64.0.1/hook",
        "http://0.0.0.0/hook",
        "http://224.0.0.1/hook",
        "http://[::1]:8000/hook",
        "http://[::]/hook",
        "http://[fe80::1]/hook",
        "http://[fe80::1%25eth0]/hook",
        "http://[fd00::1234]/hook",
        "http://[::ffff:127.0.0.1]/hook",
        "http://[::ffff:169.254.169.254]/hook",
        "http://[2002:7f00:0001::1]/hook",
        "http://[2001:0000:7f00:0001:0000:0000:80ff:fffe]/hook",
    ],
)
def test_rejects_private_loopback_and_link_local_by_default(url: str) -> None:
    with pytest.raises(InvalidDestinationUrlError):
        validate_destination_url(url, allow_private=False)


@pytest.mark.parametrize(
    "url",
    [
        "http://localhost:3000/webhooks",
        "http://127.0.0.1:8000/hook",
        "http://192.168.1.20/hook",
        "http://[::1]:8000/hook",
    ],
)
def test_allows_private_when_opted_in(url: str) -> None:
    assert validate_destination_url(url, allow_private=True) == url


@pytest.mark.parametrize(
    "url",
    [
        "http://2130706433/hook",
        "http://0x7f000001/hook",
        "http://0177.0.0.1/hook",
        "http://127.1/hook",
        "http://127..0.1/hook",
    ],
)
def test_rejects_obscured_ip_literals_even_when_private_allowed(url: str) -> None:
    with pytest.raises(InvalidDestinationUrlError):
        validate_destination_url(url, allow_private=True)


async def test_resolve_and_validate_allows_public_dns_records() -> None:
    async def fake_resolver(host: str, port: int) -> list[str]:
        assert host == "hooks.example.com"
        assert port == 443
        return ["93.184.216.34", "2606:2800:220:1:248:1893:25c8:1946"]

    ips = await resolve_and_validate_destination_url(
        "https://hooks.example.com/in", resolver=fake_resolver
    )
    assert ips == [
        ipaddress.ip_address("93.184.216.34"),
        ipaddress.ip_address("2606:2800:220:1:248:1893:25c8:1946"),
    ]


@pytest.mark.parametrize(
    "resolved_ips",
    [
        [],
        ["not-an-ip"],
        ["127.0.0.1"],
        ["169.254.169.254"],
        ["10.0.0.5"],
        ["93.184.216.34", "127.0.0.1"],
    ],
)
async def test_resolve_and_validate_blocks_non_public_dns_records(
    resolved_ips: list[str],
) -> None:
    async def fake_resolver(_host: str, _port: int) -> list[str]:
        return resolved_ips

    with pytest.raises(InvalidDestinationUrlError):
        await resolve_and_validate_destination_url(
            "https://rebind.example.com/in", resolver=fake_resolver
        )


async def test_resolve_and_validate_skips_resolver_for_ip_literal_or_private_opt_in() -> None:
    called = False

    async def fail_if_called(_host: str, _port: int) -> list[str]:
        nonlocal called
        called = True
        return []

    ips = await resolve_and_validate_destination_url(
        "https://93.184.216.34/in", resolver=fail_if_called
    )
    assert ips == [ipaddress.ip_address("93.184.216.34")]
    assert (
        await resolve_and_validate_destination_url(
            "http://localhost:3000/in", allow_private=True, resolver=fail_if_called
        )
        == []
    )
    assert called is False


async def test_system_host_resolver_deduplicates_and_wraps_gaierror(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    loop = asyncio.get_running_loop()

    async def fake_getaddrinfo(*_args: Any, **_kwargs: Any) -> list[Any]:
        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", 443)),
            (socket.AF_INET6, socket.SOCK_STREAM, 6, "", ("fe80::1%eth0", 443, 0, 1)),
        ]

    monkeypatch.setattr(loop, "getaddrinfo", fake_getaddrinfo)
    assert await system_host_resolver("example.com", 443) == ["93.184.216.34", "fe80::1"]

    async def failing_getaddrinfo(*_args: Any, **_kwargs: Any) -> list[Any]:
        raise socket.gaierror("name not known")

    monkeypatch.setattr(loop, "getaddrinfo", failing_getaddrinfo)
    with pytest.raises(InvalidDestinationUrlError):
        await system_host_resolver("nonexistent.example.com", 443)
