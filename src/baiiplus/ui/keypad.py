"""Keypad widget for the BA II Plus app.

Renders the entire keypad (dark matte body, raised dark-gray keys, and the
muted-yellow 2nd-function labels that sit *above* each key in the gaps
between rows) in a single custom-painted widget. Keys are laid out with the
exact pixel geometry from the design spec and hit-tested on click.

Design coordinates (360 x 601 local space, body y=137..738 of the 780-tall
screen):
    - columns start at x = 6, 78, 150, 222, 294
    - normal rows start at y = 26, 92, 158, 224, 290, 356, 422, 488, 554
      (i.e. ROW_Y in screen space minus the 137 body offset)
    - each normal key is 60x40; the "=" key is 60x106.

All painting is done in design coordinates and scaled by ``self.scale`` so the
whole calculator rescales proportionally when the window is resized.
"""

from __future__ import annotations

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
)
from PySide6.QtWidgets import QWidget

from baiiplus.spec.keymap import (
    BUTTON_H,
    BUTTON_W,
    COL_X,
    EQUALS_H,
    KEYMAP,
    ROW_Y,
    KeySpec,
)

# ---------------------------------------------------------------------------
# Colors (from the design spec)
# ---------------------------------------------------------------------------
BODY_TOP = QColor("#646464")
BODY_BOTTOM = QColor("#585858")

BTN_OUTLINE = QColor("#232323")
BTN_TOP = QColor("#656565")
BTN_MID = QColor("#565656")
BTN_BOTTOM = QColor("#414141")
BTN_TEXT = QColor("#F2F2F2")

GOLD_TOP = QColor("#E1DD70")
GOLD_MID = QColor("#D4D160")
GOLD_BOTTOM = QColor("#A39E38")
GOLD_TEXT = QColor("#3A3A22")

YELLOW_LABEL = QColor("#D4D160")
ACTIVE_BORDER = QColor(212, 209, 96)

BODY_OFFSET = 137.0  # keypad local space starts below the display
BODY_H = 643.0       # body height (y=137..780)
DEL_LABEL_ID = "del_clear"


def key_rect(spec: KeySpec) -> QRectF:
    """Return a key's design-space rectangle (local keypad coordinates)."""
    x = COL_X[spec.col]
    y = ROW_Y[spec.row] - BODY_OFFSET
    # The "=" key spans two rows (40 + 26 gap + 40 = 106px).
    h = EQUALS_H if spec.height > 1 else BUTTON_H
    return QRectF(x, y, BUTTON_W, h)


