"""Tests for desktop keyboard shortcuts."""

import pytest
from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QKeyEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from baiiplus.ui.main_window import MainWindow


@pytest.fixture
def window(monkeypatch):
    """Construct a window without requiring a visible desktop."""
    monkeypatch.setenv("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])
    calculator = MainWindow()
    yield calculator
    calculator.close()
    # Retain the application until after the widget is closed.
    assert app is not None


def test_delete_clears_like_cec_and_keeps_up_navigation(window):
    for key in "123":
        window.on_key(key)
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier))
    assert window.calc.display_text() == "0.00"

    for key in ("2", "add", "3", "equals"):
        window.on_key(key)
    assert window.calc.display_text() == "5.00"

    # The second function of Up remains the calculator's original DEL.
    window.on_key("cec")
    for key in "123":
        window.on_key(key)
    window.on_key("2nd")
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Up, Qt.NoModifier))
    assert window.calc.display_text() == "12"

    # Up still navigates normally when 2ND is not active.
    window.on_key("cf")
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Down, Qt.NoModifier))
    assert window.calc.display_state().varname == "C01"
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Up, Qt.NoModifier))
    assert window.calc.display_state().varname == "CFo"


@pytest.mark.parametrize("control", ["cec", "delete"])
def test_clear_controls_preserve_then_clear_a_pending_calculation(window, control):
    def clear():
        if control == "cec":
            window.on_key("cec")
        else:
            window.keyPressEvent(
                QKeyEvent(QEvent.KeyPress, Qt.Key_Delete, Qt.NoModifier)
            )

    for key in ("5", "add", "1", "2"):
        window.on_key(key)
    clear()
    assert window.calc.display_text() == "0.00"
    for key in ("3", "equals"):
        window.on_key(key)
    assert window.calc.display_text() == "8.00"

    window.on_key("cec")
    for key in ("5", "add", "1", "2"):
        window.on_key(key)
    clear()
    clear()
    for key in ("3", "equals"):
        window.on_key(key)
    assert window.calc.display_text() == "3.00"


def test_backspace_erases_one_digit_without_changing_up_navigation(window):
    for key in "123":
        window.on_key(key)
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_Backspace, Qt.NoModifier)
    window.keyPressEvent(event)
    assert event.isAccepted()
    assert window.calc.display_text() == "12"

    window.on_key("cf")
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Down, Qt.NoModifier))
    window.keyPressEvent(QKeyEvent(QEvent.KeyPress, Qt.Key_Up, Qt.NoModifier))
    assert window.calc.display_state().varname == "CFo"


@pytest.mark.parametrize(
    ("qt_key", "expected_key"),
    [
        (Qt.Key_N, "n"),
        (Qt.Key_I, "iy"),
        (Qt.Key_V, "pv"),
        (Qt.Key_T, "pmt"),
        (Qt.Key_F, "fv"),
        (Qt.Key_C, "cpt"),
        (Qt.Key_E, "enter"),
    ],
)
def test_letter_shortcuts_reach_the_expected_calculator_key(
    window, monkeypatch, qt_key, expected_key
):
    pressed = []
    monkeypatch.setattr(window, "on_key", pressed.append)
    event = QKeyEvent(QEvent.KeyPress, qt_key, Qt.NoModifier)
    window.keyPressEvent(event)
    assert event.isAccepted()
    assert pressed == [expected_key]


def test_x_shortcut_toggles_second(window):
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_X, Qt.NoModifier)
    window.keyPressEvent(event)
    assert event.isAccepted()
    assert window.calc.display_state().second is True


def test_modified_letter_shortcuts_are_not_consumed(window, monkeypatch):
    pressed = []
    monkeypatch.setattr(window, "on_key", pressed.append)
    event = QKeyEvent(QEvent.KeyPress, Qt.Key_C, Qt.ControlModifier)
    window.keyPressEvent(event)
    assert pressed == []


def test_clicking_yellow_del_label_emits_cec(window):
    emitted = []
    window.keypad.keyPressed.connect(emitted.append)
    window.show()
    QApplication.processEvents()
    for key in ("5", "add", "1", "2"):
        window.on_key(key)
    # DEL is above the Up key at design x=150..210, y=2..24.
    assert window.keypad._hit_test(180, 13) == "del_clear"
    QTest.mouseClick(window.keypad, Qt.LeftButton, pos=QPoint(180, 13))
    assert emitted == ["cec"]
    assert window.calc.display_text() == "0.00"
    for key in ("3", "equals"):
        window.on_key(key)
    assert window.calc.display_text() == "8.00"

    window.on_key("cec")
    for key in ("5", "add", "1", "2"):
        window.on_key(key)
    QTest.mouseClick(window.keypad, Qt.LeftButton, pos=QPoint(180, 13))
    QTest.mouseClick(window.keypad, Qt.LeftButton, pos=QPoint(180, 13))
    for key in ("3", "equals"):
        window.on_key(key)
    assert window.calc.display_text() == "3.00"
    assert emitted == ["cec", "cec", "cec"]


def test_menu_opens_help_dialog(window):
    window.on_key("menu")
    QApplication.processEvents()
    assert window._help_dialog is not None
    assert window._help_dialog.isVisible()
    window._help_dialog.close()


def test_format_display_matches_browser_labels(window):
    for key in ("2nd", "decimal"):
        window.on_key(key)
    state = window.calc.display_state()
    assert state.varname == "DEC"
    assert state.text == "2"
    window.on_key("down")
    state = window.calc.display_state()
    assert state.varname == ""
    assert state.text == "DEG"


def test_bgn_and_reset_prompts_match_browser_display(window):
    for key in ("2nd", "pmt"):
        window.on_key(key)
    state = window.calc.display_state()
    assert state.text == "END"
    assert state.varname == ""

    for key in ("2nd", "enter"):
        window.on_key(key)
    assert window.calc.display_state().text == "BGN"
    for key in ("2nd", "cpt", "2nd", "sign"):
        window.on_key(key)
    state = window.calc.display_state()
    assert state.text == "RST ?"
    assert state.varname == ""
    assert state.enter is True
