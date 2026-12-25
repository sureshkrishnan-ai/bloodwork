"""A Window form's window properties (Delphi's BorderStyle, BorderIcons, WindowState, Position, Constraints):
the session keeps only what differs from the defaults, the Object Inspector edits them, and the form file keeps
them."""

import pytest

from bloodwork_ide.design_model import DesignSession


def test_window_props_keep_only_changes():
    s = DesignSession({"name": "MainForm", "caption": "x", "size": [400, 300], "children": []})
    assert s.window_prop("border_style") == "Sizeable" and s.window_prop("maximize") is True
    s.set_window_prop("border_style", "Dialog")
    s.set_window_prop("maximize", False)
    s.set_window_prop("min_width", 200)
    assert s.doc["window"] == {"border_style": "Dialog", "maximize": False, "min_width": 200}
    s.set_window_prop("maximize", True)
    s.set_window_prop("border_style", "Sizeable")
    s.set_window_prop("min_width", 0)
    assert "window" not in s.doc
    with pytest.raises(ValueError):
        s.set_window_prop("colour", 1)


def test_window_props_round_trip_through_the_form_file(tmp_path):
    from bloodwork_ide import bloodcli
    f = tmp_path / "about_form.form"
    doc = {"name": "AboutForm", "caption": "About", "size": [300, 200], "children": [],
           "window": {"border_style": "Dialog", "stay_on_top": True, "position": "Designed", "left": 40, "top": 30}}
    bloodcli.form_write(f, doc, generate=False)
    assert "maximize" not in f.read_text()
    assert bloodcli.form_json(f)["window"] == doc["window"]


@pytest.mark.gui
def test_inspector_shows_the_window_category():
    from qtpy.QtWidgets import QApplication, QComboBox
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widgets
    from bloodwork_ide.inspector_widget import InspectorWidget
    s = DesignSession({"name": "MainForm", "caption": "x", "size": [400, 300], "children": []})
    w = InspectorWidget()
    w.set_session(s)
    box = w.findChild(QComboBox, "bw_form_border_style")
    assert box is not None
    box.setCurrentIndex(box.findText("Single"))
    box.activated.emit(box.currentIndex())
    assert s.doc["window"] == {"border_style": "Single"}
