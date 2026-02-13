import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class BnplInstallmentCreate(BaseModel):
    plan_id: uuid.UUID
    due_date: date
    amount_cents: int
    status: str = "scheduled"


class BnplInstallmentUpdate(BaseModel):
    due_date: Optional[date] = None
    amount_cents: Optional[int] = None
    status: Optional[str] = None


class BnplInstallmentFilters(BaseModel):
    plan_id: Optional[uuid.UUID] = None
    status: Optional[str] = None
    amount_cents_min: Optional[int] = None
    amount_cents_max: Optional[int] = None
    due_after: Optional[date] = None
    due_before: Optional[date] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
