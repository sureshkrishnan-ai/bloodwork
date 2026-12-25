"""The Qt designer canvas and Object Inspector over the designer's render of Blood forms (offscreen Qt)."""

import pytest
from qtpy.QtCore import QPoint, Qt
from qtpy.QtGui import QMouseEvent
from qtpy.QtWidgets import QApplication

from bloodwork_ide.design_model import DesignSession

pytestmark = [pytest.mark.needs_cli, pytest.mark.gui]


@pytest.fixture(scope="module")
def app():
    a = QApplication.instance() or QApplication([])
    yield a


def mouse(widget, kind, pos, button=Qt.LeftButton, buttons=None, mods=Qt.NoModifier):
    t = {"press": QMouseEvent.MouseButtonPress, "move": QMouseEvent.MouseMove,
         "release": QMouseEvent.MouseButtonRelease, "double": QMouseEvent.MouseButtonDblClick}[kind]
    ev = QMouseEvent(t, QPoint(*pos), button, buttons if buttons is not None else button, mods)
    QApplication.sendEvent(widget, ev)


def canvas_for(app, path, palette):
    from bloodwork_ide.designer_canvas import FormCanvas
    s = DesignSession.open(path, palette)
    c = FormCanvas(s, live_render=False)
    c.render_sync()
    return s, c


CALC = ("calculator", "main_form.form")


def test_render_and_select_by_click(app, project_copy, palette):
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    assert c.image is not None and c.image.width() > 0
    r = s.abs_rect("btn_7")
    mouse(c.overlay, "press", (r[0] + 5, r[1] + 5))
    mouse(c.overlay, "release", (r[0] + 5, r[1] + 5))
    assert s.selection == ["btn_7"]


def test_drag_moves_with_grid_snap_and_one_undo_step(app, project_copy, palette):
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    x, y, w, h = s.find("btn_7")["bounds"]
    r = s.abs_rect("btn_7")
    start = (r[0] + 6, r[1] + 6)
    mouse(c.overlay, "press", start)
    for dx in (5, 13, 21, 37):
        mouse(c.overlay, "move", (start[0] + dx, start[1] + dx), button=Qt.NoButton, buttons=Qt.LeftButton)
    mouse(c.overlay, "release", (start[0] + 37, start[1] + 37))
    gx, gy = c.overlay.grid()
    nx, ny, nw, nh = s.find("btn_7")["bounds"]
    assert (nw, nh) == (w, h) and (nx, ny) != (x, y)
    assert (nx % gx, ny % gy) == (0, 0)
    s.undo()
    assert s.find("btn_7")["bounds"][:2] == [x, y]


def test_place_from_palette(app, project_copy, palette):
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    n = len(list(s.walk()))
    c.set_pending_type("Switch")
    mouse(c.overlay, "press", (40, 410))
    mouse(c.overlay, "release", (40, 410))
    new = s.selection[0]
    assert s.type_of(new) == "Switch" and len(list(s.walk())) == n + 1
    gx, gy = c.overlay.grid()
    b = s.find(new)["bounds"]
    assert b[0] % gx == 0 and b[1] % gy == 0
    assert c.pending_type is None
    s.undo()
    assert len(list(s.walk())) == n


def test_tui_form_snaps_to_cells(app, project_copy, palette):
    p = project_copy("tui-mail")
    s, c = canvas_for(app, p / "main_form.form", palette)
    assert s.kind == "tui"
    c.set_pending_type("TuiButton")
    mouse(c.overlay, "press", (333, 447))
    mouse(c.overlay, "release", (333, 447))
    b = s.find(s.selection[0])["bounds"]
    gx, gy = c.overlay.grid()
    assert b[0] % gx == 0 and b[1] % gy == 0
    c.set_pending_type("Button")      # window controls are refused on a TUI form
    n = len(list(s.walk()))
    mouse(c.overlay, "press", (100, 300))
    mouse(c.overlay, "release", (100, 300))
    assert len(list(s.walk())) == n


def test_inspector_edits_property_and_events(app, project_copy, palette):
    from bloodwork_ide.inspector_widget import InspectorWidget
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    insp = InspectorWidget()
    insp.set_session(s)
    s.select(["btn_7"])
    ed = insp._editors["caption"]
    ed.setText("Seven")
    ed.editingFinished.emit()
    assert s.get_prop("btn_7", "caption") == "Seven"
    assert insp.events.topLevelItemCount() >= 1
    names = [insp.events.topLevelItem(i).text(0) for i in range(insp.events.topLevelItemCount())]
    assert "on_click" in names
    jumped = []
    insp.sig_goto_handler.connect(lambda t, e: jumped.append((t, e)))
    it = insp.events.topLevelItem(names.index("on_click"))
    insp._event_double(it, 0)
    assert jumped == [("btn_7", "on_click")]
    insp._editors["$b0"].setValue(40)
    assert s.find("btn_7")["bounds"][0] == 40
    s.select([])
    insp._editors["$caption"].setText("Calc")
    insp._editors["$caption"].editingFinished.emit()
    assert s.doc["caption"] == "Calc"


def test_the_kind_row_names_bloodcell(app, project_copy, palette):
    from qtpy.QtWidgets import QLineEdit
    from bloodwork_ide.inspector_widget import InspectorWidget
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    insp = InspectorWidget()
    insp.set_session(s)
    s.select([])
    app.processEvents()
    texts = [e.text() for e in insp.findChildren(QLineEdit)]
    assert "Bloodcell form (.form)" in texts
    assert not any("Blood" + "Shell" in x or "Rus" + "ty" in x for x in texts)


