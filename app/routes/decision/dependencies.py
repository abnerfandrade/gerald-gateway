
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import db
from app.repositories.bnpl_decision import BnplDecisionRepository
from app.repositories.bnpl_plan import BnplPlanRepository
from app.repositories.bnpl_installment import BnplInstallmentRepository
from app.repositories.outbound_webhook import OutboundWebhookRepository
from app.services.risk_scoring.service import RiskScoringService
from app.services.ledger.service import LedgerService
from app.services.bank_api.service import BankApiService


def get_risk_scoring_service(
    bank_api: BankApiService = Depends(),
) -> RiskScoringService:
    return RiskScoringService(bank_service=bank_api)


async def get_bnpl_decision_repository(
    session: AsyncSession = Depends(db),
) -> BnplDecisionRepository:
    return BnplDecisionRepository(session=session)


async def get_bnpl_plan_repository(
    session: AsyncSession = Depends(db),
) -> BnplPlanRepository:
    return BnplPlanRepository(session=session)


async def get_bnpl_installment_repository(
    session: AsyncSession = Depends(db),
) -> BnplInstallmentRepository:
    return BnplInstallmentRepository(session=session)


async def get_outbound_webhook_repository(
    session: AsyncSession = Depends(db),
) -> OutboundWebhookRepository:
    return OutboundWebhookRepository(session=session)


async def get_ledger_service(
    webhook_repository: OutboundWebhookRepository = Depends(get_outbound_webhook_repository),
) -> LedgerService:
    return LedgerService(webhook_repository=webhook_repository)
