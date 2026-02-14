from app.middlewares import request_id
from fastapi import FastAPI


def init_app(app: FastAPI) -> None:
    register_middleware = app.middleware("http")
    register_middleware(request_id.middleware)
