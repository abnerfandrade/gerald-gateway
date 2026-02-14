from fastapi import FastAPI
from app.routes import decision, plan, health, metrics


def init_app(app: FastAPI) -> None:
    decision.init_app(app)
    plan.init_app(app)
    health.init_app(app)
    metrics.init_app(app)
