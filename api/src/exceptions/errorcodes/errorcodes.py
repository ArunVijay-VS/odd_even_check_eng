from enum import StrEnum


class ErrorCode(StrEnum):
    """Error codes from api-design.md section 5."""

    REQUEST_NOT_VALID = "OEN-4000"
    NOTHING_TYPED = "OEN-4001"
    NOT_A_VALID_NUMBER = "OEN-4002"
    NOT_A_WHOLE_NUMBER = "OEN-4003"
    OUT_OF_RANGE = "OEN-4004"
    INTERNAL_ERROR = "OEN-5000"

    @property
    def status(self) -> int:
        return _STATUSES[self]

    @property
    def message(self) -> str:
        return _MESSAGES[self]


_STATUSES: dict[ErrorCode, int] = {
    ErrorCode.REQUEST_NOT_VALID: 400,
    ErrorCode.NOTHING_TYPED: 400,
    ErrorCode.NOT_A_VALID_NUMBER: 400,
    ErrorCode.NOT_A_WHOLE_NUMBER: 400,
    ErrorCode.OUT_OF_RANGE: 400,
    ErrorCode.INTERNAL_ERROR: 500,
}

_MESSAGES: dict[ErrorCode, str] = {
    ErrorCode.REQUEST_NOT_VALID: "The request is not valid",
    ErrorCode.NOTHING_TYPED: "Please enter a number",
    ErrorCode.NOT_A_VALID_NUMBER: "Please enter a valid number",
    ErrorCode.NOT_A_WHOLE_NUMBER: "Please enter a whole number",
    ErrorCode.OUT_OF_RANGE: "Please enter a number between -999999999 and 999999999",
    ErrorCode.INTERNAL_ERROR: "Internal server error",
}
