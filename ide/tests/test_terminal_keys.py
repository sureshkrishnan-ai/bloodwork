"""The IDE's terminal pane hands a TUI app its keys, menu keys included: F10, Alt+letter (also when Qt gives no
text for it), Ctrl+letter."""

import pytest
from qtpy.QtCore import QEvent, Qt
from qtpy.QtGui import QKeyEvent

pytestmark = pytest.mark.gui


@pytest.fixture
def view():
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widget
    from bloodwork_ide.terminal_pane import TerminalView
    v = TerminalView()
    v.sent = []
    v.proc = object()                   # a program is running: keys go to it
    v.send = v.sent.append
    yield v
    v.proc = None


def press(v, key, mods=Qt.NoModifier, text=""):
    v.keyPressEvent(QKeyEvent(QEvent.KeyPress, key, mods, text))


def test_menu_keys_reach_the_program(view):
    press(view, Qt.Key_F10)
    press(view, Qt.Key_H, Qt.AltModifier, "")          # Qt sends no text for Alt+H on some desktops
    press(view, Qt.Key_F, Qt.AltModifier, "f")
    press(view, Qt.Key_Q, Qt.ControlModifier, "")
    assert view.sent == [b"\x1b[21~", b"\x1bh", b"\x1bf", b"\x11"]


def test_shortcut_override_is_taken_while_a_program_runs(view):
    e = QKeyEvent(QEvent.ShortcutOverride, Qt.Key_F10, Qt.NoModifier)
    assert view.event(e) and e.isAccepted()
