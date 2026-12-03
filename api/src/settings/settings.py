import os
from dataclasses import dataclass

DEFAULT_SERVICE_NAME = "odd-even-check-service"
ENVIRONMENTS = frozenset({"dev", "qa", "uat", "prod"})


@dataclass(frozen=True)
class Settings:
    service_name: str
    environment: str
    log_level: str


def load_settings() -> Settings:
    environment = os.environ.get("ENVIRONMENT", "dev")
    if environment not in ENVIRONMENTS:
        raise ValueError(f"ENVIRONMENT must be one of {sorted(ENVIRONMENTS)}")
    return Settings(
        service_name=os.environ.get("SERVICE_NAME", DEFAULT_SERVICE_NAME),
        environment=environment,
        log_level=os.environ.get("LOG_LEVEL", "INFO").upper(),
    )
