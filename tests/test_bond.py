"""Tests for the bond pricing module."""

import pytest

from baiiplus.engine.bond import Bond


class TestGuidebookExample:
    """Guidebook: semiannual bond, 30/360, settle 6/12/04, mature 12/31/05."""

    def test_price(self) -> None:
        b = Bond(
            sdt=6.1204,
            cpn=7,
            rdt=12.3105,
            rv=100,
            day_count="360",
            freq=2,
            yld=8,
        )
        pri, ai = b.price(8)
        # Guidebook: PRI 98.567, AI 3.157
        assert pri == pytest.approx(98.57, abs=0.01)
        assert ai == pytest.approx(3.15, abs=0.02)

    def test_yield_roundtrip(self) -> None:
        b = Bond(
            sdt=6.1204,
            cpn=7,
            rdt=12.3105,
            rv=100,
            day_count="360",
            freq=2,
            pri=98.563,
        )
        assert b.yield_from_price() == pytest.approx(8.0, abs=0.001)


class TestDayCounts:
    """Day count methods."""

    def test_act_days(self) -> None:
        b = Bond(day_count="ACT")
        assert b.days_between(9.0403, 11.0103) == 58  # guidebook Date example

    def test_360_days(self) -> None:
        b = Bond(day_count="360")
        assert b.days_between(1.0124, 3.0124) == 60

    def test_date_parse(self) -> None:
        d = Bond.date_from_float(6.1204)
        assert d.year == 2004
        assert d.month == 6
        assert d.day == 12

    def test_date_roundtrip(self) -> None:
        import datetime

        d = datetime.date(2004, 6, 12)
        f = Bond.date_to_float(d)
        assert Bond.date_from_float(f) == d


class TestErrors:
    def test_bad_date(self) -> None:
        with pytest.raises(Exception):
            Bond.date_from_float(13.0101)

    def test_redemption_before_settlement(self) -> None:
        b = Bond(sdt=12.3105, rdt=6.1204, cpn=5, rv=100, yld=5)
        with pytest.raises(Exception):
            b.price()

    def test_clear(self) -> None:
        b = Bond(sdt=6.1204, cpn=7, rdt=12.3105, rv=100, yld=5)
        b.clear()
        assert b.sdt == 12.3190
        assert b.cpn == 0.0
        assert b.freq == 2