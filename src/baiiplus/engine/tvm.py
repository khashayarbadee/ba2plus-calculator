"""Time-Value-of-Money (TVM) solver for the BA II Plus.

Implements the guidebook's TVM formulas. The five TVM variables are N, I/Y,
PV, PMT, FV; payment periods per year (P/Y) and compounding periods per year
(C/Y) plus the BGN/END flag control the per-period rate and cash-flow timing.

Formulas (guidebook, "Time Value of Money"):

i is the per-period interest rate:
    i = ( 1 + (I/Y/100) / C/Y )^( C/Y / P/Y ) - 1

k = 0 for END payments, k = 1 for BGN payments.
G_i = 1 + i * k

    PV  +  PMT * G_i * (1 - (1+i)^-N)/i  +  FV * (1+i)^-N  =  0

For i = 0 (no interest), the annuity factor reduces to N:
    PV + PMT*N + FV = 0
"""

from __future__ import annotations

import math
from typing import Literal

from baiiplus.engine.formatting import CalcError

TVMKey = Literal["n", "iy", "pv", "pmt", "fv"]

# Default solved-variable guess values used by the real calculator.
DEFAULT_GUESSES: dict[str, float] = {
    "n": 1.0,
    "iy": 1.0,
    "pv": 0.0,
    "pmt": 0.0,
    "fv": 0.0,
}


