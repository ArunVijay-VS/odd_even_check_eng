from datetime import UTC, datetime
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from jsonschema import Draft202012Validator, FormatChecker

from src.exceptions import exception_handlers
from src.main import create_app
from src.routes import odd_even_check_routes

PATH = "/api/odd-even-checks"
CORRELATION_HEADER = "X-Correlation-ID"
FIXED_NOW = datetime(2026, 12, 3, 10, 15, 30, tzinfo=UTC)
NOT_JSON = b"not json"


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setattr(exception_handlers, "utc_now", lambda: FIXED_NOW)
    return TestClient(create_app())


def _post_json(
    client: TestClient, body: Any, headers: dict[str, str] | None = None
) -> httpx.Response:
    response: httpx.Response = client.post(PATH, json=body, headers=headers)
    return response


def _post_raw(client: TestClient, content: bytes) -> httpx.Response:
    response: httpx.Response = client.post(
        PATH, content=content, headers={"Content-Type": "application/json"}
    )
    return response


def _error(response: httpx.Response) -> dict[str, Any]:
    error: dict[str, Any] = response.json()["error"]
    return error


def _raise_unexpected(_: str) -> None:
    raise RuntimeError("checker failed")


class TestB03CheckOperation:
    def test_whole_number_is_checked(self, client: TestClient) -> None:
        response = _post_json(client, {"numberToCheck": "1,000"})
        assert response.status_code == 200
        assert response.json() == {"checkedNumber": 1000, "oddOrEven": "EVEN"}

    def test_decimal_is_refused_with_the_error_body(self, client: TestClient) -> None:
        response = _post_json(client, {"numberToCheck": "4.5"}, {CORRELATION_HEADER: "abc-123"})
        assert response.status_code == 400
        assert response.json() == {
            "error": {
                "errorCode": "OEN-4003",
                "message": "Please enter a whole number",
                "fieldName": "numberToCheck",
                "correlationId": "abc-123",
                "timestamp": "2026-12-03T10:15:30Z",
            }
        }

    def test_body_not_json_is_not_valid(self, client: TestClient) -> None:
        response = _post_raw(client, NOT_JSON)
        assert response.status_code == 400
        assert _error(response)["errorCode"] == "OEN-4000"
        assert _error(response)["message"] == "The request is not valid"
        assert "fieldName" not in _error(response)

    @pytest.mark.parametrize("value", [7, None])
    def test_number_to_check_not_text_is_not_valid(self, client: TestClient, value: Any) -> None:
        response = _post_json(client, {"numberToCheck": value})
        assert response.status_code == 400
        assert _error(response)["errorCode"] == "OEN-4000"
        assert "fieldName" not in _error(response)

    def test_number_to_check_missing_is_nothing_typed(self, client: TestClient) -> None:
        response = _post_json(client, {})
        assert response.status_code == 400
        assert _error(response)["errorCode"] == "OEN-4001"
        assert _error(response)["message"] == "Please enter a number"
        assert _error(response)["fieldName"] == "numberToCheck"

    def test_unexpected_failure_is_internal_error(
        self, client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setattr(odd_even_check_routes, "classify", _raise_unexpected)
        response = _post_json(client, {"numberToCheck": "7"})
        assert response.status_code == 500
        assert _error(response)["errorCode"] == "OEN-5000"
        assert _error(response)["message"] == "Internal server error"
        assert "fieldName" not in _error(response)
        assert response.headers[CORRELATION_HEADER] == _error(response)["correlationId"]

    def test_sent_correlation_id_is_returned(self, client: TestClient) -> None:
        response = _post_json(client, {"numberToCheck": "abc"}, {CORRELATION_HEADER: "trace-1"})
        assert response.headers[CORRELATION_HEADER] == "trace-1"
        assert _error(response)["correlationId"] == "trace-1"

    def test_absent_correlation_id_is_generated(self, client: TestClient) -> None:
        response = _post_json(client, {"numberToCheck": "abc"})
        generated = response.headers[CORRELATION_HEADER]
        assert generated
        assert _error(response)["correlationId"] == generated

    def test_correlation_id_is_returned_on_success(self, client: TestClient) -> None:
        response = _post_json(client, {"numberToCheck": "8"}, {CORRELATION_HEADER: "trace-2"})
        assert response.headers[CORRELATION_HEADER] == "trace-2"

    def test_same_number_twice_gives_the_same_response(self, client: TestClient) -> None:
        first = _post_json(client, {"numberToCheck": "7"})
        second = _post_json(client, {"numberToCheck": "7"})
        assert first.status_code == second.status_code == 200
        assert first.json() == second.json() == {"checkedNumber": 7, "oddOrEven": "ODD"}

    @pytest.mark.parametrize("body", [{"numberToCheck": "7", "extra": 1}, [], "7"])
    def test_extra_field_or_non_object_body_is_not_valid(
        self, client: TestClient, body: Any
    ) -> None:
        response = _post_json(client, body)
        assert response.status_code == 400
        assert _error(response)["errorCode"] == "OEN-4000"
        assert "fieldName" not in _error(response)


class TestB03OpenApiVerification:
    """Every response this unit returns matches its status, schema and header in openapi.yaml."""

    @pytest.mark.parametrize(
        ("number_to_check", "status", "code"),
        [
            ("7", 200, None),
            ("1,000", 200, None),
            (None, 400, "OEN-4000"),
            ("", 400, "OEN-4001"),
            ("abc", 400, "OEN-4002"),
            ("4.5", 400, "OEN-4003"),
            ("1000000000", 400, "OEN-4004"),
        ],
    )
    def test_response_matches_contract(
        self,
        client: TestClient,
        openapi_spec: dict[str, Any],
        number_to_check: str | None,
        status: int,
        code: str | None,
    ) -> None:
        if number_to_check is None:
            response = _post_raw(client, NOT_JSON)
        else:
            response = _post_json(client, {"numberToCheck": number_to_check})
        _assert_matches_contract(response, openapi_spec, status, code)

    def test_internal_error_matches_contract(
        self,
        client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        openapi_spec: dict[str, Any],
    ) -> None:
        monkeypatch.setattr(odd_even_check_routes, "classify", _raise_unexpected)
        response = _post_json(client, {"numberToCheck": "7"})
        _assert_matches_contract(response, openapi_spec, 500, "OEN-5000")

    def test_operation_has_the_contract_method_and_path(
        self, client: TestClient, openapi_spec: dict[str, Any]
    ) -> None:
        contract_operations = {
            (method.upper(), path)
            for path, item in openapi_spec["paths"].items()
            for method in item
        }
        assert contract_operations == {("POST", PATH)}
        assert _post_json(client, {"numberToCheck": "7"}).status_code == 200
        for method in ("GET", "PUT", "PATCH", "DELETE"):
            assert client.request(method, PATH).status_code == 405


def _assert_matches_contract(
    response: httpx.Response, spec: dict[str, Any], status: int, code: str | None
) -> None:
    responses = spec["paths"][PATH]["post"]["responses"]
    assert str(status) in responses
    assert response.status_code == status
    contract = responses[str(status)]
    schema = contract["content"]["application/json"]["schema"]
    validator = Draft202012Validator(
        {**schema, "components": spec["components"]}, format_checker=FormatChecker()
    )
    validator.validate(response.json())
    assert CORRELATION_HEADER in contract["headers"]
    assert response.headers[CORRELATION_HEADER]
    assert response.headers["content-type"] == "application/json"
    if code is not None:
        assert _error(response)["errorCode"] == code
        datetime.fromisoformat(_error(response)["timestamp"])
