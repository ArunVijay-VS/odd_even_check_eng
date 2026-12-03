import json
from typing import Any

import pytest
from pydantic import BaseModel, ValidationError

from src.exceptions.errorcodes.errorcodes import ErrorCode
from src.models.odd_even_check_models import (
    ErrorResponse,
    OddEvenCheckRequest,
    OddEvenCheckResponse,
)

OPERATION = ("paths", "/api/odd-even-checks", "post")


def _operation(spec: dict[str, Any]) -> dict[str, Any]:
    node: dict[str, Any] = spec
    for key in OPERATION:
        node = node[key]
    return node


def _examples(content: dict[str, Any]) -> list[Any]:
    return [example["value"] for example in content["application/json"]["examples"].values()]


def _validate(model: type[BaseModel], value: Any) -> BaseModel:
    return model.model_validate_json(json.dumps(value))


class TestB01ContractExamples:
    def test_every_request_example_is_accepted(self, openapi_spec: dict[str, Any]) -> None:
        examples = _examples(_operation(openapi_spec)["requestBody"]["content"])
        examples.append(openapi_spec["components"]["schemas"]["OddEvenCheckRequest"]["example"])
        for example in examples:
            _validate(OddEvenCheckRequest, example)

    def test_every_response_example_is_accepted(self, openapi_spec: dict[str, Any]) -> None:
        examples = _examples(_operation(openapi_spec)["responses"]["200"]["content"])
        examples.append(openapi_spec["components"]["schemas"]["OddEvenCheckResponse"]["example"])
        for example in examples:
            _validate(OddEvenCheckResponse, example)

    def test_every_error_example_is_accepted(self, openapi_spec: dict[str, Any]) -> None:
        responses = _operation(openapi_spec)["responses"]
        examples = _examples(responses["400"]["content"]) + _examples(responses["500"]["content"])
        examples.append(openapi_spec["components"]["schemas"]["ErrorResponse"]["example"])
        examples.append({"error": openapi_spec["components"]["schemas"]["ErrorDetail"]["example"]})
        for example in examples:
            _validate(ErrorResponse, example)


class TestB01CheckedNumberRange:
    def test_upper_limit_is_accepted(self) -> None:
        _validate(OddEvenCheckResponse, {"checkedNumber": 999999999, "oddOrEven": "ODD"})

    def test_above_upper_limit_is_rejected(self) -> None:
        with pytest.raises(ValidationError):
            _validate(OddEvenCheckResponse, {"checkedNumber": 1000000000, "oddOrEven": "EVEN"})


class TestB01ErrorCodes:
    @pytest.mark.parametrize(
        ("code", "status", "message"),
        [
            ("OEN-4000", 400, "The request is not valid"),
            ("OEN-4001", 400, "Please enter a number"),
            ("OEN-4002", 400, "Please enter a valid number"),
            ("OEN-4003", 400, "Please enter a whole number"),
            ("OEN-4004", 400, "Please enter a number between -999999999 and 999999999"),
            ("OEN-5000", 500, "Internal server error"),
        ],
    )
    def test_code_has_its_status_and_message(self, code: str, status: int, message: str) -> None:
        error_code = ErrorCode(code)
        assert error_code.status == status
        assert error_code.message == message
