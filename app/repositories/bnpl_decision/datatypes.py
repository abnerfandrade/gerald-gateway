from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class BnplDecisionCreate(BaseModel):
    user_id: str
    requested_cents: int
    approved: bool
    credit_limit_cents: int
    amount_granted_cents: int
    score_numeric: Optional[float] = None
    score_band: Optional[str] = None
    risk_factors: Optional[dict] = None


class BnplDecisionUpdate(BaseModel):
    approved: Optional[bool] = None
    credit_limit_cents: Optional[int] = None
    amount_granted_cents: Optional[int] = None
    score_numeric: Optional[float] = None
    score_band: Optional[str] = None
    risk_factors: Optional[dict] = None


class BnplDecisionFilters(BaseModel):
    user_id: Optional[str] = None
    approved: Optional[bool] = None
    requested_cents_min: Optional[int] = None
    requested_cents_max: Optional[int] = None
    credit_limit_cents_min: Optional[int] = None
    credit_limit_cents_max: Optional[int] = None
    amount_granted_cents_min: Optional[int] = None
    amount_granted_cents_max: Optional[int] = None
    score_numeric_min: Optional[float] = None
    score_numeric_max: Optional[float] = None
    score_band: Optional[str] = None
    created_after: Optional[datetime] = None
    created_before: Optional[datetime] = None
