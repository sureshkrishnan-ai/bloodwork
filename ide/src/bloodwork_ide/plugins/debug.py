"""Debug pane + the IDE's debugger for Blood apps: gdb's built-in DAP server (``gdb -i=dap``).

F9 builds the project like Build (Ctrl+F9) but unoptimised with DWARF line tables (``blood build --dev
--symbols``), then starts gdb in DAP mode and launches the app under it with the editor's breakpoints.
Where it stops: the editor opens the file at the line (arrow + highlighted line) with the values of the
function's variables at the ends of its lines, the Debug pane shows the call stack, variables (`self` and
whatever was open at the last stop opened again, changed values marked), watches and a console (gdb
expressions). While a session runs the pane is made taller (half the window), and is put back after. Keys (Delphi's): F9 run / continue, F5 toggle breakpoint, F8 step over, F7 trace into,
Shift+F8 run until return, Ctrl+F2 program reset.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from qtpy.QtCore import QEvent, QObject, QTimer
from qtpy.QtGui import QColor
from qtpy.QtWidgets import QMessageBox, QToolTip, QVBoxLayout
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import Plugins, SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..build_output import renderer_env
from ..debug.panel import DebugPanel
from ..debug.session import DebugSession, norm
from ..spyder_patches import current_theme
from . import icon

#: a line that starts a function: inline values are shown from there down to the paused line
FN_RE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?(?:default\s+)?(?:const\s+)?(?:async\s+)?(?:unsafe\s+)?"
                   r"(?:extern\s+\"[^\"]*\"\s+)?fn\s")
IDENT_RE = re.compile(r"\b(?:self\.[A-Za-z_]\w*|[A-Za-z_]\w*)\b")


def inline_texts(get_line, line: int, values: dict, per_line: int = 4, width: int = 40,
                 reach: int = 400) -> dict[int, str]:
    """{line number: "a = 1, self.n = 3"} for the paused function's lines up to the paused one (``get_line(n)``
    is line n's text, 1-based). A name shows where the line uses it; `self` itself only through its fields."""
    if not values:
        return {}
    start = line
    while start > max(1, line - reach) and not FN_RE.match(get_line(start)):
        start -= 1
    out = {}
    for n in range(start, line + 1):
        code = get_line(n).split("//", 1)[0]
        seen = []
        for m in IDENT_RE.finditer(code):
            name = m.group(0)
            if name != "self" and str(values.get(name, "")).strip() and name not in seen:
                seen.append(name)
        if seen:
            parts = []
            for name in seen[:per_line]:
                v = " ".join(str(values[name]).split())
                parts.append(f"{name} = {v if len(v) <= width else v[:width - 1] + '…'}")
            out[n] = ", ".join(parts) + (" …" if len(seen) > per_line else "")
    return out


REASONS = {"breakpoint": "breakpoint", "step": "step", "exception": "exception", "pause": "paused",
           "entry": "entry", "goto": "goto", "function breakpoint": "breakpoint",
           "data breakpoint": "breakpoint"}


def gdb_path() -> str | None:
    return shutil.which("gdb")


def gdb_version() -> tuple[int, int] | None:
    exe = gdb_path()
    if not exe:
        return None
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=10).stdout
        m = re.search(r"(\d+)\.(\d+)", out.splitlines()[0])
        return (int(m.group(1)), int(m.group(2))) if m else None
    except Exception:  # noqa: BLE001
        return None


def adapter_command(blood: bool = True) -> tuple[list[str], dict]:
    """``gdb -i=dap`` (``blood`` is kept for callers: Blood programs need no pretty-printers)."""
    return [gdb_path() or "gdb", "-q", "-i=dap"], dict(os.environ)


NO_DEBUGGER = ("The Bloodwork debugger needs gdb 14 or newer (it has a built-in DAP server).\n\n"
               "Install it with:\n    sudo apt install gdb\n\n"
               "Until then, Run (F9) runs the app (a TUI or console app in the Terminal pane).")


class DebugMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.panel = DebugPanel(current_theme())
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.panel)
        self.setLayout(lay)

    def get_title(self):
        return "Debug"

    def get_focus_widget(self):
        return self.panel.vars

    def setup(self):
        # the debugger's buttons go in the pane's own toolbar row (no empty row above them),
        # once that toolbar has been rendered
        QTimer.singleShot(0, self._move_bar)

    def _move_bar(self) -> None:
        try:
            from qtpy.QtWidgets import QSizePolicy
            tb = self.get_main_toolbar()
            self.panel.bar.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            tb.addWidget(self.panel.bar)
            self.panel.bar.show()
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: debug toolbar stays in the pane:", exc)

    def update_actions(self):
        pass


def _arrow_on_top() -> None:
    """The editor gutter paints a breakpoint over the current-line arrow: paint the arrow
    again on top, so a pause on a breakpoint line shows both."""
    try:
        from spyder.plugins.debugger.panels.debuggerpanel import DebuggerPanel
    except Exception:  # noqa: BLE001
        return
    if getattr(DebuggerPanel, "_bw_arrow", False):
        return
    orig = DebuggerPanel.paintEvent

    def paintEvent(self, event):  # noqa: N802
        orig(self, event)
        n = getattr(self, "_current_line_arrow", None)
        if n is None or self.stop:
            return
        from qtpy.QtGui import QPainter
        p = QPainter(self)
        try:
            for top, line_number, _block in self.editor.visible_blocks:
                if line_number == n:
                    self._draw_breakpoint_icon(top, p, "arrow")
        finally:
            p.end()
    DebuggerPanel.paintEvent = paintEvent
    DebuggerPanel._bw_arrow = True




def _arrow_on_top() -> None:
    pass


class _HoverFilter(QObject):
    """Tooltips with values while paused: hovering ``self.clicks`` shows ``self.clicks = 3``."""

    WORD = re.compile(r"[A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*")

    def __init__(self, plugin):
        super().__init__()
        self.plugin = plugin

    def eventFilter(self, obj, ev):  # noqa: N802
        if ev.type() != QEvent.ToolTip:
            return False
        s = self.plugin.session
        if s is None or s.state != "paused":
            return False
        ed = obj.parent()
        try:
            cur = ed.cursorForPosition(ev.pos())
        except Exception:  # noqa: BLE001
            return False
        expr = self.expression_at(cur.block().text(), cur.positionInBlock())
        if not expr:
            return False
        gpos = ev.globalPos()
        self.plugin.hover_value(expr, lambda text: QToolTip.showText(gpos, text, ed))
        return True

    @classmethod
    def expression_at(cls, line: str, col: int) -> str:
        """The dotted name under column ``col`` (up to the hovered part: ``self.clicks``)."""
        for m in cls.WORD.finditer(line):
            if m.start() <= col <= m.end():
                text = m.group(0)
                # cut after the hovered part: hovering "self" in "self.clicks" -> "self"
                end = col - m.start()
                dot = text.find(".", end)
                expr = text if dot < 0 else text[:dot]
                if expr in ("fn", "let", "mut", "return", "use", "if", "else", "for", "in", "match", "loop",
                            "while", "impl", "pub", "struct", "enum", "true", "false", "self", "Self", "ref"):
                    return ""
                return expr
        return ""


def watch_expression(ed, pos) -> str:
    """What "Add to Watch" adds: the selection (one line), else the dotted name under the pointer."""
    sel = ed.textCursor().selectedText().strip()
    if sel and "\u2029" not in sel:
        return sel
    cur = ed.cursorForPosition(pos)
    return _HoverFilter.expression_at(cur.block().text(), cur.positionInBlock())


