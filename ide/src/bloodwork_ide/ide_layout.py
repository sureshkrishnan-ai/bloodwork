"""The IDE's window chrome after the Smooth mock-up (/data/tmp/smooth-mock/ide.html, smooth-ide-dark.png); the
same layout in every theme, Smooth themes paint it as glass islands (smooth_chrome.py).

    [ mark Bloodwork  File Edit ... ][ new open save | undo redo | Run  debug pause stop restart | edit ]
                                                             [ Target  Phone Desktop Web  device ▾ ][ Search  Ctrl K ]
    [ palette bar (plugins/palette.py, tool_palette.ToolPalette horizontal) ]
    [ Structure / Project ][ Design | Code | Split ... device bar ][ code editor ][ Object Inspector ]
    [ status: Ln, Col · UTF-8 · Blood x.y.z ]   ( centre pill: last build )   [ LSP · branch · theme ]

The bottom panes (Output/Problems, Debug, Terminal, Find) are a hidden drawer: View > Panels, the status bar's
Panels button and shortcuts (Ctrl+Shift+U, Ctrl+`, Ctrl+Shift+Y, Ctrl+J) open and close it; a failed build opens
Problems (setting "open_problems_on_error", default on). While an app runs a small "Running on <device>" card
shows its memory and CPU.

Everything here is built by plugins/shell.py at start-up (install()); nothing is required for the plugins to
work, so each part fails soft.
"""

from __future__ import annotations

import os
import re
import time
from pathlib import Path

from qtpy.QtCore import QEvent, QObject, QPointF, QRectF, QSize, Qt, QTimer
from qtpy.QtGui import QColor, QFont, QKeySequence, QPainter, QPainterPath, QPen
from qtpy.QtWidgets import (QAction, QApplication, QButtonGroup, QComboBox, QFrame, QHBoxLayout, QLabel, QLineEdit,
                            QMenu, QSizePolicy, QToolButton, QVBoxLayout, QWidget)

#: the drawer's panes: key -> (plugin, menu text, shortcut)
PANELS = {
    "output": ("bw_runner", "Output && Problems", "Ctrl+Shift+U"),
    "terminal": ("bw_terminal", "Terminal", "Ctrl+`"),
    "debug": ("bw_debug", "Debug", "Ctrl+Shift+Y"),
    "find": ("find_in_files", "Find in Files", ""),
}
BUILD_STEPS = ("build", "check", "test", "web build", "android build", "apk", "package")


def _z() -> dict:
    from .spyder_patches import current_theme
    from .theme import ZED
    return ZED[current_theme()]


def _smooth() -> bool:
    try:
        from .theme import is_smooth
        return is_smooth()
    except Exception:  # noqa: BLE001
        return False


def _icon(name: str, color: str | None = None):
    from .plugins import icon
    return icon(name, color=color or _z()["text_muted"])


def _plugin(main, name):
    try:
        return main.get_plugin(name, error=False)
    except Exception:  # noqa: BLE001
        return None


# =============================================================================================== look
def chrome_qss() -> str:
    """The new chrome's own rules (after the theme's sheet): islands, segmented switches, the search box."""
    z = _z()
    smooth = _smooth()
    if smooth:
        from .theme import SMOOTH, rgba, theme_mode, active_theme
        s = SMOOTH[theme_mode(active_theme())]
        island = "background: transparent; border: none;"
        well, well_hi, text2, text3, divider = s["well"], s["well_hi"], s["text2"], s["text3"], s["divider"]
        on_seg = f"background: {z['elevated']}; color: {z['text']}; border: 1px solid {rgba(z['text'], .10)};"
        radius = 11
    else:
        island = (f"background: {z['panel']}; border: 1px solid {z['border_variant']}; border-radius: 9px;")
        well, well_hi, text2, text3, divider = (z["element"], z["element_hover"], z["text_muted"],
                                                z.get("text_placeholder", z["text_muted"]), z["border_variant"])
        on_seg = f"background: {z['element_selected']}; color: {z['text']}; border: 1px solid {z['border']};"
        radius = 7
    return f"""
QFrame#bw_island {{ {island} }}
QFrame#bw_well {{ background: {well}; border: 1px solid {divider}; border-radius: {radius + 2}px; }}
QFrame#bw_well QToolButton {{ background: transparent; border: none; border-radius: {radius - 3}px; padding: 4px; }}
QFrame#bw_well QToolButton:hover {{ background: {well_hi}; }}
QFrame#bw_well QToolButton:checked {{ background: {well_hi}; }}
QFrame#bw_island QToolButton {{ background: transparent; border: none; border-radius: {radius - 3}px; padding: 4px; }}
QFrame#bw_island QToolButton:hover {{ background: {well_hi}; }}
QFrame#bw_island QToolButton:disabled {{ color: {text3}; }}
QToolButton#bw_run_button {{ background: {z['accent']}; color: {z['accent_fg']}; border: none;
    border-radius: {radius - 2}px; padding: 4px 14px 4px 10px; font-weight: 600; }}
QToolButton#bw_run_button:hover {{ background: {z['accent_hover']}; }}
QLabel#bw_island_label {{ color: {text3}; padding: 0 2px 0 6px; background: transparent; }}
QFrame#bw_seg_frame {{ background: {well}; border: none; border-radius: {radius - 1}px; }}
QToolButton#bw_seg_btn {{ background: transparent; color: {text2}; border: 1px solid transparent;
    border-radius: {radius - 3}px; padding: 3px 10px; }}
QToolButton#bw_seg_btn:hover {{ color: {z['text']}; }}
QToolButton#bw_seg_btn:checked {{ {on_seg} font-weight: 600; }}
QComboBox#bw_device_box {{ background: transparent; border: none; color: {z['text']}; padding: 2px 6px;
    min-height: 20px; }}
QComboBox#bw_device_box:hover {{ background: {well_hi}; border-radius: {radius - 3}px; }}
QLineEdit#bw_goto {{ background: transparent; border: none; color: {z['text']}; padding: 2px 4px; min-height: 22px; }}
QLabel#bw_kbd {{ background: {well_hi}; color: {text2}; border: 1px solid {divider}; border-radius: 5px;
    padding: 0 5px; font-size: 8pt; }}
QWidget#bw_design_head, QWidget#bw_device_bar, QWidget#bloodwork_palette_tabs,
QWidget#bw_pane_head_row {{ background: transparent; }}
QLabel#bw_zoom {{ color: {z['text']}; padding: 0 4px; }}
QToolButton#bw_status_btn {{ background: transparent; border: none; color: {text2}; padding: 0 6px; }}
QToolButton#bw_status_btn:hover {{ color: {z['text']}; }}
QLabel#bw_status_pill {{ color: {text2}; background: transparent; }}
QLabel#bw_chip {{ background: {well_hi}; color: {text2}; border-radius: 9px; padding: 1px 9px; }}
QLabel#bloodwork_pane_head {{ color: {z['text']}; font-weight: 600; padding: 2px 4px; background: transparent; }}
"""


def _island(parent=None, well: bool = False) -> tuple[QFrame, QHBoxLayout]:
    """A top-level island (painted as glass by smooth_chrome under Smooth), or with ``well`` an inset pill
    inside a pane (the designer's device bar)."""
    f = QFrame(parent)
    f.setObjectName("bw_well" if well else "bw_island")
    f.setProperty("bw_island", not well)
    lay = QHBoxLayout(f)
    lay.setContentsMargins(8, 3, 8, 3)
    lay.setSpacing(2)
    return f, lay


