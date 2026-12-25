"""Bloodwork's global actions and menus: Run (F9) / Build (Ctrl+F9) / Check / Reset (Ctrl+F2), Debug (Delphi keys: F5 breakpoint, F7, F8),
F12 form/unit, Shift+F12 forms, Projects > New / Open Bloodwork Project, New Form, Application Events,
Package (.deb / AppImage / kiosk snap), Update Component Features, Settings (Ctrl+,), About, the
command palette (Ctrl+Shift+P) and opening the start-up project."""

from __future__ import annotations

import os
import re
from pathlib import Path

from qtpy.QtCore import QSize, Qt, QTimer
from qtpy.QtGui import QKeySequence
from qtpy.QtWidgets import (QAction, QButtonGroup, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                            QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem, QMenu, QMessageBox,
                            QRadioButton, QVBoxLayout, QWidget)
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import Plugins, SpyderPluginV2

from .. import bloodcli
from ..form_kinds import create_form
from ..project import KINDS, BloodProject, find_project
from . import icon

TOOLBAR_ID = "bw_toolbar"


# Projects > New Bloodwork Project…: the project gallery (categories, tiles, the chosen kind's fields).
from ..new_project_gallery import NewProjectGallery as NewProjectDialog  # noqa: E402


class NewFormDialog(QDialog):
    """Project > New Form: the form's struct name and how it is shown: Window, Page, Sheet or
    Dialog. A mobile project's new form is sized for its device (Project Options)."""

    def __init__(self, parent, project: BloodProject):
        super().__init__(parent)
        from ..form_kinds import PRESENTATIONS
        self.setWindowTitle("New Form")
        self.setObjectName("bw_new_form")
        self.project = project
        lay = QVBoxLayout(self)
        form = QFormLayout()
        self.name = QLineEdit()
        self.name.setObjectName("bw_new_form_name")
        taken = {n for n, _ in project.forms()}
        self.name.setPlaceholderText("DetailsPage  (CapWords)")
        form.addRow("Form name", self.name)
        lay.addLayout(form)
        self.group = QButtonGroup(self)
        for i, (pid, (label, desc)) in enumerate(PRESENTATIONS.items()):
            rb = QRadioButton(label)
            rb.setObjectName(f"bw_new_form_{pid.lower()}")
            rb.presentation = pid
            rb.setChecked(i == 0)
            self.group.addButton(rb)
            lay.addWidget(rb)
            d = QLabel(desc)
            d.setProperty("bw_role", "muted")
            d.setContentsMargins(24, 0, 0, 6)
            lay.addWidget(d)
        self.size_note = QLabel("")
        self.size_note.setProperty("bw_role", "muted")
        lay.addWidget(self.size_note)
        self.error = QLabel("")
        self.error.setStyleSheet("color: #e06c75;")
        lay.addWidget(self.error)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.group.buttonToggled.connect(lambda *_: self._note())
        self.tui = project.kind == "tui"
        if self.tui:        # a terminal UI form is a full-screen .tui form
            for b in self.group.buttons():
                b.setEnabled(b.presentation == "Window")
        self.taken = taken
        self.created: dict | None = None
        self._note()
        self.adjustSize()

    def presentation(self) -> str:
        return self.group.checkedButton().presentation

    def set_presentation(self, p: str) -> None:
        for b in self.group.buttons():
            if b.presentation == p:
                b.setChecked(True)

    def _main_doc(self):
        main = dict(self.project.forms()).get(self.project.main_form)
        try:
            return bloodcli.form_json(main) if main is not None and main.suffix == ".form" else None
        except Exception:  # noqa: BLE001
            return None

    def size(self) -> tuple[int, int]:
        from .. import targets as T
        from ..form_kinds import new_form_size
        try:
            device = T.device_of(T.load(self.project.root))
        except Exception:  # noqa: BLE001
            device = None
        return new_form_size(self.presentation(), device, self._main_doc())

    def _note(self) -> None:
        if getattr(self, "tui", False):
            self.size_note.setText("A terminal UI form (80 × 24 cells)")
            return
        w, h = self.size()
        self.size_note.setText(f"Size {w} × {h}" + ("  (sized for the project's device)" if self._mobile() else ""))

    def _mobile(self) -> bool:
        from .. import targets as T
        try:
            return T.is_mobile(T.load(self.project.root))
        except Exception:  # noqa: BLE001
            return False

    def _ok(self) -> None:
        name = self.name.text().strip()
        if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", name):
            self.error.setText("A CapWords name: a capital letter, then letters and digits (DetailsPage).")
            return
        if name in self.taken:
            self.error.setText(f"The project already has a form {name}.")
            return
        try:
            if self.tui:
                self.created = create_form(self.project.root, name)
            else:
                self.created = create_form(self.project.root, name, self.presentation(), self.size())
        except Exception as exc:  # noqa: BLE001
            self.error.setText(str(exc))
            return
        self.accept()


