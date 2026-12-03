import logging
from time import perf_counter

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from src.utility.logger import bind_endpoint, log_event, reset_endpoint


class RequestLoggingMiddleware:
    """Logs request in and response out. Bodies are never logged."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        method, path = scope["method"], scope["path"]
        token = bind_endpoint(f"{method} {path}")
        started_at = perf_counter()
        status_code: int | None = None
        log_event(logging.INFO, "Request in", method=method, path=path)

        async def send_capturing_status(message: Message) -> None:
            nonlocal status_code
            if message["type"] == "http.response.start":
                status_code = message["status"]
            await send(message)

        try:
            await self.app(scope, receive, send_capturing_status)
        finally:
            duration_ms = round((perf_counter() - started_at) * 1000, 3)
            log_event(
                logging.INFO, "Response out", status_code=status_code, duration_ms=duration_ms
            )
            reset_endpoint(token)
