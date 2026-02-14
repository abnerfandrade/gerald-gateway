from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import db
from app.repositories.bnpl_plan import BnplPlanRepository
from app.repositories.bnpl_installment import BnplInstallmentRepository


async def get_bnpl_plan_repository(
    session: AsyncSession = Depends(db),
) -> BnplPlanRepository:
    return BnplPlanRepository(session=session)


async def get_bnpl_installment_repository(
    session: AsyncSession = Depends(db),
) -> BnplInstallmentRepository:
    return BnplInstallmentRepository(session=session)
