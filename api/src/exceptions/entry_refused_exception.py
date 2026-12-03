from src.exceptions.errorcodes.errorcodes import ErrorCode


class EntryRefusedError(Exception):
    """The request or the typed number is refused (OEN-4000 to OEN-4004)."""

    def __init__(self, error_code: ErrorCode) -> None:
        super().__init__(error_code.value)
        self.error_code = error_code
