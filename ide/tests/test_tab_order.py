"""Stage 1 of docs/QT_PARITY_PLAN.md: the tab order in the designer (model, z-order, mode, dialog).

No preview host needed: sessions over hand-made forms, the canvas without a live render.
"""

import json

import pytest
from qtpy.QtCore import QPoint, Qt
from qtpy.QtGui import QKeyEvent, QMouseEvent
from qtpy.QtWidgets import QApplication

from bloodwork_ide.design_model import DesignSession


@pytest.fixture(scope="module")
def app():
    yield QApplication.instance() or QApplication([])


def ctl(name, x, y, kids=None, props=None, t="Input"):
    n = {"type": t, "name": name, "bounds": [x, y, 80, 24], "anchors": ["Left", "Top"], "props": props or {}}
    if kids:
        n["children"] = kids
        n["bounds"] = [x, y, 200, 120]
    return n


def form(children):
    return {"name": "F", "caption": "F", "size": [480, 320], "children": children}


def session():
    return DesignSession(form([
        ctl("a", 10, 10), ctl("b", 10, 40), ctl("c", 10, 70),
        ctl("panel", 200, 10, t="Panel", kids=[ctl("p1", 10, 10), ctl("p2", 10, 40)]),
    ]))


def test_old_forms_follow_child_order():
    s = session()
    assert s.tab_order() == ["a", "b", "c", "panel"]
    assert s.tab_order("panel") == ["p1", "p2"]
    assert s.tab_parents() == [None, "panel"]
    assert all("tab_order" not in n.get("props", {}) for n, _ in s.walk())


def test_explicit_tab_order_wins_and_mixes_with_child_order():
    s = DesignSession(form([ctl("a", 0, 0, props={"tab_order": 2}), ctl("b", 0, 30), ctl("c", 0, 60, props={"tab_order": 0})]))
    # c: 0, b: its index 1, a: 2
    assert s.tab_order() == ["c", "b", "a"]
    assert s.tab_index_of("a") == 2


def test_set_tab_order_is_one_undo_step():
    s = session()
    s.set_tab_order(None, ["c", "a"])
    assert s.tab_order() == ["c", "a", "b", "panel"]
    assert s.find("c")["props"]["tab_order"] == 0 and s.find("panel")["props"]["tab_order"] == 3
    s.undo()
    assert s.tab_order() == ["a", "b", "c", "panel"]
    assert "tab_order" not in s.find("c").get("props", {})


def test_z_order_moves_keep_the_tab_order():
    s = session()
    s.bring_to_front("a", True)
    assert [n["name"] for n in s.doc["children"]] == ["b", "c", "panel", "a"]
    assert s.tab_order() == ["a", "b", "c", "panel"]
    s.bring_to_front("panel", False)
    assert [n["name"] for n in s.doc["children"]][0] == "panel"
    assert s.tab_order() == ["a", "b", "c", "panel"]
    s.undo()
    s.undo()
    assert [n["name"] for n in s.doc["children"]] == ["a", "b", "c", "panel"]
    assert "tab_order" not in s.find("a").get("props", {})


def test_tab_click_assigns_in_click_order_per_container():
    s = session()
    clicks = {}
    s.tab_click("c", clicks)
    s.tab_click("p2", clicks)
    s.tab_click("a", clicks)
    assert s.tab_order() == ["c", "a", "b", "panel"]
    assert s.tab_order("panel") == ["p2", "p1"]
    s.undo()
    assert s.tab_order() == ["c", "a", "b", "panel"] and s.find("a")["props"]["tab_order"] == 1


def test_tab_order_is_written_to_the_form_file(tmp_path):
    s = session()
    s.set_tab_order(None, ["b", "a"])
    data = json.loads(json.dumps(s.doc))
    assert data["children"][1]["props"]["tab_order"] == 0
    s2 = DesignSession(data)
    assert s2.tab_order() == ["b", "a", "c", "panel"]


def press(widget, pos):
    for t in (QMouseEvent.MouseButtonPress, QMouseEvent.MouseButtonRelease):
        QApplication.sendEvent(widget, QMouseEvent(t, QPoint(*pos), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier))


@pytest.mark.gui
def test_canvas_mode_badges_and_clicks(app):
    from bloodwork_ide.designer_canvas import FormCanvas
    s = session()
    c = FormCanvas(s, live_render=False)
    # what a render reports: every control's rectangle in form coordinates, paint order
    s.set_placed([{"name": n["name"], "rect": s.abs_rect(n["name"]), "visible": True} for n, _ in s.walk()])
    seen = []
    c.sig_tab_mode.connect(seen.append)
    c.overlay.set_tab_mode(True)
    labels = {n: lab for n, lab, _ in c.overlay.tab_badges()}
    assert labels == {"a": "1", "b": "2", "c": "3", "panel": "4", "p1": "4.1", "p2": "4.2"}
    c.overlay.grab()  # paints the badges without error
    for name in ("b", "a", "p2"):
        r = s.abs_rect(name)
        press(c.overlay, (r[0] + 40, r[1] + 12))
    assert s.tab_order() == ["b", "a", "c", "panel"]
    assert s.tab_order("panel") == ["p2", "p1"]
    assert s.selection == []          # clicks in the mode do not select or move
    QApplication.sendEvent(c.overlay, QKeyEvent(QKeyEvent.KeyPress, Qt.Key_Escape, Qt.NoModifier))
    assert not c.overlay.tab_mode and seen == [True, False]


@pytest.mark.gui
def test_dialog_up_down_ok_and_cancel(app):
    from bloodwork_ide.tab_order_dialog import TabOrderDialog
    s = session()
    d = TabOrderDialog(s)
    assert d.list.count() == 4
    d.list.setCurrentRow(2)
    d.up.click()                    # c above b
    d.container.setCurrentIndex(1)  # the panel
    d.list.setCurrentRow(0)
    d.down.click()
    d.accept()
    assert d.applied
    assert s.tab_order() == ["a", "c", "b", "panel"]
    assert s.tab_order("panel") == ["p2", "p1"]
    s.undo()                        # one step for both containers
    assert s.tab_order() == ["a", "b", "c", "panel"] and s.tab_order("panel") == ["p1", "p2"]
    d2 = TabOrderDialog(s)
    d2.list.setCurrentRow(1)
    d2.up.click()
    d2.reject()
    assert s.tab_order() == ["a", "b", "c", "panel"]
