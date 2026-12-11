"""Cash Flow worksheet: NPV and IRR for the BA II Plus.

The Cash Flow worksheet holds an initial cash flow (CF0) plus up to 24
subsequent cash flows (C01-C24), each with a frequency (F01-F24).

Net present value (NPV):
    NPV = CF0 + sum_j CF_j * (1+i)^-(sum of previous frequencies)  ... per period

The guidebook formula:
    NPV = CF0 + sum over j of [ CF_j / (1+i)^(cumulative periods before j) ]
    with each CF_j repeated F_j times at successive periods.

IRR is the rate i (as a percentage) that makes NPV = 0.
"""

from __future__ import annotations

import math

from baiiplus.engine.formatting import CalcError

MAX_CASHFLOWS = 24


class CashFlow:
    """The cash flow worksheet.

    Attributes:
        cf0: Initial cash flow.
        amounts: List of subsequent cash flow amounts (C01..).
        frequencies: List of frequencies (F01..) aligned with amounts.
        rate: Discount rate (I) as a percentage.
    """

    def __init__(self) -> None:
        """Initialize an empty cash flow set."""
        self.cf0: float = 0.0
        self.amounts: list[float] = []
        self.frequencies: list[float] = []
        self.rate: float = 0.0

    def clear(self) -> None:
        """Reset all cash flow data."""
        self.cf0 = 0.0
        self.amounts = []
        self.frequencies = []
        self.rate = 0.0

    def set_cf0(self, value: float) -> None:
        """Set the initial cash flow."""
        self.cf0 = float(value)

    def add_cashflow(self, amount: float, frequency: float = 1.0) -> None:
        """Append a cash flow amount and its frequency.

        Args:
            amount: The cash flow value (Cnn).
            frequency: How many consecutive periods it repeats (Fnn).

        Raises:
            CalcError: If frequency is out of range or too many cash flows.
        """
        if len(self.amounts) >= MAX_CASHFLOWS:
            raise CalcError("Error 3: Too many cash flows")
        if not (0.5 <= frequency <= 9999):
            raise CalcError("Error 4: Frequency out of range")
        self.amounts.append(float(amount))
        self.frequencies.append(float(frequency))

    def set_cashflow(self, index: int, amount: float, frequency: float | None = None) -> None:
        """Set an existing cash flow amount (and optionally frequency).

        Args:
            index: 0-based index into the cash flow lists.
            amount: New cash flow value.
            frequency: Optional new frequency.
        """
        self.amounts[index] = float(amount)
        if frequency is not None:
            self.frequencies[index] = float(frequency)

    def insert_cashflow(self, index: int, amount: float, frequency: float = 1.0) -> None:
        """Insert a cash flow at the given position.

        Args:
            index: 0-based insertion position.
            amount: Cash flow value.
            frequency: Frequency.
        """
        if len(self.amounts) >= MAX_CASHFLOWS:
            raise CalcError("Error 3: Too many cash flows")
        self.amounts.insert(index, float(amount))
        self.frequencies.insert(index, float(frequency))

    def delete_cashflow(self, index: int) -> None:
        """Delete the cash flow at the given index."""
        if 0 <= index < len(self.amounts):
            del self.amounts[index]
            del self.frequencies[index]

    # ------------------------------------------------------------------
    # NPV
    # ------------------------------------------------------------------

    def expanded_flows(self) -> list[float]:
        """Expand (CF0, C01*F01 times, C02*F02 times, ...)."""
        flows: list[float] = [self.cf0]
        for amount, freq in zip(self.amounts, self.frequencies):
            reps = int(round(freq))
            flows.extend([amount] * reps)
        return flows

    def npv(self, rate_pct: float | None = None) -> float:
        """Compute the net present value at the given discount rate.

        Args:
            rate_pct: Discount rate (i) as a percentage; defaults to self.rate.

        Returns:
            NPV value.
        """
        i = self.rate if rate_pct is None else rate_pct
        i = i / 100.0
        total = self.cf0
        period = 0
        for amount, freq in zip(self.amounts, self.frequencies):
            reps = int(round(freq))
            for _ in range(reps):
                period += 1
                if i == 0.0:
                    total += amount
                else:
                    total += amount / (1.0 + i) ** period
        return total

    def irr(self, guess: float = 10.0) -> float:
        """Compute the internal rate of return (percentage).

        Uses the secant/bisection method on :meth:`npv`. Returns the
        percentage rate (e.g. 21.86 for 21.86%).

        Args:
            guess: Initial guess (as a percentage).

        Returns:
            IRR as a percentage.

        Raises:
            CalcError: If no solution exists (no sign change).
        """
        # Verify at least one sign change exists (necessary for a solution).
        flows = self.expanded_flows()
        signs = [1 if f > 0 else -1 if f < 0 else 0 for f in flows]
        sign_changes = 0
        prev = signs[0] if signs else 0
        for s in signs[1:]:
            if s != 0 and prev != 0 and s != prev:
                sign_changes += 1
            if s != 0:
                prev = s
        if sign_changes == 0:
            raise CalcError("Error 5: No IRR solution (no sign change)")

        def f(rate_pct: float) -> float:
            return self.npv(rate_pct)

        # Bracket the root. Expand the interval until signs differ.
        lo = -99.0
        hi = 100.0  # percent, well beyond sane IRR
        flo = f(lo)
        fhi = f(hi)

        # Try a narrower reasonable band first.
        lo = guess - 50.0
        hi = guess + 50.0
        flo = f(lo)
        fhi = f(hi)
        for _ in range(40):
            if flo * fhi < 0.0:
                break
            if abs(flo) < abs(fhi):
                lo = lo - (hi - lo)
            else:
                hi = hi + (hi - lo)
            flo = f(lo)
            fhi = f(hi)
        else:
            # Fall back to a wide scan for a sign change.
            lo = -90.0
            hi = 100.0
            flo = f(lo)
            fhi = f(hi)
            found = False
            for _ in range(50):
                if flo * fhi < 0.0:
                    found = True
                    break
                lo = -100.0
                hi = 200.0
                flo = f(lo)
                fhi = f(hi)
            if not found and flo * fhi >= 0.0:
                raise CalcError("Error 5: No IRR solution")

        # Bisection
        for _ in range(200):
            mid = (lo + hi) / 2.0
            fm = f(mid)
            if abs(fm) < 1e-8:
                return mid
            if flo * fm < 0.0:
                hi = mid
                fhi = fm
            else:
                lo = mid
                flo = fm

        return (lo + hi) / 2.0