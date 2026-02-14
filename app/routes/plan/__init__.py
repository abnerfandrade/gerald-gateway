from uuid import UUID
from loguru import logger

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Path, Request, status

from app.routes.plan.datatypes import PlanResponse, InstallmentResponse
from app.routes.plan.dependencies import (
    get_bnpl_plan_repository,
    get_bnpl_installment_repository,
)
from app.repositories.bnpl_plan import BnplPlanRepository
from app.repositories.bnpl_installment import BnplInstallmentRepository, BnplInstallmentFilters
from app.contexts import set_user_id

router = APIRouter(prefix="/v1/plan", tags=["plan"])


def init_app(app: FastAPI) -> None:
    app.include_router(router)


@router.get("/{plan_id}")
async def get_plan(
    http_request: Request,
    plan_id: str = Path(..., description="Plan UUID"),
    plan_repository: BnplPlanRepository = Depends(get_bnpl_plan_repository),
    installment_repository: BnplInstallmentRepository = Depends(get_bnpl_installment_repository),
) -> PlanResponse:
    """Retrieve a BNPL repayment plan and its installments."""
    try:
        plan_uuid = UUID(plan_id)
        plan = await plan_repository.get_by_id(plan_uuid)

        if plan:
            set_user_id(plan.user_id)
            http_request.scope["user_id"] = plan.user_id

        if not plan:
            logger.warning(f"Plan not found with ID: {plan_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Plan not found"
            )

        logger.info(f"Retrieved plan {plan_id}")

        filters = BnplInstallmentFilters(plan_id=plan_uuid)
        installments = await installment_repository.get_all(filters=filters)

        logger.info(f"Retrieved {len(installments)} installments for plan {plan_id}")

        installment_responses = [
            InstallmentResponse(
                id=str(installment.id),
                due_date=installment.due_date,
                amount_cents=installment.amount_cents,
                status=installment.status,
                created_at=installment.created_at,
            )
            for installment in installments
        ]

        return PlanResponse(
            plan_id=str(plan.id),
            decision_id=str(plan.decision_id),
            user_id=plan.user_id,
            total_cents=plan.total_cents,
            created_at=plan.created_at,
            installments=installment_responses,
        )

    except ValueError:
        logger.warning(f"Invalid UUID format for plan_id: {plan_id}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid plan ID format")
    except Exception as e:
        logger.error(f"Error retrieving plan {plan_id}: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Error retrieving plan")
