"""Palette metadata of the Blood form back end, prop-editor shapes, the designer's render, the debugger's adapter."""

import pytest

from conftest import PROJECTS
from bloodwork_ide import bloodcli
from bloodwork_ide.prop_editors import from_rows, split_items, summary, to_rows


@pytest.mark.needs_cli
def test_palette_has_the_bloodcell_controls(palette):
    assert len(palette.controls) > 100
    b = palette.meta("Button")
    props = {p["name"]: p for p in b["properties"]}
    assert props["caption"]["type"] == "string"
    assert b["default_event"] == "on_click"
    assert b["icon"] and b["icon"].endswith("Button.png")
    sig = next(e for e in b["events"] if e["name"] == "on_click")["signature"]
    assert sig == "fn {handler}(mut frmMain: MainForm)"
    assert "Bloodcell" in b["doc"] and "Blood" + "Shell" not in b["doc"]
    for t in palette.controls:
        m = palette.meta(t) or {}
        text = " ".join([m.get("doc") or ""] + [p.get("doc") or "" for p in m.get("properties", [])])
        assert "Blood" + "Shell" not in text and "Rus" + "ty" not in text and "gp" + "ui" not in text.lower(), t


@pytest.mark.needs_cli
def test_palette_pages_per_kind(palette):
    forms = [p["name"] for p in palette.pages_for("forms")]
    tui = [p["name"] for p in palette.pages_for("tui")]
    assert forms[:3] == ["Basic", "Lists", "Inputs"] and "TUI" not in forms
    assert tui == ["TUI"]
    tui_types = palette.pages_for("tui")[0]["types"]
    assert "TuiButton" in tui_types and "Button" not in tui_types


@pytest.mark.needs_cli
def test_palette_shapes(palette):
    lb = {p["name"]: p for p in palette.meta("ListBox")["properties"]}
    assert lb["items"]["shape"]["shape"] == "list"
    assert not palette.meta("Timer")["visual"]
    assert palette.meta("Panel")["container"]


def test_shapes_round_trip():
    spec = {"shape": "pairs", "a": "Text", "b": "Width", "sep": ":"}
    headers, rows = to_rows(spec, "Ready\nProfile:120\ngallery:100")
    assert headers == ["Text", "Width"] and rows[1]["cells"] == ["Profile", "120"]
    assert from_rows(spec, rows)[0] == "Ready\nProfile:120\ngallery:100"
    spec = {"shape": "tree"}
    _, rows = to_rows(spec, "Root\n  Child\n    Leaf")
    assert [r["level"] for r in rows] == [0, 1, 2]
    assert from_rows(spec, rows)[0] == "Root\n  Child\n    Leaf"
    spec = {"shape": "checks", "items": "items"}
    _, rows = to_rows(spec, "0, 2", sibling=lambda n: "a, b, c")
    assert [r["checked"] for r in rows] == [True, False, True]
    assert from_rows(spec, rows)[0] == "0, 2"
    spec = {"shape": "table", "grow_counts": True}
    _, rows = to_rows(spec, "a|b\nc|d|e")
    text, extra = from_rows(spec, rows)
    assert extra == {"col_count": 3, "row_count": 2}
    spec = {"shape": "icon_list"}
    _, rows = to_rows(spec, "home:Home\n-\nSettings", icons={"home"})
    assert rows[1]["separator"] and from_rows(spec, rows)[0] == "home:Home\n-\nSettings"
    spec = {"shape": "filter"}
    _, rows = to_rows(spec, "Blood|*.blood|All|*")
    assert from_rows(spec, rows)[0] == "Blood|*.blood|All|*"
    assert split_items("a, b,,c") == ["a", "b", "c"]
    assert summary({"shape": "table"}, "a|b\nc|d") == "2 rows × 2 columns"


@pytest.mark.needs_cli
def test_render_through_server_returns_placed_rects(tmp_path):
    srv = bloodcli.Server()
    try:
        doc = bloodcli.form_json(PROJECTS / "calculator" / "main_form.form")
        out = tmp_path / "f.rgba"
        r = srv.request("render", form=doc, out=str(out), base_dir=str(PROJECTS / "calculator"))
        assert (r["w"], r["h"]) == tuple(doc["size"])
        assert out.stat().st_size == r["w"] * r["h"] * 4
        placed = {p["name"]: p for p in r["placed"]}
        assert {"btn_7", "lbl_display"} <= set(placed)
        assert placed["btn_7"]["rect"][2:] == doc["children"][[c["name"] for c in doc["children"]].index("btn_7")]["bounds"][2:]
    finally:
        srv.close()


@pytest.mark.needs_cli
def test_tui_render():
    srv = bloodcli.Server()
    try:
        doc = bloodcli.form_json(PROJECTS / "tui-mail" / "main_form.form")
        r = srv.request("render", form=doc)
        assert r["w"] > 0 and len(r["placed"]) > 5
    finally:
        srv.close()


def test_gdb_dap_adapter_command():
    from bloodwork_ide.plugins import debug
    v = debug.gdb_version()
    if v is None:
        pytest.skip("no gdb on this machine")
    argv, env = debug.adapter_command()
    assert argv[1:3] == ["-q", "-i=dap"]
    assert v >= (14, 0), "gdb's DAP server needs gdb 14+"


