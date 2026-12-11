"""Calculator state machine for the BA II Plus.

The behavioral core that consumes key tokens (from the keypad widget or the
keyboard handler) and maintains everything: the current worksheet, selected
variable, number-entry buffer, pending 2nd shift, decimal format, and all
worksheet values.

Every public method raises :class:`CalcError` on errors so the UI can show
them in the LCD.
"""

from __future__ import annotations

import random
import math
from dataclasses import dataclass, field
from typing import Optional

from baiiplus.engine import scientific
from baiiplus.engine.amortization import Amortization
from baiiplus.engine.bond import Bond
from baiiplus.engine.cashflow import CashFlow
from baiiplus.engine.depreciation import Depreciation, METHODS as DEPR_METHODS
from baiiplus.engine.formatting import CalcError, engineer_round, format_value, format_entry
from baiiplus.engine.memory import Memory
from baiiplus.engine.misc import (
    add_days,
    periods_from_change,
    cost_from_margin,
    days_between,
    eff_from_nom,
    fixed_cost,
    margin,
    new_from_change,
    nom_from_eff,
    old_from_change,
    percent_change,
    price as be_price,
    profit,
    quantity,
    sell_from_margin,
    variable_cost,
)
from baiiplus.engine.statistics import MODELS as STAT_MODELS, Statistics
from baiiplus.engine.tvm import TVM
from baiiplus.spec.worksheets import WORKSHEETS, WorksheetVar

# Worksheet identifiers
WS_TVM = "tvm"
WS_AMORT = "amort"
WS_CF = "cashflow"
WS_BOND = "bond"
WS_DEPR = "depr"
WS_STAT = "stat"
WS_PCT = "pct"
WS_ICONV = "iconv"
WS_DATE = "date"
WS_PROFIT = "profit"
WS_BREAKEVEN = "breakeven"
WS_MEM = "memory"

_TVM_KEYS = {0: "n", 1: "iy", 2: "pv", 3: "pmt", 4: "fv"}

# 2nd-function actions keyed by the primary key id.
SECOND_ACTIONS: dict[str, str] = {
    "cpt": "quit",
    "enter": "set",
    "up": "del",
    "down": "ins",
    "n": "xpy",
    "iy": "py",
    "pv": "amort",
    "pmt": "bgn",
    "fv": "clr_tvm",
    "percent": "k",         # 2nd % = K (constant)
    "div": "rand",          # 2nd / = RAND
    "invh": "hyp",          # 2nd INV = HYP
    "lparen": "sin",        # 2nd ( = SIN
    "rparen": "cos",        # 2nd ) = COS
    "yx": "tan",            # 2nd y^x = TAN
    "mul": "fact",          # 2nd x = x!
    "ln": "exp",
    "7": "stat",            # 2nd 7 = DATA
    "8": "stat_results",            # 2nd 8 = STAT
    "9": "bond",
    "sub": "npr",           # 2nd - = nPr
    "sto": "round",         # 2nd STO = ROUND
    "4": "depr",
    "5": "delta",
    "6": "breakeven",
    "add": "ncr",           # 2nd + = nCr
    "rcl": "date",
    "1": "iconv",
    "2": "profit",
    "3": "ans",             # 2nd 3 = ANS
    "cec": "clr_work",
    "0": "mem",
    "decimal": "format",
    "sign": "reset",
}


@dataclass
class DisplayState:
    """Everything the UI needs to render the LCD.

    Attributes:
        text: The main display value string.
        varname: Current variable label (e.g. "N").
        second: 2nd indicator on.
        bgn: BGN indicator on.
        deg: DEG active (True) / RAD (False).
        error: Error text (empty when none).
        compute: COMPUTE indicator on.
        enter: ENTER indicator on.
        set_: SET indicator on.
    """

    text: str = "0.00"
    varname: str = ""
    second: bool = False
    bgn: bool = False
    deg: bool = True
    error: str = ""
    compute: bool = False
    enter: bool = False
    set_: bool = False


