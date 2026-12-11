# BA II Plus — Financial Calculator (Python)

An independent desktop re-implementation of the BA II Plus financial calculator, written in
Python with a PySide6 (Qt) interface. The calculation engine is pure Python with no Qt
imports, so every worksheet is unit-testable headlessly.

![Calculator UI](assets/ui_final.png)

> Independent educational project. Not affiliated with, endorsed by, or sponsored by
> Texas Instruments. "BA II Plus" identifies the calculator model this project is compatible with.

## Why it exists

Financial calculators hide a lot of math behind a 5-row screen: time-value-of-money with
payment frequency settings, amortization schedules, uneven cash flows, bond pricing, and
depreciation. This project rebuilds that behaviour from the underlying formulas, keeps the
math in a pure-Python engine, and mirrors the physical keypad (including `2nd` shifted
functions) so the muscle memory carries over.

## Features

| Area | Support |
|---|---|
| Time value of money | `N`, `I/Y`, `PV`, `PMT`, `FV`, `P/Y`, `C/Y`, `BGN`/`END` modes |
| Amortization | `AMORT` with `P1`/`P2` ranges, interest / principal / balance per period |
| Cash flows | `CF`, `C01..Cnn` with frequencies, `NPV`, `IRR` |
| Bonds | Price ↔ yield conversion with settlement/maturity and day-count handling |
| Depreciation | `SL`, `SYD`, `DB`, `DBX` (crossover), partial first year |
| Statistics | 1-var and 2-var stats, means, standard deviations, correlation, linear regressions (`LIN`, `LN`, `EXP`, `PWR`) |
| Math | Trigonometry, logs, powers and roots, factorial, `nCr` / `nPr` |
| Memory & state | `STO`/`RCL` registers, last answer, `2nd` and `CPT` key state, display formatting |

## Architecture

```
src/baiiplus/
  engine/      pure calculation logic - TVM, cash flow, bond, depreciation,
               statistics, scientific, formatting, registers (no Qt imports)
  ui/          PySide6 window, keypad widget, LCD display rendering, QSS theme
  spec/        keymap + worksheet definitions that drive UI dispatch and engine entry
tests/         19 pytest modules: engine worksheets, formatting, and keyboard handling
```

The split lets the same engine be driven from the GUI, from tests, or from a script — a
keystroke sequence is just a list of key events applied to a state object.

## Install and run

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -e .
python -m baiiplus.app
```

With Poetry:

```bash
poetry install
poetry run python -m baiiplus.app
```

## Tests

```bash
pip install pytest
pytest
```

## Stack

Python 3.10–3.12 · PySide6 (Qt 6) · pytest · PyInstaller (desktop packaging)

## License

MIT — see [LICENSE](LICENSE).
