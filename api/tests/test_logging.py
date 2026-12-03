import io
import json
import logging
from collections.abc import Iterator
from typing import Any

import pytest
from fastapi.testclient import TestClient

from src.main import create_app
from src.middleware import request_logging
from src.routes import odd_even_check_routes
from src.settings.settings import Settings
from src.utility.logger import LOGGER_NAME, JsonFormatter

PATH = "/api/odd-even-checks"
CORRELATION_ID = "trace-log"
SETTINGS = Settings(service_name="odd-even-check-test", environment="qa", log_level="INFO")
MANDATORY_FIELDS = {
    "timestamp",
    "level",
    "correlationId",
    "service",
    "environment",
    "endpoint",
    "statusCode",
    "durationMs",
    "message",
}


class _FakeClock:
    def __init__(self) -> None:
        self._ticks = iter([1.0, 1.005])

    def __call__(self) -> float:
        return next(self._ticks)


@pytest.fixture
def log_output(monkeypatch: pytest.MonkeyPatch) -> Iterator[io.StringIO]:
    monkeypatch.setattr(request_logging, "perf_counter", _FakeClock())
    output = io.StringIO()
    handler = logging.StreamHandler(output)
    handler.setFormatter(JsonFormatter(SETTINGS))
    logger = logging.getLogger(LOGGER_NAME)
    logger.addHandler(handler)
    yield output
    logger.removeHandler(handler)


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app(SETTINGS))


def _check(client: TestClient, number_to_check: str) -> None:
    client.post(
        PATH, json={"numberToCheck": number_to_check}, headers={"X-Correlation-ID": CORRELATION_ID}
    )


def _entries(output: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(line) for line in output.getvalue().splitlines()]


def _entry(entries: list[dict[str, Any]], message: str) -> dict[str, Any]:
    matches = [entry for entry in entries if entry["message"] == message]
    assert len(matches) == 1, f"expected one '{message}' entry, got {entries}"
    return matches[0]


def _raise_with_typed_text(number_to_check: str) -> None:
    raise ValueError(number_to_check)


class TestB04LogPoints:
    def test_every_entry_has_the_mandatory_fields(
        self, client: TestClient, log_output: io.StringIO
    ) -> None:
        _check(client, "8")
        entries = _entries(log_output)
        assert entries
        for entry in entries:
            assert entry.keys() >= MANDATORY_FIELDS
            assert entry["correlationId"] == CORRELATION_ID
            assert entry["service"] == "odd-even-check-test"
            assert entry["environment"] == "qa"
            assert entry["endpoint"] == "POST /api/odd-even-checks"
            assert entry["timestamp"].endswith("Z")

    def test_request_in_is_info(self, client: TestClient, log_output: io.StringIO) -> None:
        _check(client, "8")
        entry = _entry(_entries(log_output), "Request in")
        assert entry["level"] == "INFO"
        assert entry["method"] == "POST"
        assert entry["path"] == PATH

    def test_check_completed_is_info_with_odd_or_even(
        self, client: TestClient, log_output: io.StringIO
    ) -> None:
        _check(client, "8")
        entry = _entry(_entries(log_output), "Check completed")
        assert entry["level"] == "INFO"
        assert entry["oddOrEven"] == "EVEN"

    def test_response_out_is_info_with_status_and_latency(
        self, client: TestClient, log_output: io.StringIO
    ) -> None:
        _check(client, "8")
        entry = _entry(_entries(log_output), "Response out")
        assert entry["level"] == "INFO"
        assert entry["statusCode"] == 200
        assert entry["durationMs"] == 5.0

    @pytest.mark.parametrize(
        ("number_to_check", "code"),
        [
            ("", "OEN-4001"),
            ("12abc", "OEN-4002"),
            ("4.0", "OEN-4003"),
            ("-1000000000", "OEN-4004"),
        ],
    )
    def test_refusal_is_warn_with_its_code(
        self, client: TestClient, log_output: io.StringIO, number_to_check: str, code: str
    ) -> None:
        _check(client, number_to_check)
        entry = _entry(_entries(log_output), "Entry refused")
        assert entry["level"] == "WARN"
        assert entry["errorCode"] == code
        assert entry["statusCode"] == 400

    def test_request_not_valid_is_warn(self, client: TestClient, log_output: io.StringIO) -> None:
        client.post(PATH, content=b"{", headers={"Content-Type": "application/json"})
        entry = _entry(_entries(log_output), "Entry refused")
        assert entry["level"] == "WARN"
        assert entry["errorCode"] == "OEN-4000"

    def test_unexpected_failure_is_error_with_type_and_stack_trace(
        self, client: TestClient, log_output: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(odd_even_check_routes, "classify", _raise_with_typed_text)
        _check(client, "7")
        entries = _entries(log_output)
        entry = _entry(entries, "Unexpected failure")
        assert entry["level"] == "ERROR"
        assert entry["errorCode"] == "OEN-5000"
        assert entry["exceptionType"] == "ValueError"
        assert "_raise_with_typed_text" in entry["stackTrace"]
        assert _entry(entries, "Response out")["statusCode"] == 500


class TestB04NothingForbiddenIsLogged:
    @pytest.mark.parametrize("number_to_check", ["13579", "abc"])
    def test_typed_number_is_never_logged(
        self, client: TestClient, log_output: io.StringIO, number_to_check: str
    ) -> None:
        _check(client, number_to_check)
        assert log_output.getvalue()
        assert number_to_check not in log_output.getvalue()

    def test_typed_number_in_an_exception_is_never_logged(
        self, client: TestClient, log_output: io.StringIO, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(odd_even_check_routes, "classify", _raise_with_typed_text)
        _check(client, "13579")
        assert "Unexpected failure" in log_output.getvalue()
        assert "13579" not in log_output.getvalue()