class Calculator:
    """The BA II Plus state machine.

    Attributes:
        tvm: TVM registers.
        cashflow: Cash-flow worksheet.
        bond: Bond worksheet.
        depr: Depreciation worksheet.
        stat: Statistics worksheet.
        memory: The 10 memory registers.
    """

    def __init__(self) -> None:
        """Initialize a factory-fresh calculator."""
        self.tvm = TVM()
        self.cashflow = CashFlow()
        self.amort = Amortization()
        self.bond = Bond()
        self.depr = Depreciation()
        self.stat = Statistics()
        self.memory = Memory()

        self._worksheet: str = WS_TVM
        self._var_index: int = 0

        self._second: bool = False

        # Entry / result state
        self._buffer: str = ""
        self._result: float = 0.0
        self._last_answer: float = 0.0
        self._result_pending: bool = False
        self._error_msg: str = ""
        self._compute_pending: bool = False
        self._memory_op: Optional[str] = None

        # Format settings
        self._dec: int = 2
        self._float_mode: bool = False
        self._angle_deg: bool = True
        self._chain_mode: bool = False
        self._comma: bool = True

        # FORMAT worksheet (2nd FORMAT) — decimal-places entry.
        self._format_mode: bool = False
        self._format_entry: str = ""

        # Whether to show the current variable label (e.g. "N=") on the LCD.
        self._show_var: bool = False

        # Standard-calculator expression state (AOS/Chn)
        self._accum: float = 0.0
        self._pending_operator: Optional[str] = None
        self._last_operand: float = 0.0
        self._expecting_operand: bool = False
        self._operator_just_pressed: Optional[str] = None

        # Worksheet values
        self._amort_p1: float = 1.0
        self._amort_p2: float = 1.0
        self._cf_rate: float = 0.0
        self._date_act: bool = True

        self._pct: dict[str, float] = {"old": 0.0, "new": 0.0, "ch": 0.0, "pd": 1.0}
        self._iconv: dict[str, float] = {"nom": 0.0, "eff": 0.0, "cy": 1.0}
        self._date: dict[str, float] = {"dt1": 0.0, "dt2": 0.0, "dbd": 0.0}
        self._profit: dict[str, float] = {"cst": 0.0, "sel": 0.0, "mar": 0.0}
        self._be: dict[str, float] = {"fc": 0.0, "vc": 0.0, "p": 0.0, "pft": 0.0, "q": 0.0}

        self._values = []
        self._operators = []
        self._aos = False
        self._format_index = 0
        self._euro_dates = False
        self._bgn_mode = False
        self._reset_pending = False
        self._inverse = False
        self._hyp_state = False
        self._k_mode = False
        self._repeat = None
        self._percent_constant = None
        self._memory_math = None
        self._computed = {}
        self._stat_x = self._stat_y = 0

    # ==================================================================
    # Key dispatch
    # ==================================================================

    def press_key(self, key_id: str) -> None:
        """Process a single key press by keymap id.

        Args:
            key_id: The key id (e.g. '5', 'n', '2nd', 'cpt', 'enter').
        """
        from baiiplus.spec.keymap import key_by_id

        self._error_msg = ""
        try:
            spec = key_by_id(key_id)
            if key_id == "right":
                if self._k_mode:
                    self._clear_constant()
                self._buffer = self._buffer[:-1]
                if self._buffer == "-":
                    self._buffer = "-0"
                return
            if self._reset_pending and key_id == "enter":
                self._reset()
                return
            if self._reset_pending and key_id not in ("2nd", "cpt"):
                return
            if key_id == "invh":
                if self._second:
                    self._hyp_state = not self._hyp_state
                    self._second = False
                else:
                    self._inverse = not self._inverse
                return
            if (self._inverse or self._hyp_state) and key_id in ("lparen", "rparen", "yx"):
                self._second = False
                self._function_key({"lparen":"sin", "rparen":"cos", "yx":"tan"}[key_id])
                return
            if spec.kind == "shift":
                self._second = not self._second
                return

            # If 2nd is pending, resolve the second function.
            if self._second:
                second_action = SECOND_ACTIONS.get(spec.id)
                self._second = False
                if second_action:
                    if self._repeat is not None and second_action != "k":
                        self._clear_constant()
                    self._press_second(second_action)
                    return
                # No second function: the 2nd cancels (guidebook behavior).

            # FORMAT (decimal places) entry mode: digits set the count,
            # ENTER commits, CPT cancels.
            if self._format_mode:
                self._format_key(spec.kind, spec.action)
                return

            if self._repeat is not None and spec.kind not in (
                "digit", "decimal", "sign", "equals",
            ):
                self._clear_constant()
            elif (
                self._k_mode
                and self._repeat is None
                and spec.kind not in ("digit", "decimal", "sign", "equals", "percent")
            ):
                self._clear_constant()
            self._dispatch(spec.kind, spec.action)
        except CalcError as exc:
            self._error_msg = str(exc)

    def _dispatch(self, kind: str, action: str) -> None:
        """Route a primary-function key press."""
        if kind == "digit":
            self._digit(action)
        elif kind == "decimal":
            self._decimal()
        elif kind == "sign":
            self._sign()
        elif kind == "operator":
            self._operator(action)
        elif kind == "equals":
            self._equals()
        elif kind == "paren":
            self._paren(action)
        elif kind == "percent":
            self._percent_key()
        elif kind == "function":
            self._function_key(action)
        elif kind == "power":
            self._power_key()
        elif kind == "clear":
            self._clear_key(action)
        elif kind == "compute":
            self._compute_key()
        elif kind == "enter":
            self._enter_key()
        elif kind == "nav":
            self._nav(action)
        elif kind == "tvm":
            self._tvm_key(action)
        elif kind == "worksheet":
            self._worksheet_key(action)
        elif kind == "memory":
            self._memory_key(action)

    # ==================================================================
    # Standard calculator entry
    # ==================================================================

    def _digit(self, d: str) -> None:
        # STO/RCL followed by a digit (0-9) selects a memory register.
        if getattr(self, "_memory_op", None) and d.isdigit():
            self._memory_digit(int(d))
            return
        self._show_var = False
        self._expecting_operand = False
        if self._result_pending and not self._buffer:
            self._buffer = d
            self._result_pending = False
            return
        if self._buffer == "0" and d != "0":
            self._buffer = d
            return
        if self._buffer == "-0" and d != "0":
            self._buffer = "-" + d
            return
        if len(self._buffer) > 0 and not self._buffer.lstrip("-").lstrip("0") and d == "0":
            # collapse repeated leading zeros ("00" stays "0", "000" stays "0")
            return
        if len(self._buffer) >= 10:
            return
        self._buffer += d
        self._result_pending = False

    def _decimal(self) -> None:
        self._expecting_operand = False
        self._show_var = False
        if "." not in self._buffer:
            self._buffer = self._buffer + "." if self._buffer else "0."

    def _sign(self) -> None:
        if not self._buffer:
            if self._expecting_operand or not self._result_pending:
                self._buffer = "-0"
                self._result_pending = False
                self._show_var = False
                return
            self._complete_fn(-self._result)
            return
        if self._buffer.startswith("-"):
            self._buffer = self._buffer[1:]
        else:
            self._buffer = "-" + self._buffer if self._buffer else "-0"

    def _operator(self, op: str) -> None:
        if self._memory_op == "sto":
            self._memory_math = op
            return
        value = self._buffer_value()
        if self._expecting_operand and self._operators and self._operators[-1] != "(":
            self._operators[-1] = op
        else:
            self._values.append(value)
            def prec(x):
                return {"add":1,"sub":1,"mul":2,"div":2,"yx":3,"ncr":4,"npr":4}.get(x,1) if self._aos else 1
            while self._operators and self._operators[-1] != "(" and prec(self._operators[-1]) >= prec(op):
                self._reduce()
            self._operators.append(op)
        self._accum = self._values[-1] if self._values else value
        self._result = self._accum
        self._pending_operator = op
        self._buffer = ""
        self._expecting_operand = True
        self._result_pending = True
        self._show_var = False

    def _reduce(self):
        op = self._operators.pop()
        if len(self._values) < 2:
            raise CalcError("Error 6: Missing operand")
        b, a = self._values.pop(), self._values.pop()
        self._values.append(self._do_binary(a,b,op))

    def _apply_operator(self, value: float, op: str) -> None:
        # Chain mode evaluates strictly left-to-right immediately.
        if self._pending_operator is not None and not self._expecting_operand:
            self._accum = self._do_binary(self._accum, value, self._pending_operator)
        else:
            self._accum = value
        self._pending_operator = op
        self._expecting_operand = False
        self._buffer = ""
        self._result_pending = True

    def _do_binary(self, a: float, b: float, op: str) -> float:
        try:
            if op == "ncr":
                result = scientific.ncr(a, b)
            elif op == "npr":
                result = scientific.npr(a, b)
            elif op == "add":
                result = a + b
            elif op == "sub":
                result = a - b
            elif op == "mul":
                result = a * b
            elif op == "div":
                if b == 0:
                    raise CalcError("Error 1: Division by zero")
                result = a / b
            elif op == "yx":
                result = scientific.power(a, b)
            else:
                result = b
        except (OverflowError, ValueError, ZeroDivisionError):
            raise CalcError("Error 1: Overflow")
        if isinstance(result, complex):
            raise CalcError("Error 2: Invalid power")
        if not math.isfinite(result) or abs(result) >= 1e100:
            raise CalcError("Error 1: Overflow")
        return result

    def _equals(self) -> None:
        value = self._buffer_value()
        if self._operators:
            self._values.append(value)
            if self._k_mode and self._pending_operator:
                if self._percent_constant:
                    self._repeat = (*self._percent_constant, True)
                else:
                    self._repeat = (self._pending_operator, value, False)
                self._percent_constant = None
            while self._operators:
                if self._operators[-1] == "(": self._operators.pop()
                else: self._reduce()
            self._result = self._values.pop() if self._values else value
        elif self._k_mode and self._repeat:
            op, constant, is_percent = self._repeat
            operand = value * constant if is_percent and op in ("add", "sub") else constant
            self._result = self._do_binary(value, operand, op)
        else: self._result = value
        self._buffer = ""
        self._pending_operator = None
        self._last_answer = self._result
        self._result_pending = True
        self._expecting_operand = False

    def _buffer_value(self) -> float:
        text = self._buffer if self._buffer else "0"
        try:
            val = float(text)
        except ValueError:
            raise CalcError("Error 5: Invalid number")
        if not self._buffer:
            return self._display_value()
        return val

    def _b(value: float) -> list:
        return []

    def _paren(self, action: str) -> None:
        if action == "lparen":
            if self._operators.count("(") >= 15: raise CalcError("Error 3: Parentheses limit")
            self._operators.append("(")
            self._buffer = ""
            self._result = 0
            self._expecting_operand = True
        else:
            if "(" not in self._operators: raise CalcError("Error 6: Unbalanced parentheses")
            self._values.append(self._buffer_value())
            while self._operators[-1] != "(": self._reduce()
            self._operators.pop()
            self._result = self._values.pop()
            self._buffer = ""
            self._result_pending = True
            self._expecting_operand = False

    def _percent_key(self) -> None:
        value = self._buffer_value()
        op = self._operators[-1] if self._operators else None
        base = self._values[-1] if self._values else 1
        if self._k_mode and self._repeat is None and op in ("add", "sub", "mul", "div"):
            self._percent_constant = (op, value / 100)
            if op in ("mul", "div"):
                self._buffer = str(value / 100)
                self._result_pending = False
                return
        if op in ("mul", "div"):
            self._operators.pop()
            self._values.pop()
            self._complete_fn(self._do_binary(base,value/100,op))
            self._pending_operator = self._operators[-1] if self._operators else None
        else: self._complete_fn((base if op in ("add","sub") else 1)*value/100)

    def _power_key(self) -> None:
        """ON/OFF: just clears the display (keeps state)."""
        self._buffer = ""
        self._result = 0.0
        self._result_pending = False

    def _clear_key(self, action: str) -> None:
        """CE|C: clear the current entry."""
        self._clear_constant()
        if self._buffer:
            self._buffer = ""
            self._result = 0.0
            self._result_pending = False
        else:
            self._values = []
            self._operators = []
            self._repeat = None
            self._accum = 0.0
            self._pending_operator = None
            self._result = 0.0
            self._result_pending = False

    def _compute_key(self) -> None:
        self._compute_pending = self._worksheet == WS_TVM
        if self._worksheet != WS_TVM:
            self._buffer = ""
            self._compute_variable()
            self._computed[(self._worksheet,self._ws_name())] = self._result
            if self._ws_var().var_type == "enter_or_compute": self._enter_key()
            self._result_pending = True

    def _nav(self, direction: str) -> None:
        ws = WORKSHEETS[self._worksheet]
        count = len(ws.vars)
        if count == 0:
            return
        if direction == "down":
            self._var_index = (self._var_index + 1) % count
        else:
            self._var_index = (self._var_index - 1) % count
        self._buffer = ""
        self._result_pending = True
        self._show_var = True
        self._load_variable()

    # ==================================================================
    # TVM keys
    # ==================================================================

    def _tvm_key(self, action: str) -> None:
        order = {"n": 0, "iy": 1, "pv": 2, "pmt": 3, "fv": 4}
        self._show_var = True
        if self._compute_pending:
            self._compute_pending = False
            result = self.tvm.solve(action)
            if not math.isfinite(result) or abs(result) >= 1e100:
                raise CalcError("Error 1: Overflow")
            setattr(self.tvm, action, result)
            self._result = result
            self._last_answer = result
            self._result_pending = True
            self._worksheet = WS_TVM
            self._var_index = order[action]
            return
        if self._buffer:
            value = self._buffer_value()
            setattr(self.tvm, action, value)
            self._last_answer = value
            self._buffer = ""
            self._result_pending = True
        elif self._result_pending:
            # Store the currently displayed (computed) value into the var,
            # e.g. after 2nd xP/Y then pressing N.
            setattr(self.tvm, action, self._result)
            self._last_answer = self._result
        self._worksheet = WS_TVM
        self._var_index = order[action]
        # Display the stored value of the selected variable.
        if not self._buffer and not self._compute_pending:
            self._result = getattr(self.tvm, action)

    def _worksheet_key(self, action: str) -> None:
        self._format_mode = False
        self._bgn_mode = False
        if action == "cf":
            self._worksheet = WS_CF
            self._var_index = 0
        elif action == "npv":
            self._worksheet = WS_CF
            self._var_index = len(WORKSHEETS[WS_CF].vars) - 3
        elif action == "irr":
            self._worksheet = WS_CF
            self._var_index = len(WORKSHEETS[WS_CF].vars) - 1

        self._load_variable()

    def _memory_key(self, action: str) -> None:
        """STO / RCL followed by a digit."""
        self._memory_math = None
        self._memory_op = action  # 'sto' or 'rcl'
        self._result_pending = False

    def _memory_digit(self, idx: int) -> None:
        value = self._display_value()
        if self._memory_op == "sto":
            self.memory.store(idx,self._do_binary(self.memory.recall(idx),value,self._memory_math) if self._memory_math else value)
        else: value = self.memory.recall(idx)
        self._result = self._last_answer = value
        self._buffer = ""
        self._result_pending = True
        self._memory_op = self._memory_math = None

    # ==================================================================
    # Functions
    # ==================================================================

    def _function_key(self, action: str) -> None:
        value = self._display_value()
        if action in ("ncr", "npr"):
            self._operator(action)
            return
        if action in ("sin","cos","tan") and (self._inverse or self._hyp_state):
            name = ("a" if self._inverse else "") + action + ("h" if self._hyp_state else "")
            try:
                result = getattr(math,name)(value) if self._hyp_state else getattr(scientific,name)(value,self._angle_deg)
            except (ValueError, OverflowError): raise CalcError("Error 2: Invalid function argument")
            self._inverse = self._hyp_state = False
            self._complete_fn(result)
            return
        if action == "inv":
            self._complete_fn(scientific.reciprocal(value))
        elif action == "sqr":
            self._complete_fn(scientific.square(value))
        elif action == "sqrt":
            self._complete_fn(scientific.sqrt(value))
        elif action == "ln":
            self._complete_fn(scientific.ln(value))
        elif action == "log":
            self._complete_fn(scientific.log10(value))
        elif action == "sin":
            self._complete_fn(scientific.sin(value, self._angle_deg))
        elif action == "cos":
            self._complete_fn(scientific.cos(value, self._angle_deg))
        elif action == "tan":
            self._complete_fn(scientific.tan(value, self._angle_deg))
        elif action == "fact":
            self._complete_fn(scientific.factorial(value))
        elif action == "ncr" or action == "npr":
            r = self._buffer_value()
            self._complete_fn(
                scientific.ncr(value, r) if action == "ncr" else scientific.npr(value, r)
            )

    def _complete_fn(self, value: float) -> None:
        if not math.isfinite(value) or abs(value) >= 1e100: raise CalcError("Error 2: Result out of range")
        self._expecting_operand = False
        self._result = value
        self._last_answer = value
        self._buffer = ""
        self._result_pending = True

    # ==================================================================
    # Worksheet enter / compute
    # ==================================================================

    def _ws_var(self) -> WorksheetVar:
        ws = WORKSHEETS[self._worksheet]
        return ws.vars[self._var_index]

    def _ws_name(self) -> str:
        return self._ws_var().name

    def _enter_key(self) -> None:
        """ENTER: assign the current value to the selected variable."""
        if self._ws_var().var_type not in ("enter","enter_or_compute"): return
        value = self._buffer_value()
        name = self._ws_name()
        if name in ("P/Y", "C/Y") and value <= 0: raise CalcError("Error 4: Invalid period")
        if name in ("P1", "P2") and not 1 <= value <= 9999: raise CalcError("Error 4: Invalid period")
        if name.startswith("F") and name[1:].isdigit() and not 0.5 <= value <= 9999: raise CalcError("Error 4: Invalid frequency")
        if self._euro_dates and name in ("DT1","DT2","SDT","RDT"): value = self._swap_date(value)
        self._buffer = ""
        self._result = value
        self._result_pending = True
        self._last_answer = value
        ws = self._worksheet

        if ws == WS_TVM:
            if self._var_index < 5:
                setattr(self.tvm, _TVM_KEYS[self._var_index], value)
            elif self._var_index == 5:
                self.tvm.p_yr = value
                self.tvm.c_yr = value
            elif self._var_index == 6:
                self.tvm.c_yr = value
            return

        if ws == WS_AMORT:
            if name == "P1":
                self._amort_p1 = value
            elif name == "P2":
                self._amort_p2 = value
            return

        if ws == WS_CF:
            self._cf_enter(name, value)
            return

        if ws == WS_BOND:
            self._bond_enter(name, value)
            return

        if ws == WS_DEPR:
            self._depr_enter(name, value)
            return

        if ws == WS_STAT:
            self._stat_enter(name, value)
            return

        if ws == WS_PCT:
            if name == "OLD":
                self._pct["old"] = value
            elif name == "NEW":
                self._pct["new"] = value
            elif name == "%CH":
                self._pct["ch"] = value
            elif name == "#PD":
                self._pct["pd"] = value
            return

        if ws == WS_ICONV:
            if name == "NOM":
                self._iconv["nom"] = value
            elif name == "EFF":
                self._iconv["eff"] = value
            elif name == "C/Y":
                self._iconv["cy"] = value
            return

        if ws == WS_DATE:
            if name == "DT1":
                self._date["dt1"] = value
            elif name == "DT2":
                self._date["dt2"] = value
            elif name == "DBD":
                self._date["dbd"] = value
            return

        if ws == WS_PROFIT:
            if name == "CST":
                self._profit["cst"] = value
            elif name == "SEL":
                self._profit["sel"] = value
            elif name == "MAR":
                self._profit["mar"] = value
            return

        if ws == WS_BREAKEVEN:
            self._be[name.lower()] = value
            return

        if ws == WS_MEM:
            idx = int(name[1:])
            self.memory.store(idx, value)
            return

    def _compute_variable(self) -> None:
        """CPT: compute the selected worksheet variable."""
        ws = self._worksheet
        name = self._ws_name()

        if ws == WS_TVM and self._var_index < 5:
            key = _TVM_KEYS[self._var_index]
            result = self.tvm.solve(key)
            if not math.isfinite(result) or abs(result) >= 1e100:
                raise CalcError("Error 1: Overflow")
            setattr(self.tvm, key, result)
            self._result = result
            self._last_answer = result
            self._result_pending = True
            return

        if ws == WS_AMORT:
            self._compute_amort()
            return

        if ws == WS_CF:
            if name == "NPV":
                self._result = self.cashflow.npv()
                self._last_answer = self._result
            elif name == "IRR":
                self._result = self.cashflow.irr()
                self._last_answer = self._result
            return

        if ws == WS_BOND:
            self._compute_bond(name)
            return

        if ws == WS_DEPR:
            dep, rbv, rdv = self.depr.compute()
            self._result = {"DEP": dep, "RBV": rbv, "RDV": rdv}.get(name, dep)
            self._last_answer = self._result
            return

        if ws == WS_STAT:
            self._compute_stat(name)
            return

        if ws == WS_PCT:
            self._compute_pct()
            return

        if ws == WS_ICONV:
            self._compute_iconv()
            return

        if ws == WS_DATE:
            self._compute_date()
            return

        if ws == WS_PROFIT:
            self._compute_profit()
            return

        if ws == WS_BREAKEVEN:
            self._compute_breakeven()
            return

    def _compute_amort(self) -> None:
        self.amort.n = self.tvm.n
        self.amort.iy = self.tvm.iy
        self.amort.pv = self.tvm.pv
        self.amort.pmt = self.tvm.pmt
        self.amort.fv = self.tvm.fv
        self.amort.p_yr = self.tvm.p_yr
        self.amort.c_yr = self.tvm.c_yr
        self.amort.bgn = self.tvm.bgn
        self.amort.p1 = self._amort_p1
        self.amort.p2 = self._amort_p2
        bal, prn, int_ = self.amort.compute()
        name = self._ws_name()
        self._result = {"BAL": bal, "PRN": prn, "INT": int_}.get(name, bal)
        self._last_answer = self._result

    def _compute_stat(self, name: str) -> None:
        if name == "X'":
            self._result = self.stat.predict_x(self._stat_y)
            return
        if name == "Y'":
            self._result = self.stat.predict_y(self._stat_x)
            return
        """Compute a statistics result variable (auto-compute vars)."""
        results = self.stat.results()
        mapping = {
            "n": results["n"],
            "x̄": results["xbar"],
            "Sx": results["sx"],
            "σx": results["sigmax"],
            "ȳ": results["ybar"],
            "Sy": results["sy"],
            "σy": results["sigmay"],
            "a": results["a"],
            "b": results["b"],
            "r": results["r"],
            "ΣX": results["sumx"],
            "ΣX²": results["sumx2"],
            "ΣY": results["sumy"],
            "ΣY²": results["sumy2"],
            "ΣXY": results["sumxy"],
        }
        if name in mapping:
            self._result = mapping[name]
            self._last_answer = self._result

    def _cf_enter(self, name: str, value: float) -> None:
        if name == "CFo":
            self.cashflow.set_cf0(value)
        elif name == "I":
            self.cashflow.rate = value
        elif name.startswith("C") and name[1:].isdigit():
            idx = int(name[1:]) - 1
            while len(self.cashflow.amounts) <= idx:
                self.cashflow.amounts.append(0.0)
                self.cashflow.frequencies.append(1.0)
            self.cashflow.amounts[idx] = value
        elif name.startswith("F") and name[1:].isdigit():
            idx = int(name[1:]) - 1
            while len(self.cashflow.frequencies) <= idx:
                self.cashflow.amounts.append(0.0)
                self.cashflow.frequencies.append(1.0)
            self.cashflow.frequencies[idx] = value

    def _bond_enter(self, name: str, value: float) -> None:
        mapping = {"SDT": "sdt", "CPN": "cpn", "RDT": "rdt", "RV": "rv", "YLD": "yld", "PRI": "pri"}
        if name in mapping:
            setattr(self.bond, mapping[name], value)

    def _compute_bond(self, name: str) -> None:
        if name in ("PRI",):
            pri, _ = self.bond.price()
            self.bond.pri = pri
            self._result = pri
            self._last_answer = pri
        elif name in ("YLD",):
            yld = self.bond.yield_from_price()
            self.bond.yld = yld
            self._result = yld
            self._last_answer = yld
        elif name == "AI":
            _, ai = self.bond.price()
            self._result = ai
            self._last_answer = ai

    def _depr_enter(self, name: str, value: float) -> None:
        mapping = {"LIF": "lif", "M01": "m01", "CST": "cst", "SAL": "sal", "YR": "yr", "DB": "db"}
        if name in ("YR",):
            self.depr.yr = int(value)
        elif name in mapping:
            setattr(self.depr, mapping[name], value)

    def _stat_enter(self, name: str, value: float) -> None:
        if name == "X'":
            self._stat_x = value
            return
        if name == "Y'":
            self._stat_y = value
            return
        if name.startswith("X") and name[1:].isdigit():
            idx = int(name[1:]) - 1
            while len(self.stat.data) <= idx:
                self.stat.data.append((0.0, 1.0))
            x, y = self.stat.data[idx]
            self.stat.data[idx] = (value, y)
        elif name.startswith("Y") and name[1:].isdigit():
            idx = int(name[1:]) - 1
            while len(self.stat.data) <= idx:
                self.stat.data.append((0.0, 1.0))
            x, y = self.stat.data[idx]
            self.stat.data[idx] = (x, value)

    def _compute_pct(self) -> None:
        name = self._ws_name()
        v = self._pct
        if name == "%CH":
            if v["old"] == 0 or v["pd"] == 0 or v["new"] / v["old"] <= 0: raise CalcError("Error 4: Invalid compound change")
            result = ((v["new"]/v["old"])**(1/v["pd"])-1)*100
        elif name == "NEW":
            result = new_from_change(v["old"], v["ch"], v["pd"])
        elif name == "OLD":
            result = old_from_change(v["new"], v["ch"], v["pd"])
        elif name == "#PD":
            result = periods_from_change(v["old"],v["new"],v["ch"])
        else:
            return
        self._pct["ch"] = result if name == "%CH" else v["ch"]
        self._result = result
        self._last_answer = result

    def _compute_iconv(self) -> None:
        name = self._ws_name()
        v = self._iconv
        if name == "EFF":
            result = eff_from_nom(v["nom"], v["cy"])
        elif name == "NOM":
            result = nom_from_eff(v["eff"], v["cy"])
        else:
            return
        self._result = result
        self._last_answer = result

    def _compute_date(self) -> None:
        name = self._ws_name()
        v = self._date
        method = "360" if not self._date_act else "ACT"
        if name in ("DT1","DT2"):
            if not self._date_act or v["dbd"] != int(v["dbd"]): raise CalcError("Error 4: Date computation requires ACT and integer days")
            d = add_days(v["dt2"] if name == "DT1" else v["dt1"], int(-v["dbd"] if name == "DT1" else v["dbd"]))
            if not 1980 <= d.year <= 2079: raise CalcError("Error 4: Date out of range")
            self._result = self._last_answer = d.month+d.day/100+(d.year%100)/10000
        elif name == "DBD":
            result = days_between(v["dt1"], v["dt2"], method)
            self._result = result
            self._last_answer = result

    def _compute_profit(self) -> None:
        name = self._ws_name()
        v = self._profit
        if name == "MAR":
            result = margin(v["cst"], v["sel"])
        elif name == "CST":
            result = cost_from_margin(v["sel"], v["mar"])
        elif name == "SEL":
            result = sell_from_margin(v["cst"], v["mar"])
        else:
            return
        self._result = result
        self._last_answer = result

    def _compute_breakeven(self) -> None:
        name = self._ws_name()
        v = self._be
        if name == "Q":
            result = quantity(v["p"], v["fc"], v["vc"], v["pft"])
        elif name == "P":
            result = be_price(v["fc"], v["vc"], v["q"], v["pft"])
        elif name == "FC":
            result = fixed_cost(v["p"], v["q"], v["vc"], v["pft"])
        elif name == "VC":
            result = variable_cost(v["p"], v["q"], v["fc"], v["pft"])
        elif name == "PFT":
            result = profit(v["p"], v["q"], v["fc"], v["vc"])
        else:
            return
        self._result = result
        self._last_answer = result

    # ==================================================================
    # 2nd functions
    # ==================================================================

    def _press_second(self, action: str) -> None:
        if action == "quit":
            self._format_mode = self._bgn_mode = self._reset_pending = False
            self._show_var = False
            self._operators = []
            self._values = []
            self._pending_operator = None
            self._worksheet = WS_TVM
            self._var_index = 0
            self._buffer = ""
        elif action == "set":
            self._toggle_setting()
        elif action == "xpy":
            self._second_xpy()
        elif action == "py":
            self._second_py()
        elif action == "amort":
            self._worksheet = WS_AMORT
            self._var_index = 0
        elif action == "bgn":
            self._bgn_mode = True
        elif action == "clr_tvm":
            py,cy,bgn = self.tvm.p_yr,self.tvm.c_yr,self.tvm.bgn
            self.tvm.clear()
            self.tvm.p_yr,self.tvm.c_yr,self.tvm.bgn = py,cy,bgn
            self._result = 0
            self._buffer = ""
        elif action == "mem":
            self._worksheet = WS_MEM
            self._var_index = 0
        elif action == "clr_work":
            self._clear_worksheet()
        elif action in ("asin", "acos", "atan", "exp", "tenx", "rand"):
            self._second_fn(action)
        elif action in ("sin", "cos", "tan", "fact", "ncr", "npr"):
            # Trig / factorial / combinatorics as 2nd functions.
            self._function_key(action)
        elif action == "hyp":
            self._hyp_mode = not getattr(self, "_hyp_mode", False)
        elif action == "ins":
            self._second_ins()
        elif action == "del":
            self._second_del()
        elif action == "round":
            self._second_round()
        elif action == "ans":
            self._second_ans()
        elif action == "k":
            self._second_k()
        elif action == "cf":
            self._worksheet = WS_CF
            self._var_index = 0
        elif action == "date":
            self._worksheet = WS_DATE
            self._var_index = 0
        elif action == "delta":
            self._worksheet = WS_PCT
            self._var_index = 0
        elif action == "pr":
            self._worksheet = WS_PCT
            self._var_index = 0
        elif action == "profit":
            self._worksheet = WS_PROFIT
            self._var_index = 0
        elif action == "breakeven":
            self._worksheet = WS_BREAKEVEN
            self._var_index = 0
        elif action == "stat_results":
            self._worksheet = WS_STAT
            self._var_index = 100
            self._load_variable()
        elif action == "stat":
            self._worksheet = WS_STAT
            self._var_index = 0
        elif action == "bond":
            self._worksheet = WS_BOND
            self._var_index = 0
        elif action == "depr":
            self._worksheet = WS_DEPR
            self._var_index = 0
        elif action == "iconv":
            self._worksheet = WS_ICONV
            self._var_index = 0
        elif action == "format":
            self._enter_format()
        elif action == "reset":
            self._reset_pending = True
        if action in ("py","amort","mem","cf","date","delta","profit","breakeven","stat","bond","depr","iconv","clr_work"):
            self._load_variable()

    def _enter_format(self) -> None:
        self._format_index = 0
        """2nd FORMAT — enter the decimal-places setting mode.

        In this mode the next digit (0-8, or 9 for floating) sets the number
        of displayed decimal places. ENTER commits; CPT cancels.
        """
        self._format_mode = True
        self._format_entry = ""

    def _format_key(self, kind: str, action: str) -> None:
        if kind == "nav":
            self._format_index = (self._format_index + (1 if action == "down" else 4)) % 5
            self._format_entry = ""
            return
        """Handle keys while in the FORMAT (decimal places) mode."""
        if kind == "digit":
            # Only a single digit (0-9) is accepted for the decimal count.
            self._format_entry = action
            return
        if kind == "enter":
            self._commit_format()
            return
        if kind == "compute":
            # CPT cancels without changing the format.
            self._format_mode = False
            self._format_entry = ""
            return
        # Any other key exits the format mode without committing.
        self._format_mode = False
        self._format_entry = ""
        self._dispatch(kind, action)

    def _commit_format(self) -> None:
        """Apply the entered decimal count (0-8 fixed, 9 = floating)."""
        try:
            n = int(self._format_entry)
        except ValueError:
            n = self._dec
        self._format_mode = False
        self._format_entry = ""
        if n == 9:
            self._dec = 9
            self._float_mode = True
        else:
            self._dec = max(0, min(8, n))
            self._float_mode = False
        self._result_pending = True

    def _second_fn(self, action: str) -> None:
        value = self._display_value()
        if action == "asin":
            result = scientific.asin(value, self._angle_deg)
        elif action == "acos":
            result = scientific.acos(value, self._angle_deg)
        elif action == "atan":
            result = scientific.atan(value, self._angle_deg)
        elif action == "exp":
            result = scientific.exp(value)
        elif action == "tenx":
            result = scientific.tenx(value)
        elif action == "rand":
            result = random.random()
        else:
            return
        self._complete_fn(result)

    def _hyp_toggle(self) -> None:
        self._hyp_mode = not getattr(self, "_hyp_mode", False)

    def _hyp_mode(self) -> bool:
        return getattr(self, "_hyp_state", False)

    def _toggle_hyp(self) -> None:
        self._hyp_state = not getattr(self, "_hyp_state", False)

    def _second_ins(self) -> None:
        if self._worksheet == WS_STAT and self._ws_name()[0] in "XY" and self._ws_name()[1:].isdigit():
            if len(self.stat.data) >= 50: raise CalcError("Error 3: Too many data points")
            self.stat.data.insert(int(self._ws_name()[1:])-1,(0,1))
            self._load_variable()
            return
        # INS (2nd DEL): insert a blank cash flow at the current position.
        if self._worksheet == WS_CF:
            idx = self._cf_current_index()
            if idx is not None:
                self.cashflow.insert_cashflow(idx, 0.0, 1.0)

    def _second_del(self) -> None:
        if self._worksheet == WS_CF:
            i = self._cf_current_index()
            if i is not None: self.cashflow.delete_cashflow(i)
            self._load_variable()
            return
        if self._worksheet == WS_STAT and self._ws_name()[0] in "XY" and self._ws_name()[1:].isdigit():
            self.stat.delete_point(int(self._ws_name()[1:])-1)
            self._load_variable()
            return
        """DEL (2nd up): delete the last entered digit of the buffer."""
        if self._buffer and not self._result_pending:
            self._buffer = self._buffer[:-1]
            if self._buffer == "-":
                self._buffer = "-0"
        else:
            self._buffer = ""
            self._result = 0.0
            self._result_pending = False

    def _second_round(self) -> None:
        """ROUND (2nd STO): round the displayed value to the decimal setting."""
        value = self._display_value()
        self._result = engineer_round(value, self._dec)
        self._last_answer = self._result
        self._buffer = ""
        self._result_pending = True

    def _second_ans(self) -> None:
        """ANS (2nd 3): recall the last answer into the buffer."""
        self._buffer = format_value(
            self._last_answer, dec=9, comma=False, float_mode=False
        ).replace(",", "")
        self._result_pending = False

    def _second_k(self) -> None:
        """K (2nd %): retain an operation and optional percentage constant."""
        if self._k_mode:
            self._clear_constant()
        else:
            self._k_mode = True
            self._repeat = None
            self._percent_constant = None

    def _clear_constant(self) -> None:
        self._k_mode = False
        self._repeat = None
        self._percent_constant = None

    def _cf_current_index(self) -> int | None:
        name = self._ws_name()
        if name.startswith("C") and name[1:].isdigit():
            return int(name[1:]) - 1
        return None

    def _toggle_setting(self) -> None:
        if self._bgn_mode:
            self.tvm.bgn = not self.tvm.bgn
            return
        if self._format_mode:
            if self._format_index == 1: self._angle_deg = not self._angle_deg
            if self._format_index == 2: self._euro_dates = not self._euro_dates
            if self._format_index == 3: self._comma = not self._comma
            if self._format_index == 4: self._aos = not self._aos
            return
        name = self._ws_name()
        ws = self._worksheet
        if ws == WS_BOND:
            if name == "ACT/360":
                self.bond.day_count = "360" if self.bond.day_count == "ACT" else "ACT"
            elif name == "2/Y|1/Y":
                self.bond.freq = 1 if self.bond.freq == 2 else 2
        elif ws == WS_DEPR:
            methods = list(DEPR_METHODS)
            idx = methods.index(self.depr.method)
            self.depr.method = methods[(idx + 1) % len(methods)]
        elif ws == WS_STAT:
            models = list(STAT_MODELS)
            idx = models.index(self.stat.model)
            self.stat.model = models[(idx + 1) % len(models)]
        elif ws == WS_DATE:
            if name == "ACT/360":
                self._date_act = not self._date_act

    def _second_xpy(self) -> None:
        """2nd N = xP/Y: multiply the display by P/Y and show the result.

        On the real device you then press the N key to store the total number
        of payments.
        """
        value = self._buffer_value() if self._buffer else self._display_value()
        result = value * self.tvm.p_yr
        self._result = result
        self._last_answer = result
        self._buffer = ""
        self._result_pending = True

    def _second_py(self) -> None:
        """2nd I/Y = P/Y: enter P/Y editing (ENTER assigns; C/Y follows)."""
        self._worksheet = WS_TVM
        self._var_index = 5  # P/Y variable

    def _clear_worksheet(self) -> None:
        ws = self._worksheet
        if ws == WS_TVM:
            self.tvm.clear()
        elif ws == WS_AMORT:
            self._amort_p1 = 1.0
            self._amort_p2 = 1.0
        elif ws == WS_CF:
            self.cashflow.clear()
            self._cf_rate = 0.0
        elif ws == WS_BOND:
            self.bond.clear()
        elif ws == WS_DEPR:
            self.depr.clear()
        elif ws == WS_STAT:
            self.stat.clear_data()
        elif ws == WS_PCT:
            self._pct = {"old": 0.0, "new": 0.0, "ch": 0.0, "pd": 1.0}
        elif ws == WS_ICONV:
            self._iconv = {"nom": 0.0, "eff": 0.0, "cy": 1.0}
        elif ws == WS_DATE:
            self._date = {"dt1": 0.0, "dt2": 0.0, "dbd": 0.0}
        elif ws == WS_PROFIT:
            self._profit = {"cst": 0.0, "sel": 0.0, "mar": 0.0}
        elif ws == WS_BREAKEVEN:
            self._be = {"fc": 0.0, "vc": 0.0, "p": 0.0, "pft": 0.0, "q": 0.0}
        elif ws == WS_MEM:
            self.memory.clear_all()

    def _reset(self) -> None:
        self._reset_pending = self._bgn_mode = self._aos = self._euro_dates = False
        self._inverse = self._hyp_state = self._k_mode = self._second = False
        self._values = []
        self._operators = []
        self._computed = {}
        self._stat_x = self._stat_y = 0
        self._repeat = self._percent_constant = self._memory_op = self._pending_operator = None
        self._compute_pending = self._result_pending = self._expecting_operand = False
        self._date_act = True
        self.tvm.clear()
        self.cashflow.clear()
        self.bond.clear()
        self.depr = Depreciation()
        self.stat = Statistics()
        self.memory.clear_all()
        self._amort_p1 = 1.0
        self._amort_p2 = 1.0
        self._format_reset()
        self._worksheet = WS_TVM
        self._var_index = 0
        self._buffer = ""
        self._result = 0.0
        self._last_answer = 0.0
        self._pct = {"old": 0.0, "new": 0.0, "ch": 0.0, "pd": 1.0}
        self._iconv = {"nom": 0.0, "eff": 0.0, "cy": 1.0}
        self._date = {"dt1": 0.0, "dt2": 0.0, "dbd": 0.0}
        self._profit = {"cst": 0.0, "sel": 0.0, "mar": 0.0}
        self._be = {"fc": 0.0, "vc": 0.0, "p": 0.0, "pft": 0.0, "q": 0.0}

    def _format_reset(self) -> None:
        self._dec = 2
        self._float_mode = False
        self._angle_deg = True
        self._chain_mode = False
        self._comma = True
        self._format_mode = False
        self._format_entry = ""
        self._show_var = False

    # ==================================================================
    # Display
    # ==================================================================

    def _display_value(self) -> float:
        if self._buffer:
            return self._buffer_value()
        return self._result

    def _buffer_value(self) -> float:
        if not self._buffer:
            return self._result
        try:
            return float(self._buffer)
        except ValueError:
            raise CalcError("Error 5: Invalid number")

    @property
    def result(self) -> float:
        """The current displayed numeric value."""
        return self._display_value()

    def display_text(self) -> str:
        """Return the display string."""
        if self._error_msg:
            return self._error_msg
        # While the user is actively typing, show exactly what has been keyed
        # so far (no forced decimal padding or rounding), mirroring the real
        # BA II Plus. Only committed results get the configured decimals.
        if self._buffer:
            text = format_entry(self._buffer, self._comma)
            return text if self._comma else text.translate(str.maketrans(".,",",."))
        value = self._display_value()
        is_date = self._ws_name() in ("DT1", "DT2", "SDT", "RDT")
        if is_date:
            if self._euro_dates:
                value = self._swap_date(value)
            return f"{value:.4f}"
        text = format_value(value, dec=self._dec, comma=True, float_mode=self._float_mode)
        return text if self._comma else text.translate(str.maketrans(".,",",."))

    def display_state(self) -> DisplayState:
        """Return the full display state (text + indicators)."""
        error = self._error_msg
        if self._reset_pending or self._bgn_mode:
            return DisplayState(
                text="RST ?" if self._reset_pending else (
                    "BGN" if self.tvm.bgn else "END"
                ),
                varname="",
                second=self._second,
                bgn=self.tvm.bgn,
                deg=self._angle_deg,
                error=error,
                compute=False,
                enter=self._reset_pending,
            )

        if self._format_mode:
            labels = (
                self._format_entry or str(self._dec),
                "DEG" if self._angle_deg else "RAD",
                "Eur" if self._euro_dates else "US",
                "US" if self._comma else "Eur",
                "AOS" if self._aos else "Chn",
            )
            return DisplayState(
                text=labels[self._format_index],
                varname="DEC" if self._format_index == 0 else "",
                second=False,
                bgn=self.tvm.bgn,
                deg=self._angle_deg,
                error=error,
                compute=False,
                enter=False,
            )

        var = self._ws_var()
        compute = var.var_type in ("compute", "enter_or_compute")
        enter = var.var_type in ("enter", "enter_or_compute")
        return DisplayState(
            text=self._special_display() or self.display_text(),
            varname=self._ws_name() if self._show_var else "",
            second=self._second,
            bgn=self.tvm.bgn,
            deg=self._angle_deg,
            error=error,
            compute=compute,
            enter=enter,
        )

    def _refresh(self) -> None:
        """Refresh internal state after a key press.

        Auto-compute variables (DEP, RBV, BAL, PRN, INT, statistics results)
        are computed automatically when displayed, matching the real device.
        """
        try:
            var = self._ws_var()
            if var.var_type == "auto":
                self._compute_variable()
        except (CalcError, IndexError):
            pass
    @staticmethod
    def _swap_date(value):
        first = int(value)
        rest = round((value-first)*10000)
        return rest//100 + first/100 + (rest%100)/10000

    def _load_variable(self):
        self._buffer = ""
        self._show_var = self._result_pending = True
        name, ws = self._ws_name(), self._worksheet
        maps = {
            WS_TVM:dict(zip(("N","I/Y","PV","PMT","FV","P/Y","C/Y"),(self.tvm.n,self.tvm.iy,self.tvm.pv,self.tvm.pmt,self.tvm.fv,self.tvm.p_yr,self.tvm.c_yr))),
            WS_AMORT:{"P1":self._amort_p1,"P2":self._amort_p2},
            WS_PCT:dict(zip(("OLD","NEW","%CH","#PD"),(self._pct[k] for k in ("old","new","ch","pd")))),
            WS_ICONV:{"NOM":self._iconv["nom"],"EFF":self._iconv["eff"],"C/Y":self._iconv["cy"]},
            WS_DATE:{k.upper():v for k,v in self._date.items()},
            WS_PROFIT:{k.upper():v for k,v in self._profit.items()},
            WS_BREAKEVEN:{k.upper():v for k,v in self._be.items()},
            WS_BOND:{k.upper():getattr(self.bond,k) for k in ("sdt","cpn","rdt","rv","yld","pri")},
            WS_DEPR:{k.upper():getattr(self.depr,k) for k in ("lif","m01","cst","sal","yr")},
        }
        value = maps.get(ws,{}).get(name,self._computed.get((ws,name),0))
        if ws == WS_CF:
            if name == "CFo": value = self.cashflow.cf0
            elif name == "I": value = self.cashflow.rate
            elif name[0] in "CF" and name[1:].isdigit():
                i = int(name[1:])-1
                values = self.cashflow.amounts if name[0] == "C" else self.cashflow.frequencies
                value = values[i] if i < len(values) else (0 if name[0] == "C" else 1)
        if ws == WS_STAT and name[0] in "XY" and name[1:].isdigit():
            i,j = int(name[1:])-1, 0 if name[0] == "X" else 1
            value = self.stat.data[i][j] if i < len(self.stat.data) else j
        if ws == WS_STAT and name == "X'": value = self._stat_x
        if ws == WS_STAT and name == "Y'": value = self._stat_y
        if ws == WS_MEM: value = self.memory.recall(int(name[1:]))
        self._result = value
        if self._ws_var().var_type == "auto": self._compute_variable()

    def _special_display(self):
        if self._reset_pending: return "RST ?"
        if self._bgn_mode: return "BGN" if self.tvm.bgn else "END"
        if self._format_mode:
            return ["DEC " + (self._format_entry or str(self._dec)), "DEG" if self._angle_deg else "RAD", "Eur" if self._euro_dates else "US", "US" if self._comma else "Eur", "AOS" if self._aos else "Chn"][self._format_index]
        if self._ws_var().var_type == "setting":
            if self._worksheet == WS_STAT: return self.stat.model
            if self._worksheet == WS_DEPR: return self.depr.method
            if self._worksheet == WS_DATE: return "ACT" if self._date_act else "360"
            if self._worksheet == WS_BOND: return self.bond.day_count if self._ws_name() == "ACT/360" else str(self.bond.freq)+"/Y"
        return None