def _watch_in_context_menu(plugin) -> None:
    """The editor's right-click menu gets "Add to Watch: <expression>" (Spyder builds the menu per editor;
    the action is made once per editor and relabelled at each click)."""
    from spyder.plugins.editor.widgets.codeeditor.codeeditor import CodeEditor, CodeEditorMenus
    _watch_in_context_menu.plugin = plugin
    if getattr(CodeEditor, "_bw_watch", False):
        return
    orig = CodeEditor.contextMenuEvent

    def contextMenuEvent(self, event):  # noqa: N802
        try:
            expr = watch_expression(self, event.pos())
            act = getattr(self, "_bw_watch_action", None)
            if act is None:
                from qtpy.QtWidgets import QAction
                menu = self.get_menu(CodeEditorMenus.ContextMenu)
                act = QAction(self)
                act.setIcon(icon("mdi6.eye-plus-outline"))
                act.triggered.connect(lambda _=False, a=act: _watch_in_context_menu.plugin.add_watch(a.data()))
                first = menu.actions()[0] if menu.actions() else None
                menu.insertAction(first, act)
                if first is not None:
                    menu.insertSeparator(first)
                self._bw_watch_action = act
            short = expr if len(expr) <= 40 else expr[:39] + "…"
            act.setText(f"Add to Watch: {short}")
            act.setData(expr)
            act.setVisible(bool(expr) and str(getattr(self, "filename", "")).endswith(".blood"))
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: Add to Watch:", exc)
        orig(self, event)
    CodeEditor.contextMenuEvent = contextMenuEvent
    CodeEditor._bw_watch = True


