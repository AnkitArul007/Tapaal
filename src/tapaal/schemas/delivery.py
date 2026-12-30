"""Response schemas for Deliveries."""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from tapaal.models.delivery import DeliveryStatus


class DeliveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    event_id: uuid.UUID
    destination_id: uuid.UUID
    status: DeliveryStatus
    attempt: int
    next_attempt_at: datetime
    last_status_code: int | None
    last_error: str | None
    delivered_at: datetime | None
    created_at: datetime
    updated_at: datetime