def _tool(icon_name: str, tip: str, slot, checkable: bool = False) -> QToolButton:
    b = QToolButton()
    b.setIcon(_icon(icon_name))
    b.setIconSize(QSize(17, 17))
    b.setToolTip(tip)
    b.setAutoRaise(True)
    b.setFocusPolicy(Qt.NoFocus)
    b.setCheckable(checkable)
    if slot is not None:
        b.clicked.connect(lambda *_: slot())
    return b


def _sep() -> QFrame:
    s = QFrame()
    s.setFixedSize(1, 18)
    s.setStyleSheet(f"background: {_z()['border_variant']};")
    return s


class Segmented(QFrame):
    """A segmented switch (Target, Design / Code / Split): exclusive checkable buttons on a well."""

    def __init__(self, items: list[tuple[str, str, str | None]], on_pick, parent=None):
        super().__init__(parent)
        self.setObjectName("bw_seg_frame")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(1)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.buttons: dict[str, QToolButton] = {}
        self.on_pick = on_pick
        for key, text, ic in items:
            b = QToolButton()
            b.setObjectName("bw_seg_btn")
            b.setText(text)
            b.setCheckable(True)
            b.setFocusPolicy(Qt.NoFocus)
            b.setAccessibleName(text)
            if ic:
                b.setIcon(_icon(ic, _z()["text"]))
                b.setIconSize(QSize(14, 14))
                b.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
            b.clicked.connect(lambda _=False, k=key: self.on_pick(k))
            fm = b.fontMetrics()      # never elided ("D…n") in a tight corner
            b.setMinimumWidth(fm.horizontalAdvance(text) + (44 if ic else 26))
            self.group.addButton(b)
            lay.addWidget(b)
            self.buttons[key] = b

    def set_current(self, key: str | None) -> None:
        b = self.buttons.get(key or "")
        if b is not None and not b.isChecked():
            b.setChecked(True)
        elif b is None and self.group.checkedButton() is not None:
            self.group.setExclusive(False)
            self.group.checkedButton().setChecked(False)
            self.group.setExclusive(True)

    def current(self) -> str | None:
        return next((k for k, b in self.buttons.items() if b.isChecked()), None)

    def set_visible_keys(self, keys) -> None:
        for k, b in self.buttons.items():
            b.setVisible(k in keys)


# =============================================================================================== top row
class AppMark(QWidget):
    """The red rounded mark with the blood drop, and the name (menu bar's left corner)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 0, 6, 0)
        lay.setSpacing(9)
        self.mark = QWidget()
        self.mark.setFixedSize(26, 26)
        self.mark.paintEvent = self._paint_mark
        name = QLabel("Bloodwork")
        f = name.font()
        f.setWeight(QFont.DemiBold)
        f.setPointSizeF(f.pointSizeF() + 0.5)
        name.setFont(f)
        name.setStyleSheet(f"color: {_z()['text']}; background: transparent;")
        lay.addWidget(self.mark)
        lay.addWidget(name)

    def _paint_mark(self, e):
        p = QPainter(self.mark)
        p.setRenderHint(QPainter.Antialiasing)
        from qtpy.QtGui import QLinearGradient
        g = QLinearGradient(0, 0, 26, 26)
        g.setColorAt(0, QColor("#e8566b"))
        g.setColorAt(1, QColor("#7e1a2e"))
        p.setPen(Qt.NoPen)
        p.setBrush(g)
        p.drawRoundedRect(QRectF(0, 0, 26, 26), 8, 8)
        path = QPainterPath(QPointF(13, 6.5))         # the drop
        path.cubicTo(QPointF(16, 10.5), QPointF(18.5, 13), QPointF(18.5, 15.5))
        path.cubicTo(QPointF(18.5, 18.6), QPointF(16, 20.5), QPointF(13, 20.5))
        path.cubicTo(QPointF(10, 20.5), QPointF(7.5, 18.6), QPointF(7.5, 15.5))
        path.cubicTo(QPointF(7.5, 13), QPointF(10, 10.5), QPointF(13, 6.5))
        p.setPen(QPen(QColor("#ffffff"), 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.end()


class TargetSwitch(QFrame):
    """Target island: "Target", Phone / Desktop / Web (+ Emulator when an AVD exists) and the device picker."""

    SEGMENTS = [("phone", "Phone", "mdi6.cellphone"), ("desktop", "Desktop", "mdi6.monitor"),
                ("web", "Web", "mdi6.web"), ("emulator", "Emulator", "mdi6.cellphone-cog")]
    #: segment -> the shell's targets (the first is the segment's default)
    TARGETS = {"phone": ["android"], "desktop": ["desktop", "windows", "macos"], "web": ["web"],
               "emulator": ["emulator"]}
    DESKTOP_LABELS = {"desktop": {"linux": "Linux", "darwin": "macOS", "win32": "Windows"}.get(
        __import__("sys").platform, "This PC"), "windows": "Windows bundle", "macos": "macOS bundle"}

    def __init__(self, shell, parent=None):
        super().__init__(parent)
        self.shell = shell
        self.setObjectName("bw_island")
        self.setProperty("bw_island", True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 3, 6, 3)
        lay.setSpacing(6)
        lab = QLabel("Target")
        lab.setObjectName("bw_island_label")
        lay.addWidget(lab)
        self.seg = Segmented(self.SEGMENTS, self._pick)
        self.seg.setToolTip("Target: what Run (F9) and Build (Ctrl+F9) build for")
        lay.addWidget(self.seg)
        self.device = QComboBox()
        self.device.setObjectName("bw_device_box")
        self.device.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.device.setFocusPolicy(Qt.NoFocus)
        self.device.activated.connect(self._device_picked)
        lay.addWidget(self.device)
        self._phones: list = []
        self._emulator = _emulator_present()

    def _pick(self, seg: str) -> None:
        targets = self.TARGETS[seg]
        cur = getattr(self.shell, "_blood_target", "desktop")
        self.shell.set_target(cur if cur in targets else targets[0])
        self.sync()

    def _device_picked(self, i: int) -> None:
        data = self.device.itemData(i)
        if not data:
            return
        kind, value = data
        if kind == "target":
            self.shell.set_target(value)
        elif kind == "phone":
            runner = _plugin(self.shell.main, "bw_runner")
            if runner is not None:
                runner.serial = value
        elif kind == "refresh":
            self._scan_phones()
        self.sync()

    def _scan_phones(self) -> None:
        """adb devices (a background thread: adb can take seconds when its server starts)."""
        import threading

        def work():
            try:
                from . import android as A
                devs = [d for d in A.devices(timeout=8) if not A.is_emulator(d.serial) and d.ready]
            except Exception:  # noqa: BLE001
                devs = []
            self._phones = devs
            QTimer.singleShot(0, self.sync)
        threading.Thread(target=work, daemon=True).start()

    def current_target(self) -> str:
        sh = self.shell
        if sh._is_blood():
            return getattr(sh, "_blood_target", "desktop")
        try:
            from . import targets as T
            return T.load(sh.project.root).active if sh.project is not None else "desktop"
        except Exception:  # noqa: BLE001
            return "desktop"

    def sync(self) -> None:
        sh = self.shell
        target = self.current_target()
        seg = next((k for k, ts in self.TARGETS.items() if target in ts), "desktop")
        keys = ["phone", "desktop", "web"] + (["emulator"] if self._emulator or target == "emulator" else [])
        if sh.project is not None and not sh._is_blood():
            try:
                from . import targets as T
                enabled = T.load(sh.project.root).enabled
            except Exception:  # noqa: BLE001
                enabled = ["desktop"]
            keys = [k for k in keys if any(t in enabled for t in self.TARGETS[k])] or ["desktop"]
        self.seg.set_visible_keys(keys)
        self.seg.set_current(seg)
        self.seg.setEnabled(sh.project is not None)
        d = self.device
        d.blockSignals(True)
        d.clear()
        if seg == "desktop":
            for t in self.TARGETS["desktop"] if sh._is_blood() else ["desktop"]:
                d.addItem(self.DESKTOP_LABELS[t], ("target", t))
            d.setCurrentIndex(max(0, d.findData(("target", target))))
        elif seg == "phone":
            runner = _plugin(sh.main, "bw_runner")
            for dev in self._phones:
                d.addItem(_device_label(dev), ("phone", dev.serial))
            if not self._phones:
                d.addItem(_project_device_label(sh) + "  (not connected)", None)
            d.addItem("Look for phones again", ("refresh", ""))
            serial = getattr(runner, "serial", None)
            i = d.findData(("phone", serial)) if serial else -1
            d.setCurrentIndex(max(0, i))
        elif seg == "web":
            d.addItem("Browser", None)
        else:
            try:
                from . import android as A
                d.addItem(A.avd_name().replace("_", " "), None)
            except Exception:  # noqa: BLE001
                d.addItem("Android emulator", None)
        d.blockSignals(False)
        d.setVisible(sh.project is not None)


def _emulator_present() -> bool:
    try:
        from . import android as A
        if A.emulator_path() is None:
            return False
        home = Path(os.environ.get("ANDROID_AVD_HOME") or Path.home() / ".android" / "avd")
        return any(home.glob("*.ini"))
    except Exception:  # noqa: BLE001
        return False


def _device_label(dev) -> str:
    try:
        return dev.label()
    except Exception:  # noqa: BLE001
        return getattr(dev, "serial", "phone")


def _project_device_label(shell) -> str:
    try:
        from . import targets as T
        dev = T.device_of(T.load(shell.project.root)) if shell.project is not None else None
        label = getattr(dev, "label", None) or T.DEVICES[T.DEFAULT_DEVICE][0]
        return re.sub(r"\s+\d+\s*×\s*\d+.*$", "", label) or label
    except Exception:  # noqa: BLE001
        return "Phone"


class SearchBox(QFrame):
    """The top row's search island: Ctrl+K opens "go to anything": files, symbols (fn / struct / enum and the
    open form's controls) and every command."""

    def __init__(self, shell, parent=None):
        super().__init__(parent)
        self.shell = shell
        self.setObjectName("bw_island")
        self.setProperty("bw_island", True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 3, 6, 3)
        lay.setSpacing(6)
        ic = QLabel()
        ic.setPixmap(_icon("mdi6.magnify").pixmap(16, 16))
        lay.addWidget(ic)
        self.edit = QLineEdit()
        self.edit.setObjectName("bw_goto")
        self.edit.setPlaceholderText("Search files, symbols, actions")
        self.edit.setMinimumWidth(200)
        self.edit.installEventFilter(self)
        self.edit.textEdited.connect(lambda t: self.open(t))
        lay.addWidget(self.edit, 1)
        kbd = QLabel("Ctrl K")
        kbd.setObjectName("bw_kbd")
        lay.addWidget(kbd)
        self.setMinimumWidth(300)
        self.setMaximumWidth(380)

    def eventFilter(self, obj, e):  # noqa: N802
        if obj is self.edit and e.type() == QEvent.MouseButtonPress:
            QTimer.singleShot(0, self.open)
            return True
        return False

    def open(self, text: str = "") -> None:
        go_to_anything(self.shell, text, anchor=self)
        self.edit.clear()
        self.edit.clearFocus()


