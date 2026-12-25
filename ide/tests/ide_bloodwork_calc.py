"""Runs inside Bloodwork (BLOODWORK_SELFTEST=<abs>/tests/ide_bloodwork_calc.py) on projects/calculator:
palette = Blood ui controls; the designer preview; select btn_7 -> its on_click handler; double-click -> the editor at
``fn btn_7_click``; .blood highlighting + the ``blood lsp`` client. Writes $BLOODWORK_SELFTEST_OUT (JSON) and screenshots.
Leaves the IDE open on the handler unless BLOODWORK_SELFTEST_QUIT=1."""
import json
import os
import time
import traceback
from pathlib import Path

from qtpy.QtCore import QPoint, Qt
from qtpy.QtWidgets import QApplication

OUT = Path(os.environ.get("BLOODWORK_SELFTEST_OUT", "/tmp/bloodwork-selftest.json"))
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
    pal = plugin("bw_palette")
    designer = plugin("bw_designer")
    check("window_title", main.windowTitle())
    w = pal.widget if hasattr(pal, "widget") else pal.get_widget()
    check("palette_pages", w.page_names() if hasattr(w, "page_names") else None)
    check("palette_error", getattr(w, "_palette_error", None))
    check("palette_visible", w.isVisible())
    dw = designer.get_widget()
    s = dw.session
    check("form", s.doc.get("name") if s else None, s is not None)
    canvas = dw.canvas
    pump(1500)
    check("placed_controls", len(s.placed))
    # select btn_7 the way a click does, and read its events
    s.select(["btn_7"])
    pump(300)
    check("selected", list(s.selection))
    check("btn_7_events", s.events_of("btn_7"))
    snap("bloodwork-designer")
    # double-click on btn_7 in the designer: Bloodwork opens main_form.blood at its handler
    r = canvas.overlay.control_rect("btn_7")
    check("btn_7_rect", [r.x(), r.y(), r.width(), r.height()] if r is not None else None)
    canvas.overlay.sig_double_clicked.emit("btn_7")
    pump(2500)
    ed_plugin = main.get_plugin("editor", error=False)
    ed = ed_plugin.get_current_editor() if ed_plugin else None
    check("editor_file", getattr(ed, "filename", None))
    if ed is not None:
        check("editor_line", ed.textCursor().blockNumber() + 1)
        check("editor_language", getattr(ed, "language", None))
        check("highlighter", type(ed.highlighter).__name__)
    pump(1000)
    snap("bloodwork-handler")
    if os.environ.get("BLOODWORK_SELFTEST_RUN") == "1":
        runner = plugin("bw_runner")
        check("run_started", bool(runner.run()))
        # build (blood build under QEMU, ~30-60 s) then the app starts; the IDE stays responsive meanwhile
        pump(int(os.environ.get("BLOODWORK_SELFTEST_RUN_MS", "120000")))
        check("running_after_build", runner.is_running())
        snap("bloodwork-run")
except Exception:  # noqa: BLE001
    rep["ok"] = False
    rep["errors"].append(traceback.format_exc())
OUT.write_text(json.dumps(rep, indent=2, default=str))
if os.environ.get("BLOODWORK_SELFTEST_QUIT") == "1":
    main.close()
