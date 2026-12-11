"""Scientific functions for the BA II Plus.

Implements the math keys: sin/cos/tan (+ inverses), ln/exp, log/10^x, y^x,
x^2, sqrt, 1/x, x!, +/-, and % (percent). Angle units DEG/RAD are supported.
"""

from __future__ import annotations

import math

from baiiplus.engine.formatting import CalcError


def _check_finite(x: float) -> None:
    """Raise CalcError if x is not finite."""
    if not math.isfinite(x):
        raise CalcError("Error 1: Overflow")


def sin(x: float, deg: bool = True) -> float:
    """Sine of x (degrees or radians)."""
    _check_finite(x)
    return math.sin(math.radians(x) if deg else x)


def cos(x: float, deg: bool = True) -> float:
    """Cosine of x (degrees or radians)."""
    _check_finite(x)
    return math.cos(math.radians(x) if deg else x)


def tan(x: float, deg: bool = True) -> float:
    """Tangent of x (degrees or radians)."""
    _check_finite(x)
    return math.tan(math.radians(x) if deg else x)


def asin(x: float, deg: bool = True) -> float:
    """Arcsine of x, result in degrees or radians."""
    _check_finite(x)
    if not -1.0 <= x <= 1.0:
        raise CalcError("Error 2: Domain error")
    result = math.asin(x)
    return math.degrees(result) if deg else result


def acos(x: float, deg: bool = True) -> float:
    """Arccosine of x, result in degrees or radians."""
    _check_finite(x)
    if not -1.0 <= x <= 1.0:
        raise CalcError("Error 2: Domain error")
    result = math.acos(x)
    return math.degrees(result) if deg else result


def atan(x: float, deg: bool = True) -> float:
    """Arctangent of x, result in degrees or radians."""
    _check_finite(x)
    result = math.atan(x)
    return math.degrees(result) if deg else result


def ln(x: float) -> float:
    """Natural logarithm of x."""
    _check_finite(x)
    if x <= 0:
        raise CalcError("Error 2: LN requires x > 0")
    return math.log(x)


def exp(x: float) -> float:
    """e raised to x."""
    _check_finite(x)
    try:
        return math.exp(x)
    except OverflowError:
        raise CalcError("Error 1: Overflow")


def log10(x: float) -> float:
    """Base-10 logarithm of x."""
    _check_finite(x)
    if x <= 0:
        raise CalcError("Error 2: LOG requires x > 0")
    return math.log10(x)


def tenx(x: float) -> float:
    """10 raised to x."""
    _check_finite(x)
    try:
        return 10.0**x
    except OverflowError:
        raise CalcError("Error 1: Overflow")


def power(base: float, exponent: float) -> float:
    """y^x (universal power)."""
    _check_finite(base)
    _check_finite(exponent)
    try:
        result = base**exponent
    except OverflowError:
        raise CalcError("Error 1: Overflow")
    except (ValueError, ZeroDivisionError):
        raise CalcError("Error 2: Invalid power")
    if isinstance(result, complex) or not math.isfinite(result):
        raise CalcError("Error 2: Invalid power")
    if abs(result) >= 1e100:
        raise CalcError("Error 1: Overflow")
    return result


def square(x: float) -> float:
    """x squared."""
    _check_finite(x)
    return x * x


def sqrt(x: float) -> float:
    """Square root of x."""
    _check_finite(x)
    if x < 0:
        raise CalcError("Error 2: sqrt requires x >= 0")
    return math.sqrt(x)


def reciprocal(x: float) -> float:
    """1/x."""
    _check_finite(x)
    if x == 0:
        raise CalcError("Error 1: Division by zero")
    return 1.0 / x


def factorial(x: float) -> float:
    """x! for integer x in [0, 69]."""
    _check_finite(x)
    if x < 0 or x != int(x) or x > 69:
        raise CalcError("Error 2: Factorial domain")
    return float(math.factorial(int(x)))


def negate(x: float) -> float:
    """+/- (change sign)."""
    return -x


def percent_of(x: float, base: float) -> float:
    """x% of base (used by the % key in expressions)."""
    return base * x / 100.0


def ncr(n: float, r: float) -> float:
    """Combinations: n choose r."""
    _check_finite(n)
    _check_finite(r)
    if n < 0 or r < 0 or r > n or n != int(n) or r != int(r):
        raise CalcError("Error 2: nCr domain")
    ni, ri = int(n), int(r)
    k = min(ri, ni - ri)
    result = 1
    for i in range(1, k + 1):
        result = result * (ni - k + i) // i
        if result >= 10**100:
            raise CalcError("Error 1: Overflow")
    return float(result)


def npr(n: float, r: float) -> float:
    """Permutations: n P r."""
    _check_finite(n)
    _check_finite(r)
    if n < 0 or r < 0 or r > n or n != int(n) or r != int(r):
        raise CalcError("Error 2: nPr domain")
    ni, ri = int(n), int(r)
    result = 1
    for factor in range(ni - ri + 1, ni + 1):
        result *= factor
        if result >= 10**100:
            raise CalcError("Error 1: Overflow")
    return float(result)
