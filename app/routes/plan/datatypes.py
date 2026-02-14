from datetime import date, datetime

from pydantic import BaseModel, Field


class InstallmentResponse(BaseModel):
    id: str = Field(..., description="Installment UUID")
    due_date: date = Field(..., description="Due date")
    amount_cents: int = Field(..., description="Amount in cents")
    status: str = Field(..., description="Status (scheduled, paid, overdue)")
    created_at: datetime = Field(..., description="Installment creation timestamp")


class PlanResponse(BaseModel):
    plan_id: str = Field(..., description="Plan UUID")
    decision_id: str = Field(..., description="Decision UUID")
    user_id: str = Field(..., description="User id")
    total_cents: int = Field(..., description="Total amount in cents")
    created_at: datetime = Field(..., description="Plan creation timestamp")
    installments: list[InstallmentResponse] = Field(default_factory=list, description="Repayment installments")
