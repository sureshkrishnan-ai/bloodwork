"""A small Debug Adapter Protocol (DAP) client: the IDE talks to gdb's built-in DAP server
(``gdb -i=dap``, gdb >= 14) with it, over the adapter's stdio (:meth:`DapClient.start_process`)
or a localhost socket (:meth:`DapClient.connect`).

Pure Python (socket + one reader thread), no Qt: :class:`bloodwork_ide.debug.session.DebugSession`
puts a Qt face on it, and the unit tests drive it directly against a real debugpy process.

* :meth:`DapClient.request` sends a request and waits for its response (raises :class:`DapError`
  when the adapter says ``success: false``);
* :meth:`DapClient.send` sends one and calls ``callback(response)`` from the reader thread;
* events go to ``on_event(msg)`` (reader thread) and are also kept so a caller can
  :meth:`DapClient.wait_event` for one.

The channel is localhost only: :meth:`connect` refuses any other host.
"""

from __future__ import annotations

import json
import socket
import threading
import time

LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


class DapError(RuntimeError):
    """The adapter answered a request with ``success: false`` (or the channel closed)."""

    def __init__(self, message: str, response: dict | None = None):
        super().__init__(message)
        self.response = response or {}


class DapClient:
    def __init__(self, on_event=None, on_closed=None):
        self.on_event = on_event
        self.on_closed = on_closed
        self.sock: socket.socket | None = None
        self._seq = 0
        self._lock = threading.Lock()
        self._send_lock = threading.Lock()
        self._pending: dict[int, object] = {}     # seq -> callback | [threading.Event, response]
        self._events: list[dict] = []
        self._cond = threading.Condition()
        self._reader: threading.Thread | None = None
        self.closed = False

    # ------------------------------------------------------------------ connection
    def connect(self, host: str, port: int, timeout: float = 15.0) -> None:
        """Connect to a debug adapter listening on ``host:port`` (retrying until ``timeout``)."""
        if host not in LOCAL_HOSTS:
            raise DapError(f"refusing a non-local debug channel: {host}")
        deadline = time.monotonic() + timeout
        last = None
        while True:
            try:
                s = socket.create_connection((host, port), timeout=2)
                break
            except OSError as exc:
                last = exc
                if time.monotonic() > deadline:
                    raise DapError(f"could not connect to the debugger on {host}:{port}: {last}") from exc
                time.sleep(0.1)
        s.settimeout(None)
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.sock = s
        self.closed = False
        self._reader = threading.Thread(target=self._read_loop, name="bloodwork-dap-reader", daemon=True)
        self._reader.start()

    def start_process(self, argv: list[str], cwd: str | None = None, env: dict | None = None) -> None:
        """Start a stdio debug adapter (``gdb -i=dap``) and talk to it over its stdin/stdout."""
        import subprocess
        proc = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                cwd=cwd, env=env, bufsize=0)
        self.process = proc
        self.stderr_lines: list[str] = []

        def drain():
            for line in iter(proc.stderr.readline, b""):
                self.stderr_lines.append(line.decode(errors="replace"))
                del self.stderr_lines[:-200]
        threading.Thread(target=drain, daemon=True, name="bloodwork-dap-stderr").start()
        self.sock = _PipeSocket(proc)
        self.closed = False
        self._reader = threading.Thread(target=self._read_loop, name="bloodwork-dap-reader", daemon=True)
        self._reader.start()

    def close(self) -> None:
        if self.sock is not None:
            try:
                self.sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            try:
                self.sock.close()
            except OSError:
                pass
        self.sock = None

    @property
    def connected(self) -> bool:
        return self.sock is not None and not self.closed

    # ------------------------------------------------------------------ sending
    def _next_seq(self) -> int:
        with self._lock:
            self._seq += 1
            return self._seq

    def _write(self, msg: dict) -> None:
        if self.sock is None or self.closed:
            raise DapError("the debug session has ended")
        data = json.dumps(msg).encode("utf-8")
        frame = b"Content-Length: %d\r\n\r\n" % len(data) + data
        with self._send_lock:
            try:
                self.sock.sendall(frame)
            except OSError as exc:
                raise DapError(f"the debug session has ended ({exc})") from exc

    def send(self, command: str, arguments: dict | None = None, callback=None) -> int:
        """Send a request; ``callback(response)`` is called from the reader thread."""
        seq = self._next_seq()
        msg = {"seq": seq, "type": "request", "command": command}
        if arguments is not None:
            msg["arguments"] = arguments
        if callback is not None:
            with self._lock:
                self._pending[seq] = callback
        self._write(msg)
        return seq

    def request(self, command: str, arguments: dict | None = None, timeout: float = 15.0) -> dict:
        """Send a request and wait for its response; returns the response ``body``."""
        ev = threading.Event()
        box: list = [ev, None]
        seq = self._next_seq()
        msg = {"seq": seq, "type": "request", "command": command}
        if arguments is not None:
            msg["arguments"] = arguments
        with self._lock:
            self._pending[seq] = box
        self._write(msg)
        if not ev.wait(timeout):
            with self._lock:
                self._pending.pop(seq, None)
            raise DapError(f"{command}: no answer from the debugger in {timeout:.0f} s")
        resp = box[1]
        if resp is None:
            raise DapError("the debug session has ended")
        if not resp.get("success", False):
            raise DapError(error_text(resp), resp)
        return resp.get("body") or {}

    def respond(self, request: dict, success: bool = True, body: dict | None = None, message: str = "") -> None:
        """Answer a reverse request from the adapter (e.g. ``runInTerminal``)."""
        msg = {"seq": self._next_seq(), "type": "response", "request_seq": request.get("seq"),
               "command": request.get("command"), "success": success}
        if body is not None:
            msg["body"] = body
        if message:
            msg["message"] = message
        self._write(msg)

    # ------------------------------------------------------------------ events
    def wait_event(self, name: str, timeout: float = 15.0, predicate=None, since: int = 0) -> dict:
        """Wait for an event named ``name`` (that matches ``predicate``), received at index
        ``since`` or later of :attr:`events` (use ``len(client.events)`` before acting)."""
        deadline = time.monotonic() + timeout
        with self._cond:
            while True:
                for ev in self._events[since:]:
                    if ev.get("event") == name and (predicate is None or predicate(ev)):
                        return ev
                left = deadline - time.monotonic()
                if left <= 0 or self.closed:
                    raise DapError(f"no {name!r} event from the debugger" +
                                   (" (session ended)" if self.closed else f" in {timeout:.0f} s"))
                self._cond.wait(min(left, 0.2))

    @property
    def events(self) -> list[dict]:
        with self._cond:
            return list(self._events)

    # ------------------------------------------------------------------ reading
    def _read_loop(self) -> None:
        buf = b""
        sock = self.sock
        try:
            while True:
                while b"\r\n\r\n" not in buf:
                    chunk = sock.recv(65536)
                    if not chunk:
                        return
                    buf += chunk
                head, buf = buf.split(b"\r\n\r\n", 1)
                length = 0
                for line in head.split(b"\r\n"):
                    k, _, v = line.partition(b":")
                    if k.strip().lower() == b"content-length":
                        length = int(v.strip())
                while len(buf) < length:
                    chunk = sock.recv(max(65536, length - len(buf)))
                    if not chunk:
                        return
                    buf += chunk
                body, buf = buf[:length], buf[length:]
                try:
                    msg = json.loads(body.decode("utf-8"))
                except ValueError:
                    continue
                self._dispatch(msg)
        except OSError:
            return
        finally:
            self._closed()

    def _dispatch(self, msg: dict) -> None:
        kind = msg.get("type")
        if kind == "response":
            with self._lock:
                target = self._pending.pop(msg.get("request_seq"), None)
            if isinstance(target, list):
                target[1] = msg
                target[0].set()
            elif callable(target):
                try:
                    target(msg)
                except Exception:  # noqa: BLE001 - a callback bug must not kill the reader
                    import traceback
                    traceback.print_exc()
        elif kind == "event":
            with self._cond:
                self._events.append(msg)
                if len(self._events) > 5000:
                    del self._events[:1000]
                self._cond.notify_all()
            if self.on_event is not None:
                try:
                    self.on_event(msg)
                except Exception:  # noqa: BLE001
                    import traceback
                    traceback.print_exc()
        elif kind == "request":   # reverse requests: Bloodwork starts processes itself
            try:
                self.respond(msg, success=False, message=f"{msg.get('command')} is not supported")
            except DapError:
                pass

    def _closed(self) -> None:
        self.closed = True
        with self._lock:
            pending, self._pending = self._pending, {}
        for target in pending.values():
            if isinstance(target, list):
                target[0].set()
            elif callable(target):
                try:
                    target({"success": False, "message": "the debug session has ended"})
                except Exception:  # noqa: BLE001
                    pass
        with self._cond:
            self._cond.notify_all()
        if self.on_closed is not None:
            try:
                self.on_closed()
            except Exception:  # noqa: BLE001
                pass


