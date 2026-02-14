from datetime import date
from typing import Optional

from pydantic import BaseModel, Field


class InstallmentResponse(BaseModel):
    installment_id: str = Field(..., description="Installment UUID")
    due_date: date = Field(..., description="Due date")
    amount_cents: int = Field(..., description="Amount in cents")
    status: str = Field(..., description="Status (scheduled, paid, overdue)")


class PlanResponse(BaseModel):
    plan_id: str = Field(..., description="Plan UUID")
    decision_id: str = Field(..., description="Decision UUID")
    user_id: str = Field(..., description="User id")
    total_cents: int = Field(..., description="Total amount in cents")
    installments: list[InstallmentResponse] = Field(default_factory=list, description="Repayment installments")
    created_at: Optional[str] = Field(None, description="Plan creation timestamp")
