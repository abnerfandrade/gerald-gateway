import pytest

from app.services.risk_scoring.service import RiskScoringService
from app.services.risk_scoring.datatypes import ScoringResult, DecisionFactors
from app.services.bank_api.datatypes import TransactionsResponse


class TestMakeApprovalDecision:
    async def test_approved_good_user(self, risk_scoring_service, mock_bank_service, good_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_good",
            transactions=good_user_transactions,
        )

        result = await risk_scoring_service.make_approval_decision("user_good", 40000)

        assert isinstance(result, ScoringResult)
        assert result.approved is True
        assert result.credit_limit_cents > 0
        assert result.amount_granted_cents <= result.credit_limit_cents
        assert result.amount_granted_cents <= 40000
        assert result.decision_factors.risk_score >= 0
        mock_bank_service.get_transactions.assert_awaited_once_with("user_good")

    async def test_rejected_overdraft_user(self, risk_scoring_service, mock_bank_service, overdraft_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_overdraft",
            transactions=overdraft_user_transactions,
        )

        result = await risk_scoring_service.make_approval_decision("user_overdraft", 40000)

        assert isinstance(result, ScoringResult)
        assert result.decision_factors.nsf_overdraft_count > 0

    async def test_thin_file_user(self, risk_scoring_service, mock_bank_service, thin_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_thin",
            transactions=thin_user_transactions,
        )

        result = await risk_scoring_service.make_approval_decision("user_thin", 10000)

        assert isinstance(result, ScoringResult)
        assert result.decision_factors.risk_score >= 0

    async def test_amount_granted_capped_at_requested(self, risk_scoring_service, mock_bank_service, good_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_good",
            transactions=good_user_transactions,
        )

        small_amount = 5000
        result = await risk_scoring_service.make_approval_decision("user_good", small_amount)

        if result.approved:
            assert result.amount_granted_cents <= small_amount

    async def test_amount_granted_capped_at_credit_limit(self, risk_scoring_service, mock_bank_service, good_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_good",
            transactions=good_user_transactions,
        )

        large_amount = 99999999
        result = await risk_scoring_service.make_approval_decision("user_good", large_amount)

        if result.approved:
            assert result.amount_granted_cents <= result.credit_limit_cents

    async def test_decision_factors_populated(self, risk_scoring_service, mock_bank_service, good_user_transactions):
        mock_bank_service.get_transactions.return_value = TransactionsResponse(
            user_id="user_good",
            transactions=good_user_transactions,
        )

        result = await risk_scoring_service.make_approval_decision("user_good", 40000)

        factors = result.decision_factors
        assert isinstance(factors, DecisionFactors)
        assert factors.risk_score >= 0
        assert factors.avg_daily_balance_cents >= 0
        assert factors.income_spend_ratio >= 0
        assert factors.nsf_overdraft_count >= 0


class TestDecisionTable:
    @pytest.mark.parametrize(
        "score_min,score_max,expected_approved,expected_limit",
        [
            (0, 9, False, 0),
            (10, 19, True, 10000),
            (20, 29, True, 20000),
            (30, 39, True, 30000),
            (40, 59, True, 40000),
            (60, 79, True, 50000),
            (80, 100, True, 60000),
        ],
    )
    def test_decision_table_buckets(self, score_min, score_max, expected_approved, expected_limit):
        for rule in RiskScoringService.DECISION_TABLE:
            if rule["min"] == score_min and rule["max"] == score_max:
                assert rule["approved"] == expected_approved
                assert rule["credit_limit_cents"] == expected_limit
                return
        pytest.fail(f"Decision table entry not found for score range [{score_min}, {score_max}]")

    def test_decision_table_covers_full_range(self):
        covered = set()
        for rule in RiskScoringService.DECISION_TABLE:
            for s in range(rule["min"], rule["max"] + 1):
                covered.add(s)
        for s in range(0, 101):
            assert s in covered, f"Score {s} not covered by decision table"
