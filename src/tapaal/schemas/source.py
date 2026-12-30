"""Request/response schemas for Sources.

Note: ``signing_secret`` is write-only. It appears in Create/Update schemas but never in
``SourceRead`` — only a boolean ``has_signing_secret`` is exposed.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from tapaal.models.source import SignatureProvider

SLUG_PATTERN = r"^[a-z0-9]+(?:-[a-z0-9]+)*$"


class SourceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=3, max_length=64, pattern=SLUG_PATTERN)
    description: str | None = Field(default=None, max_length=2000)
    signature_provider: SignatureProvider = SignatureProvider.NONE
    signing_secret: str | None = Field(default=None, min_length=8, max_length=512)
    reject_invalid_signatures: bool = False
    retention_days: int | None = Field(default=None, ge=0, le=3650)
    ingest_rps: float | None = Field(default=None, ge=0.0, le=100_000.0)
    ingest_burst: int | None = Field(default=None, ge=1, le=1_000_000)

    @model_validator(mode="after")
    def _secret_required_for_provider(self) -> "SourceCreate":
        if self.signature_provider != SignatureProvider.NONE and not self.signing_secret:
            raise ValueError("signing_secret is required when signature_provider is set")
        return self


class SourceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    signature_provider: SignatureProvider | None = None
    signing_secret: str | None = Field(default=None, min_length=8, max_length=512)
    reject_invalid_signatures: bool | None = None
    retention_days: int | None = Field(default=None, ge=0, le=3650)
    ingest_rps: float | None = Field(default=None, ge=0.0, le=100_000.0)
    ingest_burst: int | None = Field(default=None, ge=1, le=1_000_000)
    is_active: bool | None = None


class SourceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    slug: str
    description: str | None
    signature_provider: SignatureProvider
    has_signing_secret: bool
    reject_invalid_signatures: bool
    retention_days: int | None
    ingest_rps: float | None
    ingest_burst: int | None
    is_active: bool
    ingest_path: str
    created_at: datetime
    updated_at: datetime
