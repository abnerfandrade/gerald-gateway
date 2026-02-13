from fastapi import FastAPI

from app import routes
from app.config import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.SERVICE_NAME,
        version="1.0.0",
    )

    routes.init_app(app)

    return app