class DebugPlugin(SpyderDockablePlugin):
    NAME = "bw_debug"
    REQUIRES = []
    OPTIONAL = [Plugins.Editor, Plugins.Debugger, "bw_runner", "bw_designer", "bw_terminal", "bw_shell"]
    WIDGET_CLASS = DebugMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Debug"

    @staticmethod
    def get_description():
        return "Debugs the project (F5) with gdb: breakpoints, call stack, variables, watches, console."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.bug-outline")

    def on_initialize(self):
        self.session: DebugSession | None = None
        self.proj = None
        self.sent_bps: dict[str, list] = {}
        self.verified: dict = {}
        self.marked: list = []
        self.paused_at: tuple[str, int] | None = None
        self._hover = _HoverFilter(self)
        self.last_stop: dict | None = None
        self.inline: dict[str, str] = {}         # the selected frame's values, drawn at the ends of its lines
        self._pane_height: int | None = None     # the Debug pane's height before a session made it taller
        # agents read this session through the `bloodwork` MCP server's debug_* tools (debug/agent_bridge.py); the
        # socket is handed to agents the IDE starts (environment) and named in the project's .bloodwork/debug-socket
        self.bridge = None
        try:
            from ..debug.agent_bridge import DebugBridge
            self.bridge = DebugBridge(self)
            os.environ["BLOODWORK_DEBUG_SOCKET"] = self.bridge.path
        except Exception as exc:  # noqa: BLE001 - the debugger works without it
            print("bloodwork: no debug bridge for agents:", exc)
        p = self.panel
        p.sig_values.connect(self._values_changed)
        p.sig_action.connect(self.action)
        p.sig_open_at.connect(lambda path, line: self.open_at(path, line, mark=False))
        p.sig_frame_selected.connect(self._frame_selected)

    @property
    def panel(self) -> DebugPanel:
        return self.get_widget().panel

    @on_plugin_available(plugin=Plugins.Debugger)
    def on_debugger_available(self):
        try:
            dbg = self.get_plugin(Plugins.Debugger)
            dbg.get_widget().sig_breakpoints_saved.connect(self._breakpoints_changed)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: breakpoints are not followed live:", exc)
        QTimer.singleShot(0, lambda: self.panel.show_breakpoints(self.editor_breakpoints()))

    @on_plugin_available(plugin=Plugins.Editor)
    def on_editor_available(self):
        try:
            _watch_in_context_menu(self)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: no Add to Watch in the editor menu:", exc)
        ed = self.get_plugin(Plugins.Editor)
        try:
            ed.sig_codeeditor_changed.connect(lambda *_: QTimer.singleShot(0, self._remark))
        except Exception:  # noqa: BLE001
            pass

    # ------------------------------------------------------------------ breakpoints
    @staticmethod
    def editor_breakpoints() -> dict:
        """All editor breakpoints: {path: [(line, condition)]} (Spyder keeps them in its config)."""
        try:
            from spyder.config.manager import CONF
            raw = CONF.get("debugger", "breakpoints", {}) or {}
        except Exception:  # noqa: BLE001
            return {}
        out = {}
        for path, bps in raw.items():
            if not bps:
                continue
            items = [(b, None) if isinstance(b, int) else (int(b[0]), b[1] if len(b) > 1 else None) for b in bps]
            out[os.path.normpath(path)] = items
        return out

    def _breakpoints_changed(self) -> None:
        bps = self.editor_breakpoints()
        self.panel.show_breakpoints(bps, self.verified)
        s = self.session
        if s is None or s.state not in ("running", "paused"):
            return
        for path in set(bps) | set(self.sent_bps):
            new = bps.get(path, [])
            if new != self.sent_bps.get(path, []):
                s.set_breakpoints(path, new)
        self.sent_bps = {k: list(v) for k, v in bps.items()}

    def _bps_verified(self, path: str, result: list) -> None:
        sent = self.sent_bps.get(path) or self.editor_breakpoints().get(path, [])
        for (line, _c), r in zip(sent, result):
            self.verified[(path, int(line))] = "" if r.get("verified", True) else (r.get("message") or "not verified")
        self.panel.show_breakpoints(self.editor_breakpoints(), self.verified)

    # ------------------------------------------------------------------ state
    @property
    def active(self) -> bool:
        return self.session is not None and self.session.active

    @property
    def paused(self) -> bool:
        return self.session is not None and self.session.state == "paused"

    def runner(self):
        return self.get_plugin("bw_runner", error=False)

    def action(self, key: str) -> None:
        {"continue": self.start_or_continue, "pause": self.pause, "step_over": self.step_over,
         "step_into": self.step_into, "step_out": self.step_out, "restart": self.restart,
         "stop": self.stop}.get(key, lambda: None)()

    def start_or_continue(self) -> bool:
        if self.paused:
            self._resuming()
            self.session.continue_()
            return True
        if self.active:
            return False
        return self.start()

    def step_over(self):
        if self.paused:
            self._resuming(step=True)
            self.session.step_over()

    def step_into(self):
        if self.paused:
            self._resuming(step=True)
            self.session.step_into()

    def step_out(self):
        if self.paused:
            self._resuming(step=True)
            self.session.step_out()

    def pause(self):
        if self.session is not None:
            self.session.pause()

    def stop(self) -> None:
        self.end_session()

    def restart(self) -> None:
        self.end_session()
        QTimer.singleShot(500, self.start)

    # ------------------------------------------------------------------ start
    def debug_build_args(self, proj) -> list[str]:
        # unoptimised, with DWARF line tables: breakpoints and stepping by .blood line (no local variables yet)
        (proj.root / ".bloodwork" / "bin").mkdir(parents=True, exist_ok=True)
        return ["build", "--dev", "--symbols", "-o", str(proj.root / ".bloodwork" / "bin" / proj.package)]

    def start(self) -> bool:
        shell = self.get_plugin("bw_shell", error=False)
        proj = getattr(shell, "project", None) if shell is not None else None
        if proj is None:
            QMessageBox.information(self.main, "Debug", "Open a project first.")
            return False
        v = gdb_version()
        if v is None or v < (14, 0):
            QMessageBox.information(self.main, "Debug", NO_DEBUGGER)
            return False
        runner = self.runner()
        if runner is None:
            return False
        self.proj = proj
        runner.set_project(proj)
        self.panel.set_state("connecting", f"Building {proj.package} with debug info…")
        self.switch_to_plugin(force_focus=False)
        self.grow_pane()
        return runner.build_with(self.debug_build_args(proj), "debug build",
                                 after=lambda code: code == 0 and self._launch(proj))

    def launch_spec(self, proj) -> dict:
        runner = self.runner()
        exe = runner.executable(proj) if runner is not None else Path(proj.workspace()) / "target/debug" / proj.package
        env = renderer_env(proj.renderer, dict(os.environ))
        env["BLOODWORK_PROJECT_DIR"] = str(proj.root)
        # The whole environment: gdb's DAP launch clears the inferior's and sets only what it is given, and a
        # windowed app needs XAUTHORITY, DBUS_SESSION_BUS_ADDRESS, XDG_SESSION_TYPE, ... to open its window.
        env.update(getattr(proj, "run_env", {}) or {})
        cwd = getattr(proj, "run_dir", None) or proj.root
        # gdb 16+ starts the program at configurationDone (after the breakpoints): no stop at main to set them
        return {"program": str(exe), "args": proj.run_args, "cwd": str(cwd), "env": dict(env),
                "stop_at_main": (gdb_version() or (0, 0)) < (16, 0)}

    @staticmethod
    def dispose(s: DebugSession) -> None:
        """Ends gdb for a finished session (off the GUI thread: closing waits for the process)."""
        import threading
        try:
            s.end(terminate=True)
        except Exception:  # noqa: BLE001
            pass
        threading.Thread(target=s.close, name="bloodwork-gdb-close", daemon=True).start()

    def _launch(self, proj) -> None:
        if self.session is not None:
            self.dispose(self.session)
        argv, env = adapter_command()
        spec = self.launch_spec(proj)
        ext = (".blood",)
        self.sent_bps = {k: list(v) for k, v in self.editor_breakpoints().items()
                         if k.endswith(ext) and not k.endswith(".gen.blood")}
        s = DebugSession(breakpoints=self.sent_bps, adapter=argv, launch=spec, adapter_env=env,
                         parent=self.get_widget())
        s.sig_state.connect(self._state_changed)
        s.sig_stopped.connect(self._stopped)
        s.sig_output.connect(lambda text, cat: self.panel.write(text, "err" if cat == "stderr" else "out"))
        s.sig_error.connect(lambda m: (self.panel.write(m + "\n", "err"), self.panel.set_state("ended", m)))
        s.sig_breakpoints.connect(self._bps_verified)
        self.session = s
        self.panel.session = s
        if proj.kind in ("tui", "console"):
            self.panel.write("Note: a terminal app's screen is not interactive under the debugger "
                             "(gdb owns its terminal); its output appears here.\n", "err")
        s.start()

    def end_session(self) -> None:
        if self.session is not None:
            s, self.session = self.session, None
            try:
                s.sig_state.disconnect()
            except (TypeError, RuntimeError):
                pass
            s.end(terminate=True)
            QTimer.singleShot(1500, s.close)
        self.clear_marks()
        self.paused_at = None
        self.panel.set_state("ended", "Debugging ended. F5 starts again.")
        self.restore_pane()

    # ------------------------------------------------------------------ session events
    def _state_changed(self, state: str) -> None:
        name = self.proj.package if self.proj is not None else "the app"
        if state == "connecting":
            self.panel.set_state(state, f"Starting gdb for {name}…")
        elif state == "running":
            nb = sum(len(v) for v in self.sent_bps.values())
            self.panel.set_state(state, f"Running {name} — {nb} breakpoint(s)")
            self.clear_marks()
            self.paused_at = None
        elif state == "ended":
            self.panel.set_state("ended", "Debugging ended. F5 starts again.")
            self.clear_marks()
            self.paused_at = None
            self.restore_pane()
            if self.session is not None:     # the app ended by itself: gdb stays up until it is told to go
                self.dispose(self.session)
            if self.bridge is not None:
                self.bridge.stopped()

    def _resuming(self, step: bool = False) -> None:
        self.clear_marks()

    def _stopped(self, info: dict) -> None:
        self.last_stop = info
        frames = info.get("frames") or []
        top = next((f for f in frames if (f.get("source") or {}).get("path")
                    and Path(f["source"]["path"]).exists()), frames[0] if frames else None)
        reason = REASONS.get(info.get("reason", ""), info.get("reason", "") or "paused")
        where = ""
        if top is not None:
            path = (top.get("source") or {}).get("path", "")
            where = f"{os.path.basename(path)}:{top.get('line')}" if path else top.get("name", "")
        text = f"Paused at {where} ({reason})" if where else f"Paused ({reason})"
        self.panel.set_state("paused", text)
        self.panel.show_stopped(info)
        if top is not None and (top.get("source") or {}).get("path"):
            self.open_at(top["source"]["path"], int(top.get("line") or 1), mark=True)
        try:
            self.main.statusBar().showMessage(text)
        except Exception:  # noqa: BLE001
            pass
        self.switch_to_plugin(force_focus=False)
        QTimer.singleShot(0, self.grow_pane)        # once the Debug tab is in front (Output was, for the build)
        self.bring_ide_to_front()
        if self.bridge is not None:
            self.bridge.stopped()                   # an agent's step or continue gets its answer

    def _frame_selected(self, frame: dict) -> None:
        src = (frame.get("source") or {}).get("path")
        if src:
            self.paused_at = (src, int(frame.get("line") or 1))

    # ------------------------------------------------------------------ editor
    def open_at(self, path: str, line: int, mark: bool = True) -> None:
        designer = self.get_plugin("bw_designer", error=False)
        try:
            if designer is not None:
                designer.show_editor()
                designer.bridge.open_at(path, line)
            else:
                self.get_plugin(Plugins.Editor).load(path, line)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not open", path, exc)
        if mark or self.paused:
            self.paused_at = (path, line)
            QTimer.singleShot(0, self._remark)

    def _remark(self) -> None:
        if not self.paused or self.paused_at is None:
            return
        path, line = self.paused_at
        ed_plugin = self.get_plugin(Plugins.Editor, error=False)
        ed = ed_plugin.get_current_editor() if ed_plugin is not None else None
        if ed is None or not getattr(ed, "filename", None) or norm(ed.filename) != norm(path):
            return
        self.clear_marks(keep=ed)
        try:
            bm = getattr(ed, "breakpoints_manager", None)
            if bm is not None:
                bm.debugger_panel.start_clean()
                bm.debugger_panel.set_current_line_arrow(line)
                bm.debugger_panel.update()
            from spyder.plugins.editor.api.decoration import TextDecoration
            block = ed.document().findBlockByNumber(max(0, line - 1))
            deco = TextDecoration(block, full_width=True)
            col = QColor("#5a4a1e") if current_theme() == "dark" else QColor("#fff2b8")
            deco.format.setBackground(col)
            ed.set_extra_selections("bw_debug_line", [deco])
            if ed.viewport() is not None and not getattr(ed, "_bw_hover", False):
                ed.viewport().installEventFilter(self._hover)
                ed._bw_hover = True
            if not getattr(ed, "_bw_inline", False):
                ed.painted.connect(lambda _ev, e=ed: self._paint_inline(e))
                ed._bw_inline = True
            ed.viewport().update()
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not mark the current line:", exc)
        if ed not in self.marked:
            self.marked.append(ed)

    def clear_marks(self, keep=None) -> None:
        for ed in list(self.marked):
            if ed is keep:
                continue
            try:
                ed.clear_extra_selections("bw_debug_line")
                bm = getattr(ed, "breakpoints_manager", None)
                if bm is not None:
                    bm.debugger_panel.set_current_line_arrow(None)
                    bm.debugger_panel.stop_clean()
            except RuntimeError:
                pass
            self.marked.remove(ed)
            try:
                ed.viewport().update()          # the inline values go
            except RuntimeError:
                pass

    def add_watch(self, expr: str) -> None:
        """Editor › Add to Watch: the Watch list gets it (evaluated now when paused, else at the next stop)."""
        if not expr:
            return
        p = self.panel
        if expr not in p.watches:
            p.add_watch(expr)
        p.tabs.setCurrentIndex(0)
        self.switch_to_plugin(force_focus=False)

    # ------------------------------------------------------------------ inline values
    def _values_changed(self, values: dict) -> None:
        self.inline = values
        ed_plugin = self.get_plugin(Plugins.Editor, error=False)
        ed = ed_plugin.get_current_editor() if ed_plugin is not None else None
        if ed is not None:
            ed.viewport().update()

    def _paint_inline(self, ed) -> None:
        if not self.paused or self.paused_at is None or not self.inline:
            return
        path, line = self.paused_at
        if not getattr(ed, "filename", None) or norm(ed.filename) != norm(path):
            return
        try:
            from qtpy.QtGui import QFont, QPainter, QTextCursor
            from ..theme import ZED
            doc = ed.document()
            texts = inline_texts(lambda n: doc.findBlockByNumber(n - 1).text(), line, self.inline)
            if not texts:
                return
            p = QPainter(ed.viewport())
            f = QFont(ed.font())
            f.setItalic(True)
            p.setFont(f)
            p.setPen(QColor(ZED.get(current_theme(), ZED["dark"])["text_muted"]))
            fm = p.fontMetrics()
            for _top, n, block in ed.visible_blocks:
                text = texts.get(n)
                if not text:
                    continue
                c = QTextCursor(block)
                c.movePosition(QTextCursor.EndOfBlock)
                r = ed.cursorRect(c)
                p.drawText(r.right() + fm.horizontalAdvance("   "), r.top() + (r.height() - fm.height()) // 2
                           + fm.ascent(), text)
            p.end()
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: inline values:", exc)

    # ------------------------------------------------------------------ the pane's size
    def _dock(self):
        dock = getattr(self.get_widget(), "dockwidget", None)
        return None if dock is None or dock.isFloating() or not dock.isVisible() else dock

    def grow_pane(self) -> None:
        """A session makes the Debug pane half the window tall (under the editor it is a few lines high);
        restore_pane puts the user's height back."""
        from qtpy.QtCore import Qt
        dock = self._dock()             # Bloodwork's layout stacks it under the editor in the left dock column
        if dock is None:
            return
        want = int(self.main.height() * 0.5)
        if dock.height() < want:
            if self._pane_height is None:
                self._pane_height = dock.height()
            self.main.resizeDocks([dock], [want], Qt.Vertical)

    def restore_pane(self) -> None:
        from qtpy.QtCore import Qt
        h, self._pane_height = self._pane_height, None
        dock = self._dock()
        if h is not None and dock is not None:
            self.main.resizeDocks([dock], [h], Qt.Vertical)

    def hover_value(self, expr: str, show) -> None:
        s = self.session
        frame = self.panel.frame
        if s is None or frame is None:
            return

        def done(body, err):
            if not err and body.get("result") is not None:
                val = body.get("result", "")
                show(f"{expr} = {val[:500]}" + (f"   ({body['type']})" if body.get("type") else ""))
        s.evaluate(expr, frame["id"], "hover", done)

    # ------------------------------------------------------------------ windows
    def bring_ide_to_front(self) -> None:
        main = self.main
        try:
            if main.isMinimized():
                main.showNormal()
            main.raise_()
            main.activateWindow()
        except Exception:  # noqa: BLE001
            pass


    def on_close(self, cancelable=False):
        self.end_session()
        if self.bridge is not None:
            self.bridge.close()
        return True

    # ------------------------------------------------------------------ the agent bridge's backend
    def breakpoints(self) -> dict:
        return self.editor_breakpoints()

    def add_breakpoint(self, path: str, line: int, condition: str | None = None) -> None:
        """A breakpoint an agent asked for: set in the editor's gutter like F8 (so the user sees it), which sends
        it to a running session."""
        if any(ln == line for ln, _c in self.editor_breakpoints().get(os.path.normpath(path), [])):
            return
        ed_plugin = self.get_plugin(Plugins.Editor, error=False)
        if ed_plugin is None:
            return
        ed_plugin.load(path)
        ed = ed_plugin.get_current_editor()
        bm = getattr(ed, "breakpoints_manager", None)
        if bm is not None:
            bm.toogle_breakpoint(line_number=line, condition=condition)


__all__ = ["DebugPlugin", "adapter_command", "gdb_version"]
