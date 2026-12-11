"""Tests for IConv, Date, Percent change, and Profit/Breakeven."""

import pytest

from baiiplus.engine.misc import (
    cost_from_margin,
    days_between,
    eff_from_nom,
    fixed_cost,
    margin,
    new_from_change,
    nom_from_eff,
    old_from_change,
    percent_change,
    price,
    profit,
    quantity,
    sell_from_margin,
    variable_cost,
)


class TestIConv:
    """Interest conversion."""

    def test_eff_from_nom(self) -> None:
        # NOM=6%, C/Y=4 → EFF ≈ 6.136%
        assert eff_from_nom(6, 4) == pytest.approx(6.136, abs=0.001)

    def test_guidebook(self) -> None:
        # NOM=15%, C/Y=4 → EFF 15.87%
        assert eff_from_nom(15, 4) == pytest.approx(15.87, abs=0.01)

    def test_nom_from_eff(self) -> None:
        eff = eff_from_nom(6, 4)
        assert nom_from_eff(eff, 4) == pytest.approx(6.0, abs=1e-6)

    def test_bad_cy(self) -> None:
        with pytest.raises(Exception):
            eff_from_nom(6, 0)


class TestDate:
    """Date worksheet."""

    def test_act_days(self) -> None:
        # Guidebook: 9.0403 → 11.0103 = 58 days (ACT)
        assert days_between(9.0403, 11.0103, "ACT") == 58

    def test_360_days(self) -> None:
        # 1.0124 → 3.0124 = 60 days (360)
        assert days_between(1.0124, 3.0124, "360") == 60


class TestPercentChange:
    """Percent change / compound interest."""

    def test_percent_change(self) -> None:
        # OLD=50, NEW=60 → %CH = 20
        assert percent_change(50, 60) == pytest.approx(20.0, abs=1e-9)

    def test_guidebook(self) -> None:
        # 658 → 700 = 6.38%
        assert percent_change(658, 700) == pytest.approx(6.38, abs=0.01)

    def test_new_from_change(self) -> None:
        # 500 at 8.45% for 5 years → 750
        assert new_from_change(500, 8.45, 5) == pytest.approx(750.0, abs=0.5)

    def test_old_from_change(self) -> None:
        assert old_from_change(750, 8.45, 5) == pytest.approx(500.0, abs=0.5)

    def test_negative_change(self) -> None:
        # NEW 7% below 658 → 611.94
        assert new_from_change(658, -7, 1) == pytest.approx(611.94, abs=0.01)


class TestProfitMargin:
    """Profit margin worksheet."""

    def test_margin(self) -> None:
        # SEL=125, CST=100 → MAR 20%
        assert margin(100, 125) == pytest.approx(20.0, abs=1e-9)

    def test_cost_from_margin(self) -> None:
        # Guidebook: SEL=125, MAR=20 → CST 100
        assert cost_from_margin(125, 20) == pytest.approx(100.0, abs=1e-9)

    def test_sell_from_margin(self) -> None:
        assert sell_from_margin(100, 20) == pytest.approx(125.0, abs=1e-9)


class TestBreakeven:
    """Breakeven worksheet."""

    def test_profit(self) -> None:
        # P=100, Q=50, FC=1000, VC=20 → PFT 3000
        assert profit(100, 50, 1000, 20) == pytest.approx(3000.0, abs=1e-9)

    def test_quantity(self) -> None:
        # Guidebook: P=20, VC=15, FC=3000, PFT=0 → Q 600
        assert quantity(20, 3000, 15, 0) == pytest.approx(600.0, abs=1e-9)

    def test_price(self) -> None:
        assert price(1000, 20, 50, 3000) == pytest.approx(100.0, abs=1e-9)

    def test_fixed_cost(self) -> None:
        assert fixed_cost(100, 50, 20, 3000) == pytest.approx(1000.0, abs=1e-9)

    def test_variable_cost(self) -> None:
        assert variable_cost(100, 50, 1000, 3000) == pytest.approx(20.0, abs=1e-9)