# Verification report

The Windows calculator was reverified on 2026-10-24 after the desktop input
and display behavior were aligned with the browser implementation.

## Automated checks

| Check | Result |
| --- | --- |
| Python engine, workflow, and desktop UI suite | 241 passed |
| Deterministic state-machine stress run | 200,000 key presses passed |

The regression coverage includes TVM, cash flows and NPV/IRR, amortization,
bonds, depreciation, statistics, interest conversion, dates, percent change,
profit, breakeven, memory, scientific operations, formatting, keyboard input,
parentheses, AOS precedence, and all 50 STAT data pairs.

The final audit includes signed operands, constant (K) operations, percentage
constants, European date display, the cash-flow frequency boundary,
calculation overflow and domain errors, date range handling, and safe recovery
from invalid input. It also verifies that CE|C, keyboard Delete, and the
clickable yellow DEL label clear consistently, while Backspace erases one
digit and `2ND` → `↑` retains worksheet deletion.

## Compatibility scope

This project is an independent calculator implementation; it is not a Texas
Instruments product or an official emulator. Baseline BA II Plus features are
in scope. Professional-only features and French depreciation modes are not
offered. The test suite provides strong regression coverage, but it does not
certify every firmware-specific rounding, indicator, or error-display edge
case of every physical calculator revision.
