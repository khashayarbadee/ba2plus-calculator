"""Worksheet and function specification for the BA II Plus calculator.

This module enumerates every worksheet, its variables, and the order in which
variables are stepped through with the up/down arrows and ENTER key. It is the
single source of truth for the state machine's worksheet navigation.

Reference: TI BA II Plus guidebook (2011-2021 edition).
"""

from __future__ import annotations

from dataclasses import dataclass, field

# Variable types (see guidebook "Types of Worksheet Variables")
ENTER_ONLY = "enter"            # must be entered, cannot be computed
COMPUTE_ONLY = "compute"        # cannot be entered, computed with CPT
AUTO_COMPUTE = "auto"           # computed automatically when displayed
ENTER_OR_COMPUTE = "enter_or_compute"
SETTING = "setting"             # a setting toggled with 2nd SET


@dataclass(frozen=True)
class WorksheetVar:
    """A single variable in a worksheet.

    Attributes:
        name: Display label (e.g. "N", "I/Y", "CFo").
        var_type: One of the variable type constants above.
        default: Default value.
        settings: Optional list of setting options (for SETTING vars).
    """

    name: str
    var_type: str = ENTER_OR_COMPUTE
    default: float = 0.0
    settings: tuple[str, ...] = ()


@dataclass(frozen=True)
class WorksheetSpec:
    """A worksheet definition.

    Attributes:
        name: Worksheet name (e.g. "TVM").
        access_key: The key id used to access the worksheet.
        vars: Ordered list of variables (navigation order).
    """

    name: str
    access_key: str
    vars: tuple[WorksheetVar, ...] = field(default_factory=tuple)


# ---------------------------------------------------------------------------
# TVM worksheet (accessed via the TVM keys N, I/Y, PV, PMT, FV)
# ---------------------------------------------------------------------------
TVM_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("N", ENTER_OR_COMPUTE),
    WorksheetVar("I/Y", ENTER_OR_COMPUTE),
    WorksheetVar("PV", ENTER_OR_COMPUTE),
    WorksheetVar("PMT", ENTER_OR_COMPUTE),
    WorksheetVar("FV", ENTER_OR_COMPUTE),
    WorksheetVar("P/Y", ENTER_ONLY, 1.0),
    WorksheetVar("C/Y", ENTER_ONLY, 1.0),
)

# ---------------------------------------------------------------------------
# Amortization worksheet (2nd PV)
# ---------------------------------------------------------------------------
AMORT_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("P1", ENTER_ONLY, 1.0),
    WorksheetVar("P2", ENTER_ONLY, 1.0),
    WorksheetVar("BAL", AUTO_COMPUTE),
    WorksheetVar("PRN", AUTO_COMPUTE),
    WorksheetVar("INT", AUTO_COMPUTE),
)

# ---------------------------------------------------------------------------
# Cash Flow worksheet (CF key)
# ---------------------------------------------------------------------------
CASHFLOW_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("CFo", ENTER_ONLY),
    WorksheetVar("C01", ENTER_ONLY),
    WorksheetVar("F01", ENTER_ONLY, 1.0),
    WorksheetVar("C02", ENTER_ONLY),
    WorksheetVar("F02", ENTER_ONLY, 1.0),
    WorksheetVar("C03", ENTER_ONLY),
    WorksheetVar("F03", ENTER_ONLY, 1.0),
    WorksheetVar("C04", ENTER_ONLY),
    WorksheetVar("F04", ENTER_ONLY, 1.0),
    WorksheetVar("C05", ENTER_ONLY),
    WorksheetVar("F05", ENTER_ONLY, 1.0),
    WorksheetVar("C06", ENTER_ONLY),
    WorksheetVar("F06", ENTER_ONLY, 1.0),
    WorksheetVar("C07", ENTER_ONLY),
    WorksheetVar("F07", ENTER_ONLY, 1.0),
    WorksheetVar("C08", ENTER_ONLY),
    WorksheetVar("F08", ENTER_ONLY, 1.0),
    WorksheetVar("C09", ENTER_ONLY),
    WorksheetVar("F09", ENTER_ONLY, 1.0),
    WorksheetVar("C10", ENTER_ONLY),
    WorksheetVar("F10", ENTER_ONLY, 1.0),
    WorksheetVar("C11", ENTER_ONLY),
    WorksheetVar("F11", ENTER_ONLY, 1.0),
    WorksheetVar("C12", ENTER_ONLY),
    WorksheetVar("F12", ENTER_ONLY, 1.0),
    WorksheetVar("C13", ENTER_ONLY),
    WorksheetVar("F13", ENTER_ONLY, 1.0),
    WorksheetVar("C14", ENTER_ONLY),
    WorksheetVar("F14", ENTER_ONLY, 1.0),
    WorksheetVar("C15", ENTER_ONLY),
    WorksheetVar("F15", ENTER_ONLY, 1.0),
    WorksheetVar("C16", ENTER_ONLY),
    WorksheetVar("F16", ENTER_ONLY, 1.0),
    WorksheetVar("C17", ENTER_ONLY),
    WorksheetVar("F17", ENTER_ONLY, 1.0),
    WorksheetVar("C18", ENTER_ONLY),
    WorksheetVar("F18", ENTER_ONLY, 1.0),
    WorksheetVar("C19", ENTER_ONLY),
    WorksheetVar("F19", ENTER_ONLY, 1.0),
    WorksheetVar("C20", ENTER_ONLY),
    WorksheetVar("F20", ENTER_ONLY, 1.0),
    WorksheetVar("C21", ENTER_ONLY),
    WorksheetVar("F21", ENTER_ONLY, 1.0),
    WorksheetVar("C22", ENTER_ONLY),
    WorksheetVar("F22", ENTER_ONLY, 1.0),
    WorksheetVar("C23", ENTER_ONLY),
    WorksheetVar("F23", ENTER_ONLY, 1.0),
    WorksheetVar("C24", ENTER_ONLY),
    WorksheetVar("F24", ENTER_ONLY, 1.0),
    WorksheetVar("I", ENTER_ONLY),          # discount rate
    WorksheetVar("NPV", COMPUTE_ONLY),
    WorksheetVar("IRR", COMPUTE_ONLY),
)

