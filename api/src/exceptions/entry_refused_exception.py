from src.exceptions.errorcodes.errorcodes import ErrorCode


class EntryRefusedError(Exception):
    """The typed number is refused by a check rule (OEN-4001 to OEN-4004)."""

    def __init__(self, error_code: ErrorCode) -> None:
        super().__init__(error_code.value)
        self.error_code = error_code
