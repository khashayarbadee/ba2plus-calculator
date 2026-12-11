"""Tests for the amortization worksheet."""

import pytest

from baiiplus.engine.amortization import Amortization


class TestFirstPayment:
    """250000 loan, 6%, 360 payments."""

    def test_plan_gate(self) -> None:
        # PMT ≈ -1498.88 (outflow); for P1=P2=1: INT ≈ -1250.00,
        # PRN ≈ -248.88, BAL ≈ 249751.12 (BA II Plus reports PRN/INT
        # with the sign of PMT).
        am = Amortization(
            n=360,
            iy=6,
            pv=250000,
            pmt=-1498.88,
            fv=0,
            p_yr=12,
            c_yr=12,
            p1=1,
            p2=1,
            dec=2,
        )
        bal, prn, int_ = am.compute()
        assert int_ == pytest.approx(-1250.00, abs=0.01)
        assert prn == pytest.approx(-248.88, abs=0.02)
        assert bal == pytest.approx(249751.12, abs=0.05)


class TestGuidebookSchedule:
    """120,000 loan, 6.125%, 30 years = PMT 729.13."""

    def test_amort_years(self) -> None:
        am = Amortization(
            n=360,
            iy=6.125,
            pv=120000,
            pmt=-729.13,
            fv=0,
            p_yr=12,
            c_yr=12,
            p1=1,
            p2=9,
            dec=2,
        )
        bal, prn, int_ = am.compute()
        # Guidebook: BAL 118,928.63, PRN -1,071.37, INT -5,490.80
        assert bal == pytest.approx(118928.63, abs=1.0)
        assert prn == pytest.approx(-1071.37, abs=1.0)
        assert int_ == pytest.approx(-5490.80, abs=1.0)


class TestBalloon:
    """82,000 loan, 7%, 30 years → PMT -545.55; P1=1,P2=60."""

    def test_balloon_payment(self) -> None:
        am = Amortization(
            n=360,
            iy=7,
            pv=82000,
            pmt=-545.55,
            fv=0,
            p_yr=12,
            c_yr=12,
            p1=1,
            p2=60,
            dec=2,
        )
        bal, prn, int_ = am.compute()
        # Guidebook: BAL 77,187.72, INT -27,920.72
        assert bal == pytest.approx(77187.72, abs=1.0)
        assert int_ == pytest.approx(-27920.72, abs=1.0)


class TestRange:
    """Range computation with rounding."""

    def test_advance(self) -> None:
        am = Amortization(p1=1, p2=12)
        am.advance()
        assert am.p1 == 13
        assert am.p2 == 24

    def test_p2_less_than_p1_errors(self) -> None:
        am = Amortization(p1=5, p2=2)
        with pytest.raises(Exception):
            am.compute()