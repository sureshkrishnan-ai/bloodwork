"""One debug session of the IDE (Qt side of :mod:`bloodwork_ide.debug.dap_client`).

Everything blocking (connecting, the start-up handshake) runs in a worker thread; responses and
events reach the GUI thread through queued signals, so the IDE never waits on the app: an app
paused at a breakpoint (its own UI frozen) leaves the IDE fully responsive.
"""

from __future__ import annotations

import os
import threading

from qtpy.QtCore import QObject, Qt, Signal

from .dap_client import DapClient, DapError, error_text

#: a breakpoint condition starting with this is a logpoint: the rest is the message ({expr} parts)
LOG_PREFIX = "log:"


def dap_breakpoint(line: int, condition: str | None) -> dict:
    """A Spyder-style ``(line, condition)`` breakpoint as a DAP SourceBreakpoint.
    ``log: x is {x}`` makes a logpoint; ``hits: 3`` (or ``>= 3``…) a hit-count breakpoint."""
    bp = {"line": int(line)}
    cond = (condition or "").strip()
    if not cond:
        return bp
    low = cond.lower()
    if low.startswith(LOG_PREFIX):
        bp["logMessage"] = cond[len(LOG_PREFIX):].strip()
    elif low.startswith("hits:"):
        bp["hitCondition"] = cond[5:].strip()
    else:
        bp["condition"] = cond
    return bp


def norm(path: str) -> str:
    return os.path.normcase(os.path.realpath(path))