def test_shape_editor_dialog_writes_rows_back(app):
    from bloodwork_ide.prop_editors import ShapeEditorDialog
    dlg = ShapeEditorDialog("x.panels", {"shape": "pairs", "a": "Text", "b": "Width", "sep": ":"}, "Ready\nPage:120")
    assert dlg.table.rowCount() == 2
    dlg.table.item(1, 1).setText("90")
    assert dlg.value()[0] == "Ready\nPage:90"


def test_drag_with_inspector_open_refreshes_once_after_the_moves(app, project_copy, palette):
    """Dragging a control with the Inspector showing it: no refresh inside the mouse handler (it used to
    re-deliver the move and recurse), and the bounds editors show the new place once the loop runs."""
    from bloodwork_ide.inspector_widget import InspectorWidget
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    insp = InspectorWidget()
    insp.set_session(s)
    r = s.abs_rect("btn_7")
    start = (r[0] + 5, r[1] + 5)
    mouse(c.overlay, "press", start)
    assert s.selection == ["btn_7"]
    calls = []
    real = insp.refresh_values
    insp.refresh_values = lambda: (calls.append(1), real())[1]
    for dx in range(4, 80, 4):
        mouse(c.overlay, "move", (start[0] + dx, start[1]), button=Qt.NoButton, buttons=Qt.LeftButton)
    assert calls == []                      # nothing ran inside the moves
    app.processEvents()
    assert len(calls) == 1                  # one coalesced refresh for the whole burst
    mouse(c.overlay, "release", (start[0] + 76, start[1]))
    app.processEvents()
    assert insp._editors["$b0"].value() == s.find("btn_7")["bounds"][0]


def test_refreshing_the_inspector_never_writes_a_property_back(app, project_copy, palette):
    """Selecting a control with a colour once recursed: the colour editor's inner line edit was not
    signal-blocked during a refresh, so it stored the value again, which posted another refresh."""
    from bloodwork_ide.inspector_widget import InspectorWidget
    p = project_copy(CALC[0])
    s, c = canvas_for(app, p / CALC[1], palette)
    insp = InspectorWidget()
    insp.set_session(s)
    writes = []
    real = s.set_prop
    s.set_prop = lambda *a, **k: (writes.append(a), real(*a, **k))[1]
    colour_editors = 0
    for node, _ in list(s.walk()) + list(s.walk_components()):
        s.select([node["name"]])
        app.processEvents()
        colour_editors += sum(1 for ed in insp._editors.values() if ed is not None and hasattr(ed, "_line"))
        insp.refresh_values()
        app.processEvents()
    assert writes == []
    assert colour_editors > 0, "the form has a colour property to refresh"


def test_double_click_puts_the_caret_inside_the_handler(app):
    """Going to a handler puts the caret on an indented line inside its braces: a new stub has that line, and an
    old empty one (`{` then `}`) gets it, rather than leaving the caret after the closing brace."""
    from qtpy.QtWidgets import QPlainTextEdit
    from bloodwork_ide.plugins.designer import caret_into_handler, handler_line
    for src in ("namespace calc\n\nfn btn_save_click(mut frmMain: MainForm) {\n}\n",          # an old empty stub
                "namespace calc\n\nfn btn_save_click(mut frmMain: MainForm) {\n    \n}\n",    # a new one
                "namespace calc\n\nfn btn_save_click(mut frmMain: MainForm) {\n\n}\n"):        # spaces lost
        ed = QPlainTextEdit()
        ed.setPlainText(src)
        line = handler_line(src, "btn_save_click")
        caret_into_handler(ed, src, line)
        cur = ed.textCursor()
        block = cur.block()
        assert block.blockNumber() == line, src                    # the line after the signature
        assert block.text().strip() == "", (src, block.text())
        ed.insertPlainText("save()")
        assert "fn btn_save_click(mut frmMain: MainForm) {\n" in ed.toPlainText()
        assert "save()\n}" in ed.toPlainText()


def test_python_tools_are_out_of_the_ide(app):
    """Bloodwork is not a Python IDE: Spyder's Python plugins are switched off and their menu items and panes go."""
    from qtpy.QtWidgets import QMainWindow, QMenu
    from bloodwork_ide import debrand

    class Conf:
        def __init__(self):
            self.set_calls = {}

        def set(self, section, option, value):
            self.set_calls[(section, option)] = value

    conf = Conf()
    for section in debrand.DISABLED_PLUGINS:
        conf.set(section, "enable", False)
    assert conf.set_calls[("variable_explorer", "enable")] is False and ("pylint", "enable") in conf.set_calls
    win = QMainWindow()
    tools = win.menuBar().addMenu("Tools")
    for t in ("PYTHONPATH manager", "User environment variables", "Preferences", "Bloodwork Settings…"):
        tools.addAction(t)
    debug = win.menuBar().addMenu("Debug")
    for t in ("Toggle breakpoint", "New console (default settings)", "Restart kernel", "Remove all variables"):
        debug.addAction(t)
    view = win.menuBar().addMenu("View")
    panes = QMenu("Panes", view)
    for t in ("Editor", "IPython Console", "Debugger", "Debug"):
        panes.addAction(t)
    view.addMenu(panes)
    debrand.cleanup(win)
    left = lambda m: [a.text() for a in m.actions()]   # noqa: E731
    assert left(tools) == ["Preferences", "Bloodwork Settings…"]
    assert left(debug) == ["Toggle breakpoint"]
    assert left(panes) == ["Editor", "Debug"]                 # Bloodwork's Debug pane stays
