"""A page of a TuiTabs (what a click on a tab selects) offers its page control's actions on right click: Add page,
Pages editor, Select the page control; Add page then adds a sheet to the page control."""

import pytest

pytestmark = pytest.mark.gui


def test_a_page_offers_add_page_for_its_tabs():
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widgets
    from bloodwork_ide.design_model import DesignSession
    from bloodwork_ide.designer_canvas import FormCanvas
    doc = {"name": "MainForm", "caption": "TUI", "size": [800, 480], "kind": "Tui", "children": [
        {"type": "TuiTabs", "name": "tabs", "bounds": [0, 0, 600, 300], "props": {}, "children": [
            {"type": "TuiTabSheet", "name": "pg_one", "bounds": [0, 0, 100, 100], "props": {"caption": "One"}}]}]}
    s = DesignSession(doc)
    c = FormCanvas(s, live_render=False)
    s.select(["pg_one"])
    called = []
    handlers = {"add_page": lambda name=None: called.append(("add", name)),
                "pages_editor": lambda name=None: called.append(("pages", name))}
    menu = c.context_menu(c.mapToGlobal(c.rect().center()), handlers)
    acts = {a.text(): a for a in menu.actions()}
    assert {"Add page", "Pages editor…", "Select tabs"} <= set(acts)
    acts["Add page"].trigger()
    acts["Pages editor…"].trigger()
    acts["Select tabs"].trigger()
    menu.close()
    assert called == [("add", "tabs"), ("pages", "tabs")] and s.selection == ["tabs"]
