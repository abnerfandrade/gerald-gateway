from app.services.risk_scoring.logic import RiskLogic
from app.services.risk_scoring.datatypes import ScoringResult
from app.services.bank_api.service import BankApiService


class RiskScoringService:
    DECISION_TABLE = [
        {
            "min": 0,
            "max": 9,
            "approved": False,
            "credit_limit_cents": 0,
        },
        {
            "min": 10,
            "max": 24,
            "approved": True,
            "credit_limit_cents": 10000,
        },
        {
            "min": 25,
            "max": 39,
            "approved": True,
            "credit_limit_cents": 20000,
        },
        {
            "min": 40,
            "max": 54,
            "approved": True,
            "credit_limit_cents": 30000,
        },
        {
            "min": 55,
            "max": 69,
            "approved": True,
            "credit_limit_cents": 40000,
        },
        {
            "min": 70,
            "max": 84,
            "approved": True,
            "credit_limit_cents": 50000,
        },
        {
            "min": 85,
            "max": 100,
            "approved": True,
            "credit_limit_cents": 60000,
        }
    ]

    def __init__(self, bank_service: BankApiService):
        self.bank_service = bank_service
        self.logic = RiskLogic()

    async def make_approval_decision(self, user_id: str, amount_requested: int) -> ScoringResult:
        raw_transactions = await self.bank_service.get_transactions(user_id)
        filtered_transactions = self.logic.filter_last_90_days(raw_transactions.transactions)

        average_balance = self.logic.average_daily_balance(filtered_transactions)
        income_spend_ratio = self.logic.calculate_income_spend_ratio(filtered_transactions)
        nsf_overdraft_count = self.logic.nsf_overdraft_count(filtered_transactions)

        risk_score = self.logic.calculate_risk_score(average_balance, income_spend_ratio, nsf_overdraft_count)

        decision = {}
        for rule in self.DECISION_TABLE:
            if rule["min"] <= risk_score <= rule["max"]:
                decision = {
                    "approved": rule["approved"],
                    "credit_limit_cents": rule["credit_limit_cents"],
                    "amount_granted_cents": min(amount_requested, rule["credit_limit_cents"]),
                    "decision_factors": {
                        "risk_score": risk_score,
                        "avg_daily_balance_cents": average_balance,
                        "income_spend_ratio": income_spend_ratio,
                        "nsf_overdraft_count": nsf_overdraft_count,
                    }
                }
                break

        return ScoringResult(**decision)
