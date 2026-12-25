"""Terminal (TUI) forms in Bloodwork: the TUI palette page, the character-grid preview, the Blood generator
(Bloodcell TUI on batatui) and new TUI projects."""
import json
import re

import pytest

_APP = []


def qapp():
    from qtpy.QtWidgets import QApplication
    if not _APP:
        _APP.append(QApplication.instance() or QApplication([]))
    return _APP[0]


def test_tui_palette_page_has_every_terminal_control_with_icons():
    from bloodwork_ide import bloodcli
    from bloodwork_ide.design_model import Palette
    pal = Palette(bloodcli.palette())
    pages = pal.pages_for("tui")
    assert [p["name"] for p in pages] == ["TUI"]
    types = pages[0]["types"]
    assert len(types) == 53 and "TuiTabSheet" in types
    for t in ("TuiButton", "TuiEdit", "TuiTable", "TuiDataGrid", "TuiTree", "TuiMenuBar", "TuiQrCode", "TuiCommandPalette"):
        assert t in types
        assert pal.meta(t).get("icon"), t
    assert "TUI" not in [p["name"] for p in pal.pages_for("forms")]       # Visual Blood forms keep their own pages
    assert pal.tui_cell == (10, 20)
    assert pal.page_type("TuiTabs") == "TuiTabSheet"
    assert not pal.is_visual("TuiTimer") and pal.is_container("TuiPanel")


def test_events_with_text_get_an_arg():
    from bloodwork_ide import bloodtui
    menu = bloodtui.BY_TYPE["TuiMenuBar"]
    assert menu["events"][0]["signature"].endswith("arg: str)")
    assert bloodtui.BY_TYPE["TuiButton"]["events"][0]["signature"] == "fn {handler}(mut frmMain: MainForm)"


FORM = {"name": "MainForm", "caption": "T", "kind": "Tui", "size": [400, 200], "children": [
    {"type": "TuiMenuBar", "name": "menu", "bounds": [0, 0, 400, 20], "props": {"menus": "&File: &Quit"},
     "events": {"on_item": "menu_item"}},
    {"type": "TuiTabs", "name": "tabs", "bounds": [0, 20, 400, 160], "anchors": ["Left", "Top", "Right", "Bottom"],
     "props": {"active_page": 0}, "children": [
         {"type": "TuiTabSheet", "name": "p1", "bounds": [0, 0, 10, 10], "props": {"caption": "One"}, "children": [
             {"type": "TuiButton", "name": "btnGo", "bounds": [20, 20, 100, 20], "props": {"caption": "Go", "default": True},
              "events": {"on_click": "btnGo_click"}}]},
         {"type": "TuiTabSheet", "name": "p2", "bounds": [0, 0, 10, 10], "props": {"caption": "Two"}, "children": [
             {"type": "TuiEdit", "name": "edt", "bounds": [10, 0, 200, 20], "props": {"placeholder": "type"}}]}]},
    {"type": "TuiStatusBar", "name": "status", "bounds": [0, 180, 400, 20], "props": {"panels": "Ready|ok"}}],
    "components": [{"type": "TuiTimer", "name": "tmr", "props": {"interval_ms": 500}, "events": {"on_timer": "tick"}}]}


def test_the_preview_draws_terminal_cells_and_reports_cell_rectangles(tmp_path):
    qapp()
    from bloodwork_ide import bloodcli, bloodtui
    g, placed = bloodtui.grid_of(json.loads(json.dumps(FORM)))
    text = g.plain()
    assert "File" in text and " One " in text and " Go " in text and "Ready │ ok" in text
    assert "type" not in text                     # page Two is hidden
    rects = {p["name"]: p for p in placed}
    assert rects["btnGo"]["rect"] == [(1 + 2) * 10, (1 + 2 + 1) * 20, 100, 20]     # inside the tab's client area
    assert rects["p2"]["visible"] is False and rects["p1"]["fills"] is True
    assert rects["tabs"]["inset"][:2] == [10, 40]
    reply = bloodcli.server().request("render", form=FORM, out=str(tmp_path / "raw"))
    assert reply["w"] == 400 and reply["h"] == 200 and (tmp_path / "raw").stat().st_size == 400 * 200 * 4
    # a click on the second tab in the designer switches the page shown
    click = bloodcli.server().request("design_click", name="tabs", x=70, y=5)
    assert click["change"] == {"prop": "active_page", "value": 1}


def test_qr_codes_match_the_blood_encoder_test_vector():
    from bloodwork_ide import bloodtui
    assert len(bloodtui.qr_matrix("hi")) == 21 and len(bloodtui.qr_matrix("https://bloodcell.dev/docs/tui")) == 25
    assert bloodtui.qr_matrix("x" * 200) == []