class KeypadWidget(QWidget):
    """The full keypad: body, keys, and yellow 2nd-function labels."""

    keyPressed = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        """Initialize the keypad."""
        super().__init__(parent)
        self.scale = 1.0
        self._second_active = False
        self._pressed_key: str | None = None

        # Cache key rects for painting / hit-testing.
        self._keys = list(KEYMAP)
        self._rects = {k.id: key_rect(k) for k in self._keys}
        up_rect = self._rects["up"]
        self._del_label_rect = QRectF(
            up_rect.left(), up_rect.top() - 24.0, up_rect.width(), 22.0
        )
        self.setMinimumSize(360, int(BODY_H))
        self.setCursor(Qt.PointingHandCursor)

    # ------------------------------------------------------------------
    # Sizing
    # ------------------------------------------------------------------

    def set_scale(self, scale: float) -> None:
        """Set the render scale factor (window width / 360)."""
        if abs(scale - self.scale) > 1e-6:
            self.scale = scale
            self.update()

    # ------------------------------------------------------------------
    # Mouse handling
    # ------------------------------------------------------------------

    def mousePressEvent(self, event) -> None:  # noqa: N802
        """Track press for the raised-key effect."""
        key_id = self._hit_test(event.position().x(), event.position().y())
        if key_id:
            self._pressed_key = key_id
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        """Emit keyPressed on release if still over the key."""
        key_id = self._hit_test(event.position().x(), event.position().y())
        released = self._pressed_key
        self._pressed_key = None
        self.update()
        if key_id and key_id == released:
            self.keyPressed.emit("cec" if key_id == DEL_LABEL_ID else key_id)
        super().mouseReleaseEvent(event)

    def _hit_test(self, dx: float, dy: float) -> str | None:
        """Map device coords to a key or clickable DEL-label action."""
        x = dx / self.scale
        y = dy / self.scale
        if self._del_label_rect.contains(x, y):
            return DEL_LABEL_ID
        for spec in self._keys:
            if self._rects[spec.id].contains(x, y):
                return spec.id
        return None

    # ------------------------------------------------------------------
    # State
    # ------------------------------------------------------------------

    def set_second_active(self, active: bool) -> None:
        """Highlight keys with 2nd functions when the 2nd shift is active."""
        if active != self._second_active:
            self._second_active = active
            self.update()

    # ------------------------------------------------------------------
    # Painting
    # ------------------------------------------------------------------

    def paintEvent(self, event) -> None:  # noqa: N802 (Qt naming)
        """Paint the body, keys, and yellow 2nd labels."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.scale, self.scale)

        self._paint_body(painter)
        # Yellow 2nd-function labels first (they sit in the gaps, behind keys).
        self._paint_labels(painter)
        for spec in self._keys:
            self._paint_key(painter, spec)

    def _paint_body(self, painter: QPainter) -> None:
        """Matte dark plastic body with a subtle vertical gradient."""
        rect = QRectF(0, 0, 360, BODY_H)
        grad = QLinearGradient(0, rect.top(), 0, rect.bottom())
        grad.setColorAt(0.0, BODY_TOP)
        grad.setColorAt(1.0, BODY_BOTTOM)
        painter.fillRect(rect, grad)

    def _paint_labels(self, painter: QPainter) -> None:
        """Muted-yellow 2nd-function labels above each key."""
        font = QFont("Arial Narrow")
        font.setPixelSize(12)
        font.setBold(True)
        font.setStretch(87)
        painter.setFont(font)
        painter.setPen(QPen(YELLOW_LABEL, 1))

        for spec in self._keys:
            if not spec.label_2nd:
                continue
            rect = self._rects[spec.id]
            label_rect = QRectF(
                rect.left(),
                rect.top() - 24.0,
                rect.width(),
                22.0,
            )
            painter.drawText(label_rect, Qt.AlignCenter, spec.label_2nd)

    def _paint_key(self, painter: QPainter, spec: KeySpec) -> None:
        """Paint a single raised key."""
        rect = self._rects[spec.id]

        pressed = spec.id == self._pressed_key
        if pressed:
            face = QRectF(rect.left(), rect.top() + 1.5, rect.width(), rect.height() - 2.0)
        else:
            face = QRectF(rect)

        is_gold = spec.id == "2nd"

        # Key body: rounded rect with radius 9.
        radius = 9.0
        if is_gold:
            grad = QLinearGradient(0, face.top(), 0, face.bottom())
            grad.setColorAt(0.0, GOLD_TOP)
            grad.setColorAt(0.5, GOLD_MID)
            grad.setColorAt(1.0, GOLD_BOTTOM)
        else:
            grad = QLinearGradient(0, face.top(), 0, face.bottom())
            grad.setColorAt(0.0, BTN_TOP)
            grad.setColorAt(0.5, BTN_MID)
            grad.setColorAt(1.0, BTN_BOTTOM)

        painter.setPen(QPen(BTN_OUTLINE, 1.0))
        painter.setBrush(grad)
        painter.drawRoundedRect(face, radius, radius)

        # Faint light line along the upper inside edge.
        painter.setPen(QPen(QColor(255, 255, 255, 26), 1.0))
        inner = face.adjusted(2.0, 1.0, -2.0, 0.0)
        painter.drawLine(inner.topLeft(), inner.topRight())

        # Faint dark shadow at the bottom inside edge.
        painter.setPen(QPen(QColor(0, 0, 0, 40), 1.0))
        bot = face.adjusted(2.0, face.height() - 1.0, -2.0, face.height() - 1.0)
        painter.drawLine(bot.topLeft(), bot.topRight())

        # 2nd-active highlight border on keys that have a 2nd function.
        if self._second_active and spec.label_2nd:
            painter.setPen(QPen(ACTIVE_BORDER, 1.5))
            painter.setBrush(Qt.NoBrush)
            painter.drawRoundedRect(face.adjusted(0.5, 0.5, -0.5, -0.5), radius, radius)

        # Primary label.
        text_color = GOLD_TEXT if is_gold else BTN_TEXT
        font = QFont("Arial Narrow")
        font.setPixelSize(16)
        font.setBold(True)
        font.setStretch(84)
        if spec.id == "cec":
            font.setPixelSize(12)
        if spec.id == "sign":
            font.setPixelSize(13)
        painter.setFont(font)
        painter.setPen(QPen(text_color, 1))
        painter.drawText(face, Qt.AlignCenter, spec.label)
