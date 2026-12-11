import json
from pathlib import Path
import pytest
from baiiplus.engine import scientific
from baiiplus.engine.formatting import CalcError
from baiiplus.engine.state import Calculator
from baiiplus.engine.tvm import TVM
from baiiplus.engine.depreciation import METHODS
CASES=json.loads(Path(__file__).with_name("key_sequences.json").read_text())
@pytest.mark.parametrize("case",CASES,ids=lambda x:x["keys"])
def test_independent_key_sequences(case):
    c=Calculator()
    for key in case["keys"].split(): c.press_key(key)
    assert not c.display_state().error
    assert c.result == pytest.approx(case["expected"],abs=1e-7)


def test_signed_backspace_and_euro_dates_have_safe_full_displays():
    c = Calculator()
    for key in "3 sign right".split():
        c.press_key(key)
    assert c.display_state().error == ""

    c = Calculator()
    for key in "3 sign 2nd up".split():
        c.press_key(key)
    assert c.display_state().error == ""
    assert c.display_text() == "-0"

    c = Calculator()
    for key in "2nd decimal down down 2nd enter 2nd cpt 2nd rcl 1 2 decimal 0 6 0 4 enter".split():
        c.press_key(key)
    assert c.display_text() == "12.0604"


def test_documented_cashflow_frequency_boundary_is_accepted():
    c = Calculator()
    for key in "cf down down 0 decimal 5 enter".split():
        c.press_key(key)
    assert c.cashflow.frequencies == [0.5]
    assert c.display_state().error == ""


@pytest.mark.parametrize("call", [
    lambda: scientific.power(-5, 0.5),
    lambda: scientific.ncr(1000, 500),
    lambda: scientific.npr(243, 243),
    lambda: TVM(iy=6, pv=0, pmt=0, fv=6).compute_n(),
])
def test_invalid_or_out_of_range_calculations_raise_calculator_errors(call):
    with pytest.raises(CalcError):
        call()


def test_ba_ii_plus_depreciation_options_exclude_unimplemented_pro_methods():
    assert METHODS == ("SL", "SYD", "DB", "DBX")
