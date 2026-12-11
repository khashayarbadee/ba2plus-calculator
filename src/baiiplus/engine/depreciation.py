"""Depreciation worksheet for the BA II Plus.

Implements these depreciation methods:
- SL  : Straight-line
- SYD : Sum-of-the-years'-digits
- DB  : Declining-balance (configurable rate, default 200%)
- DBX : Declining-balance with cross-over to straight-line

The calculator computes one year at a time, builds a cumulative schedule, and
rounds DEP/RBV/RDV to the display decimal places.

First-year fraction (M01): if an asset is placed in service in month M, the
first year gets (12 - M + 1)/12 of the full annual depreciation.

DB rate: r = (DB/100)/LIF. Each year DEP_r = BV_start * r, capped so that the
remaining book value never drops below SAL. For DBX, DEP is the larger of the
declining balance amount and the straight-line amount on the remaining
depreciable value.
"""

from __future__ import annotations

from dataclasses import dataclass
from baiiplus.engine.formatting import CalcError, engineer_round

METHODS = ("SL", "SYD", "DB", "DBX")


@dataclass
class Depreciation:
    """Depreciation worksheet state.

    Attributes:
        method: One of METHODS.
        db: Declining-balance percent (default 200).
        lif: Life in years.
        m01: Starting month (1-12).
        cst: Cost.
        sal: Salvage value.
        yr: Year to compute (1-based).
        dec: Decimal places for output rounding.
    """

    method: str = "SL"
    db: float = 200.0
    lif: float = 1.0
    m01: float = 1.0
    cst: float = 0.0
    sal: float = 0.0
    yr: int = 1
    dec: int = 2

    def clear(self) -> None:
        """Reset the variable values (method is retained)."""
        self.lif = 1.0
        self.m01 = 1.0
        self.cst = 0.0
        self.sal = 0.0
        self.yr = 1

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def _validate(self) -> None:
        """Raise CalcError on invalid values."""
        if self.sal > self.cst:
            raise CalcError("Error 2: SAL > CST")
        if self.lif <= 0:
            raise CalcError("Error 4: LIF must be positive")
        if self.yr <= 0:
            raise CalcError("Error 4: YR must be positive")
        if not (1 <= self.m01 <= 13):
            raise CalcError("Error 4: M01 must be 1-12")

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _first_year_factor(self) -> float:
        """Fraction of the first year the asset is in service.

        Per the guidebook: the integer part of M01 is the month placed in
        service; the decimal part is the fraction of that month already
        elapsed. The effective service time is ``13 - M01`` months, so the
        factor is ``(13 - M01) / 12``.
        """
        m01 = self.m01
        if not (1 <= m01 <= 13):
            raise CalcError("Error 4: M01 must be 1-12")
        return (13.0 - m01) / 12.0

    def _syd_denom(self) -> float:
        """Sum of the years' digits."""
        lif = int(self.lif)
        return lif * (lif + 1) / 2.0

    def compute(self) -> tuple[float, float, float]:
        """Return (DEP, RBV, RDV) for the current year."""
        self._validate()
        method = self.method
        if method not in METHODS:
            raise CalcError(f"Error 6: Unknown method {method}")

        # Build the per-year depreciation schedule, year by year.
        schedule: dict[int, float] = {}
        bv = self.cst
        dep_this = 0.0

        if method == "SL":
            sl = (self.cst - self.sal) / self.lif
            for y in range(1, self.yr + 1):
                if y == 1:
                    d = sl * self._first_year_factor()
                else:
                    d = sl
                # Never depreciate below salvage.
                d = min(d, max(0.0, bv - self.sal))
                schedule[y] = d
                bv -= d
            dep_this = schedule[self.yr]

        elif method == "SYD":
            base = self.cst - self.sal
            syd = int(self.lif) * (int(self.lif) + 1) / 2.0
            for y in range(1, self.yr + 1):
                if y == 1:
                    d = base * (self.lif / syd) * self._first_year_factor()
                else:
                    remaining = self.lif - (y - 1)
                    d = base * remaining / syd
                d = min(d, max(0.0, bv - self.sal))
                schedule[y] = d
                bv -= d
            dep_this = schedule[self.yr]

        elif method in ("DB", "DBX"):
            rate = self.db / 100.0 / self.lif
            for y in range(1, self.yr + 1):
                d = bv * rate
                d = min(d, max(0.0, bv - self.sal))
                if method == "DBX":
                    # Cross-over: DB with a "switch" to SL on the remaining
                    # depreciable value over the remaining life.
                    remaining_life = max(1.0, self.lif - (y - 1))
                    sl_rem = max(0.0, bv - self.sal) / remaining_life
                    d = max(d, sl_rem)
                    d = min(d, max(0.0, bv - self.sal))
                schedule[y] = d
                bv -= d
            dep_this = schedule[self.yr]

        else:
            raise CalcError(f"Error 6: Unsupported method {method}")

        rbv = max(0.0, self.cst - sum(schedule.values()))
        rdv = max(0.0, (self.cst - self.sal) - sum(schedule.values()))

        return (
            engineer_round(dep_this, self.dec),
            engineer_round(rbv, self.dec),
            engineer_round(rdv, self.dec),
        )
