"""Amortization worksheet for the BA II Plus.

The Amortization worksheet uses TVM values to compute a schedule:
- BAL: remaining balance after payment P2
- PRN: principal paid over payments P1..P2 (inclusive)
- INT: interest paid over payments P1..P2

The calculator uses the PMT value rounded to the current decimal format for
amortization (unlike FV in TVM which uses the unrounded value), and each
payment is split into interest = balance_before * i, principal = PMT - interest.
"""

from __future__ import annotations

import math

from baiiplus.engine.formatting import CalcError, engineer_round


class Amortization:
    """Amortization calculator built on TVM parameters.

    Attributes:
        n: Number of payments (TVM N).
        iy: Annual nominal rate (percent).
        pv: Present value (loan amount).
        pmt: Payment amount.
        p_yr: Payments per year.
        c_yr: Compounding periods per year.
        bgn: Beginning-of-period payments flag.
        p1 / p2: Payment range for the schedule.
        dec: Decimal places used to round PMT (display format).
    """

    def __init__(
        self,
        n: float = 0.0,
        iy: float = 0.0,
        pv: float = 0.0,
        pmt: float = 0.0,
        fv: float = 0.0,
        p_yr: float = 1.0,
        c_yr: float = 1.0,
        bgn: bool = False,
        p1: float = 1.0,
        p2: float = 1.0,
        dec: int = 2,
    ) -> None:
        """Initialize amortization registers."""
        self.n = float(n)
        self.iy = float(iy)
        self.pv = float(pv)
        self.pmt = float(pmt)
        self.fv = float(fv)
        self.p_yr = float(p_yr)
        self.c_yr = float(c_yr)
        self.bgn = bool(bgn)
        self.p1 = float(p1)
        self.p2 = float(p2)
        self.dec = dec

    def _per_period_rate(self) -> float:
        """Return the per-period rate as a decimal (same conversion as TVM)."""
        if self.c_yr <= 0 or self.p_yr <= 0:
            raise CalcError("Error 4: P/Y or C/Y must be positive")
        iy = self.iy / 100.0
        base = 1.0 + iy / self.c_yr
        return base ** (self.c_yr / self.p_yr) - 1.0

    def _rounded_pmt(self) -> float:
        """PMT rounded to the display decimal places (used for amortization)."""
        return engineer_round(self.pmt, self.dec)

    def compute(self) -> tuple[float, float, float]:
        """Compute (BAL, PRN, INT) for the current P1..P2 range.

        Returns:
            Triple (balance_after_p2, principal_paid_p1_to_p2,
            interest_paid_p1_to_p2).

        Raises:
            CalcError: If P2 < P1 or the loan parameters are invalid.
        """
        p1 = int(round(self.p1))
        p2 = int(round(self.p2))
        if p2 < p1:
            raise CalcError("Error 2: P2 must be >= P1")
        if not (1 <= p2 <= 9999) or not (1 <= p1 <= 9999):
            raise CalcError("Error 4: P1/P2 out of range")

        i = self._per_period_rate()
        pmt = self._rounded_pmt()
        balance = self.pv
        total_prn = 0.0
        total_int = 0.0

        for k in range(1, p2 + 1):
            interest = balance * i
            # For the standard convention PMT is negative and balance positive;
            # the payment reduces the balance by (|PMT| - interest).
            principal_reducing = -pmt - interest
            balance -= principal_reducing
            if k >= p1:
                total_prn += principal_reducing
                total_int += interest

        # The BA II Plus reports PRN and INT with the sign of PMT (negative
        # for outflows). We mirror that here: report them as -total.
        bal = engineer_round(balance, self.dec)
        prn = engineer_round(-total_prn, self.dec)
        int_ = engineer_round(-total_int, self.dec)
        return bal, prn, int_

    def advance(self) -> None:
        """Advance P1/P2 by one range (for the auto-schedule feature)."""
        span = int(round(self.p2 - self.p1 + 1))
        self.p1 = self.p2 + 1
        self.p2 = self.p1 + span - 1