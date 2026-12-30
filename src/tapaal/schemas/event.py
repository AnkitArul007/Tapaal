"""Response schemas for Events."""

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from tapaal.models.event import SignatureStatus


class ReplayRequest(BaseModel):
    destination_ids: list[uuid.UUID] | None = Field(default=None, min_length=1)
    force: bool = False


class ReplayAccepted(BaseModel):
    event_id: uuid.UUID
    delivery_ids: list[uuid.UUID]


class IngestAccepted(BaseModel):
    id: uuid.UUID
    signature_status: SignatureStatus


class EventSummary(BaseModel):
    id: uuid.UUID
    source_id: uuid.UUID
    method: str
    content_type: str | None
    size_bytes: int
    signature_status: SignatureStatus
    received_at: datetime


class EventRead(EventSummary):
    headers: dict[str, Any]
    query_params: dict[str, Any]
    source_ip: str | None
    body: str  # UTF-8 decoded with replacement characters for non-text payloads
