"""Entry-display regression tests.

The LCD must mirror the real BA II Plus while the user is typing: exactly the
characters keyed so far, no forced decimal padding or rounding. Committed
results still show the configured decimal places.
"""
import pytest
from baiiplus.engine.state import Calculator


def run(keys: str) -> Calculator:
    c = Calculator()
    for key in keys.split():
        c.press_key(key)
    return c


@pytest.mark.parametrize("keys,expected", [
    ("1", "1"),
    ("1 2", "12"),
    ("1 2 decimal", "12."),
    ("1 2 decimal 3", "12.3"),
    ("1 2 decimal 3 4", "12.34"),
    ("1 2 3 4 decimal 8 6", "1,234.86"),
    ("1 2 3 4 5 6", "123,456"),
    ("1 2 3 4 5 6 7 8 9 0", "1,234,567,890"),
    ("0 0 5", "5"),
    ("0 decimal 5", "0.5"),
    ("sign 5", "-5"),
    ("1 2 sign", "-12"),
    # committed result still gets the configured decimals:
    ("3 mul 4 equals", "12.00"),
    ("3 mul 1 2 3 4 decimal 8 6 equals", "3,704.58"),
])
def test_entry_display_matches_real_calculator(keys: str, expected: str):
    assert run(keys).display_text() == expected


def test_backspace_shows_raw_buffer():
    c = run("1 2 3")
    c.press_key("2nd")
    c.press_key("up")  # 2nd+Up = DEL
    assert c.display_text() == "12"


def test_ce_once_clears_entry_only():
    c = run("5 add 1 2")
    c.press_key("cec")
    assert c.display_text() == "0.00"
    c.press_key("3")
    c.press_key("equals")
    # CE cleared only the entry (12); new entry 3 -> 5 + 3 = 8
    assert c.display_text() == "8.00"


def test_ce_twice_clears_calculation():
    c = run("5 add 1 2")
    c.press_key("cec")
    c.press_key("cec")
    c.press_key("3")
    c.press_key("equals")
    assert c.display_text() == "3.00"
