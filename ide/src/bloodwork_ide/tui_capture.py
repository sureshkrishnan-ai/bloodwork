"""Run a terminal program in a pseudo-terminal, send it keys and capture its screen (text + PNG).

Used by the TUI tests and to make previews of Bloodcell TUI apps::

    python -m bloodwork_ide.tui_capture PROGRAM --size 100x30 --keys "Tab,Tab,Enter" --png out.png

Keys are names (Up, Down, Left, Right, Enter, Tab, BackTab, Esc, Space, Backspace, F1..F12, PgUp, PgDn, Home,
End, Ctrl+X, wait:MS) or plain text; ``click:X:Y`` presses the left mouse button at a cell. The screen is the
IDE's own VT emulator (vt.py); the PNG is drawn by tui_cells (the designer's cell painter).
"""
from __future__ import annotations

import argparse
import fcntl
import os
import pty
import select
import signal
import struct
import termios
import time

from .vt import Screen

KEYS = {"Up": "\x1b[A", "Down": "\x1b[B", "Right": "\x1b[C", "Left": "\x1b[D", "Enter": "\r", "Tab": "\t",
        "BackTab": "\x1b[Z", "Esc": "\x1b", "Space": " ", "Backspace": "\x7f", "Delete": "\x1b[3~", "Home": "\x1b[H",
        "End": "\x1b[F", "PgUp": "\x1b[5~", "PgDn": "\x1b[6~", "F1": "\x1bOP", "F2": "\x1bOQ", "F3": "\x1bOR",
        "F4": "\x1bOS", "F5": "\x1b[15~", "F6": "\x1b[17~", "F7": "\x1b[18~", "F8": "\x1b[19~", "F9": "\x1b[20~",
        "F10": "\x1b[21~", "F11": "\x1b[23~", "F12": "\x1b[24~", "Comma": ","}


def key_bytes(k: str) -> bytes:
    if k in KEYS:
        return KEYS[k].encode()
    if k.startswith("Ctrl+") and len(k) == 6:
        return bytes([ord(k[5].upper()) - 64])
    if k.startswith("click:"):
        _, x, y = k.split(":")
        return f"\x1b[<0;{int(x) + 1};{int(y) + 1}M\x1b[<0;{int(x) + 1};{int(y) + 1}m".encode()
    if k.startswith("wheel:"):
        _, d, x, y = k.split(":")
        return f"\x1b[<{64 if d == 'up' else 65};{int(x) + 1};{int(y) + 1}M".encode()
    return k.encode()


class Session:
    """A program in a pty of `cols` x `rows`, its output fed to a VT screen."""

    def __init__(self, argv: list[str], cols: int = 100, rows: int = 30, cwd: str | None = None, env: dict | None = None):
        self.screen = Screen(cols, rows)
        self.pid, self.fd = pty.fork()
        if self.pid == 0:
            if cwd:
                os.chdir(cwd)
            e = dict(env or os.environ)
            e["TERM"] = "xterm-256color"
            os.execvpe(argv[0], argv, e)
        fcntl.ioctl(self.fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))
        os.kill(self.pid, signal.SIGWINCH)

    def pump(self, seconds: float = 0.3) -> None:
        end = time.time() + seconds
        while True:
            left = end - time.time()
            if left <= 0:
                return
            r, _, _ = select.select([self.fd], [], [], left)
            if not r:
                return
            try:
                data = os.read(self.fd, 65536)
            except OSError:
                return
            if not data:
                return
            self.screen.feed(data.decode("utf-8", "replace"))

    def send(self, keys: list[str], pause: float = 0.25) -> None:
        for k in keys:
            if k.startswith("wait:"):
                self.pump(int(k[5:]) / 1000)
                continue
            os.write(self.fd, key_bytes(k))
            self.pump(pause)

    def text(self) -> str:
        return self.screen.text()

    def png(self, path: str) -> str:
        from qtpy.QtWidgets import QApplication
        from .tui_cells import save_png
        _app = QApplication.instance() or QApplication([])
        return save_png(self.screen.lines(), self.screen.cols, self.screen.rows, path, font_size=11.0)

    def close(self) -> int:
        try:
            os.kill(self.pid, signal.SIGTERM)
        except OSError:
            pass
        try:
            _, status = os.waitpid(self.pid, 0)
        except ChildProcessError:
            status = 0
        try:
            os.close(self.fd)
        except OSError:
            pass
        return status

    def alive(self) -> bool:
        try:
            pid, _ = os.waitpid(self.pid, os.WNOHANG)
        except ChildProcessError:
            return False
        return pid == 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("program", nargs="+")
    ap.add_argument("--size", default="100x30")
    ap.add_argument("--keys", default="")
    ap.add_argument("--png")
    ap.add_argument("--wait", type=float, default=1.0, help="seconds before the first key")
    a = ap.parse_args(argv)
    cols, rows = (int(v) for v in a.size.split("x"))
    s = Session(a.program, cols, rows)
    s.pump(a.wait)
    s.send([k for k in a.keys.split(",") if k] if a.keys else [])
    s.pump(0.4)
    print(s.text())
    if a.png:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        s.png(a.png)
    s.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
