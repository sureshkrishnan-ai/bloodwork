"""Agents read the IDE's live debug session (debug/agent_bridge.py, the `bloodwork` MCP server's debug_* tools): on a
real native program (C) under gdb, the bridge answers state, stack, locals (with values), evaluate and breakpoints over
its private socket, and a continue answers at the next stop."""

import os
import shutil
import subprocess
import threading
import time

import pytest
from qtpy.QtWidgets import QApplication

from bloodwork_ide.debug.session import DebugSession
from bloodwork_ide.plugins.debug import adapter_command, gdb_version

from test_debug_session import PROGRAM

pytestmark = pytest.mark.skipif(not shutil.which("cc") or (gdb_version() or (0, 0)) < (14, 0),
                                reason="needs a C compiler and gdb 14+")


class Backend:
    """What the debug plugin gives the bridge, around a real session."""

    def __init__(self, session):
        self.session = session
        self.last_stop = None
        self.bps = {}
        self.watches = []
        self.bridge = None

    def breakpoints(self):
        return self.bps

    def add_breakpoint(self, path, line, condition=None):
        self.bps.setdefault(path, []).append((line, condition))

    def add_watch(self, expr):
        self.watches.append(expr)

    def action(self, key):
        {"continue": self.session.continue_, "step_over": self.session.step_over}[key]()


def ask(app, op, args=None, path=None):
    """A client request from another thread (as the MCP server is another process), the Qt loop pumped meanwhile."""
    from bloodwork_ide.debug.agent_bridge import request
    out = {}
    t = threading.Thread(target=lambda: out.update(r=request(op, args or {}, path=path)))
    t.start()
    end = time.time() + 30
    while t.is_alive() and time.time() < end:
        app.processEvents()
        time.sleep(0.01)
    return out.get("r")


def test_agent_reads_and_steps_the_live_session(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    from bloodwork_ide.debug.agent_bridge import DebugBridge
    src = tmp_path / "main.c"
    src.write_text(PROGRAM)
    exe = tmp_path / "prog"
    subprocess.run(["cc", "-g", "-O0", str(src), "-o", str(exe)], check=True)
    argv, env = adapter_command()
    s = DebugSession(breakpoints={str(src): [(7, None)]}, adapter=argv, adapter_env=env,
                     launch={"program": str(exe), "args": [], "cwd": str(tmp_path), "env": dict(os.environ),
                             "stop_at_main": (gdb_version() or (0, 0)) < (16, 0)})
    be = Backend(s)
    bridge = DebugBridge(be, path=str(tmp_path / "debug.sock"))

    def stopped(info):
        be.last_stop = info
        bridge.stopped()
    s.sig_stopped.connect(stopped)
    path = bridge.path
    try:
        assert ask(app, "state", path=path)["state"] in ("idle", "connecting", "running")
        s.start()
        end = time.time() + 60
        while be.last_stop is None and time.time() < end:
            app.processEvents()
            time.sleep(0.02)
        st = ask(app, "state", path=path)
        assert st["state"] == "paused" and st["paused_at"].endswith("main.c:7"), st
        stack = ask(app, "stack", path=path)["frames"]
        assert stack[0]["name"] == "total" and stack[1]["name"] == "main"
        loc = ask(app, "locals", path=path)
        vals = {v["name"]: v["value"] for rows in loc["scopes"].values() for v in rows}
        assert vals["sum"] == "0" and "xs" in vals, loc
        ev = ask(app, "evaluate", {"expression": "sum + 41"}, path=path)
        assert ev["value"] == "41", ev
        assert ask(app, "add_breakpoint", {"file": str(src), "line": 9, "condition": "sum > 5"}, path=path)["ok"]
        assert be.bps == {str(src.resolve()): [(9, "sum > 5")]}
        # continue: the answer comes at the next stop (the loop's next turn), with sum moved on
        st2 = ask(app, "continue", path=path)
        assert st2["state"] == "paused", st2
        vals = {v["name"]: v["value"] for rows in ask(app, "locals", path=path)["scopes"].values() for v in rows}
        assert vals["sum"] == "3"
        assert "error" in ask(app, "nonsense", path=path)
        # the MCP tool's text, through the socket the IDE hands agents
        monkeypatch.setenv("BLOODWORK_DEBUG_SOCKET", path)
        from bloodwork_ide import agent_cli as C
        out = {}
        t = threading.Thread(target=lambda: out.update(t=C.tool_debug("evaluate", {"expression": "sum"})))
        t.start()
        while t.is_alive():
            app.processEvents()
            time.sleep(0.01)
        assert out["t"].startswith("sum = 3"), out
    finally:
        s.end(terminate=True)
        bridge.close()
        end = time.time() + 5
        while s.state != "ended" and time.time() < end:
            app.processEvents()
            time.sleep(0.02)
        s.close()
