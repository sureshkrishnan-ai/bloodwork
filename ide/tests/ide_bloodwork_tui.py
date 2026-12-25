"""Runs inside Bloodwork (BLOODWORK_SELFTEST=<abs>/tests/ide_bloodwork_tui.py) on a terminal (TUI) project, e.g.
projects/tui-gallery: the palette shows the TUI page; the designer draws the form on the character grid; selecting
a control fills the Object Inspector; a click on a tab switches the page. Writes $BLOODWORK_SELFTEST_OUT (JSON) and
screenshots next to it. BLOODWORK_SELFTEST_RUN=1 also builds and runs it (F9) in the Terminal pane."""
import json
import os
import time
import traceback
from pathlib import Path

from qtpy.QtWidgets import QApplication

OUT = Path(os.environ.get("BLOODWORK_SELFTEST_OUT", "/tmp/bloodwork-tui-selftest.json"))
rep = {"ok": True, "checks": {}, "errors": []}


def check(name, value, ok=True):
    rep["checks"][name] = value
    if not ok:
        rep["ok"] = False


def pump(ms):
    end = time.time() + ms / 1000
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.01)


def snap(name):
    main.grab().save(str(OUT.parent / f"{name}.png"))


try:
    main.resize(1600, 1000)
    pump(800)
    pal = plugin("bw_palette")
    designer = plugin("bw_designer")
    w = pal.widget if hasattr(pal, "widget") else pal.get_widget()
    pages = w.page_names() if hasattr(w, "page_names") else None
    check("palette_pages", pages, pages == ["TUI"])
    dw = designer.get_widget()
    s = dw.session
    check("form_kind", s.kind if s else None, s is not None and s.kind == "tui")
    pump(2000)
    check("placed_controls", len(s.placed), len(s.placed) > 20)
    snap("bloodwork-tui-ide")
    first = next((n for n in ("btnSave", "btnNext", "btnSend", "gCpu") if s.find(n)), None)
    s.select([first])
    pump(500)
    check("selected", list(s.selection))
    check("events", s.events_of(first))
    snap("bloodwork-tui-inspector")
    if s.find("tabs") is not None:
        s.set_prop("tabs", "active_page", 3)
        pump(1200)
        check("page_3_shown", s.placed.get("pgCharts", {}).get("visible"))
        snap("bloodwork-tui-designer-charts")
    if os.environ.get("BLOODWORK_SELFTEST_RUN") == "1":
        runner = plugin("bw_runner")
        check("run_started", bool(runner.run()))
        pump(int(os.environ.get("BLOODWORK_SELFTEST_RUN_MS", "240000")))
        snap("bloodwork-tui-run")
except Exception:  # noqa: BLE001
    rep["ok"] = False
    rep["errors"].append(traceback.format_exc())
OUT.write_text(json.dumps(rep, indent=2, default=str))
if os.environ.get("BLOODWORK_SELFTEST_QUIT") == "1":
    main.close()
