import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class BnplPlanCreate(BaseModel):
    decision_id: uuid.UUID
    user_id: str
    total_cents: int


class BnplPlanUpdate(BaseModel):
    total_cents: Optional[int] = None


class BnplPlanFilters(BaseModel):
    user_id: Optional[str] = None
    decision_id: Optional[uuid.UUID] = None
    total_cents_min: Optional[int] = None
    total_cents_max: Optional[int] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