def goto_items(shell) -> list[tuple[str, str, object]]:
    """(label, detail, ("file", path) | ("line", path, line) | ("ctl", name) | QAction) for the Ctrl+K list."""
    items: list[tuple[str, str, object]] = []
    root = shell.project.root if shell.project is not None else None
    if root is not None:
        files = []
        for pat in ("*.blood", "*.form", "*.tui", "*.toml", "*.md"):
            for f in root.rglob(pat):
                rel = f.relative_to(root)
                if any(part.startswith(".") for part in rel.parts) or "gen" in rel.parts[:-1]:
                    continue
                files.append(f)
        for f in sorted(set(files))[:800]:
            items.append((f.name, str(f.relative_to(root).parent) if f.parent != root else "file", ("file", f)))
        sym = re.compile(r"^\s*(?:pub\s+)?(fn|struct|enum|trait|type|const)\s+([A-Za-z_]\w*)", re.M)
        for f in files:
            if f.suffix != ".blood" or f.stat().st_size > 400_000:
                continue
            try:
                text = f.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            for m in sym.finditer(text):
                line = text.count("\n", 0, m.start()) + 1
                items.append((f"{m.group(1)} {m.group(2)}", f"{f.name}:{line}", ("line", f, line)))
    d = _plugin(shell.main, "bw_designer")
    s = getattr(d, "session", None) if d is not None else None
    if s is not None and hasattr(s, "walk"):
        try:
            from .design_model import plain_type
            for n, _ in s.walk():
                items.append((n["name"], f"{plain_type(n['type'])} · {s.doc.get('name', 'form')}", ("ctl", n["name"])))
        except Exception:  # noqa: BLE001
            pass
    from .plugins.shell import collect_actions
    for label, sc, act in collect_actions(shell.main):
        if act.isEnabled():
            items.append((f"› {label}", sc, act))
    return items


def go_to_anything(shell, text: str = "", anchor: QWidget | None = None) -> None:
    from .plugins.shell import FilterList
    dlg = FilterList(shell.main, "Go to", "Search files, symbols, actions…", goto_items(shell))
    dlg.setObjectName("bw_goto_popup")
    if anchor is not None:
        g = anchor.mapToGlobal(anchor.rect().bottomRight())
        dlg.move(max(0, g.x() - dlg.width()), g.y() + 6)
    if text:
        dlg.edit.setText(text)
    shell._goto_dialog = dlg          # tests drive it
    ok = dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()
    shell._goto_dialog = None
    if ok and dlg.chosen is not None:
        QTimer.singleShot(0, lambda c=dlg.chosen: open_goto_choice(shell, c))


def open_goto_choice(shell, c) -> None:
    if isinstance(c, QAction):
        c.trigger()
        return
    kind = c[0]
    if kind == "file":
        shell.open_path(Path(c[1]))
    elif kind == "line":
        runner = _plugin(shell.main, "bw_runner")
        if runner is not None:
            runner.open_location(str(c[1]), int(c[2]), 1)
    elif kind == "ctl":
        d = _plugin(shell.main, "bw_designer")
        if d is not None and d.session is not None:
            d.session.select([c[1]])
            d.show_designer()


