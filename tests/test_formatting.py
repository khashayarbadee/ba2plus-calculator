"""Tests for the number formatting module."""

import pytest

from baiiplus.engine.formatting import (
    CalcError,
    engineer_round,
    format_value,
)


class TestEngineerRound:
    """Half-up rounding behavior."""

    def test_half_up_positive(self) -> None:
        assert engineer_round(1.23456789, 2) == 1.23

    def test_half_up_exact_half(self) -> None:
        assert engineer_round(2.675, 2) == 2.68

    def test_half_up_negative(self) -> None:
        assert engineer_round(-1.235, 2) == -1.24

    def test_zero_decimals(self) -> None:
        assert engineer_round(1234.5, 0) == 1235.0

    def test_negative_zero_normalized(self) -> None:
        assert engineer_round(-0.0, 2) == 0.0


class TestFormatValue:
    """Display formatting."""

    def test_two_decimals(self) -> None:
        assert format_value(1.23456789, dec=2) == "1.23"

    def test_comma_separator(self) -> None:
        assert format_value(1498.8764, dec=2, comma=True) == "1,498.88"

    def test_comma_off(self) -> None:
        assert format_value(1498.8764, dec=2, comma=False) == "1498.88"

    def test_negative_zero(self) -> None:
        assert format_value(-0.0) == "0.00"

    def test_zero(self) -> None:
        assert format_value(0.0) == "0.00"

    def test_large_number_scientific(self) -> None:
        text = format_value(123456789012.0, dec=0)
        assert "E" in text

    def test_very_small_scientific(self) -> None:
        text = format_value(1e-10, dec=2)
        assert "E" in text

    def test_negative_value(self) -> None:
        assert format_value(-425.84, dec=2) == "-425.84"

    def test_float_mode(self) -> None:
        assert format_value(1.234567890123, dec=2, float_mode=True) == "1.23456789"

    def test_no_comma_in_scientific(self) -> None:
        text = format_value(123456789012.0, dec=0)
        assert "," not in text

    def test_overflow_raises(self) -> None:
        with pytest.raises(CalcError):
            format_value(1e101, dec=2)

    def test_three_decimals(self) -> None:
        assert format_value(0.8333, dec=3) == "0.833"

    def test_negative_zero_after_rounding(self) -> None:
        assert format_value(-0.0001, dec=2) == "0.00"
