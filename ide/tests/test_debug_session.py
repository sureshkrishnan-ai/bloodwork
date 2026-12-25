"""The debugger (gdb's DAP server, debug/session.py) on a real native program (C here; Blood programs are the same
to gdb): a breakpoint on a program that ends at
once must still stop (gdb 15 starts the program on `launch`, so the session stops at main, sets the breakpoints,
then continues), the start-up stop is not shown, and locals and arguments have values. The program gets the
whole environment (gdb's launch replaces it with what it is given)."""

import shutil
import subprocess
import time

import pytest
from qtpy.QtCore import QCoreApplication

from bloodwork_ide.debug.session import DebugSession
from bloodwork_ide.plugins.debug import adapter_command, gdb_version

pytestmark = pytest.mark.skipif(not shutil.which("cc") or (gdb_version() or (0, 0)) < (14, 0),
                                reason="needs a C compiler and gdb 14+")

PROGRAM = """\
#include <stdio.h>
#include <stdlib.h>

long total(const long *xs, int n) {
    long sum = 0;
    for (int i = 0; i < n; i++) {
        sum += xs[i];
    }
    return sum;
}

int main(void) {
    long xs[] = {3, 4, 5};
    long t = total(xs, 3);
    const char *probe = getenv("BLOODWORK_DEBUG_PROBE");
    printf("%ld %s\\n", t, probe ? probe : "");
    return 0;
}
"""


def _wait(app, cond, seconds=60):
    end = time.time() + seconds
    while time.time() < end and not cond():
        app.processEvents()
        time.sleep(0.02)
    return cond()


def test_breakpoint_stops_and_shows_values(tmp_path, monkeypatch):
    app = QCoreApplication.instance() or QCoreApplication([])
    src = tmp_path / "main.c"
    src.write_text(PROGRAM)
    exe = tmp_path / "prog"
    subprocess.run(["cc", "-g", "-O0", str(src), "-o", str(exe)], check=True)
    argv, env = adapter_command()
    monkeypatch.setenv("BLOODWORK_DEBUG_PROBE", "probe")
    import os
    s = DebugSession(breakpoints={str(src): [(7, None)]}, adapter=argv, adapter_env=env,
                     launch={"program": str(exe), "args": [], "cwd": str(tmp_path), "env": dict(os.environ),
                             "stop_at_main": (gdb_version() or (0, 0)) < (16, 0)})
    stops, out = [], []
    s.sig_stopped.connect(stops.append)
    s.sig_output.connect(lambda text, cat: out.append(text))
    s.start()
    assert _wait(app, lambda: stops or s.state == "ended"), "no stop"
    assert stops, f"the program ran past its breakpoint: {''.join(out)[-400:]}"
    frames = [(f.get("name"), f.get("line")) for f in stops[0]["frames"]]
    assert frames[0] == ("total", 7) and len(stops) == 1        # not the start-up stop at main

    got = {}

    def scopes(body, err):
        for sc in body.get("scopes", []):
            s.variables(sc["variablesReference"],
                        lambda b, e, n=sc["name"]: got.update({n: {v["name"]: v["value"] for v in b.get("variables", [])}}))
    s.scopes(stops[0]["frames"][0]["id"], scopes)
    assert _wait(app, lambda: "Locals" in got and "Arguments" in got, 20)
    assert "sum" in got["Locals"] and "xs" in got["Arguments"]

    for turn in (2, 3):                                                # the loop's next turns stop there too
        s.continue_()
        assert _wait(app, lambda n=turn: len(stops) == n)
    s.continue_()
    assert _wait(app, lambda: s.state == "ended", 30)
    assert any("12 probe" in t for t in out), "the program had the environment it was started with"
