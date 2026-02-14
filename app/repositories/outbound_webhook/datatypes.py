from datetime import datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field

type EventType = Literal["loan_created", "payment_success", "payment_failed"]
type WebhookStatus = Literal["pending", "sent", "failed"]


class OutboundWebhookCreate(BaseModel):
    event_type: EventType = Field(..., description="Type of the event")
    payload: dict = Field(..., description="The JSON payload to send in the webhook")
    target_url: str = Field(..., description="The URL to which the webhook should be sent")
    status: WebhookStatus = Field("pending", description="Status of the webhook, e.g., 'pending', 'sent', 'failed'")


class OutboundWebhookUpdate(BaseModel):
    status: Optional[WebhookStatus] = Field(None, description="Updated status of the webhook")
    last_attempt_at: Optional[datetime] = Field(None, description="Timestamp of the last attempt to send the webhook")
    attempts: Optional[int] = Field(None, description="Number of attempts made to send the webhook")


class OutboundWebhookFilters(BaseModel):
    event_type: Optional[EventType] = Field(None, description="Filter by event type")
    status: Optional[WebhookStatus] = Field(None, description="Filter by status")
    target_url: Optional[str] = Field(None, description="Filter by target URL")
    attempts_min: Optional[int] = Field(None, description="Minimum number of attempts")
    attempts_max: Optional[int] = Field(None, description="Maximum number of attempts")
    last_attempt_after: Optional[datetime] = Field(None, description="Filter webhooks with last attempt after this datetime")
    last_attempt_before: Optional[datetime] = Field(None, description="Filter webhooks with last attempt before this datetime")
    created_after: Optional[datetime] = Field(None, description="Filter webhooks created after this datetime")
    created_before: Optional[datetime] = Field(None, description="Filter webhooks created before this datetime")
