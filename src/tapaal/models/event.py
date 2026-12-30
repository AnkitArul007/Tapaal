"""An Event is one webhook request received by a Source, stored verbatim."""

import uuid
from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING, Any

from sqlalchemy import DateTime, ForeignKey, Index, Integer, LargeBinary, String, Uuid, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tapaal.db.base import Base, JSONType, utcnow

if TYPE_CHECKING:
    from tapaal.models.delivery import Delivery
    from tapaal.models.source import Source


class SignatureStatus(StrEnum):
    NOT_CHECKED = "not_checked"  # source has no signature provider configured
    VALID = "valid"
    INVALID = "invalid"
    MISSING = "missing"  # provider configured but the signature header is absent


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (
        Index("ix_events_source_id_received_at", "source_id", text("received_at DESC")),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sources.id", ondelete="CASCADE"), index=True
    )
    method: Mapped[str] = mapped_column(String(10))
    headers: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    query_params: Mapped[dict[str, Any]] = mapped_column(JSONType, default=dict)
    body: Mapped[bytes] = mapped_column(LargeBinary, default=b"")
    content_type: Mapped[str | None] = mapped_column(String(255), default=None)
    size_bytes: Mapped[int] = mapped_column(Integer, default=0)
    signature_status: Mapped[SignatureStatus] = mapped_column(
        String(32), default=SignatureStatus.NOT_CHECKED
    )
    source_ip: Mapped[str | None] = mapped_column(String(64), default=None)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, index=True
    )

    source: Mapped["Source"] = relationship(back_populates="events")
    deliveries: Mapped[list["Delivery"]] = relationship(
        back_populates="event", cascade="all, delete-orphan", passive_deletes=True
    )
