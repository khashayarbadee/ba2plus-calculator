"""Tests for the calculator state machine."""

import pytest

from baiiplus.engine.state import Calculator


def entry(c: Calculator, keys: str) -> None:
    """Press a sequence of key ids."""
    for k in keys.split():
        c.press_key(k)


class TestTVMEntry:
    """Full TVM entry through the state machine."""

    def test_compute_pmt(self) -> None:
        c = Calculator()
        keys = "5 0 0 0 n 6 iy 2 5 0 0 0 0 pv 0 fv cpt pmt"
        entry(c, keys)
        assert c.tvm.n == 5000
        assert c.tvm.iy == 6
        assert c.tvm.pv == 250000
        assert c.tvm.fv == 0
        assert c.tvm.pmt == pytest.approx(-15000, abs=0.01)

    def test_monthly_payment(self) -> None:
        # Guidebook: $75,000 at 5.5% for 30 years → PMT -425.84.
        c = Calculator()
        entry(c, "2nd iy 1 2 enter")
        entry(c, "3 0 2nd n n")
        entry(c, "5 decimal 5 iy")
        entry(c, "7 5 0 0 0 pv")
        entry(c, "cpt pmt")
        assert c.tvm.pmt == pytest.approx(-425.84, abs=0.01)

    def test_second_quit_returns_to_tvm(self) -> None:
        c = Calculator()
        entry(c, "2nd pv")  # AMORT is the 2nd function of PV
        assert c._worksheet == "amort"
        entry(c, "2nd cpt")  # QUIT
        assert c._worksheet == "tvm"

    def test_bgn_toggle(self) -> None:
        c = Calculator()
        assert c.tvm.bgn is False
        entry(c, "2nd pmt 2nd enter 2nd cpt")  # BGN
        assert c.tvm.bgn is True
        entry(c, "2nd pmt 2nd enter 2nd cpt")
        assert c.tvm.bgn is False


class TestBasicArithmetic:
    def test_add(self) -> None:
        c = Calculator()
        entry(c, "6 add 4 equals")
        assert c.display_text() == "10.00"

    def test_subtract(self) -> None:
        c = Calculator()
        entry(c, "6 sub 4 equals")
        assert c.display_text() == "2.00"

    def test_multiply(self) -> None:
        c = Calculator()
        entry(c, "6 mul 4 equals")
        assert c.display_text() == "24.00"

    def test_divide(self) -> None:
        c = Calculator()
        entry(c, "6 div 4 equals")
        assert c.display_text() == "1.50"

    def test_chain(self) -> None:
        c = Calculator()
        entry(c, "3 add 2 mul 4 equals")
        # Chain mode (default for BA II Plus): (3+2)*4 = 20
        assert c.display_text() == "20.00"


class TestMemory:
    def test_store_recall(self) -> None:
        c = Calculator()
        entry(c, "1 4 decimal 9 5 sto 3")  # store 14.95 in M3
        assert c.memory.recall(3) == pytest.approx(14.95, abs=1e-9)
        entry(c, "rcl 3")
        assert c.result == pytest.approx(14.95, abs=1e-9)


class TestPercentKey:
    def test_percent(self) -> None:
        c = Calculator()
        entry(c, "4 5 3 mul 4 percent")
        # 4% of 453 = 18.12
        assert c.result == pytest.approx(18.12, abs=0.01)


class TestSecondFunctions:
    def test_sin(self) -> None:
        c = Calculator()
        entry(c, "0 . 2 2nd lparen")  # 2nd ( = SIN
        assert c.result == pytest.approx(0.00349, abs=0.0001)

    def test_ln_and_exp(self) -> None:
        c = Calculator()
        entry(c, "1 ln")
        assert c.result == pytest.approx(0, abs=1e-9)


class TestFormatting:
    def test_default(self) -> None:
        c = Calculator()
        assert c.display_text() == "0.00"

    def test_comma(self) -> None:
        c = Calculator()
        entry(c, "2 5 0 0 0 0 fv")
        c.press_key("fv")
        # Display the FV as 250000 → 250,000.00
        assert c.display_text() == "250,000.00"

    def test_no_var_label_initially(self) -> None:
        """The LCD should not show a variable label until a TVM key is used."""
        c = Calculator()
        assert c.display_state().varname == ""
        c.press_key("n")
        assert c.display_state().varname == "N"

    def test_format_decimal_places(self) -> None:
        """2nd FORMAT → 4 → ENTER sets 4 decimal places."""
        c = Calculator()
        entry(c, "2nd decimal 4 enter 2nd cpt")
        c._result = 3.14159265
        c._buffer = ""
        c._result_pending = True
        assert c.display_text() == "3.1416"

    def test_format_float_mode(self) -> None:
        """2nd FORMAT → 9 → ENTER sets floating-decimal display."""
        c = Calculator()
        entry(c, "2nd decimal 9 enter 2nd cpt")
        c._result = 3.14159265
        c._buffer = ""
        c._result_pending = True
        assert c.display_text() == "3.14159265"


if False:
    # placeholder to keep import style
    pass
