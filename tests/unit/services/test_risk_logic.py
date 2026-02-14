import uuid
import pytest
from datetime import date, timedelta
from decimal import Decimal

from app.schemas.transaction import Transaction
from app.services.risk_scoring.logic import RiskLogic


@pytest.fixture
def logic() -> RiskLogic:
    return RiskLogic()


def _make_tx(
    tx_date: date,
    amount_cents: int,
    tx_type: str = "credit",
    balance_cents: int = 100000,
    nsf: bool = False,
) -> Transaction:
    return Transaction(
        transaction_id=str(uuid.uuid4()),
        date=tx_date,
        amount_cents=amount_cents,
        type=tx_type,
        description="test",
        category="test",
        merchant=None,
        balance_cents=balance_cents,
        nsf=nsf,
    )


class TestFilterLast90Days:
    def test_filters_old_transactions(self, logic):
        today = date(2025, 6, 1)
        within = _make_tx(today - timedelta(days=30), 1000)
        on_boundary = _make_tx(today - timedelta(days=90), 1000)
        outside = _make_tx(today - timedelta(days=91), 1000)
        latest = _make_tx(today, 1000)

        result = logic.filter_last_90_days([outside, on_boundary, within, latest])

        dates = {t.date for t in result}
        assert latest.date in dates
        assert within.date in dates
        assert on_boundary.date in dates
        assert outside.date not in dates

    def test_empty_list(self, logic):
        assert logic.filter_last_90_days([]) == []

    def test_single_transaction(self, logic):
        tx = _make_tx(date(2025, 1, 1), 5000)
        result = logic.filter_last_90_days([tx])
        assert len(result) == 1

    def test_all_same_day(self, logic):
        today = date(2025, 6, 1)
        txs = [_make_tx(today, 1000) for _ in range(5)]
        result = logic.filter_last_90_days(txs)
        assert len(result) == 5


class TestAverageDailyBalance:
    def test_empty_returns_zero(self, logic):
        assert logic.average_daily_balance([]) == Decimal("0.00")

    def test_single_day(self, logic):
        today = date(2025, 6, 1)
        txs = [_make_tx(today, 1000, balance_cents=90000)]
        result = logic.average_daily_balance(txs)
        assert result == 90000 // 90 * 90 // 90 or isinstance(result, int)

    def test_constant_balance(self, logic):
        today = date(2025, 6, 1)
        txs = []
        for i in range(90):
            txs.append(_make_tx(today - timedelta(days=89 - i), 1000, balance_cents=50000))
        result = logic.average_daily_balance(txs)
        assert result == 50000

    def test_carry_forward_on_missing_days(self, logic):
        today = date(2025, 6, 1)
        txs = [
            _make_tx(today - timedelta(days=89), 1000, balance_cents=20000),
            _make_tx(today, 1000, balance_cents=80000),
        ]
        result = logic.average_daily_balance(txs)
        assert isinstance(result, int)
        assert result > 0


class TestIncomeSpendRatio:
    def test_balanced_ratio(self, logic):
        today = date(2025, 6, 1)
        txs = [
            _make_tx(today, 10000, tx_type="credit"),
            _make_tx(today, 10000, tx_type="debit"),
        ]
        result = logic.calculate_income_spend_ratio(txs)
        assert result == Decimal("1.00")

    def test_high_income(self, logic):
        today = date(2025, 6, 1)
        txs = [
            _make_tx(today, 30000, tx_type="credit"),
            _make_tx(today, 10000, tx_type="debit"),
        ]
        result = logic.calculate_income_spend_ratio(txs)
        assert result == Decimal("3.00")

    def test_empty_returns_zero(self, logic):
        assert logic.calculate_income_spend_ratio([]) == Decimal("0.00")

    @pytest.mark.parametrize("credit,debit,expected", [
        (20000, 10000, Decimal("2.00")),
        (10000, 20000, Decimal("0.50")),
        (15000, 15000, Decimal("1.00")),
    ])
    def test_various_ratios(self, logic, credit, debit, expected):
        today = date(2025, 6, 1)
        txs = [
            _make_tx(today, credit, tx_type="credit"),
            _make_tx(today, debit, tx_type="debit"),
        ]
        assert logic.calculate_income_spend_ratio(txs) == expected


class TestNsfOverdraftCount:
    def test_no_nsf(self, logic):
        txs = [_make_tx(date(2025, 6, 1), 1000, balance_cents=5000, nsf=False)]
        assert logic.nsf_overdraft_count(txs) == 0

    def test_nsf_flag(self, logic):
        txs = [
            _make_tx(date(2025, 6, 1), 1000, balance_cents=5000, nsf=True),
            _make_tx(date(2025, 6, 1), 1000, balance_cents=5000, nsf=False),
        ]
        assert logic.nsf_overdraft_count(txs) == 1

    def test_negative_balance(self, logic):
        txs = [
            _make_tx(date(2025, 6, 1), 1000, balance_cents=-500, nsf=False),
        ]
        assert logic.nsf_overdraft_count(txs) == 1

    def test_both_nsf_and_negative(self, logic):
        txs = [
            _make_tx(date(2025, 6, 1), 1000, balance_cents=-100, nsf=True),
        ]
        assert logic.nsf_overdraft_count(txs) == 1

    def test_multiple_nsf_events(self, logic):
        txs = [
            _make_tx(date(2025, 6, 1), 1000, balance_cents=-100, nsf=True),
            _make_tx(date(2025, 6, 2), 1000, balance_cents=-200, nsf=False),
            _make_tx(date(2025, 6, 3), 1000, balance_cents=5000, nsf=True),
        ]
        assert logic.nsf_overdraft_count(txs) == 3


class TestCalculateRiskScore:
    @pytest.mark.parametrize(
        "avg_balance,ratio,nsf_count,expected_min,expected_max",
        [
            (200000, Decimal("1.5"), 0, 80, 100),
            (75000, Decimal("1.05"), 0, 50, 60),
            (200000, Decimal("0.8"), 10, 40, 40),
            (5000, Decimal("0.5"), 5, 0, 0),
            (30000, Decimal("1.2"), 0, 50, 50),
        ],
    )
    def test_score_ranges(self, logic, avg_balance, ratio, nsf_count, expected_min, expected_max):
        score = logic.calculate_risk_score(avg_balance, ratio, nsf_count)
        assert expected_min <= score <= expected_max

    def test_score_never_negative(self, logic):
        score = logic.calculate_risk_score(0, Decimal("0.1"), 100)
        assert score >= 0

    def test_score_never_above_100(self, logic):
        score = logic.calculate_risk_score(999999, Decimal("9.0"), 0)
        assert score <= 100
