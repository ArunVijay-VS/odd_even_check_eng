"""Check rules from api-design.md section 3, applied in order; the first match decides."""

import re

from src.exceptions.entry_refused_exception import EntryRefusedError
from src.exceptions.errorcodes.errorcodes import ErrorCode
from src.models.odd_even_check_models import (
    MAX_CHECKED_NUMBER,
    MIN_CHECKED_NUMBER,
    OddEvenCheckResponse,
    OddOrEven,
)

# Only ASCII digits: str.isdigit() also accepts characters such as "²" that int() can't read.
_NOT_KEPT = re.compile(r"[^0-9.\-]")
_DIGIT = re.compile(r"[0-9]")
_MAX_DIGITS = len(str(MAX_CHECKED_NUMBER))


def classify(number_to_check: str) -> OddEvenCheckResponse:
    if not number_to_check.strip(" "):
        raise EntryRefusedError(ErrorCode.NOTHING_TYPED)
    if any(character.isalpha() for character in number_to_check):
        raise EntryRefusedError(ErrorCode.NOT_A_VALID_NUMBER)

    cleaned = _clean_up(number_to_check)
    if not _DIGIT.search(cleaned):
        raise EntryRefusedError(ErrorCode.NOT_A_VALID_NUMBER)
    if "." in cleaned:
        raise EntryRefusedError(ErrorCode.NOT_A_WHOLE_NUMBER)

    checked_number = _read_whole_number(cleaned)
    odd_or_even = OddOrEven.EVEN if checked_number % 2 == 0 else OddOrEven.ODD
    return OddEvenCheckResponse(checkedNumber=checked_number, oddOrEven=odd_or_even)


def _clean_up(number_to_check: str) -> str:
    kept = _NOT_KEPT.sub("", number_to_check)
    return kept[:1] + kept[1:].replace("-", "")


def _read_whole_number(cleaned: str) -> int:
    is_negative = cleaned.startswith("-")
    digits = cleaned.lstrip("-").lstrip("0")
    # Checked on length first so a very long entry never reaches int()'s digit limit.
    if len(digits) > _MAX_DIGITS:
        raise EntryRefusedError(ErrorCode.OUT_OF_RANGE)

    magnitude = int(digits) if digits else 0
    number = -magnitude if is_negative else magnitude
    if not MIN_CHECKED_NUMBER <= number <= MAX_CHECKED_NUMBER:
        raise EntryRefusedError(ErrorCode.OUT_OF_RANGE)
    return number
