"""Request/response schemas for Destinations."""

import re
import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from tapaal.core.errors import InvalidDestinationUrlError
from tapaal.core.ssrf import parse_and_validate_url_syntax

HEADER_NAME_RE = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]{1,128}$")
MAX_CUSTOM_HEADERS = 50
MAX_HEADER_VALUE_LENGTH = 4096


def _check_url_syntax(url: str) -> str:
    try:
        parse_and_validate_url_syntax(url)
    except InvalidDestinationUrlError as exc:
        raise ValueError(str(exc)) from exc
    return url


def _check_custom_headers(headers: dict[str, str]) -> dict[str, str]:
    if len(headers) > MAX_CUSTOM_HEADERS:
        raise ValueError(f"At most {MAX_CUSTOM_HEADERS} custom headers are allowed")
    for name, value in headers.items():
        if not HEADER_NAME_RE.match(name):
            raise ValueError(f"Invalid HTTP header name '{name}'")
        if len(value) > MAX_HEADER_VALUE_LENGTH:
            raise ValueError(f"Header '{name}' exceeds maximum length of {MAX_HEADER_VALUE_LENGTH}")
        if "\r" in value or "\n" in value or "\x00" in value:
            raise ValueError(f"Header '{name}' must not contain CR, LF, or NUL characters")
    return headers


class DestinationCreate(BaseModel):
    url: str = Field(min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=2000)
    custom_headers: dict[str, str] = Field(default_factory=dict)
    timeout_seconds: int = Field(default=10, ge=1, le=120)
    max_attempts: int = Field(default=5, ge=1, le=20)
    is_active: bool = True

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str) -> str:
        return _check_url_syntax(value)

    @field_validator("custom_headers")
    @classmethod
    def _validate_headers(cls, value: dict[str, str]) -> dict[str, str]:
        return _check_custom_headers(value)


class DestinationUpdate(BaseModel):
    url: str | None = Field(default=None, min_length=1, max_length=2048)
    description: str | None = Field(default=None, max_length=2000)
    custom_headers: dict[str, str] | None = None
    timeout_seconds: int | None = Field(default=None, ge=1, le=120)
    max_attempts: int | None = Field(default=None, ge=1, le=20)
    is_active: bool | None = None

    @field_validator("url")
    @classmethod
    def _validate_url(cls, value: str | None) -> str | None:
        return _check_url_syntax(value) if value is not None else None

    @field_validator("custom_headers")
    @classmethod
    def _validate_headers(cls, value: dict[str, str] | None) -> dict[str, str] | None:
        return _check_custom_headers(value) if value is not None else None

    @model_validator(mode="after")
    def _reject_explicit_null_for_required_fields(self) -> "DestinationUpdate":
        non_nullable = ("url", "custom_headers", "timeout_seconds", "max_attempts", "is_active")
        for field_name in non_nullable:
            if field_name in self.model_fields_set and getattr(self, field_name) is None:
                raise ValueError(f"'{field_name}' cannot be null")
        return self


class DestinationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_id: uuid.UUID
    url: str
    description: str | None
    custom_headers: dict[str, str]
    timeout_seconds: int
    max_attempts: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
