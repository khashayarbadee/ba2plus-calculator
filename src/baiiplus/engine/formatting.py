"""Number formatting for the BA II Plus display.

The real calculator stores values internally to 13 digits and displays up to
10 digits. The decimal format setting (0-9, or FLOAT) controls how many
decimal places are shown. Values too large or small for the display appear in
scientific notation.
"""

from __future__ import annotations

import math

# Maximum number of significant digits the display can show.
MAX_DISPLAY_DIGITS = 10

# The calculator's internal precision (13 digits).
INTERNAL_PRECISION = 13

# Display range: values with magnitude >= 1e10 or < 1e-9 use scientific
# notation (matching the real device's 10-digit display).
SCIENTIFIC_UPPER = 1e10
SCIENTIFIC_LOWER = 1e-9


class CalcError(Exception):
    """Raised for calculator domain/range errors (maps to Error 1/2)."""


def engineer_round(value: float, decimals: int) -> float:
    """Round a float to ``decimals`` places using half-up rounding.

    The BA II Plus rounds half away from zero (e.g. 2.675 -> 2.68 at 2
    decimals). Python's built-in round() uses banker's rounding, so we
    implement half-up explicitly.

    Args:
        value: The value to round.
        decimals: Number of decimal places (0-9).

    Returns:
        The rounded value.
    """
    if decimals < 0:
        raise ValueError("decimals must be >= 0")
    if not math.isfinite(value):
        return value
    factor = 10.0 ** decimals
    # Use math.floor/ceil on the scaled value to implement half-up.
    scaled = value * factor
    if scaled >= 0:
        rounded = math.floor(scaled + 0.5)
    else:
        rounded = math.ceil(scaled - 0.5)
    result = rounded / factor
    # Normalize negative zero.
    if result == 0.0:
        result = 0.0
    return result


def _format_fixed(value: float, decimals: int, comma: bool) -> str:
    """Format a value in fixed notation with the given decimals."""
    rounded = engineer_round(value, decimals)
    if decimals == 0:
        text = f"{int(rounded):d}"
    else:
        text = f"{rounded:.{decimals}f}"
    if comma:
        # Insert thousands separators into the integer part.
        if "." in text:
            int_part, frac_part = text.split(".", 1)
        else:
            int_part, frac_part = text, ""
        sign = ""
        if int_part.startswith("-"):
            sign = "-"
            int_part = int_part[1:]
        grouped = ""
        for i, ch in enumerate(reversed(int_part)):
            if i and i % 3 == 0:
                grouped = "," + grouped
            grouped = ch + grouped
        text = sign + grouped + (f".{frac_part}" if frac_part else "")
    return text


def _format_scientific(value: float, comma: bool) -> str:
    """Format a value in scientific notation (mantissa + exponent)."""
    if value == 0.0:
        return "0"
    sign = "-" if value < 0 else ""
    mantissa, exponent = _decompose(value)
    mantissa_text = _format_fixed(mantissa, 9, comma=False)
    # Trim trailing zeros in the mantissa.
    if "." in mantissa_text:
        mantissa_text = mantissa_text.rstrip("0").rstrip(".")
    return f"{sign}{mantissa_text}E{exponent:+d}"


def _decompose(value: float) -> tuple[float, int]:
    """Return (mantissa, exponent) such that value = mantissa * 10^exponent.

    The mantissa is in [1, 10).
    """
    if value == 0.0:
        return 0.0, 0
    exponent = int(math.floor(math.log10(abs(value))))
    mantissa = value / (10.0 ** exponent)
    # Guard against floating-point drift (e.g. 9.999999999 -> 10).
    if abs(mantissa) >= 10.0:
        mantissa /= 10.0
        exponent += 1
    if abs(mantissa) < 1.0:
        mantissa *= 10.0
        exponent -= 1
    return mantissa, exponent


def format_value(
    value: float,
    dec: int = 2,
    comma: bool = True,
    float_mode: bool = False,
) -> str:
    """Format a numeric value for the calculator display.

    Args:
        value: The value to format.
        dec: Number of decimal places (0-9). Ignored if ``float_mode``.
        comma: Whether to use thousands separators (US format).
        float_mode: If True, use floating-decimal (up to 10 significant
            digits, no fixed decimals).

    Returns:
        The display string.

    Raises:
        CalcError: If the value is outside the calculator's range.
    """
    if not math.isfinite(value):
        raise CalcError("Error 1: Overflow")

    if abs(value) >= 1e100:
        raise CalcError("Error 1: Overflow")

    # Normalize negative zero.
    if value == 0.0:
        value = 0.0

    if float_mode:
        return _format_float_mode(value, comma)

    # Scientific notation when out of fixed range.
    if abs(value) >= SCIENTIFIC_UPPER or (value != 0.0 and abs(value) < SCIENTIFIC_LOWER):
        return _format_scientific(value, comma)

    return _format_fixed(value, dec, comma)


def _format_float_mode(value: float, comma: bool) -> str:
    """Format in floating-decimal mode (up to 10 significant digits)."""
    if value == 0.0:
        return "0"
    if abs(value) >= SCIENTIFIC_UPPER or abs(value) < SCIENTIFIC_LOWER:
        return _format_scientific(value, comma)

    # Determine decimals to show at most 10 significant digits.
    abs_val = abs(value)
    if abs_val >= 1.0:
        int_digits = len(str(int(abs_val)))
        decimals = max(0, MAX_DISPLAY_DIGITS - int_digits)
    else:
        # For values < 1, show up to 10 significant digits.
        decimals = MAX_DISPLAY_DIGITS - 1
    text = _format_fixed(value, decimals, comma)
    # Trim trailing zeros in float mode (e.g. 1.234567890 -> 1.23456789).
    if "." in text:
        text = text.rstrip("0").rstrip(".")
        if text in ("", "-"):
            text = "0"
    return text


def format_expression(value: float, dec: int = 2, comma: bool = True) -> str:
    """Format a value for display during expression entry.

    During entry the display shows the raw number being typed (no rounding),
    so we format with full precision but still cap at 10 digits.

    Args:
        value: The value to format.
        dec: Decimal places (used only for the final result display).
        comma: Whether to use thousands separators.

    Returns:
        The display string.
    """
    return format_value(value, dec=dec, comma=comma, float_mode=True)


def format_entry(buffer: str, comma: bool = True) -> str:
    """Format the raw number-entry buffer exactly as the user typed it.

    The real BA II Plus shows only the characters keyed so far while typing:
    no forced decimal padding, no rounding (e.g. "12." stays "12.", "12.3"
    stays "12.3", "1234.86" stays "1,234.86"). Thousands grouping is applied to
    the integer part only.
    """
    if buffer == "":
        return "0"
    sign = ""
    body = buffer
    if body.startswith("-"):
        sign = "-"
        body = body[1:]
    dot = body.find(".")
    int_part = body if dot == -1 else body[:dot]
    frac_part = "" if dot == -1 else body[dot:]  # includes the "."
    # Strip a leading "0" placeholder only when followed by more digits
    # (e.g. "012" -> "12"), but keep a lone "0" or "0.5" intact.
    if len(int_part) > 1 and int_part[0] == "0":
        int_part = int_part[1:]
    if comma and len(int_part) > 3:
        grouped = ""
        for i, ch in enumerate(reversed(int_part)):
            if i and i % 3 == 0:
                grouped = "," + grouped
            grouped = ch + grouped
        int_part = grouped
    return sign + int_part + frac_part