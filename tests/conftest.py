import uuid
from datetime import date, timedelta
from typing import AsyncGenerator
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import JSON, MetaData
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.dialects.postgresql import JSONB
from httpx import AsyncClient, ASGITransport

from app import create_app
from app.db.database import Base
from app.schemas.transaction import Transaction
from app.services.bank_api.service import BankApiService
from app.services.risk_scoring.logic import RiskLogic
from app.services.risk_scoring.service import RiskScoringService
from app.services.ledger.service import LedgerService
from app.repositories.bnpl_decision import BnplDecisionRepository
from app.repositories.bnpl_plan import BnplPlanRepository
from app.repositories.bnpl_installment import BnplInstallmentRepository
from app.repositories.outbound_webhook import OutboundWebhookRepository
from app.routes.decision.dependencies import (
    get_risk_scoring_service,
    get_bnpl_decision_repository,
    get_bnpl_plan_repository,
    get_bnpl_installment_repository,
    get_outbound_webhook_repository,
    get_ledger_service,
)
from app.routes.plan.dependencies import (
    get_bnpl_plan_repository as plan_get_plan_repo,
    get_bnpl_installment_repository as plan_get_installment_repo,
)


def _patch_jsonb_columns(metadata: MetaData) -> None:
    """Replace JSONB columns with JSON so SQLite can handle them."""
    for table in metadata.tables.values():
        for column in table.columns:
            if isinstance(column.type, JSONB):
                column.type = JSON()


@pytest.fixture
async def async_engine():
    """In-memory SQLite engine for integration tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    _patch_jsonb_columns(Base.metadata)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest.fixture
async def async_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Provide a transactional async session scoped to a single test."""
    session_factory = async_sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_factory() as session:
        yield session
        await session.rollback()


@pytest.fixture
def app(
    mock_risk_scoring_service,
    mock_ledger_service,
    mock_decision_repository,
    mock_plan_repository,
    mock_installment_repository,
    mock_outbound_webhook_repository,
):
    application = create_app()

    application.dependency_overrides[get_risk_scoring_service] = lambda: mock_risk_scoring_service
    application.dependency_overrides[get_bnpl_decision_repository] = lambda: mock_decision_repository
    application.dependency_overrides[get_bnpl_plan_repository] = lambda: mock_plan_repository
    application.dependency_overrides[get_bnpl_installment_repository] = lambda: mock_installment_repository
    application.dependency_overrides[get_outbound_webhook_repository] = lambda: mock_outbound_webhook_repository
    application.dependency_overrides[get_ledger_service] = lambda: mock_ledger_service
    application.dependency_overrides[plan_get_plan_repo] = lambda: mock_plan_repository
    application.dependency_overrides[plan_get_installment_repo] = lambda: mock_installment_repository

    return application


@pytest.fixture
async def client(app) -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
def decision_repository(async_session) -> BnplDecisionRepository:
    return BnplDecisionRepository(session=async_session)


@pytest.fixture
def plan_repository(async_session) -> BnplPlanRepository:
    return BnplPlanRepository(session=async_session)


@pytest.fixture
def installment_repository(async_session) -> BnplInstallmentRepository:
    return BnplInstallmentRepository(session=async_session)


@pytest.fixture
def webhook_repository(async_session) -> OutboundWebhookRepository:
    return OutboundWebhookRepository(session=async_session)


@pytest.fixture
def risk_logic() -> RiskLogic:
    return RiskLogic()


@pytest.fixture
def mock_bank_service() -> AsyncMock:
    return AsyncMock(spec=BankApiService)


@pytest.fixture
def risk_scoring_service(mock_bank_service) -> RiskScoringService:
    return RiskScoringService(bank_service=mock_bank_service)


@pytest.fixture
def mock_webhook_repository() -> AsyncMock:
    return AsyncMock(spec=OutboundWebhookRepository)


@pytest.fixture
def ledger_service(mock_webhook_repository) -> LedgerService:
    return LedgerService(webhook_repository=mock_webhook_repository)



@pytest.fixture
def base_date() -> date:
    return date(2026, 2, 14)


@pytest.fixture
def good_user_transactions(base_date) -> list[Transaction]:
    """Healthy user: high balance, income > spend, no NSF."""
    transactions = []
    balance = 150000
    for i in range(0, 90, 3):
        tx_date = base_date - timedelta(days=90 - i)
        transactions.append(Transaction(
            transaction_id=str(uuid.uuid4()),
            date=tx_date,
            amount_cents=300000,
            type="credit",
            description="Payroll deposit",
            category="income",
            merchant=None,
            balance_cents=balance + 300000,
            nsf=False,
        ))
        balance += 300000
        transactions.append(Transaction(
            transaction_id=str(uuid.uuid4()),
            date=tx_date,
            amount_cents=100000,
            type="debit",
            description="Rent payment",
            category="housing",
            merchant="Landlord",
            balance_cents=balance - 100000,
            nsf=False,
        ))
        balance -= 100000
    return transactions


@pytest.fixture
def overdraft_user_transactions(base_date) -> list[Transaction]:
    """User with frequent NSF and negative balances."""
    transactions = []
    balance = 5000
    for i in range(0, 90, 5):
        tx_date = base_date - timedelta(days=90 - i)
        transactions.append(Transaction(
            transaction_id=str(uuid.uuid4()),
            date=tx_date,
            amount_cents=20000,
            type="debit",
            description="Purchase",
            category="shopping",
            merchant="Store",
            balance_cents=balance - 20000,
            nsf=balance - 20000 < 0,
        ))
        balance -= 20000
        if i % 15 == 0:
            transactions.append(Transaction(
                transaction_id=str(uuid.uuid4()),
                date=tx_date,
                amount_cents=15000,
                type="credit",
                description="Deposit",
                category="income",
                merchant=None,
                balance_cents=balance + 15000,
                nsf=False,
            ))
            balance += 15000
    return transactions


@pytest.fixture
def thin_user_transactions(base_date) -> list[Transaction]:
    """User with very few transactions."""
    tx_date = base_date - timedelta(days=10)
    return [
        Transaction(
            transaction_id=str(uuid.uuid4()),
            date=tx_date,
            amount_cents=50000,
            type="credit",
            description="One-time deposit",
            category="income",
            merchant=None,
            balance_cents=50000,
            nsf=False,
        ),
        Transaction(
            transaction_id=str(uuid.uuid4()),
            date=tx_date,
            amount_cents=40000,
            type="debit",
            description="Purchase",
            category="shopping",
            merchant="Store",
            balance_cents=10000,
            nsf=False,
        ),
    ]


@pytest.fixture
def empty_transactions() -> list[Transaction]:
    return []