# ---------------------------------------------------------------------------
# Bond worksheet (2nd sqrt)
# ---------------------------------------------------------------------------
BOND_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("SDT", ENTER_ONLY, 0.0),   # settlement date (mm.ddyy)
    WorksheetVar("CPN", ENTER_ONLY),
    WorksheetVar("RDT", ENTER_ONLY, 0.0),   # redemption date
    WorksheetVar("RV", ENTER_ONLY, 100.0),
    WorksheetVar("ACT/360", SETTING, 0.0, ("ACT", "360")),
    WorksheetVar("2/Y|1/Y", SETTING, 0.0, ("2/Y", "1/Y")),
    WorksheetVar("YLD", ENTER_OR_COMPUTE),
    WorksheetVar("PRI", ENTER_OR_COMPUTE),
    WorksheetVar("AI", AUTO_COMPUTE),
)

# ---------------------------------------------------------------------------
# Depreciation worksheet (2nd 1/x)
# ---------------------------------------------------------------------------
DEPR_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("SL", SETTING, 0.0, ("SL", "SYD", "DB", "DBX")),
    WorksheetVar("LIF", ENTER_ONLY, 1.0),
    WorksheetVar("M01", ENTER_ONLY, 1.0),
    WorksheetVar("CST", ENTER_ONLY),
    WorksheetVar("SAL", ENTER_ONLY),
    WorksheetVar("YR", ENTER_ONLY, 1.0),
    WorksheetVar("DEP", AUTO_COMPUTE),
    WorksheetVar("RBV", AUTO_COMPUTE),
    WorksheetVar("RDV", AUTO_COMPUTE),
)

# ---------------------------------------------------------------------------
# Statistics worksheet (2nd x^2)
# ---------------------------------------------------------------------------
STAT_DATA_VARS: tuple[WorksheetVar, ...] = tuple(
    variable
    for index in range(1, 51)
    for variable in (
        WorksheetVar(f"X{index:02d}", ENTER_ONLY),
        WorksheetVar(f"Y{index:02d}", ENTER_ONLY, 1.0),
    )
)

STAT_VARS: tuple[WorksheetVar, ...] = STAT_DATA_VARS + (
    WorksheetVar("LIN", SETTING, 0.0, ("LIN", "Ln", "EXP", "PWR", "1-V")),
    WorksheetVar("n", AUTO_COMPUTE),
    WorksheetVar("x̄", AUTO_COMPUTE),
    WorksheetVar("Sx", AUTO_COMPUTE),
    WorksheetVar("σx", AUTO_COMPUTE),
    WorksheetVar("ȳ", AUTO_COMPUTE),
    WorksheetVar("Sy", AUTO_COMPUTE),
    WorksheetVar("σy", AUTO_COMPUTE),
    WorksheetVar("a", AUTO_COMPUTE),
    WorksheetVar("b", AUTO_COMPUTE),
    WorksheetVar("r", AUTO_COMPUTE),
    WorksheetVar("X'", ENTER_OR_COMPUTE),
    WorksheetVar("Y'", ENTER_OR_COMPUTE),
    WorksheetVar("ΣX", AUTO_COMPUTE),
    WorksheetVar("ΣX²", AUTO_COMPUTE),
    WorksheetVar("ΣY", AUTO_COMPUTE),
    WorksheetVar("ΣY²", AUTO_COMPUTE),
    WorksheetVar("ΣXY", AUTO_COMPUTE),
)