class DebugSession(QObject):
    sig_state = Signal(str)            # connecting, running, paused, ended
    sig_stopped = Signal(dict)         # {"thread_id", "reason", "description", "frames", "threads"}
    sig_output = Signal(str, str)      # text, category
    sig_error = Signal(str)            # a problem worth showing the user
    sig_breakpoints = Signal(str, list)  # path, DAP breakpoints (verified / message)
    _sig_event = Signal(object)
    _sig_callback = Signal(object, object)
    _sig_ready = Signal(object)

    def __init__(self, port: int = 0, breakpoints: dict | None = None, exception_filters=("uncaught",),
                 just_my_code: bool = True, library_paths=(), parent=None, path_mappings=None,
                 adapter: list | None = None, launch: dict | None = None, adapter_env: dict | None = None,
                 break_on_panic: bool = True):
        super().__init__(parent)
        self.port = port
        #: a stdio adapter to start (``gdb -i=dap``) and what it launches: {program, args, cwd, env}
        self.adapter = list(adapter or [])
        self.launch = dict(launch or {})
        self.adapter_env = adapter_env
        self.break_on_panic = break_on_panic
        #: a remote app (a phone): [{"localRoot": project, "remoteRoot": the app's folder there}]
        self.path_mappings = list(path_mappings or [])
        self.breakpoints = {k: list(v) for k, v in (breakpoints or {}).items()}   # path -> [(line, cond)]
        self.exception_filters = list(exception_filters)
        self.just_my_code = just_my_code
        self.library_paths = [str(p) for p in library_paths]     # stepping skips these (Bloodwork's runtime)
        self.client = DapClient(on_event=self._sig_event.emit, on_closed=lambda: self._sig_event.emit(
            {"type": "event", "event": "_closed"}))
        self.capabilities: dict = {}
        #: "stopped" events of the start-up (the stop at main) the IDE does not show
        self._startup_stops = 0
        self.state = "idle"
        self.thread_id: int | None = None          # the thread that stopped
        self.threads: list[dict] = []
        self.frames: list[dict] = []
        self.stop_reason = ""
        self._sig_event.connect(self._on_event, Qt.QueuedConnection)
        self._sig_callback.connect(self._run_callback, Qt.QueuedConnection)
        self._sig_ready.connect(self._on_ready, Qt.QueuedConnection)

    # ------------------------------------------------------------------ start / end
    def start(self) -> None:
        self._set_state("connecting")
        threading.Thread(target=self._handshake, name="bloodwork-dap-start", daemon=True).start()

    def _handshake(self) -> None:
        if self.adapter:
            return self._handshake_launch()
        try:
            c = self.client
            c.connect("127.0.0.1", self.port, timeout=float(os.environ.get("BLOODWORK_DEBUG_CONNECT_TIMEOUT", "30")))
            self.capabilities = c.request("initialize", {
                "clientID": "bloodwork", "clientName": "Bloodwork", "adapterID": "debugpy", "locale": "en-us",
                "linesStartAt1": True, "columnsStartAt1": True, "pathFormat": "path",
                "supportsVariableType": True, "supportsVariablePaging": False,
                "supportsRunInTerminalRequest": False, "supportsProgressReporting": False})
            args = {"justMyCode": self.just_my_code, "subProcess": False, "redirectOutput": False,
                    "showReturnValue": True}
            if self.library_paths:
                args["rules"] = [{"path": p, "include": False} for p in self.library_paths]
            if self.path_mappings:
                args["pathMappings"] = self.path_mappings
            c.send("attach", args, lambda r: None)
            c.wait_event("initialized", timeout=30)
            results = []
            for path, bps in self.breakpoints.items():
                body = c.request("setBreakpoints", {"source": {"path": os.path.realpath(path)},
                                                    "breakpoints": [dap_breakpoint(*b) for b in bps]})
                results.append((path, body.get("breakpoints", [])))
            c.request("setExceptionBreakpoints", {"filters": self.exception_filters})
            c.request("configurationDone")
            self._sig_ready.emit(results)
        except Exception as exc:  # noqa: BLE001
            self._sig_ready.emit(exc)

    def _handshake_launch(self) -> None:
        """gdb's DAP server: start it, ``launch`` the app, set breakpoints, run."""
        try:
            c = self.client
            c.start_process(self.adapter, cwd=self.launch.get("cwd"), env=self.adapter_env)
            self.capabilities = c.request("initialize", {
                "clientID": "bloodwork", "clientName": "Bloodwork", "adapterID": "gdb", "locale": "en-us",
                "linesStartAt1": True, "columnsStartAt1": True, "pathFormat": "path",
                "supportsVariableType": True, "supportsVariablePaging": False,
                "supportsRunInTerminalRequest": False, "supportsProgressReporting": False}, timeout=30)
            # gdb (15) starts the program as soon as it is launched, before setBreakpoints arrives: an app could run
            # past its breakpoints. So the launch stops at main, the breakpoints go in, then it continues.
            # gdb 16 starts the program only at configurationDone: the breakpoints simply go in first (no stop at main)
            stop_main = bool(self.launch.get("stop_at_main", True))
            args = {"program": self.launch["program"], "args": list(self.launch.get("args", [])),
                    "cwd": self.launch.get("cwd") or os.getcwd()}
            if stop_main:
                args["stopAtBeginningOfMainSubprogram"] = True
            if self.launch.get("env"):
                args["env"] = dict(self.launch["env"])
            self._startup_stops = 1
            since = len(c.events)
            c.send("launch", args, lambda r: None)
            c.wait_event("initialized", timeout=60)
            first = None
            try:
                if not stop_main:
                    raise DapError("gdb 16: no stop at main")
                first = c.wait_event("stopped", timeout=float(os.environ.get("BLOODWORK_DEBUG_MAIN_TIMEOUT", "120")),
                                     since=since)
            except DapError:
                self._startup_stops = 0      # no stop at main (no debug info for it): carry on as before
            results = []
            for path, bps in self.breakpoints.items():
                body = c.request("setBreakpoints", {"source": {"path": os.path.realpath(path)},
                                                    "breakpoints": [dap_breakpoint(*b) for b in bps]}, timeout=30)
                results.append((path, body.get("breakpoints", [])))
            if self.break_on_panic:   # stop where a panic starts unwinding
                try:
                    c.request("setFunctionBreakpoints", {"breakpoints": [{"name": "rust_panic"}]}, timeout=20)
                except DapError:
                    pass
            try:
                c.request("configurationDone", timeout=30)
            except DapError as exc:
                if "notStopped" not in str(exc):   # gdb starts the inferior and still says notStopped
                    raise
            if first is not None:
                tid = (first.get("body") or {}).get("threadId")
                c.request("continue", {"threadId": tid} if tid is not None else {}, timeout=30)
            self._sig_ready.emit(results)
        except Exception as exc:  # noqa: BLE001
            self._sig_ready.emit(exc)

    def _on_ready(self, result) -> None:
        if isinstance(result, Exception):
            self.sig_error.emit(f"The debugger could not start: {result}")
            self.client.close()
            self._set_state("ended")
            return
        for path, bps in result:
            self.sig_breakpoints.emit(path, bps)
        if self.state == "connecting":
            self._set_state("running")

    def end(self, terminate: bool = True) -> None:
        """Stop debugging: ends the app (``terminate``) or lets it run on (detach)."""
        if self.client.connected:
            try:
                self.client.send("disconnect", {"terminateDebuggee": terminate, "restart": False},
                                 lambda r: None)
            except DapError:
                pass
        self._set_state("ended")

    def close(self) -> None:
        self.client.close()

    @property
    def active(self) -> bool:
        return self.state in ("connecting", "running", "paused")

    def _set_state(self, state: str) -> None:
        if state == self.state:
            return
        if self.state == "ended" and state != "ended":
            return
        self.state = state
        self.sig_state.emit(state)

    # ------------------------------------------------------------------ requests (async)
    def call(self, command: str, arguments: dict | None = None, callback=None) -> None:
        """Send a request; ``callback(body, error)`` runs on the GUI thread."""
        def done(resp, cb=callback):
            if cb is not None:
                self._sig_callback.emit(cb, resp)
        try:
            self.client.send(command, arguments, done)
        except DapError as exc:
            if callback is not None:
                callback({}, str(exc))

    def _run_callback(self, cb, resp) -> None:
        ok = resp.get("success", False)
        try:
            cb(resp.get("body") or {}, None if ok else error_text(resp))
        except Exception:  # noqa: BLE001
            import traceback
            traceback.print_exc()

    def _resume(self, command: str, thread_id: int | None = None) -> None:
        tid = thread_id or self.thread_id
        if tid is None or self.state != "paused":
            return
        self.call(command, {"threadId": tid})
        self.frames = []
        self._set_state("running")

    def continue_(self):
        self._resume("continue")

    def step_over(self):
        self._resume("next")

    def step_into(self):
        self._resume("stepIn")

    def step_out(self):
        self._resume("stepOut")

    def pause(self) -> None:
        if self.state != "running":
            return
        tid = self.thread_id or (self.threads[0]["id"] if self.threads else None)
        if tid is None:   # ask for the threads first: pause the main one
            self.call("threads", None, lambda body, err: body.get("threads") and self.call(
                "pause", {"threadId": body["threads"][0]["id"]}))
        else:
            self.call("pause", {"threadId": tid})

    def set_breakpoints(self, path: str, bps: list) -> None:
        self.breakpoints[path] = list(bps)
        if self.state in ("running", "paused"):
            self.call("setBreakpoints", {"source": {"path": os.path.realpath(path)}, "breakpoints": [dap_breakpoint(*b) for b in bps]},
                      lambda body, err, p=path: self.sig_breakpoints.emit(p, body.get("breakpoints", [])))

    def set_exception_filters(self, filters) -> None:
        self.exception_filters = list(filters)
        if self.state in ("running", "paused"):
            self.call("setExceptionBreakpoints", {"filters": self.exception_filters})

    def stack_trace(self, thread_id: int, callback) -> None:
        self.call("stackTrace", {"threadId": thread_id, "startFrame": 0, "levels": 200}, callback)

    def scopes(self, frame_id: int, callback) -> None:
        self.call("scopes", {"frameId": frame_id}, callback)

    def variables(self, ref: int, callback) -> None:
        self.call("variables", {"variablesReference": ref}, callback)

    def evaluate(self, expression: str, frame_id: int | None, context: str, callback) -> None:
        args = {"expression": expression, "context": context}
        if frame_id is not None:
            args["frameId"] = frame_id
        self.call("evaluate", args, callback)

    def set_variable(self, ref: int, name: str, value: str, callback) -> None:
        self.call("setVariable", {"variablesReference": ref, "name": name, "value": value}, callback)

    # ------------------------------------------------------------------ events
    def _on_event(self, msg: dict) -> None:
        ev = msg.get("event")
        body = msg.get("body") or {}
        if ev == "stopped" and self._startup_stops > 0:
            # The stop at main the launch asked for (breakpoints go in while the app waits there): not shown.
            self._startup_stops -= 1
            return
        if ev == "stopped":
            self.thread_id = body.get("threadId", self.thread_id)
            self.stop_reason = body.get("reason", "")
            self._set_state("paused")
            self._fetch_stop(body)
        elif ev == "continued":
            if self.state == "paused":
                self.frames = []
                self._set_state("running")
        elif ev == "output":
            cat = body.get("category", "console")
            if cat != "telemetry":
                self.sig_output.emit(body.get("output", ""), cat)
        elif ev in ("terminated", "exited", "_closed"):
            if ev == "exited":
                self.sig_output.emit(f"[the app exited with code {body.get('exitCode')}]\n", "console")
            self._set_state("ended")
        elif ev == "thread":
            pass

    def _fetch_stop(self, body: dict) -> None:
        tid = self.thread_id
        info = {"thread_id": tid, "reason": body.get("reason", ""), "description": body.get("description", ""),
                "text": body.get("text", ""), "frames": [], "threads": []}

        def got_frames(b, err):
            if self.state != "paused" or self.thread_id != tid:
                return
            self.frames = b.get("stackFrames", []) if not err else []
            info["frames"] = self.frames
            if info["reason"] == "exception" and self.capabilities.get("supportsExceptionInfoRequest"):
                self.call("exceptionInfo", {"threadId": tid}, got_exc)
            else:
                self.sig_stopped.emit(info)

        def got_exc(b, err):
            if not err:
                info["exception"] = b
                info["description"] = (f"{b.get('exceptionId', '')}: {b.get('description', '')}").strip(": ")
            self.sig_stopped.emit(info)

        def got_threads(b, err):
            self.threads = b.get("threads", []) if not err else []
            info["threads"] = self.threads
            self.stack_trace(tid, got_frames)

        self.call("threads", None, got_threads)


__all__ = ["DebugSession", "dap_breakpoint", "LOG_PREFIX", "norm"]
