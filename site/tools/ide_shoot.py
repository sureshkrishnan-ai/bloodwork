"""Starts Bloodwork at 2x device scale and runs tools/ide_steps.py inside it (the docs' IDE screenshots), then quits.

    ide_shoot.py <project dir>        (run by tools/shots-all.sh: Xvfb, HOME and BLOODWORK_CONFDIR set there)

Why not just QT_SCALE_FACTOR=2: Spyder's start-up (spyder/app/start.py) overwrites QT_SCALE_FACTOR with '' unless its
own setting main/high_dpi_custom_scale_factor is on; it then sets QT_SCALE_FACTOR from
main/high_dpi_custom_scale_factors. So the factor goes into the (throw-away) config here instead.
"""
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCALE = os.environ.get("SHOT_SCALE", "2")
sys.path.insert(0, str(HERE.parent.parent / "ide" / "src"))

from bloodwork_ide import launcher  # noqa: E402

cdir = launcher.conf_dir()
cdir.mkdir(parents=True, exist_ok=True)
os.environ["SPYDER_CONFDIR"] = str(cdir)
sys.argv = ["bloodwork", "--new-instance", "--no-web-widgets", "--conf-dir", str(cdir)]
from spyder.config.manager import CONF  # noqa: E402

CONF.set("main", "high_dpi_scaling", True)                  # Qt.AA_EnableHighDpiScaling (mainwindow.py)
CONF.set("main", "high_dpi_custom_scale_factor", True)      # start.py: QT_SCALE_FACTOR from the next setting
CONF.set("main", "high_dpi_custom_scale_factors", SCALE)
CONF.set("main", "show_dpi_message", False)

from qtpy.QtCore import QTimer  # noqa: E402
from qtpy.QtWidgets import QApplication  # noqa: E402

_orig = QApplication.exec_


def _run():
    # Spyder owns stdout: the steps' log goes to a file beside the pictures
    log = open(Path(os.environ["SHOT_OUT"]).parent / "steps.log", "w", buffering=1)
    sys.stdout = sys.stderr = log
    G = {"__name__": "ide_steps", "SHOTS": os.environ["SHOT_OUT"], "PROJECTS": os.environ["SHOT_PROJECTS"]}
    try:
        code = compile((HERE / "ide_steps.py").read_text(), str(HERE / "ide_steps.py"), "exec")
        exec(code, G)
    except BaseException:  # noqa: BLE001
        import traceback
        traceback.print_exc()
    sys.stdout.flush()
    os._exit(0)        # don't let Spyder save a session or ask anything


def _exec(*a):
    QTimer.singleShot(int(os.environ.get("SHOT_START_MS", "9000")), _run)
    return _orig()


QApplication.exec_ = _exec
QApplication.exec = _exec
launcher.main(sys.argv[1:] if False else [os.environ.get("SHOT_OPEN", "")] if os.environ.get("SHOT_OPEN") else [])
