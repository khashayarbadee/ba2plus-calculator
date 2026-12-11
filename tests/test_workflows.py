"""End-to-end tests for calculator workflows through the state machine.

These validate the critical guidebook examples by simulating complete key
sequences (the same way the real calculator is operated).
"""

import pytest

from baiiplus.engine.state import Calculator


def press(c: Calculator, *keys: str) -> None:
    """Press a sequence of key ids."""
    for k in keys:
        c.press_key(k)


class TestGuidebookTVM:
    """The full TVM workflows from the guidebook."""

    def test_interest_rate(self) -> None:
        # Find the interest rate on a 75k, 30-yr mortgage with 425.84 payment.
        c = Calculator()
        # P/Y = 12
        press(c, "2nd", "iy", "1", "2", "enter")
        # N = 30 years x 12  (xP/Y)
        press(c, "3", "0", "2nd", "n")
        press(c, "n")
        # PV
        press(c, "7", "5", "0", "0", "0", "pv")
        # PMT = -425.84 (type then sign)
        press(c, "4", "2", "5", "decimal", "8", "4", "sign", "pmt")
        # CPT I/Y
        press(c, "cpt", "iy")
        assert c.tvm.iy == pytest.approx(5.50, abs=0.01)

    def test_monthly_payment(self) -> None:
        # $75k at 5.5% for 30 years → PMT -425.84
        c = Calculator()
        press(c, "2nd", "iy", "1", "2", "enter")
        press(c, "3", "0", "2nd", "n", "n")
        press(c, "5", "decimal", "5", "iy")
        press(c, "7", "5", "0", "0", "0", "pv")
        press(c, "cpt", "pmt")
        assert c.tvm.pmt == pytest.approx(-425.84, abs=0.01)

    def test_future_value_savings(self) -> None:
        # $5,000 at 0.5% for 20 years → 5,524.48
        c = Calculator()
        press(c, "2", "0", "n")
        press(c, "0", "decimal", "5", "iy")
        press(c, "5", "0", "0", "0", "sign", "pv")
        press(c, "0", "pmt")
        press(c, "cpt", "fv")
        assert c.tvm.fv == pytest.approx(5524.48, abs=0.01)


class TestAmortizationWorkflow:
    """Generating an amortization schedule through the UI."""

    def test_first_payment(self) -> None:
        # 120000 loan, 6.125%, 360 payments; P1=1, P2=1 values
        c = Calculator()
        press(c, "2nd", "iy", "1", "2", "enter")
        press(c, "3", "0", "2nd", "n", "n")
        press(c, "6", "decimal", "1", "2", "5", "iy")
        press(c, "1", "2", "0", "0", "0", "0", "pv")
        press(c, "cpt", "pmt")
        # Enter Amortization worksheet (2nd PV)
        press(c, "2nd", "pv")
        # P1 = 1
        press(c, "1", "enter")
        # P2 = 1
        press(c, "down", "1", "enter")
        # Compute BAL: navigate to BAL and CPT
        press(c, "down", "cpt")
        bal = c._result if hasattr(c, "_result") else c.result
        # Should be near the starting balance (slightly reduced)
        assert bal is not None and bal >= 119000


class TestCashFlowWorkflow:
    """Cash-flow NPV and IRR through the UI."""

    def test_npv_irr(self) -> None:
        c = Calculator()
        press(c, "cf")  # CFo
        press(c, "1", "0", "0", "0", "sign", "enter")  # CFo=-1000
        # C01=400, F01=1, C02=400, F02=1, C03=400, F03=1, C04=400, F04=1
        for _ in range(4):
            press(c, "down", "4", "0", "0", "enter", "down", "1", "enter")
        # NPV opens the discount rate I, as on the hardware.
        press(c, "npv")
        press(c, "1", "0", "enter")
        press(c, "down")  # back to NPV
        press(c, "cpt")
        assert c.result == pytest.approx(267.95, abs=0.01)


if False:
    pass