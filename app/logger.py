import logging
import sys
from loguru import logger
from app.contexts import get_request_id, get_user_id
from app.config import settings


class InterceptHandler(logging.Handler):
    """Intercept logs from standard logging and redirect to Loguru."""
    def emit(self, record):
        try:
            level = logger.level(record.levelname).name
        except ValueError:
            level = record.levelno

        frame, depth = logging.currentframe(), 2
        while frame.f_code.co_filename == logging.__file__:
            frame = frame.f_back
            depth += 1

        logger.opt(depth=depth, exception=record.exc_info).log(
            level, record.getMessage()
        )


def context_patcher(record):
    """Inject automatically the request_id and user_id from context into every log record."""
    record["extra"]["request_id"] = get_request_id()
    record["extra"]["user_id"] = get_user_id()
    record["extra"]["duration_ms"] = record.get('extra', {}).get('duration_ms', 0)


def setup_logger():
    logger.remove()

    logger.configure(patcher=context_patcher)

    if settings.ENVIRONMENT == "production":
        logger.add(
            sys.stdout,
            serialize=True,
            level=settings.LOG_LEVEL,
            enqueue=True
        )
    else:
        logger.add(
            sys.stdout,
            colorize=True,
            format=("<green>{time:HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{extra[request_id]}</cyan> | "
                    "<cyan>{extra[user_id]}</cyan> | <level>{name}:{function}:{line} - {message} - {extra[duration_ms]}ms</level>"),
            level=settings.LOG_LEVEL
        )

    logging.basicConfig(handlers=[InterceptHandler()], level=0)

    loggers_to_silence = ["uvicorn", "uvicorn.error", "fastapi"]
    for logger_name in loggers_to_silence:
        mod_logger = logging.getLogger(logger_name)
        mod_logger.handlers = [InterceptHandler()]
        mod_logger.propagate = False

    logging.getLogger("uvicorn.access").handlers = []
    logging.getLogger("uvicorn.access").propagate = False


__all__ = ["logger", "setup_logger"]
