"""D1: the data property editors, one test per editor class (open the dialog, edit, the value string
round-trips, undo), the Inspector's pickers (references, dataset fields, a list's values), and the
palette metadata that drives them."""

from pathlib import Path

import pytest
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QApplication

from bloodwork_ide import bloodcli
from bloodwork_ide.design_model import DesignSession
from bloodwork_ide.prop_editors import (DIALOG_SHAPES, INLINE_SHAPES, DateTimeDialog, ShapeEditorDialog, from_rows,
                                       sql_columns, summary, to_rows, validate)

pytestmark = [pytest.mark.gui]


@pytest.fixture(scope="module")
def app():
    yield QApplication.instance() or QApplication([])


def shape(palette, t, p):
    return palette.prop_meta(t, p)["shape"]


def cell(dlg, r, c):
    it = dlg.table.item(r, c)
    return it.text() if it else ""


# ------------------------------------------------------------------ table (typed columns)
@pytest.mark.needs_cli
def test_table_typed_columns_edit_validate_and_undo(app, palette):
    # typed columns, a colour with named choices and a flag column (the retired Fitness page's week
    # plan had this shape; the editor serves any control's table)
    spec = {"shape": "table", "headers": ["Day", "Routine (empty: Rest)", "Colour", "Note", "Today"], "columns": [
        {"title": "Day", "type": "text"}, {"title": "Routine (empty: Rest)", "type": "text"},
        {"title": "Colour", "type": "color", "choices": ["", "sky", "lime", "violet", "teal", "rose", "amber", "indigo"]},
        {"title": "Note", "type": "text"}, {"title": "Today", "type": "bool", "on": "today", "off": ""}]}
    types = [c["type"] for c in spec["columns"]]
    assert types == ["text", "text", "color", "text", "bool"]
    value = "Monday|Push|||\nTuesday||||\nSunday||||today"
    dlg = ShapeEditorDialog("plan.rows", spec, value)
    assert dlg.table.rowCount() == 3 and dlg.table.columnCount() == 5
    assert dlg.value()[0] == value, "unchanged: the original text"
    # the Today flag is a check box written as the word `today`
    assert dlg.table.item(2, 4).checkState() == Qt.Checked
    dlg.table.item(0, 4).setCheckState(Qt.Checked)
    assert dlg.value()[0] == "Monday|Push|||today\nTuesday||||\nSunday||||today"
    assert dlg.editor.preview.toPlainText() == dlg.value()[0]
    # a colour that is neither a name nor #hex is flagged, not lost
    dlg.table.item(1, 2).setText("blurple")
    assert any("Colour" in p for p in dlg.editor.problem_list)
    dlg.table.item(1, 2).setText("#22AA44")
    assert not dlg.editor.problem_list
    # rows: duplicate, move, delete; undo walks back one step at a time
    dlg.table.selectRow(0)
    dlg.editor.duplicate_rows()
    assert [cell(dlg, r, 0) for r in range(4)] == ["Monday", "Monday", "Tuesday", "Sunday"]
    dlg.table.selectRow(3)
    dlg.editor.move_rows(-1)
    assert [cell(dlg, r, 0) for r in range(4)] == ["Monday", "Monday", "Sunday", "Tuesday"]
    dlg.table.selectRow(1)
    dlg.editor.delete_rows()
    assert dlg.table.rowCount() == 3
    for _ in range(10):
        dlg.editor.undo()
    assert dlg.value()[0] == value, "undone to the start"
    dlg.editor.redo()
    assert dlg.value()[0] != value


@pytest.mark.needs_cli
def test_table_numbers_paste_and_csv(app, palette, tmp_path):
    spec = {"shape": "table", "headers": ["Position", "Weight"], "columns": [
        {"title": "Position", "type": "float", "min": 0.0, "max": 1.0, "step": 0.01},
        {"title": "Weight", "type": "float", "min": 0.0, "max": 1000.0, "step": 0.1}]}
    assert [c["type"] for c in spec["columns"]] == ["float", "float"]
    dlg = ShapeEditorDialog("chart.points", spec, "0.5|80.1")
    dlg.table.setCurrentCell(1 if dlg.table.rowCount() > 1 else 0, 0)
    dlg.table.setCurrentCell(0, 0)
    # paste from a spreadsheet (tab separated) over the rows from the current one on
    dlg.editor.paste_text("0.1\t82\n0.2\t81.5\n0.3\theavy\n")
    assert dlg.value()[0] == "0.1|82\n0.2|81.5\n0.3|heavy"
    assert any("not a number" in p for p in dlg.editor.problem_list)
    assert validate(spec["columns"][0], "1.5") == "above 1"
    # CSV out and back in (a header row like ours is skipped)
    out = tmp_path / "rows.csv"
    assert dlg.editor.export_csv(str(out))
    assert out.read_text().splitlines()[0] == "Position,Weight"
    dlg2 = ShapeEditorDialog("chart.points", spec, "")
    dlg2.editor.import_csv(str(out))
    assert dlg2.value()[0] == dlg.value()[0]
    # a CSV paste (no tabs)
    dlg2.table.setCurrentCell(0, 0)
    dlg2.editor.paste_text('0.9,"79,5"')
    assert dlg2.value()[0].splitlines()[0] == "0.9|79,5"


def test_table_flags_and_enum_columns(app):
    spec = {"shape": "table", "headers": ["Letters", "Day", "Flags"],
            "columns": [{"title": "Letters", "type": "text"}, {"title": "Day", "type": "text"},
                        {"title": "Flags", "type": "flags", "choices": ["done", "today", "planned"]}]}
    dlg = ShapeEditorDialog("strip.days", spec, "MO|12|done planned\nTU|13|")
    assert dlg.value()[0] == "MO|12|done planned\nTU|13|"
    dlg.table.item(1, 2).setText("today")
    assert dlg.value()[0] == "MO|12|done planned\nTU|13|today"
    dlg.table.item(1, 2).setText("tomorrow")
    assert any("unknown" in p for p in dlg.editor.problem_list)


# ------------------------------------------------------------------ list / number list
def test_sql_select_list_columns():
    assert sql_columns("select id, upper(name) as name, t.city, count(*) n from t") == ["id", "name", "city", "n"]
    assert sql_columns("select * from t") == []


def test_datetime_dialog_and_validation(app):
    d = DateTimeDialog("x.date", "date", "2026-10-18")
    assert d.cal.selectedDate().toString("yyyy-MM-dd") == "2026-10-18" and d.value() == "2026-10-18"
    d.line.setText("today+3")
    assert d.value() == "today+3"
    r = DateTimeDialog("x.range", "range", "2026-10-01|2026-10-14")
    r._from_widgets()
    assert r.value() == "2026-10-01|2026-10-14"
    assert validate({"type": "date"}, "today-2w") is None
    assert validate({"type": "date"}, "18/10/2026")
    assert validate({"type": "time"}, "09:30") is None


# ------------------------------------------------------------------ the metadata
