"""Runs inside the IDE (BLOODWORK_SELFTEST=tests/ide_selftest.py): checks the shell, the designer, the
palette and the branding on the project given on the command line, saves screenshots and writes a JSON
report to $BLOODWORK_SELFTEST_OUT (default /tmp/bloodwork-selftest.json). Exits the IDE when done.

    QT_QPA_PLATFORM=offscreen BLOODWORK_SELFTEST=tests/ide_selftest.py ../run-bloodwork.sh ../projects/calculator
"""
import json
import os
import time
import traceback
from pathlib import Path

from qtpy.QtCore import QTimer
from qtpy.QtWidgets import QApplication

OUT = Path(os.environ.get("BLOODWORK_SELFTEST_OUT", "/tmp/bloodwork-selftest.json"))
SHOTS = Path(os.environ.get("BLOODWORK_SELFTEST_SHOTS", str(OUT.parent)))
report = {"ok": True, "checks": {}, "errors": []}


def check(name, value, ok=True):
    report["checks"][name] = value
    if not ok:
        report["ok"] = False


def pump(ms):
    end = time.time() + ms / 1000
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.01)


def snap(name):
    SHOTS.mkdir(parents=True, exist_ok=True)
    main.showNormal()
    main.setGeometry(0, 0, 1600, 1000)
    pump(200)
    try:
        shell._apply_proportions()
    except Exception:  # noqa: BLE001
        pass
    pump(300)
    p = SHOTS / f"{name}.png"
    main.grab().save(str(p))
    report.setdefault("shots", []).append(str(p))


def run():
    try:
        designer = plugin("bw_designer")
        palette = plugin("bw_palette")
        shell_ = plugin("bw_shell")
        check("plugins", {n: plugin(n) is not None for n in
                          ("bw_designer", "bw_inspector", "bw_palette", "bw_runner", "bw_shell",
                           "bw_terminal", "bw_debug", "bw_agent")})
        check("window_title", main.windowTitle())
        check("project", str(shell_.project.root) if shell_.project else None, shell_.project is not None)
        w = designer.get_widget()
        check("forms_open", [str(p.session.path) for p in w.pages], bool(w.pages))
        if w.canvas is not None:
            w.canvas.render_sync()
            pump(500)
            check("render_ms", w.canvas.last_reply.get("ms"))
            check("placed", len(w.canvas.session.placed))
        kind = shell_.project.kind if shell_.project else "forms"
        pages = palette.widget.page_names()
        check("palette_pages", pages[:30], (pages == ["TUI"]) if kind == "tui" else len(pages) > 3)
        from bloodwork_ide import debrand
        hits = debrand.find_spyder_strings(main)
        check("brand_hits", hits[:20], not hits)
        snap(os.environ.get("BLOODWORK_SELFTEST_SHOT", "ide"))
        extra = os.environ.get("BLOODWORK_SELFTEST_EXTRA")
        if extra:
            ns = {"main": main, "plugin": plugin, "shell": shell, "check": check, "pump": pump, "snap": snap,
                  "report": report}
            exec(compile(Path(extra).read_text(), extra, "exec"), ns)
    except Exception:  # noqa: BLE001
        report["ok"] = False
        report["errors"].append(traceback.format_exc())
    OUT.write_text(json.dumps(report, indent=1, default=str))
    if not os.environ.get("BLOODWORK_SELFTEST_KEEP"):
        QTimer.singleShot(200, lambda: os._exit(0))


run()
