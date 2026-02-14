from pydantic import BaseModel, Field

from app.schemas.transaction import Transaction


class TransactionsResponse(BaseModel):
    user_id: str = Field(..., description="User id")
    transactions: list[Transaction] = Field(default_factory=list, description="List of transactions")
