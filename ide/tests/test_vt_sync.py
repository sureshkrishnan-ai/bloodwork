"""Synchronized output (mode 2026): a frame the program is still drawing is never painted half-done."""

from bloodwork_ide.vt import Screen


def _text(lines) -> str:
    return "\n".join("".join(run[0] for run in row) for row in lines)


def test_decrqm_reports_2026_supported():
    s = Screen(20, 4)
    got = []
    s.reply = got.append
    s.feed("\x1b[?2026$p")
    s.feed("\x1b[?2026h\x1b[?2026$p\x1b[?2026l")
    assert got == ["\x1b[?2026;2$y", "\x1b[?2026;1$y"]


def test_terminal_paints_the_last_whole_frame():
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widget
    from bloodwork_ide.terminal_pane import TerminalView
    t = TerminalView()
    t.resize(400, 200)
    t.screen.feed("> hello")
    t.grab()
    t.screen.feed("\x1b[?2026h\x1b[2J\x1b[H> hel")      # the program erased and is redrawing
    t.grab()
    assert "> hello" in _text(t._frame[0])
    t.screen.feed("lo world\x1b[?2026l")
    t.grab()
    assert "> hello world" in _text(t._frame[0])
