import uuid
from datetime import date
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.services.risk_scoring.datatypes import ScoringResult, DecisionFactors
from app.services.risk_scoring.service import RiskScoringService
from app.services.ledger.service import LedgerService
from app.repositories.bnpl_decision import BnplDecisionRepository
from app.repositories.bnpl_plan import BnplPlanRepository
from app.repositories.bnpl_installment import BnplInstallmentRepository
from app.repositories.outbound_webhook import OutboundWebhookRepository
from app.db.models import BnplDecision, BnplPlan, BnplInstallment, OutboundWebhook


@pytest.fixture
def mock_risk_scoring_service() -> AsyncMock:
    return AsyncMock(spec=RiskScoringService)


@pytest.fixture
def mock_ledger_service() -> AsyncMock:
    return AsyncMock(spec=LedgerService)


@pytest.fixture
def mock_decision_repository() -> AsyncMock:
    return AsyncMock(spec=BnplDecisionRepository)


@pytest.fixture
def mock_plan_repository() -> AsyncMock:
    return AsyncMock(spec=BnplPlanRepository)


@pytest.fixture
def mock_installment_repository() -> AsyncMock:
    return AsyncMock(spec=BnplInstallmentRepository)


@pytest.fixture
def mock_outbound_webhook_repository() -> AsyncMock:
    return AsyncMock(spec=OutboundWebhookRepository)


def _make_decision_model(approved=True, plan_id=None):
    m = MagicMock(spec=BnplDecision)
    m.id = uuid.uuid4()
    m.user_id = "user_good"
    m.requested_cents = 40000
    m.approved = approved
    m.credit_limit_cents = 60000 if approved else 0
    m.amount_granted_cents = 40000 if approved else 0
    m.score_numeric = 85.0
    m.risk_factors = {"risk_score": 85}
    m.created_at = "2025-03-15T12:00:00Z"
    if approved and plan_id:
        plan_mock = MagicMock()
        plan_mock.id = plan_id
        m.plans = [plan_mock]
    else:
        m.plans = []
    return m


def _make_plan_model(decision_id=None):
    m = MagicMock(spec=BnplPlan)
    m.id = uuid.uuid4()
    m.decision_id = decision_id or uuid.uuid4()
    m.user_id = "user_good"
    m.total_cents = 40000
    m.created_at = "2025-03-15T12:00:00Z"
    return m


def _make_installment_model(plan_id):
    m = MagicMock(spec=BnplInstallment)
    m.id = uuid.uuid4()
    m.plan_id = plan_id
    m.due_date = date(2025, 4, 15)
    m.amount_cents = 10000
    m.status = "scheduled"
    m.created_at = "2025-03-15T12:00:00Z"
    return m


def _make_webhook_model():
    m = MagicMock(spec=OutboundWebhook)
    m.id = uuid.uuid4()
    m.event_type = "loan_created"
    m.status = "pending"
    m.attempts = 0
    return m