# ---------------------------------------------------------------------------
# Percent Change / Compound Interest worksheet (2nd nPr)
# ---------------------------------------------------------------------------
PCT_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("OLD", ENTER_OR_COMPUTE),
    WorksheetVar("NEW", ENTER_OR_COMPUTE),
    WorksheetVar("%CH", ENTER_OR_COMPUTE),
    WorksheetVar("#PD", ENTER_OR_COMPUTE, 1.0),
)

# ---------------------------------------------------------------------------
# Interest Conversion worksheet (2nd LN)
# ---------------------------------------------------------------------------
ICONV_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("NOM", ENTER_OR_COMPUTE),
    WorksheetVar("EFF", ENTER_OR_COMPUTE),
    WorksheetVar("C/Y", ENTER_ONLY, 1.0),
)

# ---------------------------------------------------------------------------
# Date worksheet (2nd nCr)
# ---------------------------------------------------------------------------
DATE_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("DT1", ENTER_OR_COMPUTE, 0.0),
    WorksheetVar("DT2", ENTER_OR_COMPUTE, 0.0),
    WorksheetVar("DBD", ENTER_OR_COMPUTE),
    WorksheetVar("ACT/360", SETTING, 0.0, ("ACT", "360")),
)

# ---------------------------------------------------------------------------
# Profit Margin worksheet (2nd %)
# ---------------------------------------------------------------------------
PROFIT_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("CST", ENTER_OR_COMPUTE),
    WorksheetVar("SEL", ENTER_OR_COMPUTE),
    WorksheetVar("MAR", ENTER_OR_COMPUTE),
)

# ---------------------------------------------------------------------------
# Breakeven worksheet (2nd y^x)
# ---------------------------------------------------------------------------
BREAKEVEN_VARS: tuple[WorksheetVar, ...] = (
    WorksheetVar("FC", ENTER_OR_COMPUTE),
    WorksheetVar("VC", ENTER_OR_COMPUTE),
    WorksheetVar("P", ENTER_OR_COMPUTE),
    WorksheetVar("PFT", ENTER_OR_COMPUTE),
    WorksheetVar("Q", ENTER_OR_COMPUTE),
)

# ---------------------------------------------------------------------------
# Memory worksheet (2nd RCL)
# ---------------------------------------------------------------------------
MEMORY_VARS: tuple[WorksheetVar, ...] = tuple(
    WorksheetVar(f"M{i}", ENTER_ONLY) for i in range(10)
)

# ---------------------------------------------------------------------------
# All worksheets
# ---------------------------------------------------------------------------
WORKSHEETS: dict[str, WorksheetSpec] = {
    "tvm": WorksheetSpec("TVM", "tvm", TVM_VARS),
    "amort": WorksheetSpec("Amortization", "amort", AMORT_VARS),
    "cashflow": WorksheetSpec("Cash Flow", "cashflow", CASHFLOW_VARS),
    "bond": WorksheetSpec("Bond", "bond", BOND_VARS),
    "depr": WorksheetSpec("Depreciation", "depr", DEPR_VARS),
    "stat": WorksheetSpec("Statistics", "stat", STAT_VARS),
    "pct": WorksheetSpec("Percent Change", "pct", PCT_VARS),
    "iconv": WorksheetSpec("Interest Conversion", "iconv", ICONV_VARS),
    "date": WorksheetSpec("Date", "date", DATE_VARS),
    "profit": WorksheetSpec("Profit Margin", "profit", PROFIT_VARS),
    "breakeven": WorksheetSpec("Breakeven", "breakeven", BREAKEVEN_VARS),
    "memory": WorksheetSpec("Memory", "memory", MEMORY_VARS),
}


def worksheet_names() -> list[str]:
    """Return the names of all worksheets."""
    return [ws.name for ws in WORKSHEETS.values()]


def validate_worksheets() -> list[str]:
    """Validate the worksheet specs and return a list of problems.

    Returns:
        List of human-readable validation problems (empty if valid).
    """
    problems: list[str] = []
    for key, ws in WORKSHEETS.items():
        if not ws.name:
            problems.append(f"worksheet {key} has empty name")
        if not ws.vars:
            problems.append(f"worksheet {key} has no variables")
        names = [v.name for v in ws.vars]
        if len(names) != len(set(names)):
            problems.append(f"worksheet {key} has duplicate variable names")
    return problems
