"""A child process on a pseudo-terminal (POSIX): what the terminal pane runs apps and shells in.

The child gets a real terminal (``isatty()`` is true, ``TERM=xterm-256color``, its window size is
the pane's), so full-screen terminal apps work exactly as in a terminal window. The parent reads
the output from ``fd`` (non-blocking), writes input to it, and resizes it (the child gets
``SIGWINCH``).
"""

from __future__ import annotations

import os
import signal
import struct
import subprocess
import sys


class PtyProcess:
    def __init__(self, argv: list, cwd: str | None = None, env: dict | None = None, cols: int = 100, rows: int = 30):
        if sys.platform.startswith("win"):
            raise OSError("the terminal pane needs a POSIX system (Linux, macOS)")
        import fcntl
        import pty
        import termios
        master, slave = pty.openpty()
        self._set_size(slave, cols, rows)
        e = dict(os.environ if env is None else env)
        e.setdefault("TERM", "xterm-256color")
        e["TERM"] = "xterm-256color"
        e.setdefault("COLORTERM", "truecolor")
        e.pop("COLUMNS", None)          # (programs must ask the terminal: a fixed size would ignore resizes)
        e.pop("LINES", None)

        def setup():  # the child: own session, the pty as its controlling terminal
            os.setsid()
            fcntl.ioctl(0, termios.TIOCSCTTY, 0)

        self.proc = subprocess.Popen(argv, stdin=slave, stdout=slave, stderr=slave, cwd=cwd, env=e,
                                     preexec_fn=setup, close_fds=True)
        os.close(slave)
        self.fd = master
        flags = fcntl.fcntl(master, fcntl.F_GETFL)
        fcntl.fcntl(master, fcntl.F_SETFL, flags | os.O_NONBLOCK)
        self.cols, self.rows = cols, rows
        self._decoder = None
        import codecs
        self._decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")

    @staticmethod
    def _set_size(fd: int, cols: int, rows: int) -> None:
        import fcntl
        import termios
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    @property
    def pid(self) -> int:
        return self.proc.pid

    def read(self, n: int = 65536) -> str | None:
        """Text available now ("" = nothing yet; None = the child closed its end)."""
        try:
            data = os.read(self.fd, n)
        except BlockingIOError:
            return ""
        except OSError:
            return None
        if not data:
            return None
        return self._decoder.decode(data)

    def write(self, data: bytes | str) -> None:
        if isinstance(data, str):
            data = data.encode("utf-8")
        try:
            while data:
                k = os.write(self.fd, data)
                data = data[k:]
        except (BlockingIOError, OSError):
            pass

    def resize(self, cols: int, rows: int) -> None:
        if (cols, rows) == (self.cols, self.rows):
            return
        self.cols, self.rows = cols, rows
        try:
            self._set_size(self.fd, cols, rows)
        except OSError:
            pass

    def poll(self) -> int | None:
        return self.proc.poll()

    def is_running(self) -> bool:
        return self.proc.poll() is None

    def terminate(self, timeout: float = 2.0) -> int | None:
        """SIGTERM the child's process group, then SIGKILL; close the terminal."""
        if self.proc.poll() is None:
            try:
                os.killpg(self.proc.pid, signal.SIGTERM)
            except (ProcessLookupError, PermissionError):
                pass
            try:
                self.proc.wait(timeout)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except (ProcessLookupError, PermissionError):
                    pass
                try:
                    self.proc.wait(2)
                except subprocess.TimeoutExpired:
                    pass
        self.close()
        return self.proc.poll()

    def close(self) -> None:
        if self.fd >= 0:
            try:
                os.close(self.fd)
            except OSError:
                pass
            self.fd = -1


__all__ = ["PtyProcess"]
