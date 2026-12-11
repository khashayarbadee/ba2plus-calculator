"""Bond worksheet for the BA II Plus.

Implements the guidebook bond formulas:

Price given yield (one coupon period or less to redemption):

    PRI = RV * ( 1 + y )^( -DSR / E )
        + ( R / M ) * ( 1 + y )^( -DSR / E )

Price given yield (more than one coupon period to redemption):

    PRI = sum_{k=0}^{N-1} [ (R/M) * (1+y)^( -k - DSC/E ) ]
        + RV * (1+y)^( -(N-1) - DSC/E )
        - AI

Accrued interest:

    AI = RV * (R/M) * (A/E)

Where::
    R   = annual coupon rate as decimal (CPN/100)
    M   = coupons per year (1 or 2)
    DSR = days from settlement to redemption
    E   = days in the coupon period containing the settlement date
    DSC = days from settlement to the next coupon date
    A   = days from the beginning of the coupon period to settlement
    N   = number of coupons between settlement and redemption (rounded up)

Day-count methods: ACT (actual) and 360 (30/360).
"""

from __future__ import annotations

import calendar
import math
from dataclasses import dataclass
from datetime import date

from baiiplus.engine.formatting import CalcError


@dataclass
class Bond:
    """Bond worksheet state.

    Attributes:
        sdt: Settlement date (mm.ddyy float, e.g. 6.1204 = Jun 12 2004).
        cpn: Annual coupon rate (percent).
        rdt: Redemption date (mm.ddyy float).
        rv: Redemption value per $100 par.
        day_count: 'ACT' or '360'.
        freq: Coupons per year (1 or 2).
        yld: Annual yield to redemption (percent).
        pri: Dollar price per $100 (computed or entered).
    """

    sdt: float = 12.3190
    cpn: float = 0.0
    rdt: float = 12.3190
    rv: float = 100.0
    day_count: str = "ACT"
    freq: int = 2
    yld: float = 0.0
    pri: float = 0.0

    def clear(self) -> None:
        """Reset all bond variables to defaults."""
        self.sdt = 12.3190
        self.cpn = 0.0
        self.rdt = 12.3190
        self.rv = 100.0
        self.day_count = "ACT"
        self.freq = 2
        self.yld = 0.0
        self.pri = 0.0

    # ------------------------------------------------------------------
    # Date handling (mm.ddyy float convention)
    # ------------------------------------------------------------------

    @staticmethod
    def date_from_float(value: float) -> date:
        """Convert a mm.ddyy float to a date.

        The convention: ``mm.ddyy``, e.g. 6.1204 = June 12, 2004.
        Example guidebook dates: 6.1204, 12.3105, 9.0403.

        Args:
            value: The float date.

        Returns:
            The parsed date.

        Raises:
            CalcError: If the date is invalid.
        """
        mm = int(math.floor(value + 1e-9))
        frac = round(value - mm, 6)
        # frac = dd.yy
        dd = int(math.floor(frac + 1e-9)) if frac >= 0.1 else None
        # For values like 12.3106: mm=12, frac=0.3106 -> dd=31, yy=06
        whole = int(round(frac * 10000))  # dd.yy in hundredths
        dd = whole // 100
        yy = whole % 100
        if mm < 1 or mm > 12:
            raise CalcError("Error 6: Invalid month")
        if dd < 1 or dd > 31:
            raise CalcError("Error 6: Invalid day")
        year = 2000 + yy if yy < 80 else 1900 + yy
        try:
            return date(year, mm, dd)
        except ValueError:
            raise CalcError("Error 6: Invalid date")

    @staticmethod
    def date_to_float(d: date) -> float:
        """Convert a date to the mm.ddyy float convention."""
        return d.month + d.day / 100.0 + (d.year % 100) / 10000.0

    # ------------------------------------------------------------------
    # Day counts
    # ------------------------------------------------------------------

    @staticmethod
    def days_act(start: date, end: date) -> int:
        """Actual days between two dates."""
        return (end - start).days

    @staticmethod
    def days_360(start: date, end: date) -> int:
        """30/360 day count (US/NASD) between two dates."""
        d1, d2 = start.day, end.day
        m1, m2 = start.month, end.month
        y1, y2 = start.year, end.year
        if d1 == 31:
            d1 = 30
        if d2 == 31 and d1 == 30:
            d2 = 30
        return (y2 - y1) * 360 + (m2 - m1) * 30 + (d2 - d1)

    def days_between(self, start: float | date, end: float | date) -> int:
        """Days between two dates using the selected day-count method.

        Args:
            start: Start date (float or date).
            end: End date (float or date).

        Returns:
            Number of days.
        """
        if isinstance(start, (int, float)):
            s = self.date_from_float(float(start))
        else:
            s = start
        if isinstance(end, (int, float)):
            e = self.date_from_float(float(end))
        else:
            e = end
        if self.day_count == "360":
            return self.days_360(s, e)
        return self.days_act(s, e)

    # ------------------------------------------------------------------
    # Coupon schedule
    # ------------------------------------------------------------------

    def _coupon_dates(self, rdate: date, freq: int) -> list[date]:
        """All coupon dates from redemption-1 coupon backward.

        Args:
            rdate: Redemption date (a coupon date).
            freq: Coupons per year.

        Returns:
            List of coupon dates ending with rdate (ascending).
        """
        coupons: list[date] = []
        # Coupons occur every 12/freq months before the redemption date,
        # keeping the same day-of-month.
        d = rdate
        coupons.append(d)
        step = 12 // freq
        # Collect until we reach far enough back (e.g. 3 years).
        for _ in range(6 * freq):
            d = self._shift_month(d, -step)
            coupons.append(d)
        coupons.reverse()
        return coupons

    @staticmethod
    def _shift_month(d: date, delta: int) -> date:
        """Return ``d`` shifted by ``delta`` months (clamping the day)."""
        total = d.year * 12 + (d.month - 1) + delta
        yy, mm = divmod(total, 12)
        mm += 1
        last = calendar.monthrange(yy, mm)[1]
        return date(yy, mm, min(d.day, last))

    def _coupon_period_days(self, sdate: date, rdate: date, freq: int) -> int:
        """Return E: days in the coupon period containing the settlement."""
        step = 12 // freq
        nxt = self._next_coupon(sdate, rdate, step)
        last = self._shift_month(nxt, -step)
        return self.days_between(last, nxt)

    def _next_coupon(self, sdate: date, rdate: date, step: int) -> date:
        """The first coupon date strictly after sdate (following rdate-aligned)."""
        # Start from redemption and walk backward until we pass the settlement.
        coupon = rdate
        guard = 0
        while coupon > sdate:
            coupon = self._shift_month(coupon, -step)
            guard += 1
            if guard > 10 * 12:
                break
        # coupon is the last coupon <= sdate. Return its successor.
        return self._shift_month(coupon, step)

    def _last_coupon(self, sdate: date, rdate: date, step: int) -> date:
        """The last coupon date at or before sdate."""
        return self._shift_month(self._next_coupon(sdate, rdate, step), -step)

    # ------------------------------------------------------------------
    # Price / accrued interest
    # ------------------------------------------------------------------

    def price(self, yld_pct: float | None = None) -> tuple[float, float]:
        """Compute the dollar price and accrued interest for the given yield.

        Returns the CLEAN price (PRI, as displayed by the real device:
        dirty price minus accrued interest) and the accrued interest (AI).

        Args:
            yld_pct: Annual yield in percent; defaults to ``self.yld``.

        Returns:
            (dollar_price_per_100, accrued_interest_per_100).

        Raises:
            CalcError: If the redemption is not after settlement.
        """
        yld = float(self.yld) if yld_pct is None else float(yld_pct)
        sdate = self.date_from_float(self.sdt)
        rdate = self.date_from_float(self.rdt)
        if rdate <= sdate:
            raise CalcError("Error 6: Redemption must be after settlement")

        R = self.cpn / 100.0
        M = int(self.freq)
        RV = float(self.rv)
        y = yld / 100.0 / M

        # E: days in settlement's coupon period.
        E = self._coupon_period_days(sdate, rdate, M)
        # A: days from start (last coupon) to settlement.
        A = self.days_between(self._last_coupon(sdate, rdate, 12 // M), sdate)
        # DSR: days from settlement to redemption.
        DSR = self.days_between(sdate, rdate)
        # DSC: days from settlement to next coupon.
        DSC = self.days_between(sdate, self._next_coupon(sdate, rdate, 12 // M))

        # Accrued interest per $100 par.
        ai = RV * R / M * (A / E)

        if DSR <= 0:
            raise CalcError("Error 6: Invalid dates")

        if E <= 0:
            raise CalcError("Error 6: Invalid coupon period")

        if DSR <= E:
            # One coupon period or less to redemption.
            coupon = RV * R / M
            pri = RV * (1 + y) ** (-(DSR / E)) + coupon * (1 + y) ** (-(DSR / E))
        else:
            # More than one coupon period to redemption.
            N = int(math.ceil(DSR / E))
            coupon = RV * R / M
            prize = 0.0
            for k in range(N):
                prize += coupon * (1 + y) ** (-(k + DSC / E))
            prize += RV * (1 + y) ** (-(N - 1 + DSC / E))
            pri = prize

        # The BA II Plus displays the CLEAN price (dirty price minus accrued
        # interest) as PRI; AI is reported separately.
        return pri - ai, ai

    # ------------------------------------------------------------------
    # Yield solving (iterative)
    # ------------------------------------------------------------------

    def yield_from_price(self, pri_pct: float | None = None) -> float:
        """Solve for the annual yield that matches the given price.

        Args:
            pri_pct: Desired dollar price per 100; defaults to ``self.pri``.

        Returns:
            Annual yield in percent.

        Raises:
            CalcError: If the search fails.
        """
        target = float(self.pri) if pri_pct is None else float(pri_pct)
        lo, hi = -50.0, 50.0

        def price_at(y: float) -> float:
            return self.price(y)[0]

        # Expand the bracket until the price target is inside.
        for _ in range(60):
            if price_at(lo) >= target >= price_at(hi) or price_at(lo) <= target <= price_at(hi):
                break
            lo -= 10.0
            hi += 10.0

        for _ in range(300):
            mid = (lo + hi) / 2.0
            pv = price_at(mid)
            if abs(pv - target) < 1e-6:
                return mid
            if pv < target:
                hi = mid
            else:
                lo = mid
        return (lo + hi) / 2.0