class ToolIsland(QFrame):
    """new · open · save | undo · redo | Run | debug · pause · stop · restart | form/code."""

    def __init__(self, shell, parent=None):
        super().__init__(parent)
        self.shell = shell
        self.setObjectName("bw_island")
        self.setProperty("bw_island", True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 3, 8, 3)
        lay.setSpacing(3)
        a = shell.actions
        add = lay.addWidget
        add(_tool("mdi6.file-plus-outline", "New form", lambda: a["new_form"].trigger()))
        add(_tool("mdi6.folder-open-outline", "Open project… (Ctrl+F11)", lambda: a["open_project"].trigger()))
        add(_tool("mdi6.content-save-outline", "Save all (Ctrl+Shift+S)", self.save_all))
        add(_sep())
        self.undo_btn = _tool("mdi6.undo", "Undo (Ctrl+Z)", lambda: self._edit("undo"))
        self.redo_btn = _tool("mdi6.redo", "Redo (Ctrl+Y)", lambda: self._edit("redo"))
        add(self.undo_btn)
        add(self.redo_btn)
        add(_sep())
        run = QToolButton()
        run.setObjectName("bw_run_button")
        run.setDefaultAction(a["run"])
        run.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        run.setIconSize(QSize(15, 15))
        run.setFocusPolicy(Qt.NoFocus)
        self.run = run
        add(run)
        add(_tool("mdi6.bug-outline", "Debug / Continue (F9 under the debugger)", lambda: a["debug"].trigger()))
        add(_tool("mdi6.pause", "Pause", lambda: a["pause_debug"].trigger()))
        add(_tool("mdi6.stop", "Stop (Ctrl+F2)", lambda: a["stop"].trigger()))
        add(_tool("mdi6.restart", "Restart: stop, then run again", self.restart))
        add(_sep())
        add(_tool("mdi6.pencil-outline", "Toggle form / code (F12)", lambda: a["toggle_form_code"].trigger()))

    def save_all(self) -> None:
        d = _plugin(self.shell.main, "bw_designer")
        if d is not None:
            try:
                d.save_all()
            except Exception:  # noqa: BLE001
                pass
        for act in self.shell.main.findChildren(QAction):
            if act.text().replace("&", "").replace("…", "").strip().lower() == "save all":
                act.trigger()
                break

    def _edit(self, what: str) -> None:
        """Undo / redo where the user works: the form designer when it has the focus (or the editor has
        none), else the code editor."""
        main = self.shell.main
        d = _plugin(main, "bw_designer")
        ed = _plugin(main, "editor")
        fw = QApplication.focusWidget()
        dw = d.get_widget() if d is not None else None
        ew = ed.get_widget() if ed is not None else None
        in_editor = ew is not None and fw is not None and (ew is fw or ew.isAncestorOf(fw))
        session = getattr(d, "session", None) if d is not None else None
        if session is not None and (not in_editor or centre_mode(main) == "design"):
            getattr(session, what)()
            return
        try:
            cur = ed.get_current_editor() if ed is not None else None
        except Exception:  # noqa: BLE001
            cur = None
        if cur is not None:
            getattr(cur, what)()
        _ = dw

    def restart(self) -> None:
        self.shell.stop()
        QTimer.singleShot(500, self.shell.run_f9)


def build_top_row(shell, menubar, right_corner) -> None:
    """Fill the menu bar's corners: the app mark on the left; the tool, target and search islands on the
    right (``right_corner`` is shell._TopRight: it takes the width the menus leave)."""
    left = menubar.cornerWidget(Qt.TopLeftCorner)
    if left is not None and left.layout() is not None:
        left.layout().addWidget(AppMark())
    lay = right_corner.layout()
    lay.setContentsMargins(10, 2, 2, 2)
    lay.setSpacing(12)
    shell.tool_island = ToolIsland(shell)
    lay.addWidget(shell.tool_island)
    lay.addStretch(1)
    shell.target_switch = TargetSwitch(shell)
    lay.addWidget(shell.target_switch)
    shell.search_box = SearchBox(shell)
    lay.addWidget(shell.search_box)
    shell.run_button = shell.tool_island.run
    QTimer.singleShot(0, shell.target_switch.sync)
    act = QAction("Go to anything…", shell.main)
    act.setObjectName("bw_goto_anything")
    act.setShortcut(QKeySequence("Ctrl+K"))
    act.setShortcutContext(Qt.ApplicationShortcut)
    act.triggered.connect(lambda *_: shell.search_box.open())
    shell.main.addAction(act)
    shell.actions["goto_anything"] = act


# =============================================================================================== designer
class ModeSwitch(Segmented):
    """Design / Code / Split: the form designer, the code editor, or both side by side (the default)."""

    def __init__(self, main):
        super().__init__([("design", "Design", None), ("code", "Code", None), ("split", "Split", None)],
                         lambda k: set_centre_mode(main, k))
        self.name = "bw_mode_switch"      # Spyder's corner widgets need a name


def centre_docks(main):
    d, e = _plugin(main, "bw_designer"), _plugin(main, "editor")
    return (getattr(d, "dockwidget", None) if d is not None else None,
            getattr(e, "dockwidget", None) if e is not None else None)


def centre_mode(main) -> str:
    dd, ed = centre_docks(main)
    dv = dd is not None and dd.isVisible()
    ev = ed is not None and ed.isVisible()
    return "split" if dv and ev else "code" if ev else "design"


def set_centre_mode(main, mode: str) -> None:
    d, e = _plugin(main, "bw_designer"), _plugin(main, "editor")
    if d is None or e is None:
        return
    if mode in ("design", "split"):
        d.toggle_view(True)
        d.dockwidget.show()
    if mode in ("code", "split"):
        e.toggle_view(True)
        e.dockwidget.show()
    if mode == "design":
        e.toggle_view(False)
    elif mode == "code":
        d.toggle_view(False)
    sync_mode_switches(main)


def sync_mode_switches(main) -> None:
    mode = centre_mode(main)
    for sw in getattr(main, "_bw_mode_switches", []):
        try:
            sw.set_current(mode)
            if getattr(sw, "in_editor", False):
                sw.setVisible(mode == "code")
        except RuntimeError:
            pass


