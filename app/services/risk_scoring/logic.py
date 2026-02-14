from datetime import timedelta
from decimal import Decimal
from typing import List, Dict

from app.schemas.transaction import Transaction


class RiskLogic:
    def filter_last_90_days(self, transactions: List[Transaction]) -> List[Transaction]:
        """Filter transactions to only include those from the last 90 days."""
        if not transactions:
            return []

        latest_date = max(t.date for t in transactions)
        cutoff_date = latest_date - timedelta(days=90)

        return [t for t in transactions if t.date >= cutoff_date]

    def average_daily_balance(self, transactions: List[Transaction]) -> int:
        """
        Calculate the average daily balance over the last 90 days.
        Carrying forward with the days with no transactions.
        """
        if not transactions:
            return Decimal("0.00")

        daily_balances: Dict[str, int] = {}
        for t in transactions:
            date_str = t.date.isoformat()
            daily_balances[date_str] = t.balance_cents

        latest_date = max(t.date for t in transactions)
        start_date = latest_date - timedelta(days=89)
        current_balance = 0
        for i in range(90):
            date_str = (start_date + timedelta(days=i)).isoformat()

            if date_str not in daily_balances:
                daily_balances[date_str] = current_balance
            current_balance = daily_balances[date_str]

        total = Decimal(sum(daily_balances.values()))

        return int(total / Decimal(90))

    def calculate_income_spend_ratio(self, transactions: List[Transaction]) -> Decimal:
        """Calculate the income to spend ratio."""
        if not transactions:
            return Decimal("0.00")

        total_credits = Decimal(sum(t.amount_cents for t in transactions if t.type == "credit"))
        total_debits = Decimal(sum(t.amount_cents for t in transactions if t.type == "debit"))

        return (total_credits / total_debits).quantize(Decimal("0.01"))

    def nsf_overdraft_count(self, transactions: List[Transaction]) -> int:
        """Count the number of times the balance went negative or got nsf true."""
        return sum(1 for t in transactions if t.balance_cents < 0 or t.nsf)

    def calculate_risk_score(
        self, average_balance: int, income_spend_ratio: Decimal, nsf_overdraft_count: int
    ) -> float:
        user_score = 0
        max_score = 100
        nsf_overdraft_penalty = 2

        user_score -= (nsf_overdraft_count * nsf_overdraft_penalty)

        if income_spend_ratio > 1.1:
            user_score += 40
        elif income_spend_ratio >= 1.0 and income_spend_ratio <= 1.1:
            user_score += 20
        else:
            user_score -= 10

        if average_balance > 100000:
            user_score += 70
        elif average_balance >= 50000 and average_balance <= 100000:
            user_score += 40
        elif average_balance >= 10000 and average_balance < 50000:
            user_score += 10
        elif average_balance <= 0:
            user_score -= 10

        return max(0, min(user_score, max_score))
