"""Main window for the BA II Plus app.

Composes a title ribbon, the pale-green LCD display, and the dark keypad into
a 360x780 portrait window. The window is resizable but keeps a
fixed 360:780 aspect ratio; all widgets rescale proportionally.
"""

from __future__ import annotations

import os
import sys

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from baiiplus.engine.state import Calculator
from baiiplus.ui.display import DisplayWidget
from baiiplus.ui.keypad import KeypadWidget

DESIGN_W = 360.0
DESIGN_H = 780.0

STATUS_H = 26.0
DISPLAY_H = 111.0
BODY_H = DESIGN_H - STATUS_H - DISPLAY_H  # 643

STATUS_BG = QColor("#646464")
STATUS_TEXT = QColor("#F2F2F2")

HELP_HTML = """<h2>Financial calculator</h2>
<p>An independent BA II Plus-style calculator. It is not affiliated with or
endorsed by Texas Instruments.</p>
<h3>Quick start</h3>
<p>Enter a number, then press N, I/Y, PV, PMT, or FV to store it. Press CPT
and then the unknown variable to solve it. Cash paid out is negative; cash
received is positive.</p>
<p>For monthly payments, use 2ND → I/Y, enter 12, and press ENTER. For BGN,
use 2ND → PMT, then 2ND → ENTER to switch, and 2ND → CPT to exit.</p>
<p>NPV opens the discount rate I. Enter the rate, press ↓, and then CPT. DATA
is 2ND → 7; STAT is 2ND → 8.</p>
<h3>Keyboard</h3>
<p>Digits and arithmetic work normally. Enter = equals; E = ENTER; C = CPT;
X = 2ND; Esc or Delete = CE|C; Backspace = erase one digit. N / I / V / T /
F select the five TVM variables.</p>
<p>Click the yellow DEL label to clear like CE|C. 2ND → ↑ keeps the worksheet
delete function.</p>
<h3>Settings</h3>
<p>2ND → decimal opens FORMAT. Use the arrows and 2ND → ENTER for DEG/RAD,
date style, number separators, and Chn/AOS.</p>"""


