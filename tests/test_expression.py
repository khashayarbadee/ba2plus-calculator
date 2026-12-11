"""Tests for the expression parser/evaluator."""

import pytest

from baiiplus.engine.expression import evaluate


class TestAOSPrecedence:
    """AOS mode: standard algebraic hierarchy."""

    def test_parens_first(self) -> None:
        assert evaluate("(2+3)*4") == 20.0

    def test_mul_before_add(self) -> None:
        assert evaluate("2+3*4") == 14.0

    def test_unary_minus(self) -> None:
        assert evaluate("-3*4") == -12.0

    def test_factorial(self) -> None:
        assert evaluate("4!") == 24.0

    def test_percent_of(self) -> None:
        assert evaluate("50+10%") == 55.0

    def test_division(self) -> None:
        assert abs(evaluate("1/3") - 1 / 3) < 1e-12

    def test_nested_parens(self) -> None:
        assert evaluate("(2+(3*4))-1") == 13.0

    def test_power(self) -> None:
        assert evaluate("2^10") == 1024.0

    def test_sub_instead_of_negative(self) -> None:
        assert evaluate("6-4") == 2.0

    def test_multiply(self) -> None:
        assert evaluate("6*4") == 24.0


class TestChainMode:
    """Chn (chain) mode evaluates left to right."""

    def test_chain_mul_before_add_ignored(self) -> None:
        assert evaluate("2+3*4", chain=True) == 20.0

    def test_chain_sub(self) -> None:
        assert evaluate("6-4", chain=True) == 2.0

    def test_chain_div(self) -> None:
        assert evaluate("6/4", chain=True) == 1.5

    def test_chain_parens(self) -> None:
        assert evaluate("(2+3)*4", chain=True) == 20.0


class TestPercent:
    """Percent operator."""

    def test_percent_addon(self) -> None:
        assert abs(evaluate("498+7%") - 532.86) < 1e-6

    def test_percent_discount(self) -> None:
        # Real calculator: 69.99 - 10% = 69.99 - 6.999 ≈ 62.991 → displays 62.99
        assert abs(evaluate("69.99-10%") - 62.99) < 1e-2

    def test_standalone_percent(self) -> None:
        assert abs(evaluate("50%") - 0.5) < 1e-12


class TestErrors:
    """Error conditions."""

    def test_unbalanced_paren(self) -> None:
        with pytest.raises(Exception):
            evaluate("(2+3")

    def test_extra_paren(self) -> None:
        with pytest.raises(Exception):
            evaluate("2+3)")

    def test_division_by_zero(self) -> None:
        with pytest.raises(Exception):
            evaluate("1/0")

    def test_bad_character(self) -> None:
        with pytest.raises(Exception):
            evaluate("2+a")