"""Statistics worksheet for the BA II Plus.

Supports one-variable statistics (1-V) and two-variable regression models:
LIN, Ln, EXP, PWR. Computes n, mean, sample/population standard deviation,
regression slope/intercept, and correlation coefficient.

The calculator transforms data for the regression models:
- LIN uses (X, Y)
- Ln  uses (ln X, Y)
- EXP uses (X, ln Y)
- PWR uses (ln X, ln Y)
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from baiiplus.engine.formatting import CalcError

MODELS = ("LIN", "Ln", "EXP", "PWR", "1-V")


@dataclass
class Statistics:
    """Statistics worksheet state.

    Attributes:
        data: List of (x, y) pairs.
        model: One of MODELS.
    """

    data: list[tuple[float, float]] = field(default_factory=list)
    model: str = "LIN"

    def clear_data(self) -> None:
        """Clear all data points (keeps the model)."""
        self.data = []

    def add_point(self, x: float, y: float = 1.0) -> None:
        """Add a data point (x, y).

        Args:
            x: The X value.
            y: The Y value (or frequency for 1-V statistics).
        """
        if len(self.data) >= 50:
            raise CalcError("Error 3: Too many data points")
        self.data.append((float(x), float(y)))

    def delete_point(self, index: int) -> None:
        """Delete the data point at ``index``."""
        if 0 <= index < len(self.data):
            del self.data[index]

    # ------------------------------------------------------------------
    # Transformed data
    # ------------------------------------------------------------------

    def _transformed(self) -> list[tuple[float, float]]:
        """Return the (x, y) pairs transformed per the regression model."""
        if self.model == "LIN":
            return self.data
        if self.model == "Ln":
            out = []
            for x, y in self.data:
                if x <= 0:
                    raise CalcError("Error 5: Ln requires X > 0")
                out.append((math.log(x), y))
            return out
        if self.model == "EXP":
            out = []
            for x, y in self.data:
                if y <= 0:
                    raise CalcError("Error 5: Ln requires Y > 0")
                out.append((x, math.log(y)))
            return out
        if self.model == "PWR":
            out = []
            for x, y in self.data:
                if x <= 0 or y <= 0:
                    raise CalcError("Error 5: PWR requires X,Y > 0")
                out.append((math.log(x), math.log(y)))
            return out
        # 1-V: use x with y as frequency
        out = []
        for x, y in self.data:
            out.extend([(x, 1.0)] * int(round(y)))
        return out

    # ------------------------------------------------------------------
    # Sums
    # ------------------------------------------------------------------

    def _sums(self) -> dict[str, float]:
        """Compute the sums over the (possibly weighted) data."""
        pts = self._transformed()
        n = 0.0
        sx = sy = sx2 = sy2 = sxy = 0.0
        for x, y in pts:
            n += 1.0
            sx += x
            sy += y
            sx2 += x * x
            sy2 += y * y
            sxy += x * y
        return {
            "n": n,
            "sx": sx,
            "sy": sy,
            "sx2": sx2,
            "sy2": sy2,
            "sxy": sxy,
        }

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------

    def results(self) -> dict[str, float]:
        """Compute all statistics results.

        Returns:
            Dict with keys: n, xbar, sx (sample), sigmax (population),
            ybar, sy (sample), sigmay (population), a, b, r, sumx, sumx2,
            sumy, sumy2, sumxy.
        """
        s = self._sums()
        n = s["n"]
        if n == 0:
            raise CalcError("Error 5: No data")

        xbar = s["sx"] / n
        ybar = s["sy"] / n

        # Sample standard deviation (n-1 weighting)
        if n > 1:
            varx = (s["sx2"] - n * xbar * xbar) / (n - 1)
            vary = (s["sy2"] - n * ybar * ybar) / (n - 1)
            varx = max(0.0, varx)
            vary = max(0.0, vary)
            sx = math.sqrt(varx)
            sy = math.sqrt(vary)
        else:
            sx = 0.0
            sy = 0.0

        # Population standard deviation (n weighting)
        varx_pop = (s["sx2"] - n * xbar * xbar) / n
        vary_pop = (s["sy2"] - n * ybar * ybar) / n
        varx_pop = max(0.0, varx_pop)
        vary_pop = max(0.0, vary_pop)
        sigmax = math.sqrt(varx_pop)
        sigmay = math.sqrt(vary_pop)

        # Regression: slope b, intercept a, correlation r
        denom = n * s["sx2"] - s["sx"] * s["sx"]
        if abs(denom) < 1e-15:
            b = 0.0
            a = ybar
            r = 0.0
        else:
            b = (n * s["sxy"] - s["sx"] * s["sy"]) / denom
            a = (s["sy"] - b * s["sx"]) / n
            denom_r = math.sqrt(
                max(0.0, (n * s["sx2"] - s["sx"] ** 2) * (n * s["sy2"] - s["sy"] ** 2))
            )
            r = (n * s["sxy"] - s["sx"] * s["sy"]) / denom_r if denom_r > 0 else 0.0

        return {
            "n": n,
            "xbar": xbar,
            "sx": sx,
            "sigmax": sigmax,
            "ybar": ybar,
            "sy": sy,
            "sigmay": sigmay,
            "a": a,
            "b": b,
            "r": r,
            "sumx": s["sx"],
            "sumx2": s["sx2"],
            "sumy": s["sy"],
            "sumy2": s["sy2"],
            "sumxy": s["sxy"],
        }

    # ------------------------------------------------------------------
    # Predictions
    # ------------------------------------------------------------------

    def predict_y(self, x: float) -> float:
        """Predict Y' for a given X using the regression model.

        Args:
            x: The X value.

        Returns:
            The predicted Y value (in original units).
        """
        res = self.results()
        if self.model == "LIN":
            return res["a"] + res["b"] * x
        if self.model == "Ln":
            if x <= 0:
                raise CalcError("Error 5: Ln requires X > 0")
            return res["a"] + res["b"] * math.log(x)
        if self.model == "EXP":
            return math.exp(res["a"] + res["b"] * x)
        if self.model == "PWR":
            if x <= 0:
                raise CalcError("Error 5: PWR requires X > 0")
            return math.exp(res["a"] + res["b"] * math.log(x))
        raise CalcError("Error 6: 1-V has no regression")

    def predict_x(self, y: float) -> float:
        """Predict X' for a given Y using the regression model.

        Args:
            y: The Y value.

        Returns:
            The predicted X value (in original units).
        """
        res = self.results()
        if self.model == "LIN":
            if res["b"] == 0:
                raise CalcError("Error 5: Zero slope")
            return (y - res["a"]) / res["b"]
        if self.model == "Ln":
            if res["b"] == 0:
                raise CalcError("Error 5: Zero slope")
            return math.exp((y - res["a"]) / res["b"])
        if self.model == "EXP":
            if y <= 0:
                raise CalcError("Error 5: Ln requires Y > 0")
            if res["b"] == 0:
                raise CalcError("Error 5: Zero slope")
            return (math.log(y) - res["a"]) / res["b"]
        if self.model == "PWR":
            if y <= 0:
                raise CalcError("Error 5: PWR requires Y > 0")
            if res["b"] == 0:
                raise CalcError("Error 5: Zero slope")
            return math.exp((math.log(y) - res["a"]) / res["b"])
        raise CalcError("Error 6: 1-V has no regression")