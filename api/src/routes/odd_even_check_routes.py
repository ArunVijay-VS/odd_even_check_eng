import json
import logging
from typing import Any

from fastapi import APIRouter, Request
from pydantic import ValidationError

from src.exceptions.entry_refused_exception import EntryRefusedError
from src.exceptions.errorcodes.errorcodes import ErrorCode
from src.models.odd_even_check_models import (
    NUMBER_TO_CHECK_FIELD,
    OddEvenCheckRequest,
    OddEvenCheckResponse,
)
from src.services.odd_even_classifier import classify
from src.utility.logger import log_event

ODD_EVEN_CHECKS_PATH = "/api/odd-even-checks"

router = APIRouter()


@router.post(ODD_EVEN_CHECKS_PATH, response_model=OddEvenCheckResponse)
async def check_odd_or_even(request: Request) -> OddEvenCheckResponse:
    # The body is read by hand so the framework's automatic 422 never replaces OEN-4000/4001.
    number_to_check = _read_number_to_check(await request.body())
    result = classify(number_to_check)
    log_event(logging.INFO, "Check completed", status_code=200, oddOrEven=result.oddOrEven.value)
    return result


def _read_number_to_check(body: bytes) -> str:
    payload = _parse_json(body)
    if not isinstance(payload, dict):
        raise EntryRefusedError(ErrorCode.REQUEST_NOT_VALID)
    if NUMBER_TO_CHECK_FIELD not in payload:
        raise EntryRefusedError(ErrorCode.NOTHING_TYPED)
    try:
        return OddEvenCheckRequest.model_validate(payload).numberToCheck
    except ValidationError as error:
        raise EntryRefusedError(ErrorCode.REQUEST_NOT_VALID) from error


def _parse_json(body: bytes) -> Any:
    try:
        return json.loads(body)
    except (ValueError, RecursionError) as error:
        raise EntryRefusedError(ErrorCode.REQUEST_NOT_VALID) from error
