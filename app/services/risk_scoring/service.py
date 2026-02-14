from app.services.risk_scoring.logic import RiskLogic
from app.services.risk_scoring.datatypes import ScoringResult
from app.services.bank_api.service import BankApiService
from app.metrics import DECISION_COUNTER, CREDIT_LIMIT_DISTRIBUTION, RISK_SCORE_HISTOGRAM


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
            "max": 19,
            "approved": True,
            "credit_limit_cents": 10000,
        },
        {
            "min": 20,
            "max": 29,
            "approved": True,
            "credit_limit_cents": 20000,
        },
        {
            "min": 30,
            "max": 39,
            "approved": True,
            "credit_limit_cents": 30000,
        },
        {
            "min": 40,
            "max": 59,
            "approved": True,
            "credit_limit_cents": 40000,
        },
        {
            "min": 60,
            "max": 79,
            "approved": True,
            "credit_limit_cents": 50000,
        },
        {
            "min": 80,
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
                    "score_band": f"bucket_{rule['credit_limit_cents'] // 100}",
                    "decision_factors": {
                        "risk_score": risk_score,
                        "avg_daily_balance_cents": average_balance,
                        "income_spend_ratio": income_spend_ratio,
                        "nsf_overdraft_count": nsf_overdraft_count,
                    }
                }
                break
    
        scoring_result = ScoringResult(**decision)

        RISK_SCORE_HISTOGRAM.observe(risk_score)
        if scoring_result.approved:
            DECISION_COUNTER.labels(status="approved").inc()
            CREDIT_LIMIT_DISTRIBUTION.observe(scoring_result.credit_limit_cents)
        else:
            DECISION_COUNTER.labels(status="rejected").inc()
            CREDIT_LIMIT_DISTRIBUTION.observe(0)

        return scoring_result
