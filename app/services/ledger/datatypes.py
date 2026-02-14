from typing import Optional
from pydantic import BaseModel, Field


class WebhookPayload(BaseModel):
    event_type: str = Field(..., description="Type of the event")
    user_id: str = Field(..., description="User ID associated with the decision")
    approved: bool = Field(..., description="Whether the decision was approved or not")
    amount_granted_cents: int = Field(..., description="Amount granted in cents")
    plan_id: Optional[str] = Field(None, description="Optional plan ID if the decision is associated with a specific plan")
