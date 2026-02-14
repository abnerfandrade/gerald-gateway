from fastapi import FastAPI

from app import middlewares, routes
from app.config import settings
from app.logger import setup_logger


def create_app() -> FastAPI:
    setup_logger()

    app = FastAPI(
        title=settings.SERVICE_NAME,
        version="1.0.0",
    )

    middlewares.init_app(app)
    routes.init_app(app)

    return app
