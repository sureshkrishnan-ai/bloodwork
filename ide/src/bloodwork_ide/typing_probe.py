"""Typing latency in the real IDE: ``BLOODWORK_TYPING_PROFILE=1 bloodwork <project>``, then type in any code editor.

Each keystroke's time runs from the key reaching the editor to the event loop being idle again (what the person
waits for before the next key shows). The first 300 keystrokes are profiled; the report (latency median / p90 / max
and the functions that took the time) goes to ``~/.cache/bloodwork/typing-profile.txt`` (or the path in the variable,
if it is not ``1``), and the status bar says it is written.
"""

from __future__ import annotations

import cProfile
import io
import os
import pstats
import statistics
import time
from pathlib import Path

KEYS = 300
#: The profiler slows the whole IDE (the Agent pane's terminal too): it stops after this long even short of KEYS.
LIMIT_S = 120


def report_path() -> Path:
    v = os.environ.get("BLOODWORK_TYPING_PROFILE", "")
    if v and v != "1":
        return Path(v)
    return Path.home() / ".cache" / "bloodwork" / "typing-profile.txt"


def install(app, status=None) -> None:
    """Measures the next KEYS keystrokes in code editors (call once, after the window exists)."""
    from qtpy.QtCore import QEvent, QObject, QTimer

    class Probe(QObject):
        def __init__(self):
            super().__init__(app)
            self.times: list[float] = []
            self.prof = cProfile.Profile()
            self.on = False
            self.done = False

        def eventFilter(self, obj, event):  # noqa: N802
            if self.done or event.type() != QEvent.KeyPress or type(obj).__name__ != "CodeEditor":
                return False
            if not self.on:
                self.prof.enable()
                self.on = True
                QTimer.singleShot(LIMIT_S * 1000, self.finish)
            t0 = time.perf_counter()
            QTimer.singleShot(0, lambda: self.idle(t0))
            return False

        def idle(self, t0: float) -> None:
            self.times.append((time.perf_counter() - t0) * 1000)
            if len(self.times) >= KEYS:
                self.finish()

        def finish(self) -> None:
            if self.done:
                return
            self.done = True
            self.prof.disable()
            if self.times:
                self.write()
            else:
                app.removeEventFilter(self)

        def write(self) -> None:
            t = sorted(self.times)
            head = (f"{len(t)} keystrokes: median {statistics.median(t):.1f} ms, p90 {t[int(len(t) * 0.9)]:.1f} ms, "
                    f"max {t[-1]:.1f} ms\n\n")
            out = io.StringIO()
            st = pstats.Stats(self.prof, stream=out)
            st.sort_stats("cumulative").print_stats(50)
            out.write("\n==== by own time\n")
            st.sort_stats("tottime").print_stats(40)
            path = report_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(head + out.getvalue(), encoding="utf-8")
            app.removeEventFilter(self)
            if status is not None:
                status(f"Typing profile written: {path} ({head.strip()})")

    app._bw_typing_probe = Probe()
    app.installEventFilter(app._bw_typing_probe)
