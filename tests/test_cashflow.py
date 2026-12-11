"""Tests for the cash flow / NPV / IRR module."""

import pytest

from baiiplus.engine.cashflow import CashFlow


class TestNPV:
    """Net present value."""

    def test_plan_gate(self) -> None:
        # CF0=-1000, C01..C04=400 → NPV@10% ≈ 267.95
        cf = CashFlow()
        cf.set_cf0(-1000)
        for _ in range(4):
            cf.add_cashflow(400)
        assert cf.npv(10.0) == pytest.approx(267.95, abs=0.01)

    def test_guidebook_machine(self) -> None:
        # Guidebook: after editing, flows are +7000, 3000, 4000, 5000x4 at 20%
        # → NPV 7266.44
        cf = CashFlow()
        cf.set_cf0(-7000)
        cf.add_cashflow(3000, 1)
        cf.add_cashflow(4000, 1)
        cf.add_cashflow(5000, 4)
        assert cf.npv(20.0) == pytest.approx(7266.44, abs=0.05)

    def test_zero_rate(self) -> None:
        cf = CashFlow()
        cf.set_cf0(-1000)
        cf.add_cashflow(400, 1)
        cf.add_cashflow(400, 1)
        cf.add_cashflow(400, 1)
        cf.add_cashflow(300, 1)
        assert cf.npv(0.0) == pytest.approx(500.0, abs=1e-6)


class TestIRR:
    """Internal rate of return."""

    def test_plan_gate(self) -> None:
        # CF0=-1000, C01..C04=400 → IRR ≈ 21.86%
        cf = CashFlow()
        cf.set_cf0(-1000)
        for _ in range(4):
            cf.add_cashflow(400)
        assert cf.irr() == pytest.approx(21.86, abs=0.05)

    def test_guidebook_machine(self) -> None:
        # Guidebook edited flows: -7000, 3000, 4000, 5000x4 → IRR 52.71
        cf = CashFlow()
        cf.set_cf0(-7000)
        cf.add_cashflow(3000, 1)
        cf.add_cashflow(4000, 1)
        cf.add_cashflow(5000, 4)
        assert cf.irr() == pytest.approx(52.71, abs=0.05)

    def test_no_sign_change(self) -> None:
        cf = CashFlow()
        cf.set_cf0(1000)
        cf.add_cashflow(100, 1)
        with pytest.raises(Exception):
            cf.irr()


class TestCashFlowOps:
    """Insert/delete/frequencies."""

    def test_expanded_flows(self) -> None:
        cf = CashFlow()
        cf.set_cf0(-100)
        cf.add_cashflow(50, 3)
        cf.add_cashflow(75, 2)
        assert cf.expanded_flows() == [-100.0, 50.0, 50.0, 50.0, 75.0, 75.0]

    def test_insert(self) -> None:
        cf = CashFlow()
        cf.set_cf0(0)
        cf.add_cashflow(100, 1)
        cf.insert_cashflow(0, 200, 1)
        assert cf.amounts == [200.0, 100.0]

    def test_delete(self) -> None:
        cf = CashFlow()
        cf.set_cf0(0)
        cf.add_cashflow(100, 1)
        cf.add_cashflow(200, 1)
        cf.delete_cashflow(0)
        assert cf.amounts == [200.0]

    def test_clear(self) -> None:
        cf = CashFlow()
        cf.set_cf0(-5)
        cf.add_cashflow(1, 1)
        cf.clear()
        assert cf.cf0 == 0.0
        assert cf.amounts == []
        assert cf.frequencies == []