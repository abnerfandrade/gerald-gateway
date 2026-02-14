from pydantic import BaseModel, Field


class DecisionFactors(BaseModel):
    risk_score: int = Field(default=0, description="Calculated risk score based on transaction history")
    avg_daily_balance_cents: int = Field(default=0, description="Average daily balance in cents")
    income_spend_ratio: float = Field(default=0.0, description="Ratio of total credits to total debits")
    nsf_overdraft_count: int = Field(default=0, description="Number of times balance went negative or had nsf true")


class ScoringResult(BaseModel):
    approved: bool = Field(default=False, description="Whether the credit request is approved")
    credit_limit_cents: int = Field(default=0, description="Approved credit limit in cents")
    score_band: str = Field(default="bucket_0", description="Score band classification")
    amount_granted_cents: int = Field(default=0, description="Amount granted in cents, which may be less than or equal to the amount requested")
    decision_factors: DecisionFactors = Field(default=DecisionFactors(), description="Detailed decision factors contributing to the score")
