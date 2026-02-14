from typing import Optional
from pydantic import BaseModel, Field


class DecisionRequest(BaseModel):
    user_id: str = Field(..., description="User id")
    amount_cents_requested: int = Field(..., description="Amount cents requested")


class DecisionResponse(BaseModel):
    approved: bool = Field(..., description="Whether the request was approved")
    credit_limit_cents: int = Field(..., description="Credit limit in cents")
    amount_granted_cents: int = Field(..., description="Amount granted in cents")
    plan_id: Optional[str] = Field(None, description="Plan UUID (if approved)")
    decision_factors: dict = Field(..., description="Risk factors used in the decision")