class FilterList(QDialog):
    """A Zed-like popup: a filter box over a list (forms list, command palette)."""

    def __init__(self, parent, title: str, placeholder: str, items: list[tuple[str, str, object]]):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.setObjectName("bw_filter_popup")
        self.setWindowTitle(title)
        self.items = items
        self.chosen = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        self.edit = QLineEdit()
        self.edit.setPlaceholderText(placeholder)
        self.list = QListWidget()
        self.list.setUniformItemSizes(True)
        lay.addWidget(self.edit)
        lay.addWidget(self.list)
        self.edit.textChanged.connect(self.refill)
        self.edit.returnPressed.connect(self.accept_current)
        self.list.itemActivated.connect(lambda *_: self.accept_current())
        self.edit.installEventFilter(self)
        self.refill("")
        self.resize(620, 420)
        if parent is not None:
            g = parent.geometry()
            self.move(g.x() + (g.width() - self.width()) // 2, g.y() + 80)

    @staticmethod
    def score(query: str, text: str) -> int | None:
        """Fuzzy subsequence score (lower is better), None = no match."""
        if not query:
            return 0
        q, t = query.lower(), text.lower()
        if q in t:
            return t.index(q)
        pos, gaps = 0, 0
        for ch in q:
            i = t.find(ch, pos)
            if i < 0:
                return None
            gaps += i - pos
            pos = i + 1
        return 100 + gaps

    def refill(self, text):
        self.list.clear()
        scored = []
        for label, detail, data in self.items:
            s = self.score(text, label)
            if s is not None:
                scored.append((s, label, detail, data))
        scored.sort(key=lambda x: (x[0], x[1]))
        for _, label, detail, data in scored[:300]:
            it = QListWidgetItem(f"{label}    {detail}" if detail else label)
            it.setData(Qt.UserRole, data)
            self.list.addItem(it)
        if self.list.count():
            self.list.setCurrentRow(0)

    def eventFilter(self, obj, ev):  # noqa: N802
        from qtpy.QtCore import QEvent
        if obj is self.edit and ev.type() == QEvent.KeyPress and ev.key() in (Qt.Key_Down, Qt.Key_Up):
            row = self.list.currentRow() + (1 if ev.key() == Qt.Key_Down else -1)
            if 0 <= row < self.list.count():
                self.list.setCurrentRow(row)
            return True
        return super().eventFilter(obj, ev)

    def accept_current(self):
        it = self.list.currentItem()
        if it is not None:
            self.chosen = it.data(Qt.UserRole)
            self.accept()


def collect_actions(main) -> list[tuple[str, str, QAction]]:
    """Every triggerable action in the menus (with its menu path) plus window actions."""
    out: list[tuple[str, str, QAction]] = []
    seen: set[int] = set()

    def clean(text: str) -> str:
        return re.sub(r"&(?!&)", "", text).replace("&&", "&").replace("...", "…").strip()

    def walk(menu: QMenu, path: str):
        try:
            menu.aboutToShow.emit()  # Spyder fills some menus lazily
        except Exception:
            pass
        for act in menu.actions():
            if act.isSeparator():
                continue
            sub = act.menu()
            if sub is not None:
                walk(sub, f"{path} › {clean(act.text())}" if path else clean(act.text()))
                continue
            if id(act) in seen or not act.text().strip():
                continue
            seen.add(id(act))
            label = f"{path}: {clean(act.text())}" if path else clean(act.text())
            out.append((label, act.shortcut().toString(QKeySequence.NativeText), act))

    for act in main.menuBar().actions():
        if act.menu() is not None and act.isVisible():   # not the hidden Spyder menus
            walk(act.menu(), clean(act.text()))
    for act in main.actions():
        if id(act) not in seen and act.text().strip():
            seen.add(id(act))
            out.append((f"Bloodwork: {clean(act.text())}", act.shortcut().toString(QKeySequence.NativeText), act))
    return out



# ---------------------------------------------------------------------------- plugin
class ShellPlugin(SpyderPluginV2):
    NAME = "bw_shell"
    REQUIRES = []
    OPTIONAL = [Plugins.MainMenu, Plugins.Toolbar, Plugins.Projects, Plugins.Editor, Plugins.Layout,
                Plugins.Preferences, "bw_designer", "bw_runner", "bw_inspector", "bw_debug",
                "bw_palette", "bw_terminal", "bw_agent", "bw_git"]
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Bloodwork"

    @staticmethod
    def get_description():
        return "Bloodwork commands: run, build, debug, form/unit toggle, forms list, projects, packaging."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.lightning-bolt")

    # ------------------------------------------------------------------ actions
    def on_initialize(self):
        self.project: BloodProject | None = None
        self.actions: dict[str, QAction] = {}
        specs = [
            # Delphi keys: F9 run (under the debugger when gdb is there, so breakpoints stop), Ctrl+Shift+F9 run
            # without it, Ctrl+F9 build, F5 toggle breakpoint, F7 / F8 / Shift+F8 step into / over / out, Ctrl+F2 reset
            ("run", "Run", "F9", "mdi6.play", self.run_f9),
            ("run_plain", "Run Without Debugging", "Ctrl+Shift+F9", "mdi6.play-outline", self.run),
            ("build", "Build", "Ctrl+F9", "mdi6.hammer", lambda: self._runner("build")),
            ("check", "Check", None, "mdi6.check-all", lambda: self._runner("check")),
            ("stop", "Program Reset", "Ctrl+F2", "mdi6.stop", self.stop),
            ("debug", "Debug / Continue", None, "mdi6.bug-play-outline", lambda: self._dbg("start_or_continue")),
            ("step_over", "Step Over", "F8", "mdi6.debug-step-over", lambda: self._dbg("step_over")),
            ("step_into", "Trace Into", "F7", "mdi6.debug-step-into", lambda: self._dbg("step_into")),
            ("step_out", "Run Until Return", "Shift+F8", "mdi6.debug-step-out", lambda: self._dbg("step_out")),
            ("pause_debug", "Pause", None, "mdi6.pause", lambda: self._dbg("pause")),
            ("stop_debug", "Stop debugging", None, "mdi6.stop-circle-outline", lambda: self._dbg("stop")),
            ("toggle_form_code", "Toggle Form/Unit", "F12", "mdi6.swap-horizontal", self.toggle_form_code),
            ("forms_list", "Forms…", "Shift+F12", "mdi6.view-list", self.forms_list),
            ("command_palette", "Command palette…", "Ctrl+Shift+P", "mdi6.console-line", self.command_palette),
            ("new_project", "Application…", "Ctrl+Shift+N", "mdi6.folder-plus-outline", self.new_project),
            ("open_project", "Open Project…", "Ctrl+F11", "mdi6.folder-open-outline", self.open_project_dialog),
            ("close_project", "Close Project", None, "mdi6.folder-remove-outline", lambda: self.close_project()),
            ("new_form", "Form", None, "mdi6.file-plus-outline", self.new_form),
            ("project_options", "Options…", "Ctrl+Shift+F11", "mdi6.cog-box", self.project_options),
            ("agent_files", "AI Agent Files (AGENTS.md, index, MCP)", None, "mdi6.robot-outline", self.agent_files),
            ("run_android", "Run on Android", None, "mdi6.cellphone-play", self.run_android),
            ("package_apk", "Package: Android APK (debug-signed)", None, "mdi6.android",
             lambda: self._runner("package_apk")),
            ("run_tests", "Run Tests", None, "mdi6.test-tube", lambda: self._runner("run_tests")),
            ("settings", "Options…", "Ctrl+,", "mdi6.cog", self.settings),
            ("about", "About Bloodwork…", None, "mdi6.information-outline", lambda: self.about(0)),
            ("licenses", "Third-party licenses", None, "mdi6.license", lambda: self.about(1)),
            ("toggle_left", "Toggle project panel", "Ctrl+B", "mdi6.dock-left", lambda: self.toggle_group("left")),
            ("toggle_bottom", "Toggle Panels", "Ctrl+J", "mdi6.dock-bottom", lambda: self.toggle_group("bottom")),
            ("toggle_right", "Toggle inspector panel", "Ctrl+Alt+B", "mdi6.dock-right",
             lambda: self.toggle_group("right")),
            ("reset_layout", "Reset Layout", None, "mdi6.view-dashboard-outline", self.reset_layout),
        ]
        for key, text, shortcut, ic, slot in specs:
            act = QAction(icon(ic), text, self.main)
            act.setObjectName(f"bw_{key}")
            if shortcut:
                act.setShortcut(QKeySequence(shortcut))
                act.setShortcutContext(Qt.ApplicationShortcut)
            act.triggered.connect(lambda checked=False, f=slot: f())
            self.main.addAction(act)
            self.actions[key] = act
        from ..ide_layout import install_panel_actions   # View > Panels: the hidden drawer (Output, Terminal...)
        install_panel_actions(self)

    @on_plugin_available(plugin=Plugins.Toolbar)
    def on_toolbar_available(self):
        tbp = self.get_plugin(Plugins.Toolbar)
        tbp.create_application_toolbar(TOOLBAR_ID, "Bloodwork")
        for key in ("new_project", "open_project", "new_form", "target", "run", "build", "stop", "debug",
                    "toggle_form_code", "forms_list"):
            if key == "target":
                tbp.add_item_to_application_toolbar(self._target_box(), toolbar_id=TOOLBAR_ID)
                continue
            act = self.actions[key]
            act.action_id = f"bw_{key}"
            sc = act.shortcut().toString()
            act.setToolTip(f"{act.text()} ({sc})" if sc else act.text())
            tbp.add_item_to_application_toolbar(act, toolbar_id=TOOLBAR_ID)

    def style_run_button(self) -> None:
        """Graphite mockup top bar: the menu bar is the one slim row: R logo, menus, breadcrumb, target
        selector and the filled accent Run button (theme.ide_qss); the old toolbars are hidden."""
        try:
            from qtpy.QtWidgets import QToolBar

            from ..spyder_patches import current_theme
            from ..theme import ZED, remap_qss
            theme = current_theme()
            # Spyder gives each application toolbar its own stylesheet built from QDarkStyle colours
            # before our palette remap: map those onto the theme too (Graphite toolbars).
            for bar in self.main.findChildren(QToolBar):
                css = bar.styleSheet()
                if css:
                    bar.setStyleSheet(remap_qss(css, theme) +
                                      f"\nQToolBar {{ background-color: {ZED[theme]['title_bar']}; }}")
            mb = self.main.menuBar()
            mb.setStyleSheet(remap_qss(mb.styleSheet(), theme) +
                             f"\nQMenuBar {{ background-color: {ZED[theme]['title_bar']}; }}")
            self._build_top_bar()
            w = getattr(self, "run_button", None)
            if w is not None:
                self.actions["run"].setIcon(icon("mdi6.play", color=ZED[theme]["accent_fg"]))
                w.style().unpolish(w)
                w.style().polish(w)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: run button style:", exc)

    def _build_top_bar(self) -> None:
        from qtpy.QtWidgets import QLabel, QToolButton
        mb = self.main.menuBar()
        if getattr(self, "top_right", None) is not None:
            return
        left = QWidget()
        lay = QHBoxLayout(left)
        lay.setContentsMargins(4, 0, 0, 0)
        mb.setCornerWidget(left, Qt.TopLeftCorner)
        right = _TopRight(mb)
        right.setObjectName("bw_top_right")
        QHBoxLayout(right)
        # the mock-up's top row: app mark · menus · tool island (Run) · Target · Ctrl+K search (ide_layout)
        self.crumb = QLabel("")         # the file path is in the window title and the editor's tabs
        self.crumb.setObjectName("bw_crumb")
        self.crumb.hide()
        self.run_button = None
        from ..ide_layout import build_top_row
        build_top_row(self, mb, right)
        mb.setCornerWidget(right, Qt.TopRightCorner)
        self.top_left, self.top_right = left, right
        left.show()
        right.show()
        right.fit()
        self._build_status()

    def _build_status(self) -> None:
        """Mockup status bar: rust-analyzer state, Ln/Col, UTF-8 on the left; Form · n controls and the
        theme name on the right (Spyder's own cursor / encoding widgets are moved, not copied)."""
        from qtpy.QtWidgets import QLabel
        sb = self.main.statusBar()
        self.status_ra = QLabel("")
        self.status_ra.setObjectName("bw_status_ra")
        self.status_ra.setTextFormat(Qt.RichText)
        sb.insertWidget(0, self.status_ra)
        pos = 1
        order = {"CursorPositionStatus": 0, "EncodingStatus": 1}
        for w in sorted((w for w in sb.findChildren(QWidget) if type(w).__name__ in order),
                        key=lambda w: order[type(w).__name__]):
            sb.removeWidget(w)
            sb.insertWidget(pos, w)
            w.show()
            pos += 1
        for w in sb.findChildren(QWidget):
            if type(w).__name__ in ("EOLStatus", "ReadWriteStatus"):
                w.setVisible(False)
        self.status_form = QLabel("")
        self.status_form.setObjectName("bw_status_form")
        self.status_theme = QLabel("")
        self.status_theme.setObjectName("bw_status_theme")
        self.status_theme.setTextFormat(Qt.RichText)
        sb.addPermanentWidget(self.status_form)
        sb.addPermanentWidget(self.status_theme)
        self._chrome_timer = QTimer(self.main)
        self._chrome_timer.setInterval(1500)
        self._chrome_timer.timeout.connect(self.refresh_chrome)
        self._chrome_timer.start()
        self.refresh_chrome()

    def _current_path(self) -> Path | None:
        """The file the centre shows: the designer's form when its pane is in front, else the editor's."""
        d = self._designer()
        dock = getattr(d, "dockwidget", None)
        s = d.session if d is not None else None
        if s is not None and s.path is not None and dock is not None and dock.isVisible() \
                and not dock.visibleRegion().isEmpty():
            return Path(s.path)
        ed = self.main.get_plugin(Plugins.Editor, error=False)
        try:
            f = ed.get_current_filename() if ed is not None else None
        except Exception:  # noqa: BLE001
            f = None
        if f:
            return Path(f)
        return Path(s.path) if s is not None and s.path is not None else None

    def refresh_chrome(self) -> None:
        """Breadcrumb, rust-analyzer state, control count and theme name (polled: cheap labels)."""
        try:
            from ..spyder_patches import current_theme
            from ..theme import ZED
            z = ZED[current_theme()]
            path = self._current_path()
            crumb = ""
            if path is not None:
                root = self.project.root if self.project is not None else None
                parts = [path.parent.name] if path.parent.name else []
                if root is not None:
                    try:
                        parts = [root.name] + list(path.parent.relative_to(root).parts)
                    except ValueError:
                        pass
                crumb = " / ".join(parts + [f"<b style='color:{z['text']}; font-weight:500'>{path.name}</b>"])
            elif self.project is not None:
                crumb = f"<b style='color:{z['text']}; font-weight:500'>{self.project.root.name}</b>"
            if getattr(self, "crumb", None) is not None and self.crumb.text() != crumb:
                self.crumb.setText(crumb)
            state = "idle"
            comp = self.main.get_plugin(Plugins.Completions, error=False)
            prov = comp.providers["lsp"]["instance"] if comp is not None and "lsp" in comp.providers else None
            client = (getattr(prov, "clients", {}) or {}).get("blood") if prov is not None else None
            if client is not None:
                state = "ready" if client.get("status") == getattr(prov, "RUNNING", "running") else "starting…"
            dot = z["ok"] if state == "ready" else z["text_muted"]
            self.status_ra.setText(f"<span style='color:{dot}'>●</span>&nbsp; LSP: Blood")
            self.status_ra.setToolTip(f"Blood language server: {state}")
            d = self._designer()
            sess = d.session if d is not None else None
            if sess is not None and hasattr(sess, "walk"):
                n = sum(1 for _ in sess.walk())
                self.status_form.setText(f"Form · {n} control{'s' if n != 1 else ''}")
            else:
                self.status_form.setText("")
            from ..ide_layout import refresh_status
            refresh_status(self)
            from ..theme_switch import status_text
            text = status_text(z)
            if self.status_theme.text() != text:
                self.status_theme.setText(text)
        except Exception as exc:  # noqa: BLE001
            if not getattr(self, "_chrome_warned", False):
                self._chrome_warned = True
                print("bloodwork: status/crumb:", exc)

    def on_mainwindow_visible(self):
        from spyder.config.manager import CONF
        self.style_run_button()
        try:   # clickable "Theme:" status item; Smooth themes' backdrop, motion and build pill
            from ..theme_switch import install as install_theme_chrome
            install_theme_chrome(self.main)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: theme chrome:", exc)
        try:   # the mock-up's chrome: status pills, designer header / device bar, drawer, Running card
            from ..ide_layout import install as install_layout
            install_layout(self)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: layout chrome:", exc)
        start = find_project(os.environ.get("BLOODWORK_OPEN") or CONF.get("bloodwork", "last_project", "") or None)
        if start is not None:
            os.environ["BLOODWORK_OPEN"] = str(start.root)
            self.project = start
            agent = self.get_plugin("bw_agent", error=False)
            if agent is not None:
                agent.set_project(start.root)
            git = self.get_plugin("bw_git", error=False)
            if git is not None:
                git.set_project(start.root)
            from ..branding import splash_step
            splash_step(f"Opening project {start.root.name}…", 0.97)
        self._ensure_blood_lsp(start.package if start else None)
        QTimer.singleShot(300, self._open_startup)
        self._take_over_projects_menu()
        if os.environ.get("BLOODWORK_TYPING_PROFILE"):   # diagnostics: per-key latency in the real IDE (typing_probe.py)
            from qtpy.QtWidgets import QApplication
            from .. import typing_probe
            sb = self.main.statusBar()
            typing_probe.install(QApplication.instance(), lambda msg: sb.showMessage(msg, 15000))
            sb.showMessage(f"Typing profile: type 300 keys in an editor; the report goes to {typing_probe.report_path()}",
                           15000)
        script = os.environ.get("BLOODWORK_SELFTEST")
        if script:  # diagnostics: run a script inside the IDE (tests/ide_selftest.py)
            QTimer.singleShot(int(os.environ.get("BLOODWORK_SELFTEST_DELAY", "5000")), lambda: self._run_selftest(script))

    def _ensure_blood_lsp(self, package: str | None = None) -> None:
        """``blood lsp`` as the language server of ``.blood`` files (Preferences > Completion and linting > Other
        languages shows the entry)."""
        try:
            comp = self.main.get_plugin(Plugins.Completions, error=False)
            prov = comp.providers["lsp"]["instance"] if comp is not None else None
            if prov is None:
                return
            from ..blood_lang import lsp_config
            want = lsp_config()          # Bloodwork: ``blood lsp`` for .blood files
            if prov.get_conf("blood", None) != want:
                prov.set_conf("blood", want)
                prov.update_lsp_configuration()
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not configure the Blood language server:", exc)

    def _take_over_projects_menu(self):
        """Projects > New / Open Project open Bloodwork's dialogs (the built-in ones create Spyder projects)."""
        projects = self.main.get_plugin(Plugins.Projects, error=False)
        if projects is None:
            return
        try:
            from spyder.plugins.projects.widgets.main_widget import ProjectsActions
            for aid, slot, text in ((ProjectsActions.NewProject, self.new_project, "New Project…"),
                                    (ProjectsActions.OpenProject, self.open_project_dialog, "Open Project…")):
                a = projects.get_widget().get_action(aid)
                try:
                    a.triggered.disconnect()
                except (TypeError, RuntimeError):
                    pass
                a.triggered.connect(lambda *_, s=slot: s())
                a.setText(text)
            from spyder.plugins.projects.widgets.main_widget import ProjectsMenuSubmenus
            widget = projects.get_widget()
            rm = getattr(widget, "recent_project_menu", None) or widget.get_menu(ProjectsMenuSubmenus.RecentProjects)
            try:
                rm.aboutToShow.disconnect()
            except (TypeError, RuntimeError):
                pass
            rm.aboutToShow.connect(lambda m=rm: self._fill_recent_menu(m))
            self._fill_recent_menu(rm)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: projects menu:", exc)

    # ------------------------------------------------------------------ menus
    # what a project needs day to day; Update Component Features (Run does it), AI Agent Files (the Agent pane's
    # Files), Size Forms for the Device (Project Options asks) and Contract Check stay in the Command palette
    PROJECT_MENU_KEYS = ("new_form", "project_options", "package_apk", "close_project")
    # Run (F9) runs on the toolbar's target (Desktop, Web, Android): no separate Run on … entries
    RUN_MENU_TOP = ("run", "build", "check", "run_tests", "stop", "debug", "step_over", "step_into", "step_out",
                    "pause_debug", "stop_debug")
    WINDOW_KEYS = ("toggle_form_code", "forms_list", "command_palette", "toggle_left", "toggle_bottom",
                   "toggle_right", "reset_layout")

    #: Delphi's menu bar: (title, [items]); an item is one of our action keys, ("spyder", text...) for the
    #: editor's own action found by its text, ("sub", title, [items]) for a submenu, or "-" for a separator.
    DELPHI_MENUS = [
        ("&File", [("sub", "New", ["new_project", "new_form"]), "open_project", "-",
                   ("spyder", "save"), ("spyder", "save all"), "-",
                   ("spyder", "close"), ("spyder", "close all"), "close_project", "-", ("spyder", "quit", "exit")]),
        ("&Edit", [("spyder", "undo"), ("spyder", "redo"), "-", ("spyder", "cut"), ("spyder", "copy"),
                   ("spyder", "paste"), "-", ("spyder", "select all")]),
        ("&Search", [("spyder", "find text"), ("spyder", "find next"), ("spyder", "find previous"),
                     ("spyder", "replace text"), "-", ("spyder", "search text in files", "find in files"), "-",
                     ("spyder", "go to line")]),
        ("&View", [("pane", "Structure", "bw_structure"), ("pane", "Project Manager", "explorer"),
                   ("pane", "Object Inspector", "bw_inspector"),
                   ("pane", "Component Palette", "bw_palette"), "-", "toggle_form_code", "forms_list", "goto_anything",
                   "-", ("sub", "Panels", ["panel_output", "panel_terminal", "panel_debug", "panel_find", "-",
                                           "hide_panels"]),
                   "-", ("theme",), "reset_layout"]),
        ("&Project", ["new_form", "-", "build", "check", "run_tests", "-",
                      ("sub", "Deploy", ["package_apk"]), "-", "project_options"]),
        ("&Run", ["run", "run_plain", "run_android", "-", "step_over", "step_into", "step_out", "pause_debug", "stop", "-",
                  ("spyder", "toggle breakpoint", "set/clear breakpoint")]),
        ("&Tools", ["settings"]),
        ("&Help", ["about"]),
    ]

    def _menus(self) -> None:
        """Delphi's menu bar (DELPHI_MENUS), built once Spyder's menus are filled: Spyder's own top-level
        menus are hidden; the editor actions we keep (Undo, Find, Save, ...) are found in them by their text.
        Idempotent: a second call rebuilds the same bar."""
        from qtpy.QtWidgets import QMenu
        bar = self.main.menuBar()
        spyder_acts = {}
        for top in bar.actions():
            m = top.menu()
            if m is None or getattr(m, "_bloodwork", False):
                continue

            def walk(menu):
                for act in menu.actions():
                    if act.menu() is not None:
                        walk(act.menu())
                    elif not act.isSeparator():
                        spyder_acts.setdefault(act.text().replace("&", "").replace("…", "").strip().lower(), act)
            walk(m)
            top.setVisible(False)
        for top in list(bar.actions()):           # our previous bar, if any
            if top.menu() is not None and getattr(top.menu(), "_bloodwork", False):
                bar.removeAction(top)

        def pane_action(title, plugin):
            p = self.main.get_plugin(plugin, error=False)
            act = QAction(title, self.main)
            act.triggered.connect(lambda _=False, p=p: p is not None and hasattr(p, "switch_to_plugin")
                                  and (p.toggle_view(True) if hasattr(p, "toggle_view") else None, p.switch_to_plugin()))
            return act

        def fill(menu, items):
            for it in items:
                if it == "-":
                    menu.addSeparator()
                elif isinstance(it, str):
                    if it in self.actions:
                        menu.addAction(self.actions[it])
                elif it[0] == "sub":
                    sub = menu.addMenu(it[1])
                    fill(sub, it[2])
                elif it[0] == "pane":
                    menu.addAction(pane_action(it[1], it[2]))
                elif it[0] == "theme":       # View > Theme (theme_switch.py)
                    from ..theme_switch import theme_menu
                    menu.addMenu(theme_menu(self.main, menu))
                elif it[0] == "spyder":
                    act = next((spyder_acts[t] for t in it[1:] if t in spyder_acts), None)
                    if act is not None:
                        menu.addAction(act)
            acts = menu.actions()     # no separator at the ends or twice in a row
            prev_sep = True
            for i, act in enumerate(acts):
                if act.isSeparator() and (prev_sep or i == len(acts) - 1):
                    menu.removeAction(act)
                    continue
                prev_sep = act.isSeparator()

        for title, items in self.DELPHI_MENUS:
            m = QMenu(title, bar)
            m._bloodwork = True
            fill(m, items)
            bar.addMenu(m)

    def _debrand(self) -> None:
        from .. import debrand
        debrand.cleanup(self.main)
        self._menus()

    # ------------------------------------------------------------------ start-up
    def _designer(self):
        return self.get_plugin("bw_designer", error=False)

    def _open_startup(self):
        from spyder.config.manager import CONF
        self._tune_layout()
        self.ensure_toolbars()
        QTimer.singleShot(2500, self.ensure_toolbars)
        self._debrand()
        self._hide_python_chrome()
        QTimer.singleShot(4000, self._debrand)   # some menus fill late
        QTimer.singleShot(4000, self._hide_python_chrome)
        target = os.environ.get("BLOODWORK_OPEN") or CONF.get("bloodwork", "last_project", "") or None
        if target and Path(target).exists():
            self.open_path(Path(target))
        else:
            self.apply_project_kind(None)
        self._startup_done = True
        from ..branding import startup_trace
        startup_trace("project open (startup done)")
        # the window is still off screen (spyder_patches.hold_window): settle the columns now, so it appears
        # in its final layout
        self._apply_proportions()
        from ..spyder_patches import reveal_window
        QTimer.singleShot(0, lambda: reveal_window(self.main, "startup"))

    def _rad_titles(self) -> None:
        """RAD Studio's tab names: the code editor is "Code" (beside "Design"), the file tree "Projects"."""
        for name, title in ((Plugins.Editor, "Code"), (Plugins.Explorer, "Projects")):
            p = self.main.get_plugin(name, error=False)
            dock = getattr(p, "dockwidget", None) if p is not None else None
            if dock is not None:
                dock.setWindowTitle(title)

    def _slim_panes(self) -> None:
        """Palette and Inspector have no pane actions: drop their empty toolbar rows (mockup headers)."""
        # the mock-up's panes have no toolbar rows: the designer's commands are in its header and device bar
        # (ide_layout), the Structure pane has none
        for name in ("bw_palette", "bw_inspector", "bw_structure", "bw_designer"):
            p = self.main.get_plugin(name, error=False)
            w = p.get_widget() if p is not None else None
            for tb in (getattr(w, "_main_toolbar", None), getattr(w, "_corner_toolbar", None)):
                if tb is not None:
                    tb.setVisible(False)

    def ensure_toolbars(self) -> None:
        """The mockup has one slim top bar (the menu bar with Run, see style_run_button): the main
        window's toolbars (Spyder's and Bloodwork's) stay hidden; every action is in a menu
        (File, Project, Run, View), and View › Toolbars brings a toolbar back."""
        from qtpy.QtWidgets import QToolBar
        for t in self.main.findChildren(QToolBar):
            if t.objectName() == "bloodwork_toolbar":
                continue
            if t.parentWidget() is self.main and self.main.toolBarArea(t) != Qt.NoToolBarArea:
                t.setVisible(False)
                t.toggleViewAction().setChecked(False)
        self._slim_panes()
        self._build_rad_toolbar()
        self._rad_titles()

    def _build_rad_toolbar(self) -> None:
        """RAD Studio's toolbars in one row under the menus: Standard (new, open, save, save all), Debug (run,
        run without debugging, pause, stop, step into / over / out) and the target platform; docked tabs at the
        bottom of their panes (Projects | ..., Code | Design, Messages ...)."""
        from qtpy.QtWidgets import QLabel, QTabWidget, QToolBar
        if getattr(self, "rad_toolbar", None) is not None:
            return
        tb = QToolBar("Bloodwork", self.main)
        tb.setObjectName("bloodwork_toolbar")
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        tb.setToolButtonStyle(Qt.ToolButtonIconOnly)

        def add(names):
            for n in names:
                a = self.actions.get(n)
                if a is not None:
                    tb.addAction(a)
        spy = {}
        for a in self.main.findChildren(QAction):
            spy.setdefault(a.text().replace("&", "").replace("…", "").strip().lower(), a)
        add(["new_project", "open_project"])
        for t in ("save", "save all"):
            if t in spy:
                tb.addAction(spy[t])
        tb.addSeparator()
        add(["run", "run_plain", "pause_debug", "stop"])
        if "run" in self.actions:
            self.actions["run"].setIcon(icon("mdi6.play", color="#4cbb5c"))         # RAD's green Run
        tb.addSeparator()
        add(["step_into", "step_over", "step_out"])
        tb.addSeparator()
        lab = QLabel("  Target  ")
        lab.setObjectName("bloodwork_target_label")
        tb.addWidget(lab)
        tb.addWidget(self._target_box())
        self.main.addToolBar(Qt.TopToolBarArea, tb)
        # the mock-up's top row carries these buttons (ide_layout.ToolIsland): the RAD toolbar stays for
        # View > Toolbars only
        from spyder.config.manager import CONF
        tb.setVisible(bool(CONF.get("bloodwork", "classic_toolbar", False)))
        self.rad_toolbar = tb
        self.main.setTabPosition(Qt.AllDockWidgetAreas, QTabWidget.North)

    #: the mock-up's columns at 1920 px: Structure / Project, the designer (the larger share), the code
    #: editor, the Object Inspector (fractions of the window; the first and last keep a minimum width)
    COLUMNS = (0.125, 0.40, 0.32, 0.155)

    def _apply_proportions(self) -> None:
        """The mock-up's columns: Structure / Project ~12.5 %, designer ~40 %, code ~32 %, Inspector ~15.5 %
        (designer and code share what the side columns leave 56 : 44); Structure over Project 50 / 50; the
        palette bar keeps its own height."""
        def dock(name):
            p = self.main.get_plugin(name, error=False)
            d = p.dockwidget if p is not None else None
            return d if d is not None and d.isVisible() else None
        left, struct = dock(Plugins.Explorer), dock("bw_structure")
        centre, code, right = dock("bw_designer"), dock(Plugins.Editor), dock("bw_inspector")
        W, H = self.main.width(), self.main.height()
        fl, fd, fc, fr = self.COLUMNS
        try:
            side = struct or left
            cols = [d for d in (side, centre, code, right) if d is not None]
            want = {id(side): max(220, int(W * fl)), id(right): max(290, int(W * fr))}
            rest = W - sum(want.get(id(d), 0) for d in cols)
            share = {id(centre): fd, id(code): fc}
            mids = [d for d in cols if id(d) not in want]
            total = sum(share.get(id(d), 1.0) for d in mids) or 1.0
            sizes = [want.get(id(d), int(rest * share.get(id(d), 1.0) / total)) for d in cols]
            if len(cols) > 1:
                self.main.resizeDocks(cols, sizes, Qt.Horizontal)
            if struct and left:
                self.main.resizeDocks([struct, left], [int(H * .5), int(H * .5)], Qt.Vertical)
        except Exception:  # noqa: BLE001
            pass

    def _hide_python_chrome(self) -> None:
        """A Blood IDE: no Python interpreter / conda status in the status bar, no Consoles menu."""
        try:
            from qtpy.QtWidgets import QWidget
            for w in self.main.statusBar().findChildren(QWidget):
                name = type(w).__name__
                if name in ("InterpreterStatus", "PythonEnvironmentStatus", "MatplotlibStatus", "InAppAppealStatus") or "Interpreter" in name:
                    # the console's widgets show themselves again whenever a console connects ("custom: .venv
                    # (Python 3.12)"): hidden for good
                    w.setVisible(False)
                    w.show = lambda *a: None
                    w.setVisible = lambda *a, _w=w: QWidget.setVisible(_w, False)
            for a in self.main.menuBar().actions():
                if a.text().replace("&", "").strip() == "Consoles":
                    a.setVisible(False)
                # Spyder's own project commands: Close Bloodwork Project closes; Delete Project would delete the folder
                m = a.menu()
                if m is not None and a.text().replace("&", "").strip() == "Project":
                    for x in m.actions():
                        if x.text().replace("&", "").strip() in ("Close Project", "Delete Project"):
                            x.setVisible(False)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: status bar:", exc)
        # the Files pane: no Python file / package, IPython console, Run or notebook conversion
        try:
            from spyder.plugins.explorer.widgets.explorer import DirViewActions as D
            tree = self.main.get_plugin(Plugins.Explorer, error=False).get_widget().treewidget
            for name in (D.NewModule, D.NewPackage, D.OpenInterpreter, D.Run, D.ConvertNotebook):
                try:
                    tree.get_action(name).setVisible(False)
                except Exception:  # noqa: BLE001
                    pass
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: files pane:", exc)

    def _tune_layout(self):
        from spyder.config.manager import CONF
        for ms in (600, 3000):
            QTimer.singleShot(ms, self._apply_proportions)
        if CONF.get("bloodwork", "layout_tuned", False):
            return
        for name in (Plugins.OutlineExplorer, Plugins.Help, Plugins.OnlineHelp, Plugins.Console, Plugins.IPythonConsole, Plugins.History,
                     Plugins.VariableExplorer, Plugins.Plots, Plugins.Debugger, Plugins.Profiler, Plugins.Pylint):
            try:
                p = self.main.get_plugin(name, error=False)
                if p is not None and hasattr(p, "toggle_view") and getattr(p, "dockwidget", None) is not None:
                    p.toggle_view(False)
                    p.dockwidget.hide()
            except Exception:  # noqa: BLE001
                pass
        CONF.set("bloodwork", "layout_tuned", True)

    GROUPS = {
        "left": ["bw_structure", Plugins.Explorer, "bw_git"],
        "bottom": ["bw_runner", "bw_debug", "bw_terminal", Plugins.Find],   # the drawer (hidden by default)
        "right": ["bw_inspector", "bw_agent"],
    }

    def toggle_group(self, group: str, show: bool | None = None) -> None:
        if not hasattr(self, "_hidden"):
            self._hidden = {}
        docks = [p.dockwidget for p in (self.main.get_plugin(n, error=False) for n in self.GROUPS[group])
                 if p is not None and getattr(p, "dockwidget", None) is not None]
        visible = [d for d in docks if d.isVisible()]
        if show is None:
            show = not visible
        if not show and visible:
            self._hidden[group] = visible
            for d in visible:
                d.hide()
        elif show:
            for d in self._hidden.pop(group, docks[:1]):
                d.show()

    def reset_layout(self) -> None:
        from spyder.config.manager import CONF
        from spyder.plugins.layout.layouts import DefaultLayouts
        layout = self.main.get_plugin(Plugins.Layout, error=False)
        if layout is None:
            return
        layout.quick_layout_switch(DefaultLayouts.SpyderLayout)
        CONF.set("bloodwork", "layout_tuned", False)
        self.ensure_toolbars()
        self._tune_layout()

    def _run_selftest(self, script: str) -> None:
        import traceback
        ns = {"main": self.main, "plugin": lambda n: self.main.get_plugin(n, error=False), "shell": self}
        try:
            exec(compile(Path(script).read_text(), script, "exec"), ns)
        except Exception:  # noqa: BLE001
            traceback.print_exc()

    # ------------------------------------------------------------------ projects
    def workspace_root(self) -> Path:
        from ..paths import ide_root
        return self.project.workspace() if self.project is not None else ide_root()

    def open_path(self, p: Path) -> None:
        designer = self._designer()
        editor = self.get_plugin(Plugins.Editor, error=False)
        p = p.resolve()
        proj = find_project(p if p.is_dir() else p.parent)
        if p.is_dir():
            if proj is None:
                QMessageBox.information(self.main, "Bloodwork", f"{p} is not a Blood project (no package.blood).")
                return
            self.open_project(proj.root)
            return
        if proj is not None and (self.project is None or self.project.root != proj.root):
            self.open_project(proj.root)
        if p.suffix in (".form", ".tui") and designer is not None:
            designer.open_form(p)
        elif editor is not None:
            editor.load(str(p))

    def open_project(self, root: Path) -> None:
        """Every form as a designer tab and every form's unit (.blood) in the editor, main form current;
        the project folder becomes the workspace (project tree, language server root)."""
        proj = find_project(root)
        if proj is None:
            return
        designer = self._designer()
        editor = self.get_plugin(Plugins.Editor, error=False)
        if self.project is not None and self.project.root != proj.root:
            self._end_debug()
            if designer is not None:
                designer.close_all_forms()
            if editor is not None:
                try:
                    editor.get_widget().close_all_files()
                except Exception:  # noqa: BLE001
                    pass
        self.project = proj
        os.environ["BLOODWORK_OPEN"] = str(proj.root)
        sock = os.environ.get("BLOODWORK_DEBUG_SOCKET")
        if sock:
            # agents started outside the IDE find its live debugger through this file (debug/agent_bridge.py)
            try:
                (proj.root / ".bloodwork").mkdir(exist_ok=True)
                (proj.root / ".bloodwork" / "debug-socket").write_text(sock + "\n", encoding="utf-8")
            except OSError:
                pass
        self._show_folder(proj.root)
        # Spyder restores its own start folder (home) a moment after startup: show the project again after it,
        # so the Files pane is the project, like Delphi's Project Manager
        for ms in (1500, 4000):
            QTimer.singleShot(ms, lambda r=proj.root: self.project is not None and self.project.root == r and self._show_folder(r))
        forms = [f for _, f in proj.forms() if f.exists()]
        if editor is not None:
            units = [f.with_name(f.name.rsplit(".", 1)[0] + ".blood") for f in forms]
            if not forms:
                # a Blood program without forms (a console app, a library): its main file, else its sources
                from ..project import blood_source_dirs
                srcs = [f for d in blood_source_dirs(proj.root) for f in sorted(d.glob("*.blood"))
                        if f.is_file() and not f.name.startswith(".")
                        and not f.name.endswith(".gen.blood") and f.name != "package.blood"]
                mains = [f for f in srcs if "fn main(" in f.read_text(encoding="utf-8", errors="replace")]
                units = (mains + [f for f in srcs if f not in mains])[:6] or [proj.root / "package.blood"]
            files = [str(u) for u in units if u.exists()]
            try:
                for f in files:
                    editor.load(f)
                if files:
                    editor.load(files[0])
            except Exception as exc:  # noqa: BLE001
                print("bloodwork: could not open", files, exc)
        if designer is not None and forms:
            designer.open_project_forms(forms)
        # no forms (a console program, a library, any Blood package): an editor IDE, no palette or designer
        self._forms_ui(bool(forms) or proj.kind != "blood")
        runner = self.get_plugin("bw_runner", error=False)
        if runner is not None:
            runner.set_project(proj)
        agent = self.get_plugin("bw_agent", error=False)
        if agent is not None:
            agent.set_project(proj.root)
        git = self.get_plugin("bw_git", error=False)
        if git is not None:
            git.set_project(proj.root)
        try:
            from spyder.config.manager import CONF
            CONF.set("bloodwork", "last_project", str(proj.root))
            recent = [p for p in CONF.get("bloodwork", "recent_projects", []) if p != str(proj.root)]
            CONF.set("bloodwork", "recent_projects", [str(proj.root)] + recent[:self.MAX_RECENT - 1])
        except Exception:  # noqa: BLE001
            pass
        self.apply_project_kind(proj.kind)
        self._ensure_blood_lsp(proj.package)
        try:
            self.main.setWindowTitle(f"{proj.package} — Bloodwork")
        except Exception:  # noqa: BLE001
            pass

    def _show_folder(self, root: Path) -> None:
        """The project folder in the Files pane and as the working directory. No Spyder workspace is
        opened: it would write its settings folder (.spyproject) into the user's project."""
        projects = self.get_plugin(Plugins.Projects, error=False)
        try:
            if projects is not None and projects.get_active_project_path():
                projects.close_project()
        except Exception:  # noqa: BLE001
            pass
        try:
            wd = self.main.get_plugin(Plugins.WorkingDirectory, error=False)
            if wd is not None:
                wd.chdir(str(root))
            ex = self.main.get_plugin(Plugins.Explorer, error=False)
            if ex is not None:
                if hasattr(ex, "chdir"):
                    ex.chdir(str(root))
                ex.switch_to_plugin(force_focus=False)
                if (Path(root) / "package.blood").is_file():
                    # Delphi's Project Manager: the package file, your sources and forms (gen/ holds the generated
                    # code, .bloodwork/ the builds; other files are hidden, not greyed)
                    tree = ex.get_widget().treewidget
                    tree.filter_on = True
                    tree.fsmodel.setNameFilterDisables(False)
                    tree.fsmodel.setNameFilters(["*.blood", "*.form"])
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not show the project folder:", exc)

    def apply_project_kind(self, kind: str | None) -> None:
        """The palette follows the project's kind; console projects have no designer."""
        pal = self.main.get_plugin("bw_palette", error=False)
        if pal is not None:
            if kind == "blood" and self.project is not None:
                from .. import bloodgen_tui
                if bloodgen_tui.is_tui_project(self.project.root):
                    kind = "tui"          # a terminal app: the TUI page (its forms are kind Tui)
            pal.widget.set_kind("forms" if kind in (None, "", "blood") else kind)
        for key in ("new_form",):
            self.actions[key].setEnabled(kind in ("forms", "tui", "blood"))
        self.refresh_targets()

    def _forms_ui(self, on: bool) -> None:
        """Palette and Object Inspector for projects with forms; without forms the code editor has the room."""
        for name in ("bw_palette", "bw_inspector", "bw_structure", "bw_designer"):
            p = self.main.get_plugin(name, error=False)
            try:
                if p is not None and hasattr(p, "toggle_view"):
                    p.toggle_view(on)
            except Exception as exc:  # noqa: BLE001
                print("bloodwork: pane", name, exc)
        if not on:
            ed = self.get_plugin(Plugins.Editor, error=False)
            try:
                if ed is not None:
                    ed.switch_to_plugin()
            except Exception:  # noqa: BLE001
                pass

    def _end_debug(self) -> None:
        """A debug session of the project being closed or replaced ends with it."""
        dbg = self.get_plugin("bw_debug", error=False)
        if dbg is not None and getattr(dbg, "session", None) is not None:
            dbg.end_session()

    def close_project(self) -> None:
        self._end_debug()
        designer = self._designer()
        if designer is not None:
            designer.close_all_forms()
        editor = self.get_plugin(Plugins.Editor, error=False)
        if editor is not None:
            try:
                editor.get_widget().close_all_files()
            except Exception:  # noqa: BLE001
                pass
        self.project = None
        os.environ.pop("BLOODWORK_OPEN", None)
        runner = self.get_plugin("bw_runner", error=False)
        if runner is not None:
            runner.set_project(None)
        agent = self.get_plugin("bw_agent", error=False)
        if agent is not None:
            agent.set_project(None)
        git = self.get_plugin("bw_git", error=False)
        if git is not None:
            git.set_project(None)
        try:
            from spyder.config.manager import CONF
            CONF.set("bloodwork", "last_project", "")
        except Exception:  # noqa: BLE001
            pass
        self.apply_project_kind(None)
        # nothing of the closed project stays on screen: Files pane, working directory, title, LSP
        try:
            wd = self.main.get_plugin(Plugins.WorkingDirectory, error=False)
            if wd is not None:
                wd.chdir(str(self.workspace_root()))
            ex = self.main.get_plugin(Plugins.Explorer, error=False)
            if ex is not None and hasattr(ex, "chdir"):
                ex.chdir(str(self.workspace_root()))
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not reset the folder after closing:", exc)
        self._ensure_blood_lsp(None)
        try:
            self.main.setWindowTitle("Bloodwork")
        except Exception:  # noqa: BLE001
            pass

    MAX_RECENT = 10

    def _fill_recent_menu(self, menu) -> None:
        """Projects > Recent Projects lists Bloodwork projects (Spyder's own list holds Spyder workspaces,
        which Bloodwork never opens) and opens them with Bloodwork's open_project."""
        from spyder.config.manager import CONF
        menu.clear()
        recent = [p for p in CONF.get("bloodwork", "recent_projects", []) if (Path(p) / "package.blood").is_file()]
        for p in recent:
            act = menu.addAction(f"{Path(p).name}   —   {p}")
            act.triggered.connect(lambda *_, r=p: self.open_project(Path(r)))
        if not recent:
            act = menu.addAction("No recent projects")
            act.setEnabled(False)
            return
        menu.addSeparator()
        clear = menu.addAction("Clear this list")
        clear.triggered.connect(lambda *_: CONF.set("bloodwork", "recent_projects", []))

    def new_project(self):
        dlg = NewProjectDialog(self.main, self.workspace_root())
        if (dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()) and dlg.created:
            try:
                from .. import agent_files as AF
                AF.write_all(dlg.created["dir"])     # agent memory files from the start
            except Exception as exc:  # noqa: BLE001 - a project without them still works
                print("bloodwork: agent files:", exc)
            self.open_project(Path(dlg.created["dir"]))

    def open_project_dialog(self):
        from ..paths import projects_dir
        start = str(projects_dir())
        f, _ = QFileDialog.getOpenFileName(self.main, "Open Project", start,
                                           "Blood package (package.blood *.form);;All files (*)")
        if f:
            self.open_path(Path(f))

    def new_form(self, name: str | None = None, presentation: str | None = None) -> dict | None:
        """Project > New Form: name + Window / Page / Sheet / Dialog. ``name`` and
        ``presentation`` given (self-tests): no dialog."""
        if self.project is None:
            QMessageBox.information(self.main, "New Form", "Open a project first.")
            return None
        dlg = NewFormDialog(self.main, self.project)
        if name is not None:
            dlg.name.setText(name)
            dlg.set_presentation(presentation or "Window")
            dlg._ok()
            if dlg.created is None:
                QMessageBox.warning(self.main, "New Form", dlg.error.text())
                return None
        else:
            self.new_form_dialog = dlg      # the GUI self-test fills it in
            ok = dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()
            self.new_form_dialog = None
            if not ok or dlg.created is None:
                return None
        r = dlg.created
        self.project = find_project(self.project.root)
        d = self._designer()
        if d is not None:
            d.open_form(r["file"])
        return r

    def fit_forms_to_device(self, confirm: bool = True) -> list:
        """Project > Size Forms for the Device: the main form, pages and sheets of a mobile project
        take the device's size (Project Options > Device); asks first, one undo step per form."""
        from .. import targets as T
        if self.project is None:
            return []
        cfg = T.load(self.project.root)
        device = T.device_of(cfg)
        if device is None:
            QMessageBox.information(self.main, "Size forms for the device",
                                    "This project does not build for Android: turn Android on in Project Options "
                                    "and pick the device there.")
            return []
        d = self._designer()
        if d is None:
            return []
        plan = d.fit_forms_to_device(self.project.root, device, confirm=confirm)
        if not plan and confirm and not d.plan_device_fit(self.project.root, device):
            QMessageBox.information(self.main, "Size forms for the device",
                                    f"Every form already fits {device.label}.")
        return plan

    def agent_files(self) -> list[str] | None:
        """Project > AI Agent Files: AGENTS.md, CLAUDE.md, .mcp.json, .agent/ (agent_files.py,
        so any agent CLI can continue this project from its folder."""
        if self.project is None:
            return None
        from .. import agent_files as AF
        try:
            changed = AF.write_all(self.project.root)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self.main, "AI agent files", str(exc))
            return None
        msg = ("Written: " + ", ".join(changed)) if changed else "Every agent file is up to date."
        QMessageBox.information(self.main, "AI agent files",
                                f"{msg}\n\nStart an agent (Claude Code, Codex, Gemini CLI, OpenCode…) in "
                                f"{self.project.root}; it reads AGENTS.md first and can use the `bloodwork` tools "
                                "or the MCP server in .mcp.json.")
        return changed

    def forms_list(self):
        if self.project is None:
            return
        self.project = find_project(self.project.root)
        from ..form_kinds import presentation_in_file
        items = [(name, str(f.relative_to(self.project.root)) + ("  (main)" if name == self.project.main_form else "")
                  + (f"  · {presentation_in_file(f)}" if f.suffix == ".form" else ""),
                  str(f)) for name, f in self.project.forms()]
        dlg = FilterList(self.main, "Forms", "Form to open (Shift+F12)", items)
        if (dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()) and dlg.chosen:
            d = self._designer()
            if d is not None:
                d.open_form(dlg.chosen)

    def command_palette(self):
        acts = [(label, sc, act) for label, sc, act in collect_actions(self.main) if act.isEnabled()]
        dlg = FilterList(self.main, "Command palette", "Type a command…", acts)
        if (dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()) and dlg.chosen is not None:
            QTimer.singleShot(0, dlg.chosen.trigger)

    # ------------------------------------------------------------------ commands
    def _is_blood(self) -> bool:
        from ..blood_android import is_blood
        return self.project is not None and is_blood(self.project.root)

    def _runner(self, what: str, arg: str | None = None):
        runner = self.get_plugin("bw_runner", error=False)
        if runner is None:
            return None
        if self.project is not None:
            runner.set_project(self.project)
        if what == "package":
            return runner.package(arg)
        if what == "package_apk":
            return runner.package_android()
        if what == "run_tests":
            return runner.run_tests()
        return runner.build(what)

    def run(self):
        t = getattr(self, "_blood_target", "desktop") if self._is_blood() else "desktop"
        if t == "android":
            return self.run_android()
        if t == "emulator":
            return self.run_android_emulator()
        if t in ("windows", "macos"):
            return self._desktop_bundle("windows-x64" if t == "windows" else "macos-arm64")
        if t == "web":
            return self._web_run()
        runner = self.get_plugin("bw_runner", error=False)
        if runner is not None:
            if self.project is not None:
                runner.set_project(self.project)
            return runner.run()
        return False

    def _web_run(self) -> bool:
        """Web: the app (or the form) as WebAssembly with Blood's browser host, served on localhost and opened in
        the browser (Bloodcell's tools/web/build-web.sh)."""
        import re
        import subprocess
        runner = self.get_plugin("bw_runner", error=False)
        if runner is None or self.project is None or runner.is_running():
            return False
        from .. import bloodcli, bloodgen_web
        root = self.project.root
        blood_dir, site = root / ".bloodwork/web/blood", root / ".bloodwork/web/site"
        try:
            form = root / "main_form.form"
            if form.is_file():
                bloodgen_web.generate_form(form, bloodcli.form_json(form), blood_dir)
            else:
                from ..blood_android import _app_type
                bloodgen_web.generate_app(root, _app_type(root) or "App", blood_dir)
        except Exception as exc:  # noqa: BLE001
            runner.get_widget().append(f"Web: {exc}\n", "bad")
            return False
        from ..paths import bloodcell_home
        script = bloodcell_home() / "tools/web/build-web.sh"
        env = dict(bloodcli.blood_env(), BLOOD=bloodcli.blood_path(), CELL_WEB_DIR=str(blood_dir), CELL_OUT=str(site), CELL_ASSETS=str(root / "assets"),
                   CELL_TITLE=self.project.package)

        def serve(code):
            if code != 0:
                return
            port = 8765
            if getattr(self, "_web_server", None) is None:
                self._web_server = subprocess.Popen(["python3", "-m", "http.server", str(port), "--bind", "127.0.0.1"],
                                                    cwd=site, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            url = f"http://127.0.0.1:{port}/index.html"
            runner.get_widget().append(f"web: {url}\n", "ok")
            from qtpy.QtCore import QUrl
            from qtpy.QtGui import QDesktopServices
            QDesktopServices.openUrl(QUrl(url))
        runner._start("web build", "sh", [str(script)], root, env, after=serve)
        return True

    def _desktop_bundle(self, triple: str) -> bool:
        """Windows / macOS: Blood compiles the app here to a bundle that finishes on that machine with clang
        (Bloodcell's tools/desktop/build-bundle.sh)."""
        runner = self.get_plugin("bw_runner", error=False)
        if runner is None or self.project is None or runner.is_running():
            return False
        from .. import bloodcli
        from ..paths import bloodcell_home
        script = bloodcell_home() / "tools/desktop/build-bundle.sh"
        root = self.project.root
        out = root / ".bloodwork" / "dist" / f"{self.project.package}-{triple}"
        runner._start(f"{triple} bundle", "sh", [str(script), str(root), triple, str(out)], root,
                      dict(bloodcli.blood_env(), BLOOD=bloodcli.blood_path()),
                      after=lambda code: code == 0 and runner.get_widget().append(
                          f"bundle ready in {root / '.bloodwork/dist'}: copy it to the {triple.split('-')[0]} machine "
                          f"and run bootstrap there (see README.txt)\n", "ok"))
        return True

    def run_f9(self):
        """Delphi's F9: continue when stopped at a breakpoint; else run under the debugger (gdb), so the editor's
        breakpoints stop the app; without gdb, a plain run."""
        dbg = self.get_plugin("bw_debug", error=False)
        if dbg is not None and (getattr(dbg, "paused", False) or getattr(dbg, "active", False)):
            return dbg.start_or_continue()
        if self._is_blood() and getattr(self, "_blood_target", "desktop") in ("android", "emulator", "windows", "macos", "web"):
            return self.run()                  # the phone (APK), or a Windows / macOS bundle
        try:
            from .debug import gdb_version
            ok = (gdb_version() or (0, 0)) >= (14, 0)
        except Exception:  # noqa: BLE001
            ok = False
        if dbg is not None and ok and self.project is not None:
            return dbg.start_or_continue()
        return self.run()

    def stop(self):
        runner = self.get_plugin("bw_runner", error=False)
        if runner is not None:
            runner.stop()
        self._dbg("stop")

    def _dbg(self, what: str):
        dbg = self.get_plugin("bw_debug", error=False)
        if dbg is None:
            return None
        fn = getattr(dbg, what, None)
        return fn() if fn is not None else None

    def toggle_form_code(self):
        d = self._designer()
        if d is not None:
            d.toggle_form_code()

    # ------------------------------------------------------------------ targets
    TARGET_LABELS = {"desktop": "Desktop · " + {"linux": "Linux", "darwin": "macOS", "win32": "Windows"}.get(
        __import__("sys").platform, "Desktop"), "android": "Android", "emulator": "Android emulator", "web": "Web (browser)", "ios": "iOS (builds on a Mac)"}

    def _target_box(self):
        """The toolbar's target selector: which target Run (F9) and Build (Ctrl+F9) use."""
        from qtpy.QtWidgets import QComboBox
        box = QComboBox(self.main)
        box.setObjectName("bw_target_box")
        box.ID = "bw_target_box"
        box.setToolTip("Target: what Run (F9) and Build (Ctrl+F9) build for. Project > Project Options picks "
                       "the project's targets.")
        box.setMinimumContentsLength(12)
        box.activated.connect(lambda i: self.set_target(box.itemData(i)))
        self.target_box = box
        self.refresh_targets()
        return box

    def refresh_targets(self) -> None:
        box = getattr(self, "target_box", None)
        if box is None:
            return
        from .. import targets as T
        box.blockSignals(True)
        box.clear()
        cfg = None
        if self.project is not None:
            try:
                cfg = T.load(self.project.root)
            except Exception:  # noqa: BLE001
                cfg = None
        if self.project is not None and self._is_blood():
            # Blood packages: Linux and Android build here; the other targets need their toolchains (wasm-ld,
            # the Windows SDK, a Mac) and show greyed until then
            for key, label, ok in (("desktop", self.TARGET_LABELS["desktop"], True), ("android", "Android", True),
                                   ("emulator", "Android emulator", True), ("web", "Web (WebAssembly)", True),
                                   ("windows", "Windows (bundle: finish on Windows)", True),
                                   ("macos", "macOS (bundle: finish on a Mac)", True), ("ios", "iOS · needs a Mac", False)):
                box.addItem(label, key)
                if not ok:
                    box.model().item(box.count() - 1).setEnabled(False)
            box.setEnabled(True)
            active = getattr(self, "_blood_target", "desktop")
        elif cfg is None or self.project.kind != "forms":
            box.addItem(self.TARGET_LABELS["desktop"], "desktop")
            box.setEnabled(self.project is not None)
            active = "desktop"
        else:
            for t in cfg.enabled:
                box.addItem(self.TARGET_LABELS[t], t)
            box.addItem(self.TARGET_LABELS["ios"], "ios")
            model = box.model()
            model.item(box.count() - 1).setEnabled(False)
            box.setEnabled(True)
            active = cfg.active
        i = box.findData(active)
        box.setCurrentIndex(max(0, i))
        box.blockSignals(False)
        run = self.actions["run"]
        run.setText({"android": "Run (Android)", "emulator": "Run (Emulator)", "web": "Run (Browser)"}.get(active, "Run"))
        run.setToolTip(f"{run.text()} (F9)")
        self.actions["run_android"].setEnabled((cfg is not None and "android" in cfg.enabled) or self._is_blood())
        self.actions["package_apk"].setEnabled((cfg is not None and "android" in cfg.enabled) or self._is_blood())
        self.actions["project_options"].setEnabled(self.project is not None and self.project.kind in ("forms", "blood"))
        self.actions["agent_files"].setEnabled(self.project is not None)
        ts = getattr(self, "target_switch", None)
        if ts is not None:
            ts.sync()

    def set_target(self, target: str) -> None:
        from .. import targets as T
        if self.project is None or target not in ("desktop", "android", "emulator", "web", "windows", "macos"):
            return
        if self._is_blood():
            self._blood_target = target
            self.refresh_targets()
            return
        if target == "emulator":       # Blood packages only
            return
        T.set_active(self.project.root, target)
        self.project = find_project(self.project.root)
        runner = self.get_plugin("bw_runner", error=False)
        if runner is not None:
            runner.set_project(self.project)
        self.refresh_targets()

    def project_options(self) -> bool:
        from ..project_options import ProjectOptionsDialog
        if self.project is None:
            QMessageBox.information(self.main, "Project Options", "Open a project first.")
            return False
        from .. import targets as T
        before = T.device_of(T.load(self.project.root))
        dlg = ProjectOptionsDialog(self.main, self.project.root)
        self.options_dialog = dlg     # the GUI self-test fills it in
        ok = dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()
        self.options_dialog = None
        if ok:
            after = T.device_of(T.load(self.project.root))
            if after is not None and after != before:
                # Stage F1: the forms follow the device (asks first; one undo step per form).
                QTimer.singleShot(0, lambda: self.fit_forms_to_device(confirm=True))
            self.project = find_project(self.project.root)
            runner = self.get_plugin("bw_runner", error=False)
            if runner is not None:
                runner.set_project(self.project)
            self.refresh_targets()
            d = self._designer()
            if d is not None:
                d.refresh_previews()
        return bool(ok)

    def run_android_emulator(self):
        runner = self.get_plugin("bw_runner", error=False)
        if runner is None or self.project is None:
            return False
        runner.set_project(self.project)
        if runner.is_running():
            runner.stop()
        return runner.run_android_emulator()

    def run_android(self):
        runner = self.get_plugin("bw_runner", error=False)
        if runner is None or self.project is None:
            return False
        runner.set_project(self.project)
        if runner.is_running():
            runner.stop()
        return runner.run_android()

    def settings(self) -> None:
        from spyder.api.plugin_registration.registry import PLUGIN_REGISTRY
        from spyder.config.manager import CONF

        from ..settings_dialog import SettingsDialog, apply_settings
        dlg = SettingsDialog(CONF, self.main)
        if not (dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()):
            return
        plugins = [PLUGIN_REGISTRY.get_plugin(n) for n in PLUGIN_REGISTRY]
        restart = apply_settings(CONF, dlg.values(), plugins)
        if restart:
            from ..theme_switch import ask_restart
            ask_restart(self.main, "Saved: " + ", ".join(restart))

    def about(self, tab: int = 0) -> None:
        from ..about import AboutDialog
        dlg = AboutDialog(self.main, tab)
        dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()


_ = (QHBoxLayout, QListWidget, QListWidgetItem, QMenu)


class _TopRight(QWidget):
    """The menu bar's right corner (breadcrumb · target · Run). QMenuBar sizes a corner widget by its
    size hint, so the hint takes all the width the menus leave: the breadcrumb then sits right after
    the menus (as in the mockup) and the target and Run go to the right edge."""

    def __init__(self, menubar):
        super().__init__(menubar)
        self.mb = menubar
        self.want = 0
        menubar.installEventFilter(self)

    def menus_width(self) -> int:
        fm = self.mb.fontMetrics()
        return sum(fm.horizontalAdvance(a.text().replace("&", "")) + 22 for a in self.mb.actions()
                   if a.isVisible() and a.menu() is not None)

    def fit(self) -> None:
        left = self.mb.cornerWidget(Qt.TopLeftCorner)
        lw = left.sizeHint().width() if left is not None else 0
        want = max(0, self.mb.width() - self.menus_width() - lw - 8)
        if want != self.want:
            self.want = want
            self.updateGeometry()
            from qtpy.QtGui import QResizeEvent
            from qtpy.QtWidgets import QApplication
            QApplication.sendEvent(self.mb, QResizeEvent(self.mb.size(), self.mb.size()))   # re-lay the corners

    def sizeHint(self):  # noqa: N802
        h = super().sizeHint()
        h.setWidth(max(h.width(), self.want))
        return h

    def eventFilter(self, obj, ev):  # noqa: N802
        from qtpy.QtCore import QEvent
        if obj is self.mb and ev.type() in (QEvent.Resize, QEvent.ActionChanged, QEvent.ActionAdded):
            QTimer.singleShot(0, self.fit)
        return False
