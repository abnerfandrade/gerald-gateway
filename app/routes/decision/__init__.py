from loguru import logger
from datetime import date

from fastapi import APIRouter, BackgroundTasks, Depends, FastAPI, HTTPException, Query, Request, status

from app.config import settings
from app.utils.date_utils import add_months
from app.routes.decision.datatypes import DecisionRequest, DecisionResponse
from app.routes.decision.dependencies import (
    get_risk_scoring_service,
    get_bnpl_decision_repository,
    get_bnpl_plan_repository,
    get_bnpl_installment_repository,
    get_outbound_webhook_repository,
    get_ledger_service,
)
from app.services.risk_scoring.service import RiskScoringService
from app.services.ledger.service import LedgerService
from app.repositories.bnpl_decision import BnplDecisionRepository, BnplDecisionCreate, BnplDecisionFilters
from app.repositories.bnpl_plan import BnplPlanRepository, BnplPlanCreate
from app.repositories.bnpl_installment import BnplInstallmentRepository, BnplInstallmentCreate
from app.repositories.outbound_webhook import OutboundWebhookRepository, OutboundWebhookCreate
from app.contexts import set_user_id

router = APIRouter(prefix="/v1/decision", tags=["decision"])


def init_app(app: FastAPI) -> None:
    app.include_router(router)


@router.post("/")
async def decision(
    request: DecisionRequest,
    http_request: Request,
    background_tasks: BackgroundTasks,
    risk_scoring_service: RiskScoringService = Depends(get_risk_scoring_service),
    decision_repository: BnplDecisionRepository = Depends(get_bnpl_decision_repository),
    plan_repository: BnplPlanRepository = Depends(get_bnpl_plan_repository),
    installment_repository: BnplInstallmentRepository = Depends(get_bnpl_installment_repository),
    webhook_repository: OutboundWebhookRepository = Depends(get_outbound_webhook_repository),
    ledger_service: LedgerService = Depends(get_ledger_service),
) -> DecisionResponse:
    """Process a BNPL decision request."""
    set_user_id(request.user_id)
    http_request.scope["user_id"] = request.user_id

    try:
        scoring_result = await risk_scoring_service.make_approval_decision(
            user_id=request.user_id,
            amount_requested=request.amount_cents_requested,
        )
        logger.info(f"Decision made: approved={scoring_result.approved}")

        decision_data = BnplDecisionCreate(
            user_id=request.user_id,
            requested_cents=request.amount_cents_requested,
            approved=scoring_result.approved,
            credit_limit_cents=scoring_result.credit_limit_cents,
            amount_granted_cents=scoring_result.amount_granted_cents,
            score_numeric=scoring_result.decision_factors.risk_score,
            score_band=scoring_result.score_band,
            risk_factors=scoring_result.decision_factors.model_dump(),
        )
        saved_decision = await decision_repository.create(decision_data)
        logger.info(f"Decision saved to database with ID: {saved_decision.id}")

        plan_id = None
        if scoring_result.approved:
            plan_data = BnplPlanCreate(
                decision_id=saved_decision.id,
                user_id=request.user_id,
                total_cents=scoring_result.amount_granted_cents,
            )
            saved_plan = await plan_repository.create(plan_data)
            plan_id = str(saved_plan.id)
            logger.info(f"Plan created with ID: {plan_id}")

            installment_amount = scoring_result.amount_granted_cents // 4
            today = date.today()

            for i in range(1, 5):
                due_date = add_months(today, i)
                installment_data = BnplInstallmentCreate(
                    plan_id=saved_plan.id,
                    amount_cents=installment_amount,
                    due_date=due_date,
                )
                saved_installment = await installment_repository.create(installment_data)
                logger.info(f"Installment created for plan ID {saved_plan.id} with ID: {saved_installment.id}")

            webhook_data = OutboundWebhookCreate(
                event_type="loan_created",
                target_url=settings.LEDGER_WEBHOOK_URL,
                payload={
                    "event_type": "loan_created",
                    "user_id": request.user_id,
                    "approved": scoring_result.approved,
                    "amount_granted_cents": scoring_result.amount_granted_cents,
                    "plan_id": plan_id,
                },
            )
            saved_webhook = await webhook_repository.create(webhook_data)
            logger.info(f"Outbound webhook created with ID: {saved_webhook.id}")

            background_tasks.add_task(
                ledger_service.send_decision_webhook, 
                str(saved_webhook.id)
            )
            logger.info(f"Webhook send task enqueued for webhook ID: {saved_webhook.id}")

        return DecisionResponse(
            approved=scoring_result.approved,
            credit_limit_cents=scoring_result.credit_limit_cents,
            amount_granted_cents=scoring_result.amount_granted_cents,
            plan_id=plan_id,
            decision_factors=scoring_result.decision_factors.model_dump()
        )
    except Exception as e:
        logger.error(f"Error making decision: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error making decision")


@router.get("/history")
async def history(
    http_request: Request,
    user_id: str = Query(..., description="User id"),
    decision_repository: BnplDecisionRepository = Depends(get_bnpl_decision_repository),
) -> list[DecisionResponse]:
    """Retrieve decision history for a specific user."""
    set_user_id(user_id)
    http_request.scope["user_id"] = user_id

    try:
        filters = BnplDecisionFilters(user_id=user_id)
        decisions = await decision_repository.get_all(filters=filters)
        logger.info(f"Retrieved {len(decisions)} decisions")

        return [
            DecisionResponse(
                approved=decision.approved,
                credit_limit_cents=decision.credit_limit_cents,
                amount_granted_cents=decision.amount_granted_cents,
                plan_id=str(decision.plans[0].id) if decision.plans else None,
                decision_factors=decision.risk_factors or {}
            )
            for decision in decisions
        ]
    except Exception as e:
        logger.error(f"Error retrieving decision history: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error retrieving decision history")
