import time
import uuid
from typing import Awaitable, Callable
from http import HTTPStatus
from fastapi import Request
from starlette.responses import Response

from app.contexts import set_request_id, set_user_id
from app.logger import logger
from app.metrics import HTTP_REQUEST_DURATION_SECONDS, HTTP_REQUESTS_TOTAL


async def middleware(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    """
    Middleware that extracts or generates request_id, captures client IP/Port,
    and logs structured data about the request and response.
    """
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    set_request_id(request_id)
    start_time = time.time()

    client_host = request.client.host if request.client else "unknown"
    client_port = request.client.port if request.client else 0

    try:
        response = await call_next(request)
        duration_ms = (time.time() - start_time) * 1000

        user_id_from_scope = request.scope.get("user_id")
        if user_id_from_scope:
            set_user_id(user_id_from_scope)

        try:
            status_phrase = HTTPStatus(response.status_code).phrase
        except ValueError:
            status_phrase = ""

        logger.bind(
            event="http_request",
            http_method=request.method,
            http_path=request.url.path,
            http_status_code=response.status_code,
            http_url=str(request.url),
            network_client_ip=client_host,
            network_client_port=client_port,
            duration_ms=round(duration_ms, 2)
        ).info(f"{client_host}:{client_port} - \"{request.method} {request.url.path}\" {response.status_code} {status_phrase}")

        response.headers["X-Request-ID"] = request_id
        response.headers["X-Duration-Ms"] = str(int(duration_ms))

        route = request.scope.get("route")
        path = route.path if route else request.url.path

        HTTP_REQUEST_DURATION_SECONDS.labels(
            method=request.method, path=path
        ).observe(duration_ms / 1000)

        HTTP_REQUESTS_TOTAL.labels(
            method=request.method, path=path, status=response.status_code
        ).inc()

        return response

    except Exception as e:
        duration_ms = (time.time() - start_time) * 1000

        user_id_from_scope = request.scope.get("user_id")
        if user_id_from_scope:
            set_user_id(user_id_from_scope)

        logger.bind(
            event="http_request_error",
            http_method=request.method,
            http_path=request.url.path,
            network_client_ip=client_host,
            duration_ms=round(duration_ms, 2),
            error=str(e)
        ).error("Request failed")
        raise e
