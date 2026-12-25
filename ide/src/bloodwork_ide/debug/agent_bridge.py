"""The agent's view of the IDE's live debug session (the "gdb MCP" idea, after github.com/impervius/openmcpgdb).

The `bloodwork` MCP server's ``debug_*`` tools (agent_mcp.py) talk to the debugger the user is looking at, not to a
second gdb: the IDE listens on a private local socket (only this user can open it) and answers one JSON request per
connection, one line each way. Reading (state, stack, locals, evaluate, breakpoints) is always allowed; breakpoints,
watches and stepping change the session (the agent's tool permissions ask the user first); changing variables and
raw gdb commands are not offered.

The bridge works on a *backend*: an object with ``session`` (a DebugSession or None), ``last_stop`` (the stopped
event's info), ``breakpoints()`` -> {path: [(line, condition)]}, ``add_breakpoint(path, line, condition)``,
``add_watch(expr)`` and ``action(key)`` (continue, step_over, step_into, step_out). The debug plugin is one; tests
use a small fake around a real session.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

from qtpy.QtCore import QObject, QTimer
from qtpy.QtNetwork import QLocalServer, QLocalSocket

#: steps and continues wait this long for the next stop before answering "running"
STOP_WAIT_MS = 10_000
#: values longer than this are cut in answers (the agent can evaluate a part)
MAX_VALUE = 400


def socket_path() -> str:
    """This IDE's socket: in the user's runtime folder (or a private temp folder), one per IDE process."""
    base = os.environ.get("XDG_RUNTIME_DIR") or os.path.join(tempfile.gettempdir(), f"bloodwork-studio-{os.getuid()}")
    d = Path(base) / "bloodwork-studio"
    d.mkdir(parents=True, exist_ok=True, mode=0o700)
    return str(d / f"debug-{os.getpid()}.sock")


def _short(v: str) -> str:
    v = " ".join(str(v).split())
    return v if len(v) <= MAX_VALUE else v[: MAX_VALUE - 1] + "…"


def _frame_line(f: dict) -> dict:
    src = (f.get("source") or {}).get("path") or ""
    return {"name": f.get("name", "?"), "file": src, "line": f.get("line")}


class DebugBridge(QObject):
    def __init__(self, backend, path: str | None = None, parent=None):
        super().__init__(parent)
        self.backend = backend
        self.path = path or socket_path()
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.UserAccessOption)
        QLocalServer.removeServer(self.path)
        if not self.server.listen(self.path):
            raise OSError(f"debug bridge: cannot listen on {self.path}: {self.server.errorString()}")
        self.server.newConnection.connect(self._accept)
        self._waiters: list = []      # (callback) waiting for the next stop

    def close(self) -> None:
        self.server.close()
        QLocalServer.removeServer(self.path)

    # -- the stop the steps wait for -----------------------------------------------------------------
    def stopped(self) -> None:
        """The backend calls this when the session stops (or ends): answers waiting steps."""
        waiters, self._waiters = self._waiters, []
        for w in waiters:
            w()

    # -- connections -------------------------------------------------------------------------------
    def _accept(self) -> None:
        while self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            sock.setProperty("buf", b"")
            sock.readyRead.connect(lambda s=sock: self._read(s))

    def _read(self, sock: QLocalSocket) -> None:
        buf = bytes(sock.property("buf") or b"") + bytes(sock.readAll())
        sock.setProperty("buf", buf)
        if b"\n" not in buf:
            return
        line = buf.split(b"\n", 1)[0]

        def reply(obj: dict, s=sock) -> None:
            try:
                s.write((json.dumps(obj) + "\n").encode())
                s.flush()
                s.disconnectFromServer()
            except RuntimeError:
                pass
        try:
            req = json.loads(line)
            self.handle(req.get("op", ""), req.get("args") or {}, reply)
        except Exception as e:  # noqa: BLE001 - a bad request must not take the IDE down
            reply({"error": str(e)})

    # -- requests ----------------------------------------------------------------------------------
    def handle(self, op: str, args: dict, reply) -> None:
        b, s = self.backend, self.backend.session
        state = s.state if s is not None else "idle"
        if op == "state":
            reply(self._state())
        elif op == "breakpoints":
            reply({"breakpoints": [{"file": p, "line": ln, "condition": c or ""}
                                   for p, bps in b.breakpoints().items() for ln, c in bps]})
        elif op == "add_breakpoint":
            path = str(Path(args["file"]).resolve()) if args.get("file") else ""
            if not path or not Path(path).is_file():
                return reply({"error": f"no file {args.get('file')!r} (give a path in the project)"})
            b.add_breakpoint(path, int(args["line"]), args.get("condition") or None)
            reply({"ok": f"breakpoint at {Path(path).name}:{args['line']}" +
                   (f" when {args['condition']}" if args.get("condition") else "")})
        elif op == "add_watch":
            b.add_watch(str(args["expression"]))
            reply({"ok": f"watching {args['expression']}"})
        elif state != "paused":
            reply({"error": f"the app is not paused (debugger: {state}); set a breakpoint, or press F5 in the IDE",
                   **self._state()})
        elif op == "stack":
            frames = (b.last_stop or {}).get("frames") or []
            reply({"frames": [_frame_line(f) for f in frames[: int(args.get("limit") or 30)]]})
        elif op == "locals":
            self._locals(int(args.get("frame") or 0), reply)
        elif op == "evaluate":
            frame = self._frame(int(args.get("frame") or 0))
            if frame is None:
                return reply({"error": "no such frame"})

            def done(body, err):
                if err:
                    reply({"error": err})
                else:
                    reply({"expression": args["expression"], "value": _short(body.get("result", "")),
                           "type": body.get("type", "")})
            s.evaluate(str(args["expression"]), frame["id"], "watch", done)
        elif op in ("continue", "step_over", "step_into", "step_out"):
            sent = {"v": False}

            def answer():   # once: at the next stop, or "running" after STOP_WAIT_MS
                if not sent["v"]:
                    sent["v"] = True
                    reply(self._state())
            self._waiters.append(answer)
            QTimer.singleShot(STOP_WAIT_MS, answer)
            b.action(op)
        else:
            reply({"error": f"no op {op!r}"})

    def _frame(self, i: int) -> dict | None:
        frames = (self.backend.last_stop or {}).get("frames") or []
        return frames[i] if 0 <= i < len(frames) else None

    def _state(self) -> dict:
        s = self.backend.session
        state = s.state if s is not None else "idle"
        out = {"state": state}
        if state == "paused":
            stop = self.backend.last_stop or {}
            frames = stop.get("frames") or []
            out["reason"] = stop.get("reason", "")
            out["frames"] = [_frame_line(f) for f in frames[:8]]
            own = next((f for f in frames if (f.get("source") or {}).get("path")
                        and Path(f["source"]["path"]).exists()), None)
            if own is not None:
                out["paused_at"] = f"{own['source']['path']}:{own.get('line')}"
        return out

    def _locals(self, frame_index: int, reply) -> None:
        """The frame's scopes (Locals, Arguments) and their variables, with `self`'s fields one level down (through
        the pointer gdb shows for `&mut self`)."""
        s = self.backend.session
        frame = self._frame(frame_index)
        if frame is None:
            return reply({"error": "no such frame"})
        out: dict = {"frame": _frame_line(frame), "scopes": {}}
        pending = {"n": 0}

        def finish():
            if pending["n"] == 0:
                reply(out)

        def fetch(ref: int, into: list, depth: int):
            pending["n"] += 1

            def got(body, err):
                pending["n"] -= 1
                for v in body.get("variables", []) if not err else []:
                    row = {"name": v.get("name", ""), "value": _short(v.get("value", "")), "type": v.get("type", "")}
                    into.append(row)
                    ref2 = v.get("variablesReference") or 0
                    # open `self` (and the pointee under it) so its fields come with the answer
                    if ref2 and depth < 2 and (row["name"] == "self" or depth == 1):
                        row["fields"] = []
                        fetch(ref2, row["fields"], depth + 1)
                finish()
            s.variables(ref, got)

        def got_scopes(body, err):
            if err:
                return reply({"error": err})
            scopes = [sc for sc in body.get("scopes", []) if sc.get("name") in ("Locals", "Arguments")] \
                or body.get("scopes", [])[:1]
            if not scopes:
                return reply(out)
            for sc in scopes:
                out["scopes"][sc.get("name", "?")] = rows = []
                fetch(sc.get("variablesReference", 0), rows, 0)
        s.scopes(frame["id"], got_scopes)


def request(op: str, args: dict | None = None, path: str | None = None, timeout: float = 20.0) -> dict:
    """The client side (the MCP tools): one request to the IDE's bridge."""
    import socket
    path = path or find_socket()
    if not path:
        return {"error": "no Bloodwork debugger to talk to: start the agent from the IDE's Agent pane "
                         "(or open the project in Bloodwork)"}
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.settimeout(timeout)
    try:
        s.connect(path)
        s.sendall((json.dumps({"op": op, "args": args or {}}) + "\n").encode())
        data = b""
        while not data.endswith(b"\n"):
            chunk = s.recv(65536)
            if not chunk:
                break
            data += chunk
    except OSError as e:
        return {"error": f"the IDE's debugger did not answer ({e}); is Bloodwork still open?"}
    finally:
        s.close()
    try:
        return json.loads(data or b"{}")
    except ValueError:
        return {"error": "the IDE's debugger sent an answer that is not JSON"}


def find_socket(project_dir: str | None = None) -> str | None:
    """$BLOODWORK_DEBUG_SOCKET (an agent the IDE started), else the project's .bloodwork/debug-socket (written by the IDE)."""
    p = os.environ.get("BLOODWORK_DEBUG_SOCKET")
    if p and os.path.exists(p):
        return p
    root = project_dir or os.environ.get("BLOODWORK_PROJECT")
    if root:
        f = Path(root) / ".bloodwork" / "debug-socket"
        try:
            p = f.read_text(encoding="utf-8").strip()
        except OSError:
            return None
        return p if p and os.path.exists(p) else None
    return None
