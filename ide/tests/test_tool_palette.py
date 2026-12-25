"""The Component Palette (tool_palette.ToolPalette): Delphi-style page tabs of icon buttons, a search across every
page, the pointer, captions, the TUI palette for terminal forms, and an icon for every component."""

from __future__ import annotations

import os

import pytest


@pytest.fixture
def app():
    from qtpy.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_every_component_has_an_icon():
    from bloodwork_ide import bloodcli
    by = {c["type"]: c for c in bloodcli.CONTROLS}
    missing = [t for p in bloodcli.PALETTE["pages"] for t in p["types"]
               if not (by[t].get("icon") and os.path.isfile(by[t]["icon"]))]
    assert not missing


@pytest.mark.gui
def test_pages_icons_search_and_placing(app):
    from qtpy.QtCore import Qt
    from qtpy.QtTest import QTest
    from bloodwork_ide import bloodcli
    from bloodwork_ide.designer_canvas import PALETTE_MIME
    from bloodwork_ide.tool_palette import ROLE_TYPE, PageView, ToolPalette
    w = ToolPalette(captions=False)
    w.resize(300, 400)
    w.show()
    app.processEvents()
    assert not hasattr(w, "tree"), "no tree view palette any more"
    forms_pages = [p["name"] for p in bloodcli.PALETTE["pages"] if p["name"] != "TUI"]
    assert w.page_names() == forms_pages
    assert all(isinstance(v, PageView) for v in w.views)
    assert w.page_counts()["Basic"] >= 10 and sum(w.page_counts().values()) >= 90
    # one icon per button, no caption unless asked
    v = w.views[0]
    it = v.model().item(0)
    assert not it.icon().isNull() and it.text() == ""
    assert w.tabs.height() > 0 and w.tabs.isTabVisible(0)
    # search filters every page; pages with no match lose their tab; clearing it returns to the page
    w.select_page("Inputs")
    w.search.setText("chart")
    app.processEvents()
    assert w.current_page() == "Data" and "BarChart" in w.visible_types()
    assert not w.tabs.isTabVisible(w.page_names().index("Basic"))
    w.search.setText("")
    assert w.current_page() == "Inputs" and w.tabs.tabText(0) == "Basic"
    # click picks (again: back to the pointer), double-click / Enter drop it now
    picked, placed = [], []
    w.sig_pick.connect(picked.append)
    w.sig_place.connect(placed.append)
    w.select_page("Basic")
    v = w.views[0]
    m = v.model()
    row = next(r for r in range(m.rowCount()) if m.item(r).data(ROLE_TYPE) == "Button")
    rect = v.visualRect(m.index(row, 0))
    QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
    assert picked[-1] == "Button" and not w.pointer.isChecked()
    QTest.mouseClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
    assert picked[-1] is None and w.pointer.isChecked()
    QTest.mouseDClick(v.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
    assert placed[-1] == "Button"
    v.setCurrentIndex(m.index(row, 0))
    QTest.keyClick(v, Qt.Key_Return)
    assert placed[-1] == "Button"
    QTest.keyClick(v, Qt.Key_Space)
    assert picked[-1] == "Button"
    QTest.keyClick(v, Qt.Key_Escape)
    assert picked[-1] is None
    # drag carries the type to the designer
    md = m.mimeData([m.index(row, 0)])
    assert bytes(md.data(PALETTE_MIME)).decode() == "Button"
    # the designer finished placing: the pointer again, nothing selected
    w.pick("Label")
    w.set_checked(None)
    assert w.pointer.isChecked() and not v.selectedIndexes()
    # captions on: names under the icons
    w.set_captions(True)
    assert w.views[0].model().item(0).text() != ""
    w.set_captions(False)
    # a terminal form: only the TUI page
    w.set_kind("tui")
    assert w.page_names() == ["TUI"] and w.page_counts()["TUI"] >= 40
    w.set_kind("forms")
    assert w.page_names() == forms_pages


@pytest.mark.gui
def test_icons_follow_theme_and_hidpi(app):
    from qtpy.QtGui import QColor
    from bloodwork_ide import bloodcli
    from bloodwork_ide.tool_palette import tinted_icon
    path = next(c["icon"] for c in bloodcli.CONTROLS if c["type"] == "Button")
    icon = tinted_icon(path, QColor("#2563eb"))
    sizes = {(s.width(), s.height()) for s in icon.availableSizes()}
    assert {(24, 24), (48, 48), (72, 72)} <= sizes          # sharp at 1x, 2x and 3x
    img = icon.pixmap(48, 48).toImage()
    want = QColor("#2563eb")
    seen = [img.pixelColor(x, y) for x in range(48) for y in range(48) if img.pixelColor(x, y).alpha() > 200]
    assert seen and all(abs(c.red() - want.red()) + abs(c.green() - want.green()) + abs(c.blue() - want.blue()) <= 6
                        for c in seen)
