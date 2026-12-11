"""Tests for the scientific functions."""

import math

import pytest

from baiiplus.engine.scientific import (
    acos,
    asin,
    atan,
    cos,
    exp,
    factorial,
    ln,
    log10,
    ncr,
    npr,
    power,
    reciprocal,
    sin,
    sqrt,
    square,
    tan,
    tenx,
)


class TestTrig:
    def test_sin_deg(self) -> None:
        assert sin(90, deg=True) == pytest.approx(1.0, abs=1e-9)

    def test_cos_deg(self) -> None:
        assert cos(120, deg=True) == pytest.approx(-0.5, abs=1e-9)

    def test_tan_deg(self) -> None:
        assert tan(76, deg=True) == pytest.approx(4.0108, abs=1e-3)

    def test_sin_rad(self) -> None:
        assert sin(math.pi / 2, deg=False) == pytest.approx(1.0, abs=1e-9)

    def test_asin(self) -> None:
        assert asin(0.2, deg=True) == pytest.approx(11.54, abs=0.01)

    def test_acos(self) -> None:
        assert acos(-0.5, deg=True) == pytest.approx(120.0, abs=1e-6)

    def test_atan(self) -> None:
        assert atan(4, deg=True) == pytest.approx(75.96, abs=0.01)

    def test_asin_domain(self) -> None:
        with pytest.raises(Exception):
            asin(2.0)


class TestLogs:
    def test_ln_e(self) -> None:
        assert ln(math.e) == pytest.approx(1.0, abs=1e-9)

    def test_ln_negative(self) -> None:
        with pytest.raises(Exception):
            ln(-1)

    def test_exp(self) -> None:
        assert exp(0.69315) == pytest.approx(2.0, abs=1e-3)

    def test_log10(self) -> None:
        assert log10(100) == pytest.approx(2.0, abs=1e-9)

    def test_tenx(self) -> None:
        assert tenx(2) == pytest.approx(100.0, abs=1e-9)

    def test_tenx_roundtrip(self) -> None:
        assert tenx(log10(2)) == pytest.approx(2.0, abs=1e-9)


class TestPowers:
    def test_power(self) -> None:
        assert power(2, 10) == pytest.approx(1024.0, abs=1e-9)

    def test_square(self) -> None:
        assert square(6.3) == pytest.approx(39.69, abs=1e-9)

    def test_sqrt(self) -> None:
        assert sqrt(9) == pytest.approx(3.0, abs=1e-9)

    def test_sqrt_negative(self) -> None:
        with pytest.raises(Exception):
            sqrt(-1)

    def test_reciprocal(self) -> None:
        assert reciprocal(3.2) == pytest.approx(0.3125, abs=1e-9)

    def test_reciprocal_zero(self) -> None:
        with pytest.raises(Exception):
            reciprocal(0)


class TestFactorial:
    def test_factorial(self) -> None:
        assert factorial(5) == pytest.approx(120.0, abs=1e-9)

    def test_factorial_domain(self) -> None:
        with pytest.raises(Exception):
            factorial(-1)
        with pytest.raises(Exception):
            factorial(70)
        with pytest.raises(Exception):
            factorial(2.5)


class TestCombinatorics:
    def test_ncr(self) -> None:
        assert ncr(52, 5) == pytest.approx(2598960.0, abs=1e-6)

    def test_npr(self) -> None:
        assert npr(8, 3) == pytest.approx(336.0, abs=1e-6)