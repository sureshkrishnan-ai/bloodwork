"""The Debug pane: toolbar, threads & call stack, variables, watch, breakpoints, debug console.

The pane is a view: :class:`bloodwork_ide.plugins.debug.DebugPlugin` owns the session and calls
:meth:`DebugPanel.show_stopped` / :meth:`set_state`; the pane asks for data through
``panel.session`` (a :class:`~bloodwork_ide.debug.session.DebugSession`) lazily (a variable's
children are fetched when it is expanded).
"""

from __future__ import annotations

import os

from qtpy.QtCore import Qt, Signal
from qtpy.QtGui import QColor, QFont, QKeySequence, QTextCharFormat, QTextCursor
from qtpy.QtWidgets import (QSizePolicy, QAbstractItemView, QCheckBox, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
                            QPlainTextEdit, QSplitter, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem,
                            QVBoxLayout, QWidget)

from ..theme import ZED, mono_font

ROLE_REF = Qt.UserRole + 1      # variablesReference of a tree item
ROLE_KIND = Qt.UserRole + 2     # "thread", "frame", "scope", "var", "watch", "placeholder"
ROLE_DATA = Qt.UserRole + 3

#: variables opened without a click (a path is scope > variable > field names): the scopes, and `self`, which is
#: where a form handler's state is
AUTO_OPEN = {("Locals",), ("Arguments",), ("Locals", "self"), ("Arguments", "self")}
#: a value that changed since the last stop in the same function
CHANGED = {"dark": "#e5b567", "light": "#a35a00"}

#: toolbar: key, icon, tooltip (the IDE's actions carry the same keys)
BUTTONS = (
    ("continue", "mdi6.play", "Run / Continue (F9)"),
    ("pause", "mdi6.pause", "Pause"),
    ("step_over", "mdi6.debug-step-over", "Step over (F8)"),
    ("step_into", "mdi6.debug-step-into", "Trace into (F7)"),
    ("step_out", "mdi6.debug-step-out", "Run until return (Shift+F8)"),
    ("restart", "mdi6.restart", "Restart (Ctrl+Shift+F5)"),
    ("stop", "mdi6.stop", "Program reset (Ctrl+F2)"),
)


def _icon(name: str):
    from ..plugins import icon
    return icon(name)


