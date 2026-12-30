"""A Source is a named inbox with its own public ingest URL: ``/in/{slug}``."""

import uuid
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Float, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tapaal.core.crypto import EncryptedString
from tapaal.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from tapaal.models.destination import Destination
    from tapaal.models.event import Event


class SignatureProvider(StrEnum):
    NONE = "none"
    GITHUB = "github"
    STRIPE = "stripe"
    HMAC_SHA256 = "hmac_sha256"
    RAZORPAY = "razorpay"
    SHOPIFY = "shopify"


class Source(TimestampMixin, Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    signature_provider: Mapped[SignatureProvider] = mapped_column(
        String(32), default=SignatureProvider.NONE
    )
    # Encrypted at rest via Fernet/MultiFernet (TAPAAL_ENCRYPTION_KEYS). Never expose via API.
    signing_secret: Mapped[str | None] = mapped_column(EncryptedString(), default=None)
    reject_invalid_signatures: Mapped[bool] = mapped_column(Boolean, default=False)
    retention_days: Mapped[int | None] = mapped_column(Integer, default=None)
    ingest_rps: Mapped[float | None] = mapped_column(Float, default=None)
    ingest_burst: Mapped[int | None] = mapped_column(Integer, default=None)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    events: Mapped[list["Event"]] = relationship(
        back_populates="source", cascade="all, delete-orphan", passive_deletes=True
    )
    destinations: Mapped[list["Destination"]] = relationship(
        back_populates="source", cascade="all, delete-orphan", passive_deletes=True
    )