def test_the_generator_writes_controls_dispatch_and_stubs(tmp_path):
    from bloodwork_ide import bloodgen_tui
    (tmp_path / "main.blood").write_text("namespace app\n")
    form = tmp_path / "main_form.form"
    form.write_text(json.dumps(FORM))
    rep = bloodgen_tui.generate(form, json.loads(json.dumps(FORM)))
    gen = (tmp_path / "gen" / "main_form.gen.blood").read_text()
    assert "namespace app" in gen and "pub const MAIN_FORM_COLS: u64 = 40" in gen
    assert re.search(r'name: "btnGo", kind: \.Button, parent: c2, x: 2, y: 1, w: 10, h: 1', gen)
    assert 'flags: celltui.F_DEFAULT' in gen and 'name: "tabs", kind: .Tabs' in gen and "anchors: 15" in gen
    assert '"menu.on_item" => menu_item(mut frmMain, e.arg)' in gen and '"btnGo.on_click" => btnGo_click(mut frmMain)' in gen
    assert '"tmr.on_timer" => tick(mut frmMain)' in gen and "interval: 500" in gen
    assert "pub fn main_form_run()" in gen and "celltui.read_events" in gen and "pub fn main_form_dump(" in gen
    unit = (tmp_path / "main_form.blood").read_text()
    assert "fn menu_item(mut frmMain: MainForm, arg: str) {" in unit and "fn btnGo_click(mut frmMain: MainForm) {" in unit
    assert set(rep["stubs_added"]) == {"menu_item", "btnGo_click", "tick"}
    bloodgen_tui.generate(form, json.loads(json.dumps(FORM)))      # again: nothing added twice
    assert (tmp_path / "main_form.blood").read_text() == unit


def test_bloodcli_picks_the_tui_generator_for_tui_forms(tmp_path):
    from bloodwork_ide import bloodcli
    (tmp_path / "main.blood").write_text("namespace app\n")
    rep = bloodcli.form_write(tmp_path / "main_form.form", json.loads(json.dumps(FORM)))
    assert rep["gen"].endswith("main_form.gen.blood")
    assert "celltui.Form.new" in (tmp_path / "gen" / "main_form.gen.blood").read_text()


def test_a_new_terminal_ui_project(tmp_path):
    from bloodwork_ide import bloodcli, bloodgen_tui, project
    made = bloodcli.new_project("tui", tmp_path / "my-tui")
    root = tmp_path / "my-tui"
    pkg = (root / "package.blood").read_text()
    assert '"bloodcell_tui"' in pkg and '"batatui"' in pkg and "ffi: Ffi {}" in pkg and 'entry: "my_tui.main"' in pkg
    assert "main_form_run()" in (root / "main.blood").read_text() and "--dump" in (root / "main.blood").read_text()
    doc = json.loads((root / "main_form.form").read_text())
    assert doc["kind"] == "Tui" and made["form"].endswith("main_form.form")
    assert "frmMain.close()" in (root / "main_form.blood").read_text()
    assert bloodgen_tui.is_tui_project(root)
    p = project.BloodProject.load(root)
    assert p.kind == "blood" and p.forms()[0][0] == "MainForm"
    new = bloodcli.new_form(root, "Settings")
    assert json.loads((root / "settings.form").read_text())["kind"] == "Tui" and new["form"].endswith("settings.form")


def test_the_gallery_offers_the_terminal_ui_tile():
    from bloodwork_ide import new_project_gallery as G
    tiles = {t.id: t for t in G.all_tiles()}
    assert tiles["tui"].make == "blood:tui" and "Terminal" in tiles["tui"].cats


def test_a_tui_session_snaps_to_cells():
    qapp()
    from bloodwork_ide import bloodcli
    from bloodwork_ide.design_model import DesignSession, Palette
    s = DesignSession(json.loads(json.dumps(FORM)), None, Palette(bloodcli.palette()))
    assert s.kind == "tui"
    name = s.add_control("TuiCheckBox", 57, 133)
    assert s.find(name)["bounds"][:2] == [50, 120]


@pytest.mark.parametrize("sample", ["tui-gallery", "tui-installer", "tui-mail", "tui-sysmon"])
def test_the_samples_preview(sample):
    from pathlib import Path
    qapp()
    from bloodwork_ide import bloodtui
    from conftest import PROJECTS
    root = PROJECTS / sample
    if not root.is_dir():
        pytest.skip("sample not installed")
    doc = json.loads((root / "main_form.form").read_text())
    g, placed = bloodtui.grid_of(doc)
    assert doc["kind"] == "Tui" and len(placed) > 10
    assert (root / "gen" / "main_form.gen.blood").is_file()
