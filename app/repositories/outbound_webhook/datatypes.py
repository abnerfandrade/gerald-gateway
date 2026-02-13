from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class OutboundWebhookCreate(BaseModel):
    event_type: str
    payload: dict
    target_url: str
    status: str = "pending"


class OutboundWebhookUpdate(BaseModel):
    status: Optional[str] = None
    last_attempt_at: Optional[datetime] = None
    attempts: Optional[int] = None


class OutboundWebhookFilters(BaseModel):
    event_type: Optional[str] = None
    status: Optional[str] = None
    target_url: Optional[str] = None
    attempts_min: Optional[int] = None
    attempts_max: Optional[int] = None
    last_attempt_after: Optional[datetime] = None
    last_attempt_before: Optional[datetime] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
