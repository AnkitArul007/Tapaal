"""Console logging with request-local correlation and a fixed set of safe fields."""

import json
import logging
import re
from contextvars import ContextVar
from datetime import UTC, datetime

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)
_SENSITIVE = re.compile(r"x-api-key|authorization|signing_secret", re.IGNORECASE)


class RequestFormatter(logging.Formatter):
    def __init__(self, log_format: str) -> None:
        super().__init__()
        self.log_format = log_format

    def format(self, record: logging.LogRecord) -> str:
        timestamp = datetime.fromtimestamp(record.created, UTC).isoformat()
        correlation = request_id.get()
        message = record.getMessage()
        if _SENSITIVE.search(message):
            message = "[redacted]"
        # Exception strings can contain SQL parameters, request data or destination URLs.
        if record.exc_info and record.exc_info[0]:
            message += f" ({record.exc_info[0].__name__})"
        if self.log_format == "json":
            return json.dumps(
                {
                    "timestamp": timestamp,
                    "level": record.levelname,
                    "logger": record.name,
                    "request_id": correlation,
                    "message": message,
                }
            )
        return (
            f"{timestamp} {record.levelname} [{record.name}] "
            f"request_id={correlation or '-'} {message}"
        )


def configure_logging(level: str, log_format: str = "text") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(RequestFormatter(log_format))
    logging.basicConfig(level=level.upper(), handlers=[handler], force=True)

    # Uvicorn installs independent handlers before importing the app. The middleware
    # replaces its access log, which would otherwise include the raw query string.
    logging.getLogger("uvicorn.access").disabled = True
    server = logging.getLogger("uvicorn")
    server.handlers.clear()
    server.propagate = True
    for name in ("httpx", "httpcore", "aiosqlite"):
        logging.getLogger(name).setLevel(logging.WARNING)