class MainWindow(QWidget):
    """The calculator window (portrait, fixed aspect ratio)."""

    def __init__(self) -> None:
        """Compose status ribbon + display + keypad."""
        super().__init__()
        self.setWindowTitle("BA II Plus")
        self.resize(int(DESIGN_W), int(DESIGN_H))
        self.setMinimumSize(int(DESIGN_W), int(DESIGN_H))
        self._aspect = DESIGN_W / DESIGN_H
        self._help_dialog: QDialog | None = None

        self.calc = Calculator()

        self.display = DisplayWidget()
        self.keypad = KeypadWidget()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, int(STATUS_H), 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self.display)
        layout.addWidget(self.keypad, 1)

        self.keypad.keyPressed.connect(self.on_key)
        self._keyboard_map()
        self._refresh_display()

    # ------------------------------------------------------------------
    # Top ribbon painting
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Paint the gray title ribbon."""
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        rect = self.rect()

        scale = self.width() / DESIGN_W
        status_h = STATUS_H * scale

        # --- Gray title ribbon (top 26px) ---
        painter.fillRect(QRectF(0, 0, rect.width(), status_h), STATUS_BG)
        title_font = QFont("Arial Narrow")
        title_font.setPixelSize(max(8, round(11 * scale)))
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QPen(STATUS_TEXT, 1))
        painter.drawText(
            QRectF(0, 0, rect.width(), status_h),
            Qt.AlignCenter,
            "FINANCIAL CALCULATOR",
        )

    # ------------------------------------------------------------------
    # Key wiring
    # ------------------------------------------------------------------

    def on_key(self, key_id: str) -> None:
        """Route a key press (from mouse or keyboard) to the engine."""
        if key_id == "menu":
            self._show_help()
            return
        self.calc.press_key(key_id)
        self._refresh_display()

    def _show_help(self) -> None:
        """Show keyboard and worksheet guidance from the menu key."""
        if self._help_dialog is None:
            dialog = QDialog(self)
            dialog.setWindowTitle("Financial calculator help")
            dialog.setModal(True)
            dialog.setMinimumWidth(420)

            text = QLabel(HELP_HTML, dialog)
            text.setWordWrap(True)
            text.setTextFormat(Qt.RichText)
            text.setOpenExternalLinks(False)

            close_button = QPushButton("Close", dialog)
            close_button.clicked.connect(dialog.accept)

            layout = QVBoxLayout(dialog)
            layout.setContentsMargins(18, 14, 18, 14)
            layout.setSpacing(12)
            layout.addWidget(text)
            layout.addWidget(close_button, 0, Qt.AlignRight)
            self._help_dialog = dialog

        self._help_dialog.show()
        self._help_dialog.raise_()
        self._help_dialog.activateWindow()

    def _refresh_display(self) -> None:
        """Update the LCD from the engine state."""
        state = self.calc.display_state()
        self.display.set_state(state)
        self.keypad.set_second_active(state.second)

    def resizeEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Enforce the fixed aspect ratio and scale the keypad."""
        # Keep the 360:780 ratio: derive height from width.
        w = self.width()
        h = round(w / self._aspect)
        if h != self.height():
            self.resize(w, h)
            return
        scale = w / DESIGN_W
        self.keypad.set_scale(scale)
        self.display.set_scale(scale)
        # Scale the display height (111 * scale) and status margin.
        self.display.setFixedHeight(round(DISPLAY_H * scale))
        layout = self.layout()
        if layout is not None:
            layout.setContentsMargins(0, round(STATUS_H * scale), 0, 0)
        super().resizeEvent(event)

    # ------------------------------------------------------------------
    # Keyboard mapping
    # ------------------------------------------------------------------

    def _keyboard_map(self) -> None:
        """Map physical keyboard keys to calculator key ids."""
        self._keys: dict[int, str] = {}

        for d in "0123456789":
            self._keys[ord(d)] = d
        self._keys[ord(".")] = "decimal"
        self._keys[Qt.Key_Plus] = "add"
        self._keys[Qt.Key_Minus] = "sub"
        self._keys[Qt.Key_Asterisk] = "mul"
        self._keys[Qt.Key_Slash] = "div"
        self._keys[ord("(")] = "lparen"
        self._keys[ord(")")] = "rparen"
        self._keys[Qt.Key_Return] = "equals"
        self._keys[Qt.Key_Enter] = "equals"
        self._keys[Qt.Key_Equal] = "equals"
        self._keys[Qt.Key_Escape] = "cec"
        self._keys[Qt.Key_Delete] = "cec"
        self._keys[Qt.Key_Up] = "up"
        self._keys[Qt.Key_Down] = "down"
        self._keys[Qt.Key_Backspace] = "right"

        letters = {
            Qt.Key_N: "n",
            Qt.Key_I: "iy",
            Qt.Key_V: "pv",
            Qt.Key_T: "pmt",
            Qt.Key_F: "fv",
            Qt.Key_C: "cpt",
            Qt.Key_E: "enter",
        }
        self._keys.update(letters)

        self._second_key = Qt.Key_X  # 'x' acts as the 2nd key

    def keyPressEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Handle physical keyboard input."""
        if event.modifiers() & (
            Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier
        ):
            super().keyPressEvent(event)
            return
        key = event.key()
        if key == self._second_key:
            self.calc.press_key("2nd")
            self._refresh_display()
            event.accept()
            return
        key_id = self._keys.get(key)
        if key_id is None and Qt.Key_0 <= key <= Qt.Key_9:
            key_id = str(key - Qt.Key_0)
        if key_id:
            self.on_key(key_id)
            event.accept()
        else:
            super().keyPressEvent(event)


def _load_qss() -> str:
    """Load the stylesheet text (from the packaged resource or file)."""
    try:
        base = sys._MEIPASS  # type: ignore[attr-defined]
    except AttributeError:
        base = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base, "styles.qss")
    try:
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    except OSError:
        return "QWidget { font-family: 'Segoe UI'; }"


def run_app() -> int:
    """Launch the calculator application (entry point).

    Returns:
        Process exit code.
    """
    app = QApplication(sys.argv)
    app.setStyleSheet(_load_qss())
    win = MainWindow()
    win.show()
    return app.exec()
