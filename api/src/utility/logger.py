"""JSON log lines carrying the mandatory fields of api-design.md section 8."""

import json
import logging
import sys
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Any

from src.middleware.correlation_id import get_correlation_id
from src.settings.settings import Settings

LOGGER_NAME = "odd_even_check"

_LEVEL_NAMES = {
    logging.DEBUG: "DEBUG",
    logging.INFO: "INFO",
    logging.WARNING: "WARN",
    logging.ERROR: "ERROR",
}

_endpoint: ContextVar[str | None] = ContextVar("endpoint", default=None)
_logger = logging.getLogger(LOGGER_NAME)


def bind_endpoint(endpoint: str) -> Token[str | None]:
    return _endpoint.set(endpoint)


def reset_endpoint(token: Token[str | None]) -> None:
    _endpoint.reset(token)


def log_event(
    level: int,
    message: str,
    *,
    status_code: int | None = None,
    duration_ms: float | None = None,
    **fields: Any,
) -> None:
    """Writes one entry. Callers pass only codes and outcomes, never the typed number."""
    request_fields = {
        "correlationId": get_correlation_id() or None,
        "endpoint": _endpoint.get(),
        "statusCode": status_code,
        "durationMs": duration_ms,
    }
    _logger.log(level, message, extra={"log_fields": {**request_fields, **fields}})


class JsonFormatter(logging.Formatter):
    def __init__(self, settings: Settings) -> None:
        super().__init__()
        self._settings = settings

    def format(self, record: logging.LogRecord) -> str:
        fields: dict[str, Any] = dict(getattr(record, "log_fields", {}))
        entry = {
            "timestamp": _iso_utc(record.created),
            "level": _LEVEL_NAMES.get(record.levelno, record.levelname),
            "correlationId": fields.pop("correlationId", None),
            "service": self._settings.service_name,
            "environment": self._settings.environment,
            "endpoint": fields.pop("endpoint", None),
            "statusCode": fields.pop("statusCode", None),
            "durationMs": fields.pop("durationMs", None),
            "message": record.getMessage(),
            **fields,
        }
        return json.dumps(entry)


def configure_logging(settings: Settings) -> None:
    _logger.setLevel(settings.log_level)
    _logger.propagate = False
    formatter = JsonFormatter(settings)
    for handler in _logger.handlers:
        if getattr(handler, "is_service_handler", False):
            handler.setFormatter(formatter)
            return
    handler = logging.StreamHandler(sys.stdout)
    handler.is_service_handler = True  # type: ignore[attr-defined]
    handler.setFormatter(formatter)
    _logger.addHandler(handler)


def _iso_utc(created: float) -> str:
    moment = datetime.fromtimestamp(created, UTC).isoformat(timespec="milliseconds")
    return moment.replace("+00:00", "Z")
