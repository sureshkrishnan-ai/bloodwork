"""The IDE's terminal pane: a real terminal (pseudo-terminal + screen emulator) inside the IDE.

Run (F9) of a terminal app starts ``python main.py`` here, so the preview is the real app with
keyboard, mouse and resizing; the pane also opens a shell in the project folder. The program
runs on a pty (:mod:`.pty_process`); its output is interpreted by :mod:`.vt` and painted with the
terminal designer's cell painter (:mod:`.tui_cells`).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from qtpy.QtCore import QSize, QSocketNotifier, Qt, QTimer, Signal
from qtpy.QtGui import QColor, QPainter, QPixmap
from qtpy.QtWidgets import QApplication, QHBoxLayout, QLabel, QToolButton, QVBoxLayout, QWidget

from . import term_trace
from .pty_process import PtyProcess
from .tui_cells import CellPainter, mono_font
from .vt import Screen, key_bytes, mouse_bytes

_QT_KEYS = {Qt.Key_Up: "up", Qt.Key_Down: "down", Qt.Key_Left: "left", Qt.Key_Right: "right",
            Qt.Key_Home: "home", Qt.Key_End: "end", Qt.Key_PageUp: "pageup", Qt.Key_PageDown: "pagedown",
            Qt.Key_Insert: "insert", Qt.Key_Delete: "delete", Qt.Key_Return: "enter", Qt.Key_Enter: "enter",
            Qt.Key_Backspace: "backspace", Qt.Key_Tab: "tab", Qt.Key_Backtab: "tab", Qt.Key_Escape: "escape",
            Qt.Key_Space: "space"}
for _i in range(1, 13):
    _QT_KEYS[getattr(Qt, f"Key_F{_i}")] = f"f{_i}"


class TerminalView(QWidget):
    """One terminal session (see the module docs)."""

    sig_exited = Signal(int)
    sig_title = Signal(str)
    sig_output = Signal(str)

    def __init__(self, parent=None, font_size: float = 10.5):
        super().__init__(parent)
        self.cp = CellPainter(mono_font(font_size), default_fg="#d4d4d4", default_bg="#1e1e1e")
        self.screen = Screen(100, 30)
        self.proc: PtyProcess | None = None
        self._notifier: QSocketNotifier | None = None
        self.scroll = 0
        self.exit_code: int | None = None
        self.output_log: list = []       # raw text (tests, "copy all")
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(True)
        # keys come straight to keyPressEvent: through the input method (IBus on GNOME) they took a second, async
        # path and the agent's input line jumped and lost characters
        self.setAttribute(Qt.WA_InputMethodEnabled, False)
        self.setObjectName("bw_terminal_view")
        self._repaint = QTimer(self)
        self._repaint.setSingleShot(True)
        self._repaint.setInterval(16)
        self._repaint.timeout.connect(self.update)
        # synchronized output (mode 2026): agent CLIs (Claude Code) erase and redraw their screen in one frame;
        # painting half of it is the flicker and the input line that seems to vanish. The last whole frame is
        # painted until the program ends the frame (or 250 ms pass without it).
        self._frame: tuple | None = None
        self._sync_cap = QTimer(self)
        self._sync_cap.setSingleShot(True)
        self._sync_cap.setInterval(250)
        self._sync_cap.timeout.connect(self._sync_expired)
        self._buttons = -1
        self.setMinimumSize(200, 80)
        # every pixel is painted here: Qt need not paint the pane behind it first
        self.setAttribute(Qt.WA_OpaquePaintEvent, True)
        # each screen row as a picture, drawn again only when its text or colours change (an agent redraws
        # the whole screen many times a second; typing changes a row or two)
        self._row_cache: dict = {}
        self._row_cache_for: tuple = ()

    # -- the process ------------------------------------------------------------------------------
    def grid_size(self) -> tuple[int, int]:
        cols = max(20, int(self.width() // self.cp.cw))
        rows = max(5, int(self.height() // self.cp.ch))
        return cols, rows

    def start(self, argv: list, cwd: str | None = None, env: dict | None = None, banner: str = "") -> None:
        self.stop()
        cols, rows = self.grid_size()
        self.screen = Screen(cols, rows, reply=self._reply)
        if banner:
            self.screen.feed(banner.replace("\n", "\r\n"))
        self.exit_code = None
        self.output_log = []
        self.proc = PtyProcess(argv, cwd=cwd, env=env, cols=cols, rows=rows)
        self._notifier = QSocketNotifier(self.proc.fd, QSocketNotifier.Read, self)
        self._notifier.activated.connect(self._readable)
        self.setFocus()
        self.update()

    def _reply(self, data: str) -> None:
        if self.proc is not None:
            self.proc.write(data)

    def _readable(self, *_a) -> None:
        p = self.proc
        if p is None:
            return
        chunks = []
        for _ in range(64):
            t = p.read()
            if t is None:
                self._ended()
                break
            if not t:
                break
            chunks.append(t)
        if chunks:
            text = "".join(chunks)
            self.output_log.append(text)
            if len(self.output_log) > 4000:
                del self.output_log[:1000]
            term_trace.log("out", text)
            self.screen.feed(text)
            self.sig_output.emit(text)
            # only a new title: this runs for every chunk of output (each typed key's echo)
            if self.screen.title and self.screen.title != getattr(self, "_title_sent", None):
                self._title_sent = self.screen.title
                self.sig_title.emit(self.screen.title)
            self.scroll = 0
            if self.screen.sync:
                if not self._sync_cap.isActive():
                    self._sync_cap.start()
            else:
                self._sync_cap.stop()
                if not self._repaint.isActive():
                    self._repaint.start()

    def _sync_expired(self) -> None:
        self.screen.sync = False      # a program that never ends its frame still gets painted
        self.update()

    def _ended(self) -> None:
        if self._notifier is not None:
            self._notifier.setEnabled(False)
            self._notifier.deleteLater()
            self._notifier = None
        p = self.proc
        code = None
        if p is not None:
            try:
                code = p.proc.wait(2)
            except Exception:  # noqa: BLE001
                code = p.poll()
            p.close()
        self.proc = None
        self.exit_code = code if code is not None else -1
        if self.screen.buf is self.screen.alt:       # back from a full-screen app
            self.screen.feed("\x1b[?1049l")
        self.screen.feed(f"\r\n\x1b[2m[process exited with code {self.exit_code}]\x1b[0m\r\n")
        self.update()
        self.sig_exited.emit(self.exit_code)

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.is_running()

    def stop(self) -> None:
        p = self.proc
        if p is None:
            return
        if self._notifier is not None:
            self._notifier.setEnabled(False)
            self._notifier.deleteLater()
            self._notifier = None
        self.proc = None
        code = p.terminate()
        self.exit_code = code if code is not None else -1
        self.screen.feed("\x1b[?1049l" if self.screen.buf is self.screen.alt else "")
        self.screen.feed(f"\r\n\x1b[2m[stopped]\x1b[0m\r\n")
        self.update()
        self.sig_exited.emit(self.exit_code)

    def send(self, data: bytes | str) -> None:
        term_trace.log("send", data)
        if self.proc is not None:
            self.proc.write(data)

    def text(self) -> str:
        return self.screen.text()

    # -- painting / size ---------------------------------------------------------------------------
    def sizeHint(self):  # noqa: N802
        w, h = self.cp.size_for(100, 30)
        return QSize(w, h)

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        cols, rows = self.grid_size()
        term_trace.log("resize", f"{e.size().width()}x{e.size().height()} -> {cols}x{rows}")
        if (cols, rows) != (self.screen.cols, self.screen.rows):
            self.screen.resize(cols, rows)
            if self.proc is not None:
                self.proc.resize(cols, rows)

    def _paint_rows(self, p: QPainter, lines: list) -> None:
        cw, ch = self.cp.cw, self.cp.ch
        dpr = self.devicePixelRatioF()
        width = max(1, self.width())
        want = (width, ch, cw, dpr, self.cp.default_bg)
        if self._row_cache_for != want:
            self._row_cache, self._row_cache_for = {}, want
        cache = self._row_cache
        for y, row in enumerate(lines):
            key = tuple(tuple(run) for run in row)
            hit = cache.get(y)
            if hit is None or hit[0] != key:
                pm = QPixmap(int(width * dpr) + 1, int(ch * dpr) + 1)
                pm.setDevicePixelRatio(dpr)
                pm.fill(QColor(self.cp.default_bg))
                pp = QPainter(pm)
                self.cp.paint(pp, [row])
                pp.end()
                hit = cache[y] = (key, pm)
            p.drawPixmap(0, int(round(y * ch)), hit[1])
        for y in [y for y in cache if y >= len(lines)]:
            del cache[y]

    def paintEvent(self, e):  # noqa: N802
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(self.cp.default_bg))
        s = self.screen
        if s.sync and self._frame is not None:
            lines, cursor = self._frame
        else:
            lines = s.lines(self.scroll)
            cursor = (s.x, s.y) if s.cursor_visible and self.scroll == 0 else None
            self._frame = (lines, cursor)
        self._paint_rows(p, lines)
        if cursor is not None and self.proc is not None:
            c = QColor("#d4d4d4")
            c.setAlpha(170 if self.hasFocus() else 70)
            p.fillRect(int(cursor[0] * self.cp.cw), int(cursor[1] * self.cp.ch), int(self.cp.cw), int(self.cp.ch), c)
        p.end()

    # -- input ----------------------------------------------------------------------------------------
    def event(self, e):  # noqa: N802
        from qtpy.QtCore import QEvent
        if e.type() == QEvent.ShortcutOverride and self.proc is not None:
            e.accept()      # every key goes to the program (F9, Ctrl+S... are the app's while it has the focus)
            return True
        if e.type() == QEvent.KeyPress and e.key() in (Qt.Key_Tab, Qt.Key_Backtab):
            self.keyPressEvent(e)
            return True
        return super().event(e)

    def keyPressEvent(self, e):  # noqa: N802
        term_trace.log("key", f"{e.key():#x} {e.text()!r} mods={int(e.modifiers()):#x} repeat={e.isAutoRepeat()}")
        if self.proc is None:
            return super().keyPressEvent(e)
        mods = e.modifiers()
        shift, ctrl, alt = bool(mods & Qt.ShiftModifier), bool(mods & Qt.ControlModifier), bool(mods & Qt.AltModifier)
        if ctrl and shift and e.key() == Qt.Key_V:
            return self.paste()
        if ctrl and shift and e.key() == Qt.Key_C:
            QApplication.clipboard().setText(self.text())
            return None
        name = _QT_KEYS.get(e.key(), "")
        if e.key() == Qt.Key_Backtab:
            shift = True
        text = e.text()
        if (ctrl or (alt and not text)) and not name and 0x20 <= e.key() < 0x7F:
            # Ctrl+letter, and Alt+letter when Qt gives no text for it (a TUI app's menu: Alt+F)
            text = chr(e.key()) if alt and shift else chr(e.key()).lower()
        data = key_bytes(name, text, shift=shift, ctrl=ctrl, alt=alt, app_cursor=self.screen.app_cursor)
        if data:
            self.scroll = 0
            self.send(data)

    def paste(self) -> None:
        text = QApplication.clipboard().text()
        if not text or self.proc is None:
            return
        if self.screen.bracketed_paste:
            self.send(b"\x1b[200~" + text.encode() + b"\x1b[201~")
        else:
            self.send(text.replace("\n", "\r"))

    def _cell(self, e):
        pos = e.pos() if hasattr(e, "pos") else e.position().toPoint()
        return int(pos.x() // self.cp.cw), int(pos.y() // self.cp.ch)

    def _mods(self, e):
        m = e.modifiers()
        return dict(shift=bool(m & Qt.ShiftModifier), alt=bool(m & Qt.AltModifier), ctrl=bool(m & Qt.ControlModifier))

    @staticmethod
    def _btn(b) -> int:
        return {Qt.LeftButton: 0, Qt.MiddleButton: 1, Qt.RightButton: 2}.get(b, 0)

    def mousePressEvent(self, e):  # noqa: N802
        self.setFocus()
        x, y = self._cell(e)
        self._buttons = self._btn(e.button())
        self.send(mouse_bytes(self.screen, "press", self._buttons, x, y, **self._mods(e)))

    def mouseReleaseEvent(self, e):  # noqa: N802
        x, y = self._cell(e)
        self.send(mouse_bytes(self.screen, "release", self._btn(e.button()), x, y, **self._mods(e)))
        self._buttons = -1

    def mouseMoveEvent(self, e):  # noqa: N802
        x, y = self._cell(e)
        self.send(mouse_bytes(self.screen, "move", self._buttons, x, y, **self._mods(e)))

    def wheelEvent(self, e):  # noqa: N802
        dy = e.angleDelta().y()
        pos = e.position().toPoint() if hasattr(e, "position") else e.pos()
        x, y = int(pos.x() // self.cp.cw), int(pos.y() // self.cp.ch)
        if self.screen.mouse and self.proc is not None:
            self.send(mouse_bytes(self.screen, "wheel_up" if dy > 0 else "wheel_down", 0, x, y))
            return
        if self.screen.buf is self.screen.main:
            self.scroll = max(0, min(len(self.screen.scrollback), self.scroll + (3 if dy > 0 else -3)))
            self.update()

    def inputMethodEvent(self, e):  # noqa: N802
        term_trace.log("ime", f"commit={e.commitString()!r} preedit={e.preeditString()!r}")
        if e.commitString():
            self.send(e.commitString())

    def focusInEvent(self, e):  # noqa: N802
        term_trace.log("focus", "in")
        super().focusInEvent(e)
        if self.screen.focus_events:
            self.send(b"\x1b[I")
        self.update()

    def focusOutEvent(self, e):  # noqa: N802
        term_trace.log("focus", f"out reason={int(e.reason())}")
        super().focusOutEvent(e)
        if self.screen.focus_events:
            self.send(b"\x1b[O")
        self.update()


class TerminalPane(QWidget):
    """The pane: a toolbar (what runs, Stop, Restart, Shell, Copy) over a :class:`TerminalView`."""

    sig_exited = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bw_terminal_pane")
        self.view = TerminalView(self)
        bar = QWidget()
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(6, 2, 6, 2)
        hl.setSpacing(4)
        self.label = QLabel("No program running")
        self.label.setProperty("bw_role", "muted")
        self.stop_btn = QToolButton()
        self.stop_btn.setText("■ Stop")
        self.stop_btn.setToolTip("Stop the program (its whole process group)")
        self.restart_btn = QToolButton()
        self.restart_btn.setText("↻ Restart")
        self.shell_btn = QToolButton()
        self.shell_btn.setText("$ Shell")
        self.shell_btn.setToolTip("Open a shell in the project folder")
        self.copy_btn = QToolButton()
        self.copy_btn.setText("Copy")
        self.copy_btn.setToolTip("Copy the screen text (Ctrl+Shift+C)")
        hl.addWidget(self.label, 1)
        for b in (self.copy_btn, self.shell_btn, self.restart_btn, self.stop_btn):
            hl.addWidget(b)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(bar)
        lay.addWidget(self.view, 1)
        self.stop_btn.clicked.connect(self.view.stop)
        self.restart_btn.clicked.connect(self.restart)
        self.shell_btn.clicked.connect(lambda: self.open_shell())
        self.copy_btn.clicked.connect(lambda: QApplication.clipboard().setText(self.view.text()))
        self.view.sig_exited.connect(self._exited)
        self._last: tuple | None = None
        self.cwd = str(Path.home())

    def run(self, argv: list, cwd: str, env: dict | None = None, what: str = "") -> None:
        self._last = (list(argv), cwd, dict(env) if env else None, what)
        self.cwd = cwd
        banner = f"\x1b[2m$ {' '.join(Path(a).name if i == 0 else a for i, a in enumerate(argv))}   ({cwd})\x1b[0m\n"
        self.view.start(argv, cwd=cwd, env=env, banner=banner)
        self.label.setText(what or " ".join(argv))
        self._buttons(True)

    def restart(self) -> None:
        if self._last is not None:
            argv, cwd, env, what = self._last
            self.run(argv, cwd, env, what)

    def open_shell(self, cwd: str | None = None) -> None:
        sh = os.environ.get("SHELL") or "/bin/bash"
        env = dict(os.environ)
        for k in ("QT_API", "QT_QPA_PLATFORM", "SPYDER_CONFDIR"):
            env.pop(k, None)
        self.run([sh, "-i"], cwd or self.cwd, env, f"Shell · {cwd or self.cwd}")

    def stop(self) -> None:
        self.view.stop()

    def is_running(self) -> bool:
        return self.view.is_running()

    def _exited(self, code: int) -> None:
        self._buttons(False)
        self.label.setText(f"{self.label.text().split('  ·  exited')[0]}  ·  exited ({code})")
        self.sig_exited.emit(code)

    def _buttons(self, running: bool) -> None:
        self.stop_btn.setEnabled(running)


__all__ = ["TerminalView", "TerminalPane"]
