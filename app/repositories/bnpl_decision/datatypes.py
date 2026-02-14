from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class BnplDecisionCreate(BaseModel):
    user_id: str = Field(..., description="ID of the user associated with the decision")
    requested_cents: int = Field(..., description="Amount in cents requested by the user")
    approved: bool = Field(..., description="Whether the BNPL request was approved")
    credit_limit_cents: int = Field(..., description="Credit limit in cents approved for the user")
    amount_granted_cents: int = Field(..., description="Amount in cents granted to the user")
    score_numeric: Optional[float] = Field(None, description="Numeric score for the decision")
    score_band: Optional[str] = Field(None, description="Score band for the decision")
    risk_factors: Optional[dict] = Field(None, description="Risk factors for the decision")


class BnplDecisionUpdate(BaseModel):
    approved: Optional[bool] = Field(None, description="Whether the BNPL request was approved")
    credit_limit_cents: Optional[int] = Field(None, description="Credit limit in cents approved for the user")
    amount_granted_cents: Optional[int] = Field(None, description="Amount in cents granted to the user")
    score_numeric: Optional[float] = Field(None, description="Numeric score for the decision")
    score_band: Optional[str] = Field(None, description="Score band for the decision")
    risk_factors: Optional[dict] = Field(None, description="Risk factors for the decision")


class BnplDecisionFilters(BaseModel):
    user_id: Optional[str] = Field(None, description="ID of the user associated with the decision")
    approved: Optional[bool] = Field(None, description="Whether the BNPL request was approved")
    requested_cents_min: Optional[int] = Field(None, description="Minimum requested amount in cents")
    requested_cents_max: Optional[int] = Field(None, description="Maximum requested amount in cents")
    credit_limit_cents_min: Optional[int] = Field(None, description="Minimum credit limit in cents")
    credit_limit_cents_max: Optional[int] = Field(None, description="Maximum credit limit in cents")
    amount_granted_cents_min: Optional[int] = Field(None, description="Minimum granted amount in cents")
    amount_granted_cents_max: Optional[int] = Field(None, description="Maximum granted amount in cents")
    score_numeric_min: Optional[float] = Field(None, description="Minimum numeric score")
    score_numeric_max: Optional[float] = Field(None, description="Maximum numeric score")
    score_band: Optional[str] = Field(None, description="Score band for filtering decisions")
    created_after: Optional[datetime] = Field(None, description="Filter decisions created after this datetime")
    created_before: Optional[datetime] = Field(None, description="Filter decisions created before this datetime")