class DeviceBar(QWidget):
    """Under the form: phone / desktop frame, grid, dark surface; zoom on the right."""

    def __init__(self, shell, designer):
        super().__init__()
        self.shell, self.designer = shell, designer
        self.setObjectName("bw_device_bar")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 4, 8, 6)
        lay.setSpacing(8)
        left, ll = _island(well=True)
        ll.setContentsMargins(4, 2, 4, 2)
        self.phone = _tool("mdi6.cellphone", "Preview in a phone frame (the project's phone)", self._phone, True)
        self.desktop = _tool("mdi6.monitor", "Preview as a desktop window", self._desktop, True)
        grp = QButtonGroup(self)
        grp.addButton(self.phone)
        grp.addButton(self.desktop)
        self.grid = _tool("mdi6.dots-grid", "Show the design grid", self._grid, True)
        self.dark = _tool("mdi6.weather-night", "Dark design surface (behind the form)", self._dark, True)
        for b in (self.phone, self.desktop, self.grid, self.dark):
            ll.addWidget(b)
        # the designer's own toolbar commands (its toolbar row is hidden: shell._slim_panes)
        self.extra = []
        try:
            from .plugins.designer import DesignerActions as DA
            dw = designer.get_widget()
            for aid in (DA.Landscape, DA.Touch, DA.FitPhone, DA.TabMode):
                act = dw.get_action(aid)
                b = QToolButton()
                b.setDefaultAction(act)
                b.setAutoRaise(True)
                b.setFocusPolicy(Qt.NoFocus)
                b.setIconSize(QSize(17, 17))
                b.setToolButtonStyle(Qt.ToolButtonIconOnly)
                self.extra.append(b)
            ll.addWidget(_sep())
            for b in self.extra:
                ll.addWidget(b)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: device bar actions:", exc)
        lay.addWidget(left)
        lay.addStretch(1)
        zoom, zl = _island(well=True)
        zl.setContentsMargins(4, 2, 4, 2)
        minus = _tool("mdi6.minus", "Zoom out (the designer draws forms at 100 % for now)", None)
        plus = _tool("mdi6.plus", "Zoom in (the designer draws forms at 100 % for now)", None)
        minus.setEnabled(False)
        plus.setEnabled(False)
        lab = QLabel("100%")
        lab.setObjectName("bw_zoom")
        for w in (minus, lab, plus):
            zl.addWidget(w)
        lay.addWidget(zoom)
        self.sync()

    def _canvas(self):
        try:
            return self.designer.get_widget().canvas
        except Exception:  # noqa: BLE001
            return None

    def _phone(self) -> None:
        frame = "411x846"
        try:
            from . import targets as T
            dev = T.device_of(T.load(self.shell.project.root)) if self.shell.project is not None else None
            if dev is not None and getattr(dev, "id", None) in T.FRAMES:
                frame = dev.id
        except Exception:  # noqa: BLE001
            pass
        self.designer.set_frame(frame)
        self.sync()

    def _desktop(self) -> None:
        self.designer.set_frame("desktop")
        self.sync()

    def _grid(self) -> None:
        try:
            from .plugins.designer import DesignerActions
            act = self.designer.get_widget().get_action(DesignerActions.Grid)
            act.setChecked(self.grid.isChecked())
        except Exception:  # noqa: BLE001
            pass

    def _dark(self) -> None:
        on = self.dark.isChecked()
        for page in getattr(self.designer.get_widget(), "pages", []):
            _surface(page.scroll, on)
        self.designer.get_widget()._bw_dark_surface = on

    def sync(self) -> None:
        c = self._canvas()
        gui = c is not None and getattr(c.session, "kind", "") != "tui"
        for b in (self.phone, self.desktop, self.grid, self.dark):
            b.setEnabled(gui)
        if c is not None:
            phone = getattr(c, "phone", None)
            (self.phone if phone else self.desktop).setChecked(True)
            self.grid.setChecked(bool(getattr(c.overlay, "show_grid", True)))


def _surface(scroll, dark: bool | None) -> None:
    from qtpy.QtGui import QPalette
    z = _z()
    pal = scroll.palette()
    col = QColor("#141016") if dark else QColor(z.get("canvas", z["editor"]))
    pal.setColor(QPalette.Window, col)
    scroll.setPalette(pal)


def install_designer_chrome(shell) -> None:
    """The designer pane as in the mock-up: [form tabs ...... Design | Code | Split] over the (centred) form,
    the device bar under it; the code editor gets the same switch in its corner."""
    main = shell.main
    d = _plugin(main, "bw_designer")
    if d is None:
        return
    w = d.get_widget()
    if getattr(w, "_bw_layout_chrome", False):
        return
    w._bw_layout_chrome = True
    lay = w.layout()
    head = QWidget()
    head.setObjectName("bw_design_head")
    hl = QHBoxLayout(head)
    hl.setContentsMargins(4, 2, 6, 2)
    hl.setSpacing(6)
    lay.removeWidget(w.tabs)
    hl.addWidget(w.tabs, 1)
    sw = ModeSwitch(main)
    hl.addWidget(sw, 0, Qt.AlignVCenter)
    more = QToolButton()
    more.setIcon(_icon("mdi6.dots-horizontal"))
    more.setToolTip("Designer options (save, copy, paste, tab order, grid…)")
    more.setAutoRaise(True)
    more.setPopupMode(QToolButton.InstantPopup)
    more.setFocusPolicy(Qt.NoFocus)
    try:
        menu = QMenu(more)
        from .plugins.designer import DesignerActions as DA
        for aid in (DA.Save, DA.Undo, DA.Redo, DA.Delete, DA.Copy, DA.Paste, DA.ToCode):
            menu.addAction(w.get_action(aid))
        menu.addSeparator()
        for a in w.get_options_menu().actions():
            menu.addAction(a)
        more.setMenu(menu)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: designer menu:", exc)
    hl.addWidget(more, 0, Qt.AlignVCenter)
    lay.insertWidget(0, head)
    switches = [sw]
    bar = DeviceBar(shell, d)
    lay.insertWidget(lay.indexOf(w.status), bar)
    w.device_bar = bar
    w.mode_switch = sw
    try:   # the editor's tab corner: the same switch (Code mode hides the designer, and its switch with it)
        from qtpy.QtCore import Qt as _Qt
        ed = _plugin(main, "editor")
        for stack in list(getattr(ed.get_widget(), "editorstacks", []) or [])[:1]:
            sw2 = ModeSwitch(main)
            sw2.in_editor = True          # shown in Code mode only (the designer's switch is gone then)
            tabs = stack.tabs
            tabs.set_corner_widgets({_Qt.TopRightCorner: [sw2] + list(tabs.corner_widgets.get(_Qt.TopRightCorner, []))})
            switches.append(sw2)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: editor mode switch:", exc)
    main._bw_mode_switches = switches
    for dock in centre_docks(main):
        if dock is not None:
            dock.visibilityChanged.connect(lambda *_: QTimer.singleShot(0, lambda: sync_mode_switches(main)))

    def follow(*_):
        for page in getattr(w, "pages", []):
            if not getattr(page.scroll, "_bw_centred", False):
                page.scroll._bw_centred = True
                page.scroll.setAlignment(Qt.AlignCenter)
                if getattr(w, "_bw_dark_surface", False):
                    _surface(page.scroll, True)
        bar.sync()
    d.sig_session_changed.connect(follow)
    try:
        w.sig_session_changed.connect(follow)
    except Exception:  # noqa: BLE001
        pass
    follow()
    sync_mode_switches(main)


# =============================================================================================== drawer
def panel_visible(main, key: str) -> bool:
    p = _plugin(main, PANELS[key][0])
    dock = getattr(p, "dockwidget", None) if p is not None else None
    return bool(dock is not None and dock.isVisible() and not dock.visibleRegion().isEmpty())


def open_panel(main, key: str, toggle: bool = True) -> bool:
    """Opens the drawer (every drawer pane as a tab, as in the mock-up) with ``key`` in front; with ``toggle``,
    closes the drawer when ``key`` already is in front."""
    p = _plugin(main, PANELS[key][0])
    if p is None or getattr(p, "dockwidget", None) is None:
        return False
    if toggle and panel_visible(main, key):
        hide_panels(main)
        return False
    for other, _t, _s in PANELS.values():
        q = _plugin(main, other)
        if q is not None and q is not p and getattr(q, "dockwidget", None) is not None \
                and not q.dockwidget.isVisible():
            q.toggle_view(True)
    p.toggle_view(True)
    p.dockwidget.show()
    p.switch_to_plugin()
    dock = p.dockwidget
    if dock.height() < 220 and not dock.isFloating():
        main.resizeDocks([dock], [max(240, int(main.height() * .28))], Qt.Vertical)
    return True