class TVM:
    """Holds TVM variable values and solves for any missing variable.

    Attributes:
        n: Number of payment periods.
        iy: Nominal annual interest rate (percent).
        pv: Present value.
        pmt: Payment per period.
        fv: Future value.
        p_yr: Payments per year.
        c_yr: Compounding periods per year.
        bgn: True if payments are at the beginning of the period.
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
    ) -> None:
        """Initialize TVM registers."""
        self.n = float(n)
        self.iy = float(iy)
        self.pv = float(pv)
        self.pmt = float(pmt)
        self.fv = float(fv)
        self.p_yr = float(p_yr)
        self.c_yr = float(c_yr)
        self.bgn = bool(bgn)

    def set(self, key: str, value: float) -> None:
        """Set one of the five TVM variables by key.

        Args:
            key: 'n', 'iy', 'pv', 'pmt', or 'fv'.
            value: The value to store.
        """
        setattr(self, key, float(value))

    def get(self, key: str) -> float:
        """Return the value of a TVM variable by key."""
        return float(getattr(self, key))

    # ------------------------------------------------------------------
    # Per-period interest conversion
    # ------------------------------------------------------------------

    def per_period_rate(self) -> float:
        """Convert nominal annual I/Y to the per-period rate (as a decimal).

        Returns:
            The per-period interest rate as a decimal (e.g. 0.005 for 0.5%
            monthly). The guidebook uses:
            i = (1 + (I/Y/100)/C/Y)^(C/Y/P/Y) - 1
        """
        if self.p_yr <= 0 or self.c_yr <= 0:
            raise CalcError("Error 4: P/Y or C/Y must be positive")
        iy = self.iy / 100.0
        base = 1.0 + iy / self.c_yr
        if base <= 0:
            raise CalcError("Error 4: Invalid interest rate")
        return base ** (self.c_yr / self.p_yr) - 1.0

    # ------------------------------------------------------------------
    # Annuity factor
    # ------------------------------------------------------------------
    def annuity_factor(self, i: float) -> tuple[float, float]:
        """Return (P, F) discount factors.

        Args:
            i: Per-period rate as a decimal.

        Returns:
            Tuple (annuity_present_factor, future_value_factor):
            - F = (1+i)^-N
            - P = G_i * (1 - F) / i   (or N when i == 0)
        """
        n = self.n
        if i == 0.0:
            p_factor = n
            f_factor = 1.0
        else:
            f_factor = (1.0 + i) ** (-n)
            g = 1.0 + i * (1.0 if self.bgn else 0.0)
            p_factor = g * (1.0 - f_factor) / i
        return p_factor, f_factor

    # ------------------------------------------------------------------
    # Residual equation
    # ------------------------------------------------------------------
    @staticmethod
    def residual(
        n: float,
        i: float,
        pv: float,
        pmt: float,
        fv: float,
        bgn: bool,
    ) -> float:
        """Compute the TVM equation residual (must be zero).

        Args:
            n: Number of periods.
            i: Per-period rate as a decimal.
            pv: Present value.
            pmt: Payment.
            fv: Future value.
            bgn: True for beginning-of-period payments.

        Returns:
            PV + PMT*G*(1-(1+i)^-N)/i + FV*(1+i)^-N
        """
        if i == 0.0:
            return pv + pmt * n + fv
        f_factor = (1.0 + i) ** (-n)
        g = 1.0 + i * (1.0 if bgn else 0.0)
        p_factor = g * (1.0 - f_factor) / i
        return pv + pmt * p_factor + fv * f_factor

    # ------------------------------------------------------------------
    # Closed-form solves (valid when we don't need to solve for i)
    # ------------------------------------------------------------------
    def _rate(self) -> float:
        """Return the per-period rate as a decimal (cached)."""
        return self.per_period_rate()

    def compute_n(self) -> float:
        """Compute N given the other TVM variables.

        Returns:
            Number of periods.

        Raises:
            CalcError: If no solution exists.
        """
        i = self._rate()
        pv = self.pv
        pmt = self.pmt
        fv = self.fv
        if i == 0.0:
            denom = pmt
            if denom == 0:
                return 0.0
            n = -(pv + fv) / denom
            return n
        g = 1.0 + i * (1.0 if self.bgn else 0.0)
        denom = g * pmt + pv * i
        if denom == 0:
            raise CalcError("Error 5: No solution exists")
        a = (g * pmt - fv * i) / denom
        if a <= 0:
            raise CalcError("Error 5: No solution exists")
        n = math.log(a) / math.log(1.0 + i)
        return n

    def compute_pv(self, i: float | None = None) -> float:
        """Compute PV given the other TVM variables.

        Args:
            i: Optional per-period rate; defaults to the converted I/Y.

        Returns:
            Present value.
        """
        i = self._rate() if i is None else i
        n = self.n
        if i == 0.0:
            return -(self.pmt * n + self.fv)
        f_factor = (1.0 + i) ** (-n)
        g = 1.0 + i * (1.0 if self.bgn else 0.0)
        p_factor = g * (1.0 - f_factor) / i
        return -(self.pmt * p_factor + self.fv * f_factor)

    def compute_fv(self, i: float | None = None) -> float:
        """Compute FV given the other TVM variables.

        Args:
            i: Optional per-period rate; defaults to the converted I/Y.

        Returns:
            Future value.
        """
        i = self._rate() if i is None else i
        n = self.n
        if i == 0.0:
            return -(self.pv + self.pmt * n)
        f_factor = (1.0 + i) ** (-n)
        g = 1.0 + i * (1.0 if self.bgn else 0.0)
        p_factor = g * (1.0 - f_factor) / i
        return -(self.pv + self.pmt * p_factor) / f_factor

    def compute_pmt(self, i: float | None = None) -> float:
        """Compute PMT given the other TVM variables.

        Args:
            i: Optional per-period rate; defaults to the converted I/Y.

        Returns:
            Payment amount.
        """
        i = self._rate() if i is None else i
        n = self.n
        if i == 0.0:
            denom = n
            if denom == 0:
                raise CalcError("Error 5: N must be non-zero")
            return -(self.pv + self.fv) / denom
        f_factor = (1.0 + i) ** (-n)
        g = 1.0 + i * (1.0 if self.bgn else 0.0)
        p_factor = g * (1.0 - f_factor) / i
        if p_factor == 0:
            raise CalcError("Error 5: No solution exists")
        return -(self.pv + self.fv * f_factor) / p_factor

    def compute_iy(self, guess: float = 1.0) -> float:
        """Solve for I/Y (as a percentage per year) using Newton's method.

        Args:
            guess: Initial guess for the per-period rate (percent).

        Returns:
            The annual nominal rate as a percentage.

        Raises:
            CalcError: If iteration fails or no solution exists.
        """
        i = guess / 100.0
        n = self.n
        for _ in range(200):
            f_factor = (1.0 + i) ** (-n)
            g = 1.0 + i * (1.0 if self.bgn else 0.0)
            p_factor = g * (1.0 - f_factor) / i if i != 0 else n
            residual = self.pv + self.pmt * p_factor + self.fv * f_factor

            # Derivative of the residual w.r.t. i
            if i != 0.0:
                # d/di of F = (1+i)^-N
                dF = -n * (1.0 + i) ** (-n - 1)
                # d/di of P = G*(1-F)/i with G = 1 + k*i
                k = 1.0 if self.bgn else 0.0
                dP = (
                    k * (1.0 - f_factor) / i
                    + g * (-dF) / i
                    - g * (1.0 - f_factor) / (i * i)
                )
                dres = self.pmt * dP + self.fv * dF
            else:
                dP = 0.0
                dres = self.pmt * 0.0 + self.fv * (-n)
                if abs(dres) < 1e-15:
                    dres = 1.0

            if abs(residual) < 1e-12:
                return self._nominal_from_period(i)

            if abs(dres) < 1e-15:
                break
            di = residual / dres
            i = i - di

            # Bound the rate to keep it sane (avoid overflow).
            if i < -0.999999999:
                i = -0.999999999
            if i > 100.0:
                i = 100.0

        raise CalcError("Error 7: Iteration limit exceeded")

    def _nominal_from_period(self, i: float) -> float:
        """Convert a per-period rate back to the nominal annual I/Y percent.

        This inverts ``per_period_rate``:
            i = (1 + I/Y/(100*C/Y))^(C/Y/P/Y) - 1
        so
            I/Y = ((1 + i)^(P/Y/C/Y) - 1) * C/Y * 100

        Args:
            i: Per-period rate as a decimal.

        Returns:
            The nominal annual rate as a percentage (I/Y).
        """
        c_yr = self.c_yr
        p_yr = self.p_yr
        factor = (1.0 + i) ** (p_yr / c_yr) - 1.0
        return factor * c_yr * 100.0

    def solve(self, key: str, guess: float | None = None) -> float:
        """Solve for the TVM variable named by ``key``.

        Args:
            key: One of 'n', 'iy', 'pv', 'pmt', 'fv'.
            guess: Optional initial guess for I/Y solving.

        Returns:
            The computed value.

        Raises:
            CalcError: If no solution exists.
        """
        if key == "n":
            return self.compute_n()
        if key == "iy":
            return self.compute_iy(guess or DEFAULT_GUESSES["iy"])
        if key == "pv":
            return self.compute_pv()
        if key == "pmt":
            return self.compute_pmt()
        if key == "fv":
            return self.compute_fv()
        raise ValueError(f"Unknown TVM key: {key}")

    def clear(self) -> None:
        """Reset the TVM variables to defaults."""
        self.n = 0.0
        self.iy = 0.0
        self.pv = 0.0
        self.pmt = 0.0
        self.fv = 0.0
        self.p_yr = 1.0
        self.c_yr = 1.0
        self.bgn = False


def solve(
    n: float | None = None,
    iy: float | None = None,
    pv: float | None = None,
    pmt: float | None = None,
    fv: float | None = None,
    p_yr: float = 1.0,
    c_yr: float = 1.0,
    bgn: bool = False,
    solve_for: str = "pmt",
) -> float:
    """Convenience wrapper that solves a TVM problem.

    Args:
        n, iy, pv, pmt, fv: TVM values (None for the unknown).
        p_yr: Payments per year.
        c_yr: Compounding periods per year.
        bgn: True for beginning-of-period payments.
        solve_for: Which variable to solve ('n','iy','pv','pmt','fv').

    Returns:
        The solved value.

    Raises:
        CalcError: If no solution exists.
    """
    tvm = TVM(
        n=float(n) if n is not None else 0.0,
        iy=float(iy) if iy is not None else 0.0,
        pv=float(pv) if pv is not None else 0.0,
        pmt=float(pmt) if pmt is not None else 0.0,
        fv=float(fv) if fv is not None else 0.0,
        p_yr=p_yr,
        c_yr=c_yr,
        bgn=bgn,
    )
    # Set the unknown to a guess so the residual can be evaluated.
    if solve_for == "n":
        tvm.n = DEFAULT_GUESSES["n"]
    elif solve_for == "iy":
        tvm.iy = DEFAULT_GUESSES["iy"]
    elif solve_for == "pv":
        tvm.pv = DEFAULT_GUESSES["pv"]
    elif solve_for == "pmt":
        tvm.pmt = DEFAULT_GUESSES["pmt"]
    elif solve_for == "fv":
        tvm.fv = DEFAULT_GUESSES["fv"]
    else:
        raise ValueError(f"Unknown solve_for: {solve_for}")
    return tvm.solve(solve_for)
