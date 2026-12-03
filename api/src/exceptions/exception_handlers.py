import logging
import traceback
from datetime import UTC, datetime

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.exceptions.entry_refused_exception import EntryRefusedError
from src.exceptions.errorcodes.errorcodes import ErrorCode
from src.middleware.correlation_id import get_correlation_id
from src.models.odd_even_check_models import NUMBER_TO_CHECK_FIELD, ErrorDetail, ErrorResponse
from src.utility.logger import log_event

# fieldName is given only for the codes about the typed number (api-design.md section 5).
_FIELD_CODES = frozenset(
    {
        ErrorCode.NOTHING_TYPED,
        ErrorCode.NOT_A_VALID_NUMBER,
        ErrorCode.NOT_A_WHOLE_NUMBER,
        ErrorCode.OUT_OF_RANGE,
    }
)


def utc_now() -> datetime:
    return datetime.now(UTC)


def error_response(error_code: ErrorCode) -> JSONResponse:
    detail = ErrorDetail(
        errorCode=error_code,
        message=error_code.message,
        fieldName=NUMBER_TO_CHECK_FIELD if error_code in _FIELD_CODES else None,
        correlationId=get_correlation_id(),
        timestamp=utc_now(),
    )
    body = ErrorResponse(error=detail).model_dump(mode="json", exclude_none=True)
    return JSONResponse(status_code=error_code.status, content=body)


async def handle_entry_refused(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, EntryRefusedError)
    error_code = exc.error_code
    log_event(
        logging.WARNING, "Entry refused", status_code=error_code.status, errorCode=error_code.value
    )
    return error_response(error_code)


class UnexpectedErrorMiddleware:
    """Turns any unexpected failure into 500 OEN-5000; no stack trace reaches the caller."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        response_started = False

        async def send_tracking_start(message: Message) -> None:
            nonlocal response_started
            if message["type"] == "http.response.start":
                response_started = True
            await send(message)

        try:
            await self.app(scope, receive, send_tracking_start)
        except Exception as error:
            _log_unexpected(error)
            if response_started:
                raise
            await error_response(ErrorCode.INTERNAL_ERROR)(scope, receive, send)


def _log_unexpected(error: Exception) -> None:
    # Frames only: the exception's own message could carry the typed number.
    log_event(
        logging.ERROR,
        "Unexpected failure",
        status_code=ErrorCode.INTERNAL_ERROR.status,
        errorCode=ErrorCode.INTERNAL_ERROR.value,
        exceptionType=type(error).__name__,
        stackTrace="".join(traceback.format_tb(error.__traceback__)),
    )
