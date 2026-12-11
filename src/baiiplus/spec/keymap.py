"""KEYMAP specification for the BA II Plus calculator.

This module is the single source of truth for the physical key layout.
Every key on the TI BA II Plus is described by a :class:`KeySpec` with its
grid position (row, col), primary label, second-function label (printed above
the key, in yellow on the real device), its kind, and the action token the
state machine understands.

Layout reference: TI BA II Plus guidebook (2011-2021 edition), "Overview of
Calculator Operations" chapter. The physical device has a 6-key top row and a
5-column keypad below it.

Rows are numbered top-to-bottom starting at 0; columns left-to-right starting
at 0. The top row has 6 keys (ON/OFF, 2nd, CPT, ENTER, up, down); all other
rows have 5 keys.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

KeyKind = Literal[
    "power",        # ON/OFF
    "shift",        # 2nd
    "compute",      # CPT
    "enter",        # ENTER
    "nav",          # up/down arrows
    "clear",        # CE|C
    "digit",        # 0-9
    "decimal",      # .
    "sign",         # +/-
    "operator",     # + - x / y^x
    "equals",       # =
    "paren",        # ( )
    "percent",      # %
    "function",     # 1/x x^2 sqrt ln log sin cos tan x! nCr nPr
    "tvm",          # N I/Y PV PMT FV
    "worksheet",    # CF NPV IRR STO RCL and 2nd-worksheet keys
    "memory",       # STO/RCL memory ops
    "none",         # no-op keys (menu, arrow)
]


@dataclass(frozen=True)
class KeySpec:
    """Description of a single physical key.

    Attributes:
        id: Unique machine-readable identifier (used by the state machine and
            keyboard handler).
        row: Grid row (0 = top).
        col: Grid column (0 = left).
        label: Primary function label printed on the key.
        label_2nd: Second-function label printed above the key, or None.
        kind: Key category (see :data:`KeyKind`).
        action: Action token consumed by the state machine.
        height: Optional row span for keys tall than one cell (e.g. "=").
    """

    id: str
    row: int
    col: int
    label: str
    label_2nd: str | None
    kind: KeyKind
    action: str
    height: int = 1


def _k(
    id: str,
    row: int,
    col: int,
    label: str,
    label_2nd: str | None,
    kind: KeyKind,
    action: str,
    height: int = 1,
) -> KeySpec:
    """Convenience constructor for :class:`KeySpec`."""
    return KeySpec(id, row, col, label, label_2nd, kind, action, height)


# ---------------------------------------------------------------------------
# Pixel geometry (design coordinates for the 360x780 portrait app).
#
# The calculator body spans y=137..738; buttons are placed absolutely. Each
# normal key is 60x40 with 12 px between keys; column x-origins: 6, 78, 150,
# 222, 294. Normal row y-origins: 163, 229, 295, 361, 427, 493, 559, 625, 691.
# The "=" key is 106 px tall spanning rows 7 and 8.
# ---------------------------------------------------------------------------
DESIGN_W = 360.0
DESIGN_H = 780.0
BUTTON_W = 60.0
BUTTON_H = 40.0
EQUALS_H = 106.0
COL_X = (6.0, 78.0, 150.0, 222.0, 294.0)
ROW_Y = (163.0, 229.0, 295.0, 361.0, 427.0, 493.0, 559.0, 625.0, 691.0)


# ---------------------------------------------------------------------------
# KEYMAP
#
# The BA II Plus Professional app layout (5 columns x 9 rows + tall "="):
#
#   Row 0:  CPT/QUIT   ENTER/SET   up/DEL   down/INS   menu
#   Row 1:  2ND         CF          NPV       IRR        ->
#   Row 2:  N/xP/Y      I/Y/P/Y     PV/AMORT  PMT/BGN    FV/CLR TVM
#   Row 3:  %/K         sqrt        x^2       1/x        / /RAND
#   Row 4:  INV/HYP     (/SIN       )/COS     y^x/TAN    x /x!
#   Row 5:  LN/e^x      7/DATA      8/STAT    9/BOND     -/nPr
#   Row 6:  STO/ROUND   4/DEPR      5/%CHG    6/BRKEVN   +/nCr
#   Row 7:  RCL/DATE    1/ICONV     2/PROFIT  3/ANS      = (tall)
#   Row 8:  CE|C/CLRWK  0/MEM       ./FORMAT   +/-/RESET  (continued)
# ---------------------------------------------------------------------------

KEYMAP: list[KeySpec] = [
    # --- Row 0 ---
    _k("cpt", 0, 0, "CPT", "QUIT", "compute", "cpt"),
    _k("enter", 0, 1, "ENTER", "SET", "enter", "enter"),
    _k("up", 0, 2, "↑", "DEL", "nav", "up"),
    _k("down", 0, 3, "↓", "INS", "nav", "down"),
    _k("menu", 0, 4, "≡", None, "none", "menu"),

    # --- Row 1 ---
    _k("2nd", 1, 0, "2ND", None, "shift", "2nd"),
    _k("cf", 1, 1, "CF", None, "worksheet", "cf"),
    _k("npv", 1, 2, "NPV", None, "worksheet", "npv"),
    _k("irr", 1, 3, "IRR", None, "worksheet", "irr"),
    _k("right", 1, 4, "→", None, "nav", "down"),

    # --- Row 2 ---
    _k("n", 2, 0, "N", "xP/Y", "tvm", "n"),
    _k("iy", 2, 1, "I/Y", "P/Y", "tvm", "iy"),
    _k("pv", 2, 2, "PV", "AMORT", "tvm", "pv"),
    _k("pmt", 2, 3, "PMT", "BGN", "tvm", "pmt"),
    _k("fv", 2, 4, "FV", "CLR TVM", "tvm", "fv"),

    # --- Row 3 ---
    _k("percent", 3, 0, "%", "K", "percent", "percent"),
    _k("sqrt", 3, 1, "√x", None, "function", "sqrt"),
    _k("sqr", 3, 2, "x²", None, "function", "sqr"),
    _k("inv", 3, 3, "1/x", None, "function", "inv"),
    _k("div", 3, 4, "÷", "RAND", "operator", "div"),

    # --- Row 4 ---
    _k("invh", 4, 0, "INV", "HYP", "function", "inv"),
    _k("lparen", 4, 1, "(", "SIN", "paren", "lparen"),
    _k("rparen", 4, 2, ")", "COS", "paren", "rparen"),
    _k("yx", 4, 3, "yˣ", "TAN", "operator", "yx"),
    _k("mul", 4, 4, "x", "x!", "operator", "mul"),

    # --- Row 5 ---
    _k("ln", 5, 0, "LN", "eˣ", "function", "ln"),
    _k("7", 5, 1, "7", "DATA", "digit", "7"),
    _k("8", 5, 2, "8", "STAT", "digit", "8"),
    _k("9", 5, 3, "9", "BOND", "digit", "9"),
    _k("sub", 5, 4, "−", "nPr", "operator", "sub"),

    # --- Row 6 ---
    _k("sto", 6, 0, "STO", "ROUND", "memory", "sto"),
    _k("4", 6, 1, "4", "DEPR", "digit", "4"),
    _k("5", 6, 2, "5", "%Δ", "digit", "5"),
    _k("6", 6, 3, "6", "BRKEVN", "digit", "6"),
    _k("add", 6, 4, "+", "nCr", "operator", "add"),

    # --- Row 7 ---
    _k("rcl", 7, 0, "RCL", "DATE", "memory", "rcl"),
    _k("1", 7, 1, "1", "ICONV", "digit", "1"),
    _k("2", 7, 2, "2", "PROFIT", "digit", "2"),
    _k("3", 7, 3, "3", "ANS", "digit", "3"),
    _k("equals", 7, 4, "=", None, "equals", "equals", height=2),

    # --- Row 8 ---
    _k("cec", 8, 0, "CE|C", "CLR WORK", "clear", "cec"),
    _k("0", 8, 1, "0", "MEM", "digit", "0"),
    _k("decimal", 8, 2, ".", "FORMAT", "decimal", "decimal"),
    _k("sign", 8, 3, "+/−", "RESET", "sign", "sign"),
]

# ---------------------------------------------------------------------------
# 2nd-function actions (accessed via 2nd + a key)
#
# Maps key id -> action token. The yellow labels printed above the keys are
# the second functions; the state machine resolves them when 2nd is active.
# ---------------------------------------------------------------------------

SECOND_FUNCTIONS: dict[str, str] = {
    "cpt": "quit",          # 2nd CPT = QUIT (exit worksheet)
    "enter": "set",         # 2nd ENTER = SET (toggle setting)
    "up": "del",            # 2nd up = DEL (delete last digit)
    "down": "ins",          # 2nd down = INS (insert)
    "n": "xpy",             # 2nd N = xP/Y (payment multiplier)
    "iy": "py",             # 2nd I/Y = P/Y (payments per year)
    "pv": "amort",          # 2nd PV = AMORT
    "pmt": "bgn",           # 2nd PMT = BGN
    "fv": "clr_tvm",        # 2nd FV = CLR TVM
    "percent": "k",         # 2nd % = K (constant)
    "div": "rand",          # 2nd / = RAND (random)
    "invh": "hyp",          # 2nd INV = HYP (hyperbolic mode)
    "lparen": "sin",        # 2nd ( = SIN
    "rparen": "cos",        # 2nd ) = COS
    "yx": "tan",            # 2nd y^x = TAN
    "mul": "fact",          # 2nd x = x! (factorial)
    "ln": "exp",            # 2nd LN = e^x
    "7": "stat",            # 2nd 7 = DATA (statistics data entry)
    "8": "stat",            # 2nd 8 = STAT
    "9": "bond",            # 2nd 9 = BOND
    "sub": "npr",           # 2nd - = nPr
    "sto": "round",         # 2nd STO = ROUND
    "4": "depr",            # 2nd 4 = DEPR (depreciation)
    "5": "delta",           # 2nd 5 = %CHG (percent change)
    "6": "breakeven",       # 2nd 6 = BRKEVN (breakeven)
    "add": "ncr",           # 2nd + = nCr
    "rcl": "date",          # 2nd RCL = DATE
    "1": "iconv",           # 2nd 1 = ICONV (interest conversion)
    "2": "profit",          # 2nd 2 = PROFIT (profit margin)
    "3": "ans",             # 2nd 3 = ANS (last answer)
    "cec": "clr_work",      # 2nd CE|C = CLR WORK
    "0": "mem",             # 2nd 0 = MEM (memory)
    "decimal": "format",    # 2nd . = FORMAT
    "sign": "reset",        # 2nd +/- = RESET
}


def key_by_id(key_id: str) -> KeySpec:
    """Return the :class:`KeySpec` for a key id.

    Args:
        key_id: The unique key identifier (also accepts "." as shorthand for
            the decimal key).

    Returns:
        The matching :class:`KeySpec`.

    Raises:
        KeyError: If no key has the given id.
    """
    if key_id == ".":
        key_id = "decimal"
    for key in KEYMAP:
        if key.id == key_id:
            return key
    raise KeyError(f"Unknown key id: {key_id}")


def validate_keymap() -> list[str]:
    """Validate the keymap and return a list of problems (empty if valid).

    Checks:
    - unique ids
    - unique (row, col) positions
    - non-empty labels
    - every key id referenced in SECOND_FUNCTIONS exists

    Returns:
        List of human-readable validation problems.
    """
    problems: list[str] = []
    ids: set[str] = set()
    positions: set[tuple[int, int]] = set()

    for key in KEYMAP:
        if key.id in ids:
            problems.append(f"duplicate key id: {key.id}")
        ids.add(key.id)

        pos = (key.row, key.col)
        if pos in positions:
            problems.append(f"duplicate position {pos} for key {key.id}")
        positions.add(pos)

        if not key.label:
            problems.append(f"empty label for key {key.id}")

    for key_id in SECOND_FUNCTIONS:
        if key_id not in ids:
            problems.append(f"second function references unknown key: {key_id}")

    return problems


def key_count() -> int:
    """Return the number of keys in the keymap."""
    return len(KEYMAP)


def grid_size() -> tuple[int, int]:
    """Return the (rows, cols) of the keypad grid."""
    rows = max(k.row for k in KEYMAP) + 1
    cols = max(k.col for k in KEYMAP) + 1
    return rows, cols