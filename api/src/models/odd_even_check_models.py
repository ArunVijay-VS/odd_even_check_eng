from datetime import datetime
from enum import StrEnum
from typing import Final, Literal

from pydantic import BaseModel, ConfigDict, Field

from src.exceptions.errorcodes.errorcodes import ErrorCode

MIN_CHECKED_NUMBER = -999_999_999
MAX_CHECKED_NUMBER = 999_999_999
NUMBER_TO_CHECK_FIELD: Final = "numberToCheck"


class OddOrEven(StrEnum):
    EVEN = "EVEN"
    ODD = "ODD"


class OddEvenCheckRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    numberToCheck: str  # noqa: N815 - contract field name


class OddEvenCheckResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    checkedNumber: int = Field(ge=MIN_CHECKED_NUMBER, le=MAX_CHECKED_NUMBER)  # noqa: N815
    oddOrEven: OddOrEven  # noqa: N815


class ErrorDetail(BaseModel):
    model_config = ConfigDict(extra="forbid")

    errorCode: ErrorCode  # noqa: N815
    message: str
    fieldName: Literal["numberToCheck"] | None = None  # noqa: N815
    correlationId: str  # noqa: N815
    timestamp: datetime


class ErrorResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    error: ErrorDetail
