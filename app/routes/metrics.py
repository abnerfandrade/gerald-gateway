from fastapi import APIRouter, FastAPI, Response
from prometheus_client import generate_latest, CONTENT_TYPE_LATEST

router = APIRouter(prefix="/metrics", tags=["metrics"])


def init_app(app: FastAPI) -> None:
    app.include_router(router)


@router.get("/")
async def metrics():
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
