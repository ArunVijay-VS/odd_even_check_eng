import pytest

from src.exceptions.entry_refused_exception import EntryRefusedError
from src.exceptions.errorcodes.errorcodes import ErrorCode
from src.models.odd_even_check_models import OddOrEven
from src.services.odd_even_classifier import classify


class TestB02Classified:
    @pytest.mark.parametrize(
        ("number_to_check", "checked_number", "odd_or_even"),
        [
            ("8", 8, OddOrEven.EVEN),
            ("7", 7, OddOrEven.ODD),
            ("0", 0, OddOrEven.EVEN),
            ("-4", -4, OddOrEven.EVEN),
            ("-3", -3, OddOrEven.ODD),
            ("999999999", 999999999, OddOrEven.ODD),
            ("-999999999", -999999999, OddOrEven.ODD),
            (" 7 ", 7, OddOrEven.ODD),
            ("+8", 8, OddOrEven.EVEN),
            ("1,000", 1000, OddOrEven.EVEN),
            ("-0", 0, OddOrEven.EVEN),
            ("007", 7, OddOrEven.ODD),
        ],
    )
    def test_classifies(
        self, number_to_check: str, checked_number: int, odd_or_even: OddOrEven
    ) -> None:
        result = classify(number_to_check)
        assert result.checkedNumber == checked_number
        assert result.oddOrEven is odd_or_even


class TestB02Refused:
    @pytest.mark.parametrize(
        ("number_to_check", "code"),
        [
            ("", ErrorCode.NOTHING_TYPED),
            ("abc", ErrorCode.NOT_A_VALID_NUMBER),
            ("12abc", ErrorCode.NOT_A_VALID_NUMBER),
            ("#$", ErrorCode.NOT_A_VALID_NUMBER),
            ("4.5", ErrorCode.NOT_A_WHOLE_NUMBER),
            ("4.0", ErrorCode.NOT_A_WHOLE_NUMBER),
            ("1000000000", ErrorCode.OUT_OF_RANGE),
            ("-1000000000", ErrorCode.OUT_OF_RANGE),
            ("   ", ErrorCode.NOTHING_TYPED),
            ("-", ErrorCode.NOT_A_VALID_NUMBER),
            ("1,000,000,000", ErrorCode.OUT_OF_RANGE),
        ],
    )
    def test_refuses_with_its_code(self, number_to_check: str, code: ErrorCode) -> None:
        with pytest.raises(EntryRefusedError) as refused:
            classify(number_to_check)
        assert refused.value.error_code is code

    def test_very_long_number_is_out_of_range_not_a_failure(self) -> None:
        with pytest.raises(EntryRefusedError) as refused:
            classify("9" * 5000)
        assert refused.value.error_code is ErrorCode.OUT_OF_RANGE