def hide_panels(main) -> None:
    for plugin, _t, _s in PANELS.values():
        p = _plugin(main, plugin)
        if p is not None and getattr(p, "dockwidget", None) is not None and p.dockwidget.isVisible():
            p.toggle_view(False)


def panels_menu(shell, parent) -> QMenu:
    m = QMenu("Panels", parent)
    m.setObjectName("bw_panels_menu")
    for key in PANELS:
        m.addAction(shell.actions[f"panel_{key}"])
    m.addSeparator()
    m.addAction(shell.actions["hide_panels"])
    return m


def install_panel_actions(shell) -> None:
    main = shell.main
    for key, (_plugin_name, text, sc) in PANELS.items():
        act = QAction(text.replace("&&", "&"), main)
        act.setObjectName(f"bw_panel_{key}")
        if sc:
            act.setShortcut(QKeySequence(sc))
            act.setShortcutContext(Qt.ApplicationShortcut)
        act.triggered.connect(lambda _=False, k=key: open_panel(main, k))
        main.addAction(act)
        shell.actions[f"panel_{key}"] = act
    act = QAction("Hide Panels", main)
    act.setObjectName("bw_hide_panels")
    act.triggered.connect(lambda *_: hide_panels(main))
    main.addAction(act)
    shell.actions["hide_panels"] = act


def _close_buttons(main) -> None:
    """A × in each drawer pane's corner closes the drawer."""
    for key, (name, _t, _s) in PANELS.items():
        p = _plugin(main, name)
        if p is None:
            continue
        try:
            w = p.get_widget()
            if getattr(w, "_bw_close_btn", None) is not None:
                continue
            b = _tool("mdi6.close", "Hide the panel (View › Panels opens it again)", lambda p=p: p.toggle_view(False))
            b.name = f"bw_close_{key}"
            w.add_corner_widget(b)
            w._bw_close_btn = b
        except Exception:  # noqa: BLE001
            pass


def _build_finished(shell, what: str, code: int) -> None:
    from spyder.config.manager import CONF
    main = shell.main
    pill = getattr(shell, "status_pill", None)
    proj = shell.project.package if shell.project is not None else ""
    runner = _plugin(main, "bw_runner")
    started = getattr(shell, "_bw_step_started", None)
    secs = f"{time.monotonic() - started:.2f} s · " if started else ""
    shell._bw_step_started = None
    diags = []
    try:
        diags = runner.get_widget().show_problems() if runner is not None else []
    except Exception:  # noqa: BLE001
        pass
    errors = sum(1 for d in diags if d.get("level") == "error")
    warns = sum(1 for d in diags if d.get("level") == "warning")
    build_like = what in BUILD_STEPS or what.endswith("bundle") or "build" in what
    if pill is not None:
        if build_like:
            if code == 0:
                pill.set_state("ok", f"Built {proj}" if what == "build" else f"{what.capitalize()} {proj}: ok",
                               f"{secs}{warns} warning{'s' if warns != 1 else ''}")
            else:
                pill.set_state("bad", f"{what.capitalize()} failed", f"{secs}{errors} error{'s' if errors != 1 else ''}"
                               f" · {warns} warning{'s' if warns != 1 else ''}")
        elif what == "run":
            pill.set_state("ok" if code == 0 else "bad", f"{proj} exited" if code == 0 else f"{proj} crashed",
                           f"exit code {code}")
    if code != 0 and build_like and CONF.get("bloodwork", "open_problems_on_error", True):
        open_panel(main, "output", toggle=False)
        try:
            w = runner.get_widget()
            if w.problems.count():
                w.problems.setFocus()
                w.problems.setCurrentRow(0)
        except Exception:  # noqa: BLE001
            pass


def _project_pane(shell) -> None:
    """The Project pane (Spyder's file tree): names only, no column header (the mock-up)."""
    ex = _plugin(shell.main, "explorer")
    if ex is None:
        return
    w = ex.get_widget()
    tree = w.treewidget
    tree.setHeaderHidden(True)          # names only (the size / type / date columns: Spyder's own options)
    for col in range(1, 4):
        tree.setColumnHidden(col, True)
    try:
        # Spyder re-applies its own name filters (README, *.py, *.csv…) from its config a while after start-up,
        # which hid every .blood / .form file again (a race with shell._show_folder): make Blood's filters the
        # explorer's own
        if list(tree.get_conf("name_filters") or []) != ["*.blood", "*.form"]:
            tree.set_conf("name_filters", ["*.blood", "*.form"])
    except Exception:  # noqa: BLE001
        pass
    for tb in (getattr(w, "_main_toolbar", None), getattr(w, "_corner_toolbar", None)):
        if tb is not None:      # back / filter / options stay in the tree's context menu
            tb.setVisible(False)
    lay = getattr(w, "_main_layout", None)       # PluginMainWidget: toolbars row, then the pane's own layout
    if lay is None or getattr(w, "_bw_head", None) is not None:
        return
    head = QWidget()
    head.setObjectName("bw_pane_head_row")
    hl = QHBoxLayout(head)
    hl.setContentsMargins(6, 2, 6, 4)
    title = QLabel("Project")
    title.setObjectName("bloodwork_pane_head")
    chip = QLabel("")
    chip.setObjectName("bw_chip")
    hl.addWidget(title)
    hl.addStretch(1)
    hl.addWidget(chip)
    lay.insertWidget(1, head)
    w._bw_head = head
    shell.project_chip = chip


