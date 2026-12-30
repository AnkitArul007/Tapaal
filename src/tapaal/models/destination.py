"""A Destination is an outbound HTTP target attached to a Source for webhook forwarding."""

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, ForeignKey, Integer, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from tapaal.db.base import Base, JSONType, TimestampMixin

if TYPE_CHECKING:
    from tapaal.models.delivery import Delivery
    from tapaal.models.source import Source


class Destination(TimestampMixin, Base):
    __tablename__ = "destinations"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sources.id", ondelete="CASCADE"), index=True
    )
    url: Mapped[str] = mapped_column(String(2048))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    custom_headers: Mapped[dict[str, str]] = mapped_column(JSONType, default=dict)
    timeout_seconds: Mapped[int] = mapped_column(Integer, default=10)
    max_attempts: Mapped[int] = mapped_column(Integer, default=5)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    source: Mapped["Source"] = relationship(back_populates="destinations")
    deliveries: Mapped[list["Delivery"]] = relationship(
        back_populates="destination", cascade="all, delete-orphan", passive_deletes=True
    )
