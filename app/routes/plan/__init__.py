from fastapi import APIRouter, Depends, FastAPI, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import db
from app.routes.plan.datatypes import PlanResponse

router = APIRouter(prefix="/v1/plan", tags=["plan"])


def init_app(app: FastAPI) -> None:
    app.include_router(router)


@router.get("/{plan_id}")
async def get_plan(
    plan_id: str = Path(..., description="Plan UUID"),
    session: AsyncSession = Depends(db),
) -> PlanResponse:
    pass
