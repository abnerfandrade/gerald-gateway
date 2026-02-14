
from datetime import date as DateType
from typing import Optional, Literal

from pydantic import BaseModel, Field


class Transaction(BaseModel):
    transaction_id: str = Field(..., description="Transaction UUID")
    date: DateType = Field(..., description="Transaction date")
    amount_cents: int = Field(..., description="Transaction amount in cents")
    type: Literal["credit", "debit"] = Field(..., description="Transaction type")
    description: str = Field(..., description="Transaction description")
    category: str = Field(..., description="Transaction category")
    merchant: Optional[str] = Field(None, description="Merchant name (if available)")
    balance_cents: int = Field(..., description="Balance in cents after transaction")
    nsf: bool = Field(..., description="Whether the transaction was NSF (non-sufficient funds)")