class _PipeSocket:
    """The bits of a socket the client uses, over a child process's stdin/stdout."""

    def __init__(self, proc):
        self.proc = proc

    def sendall(self, data: bytes) -> None:
        try:
            self.proc.stdin.write(data)
            self.proc.stdin.flush()
        except (BrokenPipeError, ValueError) as exc:
            raise OSError(str(exc)) from exc

    def recv(self, n: int) -> bytes:
        import os
        try:
            return os.read(self.proc.stdout.fileno(), n)
        except (OSError, ValueError):
            return b""

    def shutdown(self, how) -> None:
        pass

    def close(self) -> None:
        try:
            self.proc.stdin.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            self.proc.wait(timeout=3)
        except Exception:  # noqa: BLE001
            self.proc.kill()


def error_text(resp: dict) -> str:
    body = resp.get("body") or {}
    err = body.get("error") or {}
    fmt = err.get("format")
    if fmt:
        for k, v in (err.get("variables") or {}).items():
            fmt = fmt.replace("{" + k + "}", str(v))
        return fmt
    return resp.get("message") or f"{resp.get('command')} failed"


def free_port() -> int:
    """A free TCP port on 127.0.0.1 (the debug adapter listens there)."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


__all__ = ["DapClient", "DapError", "free_port", "error_text", "LOCAL_HOSTS"]
