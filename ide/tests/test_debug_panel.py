"""The Debug pane's variables on a real native program (C) under gdb: they load without a click, what the user opened
opens again at the next stop, a value that changed since the last stop is marked, and the frame's values go to
the editor's inline display (debug/panel.py, plugins/debug.py inline_texts)."""

import os
import shutil
import subprocess
import time

import pytest
from qtpy.QtWidgets import QApplication

from bloodwork_ide.debug.panel import DebugPanel
from bloodwork_ide.debug.session import DebugSession
from bloodwork_ide.plugins.debug import adapter_command, gdb_version, inline_texts, watch_expression

from test_debug_session import PROGRAM

pytestmark = pytest.mark.skipif(not shutil.which("cc") or (gdb_version() or (0, 0)) < (14, 0),
                                reason="needs a C compiler and gdb 14+")


#: A few lines with names on them, for the editor's inline values (inline_texts only reads the text).
SNIPPET = """\
fn total(xs: &[i64]) -> i64 {
    let mut sum = 0;
    for x in xs {
        sum += x;
    }
    sum
}
"""


def _wait(app, cond, seconds=30):
    end = time.time() + seconds
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(0.02)
    return cond()


def _rows(panel):
    """{path: (value, changed)} of every loaded variable row."""
    out = {}

    def walk(item):
        for k in range(item.childCount()):
            c = item.child(k)
            if c.text(0) not in ("…", "(error)"):
                out[panel._path(c)] = (c.text(1), c.font(1).bold())
                walk(c)
    for i in range(panel.vars.topLevelItemCount()):
        walk(panel.vars.topLevelItem(i))
    return out


def test_values_load_reopen_and_mark_changes(tmp_path):
    app = QApplication.instance() or QApplication([])
    src = tmp_path / "main.c"
    src.write_text(PROGRAM)
    exe = tmp_path / "prog"
    subprocess.run(["cc", "-g", "-O0", str(src), "-o", str(exe)], check=True)
    argv, env = adapter_command()
    s = DebugSession(breakpoints={str(src): [(7, None)]}, adapter=argv, adapter_env=env,
                     launch={"program": str(exe), "args": [], "cwd": str(tmp_path), "env": dict(os.environ),
                             "stop_at_main": (gdb_version() or (0, 0)) < (16, 0)})
    panel = DebugPanel()
    panel.session = s
    sent = []
    panel.sig_values.connect(sent.append)
    s.sig_stopped.connect(lambda info: (panel.set_state("paused"), panel.show_stopped(info)))
    s.start()
    try:
        assert _wait(app, lambda: ("Locals", "sum") in _rows(panel) and ("Arguments", "xs") in _rows(panel))
        rows = _rows(panel)
        assert rows[("Locals", "sum")] == ("0", False)                 # no click needed
        assert sent and sent[-1].get("sum") == "0" and "xs" in sent[-1]
        xs = next(panel.vars.topLevelItem(i) for i in range(panel.vars.topLevelItemCount())
                  if panel.vars.topLevelItem(i).text(0) == "Arguments").child(0)
        xs.setExpanded(True)                                          # the user opens xs
        assert _wait(app, lambda: any(len(p) == 3 and p[:2] == ("Arguments", "xs") for p in _rows(panel)))

        s.continue_()                                                 # the loop's next turn
        assert _wait(app, lambda: _rows(panel).get(("Locals", "sum"), ("0",))[0] == "3")
        rows = _rows(panel)
        assert rows[("Locals", "sum")] == ("3", True)                  # changed since the last stop: marked
        assert rows[("Arguments", "xs")][1] is False                  # unchanged: plain
        assert _wait(app, lambda: any(len(p) == 3 and p[:2] == ("Arguments", "xs") for p in _rows(panel)))
    finally:
        s.end(terminate=True)
        _wait(app, lambda: s.state == "ended", 10)
        s.close()

    lines = SNIPPET.splitlines()
    shown = inline_texts(lambda n: lines[n - 1], 4, {"sum": "3", "x": "0x55: 4", "xs": "&[i64](size=3)"})
    assert shown == {1: "xs = &[i64](size=3)", 2: "sum = 3", 3: "x = 0x55: 4, xs = &[i64](size=3)", 4: "sum = 3, x = 0x55: 4"}


def test_add_to_watch_takes_the_selection_or_the_name_under_the_pointer():
    from qtpy.QtGui import QTextCursor
    from qtpy.QtWidgets import QPlainTextEdit
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widgets
    ed = QPlainTextEdit()
    ed.resize(600, 200)
    ed.setPlainText("        let total = self.count + step;\n")
    c = ed.textCursor()
    c.setPosition(20)
    c.setPosition(30, QTextCursor.KeepAnchor)
    ed.setTextCursor(c)
    assert watch_expression(ed, ed.cursorRect(c).center()) == "self.count"
    c.clearSelection()
    ed.setTextCursor(c)
    at = QTextCursor(ed.document())
    at.setPosition(13)                                                  # inside "total"
    assert watch_expression(ed, ed.cursorRect(at).center()) == "total"
