"""LCD display widget for the BA II Plus app.

Renders the wide pale-green calculator display (y=26..137 of the 780-tall
screen) with a vertical green gradient, a thin dark shadow line at the bottom,
and the large right-aligned value in a black segmented LCD font.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QLinearGradient, QPainter, QPen
from PySide6.QtWidgets import QWidget

from baiiplus.engine.state import DisplayState

# LCD gradient stops (top -> bottom)
LCD_TOP = QColor("#C3DCBC")
LCD_MID = QColor("#B6CFB1")
LCD_BOTTOM = QColor("#A1B89E")
LCD_SHADOW = QColor("#5A6B58")       # thin dark gray-green line at bottom
LCD_DARK = QColor("#102020")         # black etched digits/labels
LCD_DIM = QColor(120, 140, 105)      # faint inactive indicator
LCD_ERROR = QColor("#7a1a1a")


class DisplayWidget(QWidget):
    """Renders the calculator LCD (value + variable + indicators)."""

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the display widget."""
        super().__init__(parent)
        self._state = DisplayState()
        self.scale = 1.0
        self.setMinimumSize(360, 111)  # y=26..137 at design scale

    def set_scale(self, scale: float) -> None:
        """Set the render scale factor (window width / 360)."""
        if abs(scale - self.scale) > 1e-6:
            self.scale = scale
            self.update()

    def set_state(self, state: DisplayState) -> None:
        """Update the display from a :class:`DisplayState`."""
        self._state = state
        self.update()

    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Paint the LCD."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.scale, self.scale)
        rect = QRectF(0, 0, 360, 111)

        # Vertical green gradient across the whole display.
        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        grad.setColorAt(0.0, LCD_TOP)
        grad.setColorAt(0.5, LCD_MID)
        grad.setColorAt(1.0, LCD_BOTTOM)
        painter.fillRect(rect, grad)

        # Thin dark gray-green shadow line at the bottom of the display.
        painter.setPen(QPen(LCD_SHADOW, 2.0))
        painter.drawLine(rect.left(), rect.bottom() - 1, rect.right(), rect.bottom() - 1)

        state = self._state

        # Indicators row (top-left).
        self._draw_indicators(painter, rect, state)

        # Value (right-aligned, large, ~8px from right edge).
        text = state.text or "0.00"
        value_font = QFont("Consolas")
        value_font.setPixelSize(40)
        value_font.setBold(True)
        painter.setFont(value_font)
        painter.setPen(QPen(LCD_DARK if not state.error else LCD_ERROR, 1))
        painter.drawText(
            QRectF(rect.left() + 8, rect.top() + 40, rect.width() - 16, 60),
            Qt.AlignRight | Qt.AlignVCenter,
            text,
        )

        # Variable name label (e.g. N=, PV=, BAL=) on the left, vertical middle.
        if state.varname:
            name_font = QFont("Consolas")
            name_font.setPixelSize(20)
            name_font.setBold(True)
            painter.setFont(name_font)
            painter.setPen(QPen(LCD_DARK, 1))
            painter.drawText(
                QRectF(rect.left() + 12, rect.top() + 40, 90, 60),
                Qt.AlignLeft | Qt.AlignVCenter,
                state.varname + "=",
            )

    def _draw_indicators(self, painter: QPainter, rect: QRectF, state: DisplayState) -> None:
        """Draw the small indicator words along the top of the LCD."""
        font = QFont("Consolas")
        font.setPixelSize(10)
        font.setBold(True)
        painter.setFont(font)

        labels: list[tuple[str, bool]] = [
            ("2nd", state.second),
            ("BGN", state.bgn),
            ("DEG" if state.deg else "RAD", True),
        ]
        if state.compute:
            labels.append(("CPT", True))
        if state.enter:
            labels.append(("ENT", True))
        if state.set_:
            labels.append(("SET", True))

        x = rect.left() + 8
        y = rect.top() + 5
        for label, on in labels:
            painter.setPen(QPen(LCD_DARK if on else LCD_DIM, 1))
            painter.drawText(QRectF(x, y, 28, 12), Qt.AlignLeft | Qt.AlignTop, label)
            x += 30