class ConsoleInput(QLineEdit):
    """One-line input with history (Up / Down)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.history: list[str] = []
        self.pos = 0

    def keyPressEvent(self, e):  # noqa: N802
        if e.key() in (Qt.Key_Up, Qt.Key_Down) and self.history:
            self.pos = max(0, self.pos - 1) if e.key() == Qt.Key_Up else min(len(self.history), self.pos + 1)
            self.setText(self.history[self.pos] if self.pos < len(self.history) else "")
            return
        super().keyPressEvent(e)

    def remember(self, text: str) -> None:
        if text and (not self.history or self.history[-1] != text):
            self.history.append(text)
        self.pos = len(self.history)


class DebugPanel(QWidget):
    sig_action = Signal(str)                 # a toolbar button: continue, step_over, …
    sig_open_at = Signal(str, int)           # open file:line in the editor
    sig_frame_selected = Signal(dict)        # the user picked a stack frame
    sig_exception_filters = Signal(list)     # raised / uncaught toggles changed
    sig_values = Signal(dict)                # the selected frame's values {name or self.field: value}, as they load

    def __init__(self, theme: str = "dark", parent=None):
        super().__init__(parent)
        self.setObjectName("bw_debug_panel")
        self.session = None
        self.frame: dict | None = None       # selected stack frame
        self.watches: list[str] = []
        # the variables tree keeps what the user opened (and closed) from stop to stop, and shows what changed
        self.open_paths: set[tuple] = set(AUTO_OPEN)
        self.closed_paths: set[tuple] = set()
        self.deref_paths: set[tuple] = set()     # a pointer's one child: open with it, not part of a name
        self.values: dict[tuple, str] = {}       # (function, path) -> value at this stop
        self.prev_values: dict[tuple, str] = {}  # ... at the previous stop
        self.frame_values: dict[str, str] = {}   # sig_values
        self.changed_color = QColor(CHANGED.get(theme, CHANGED["dark"]))
        z = ZED.get(theme, ZED["dark"])
        self.z = z
        mono = QFont(mono_font())
        mono.setPointSize(10)
        self.mono = mono

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        # -- toolbar ---------------------------------------------------------------------------
        self.bar = QWidget()
        self.bar.setObjectName("bw_debug_bar")
        bar = QHBoxLayout(self.bar)
        bar.setContentsMargins(2, 0, 2, 0)
        bar.setSpacing(2)
        self.buttons: dict[str, QToolButton] = {}
        for key, ic, tip in BUTTONS:
            b = QToolButton()
            b.setObjectName(f"bw_debug_{key}")
            b.setIcon(_icon(ic))
            b.setToolTip(tip)
            b.setAutoRaise(True)
            b.clicked.connect(lambda _=False, k=key: self.sig_action.emit(k))
            bar.addWidget(b)
            self.buttons[key] = b
        bar.addSpacing(10)
        self.status = QLabel("Not debugging. F5 sets a breakpoint in the editor; F9 runs with the debugger.")
        self.status.setObjectName("bw_debug_status")
        self.status.setProperty("bw_role", "muted")
        # a long status must not set the window's minimum width (the window must fit 1366 px)
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status.setMinimumWidth(60)
        bar.addWidget(self.status, 1)
        # panics always stop (a function breakpoint); no exception filters
        self.chk_uncaught = QCheckBox("uncaught")
        self.chk_raised = QCheckBox("raised")
        for c in (self.chk_uncaught, self.chk_raised):
            c.toggled.connect(self._filters_changed)
            c.hide()
        lay.addWidget(self.bar)        # the pane's own toolbar takes it over when there is one

        # -- left: threads & call stack ----------------------------------------------------------
        self.stack = QTreeWidget()
        self.stack.setObjectName("bw_debug_stack")
        self.stack.setHeaderLabels(["Call stack", "Location"])
        self.stack.setRootIsDecorated(True)
        self.stack.itemClicked.connect(self._stack_clicked)
        self.stack.itemActivated.connect(self._stack_clicked)
        self.stack.header().setSectionResizeMode(0, QHeaderView.Stretch)

        # -- middle: variables ---------------------------------------------------------------------
        self.vars = QTreeWidget()
        self.vars.setObjectName("bw_debug_variables")
        self.vars.setHeaderLabels(["Variables", "Value", "Type"])
        self.vars.itemExpanded.connect(self._expand)
        self.vars.itemExpanded.connect(lambda it: self._remember(it, True))
        self.vars.itemCollapsed.connect(lambda it: self._remember(it, False))
        self.vars.itemDoubleClicked.connect(self._edit_value)
        self.vars.itemChanged.connect(self._value_edited)
        self.vars.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.vars.setUniformRowHeights(True)
        self.vars.setContextMenuPolicy(Qt.ActionsContextMenu)
        from qtpy.QtWidgets import QAction
        watch_var = QAction("Add to Watch", self.vars)
        watch_var.triggered.connect(self._watch_current_var)
        self.vars.addAction(watch_var)
        self.vars.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.vars.setColumnWidth(0, 170)

        # -- right: watch + breakpoints ---------------------------------------------------------------
        self.tabs = QTabWidget()
        self.tabs.setObjectName("bw_debug_tabs")
        watch_box = QWidget()
        wl = QVBoxLayout(watch_box)
        wl.setContentsMargins(0, 0, 0, 0)
        wl.setSpacing(0)
        self.watch = QTreeWidget()
        self.watch.setObjectName("bw_debug_watch")
        self.watch.setHeaderLabels(["Watch", "Value"])
        self.watch.itemExpanded.connect(self._expand)
        self.watch.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.watch.setColumnWidth(0, 140)
        self.watch.setContextMenuPolicy(Qt.ActionsContextMenu)
        from qtpy.QtWidgets import QAction
        rm = QAction("Remove watch", self.watch)
        rm.setShortcut(QKeySequence.Delete)
        rm.setShortcutContext(Qt.WidgetShortcut)
        rm.triggered.connect(self._remove_watch)
        self.watch.addAction(rm)
        self.watch_input = QLineEdit()
        self.watch_input.setObjectName("bw_debug_watch_input")
        self.watch_input.setPlaceholderText("Add watch expression…")
        self.watch_input.returnPressed.connect(self._add_watch_from_input)
        wl.addWidget(self.watch, 1)
        wl.addWidget(self.watch_input)
        self.tabs.addTab(watch_box, "Watch")
        self.bps = QTreeWidget()
        self.bps.setObjectName("bw_debug_breakpoints")
        self.bps.setHeaderLabels(["Breakpoint", "Condition"])
        self.bps.setRootIsDecorated(False)
        self.bps.itemActivated.connect(self._bp_activated)
        self.bps.itemClicked.connect(self._bp_activated)
        self.bps.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tabs.addTab(self.bps, "Breakpoints")

        # -- bottom: debug console -------------------------------------------------------------
        console = QWidget()
        cl = QVBoxLayout(console)
        cl.setContentsMargins(0, 0, 0, 0)
        cl.setSpacing(0)
        self.console = QPlainTextEdit()
        self.console.setObjectName("bw_debug_console")
        self.console.setReadOnly(True)
        self.console.setMaximumBlockCount(5000)
        self.console.setFont(mono)
        self.console_input = ConsoleInput()
        self.console_input.setObjectName("bw_debug_console_input")
        self.console_input.setFont(mono)
        self.console_input.setPlaceholderText("Debug console: evaluate in the selected frame (Enter)")
        self.console_input.returnPressed.connect(self._console_enter)
        cl.addWidget(self.console, 1)
        cl.addWidget(self.console_input)
        self.fmt_in = QTextCharFormat()
        self.fmt_in.setForeground(QColor(z["accent"]))
        self.fmt_out = QTextCharFormat()
        self.fmt_out.setForeground(QColor(z["text"]))
        self.fmt_err = QTextCharFormat()
        self.fmt_err.setForeground(QColor("#d07277"))
        self.fmt_info = QTextCharFormat()
        self.fmt_info.setForeground(QColor(z["text_muted"]))

        top = QSplitter(Qt.Horizontal)
        self.split = top
        top.setObjectName("bw_debug_split")
        top.addWidget(self.stack)
        top.addWidget(self.vars)
        top.addWidget(self.tabs)
        top.setStretchFactor(0, 3)
        top.setStretchFactor(1, 5)
        top.setStretchFactor(2, 3)
        top.setSizes([300, 500, 300])
        outer = QSplitter(Qt.Vertical)
        outer.addWidget(top)
        outer.addWidget(console)
        outer.setStretchFactor(0, 3)
        outer.setStretchFactor(1, 1)
        outer.setSizes([300, 110])
        lay.addWidget(outer, 1)
        for w in (self.stack, self.vars, self.watch, self.bps):
            w.setFont(mono)
        self.set_state("idle")

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        # in a tall pane (docked at the side) the call stack, variables and watch go one above the other
        want = Qt.Vertical if self.height() > self.width() * 0.9 else Qt.Horizontal
        if self.split.orientation() != want:
            self.split.setOrientation(want)

    # ------------------------------------------------------------------ state
    def set_state(self, state: str, text: str | None = None) -> None:
        paused = state == "paused"
        live = state in ("connecting", "running", "paused")
        self.buttons["continue"].setEnabled(paused or not live)
        self.buttons["continue"].setToolTip("Continue (F5)" if live else "Start debugging (F5)")
        self.buttons["pause"].setEnabled(state == "running")
        for k in ("step_over", "step_into", "step_out"):
            self.buttons[k].setEnabled(paused)
        self.buttons["stop"].setEnabled(live)
        self.buttons["restart"].setEnabled(live)
        self.console_input.setEnabled(paused)
        if text is not None:
            self.status.setText(text)
            self.status.setToolTip(text)
        if not paused:
            self.frame = None
            if state != "running":
                self.stack.clear()
            self.vars.clear()
            self._mark_watches_stale()
            if self.frame_values:
                self.frame_values = {}
                self.sig_values.emit({})

    def set_exception_filters(self, filters) -> None:
        for c in (self.chk_uncaught, self.chk_raised):
            c.blockSignals(True)
        self.chk_uncaught.setChecked("uncaught" in filters)
        self.chk_raised.setChecked("raised" in filters)
        for c in (self.chk_uncaught, self.chk_raised):
            c.blockSignals(False)

    def _filters_changed(self, *_):
        out = []
        if self.chk_raised.isChecked():
            out.append("raised")
        if self.chk_uncaught.isChecked():
            out.append("uncaught")
        self.sig_exception_filters.emit(out)

    # ------------------------------------------------------------------ console
    def write(self, text: str, kind: str = "out") -> None:
        fmt = {"in": self.fmt_in, "err": self.fmt_err, "info": self.fmt_info}.get(kind, self.fmt_out)
        cur = self.console.textCursor()
        cur.movePosition(QTextCursor.End)
        cur.insertText(text, fmt)
        self.console.setTextCursor(cur)
        self.console.ensureCursorVisible()

    def _console_enter(self) -> None:
        text = self.console_input.text().strip()
        self.console_input.clear()
        if not text:
            return
        self.console_input.remember(text)
        self.evaluate_in_console(text)

    def evaluate_in_console(self, text: str) -> None:
        self.write(f">>> {text}\n", "in")
        if self.session is None or self.session.state != "paused":
            self.write("(the app is not paused)\n", "err")
            return
        fid = self.frame["id"] if self.frame else None

        def done(body, err):
            if err:
                self.write(err.rstrip() + "\n", "err")
            elif body.get("result", "") != "" or not body.get("variablesReference"):
                self.write(body.get("result", "") + "\n", "out")
        self.session.evaluate(text, fid, "repl", done)

    # ------------------------------------------------------------------ stop / stack
    def show_stopped(self, info: dict) -> None:
        """The app paused: fill threads + frames and select the top frame."""
        self.stack.clear()
        tid = info.get("thread_id")
        threads = info.get("threads") or [{"id": tid, "name": f"Thread {tid}"}]
        first = None
        for t in threads:
            ti = QTreeWidgetItem([f"▸ {t.get('name', t['id'])}", "paused" if t["id"] == tid else ""])
            ti.setData(0, ROLE_KIND, "thread")
            ti.setData(0, ROLE_DATA, t["id"])
            self.stack.addTopLevelItem(ti)
            if t["id"] == tid:
                for f in info.get("frames", []):
                    src = (f.get("source") or {}).get("path", "")
                    loc = f"{os.path.basename(src)}:{f.get('line')}" if src else (f.get("source") or {}).get("name", "")
                    fi = QTreeWidgetItem([f.get("name", "?"), loc])
                    fi.setData(0, ROLE_KIND, "frame")
                    fi.setData(0, ROLE_DATA, f)
                    fi.setToolTip(1, src)
                    if not src or (f.get("presentationHint") == "subtle"):
                        fi.setForeground(0, QColor(self.z["text_muted"]))
                    ti.addChild(fi)
                    if first is None and src and os.path.exists(src):
                        first = fi              # a panic stops in std: show the user's own frame
                ti.setExpanded(True)
            else:
                ph = QTreeWidgetItem(["(click to load)", ""])
                ph.setData(0, ROLE_KIND, "placeholder")
                ti.addChild(ph)
        if first is None and self.stack.topLevelItemCount():
            for i in range(self.stack.topLevelItemCount()):
                ti = self.stack.topLevelItem(i)
                if ti.childCount() and ti.child(0).data(0, ROLE_KIND) == "frame":
                    first = ti.child(0)
                    break
        self.prev_values, self.values = self.values, {}     # a new stop: compare with the last one
        if first is not None:
            self.stack.setCurrentItem(first)
            self.select_frame(first.data(0, ROLE_DATA), open_editor=False)

    def _stack_clicked(self, item, _col=0) -> None:
        kind = item.data(0, ROLE_KIND)
        if kind == "frame":
            self.select_frame(item.data(0, ROLE_DATA), open_editor=True)
        elif kind == "thread" and self.session is not None:
            tid = item.data(0, ROLE_DATA)
            if item.childCount() == 1 and item.child(0).data(0, ROLE_KIND) == "placeholder":
                def got(body, err, ti=item):
                    ti.takeChildren()
                    for f in body.get("stackFrames", []):
                        src = (f.get("source") or {}).get("path", "")
                        fi = QTreeWidgetItem([f.get("name", "?"), f"{os.path.basename(src)}:{f.get('line')}"])
                        fi.setData(0, ROLE_KIND, "frame")
                        fi.setData(0, ROLE_DATA, f)
                        ti.addChild(fi)
                    ti.setExpanded(True)
                self.session.stack_trace(tid, got)

    def select_frame(self, frame: dict, open_editor: bool = True) -> None:
        self.frame = frame
        self.sig_frame_selected.emit(frame)
        src = (frame.get("source") or {}).get("path")
        if open_editor and src:
            self.sig_open_at.emit(src, int(frame.get("line") or 1))
        self.load_scopes()
        self.refresh_watches()

    # ------------------------------------------------------------------ variables
    def load_scopes(self) -> None:
        self.vars.clear()
        self.frame_values = {}
        if self.session is None or self.frame is None:
            return
        fid = self.frame["id"]

        def got(body, err):
            if self.frame is None or self.frame["id"] != fid:
                return
            scopes = body.get("scopes", [])
            # Locals first, then the arguments; both open (gdb sends Arguments, Locals, Registers).
            order = {"Locals": 0, "Arguments": 1}
            scopes = sorted(scopes, key=lambda sc: order.get(sc.get("name", ""), 2))
            for i, sc in enumerate(scopes):
                item = QTreeWidgetItem([sc.get("name", "?"), "", ""])
                item.setData(0, ROLE_KIND, "scope")
                item.setData(0, ROLE_REF, sc.get("variablesReference", 0))
                f = item.font(0)
                f.setBold(True)
                item.setFont(0, f)
                self.vars.addTopLevelItem(item)
                self._add_placeholder(item)
                path = (sc.get("name", "?"),)
                if path in self.open_paths or (i == 0 and path not in self.closed_paths):
                    item.setExpanded(True)       # Locals and Arguments open; Registers on request
        self.session.scopes(fid, got)

    @staticmethod
    def _add_placeholder(item) -> None:
        ph = QTreeWidgetItem(["…", "", ""])
        ph.setData(0, ROLE_KIND, "placeholder")
        item.addChild(ph)

    def _expand(self, item) -> None:
        ref = item.data(0, ROLE_REF) or 0
        if not ref or self.session is None:
            return
        if not (item.childCount() == 1 and item.child(0).data(0, ROLE_KIND) == "placeholder"):
            return
        tree = item.treeWidget()

        def got(body, err, it=item):
            try:
                it.takeChildren()
            except RuntimeError:
                return
            tree.blockSignals(True)
            kids = [self._add_var(it, v) for v in body.get("variables", [])]
            reopen = [c for c in kids if tree is self.vars and c.childCount() and self._path(c) in self.open_paths]
            if (tree is self.vars and len(kids) == 1 and kids[0].childCount() and it.data(0, ROLE_KIND) == "var"
                    and it.text(1).startswith("0x")):
                # a pointer (`&mut self`): gdb puts what it points to one level down; open that level with it
                # and leave it out of the names (`self.ui`, not `self.value.ui`)
                self.deref_paths.add(self._path(kids[0]))
                if kids[0] not in reopen:
                    reopen.append(kids[0])
            tree.blockSignals(False)
            if err:
                it.addChild(QTreeWidgetItem(["(error)", err, ""]))
            if tree is self.vars:
                self._publish(it)
            for c in reopen:
                c.setExpanded(True)          # what was open at the last stop opens again (fetches its fields)
        self.session.variables(ref, got)

    @staticmethod
    def _path(item) -> tuple:
        names = []
        while item is not None:
            names.append(item.text(0))
            item = item.parent()
        return tuple(reversed(names))

    def _remember(self, item, opened: bool) -> None:
        path = self._path(item)
        (self.open_paths.add if opened else self.open_paths.discard)(path)
        (self.closed_paths.discard if opened else self.closed_paths.add)(path)

    def _publish(self, parent) -> None:
        """The frame's variables (scope > name) and their fields (scope > name > field, as `name.field`) for
        the editor's inline values."""
        path = self._path(parent)
        names = [n for i, n in enumerate(path[1:], 2) if path[:i] not in self.deref_paths]
        if len(names) > 1:
            return
        for k in range(parent.childCount()):
            c = parent.child(k)
            if c.data(0, ROLE_KIND) != "var":
                continue
            name = ".".join(names + [c.text(0)])
            if not names and name in self.frame_values:
                continue                     # Locals before Arguments: a shadowing local wins
            self.frame_values[name] = c.text(1)
        self.sig_values.emit(dict(self.frame_values))

    def _add_var(self, parent, v: dict):
        name = v.get("name", "")
        child = QTreeWidgetItem([name, v.get("value", ""), v.get("type", "")])
        if parent is not None and parent.treeWidget() is self.vars:
            key = ((self.frame or {}).get("name", ""), self._path(parent) + (name,))
            self.values[key] = v.get("value", "")
            old = self.prev_values.get(key)
            if old is not None and old != v.get("value", ""):
                child.setForeground(1, self.changed_color)
                f = child.font(1)
                f.setBold(True)
                child.setFont(1, f)
                child.setToolTip(0, f"changed: was {old[:200]}")
        child.setData(0, ROLE_KIND, "var")
        child.setData(0, ROLE_REF, v.get("variablesReference", 0))
        child.setData(0, ROLE_DATA, {"name": name, "parent_ref": parent.data(0, ROLE_REF) if parent else 0,
                                     "evaluateName": v.get("evaluateName", "")})
        child.setToolTip(1, v.get("value", "")[:2000])
        if (v.get("presentationHint") or {}).get("kind") in ("method", "class") or name.startswith("special variables") \
                or name.startswith("function variables") or name.startswith("class variables") \
                or name.startswith("protected variables"):
            child.setForeground(0, QColor(self.z["text_muted"]))
        if parent is None:
            self.vars.addTopLevelItem(child)
        else:
            parent.addChild(child)
        if v.get("variablesReference"):
            self._add_placeholder(child)
        return child

    def _edit_value(self, item, column) -> None:
        if column != 1 or item.data(0, ROLE_KIND) != "var" or self.session is None:
            return
        if self.session.state != "paused" or not self.session.capabilities.get("supportsSetVariable"):
            return
        item.setFlags(item.flags() | Qt.ItemIsEditable)
        item.setData(0, ROLE_DATA, dict(item.data(0, ROLE_DATA) or {}, old=item.text(1)))
        self.vars.editItem(item, 1)

    def _value_edited(self, item, column) -> None:
        if column != 1 or item.data(0, ROLE_KIND) != "var" or self.session is None:
            return
        meta = item.data(0, ROLE_DATA) or {}
        if "old" not in meta or item.text(1) == meta.get("old"):
            return
        new = item.text(1)
        item.setFlags(item.flags() & ~Qt.ItemIsEditable)

        def done(body, err, it=item, old=meta["old"]):
            self.vars.blockSignals(True)
            if err:
                it.setText(1, old)
                self.write(f"set {meta['name']}: {err}\n", "err")
            else:
                it.setText(1, body.get("value", new))
            self.vars.blockSignals(False)
            m = dict(it.data(0, ROLE_DATA) or {})
            m.pop("old", None)
            it.setData(0, ROLE_DATA, m)
            self.refresh_watches()
        self.session.set_variable(meta.get("parent_ref", 0), meta["name"], new, done)

    def find_var(self, name: str):
        """The top-level variable item ``name`` in the expanded scopes (tests, hover)."""
        for i in range(self.vars.topLevelItemCount()):
            sc = self.vars.topLevelItem(i)
            for j in range(sc.childCount()):
                if sc.child(j).text(0) == name:
                    return sc.child(j)
        return None

    # ------------------------------------------------------------------ watch
    def _add_watch_from_input(self) -> None:
        text = self.watch_input.text().strip()
        self.watch_input.clear()
        if text:
            self.add_watch(text)

    def add_watch(self, expr: str) -> None:
        if expr in self.watches:
            return
        self.watches.append(expr)
        item = QTreeWidgetItem([expr, ""])
        item.setData(0, ROLE_KIND, "watch")
        self.watch.addTopLevelItem(item)
        self._eval_watch(item)

    def _watch_current_var(self) -> None:
        """Variables › Add to Watch: the row's full expression (gdb's evaluateName, else the dotted path)."""
        it = self.vars.currentItem()
        if it is None or it.data(0, ROLE_KIND) != "var":
            return
        meta = it.data(0, ROLE_DATA) or {}
        path = self._path(it)
        names = [n for i, n in enumerate(path[1:], 2) if path[:i] not in self.deref_paths]
        expr = meta.get("evaluateName") or ".".join(names)
        if expr and expr not in self.watches:
            self.add_watch(expr)
        self.tabs.setCurrentIndex(0)

    def _remove_watch(self) -> None:
        for item in self.watch.selectedItems():
            if item.parent() is None:
                self.watches.remove(item.text(0))
                self.watch.takeTopLevelItem(self.watch.indexOfTopLevelItem(item))

    def _mark_watches_stale(self) -> None:
        for i in range(self.watch.topLevelItemCount()):
            it = self.watch.topLevelItem(i)
            it.takeChildren()
            it.setForeground(1, QColor(self.z["text_muted"]))

    def refresh_watches(self) -> None:
        for i in range(self.watch.topLevelItemCount()):
            self._eval_watch(self.watch.topLevelItem(i))

    def _eval_watch(self, item) -> None:
        if self.session is None or self.session.state != "paused" or self.frame is None:
            item.setText(1, "(not paused)")
            item.setForeground(1, QColor(self.z["text_muted"]))
            return

        def done(body, err, it=item):
            try:
                it.takeChildren()
            except RuntimeError:
                return
            if err:
                it.setText(1, err.strip().splitlines()[-1] if err.strip() else "error")
                it.setForeground(1, QColor("#d07277"))
                it.setData(0, ROLE_REF, 0)
                return
            it.setText(1, body.get("result", ""))
            it.setForeground(1, QColor(self.z["text"]))
            it.setData(0, ROLE_REF, body.get("variablesReference", 0))
            if body.get("variablesReference"):
                self._add_placeholder(it)
        self.session.evaluate(item.text(0), self.frame["id"], "watch", done)

    # ------------------------------------------------------------------ breakpoints list
    def show_breakpoints(self, bps: dict, verified: dict | None = None) -> None:
        """``bps``: path -> [(line, condition)]; ``verified``: (path, line) -> message or ''."""
        self.bps.clear()
        for path in sorted(bps):
            for line, cond in sorted(bps[path], key=lambda b: b[0]):
                it = QTreeWidgetItem([f"{os.path.basename(path)}:{line}", cond or ""])
                it.setData(0, ROLE_DATA, (path, int(line)))
                it.setToolTip(0, path)
                msg = (verified or {}).get((path, int(line)))
                if msg:
                    it.setForeground(0, QColor(self.z["text_muted"]))
                    it.setToolTip(0, f"{path}\n{msg}")
                self.bps.addTopLevelItem(it)
        self.tabs.setTabText(1, f"Breakpoints ({self.bps.topLevelItemCount()})")

    def _bp_activated(self, item, _col=0) -> None:
        data = item.data(0, ROLE_DATA)
        if data:
            self.sig_open_at.emit(data[0], data[1])


__all__ = ["DebugPanel", "BUTTONS"]
