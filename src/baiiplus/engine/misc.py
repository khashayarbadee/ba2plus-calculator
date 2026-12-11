"""Interest conversion (IConv), Date, Percent change, and Profit/Breakeven
worksheets for the BA II Plus.

Interest Conversion:
    EFF = (1 + NOM/(100*C/Y))^(C/Y) - 1   (as a percentage)
    NOM = ((1 + EFF/100)^(1/C/Y) - 1) * 100 * C/Y

Date worksheet:
    DBD = days between DT1 and DT2 (ACT or 360 day count)

Percent Change / Compound Interest:
    %CH = (NEW - OLD) / OLD * 100
    NEW = OLD * (1 + %CH/100)^#PD
    OLD = NEW / (1 + %CH/100)^#PD

Profit Margin:
    MAR = (SEL - CST) / SEL * 100
    SEL = CST / (1 - MAR/100)
    CST = SEL * (1 - MAR/100)

Breakeven:
    PFT = P*Q - FC - VC*Q
    Q   = (FC + PFT) / (P - VC)
    P   = (FC + PFT + VC*Q) / Q
    FC  = P*Q - VC*Q - PFT
    VC  = (P*Q - FC - PFT) / Q
"""

from __future__ import annotations

import math
from datetime import date

from baiiplus.engine.formatting import CalcError


# ---------------------------------------------------------------------------
# Interest Conversion
# ---------------------------------------------------------------------------

def eff_from_nom(nom: float, c_yr: float) -> float:
    """Convert a nominal rate to the annual effective rate (percent).

    Args:
        nom: Nominal annual rate (percent).
        c_yr: Compounding periods per year.

    Returns:
        Effective annual rate (percent).
    """
    if c_yr <= 0:
        raise CalcError("Error 4: C/Y must be positive")
    return ((1.0 + nom / 100.0 / c_yr) ** c_yr - 1.0) * 100.0


def nom_from_eff(eff: float, c_yr: float) -> float:
    """Convert an annual effective rate to the nominal rate (percent).

    Args:
        eff: Effective annual rate (percent).
        c_yr: Compounding periods per year.

    Returns:
        Nominal annual rate (percent).
    """
    if c_yr <= 0:
        raise CalcError("Error 4: C/Y must be positive")
    return ((1.0 + eff / 100.0) ** (1.0 / c_yr) - 1.0) * 100.0 * c_yr


# ---------------------------------------------------------------------------
# Date worksheet
# ---------------------------------------------------------------------------

def parse_date_float(value: float) -> date:
    """Parse a mm.ddyy float into a date (same convention as the Bond ws)."""
    from baiiplus.engine.bond import Bond

    return Bond.date_from_float(value)


def days_act(start: date, end: date) -> int:
    """Actual days between two dates."""
    return (end - start).days


def days_360(start: date, end: date) -> int:
    """30/360 day count between two dates."""
    d1, d2 = start.day, end.day
    m1, m2 = start.month, end.month
    y1, y2 = start.year, end.year
    if d1 == 31:
        d1 = 30
    if d2 == 31 and d1 == 30:
        d2 = 30
    return (y2 - y1) * 360 + (m2 - m1) * 30 + (d2 - d1)


def days_between(dt1: float, dt2: float, method: str = "ACT") -> int:
    """Days between two mm.ddyy float dates.

    Args:
        dt1: First date (mm.ddyy).
        dt2: Second date (mm.ddyy).
        method: 'ACT' or '360'.

    Returns:
        Number of days.
    """
    d1 = parse_date_float(dt1)
    d2 = parse_date_float(dt2)
    if method == "360":
        return days_360(d1, d2)
    return days_act(d1, d2)


def add_days(dt: float, days: int) -> date:
    """Return the date ``days`` after ``dt`` (ACT method)."""
    d = parse_date_float(dt)
    return date.fromordinal(d.toordinal() + days)


# ---------------------------------------------------------------------------
# Percent Change / Compound Interest
# ---------------------------------------------------------------------------

def percent_change(old: float, new: float) -> float:
    """Percent change from OLD to NEW (percent)."""
    if old == 0:
        raise CalcError("Error 5: OLD cannot be zero")
    return (new - old) / old * 100.0


def new_from_change(old: float, pct: float, periods: float = 1.0) -> float:
    """NEW = OLD * (1 + %CH/100)^#PD."""
    return old * (1.0 + pct / 100.0) ** periods


def old_from_change(new: float, pct: float, periods: float = 1.0) -> float:
    """OLD = NEW / (1 + %CH/100)^#PD."""
    return new / (1.0 + pct / 100.0) ** periods


def periods_from_change(old: float, new: float, pct: float) -> float:
    """#PD = ln(NEW/OLD) / ln(1 + %CH/100)."""
    if old <= 0 or new <= 0:
        raise CalcError("Error 5: OLD and NEW must be positive")
    if pct <= -100:
        raise CalcError("Error 5: %CH must be > -100")
    return math.log(new / old) / math.log(1.0 + pct / 100.0)


# ---------------------------------------------------------------------------
# Profit Margin
# ---------------------------------------------------------------------------

def margin(cst: float, sel: float) -> float:
    """Gross profit margin (percent of selling price)."""
    if sel == 0:
        raise CalcError("Error 5: SEL cannot be zero")
    return (sel - cst) / sel * 100.0


def cost_from_margin(sel: float, mar: float) -> float:
    """CST = SEL * (1 - MAR/100)."""
    return sel * (1.0 - mar / 100.0)


def sell_from_margin(cst: float, mar: float) -> float:
    """SEL = CST / (1 - MAR/100)."""
    if mar >= 100:
        raise CalcError("Error 5: MAR must be < 100")
    return cst / (1.0 - mar / 100.0)


# ---------------------------------------------------------------------------
# Breakeven
# ---------------------------------------------------------------------------

def profit(p: float, q: float, fc: float, vc: float) -> float:
    """PFT = P*Q - FC - VC*Q."""
    return p * q - fc - vc * q


def quantity(p: float, fc: float, vc: float, pft: float) -> float:
    """Q = (FC + PFT) / (P - VC)."""
    if p == vc:
        raise CalcError("Error 5: P must differ from VC")
    return (fc + pft) / (p - vc)


def price(fc: float, vc: float, q: float, pft: float) -> float:
    """P = (FC + PFT + VC*Q) / Q."""
    if q == 0:
        raise CalcError("Error 5: Q cannot be zero")
    return (fc + pft + vc * q) / q


def fixed_cost(p: float, q: float, vc: float, pft: float) -> float:
    """FC = P*Q - VC*Q - PFT."""
    return p * q - vc * q - pft


def variable_cost(p: float, q: float, fc: float, pft: float) -> float:
    """VC = (P*Q - FC - PFT) / Q."""
    if q == 0:
        raise CalcError("Error 5: Q cannot be zero")
    return (p * q - fc - pft) / q