# =============================================================================================== status bar
class StatusPill(QWidget):
    """The status bar's centre pill: idle / building / the last build's result (persistent; the Smooth
    themes' animated Pill still slides up on top for a moment)."""

    def __init__(self, statusbar):
        super().__init__(statusbar)
        self.setObjectName("bw_status_centre")
        self.sb = statusbar
        self.kind, self.title, self.sub = "idle", "Ready", ""
        lay = QHBoxLayout(self)
        lay.setContentsMargins(8, 0, 12, 0)
        lay.setSpacing(8)
        self.dot = QLabel("●")
        self.label = QLabel("")
        self.label.setObjectName("bw_status_pill")
        self.label.setTextFormat(Qt.RichText)
        lay.addWidget(self.dot)
        lay.addWidget(self.label)
        statusbar.installEventFilter(self)
        self.set_state("idle", "Ready", "")
        self.show()

    def set_state(self, kind: str, title: str, sub: str = "") -> None:
        z = _z()
        self.kind, self.title, self.sub = kind, title, sub
        col = {"ok": z["ok"], "bad": z.get("down", "#ff6b6b"), "busy": z.get("warn", z["accent"])}.get(kind, z["text_muted"])
        self.dot.setStyleSheet(f"color: {col}; background: transparent;")
        tail = f"&nbsp;&nbsp;<span style='color:{z['text_muted']}'>{sub}</span>" if sub else ""
        self.label.setText(f"<b style='color:{z['text']}; font-weight:600'>{title}</b>{tail}")
        self._place()

    def text(self) -> str:
        return f"{self.title} {self.sub}".strip()

    def _place(self) -> None:
        self.adjustSize()
        h = self.sb.height()
        self.setGeometry((self.sb.width() - self.width()) // 2, 0, self.width(), h)
        self.raise_()
        parts = getattr(self.sb.window(), "_bw_smooth", None)
        if parts:
            parts["backdrop"].invalidate()

    def eventFilter(self, obj, e):  # noqa: N802
        if obj is self.sb and e.type() in (QEvent.Resize, QEvent.Show):
            QTimer.singleShot(0, self._place)
        return False


def blood_version() -> str:
    """Blood's version without running it (the compiler may run under QEMU: a minute): from the compiler's
    path or its wrapper script ("blood-0.0.22"); "" when unknown."""
    global _BLOOD_VERSION
    if _BLOOD_VERSION is not None:
        return _BLOOD_VERSION
    v = os.environ.get("BLOODWORK_BLOOD_VERSION", "")
    if not v:
        try:
            from . import bloodcli
            p = Path(bloodcli.blood_path())
            cands = [str(p), str(p.resolve())]
            if p.is_file() and p.stat().st_size < 64_000:
                cands.append(p.read_text(errors="replace"))
            for c in cands:
                m = re.search(r"blood[-_ ]?v?(\d+\.\d+\.\d+)", c, re.I)
                if m:
                    v = m.group(1)
                    break
        except Exception:  # noqa: BLE001
            v = ""
    _BLOOD_VERSION = v
    return v


_BLOOD_VERSION: str | None = None


def git_branch(root: Path | None) -> str:
    """The branch of the repository holding ``root`` (reads .git/HEAD; "" outside a repository)."""
    p = Path(root) if root else None
    while p is not None:
        g = p / ".git"
        if g.is_file():                      # a worktree: "gitdir: <path>"
            try:
                g = Path(g.read_text().split(":", 1)[1].strip())
            except Exception:  # noqa: BLE001
                return ""
        if g.is_dir():
            try:
                head = (g / "HEAD").read_text().strip()
            except OSError:
                return ""
            return head.rsplit("/", 1)[-1] if head.startswith("ref:") else head[:7]
        if p.parent == p:
            break
        p = p.parent
    return ""


def install_status(shell) -> None:
    """Left pill: Ln/Col · encoding · Blood version. Centre: the build pill. Right: LSP · git branch · theme ·
    Panels."""
    sb = shell.main.statusBar()
    try:
        sb.removeWidget(shell.status_ra)
        sb.addPermanentWidget(shell.status_ra)        # the language server's state moves right (mock-up)
        shell.status_ra.show()
    except Exception:  # noqa: BLE001
        pass
    shell.status_blood = QLabel("")
    shell.status_blood.setObjectName("bw_status_blood")
    # after Spyder's cursor and encoding widgets
    pos = 0
    for i in range(10):
        item = sb.layout().itemAt(i) if sb.layout() is not None else None
        if item is None:
            break
    names = [type(w).__name__ for w in sb.findChildren(QWidget) if w.parentWidget() is sb]
    pos = 2 if "EncodingStatus" in names else 1
    sb.insertWidget(pos, shell.status_blood)
    shell.status_blood.show()
    shell.status_git = QLabel("")
    shell.status_git.setObjectName("bw_status_git")
    shell.status_git.setTextFormat(Qt.RichText)
    sb.removeWidget(shell.status_theme)
    sb.addPermanentWidget(shell.status_git)
    sb.addPermanentWidget(shell.status_theme)
    shell.status_theme.show()
    shell.status_form.hide()
    btn = QToolButton()
    btn.setObjectName("bw_status_btn")
    btn.setText("Panels ▾")
    btn.setToolTip("Output, Problems, Debug, Terminal, Find (View › Panels)")
    btn.setPopupMode(QToolButton.InstantPopup)
    btn.setMenu(panels_menu(shell, btn))
    btn.setFocusPolicy(Qt.NoFocus)
    sb.addPermanentWidget(btn)
    shell.status_panels = btn
    for w in sb.findChildren(QWidget):     # Spyder's LSP widget: our "● LSP: Blood" replaces it
        if type(w).__name__ in ("LSPStatusWidget", "CompletionStatus") and w is not shell.status_ra:
            w.setVisible(False)
            w.setVisible = lambda *a, _w=w: QWidget.setVisible(_w, False)
    shell.status_pill = StatusPill(sb)


def refresh_status(shell) -> None:
    """Polled with the shell's other status labels (cheap)."""
    z = _z()
    lab = getattr(shell, "status_blood", None)
    if lab is not None:
        v = blood_version()
        lab.setText(f"Blood {v}" if v else "Blood")
    chip = getattr(shell, "project_chip", None)
    if chip is not None:
        name = shell.project.package if shell.project is not None else ""
        if chip.text() != name:
            chip.setText(name)
        chip.setVisible(bool(name))
    git = getattr(shell, "status_git", None)
    if git is not None:
        root = shell.project.root if shell.project is not None else None
        br = git_branch(root) if root is not None else ""
        git.setText(f"<span style='color:{z['text_muted']}'>⎇</span>&nbsp;{br}" if br else "")
        git.setVisible(bool(br))


# =============================================================================================== running card
class RunCard(QWidget):
    """"Running on <device>": the app's project, pid, memory, CPU and a CPU history (bars). Shown while an
    app built here runs (desktop, phone, emulator, terminal, debugger); Stop on its corner."""

    W, H = 330, 128

    def __init__(self, shell):
        super().__init__(shell.main)
        self.shell = shell
        self.setObjectName("bw_run_card")
        self.title, self.sub = "", ""
        self.pid: int | None = None
        self.metrics: list[tuple[str, str]] = []
        self.cpu: list[float] = []
        self._last = None
        self._since = time.monotonic()
        self.stop_btn = _tool("mdi6.stop-circle-outline", "Stop the app (Ctrl+F2)", shell.stop)
        self.stop_btn.setParent(self)
        self.resize(self.W, self.H)
        self.hide()
        self.timer = QTimer(self)
        self.timer.setInterval(1000)
        self.timer.timeout.connect(self.poll)
        self.timer.start()
        shell.main.installEventFilter(self)

    def eventFilter(self, obj, e):  # noqa: N802
        if obj is self.shell.main and e.type() == QEvent.Resize and self.isVisible():
            self._place()
        return False

    # -- state
    def state(self):
        """(title, sub, pid) of what runs now, or None."""
        sh, main = self.shell, self.shell.main
        proj = sh.project.package if sh.project is not None else "app"
        runner = _plugin(main, "bw_runner")
        dbg = _plugin(main, "bw_debug")
        if dbg is not None and (getattr(dbg, "active", False) or getattr(dbg, "paused", False)):
            return "Debugging on " + TargetSwitch.DESKTOP_LABELS["desktop"], f"{proj} · gdb", None
        if runner is None:
            return None
        if getattr(runner, "android_running", None) is not None:
            serial, _wr = runner.android_running
            name = next((_device_label(d) for d in getattr(getattr(sh, "target_switch", None), "_phones", [])
                         if d.serial == serial), serial)
            where = "the emulator" if serial.startswith("emulator-") else name
            return f"Running on {where}", f"{proj} · debug APK", None
        if runner.is_running() and runner.what == "run":
            pid = int(runner.proc.processId() or 0) or None
            return (f"Running on {TargetSwitch.DESKTOP_LABELS['desktop']}",
                    f"{proj} · run" + (f" · pid {pid}" if pid else ""), pid)
        term = _plugin(main, "bw_terminal")
        if getattr(runner, "term_root", None) is not None and term is not None:
            try:
                if term.pane.is_running():
                    return "Running in the Terminal", f"{proj} · terminal app", None
            except Exception:  # noqa: BLE001
                pass
        return None

    def poll(self) -> None:
        sh = self.shell
        runner = _plugin(sh.main, "bw_runner")
        pill = getattr(sh, "status_pill", None)
        try:   # the centre pill: a step in progress
            busy = runner is not None and runner.is_running() and runner.what != "run"
        except Exception:  # noqa: BLE001
            busy = False
        if busy and pill is not None:
            if getattr(sh, "_bw_step_started", None) is None:
                sh._bw_step_started = time.monotonic()
            proj = sh.project.package if sh.project is not None else ""
            pill.set_state("busy", f"{runner.what.capitalize()}ing {proj}…".replace("eing", "ing"),
                           f"{time.monotonic() - sh._bw_step_started:.0f} s")
        st = self.state()
        if st is None:
            if self.isVisible():
                self.hide()
            self.pid, self._last, self.cpu = None, None, []
            return
        title, sub, pid = st
        if not self.isVisible() or pid != self.pid:
            self._since = time.monotonic()
            self.cpu = []
            self._last = None
        self.title, self.sub, self.pid = title, sub, pid
        self.metrics = self._measure(pid)
        self._place()
        if not self.isVisible():
            self.show()
        self.raise_()
        self.update()

    def _measure(self, pid: int | None) -> list[tuple[str, str]]:
        up = time.monotonic() - self._since
        out = []
        if pid:
            try:
                status = Path(f"/proc/{pid}/status").read_text()
                m = re.search(r"VmRSS:\s+(\d+)\s+kB", status)
                if m:
                    out.append(("Memory", f"{int(m.group(1)) / 1024:.0f} MB"))
                fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
                ticks = int(fields[11]) + int(fields[12])
                now = time.monotonic()
                if self._last is not None:
                    dt = now - self._last[1]
                    pct = max(0.0, (ticks - self._last[0]) / os.sysconf("SC_CLK_TCK") / max(dt, 1e-3) * 100)
                    self.cpu = (self.cpu + [pct])[-48:]
                    out.insert(0, ("CPU", f"{pct:.0f} %"))
                self._last = (ticks, now)
            except Exception:  # noqa: BLE001 - the process ended between two looks
                pass
        out.append(("Running", f"{int(up // 60)}:{int(up % 60):02d}"))
        return out

    def _place(self) -> None:
        main = self.shell.main
        sb = main.statusBar()
        bottom = (sb.geometry().top() if sb is not None and sb.isVisible() else main.height()) - 12
        self.setGeometry(main.width() - self.W - 24, bottom - self.H, self.W, self.H)
        self.stop_btn.move(self.W - 34, 10)

    def paintEvent(self, e):  # noqa: N802
        z = _z()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        r = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        bg = QColor(z["elevated"])
        p.setPen(QPen(QColor(z["border"]), 1))
        p.setBrush(bg)
        p.drawRoundedRect(r, 16, 16)
        ok = QColor(z["ok"])
        soft = QColor(ok)
        soft.setAlphaF(0.18)
        p.setPen(Qt.NoPen)
        p.setBrush(soft)
        p.drawRoundedRect(QRectF(14, 14, 30, 30), 9, 9)
        p.setPen(QPen(ok, 1.6))
        p.setBrush(Qt.NoBrush)
        p.drawRoundedRect(QRectF(24, 20, 10, 18), 2.5, 2.5)
        f = QFont(self.font())
        f.setWeight(QFont.DemiBold)
        p.setFont(f)
        p.setPen(QColor(z["text"]))
        p.drawText(QRectF(54, 12, self.W - 100, 18), Qt.AlignLeft | Qt.AlignVCenter, self.title)
        f2 = QFont(self.font())
        f2.setPointSizeF(max(7.0, f2.pointSizeF() - 1.5))
        p.setFont(f2)
        p.setPen(QColor(z["text_muted"]))
        p.drawText(QRectF(54, 30, self.W - 100, 16), Qt.AlignLeft | Qt.AlignVCenter, self.sub)
        x = 16
        for label, value in self.metrics[:3]:
            p.setFont(f2)
            p.setPen(QColor(z["text_muted"]))
            p.drawText(QRectF(x, 54, 100, 14), Qt.AlignLeft | Qt.AlignVCenter, label)
            fv = QFont(self.font())
            fv.setWeight(QFont.DemiBold)
            fv.setPointSizeF(fv.pointSizeF() + 2)
            p.setFont(fv)
            p.setPen(QColor(z["text"]))
            p.drawText(QRectF(x, 68, 100, 22), Qt.AlignLeft | Qt.AlignVCenter, value)
            x += 104
        # CPU history: thin bars
        n = 48
        bw = (self.W - 32) / n
        base = self.H - 12
        acc = QColor(z.get("accent_text", z["accent"]))
        for i, v in enumerate(self.cpu[-n:]):
            h = 3 + min(1.0, v / 100) * 22
            c = QColor(ok)
            c.setAlphaF(0.85)
            if v >= 80:
                c = acc
            p.fillRect(QRectF(16 + i * bw, base - h, max(1.0, bw - 2), h), c)
        p.end()


# =============================================================================================== install
def install(shell) -> None:
    """Called once from ShellPlugin.on_mainwindow_visible (after the top row exists)."""
    main = shell.main
    try:
        app = QApplication.instance()
        extra = chrome_qss()
        if extra and extra not in app.styleSheet():      # normally already in the app sheet (spyder_patches)
            app.setStyleSheet(app.styleSheet() + extra)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: chrome style:", exc)
    for part in (install_status, install_designer_chrome, _close_buttons, _project_pane):
        try:
            part(shell)
        except Exception as exc:  # noqa: BLE001
            print(f"bloodwork: layout {part.__name__}:", exc)
    try:
        shell.run_card = RunCard(shell)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: running card:", exc)
    parts = getattr(main, "_bw_smooth", None)
    if parts:
        QTimer.singleShot(0, parts["backdrop"].watch_children)
        QTimer.singleShot(3000, parts["backdrop"].watch_children)
    runner = _plugin(main, "bw_runner")
    if runner is not None:
        orig_start = runner._start

        def _start(*args, **kwargs):         # the centre pill times each step from its real start
            shell._bw_step_started = time.monotonic()
            return orig_start(*args, **kwargs)
        runner._start = _start
        runner.sig_finished.connect(lambda what, code: _build_finished(shell, what, code))
    pal = _plugin(main, "bw_palette")
    if pal is not None and getattr(pal, "dockwidget", None) is not None:
        def fit_palette():
            try:
                tp = pal.widget
                extra = 16 if _smooth() else 4     # Smooth pads each dock 7 px a side (smooth_chrome)
                pal.dockwidget.setMaximumHeight(tp.height() + extra)
                pal.dockwidget.setMinimumHeight(tp.height() + extra)
            except Exception:  # noqa: BLE001
                pass
        fit_palette()
        shell._fit_palette = fit_palette       # again just before the held window appears (spyder_patches)
        QTimer.singleShot(1500, fit_palette)
