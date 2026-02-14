from loguru import logger

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import db
from app.routes.decision.datatypes import DecisionRequest, DecisionResponse
from app.routes.decision.dependencies import get_risk_scoring_service
from app.services.bank_api.service import BankApiService
from app.services.risk_scoring.logic import RiskLogic
from app.services.risk_scoring.service import RiskScoringService

router = APIRouter(prefix="/v1/decision", tags=["decision"])


def init_app(app: FastAPI) -> None:
    app.include_router(router)


@router.post("/")
async def decision(
    request: DecisionRequest,
    risk_scoring_service: RiskScoringService = Depends(get_risk_scoring_service),
    session: AsyncSession = Depends(db),
) -> DecisionResponse:
    try:
        decision = await risk_scoring_service.make_approval_decision(
            user_id=request.user_id,
            amount_requested=request.amount_cents_requested,
        )
        logger.info(f"Decision made for user {request.user_id}")

        return DecisionResponse(
            approved=decision.approved,
            credit_limit_cents=decision.credit_limit_cents,
            amount_granted_cents=decision.amount_granted_cents,
            plan_id=None,
            decision_factors=decision.decision_factors.model_dump()
        )
    except Exception as e:
        logger.error(f"Error making decision for user {request.user_id}: {str(e)}")
        raise HTTPException(status_code=500, detail="Error making decision")


@router.get("/history")
async def history(
    user_id: str = Query(..., description="User id"),
    session: AsyncSession = Depends(db),
) -> list[DecisionResponse]:
    pass
