"""Tests for the depreciation worksheet."""

import pytest

from baiiplus.engine.depreciation import Depreciation


class TestStraightLine:
    """Plan gate: CST=10000, SAL=1000, LIF=5."""

    def test_sl_year1(self) -> None:
        d = Depreciation(method="SL", lif=5, cst=10000, sal=1000, yr=1)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(1800.0, abs=0.01)
        assert rbv == pytest.approx(8200.0, abs=0.01)

    def test_sl_year2(self) -> None:
        d = Depreciation(method="SL", lif=5, cst=10000, sal=1000, yr=2)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(1800.0, abs=0.01)
        assert rbv == pytest.approx(6400.0, abs=0.01)


class TestSYD:
    """SYD: CST=10000, SAL=1000, LIF=5."""

    def test_syd_year1(self) -> None:
        d = Depreciation(method="SYD", lif=5, cst=10000, sal=1000, yr=1)
        dep, rbv, _ = d.compute()
        assert dep == pytest.approx(3000.0, abs=0.01)
        assert rbv == pytest.approx(7000.0, abs=0.01)

    def test_syd_last_year(self) -> None:
        d = Depreciation(method="SYD", lif=5, cst=10000, sal=1000, yr=5)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(600.0, abs=0.01)
        assert rbv == pytest.approx(1000.0, abs=0.01)  # = salvage
        assert rdv == pytest.approx(0.0, abs=0.01)


class TestDB:
    """DB: CST=10000, SAL=1000, LIF=5, rate 200%."""

    def test_db_year1(self) -> None:
        d = Depreciation(method="DB", db=200, lif=5, cst=10000, sal=1000, yr=1)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(4000.0, abs=0.01)
        assert rbv == pytest.approx(6000.0, abs=0.01)


class TestGuidebookSLBuilding:
    """Guidebook: CST=1,000,000, LIF=31.5, M01=3.5, SAL=0."""

    def test_first_year(self) -> None:
        d = Depreciation(method="SL", lif=31.5, m01=3.5, cst=1_000_000, sal=0, yr=1)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(25132.28, abs=0.01)
        assert rbv == pytest.approx(974867.72, abs=0.01)
        assert rdv == pytest.approx(974867.72, abs=0.01)

    def test_second_year(self) -> None:
        d = Depreciation(method="SL", lif=31.5, m01=3.5, cst=1_000_000, sal=0, yr=2)
        dep, rbv, rdv = d.compute()
        assert dep == pytest.approx(31746.03, abs=0.01)
        assert rbv == pytest.approx(943121.69, abs=0.01)


class TestValidation:
    def test_sal_gt_cst(self) -> None:
        d = Depreciation(method="SL", lif=5, cst=100, sal=200, yr=1)
        with pytest.raises(Exception):
            d.compute()