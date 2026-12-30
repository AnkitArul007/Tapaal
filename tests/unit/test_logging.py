"""Logging defaults and safe output."""

import json
import logging

import pytest
from pydantic import ValidationError

from tapaal.core.config import Settings
from tapaal.core.crypto import generate_fernet_key
from tapaal.core.logging import RequestFormatter

pytestmark = pytest.mark.unit


@pytest.mark.parametrize(
    ("env", "override", "expected"),
    [
        ("production", None, "json"),
        ("development", None, "text"),
        ("test", None, "text"),
        ("production", "text", "text"),
        ("test", "json", "json"),
    ],
)
def test_log_format(
    monkeypatch: pytest.MonkeyPatch, env: str, override: str | None, expected: str
) -> None:
    monkeypatch.setenv("TAPAAL_ENV", env)
    monkeypatch.setenv("TAPAAL_ENCRYPTION_KEYS", generate_fernet_key())
    monkeypatch.delenv("TAPAAL_LOG_FORMAT", raising=False)
    if override:
        monkeypatch.setenv("TAPAAL_LOG_FORMAT", override)
    assert Settings(_env_file=None).log_format == expected


def test_bad_format(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TAPAAL_LOG_FORMAT", "xml")
    with pytest.raises(ValidationError, match="log_format"):
        Settings()


@pytest.mark.parametrize("fmt", ["text", "json"])
@pytest.mark.parametrize("field", ["X-API-Key", "authorization", "signing_secret"])
def test_sensitive_messages_and_exceptions_are_safe(fmt: str, field: str) -> None:
    error = ValueError("hidden-exception")
    record = logging.LogRecord(
        "test", logging.ERROR, "", 1, "%s: %s", (field, "hidden-value"), (ValueError, error, None)
    )
    output = RequestFormatter(fmt).format(record)
    assert "hidden" not in output
    assert "ValueError" in output
    if fmt == "json":
        assert json.loads(output)["request_id"] is None
