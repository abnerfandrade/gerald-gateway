import uuid
from datetime import date, datetime
from typing import Optional, Literal

from pydantic import BaseModel, Field

type InstallmentStatus = Literal["scheduled", "paid", "overdue"]


class BnplInstallmentCreate(BaseModel):
    plan_id: uuid.UUID = Field(..., description="ID of the associated BNPL plan")
    due_date: date = Field(..., description="Due date for the installment")
    amount_cents: int = Field(..., description="Amount in cents for the installment")
    status: InstallmentStatus = Field(default="scheduled", description="Status of the installment (e.g., scheduled, paid, overdue)")


class BnplInstallmentUpdate(BaseModel):
    due_date: Optional[date] = Field(None, description="Due date for the installment")
    amount_cents: Optional[int] = Field(None, description="Amount in cents for the installment")
    status: Optional[InstallmentStatus] = Field(None, description="Status of the installment (e.g., scheduled, paid, overdue)")


class BnplInstallmentFilters(BaseModel):
    plan_id: Optional[uuid.UUID] = Field(None, description="Filter installments by associated plan ID")
    status: Optional[InstallmentStatus] = Field(None, description="Filter installments by status (e.g., scheduled, paid, overdue)")
    amount_cents_min: Optional[int] = Field(None, description="Minimum amount in cents for the installment")
    amount_cents_max: Optional[int] = Field(None, description="Maximum amount in cents for the installment")
    due_after: Optional[date] = Field(None, description="Filter installments with due date after this date")
    due_before: Optional[date] = Field(None, description="Filter installments with due date before this date")
    created_after: Optional[datetime] = Field(None, description="Filter installments created after this datetime")
    created_before: Optional[datetime] = Field(None, description="Filter installments created before this datetime")
