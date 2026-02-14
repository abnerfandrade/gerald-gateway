import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BnplPlanCreate(BaseModel):
    decision_id: uuid.UUID = Field(..., description="ID of the associated BNPL decision")
    user_id: str = Field(..., description="ID of the user associated with the plan")
    total_cents: int = Field(..., description="Total amount in cents for the BNPL plan")


class BnplPlanUpdate(BaseModel):
    total_cents: Optional[int] = Field(None, description="Total amount in cents for the BNPL plan")


class BnplPlanFilters(BaseModel):
    user_id: Optional[str] = Field(None, description="Filter plans by user ID")
    decision_id: Optional[uuid.UUID] = Field(None, description="Filter plans by decision ID")
    total_cents_min: Optional[int] = Field(None, description="Minimum total amount in cents for the BNPL plan")
    total_cents_max: Optional[int] = Field(None, description="Maximum total amount in cents for the BNPL plan")
    created_after: Optional[datetime] = Field(None, description="Filter plans created after this datetime")
    created_before: Optional[datetime] = Field(None, description="Filter plans created before this datetime")
