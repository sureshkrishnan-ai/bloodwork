"""Stages 5-7 of docs/QT_PARITY_PLAN.md on the IDE side: the form's Right-to-left setting (written
only when on, one undo step) and the Inspector row for it."""

import pytest
from qtpy.QtWidgets import QApplication, QCheckBox

from bloodwork_ide.design_model import DesignSession


@pytest.fixture(scope="module")
def app():
    yield QApplication.instance() or QApplication([])


def form():
    return {"name": "F", "caption": "F", "size": [480, 320], "children": []}


def test_rtl_is_written_only_when_on_and_undoes():
    s = DesignSession(form())
    assert not s.rtl and "rtl" not in s.doc
    s.set_rtl(True)
    assert s.doc["rtl"] is True and s.rtl
    s.set_rtl(False)
    assert "rtl" not in s.doc
    s.set_rtl(True)
    s.undo()
    assert "rtl" not in s.doc, "one undo step"


def test_inspector_has_a_right_to_left_row(app):
    from bloodwork_ide.inspector_widget import InspectorWidget
    s = DesignSession(form())
    w = InspectorWidget()
    w.set_session(s)
    box = w.findChild(QCheckBox, "bw_form_rtl")
    assert box is not None and not box.isChecked()
    box.setChecked(True)
    assert s.rtl


