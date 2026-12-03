from fastapi import FastAPI

from src.exceptions.entry_refused_exception import EntryRefusedError
from src.exceptions.exception_handlers import UnexpectedErrorMiddleware, handle_entry_refused
from src.middleware.correlation_id import CorrelationIdMiddleware
from src.middleware.request_logging import RequestLoggingMiddleware
from src.routes.odd_even_check_routes import router
from src.settings.settings import Settings, load_settings
from src.utility.logger import configure_logging


def create_app(settings: Settings | None = None) -> FastAPI:
    configure_logging(settings or load_settings())
    # Generated docs are switched off: the contract is specs/contracts/openapi.yaml.
    app = FastAPI(
        title="Odd or Even Number Check API",
        version="1.0.0",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.include_router(router)
    app.add_exception_handler(EntryRefusedError, handle_entry_refused)
    # Starlette runs the last-added middleware outermost.
    app.add_middleware(UnexpectedErrorMiddleware)
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(CorrelationIdMiddleware)
    return app


app = create_app()