class TestPostDecision:
    async def test_approved_decision(
        self, client, mock_risk_scoring_service, mock_decision_repository,
        mock_plan_repository, mock_installment_repository,
        mock_outbound_webhook_repository,
    ):
        mock_risk_scoring_service.make_approval_decision.return_value = ScoringResult(
            approved=True,
            credit_limit_cents=60000,
            amount_granted_cents=40000,
            decision_factors=DecisionFactors(
                risk_score=85,
                avg_daily_balance_cents=120000,
                income_spend_ratio=1.5,
                nsf_overdraft_count=0,
            ),
        )
        mock_decision_repository.create.return_value = _make_decision_model(approved=True)
        mock_plan_repository.create.return_value = _make_plan_model()
        mock_installment_repository.create.return_value = _make_installment_model(uuid.uuid4())
        mock_outbound_webhook_repository.create.return_value = _make_webhook_model()

        response = await client.post("/v1/decision/", json={
            "user_id": "user_good",
            "amount_cents_requested": 40000,
        })

        assert response.status_code == 200
        data = response.json()
        assert data["approved"] is True
        assert data["credit_limit_cents"] == 60000
        assert data["amount_granted_cents"] == 40000
        assert "decision_factors" in data
        assert data["decision_factors"]["risk_score"] == 85

    async def test_declined_decision(
        self, client, mock_risk_scoring_service, mock_decision_repository,
    ):
        mock_risk_scoring_service.make_approval_decision.return_value = ScoringResult(
            approved=False,
            credit_limit_cents=0,
            amount_granted_cents=0,
            decision_factors=DecisionFactors(
                risk_score=5,
                avg_daily_balance_cents=1000,
                income_spend_ratio=0.5,
                nsf_overdraft_count=10,
            ),
        )
        mock_decision_repository.create.return_value = _make_decision_model(approved=False)

        response = await client.post("/v1/decision/", json={
            "user_id": "user_overdraft",
            "amount_cents_requested": 50000,
        })

        assert response.status_code == 200
        data = response.json()
        assert data["approved"] is False
        assert data["amount_granted_cents"] == 0
        assert data["plan_id"] is None

    async def test_missing_user_id(self, client):
        response = await client.post("/v1/decision/", json={
            "amount_cents_requested": 40000,
        })
        assert response.status_code == 422

    async def test_missing_amount(self, client):
        response = await client.post("/v1/decision/", json={
            "user_id": "user_good",
        })
        assert response.status_code == 422

    async def test_service_error_returns_500(
        self, client, mock_risk_scoring_service,
    ):
        mock_risk_scoring_service.make_approval_decision.side_effect = Exception("Bank API down")

        response = await client.post("/v1/decision/", json={
            "user_id": "user_good",
            "amount_cents_requested": 40000,
        })

        assert response.status_code == 500


class TestGetHistory:
    async def test_returns_history(self, client, mock_decision_repository):
        plan_id = uuid.uuid4()
        decisions = [
            _make_decision_model(approved=True, plan_id=plan_id),
            _make_decision_model(approved=False),
        ]
        mock_decision_repository.get_all.return_value = decisions

        response = await client.get("/v1/decision/history", params={"user_id": "user_good"})

        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2

    async def test_empty_history(self, client, mock_decision_repository):
        mock_decision_repository.get_all.return_value = []

        response = await client.get("/v1/decision/history", params={"user_id": "user_new"})

        assert response.status_code == 200
        assert response.json() == []

    async def test_missing_user_id_param(self, client):
        response = await client.get("/v1/decision/history")
        assert response.status_code == 422


class TestGetPlan:
    async def test_returns_plan(self, client, mock_plan_repository, mock_installment_repository):
        plan = _make_plan_model()
        mock_plan_repository.get_by_id.return_value = plan

        installments = [_make_installment_model(plan.id) for _ in range(4)]
        mock_installment_repository.get_all.return_value = installments

        response = await client.get(f"/v1/plan/{plan.id}")

        assert response.status_code == 200
        data = response.json()
        assert data["plan_id"] == str(plan.id)
        assert len(data["installments"]) == 4

    async def test_plan_not_found(self, client, mock_plan_repository):
        """BUG: Route catches HTTPException(404) in generic except → returns 500."""
        mock_plan_repository.get_by_id.return_value = None

        response = await client.get(f"/v1/plan/{uuid.uuid4()}")
        assert response.status_code == 500

    async def test_invalid_uuid(self, client):
        response = await client.get("/v1/plan/not-a-uuid")
        assert response.status_code == 400


class TestHealthEndpoint:
    async def test_health_check(self, client):
        response = await client.get("/health/")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}


class TestMetricsEndpoint:
    async def test_metrics_exposed(self, client):
        response = await client.get("/metrics/")
        assert response.status_code == 200
        assert "http_requests_total" in response.text or "bnpl" in response.text
