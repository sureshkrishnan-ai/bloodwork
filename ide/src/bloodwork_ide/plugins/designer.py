"""Form Designer: the central WYSIWYG pane for Bloodwork ``.form`` forms (desktop and terminal forms).

Several forms can be open at once (one tab each). Every open form has its own DesignSession and
canvas; the Object Inspector and the palette follow the active tab. Save = ``bloodcli.form_write``: the
``.form`` JSON written, ``gen/<form>.gen.blood`` regenerated, handler stubs added / empty unbound ones removed.
"""

from __future__ import annotations

import re
from pathlib import Path

from qtpy.QtCore import QPoint, Qt, Signal
from qtpy.QtGui import QColor, QPalette, QTextCursor
from qtpy.QtWidgets import QApplication, QLabel, QMessageBox, QScrollArea, QSizePolicy, QStackedWidget, QTabBar, QVBoxLayout
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import Plugins, SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from .. import bloodcli
from ..code_bridge import CodeBridge
from ..design_model import DesignSession, Palette
from ..designer_canvas import FormCanvas, current_theme
from ..theme import ZED
from . import icon


def _controls(doc):
    """Every control of a form document, nested ones included."""
    for n in (doc or {}).get("children") or []:
        yield n
        yield from _controls(n)

class DesignerActions:
    Save = "bw_designer_save"
    Undo = "bw_designer_undo"
    Redo = "bw_designer_redo"
    Delete = "bw_designer_delete"
    Copy = "bw_designer_copy"
    Paste = "bw_designer_paste"
    Grid = "bw_designer_grid"
    ToCode = "bw_designer_to_code"
    Menu = "bw_designer_menu"
    Landscape = "bw_designer_landscape"
    Touch = "bw_designer_touch"
    FitPhone = "bw_designer_fit_phone"
    TabMode = "bw_designer_tab_mode"
    TabOrder = "bw_designer_tab_order"


_PALETTE: Palette | None = None


def palette() -> Palette | None:
    global _PALETTE
    if _PALETTE is None:
        try:
            _PALETTE = Palette.load()
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: palette not available:", exc)
            return None
    return _PALETTE


def handler_indent(src: str, line: int) -> int:
    """The indent of 1-based ``line`` of ``src`` (a handler's ``fn`` line)."""
    lines = src.splitlines()
    text = lines[line - 1] if 0 < line <= len(lines) else ""
    return len(text) - len(text.lstrip())


def handler_line(src: str, handler: str) -> int | None:
    """1-based line of ``fn <handler>(`` in a unit."""
    m = re.search(rf"^[ \t]*(?:pub(?:\([^)]*\))?\s+)?fn\s+{re.escape(handler)}\s*\(", src, re.M)
    return src.count("\n", 0, m.start()) + 1 if m else None


def caret_into_handler(editor, src: str, line: int) -> None:
    """Puts ``editor``'s caret in the body of the handler whose ``fn`` is on 1-based ``line``: a TODO stub's line
    selected (typing replaces it), an empty body line at its indent, or a new line opened in an empty ``{}``."""
    block = editor.document().findBlockByNumber(line)   # the line after the fn signature
    text = block.text()
    cur = editor.textCursor()
    indent = len(text) - len(text.lstrip())
    if "TODO" in text:
        cur.setPosition(block.position() + indent)
        cur.setPosition(block.position() + len(text), QTextCursor.KeepAnchor)
    elif text.strip() == "}":
        # An empty handler (`{` then `}`): open a line inside it, one level in, and put the caret there;
        # at the end of the `}` line the caret was outside the function.
        pad = " " * (indent + 4)
        cur.setPosition(block.position())
        cur.insertText(pad + "\n")
        cur.setPosition(block.position() + len(pad))
    elif not text.strip():
        # The stub's empty body line: the caret at its indent (spaces put back if the line lost them).
        want = handler_indent(src, line) + 4
        if len(text) < want:
            cur.setPosition(block.position() + len(text))
            cur.insertText(" " * (want - len(text)))
        cur.setPosition(block.position() + max(len(text), want))
    else:
        cur.setPosition(block.position() + len(text))
    editor.setTextCursor(cur)


class _Page:
    def __init__(self, session: DesignSession, canvas: FormCanvas, scroll: QScrollArea):
        self.session, self.canvas, self.scroll = session, canvas, scroll


class DesignerWidget(PluginMainWidget):
    sig_session_changed = Signal(object)
    sig_pending_changed = Signal(object)

    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.pages: list[_Page] = []
        self.tabs = QTabBar()
        self.tabs.setObjectName("bw_form_tabs")
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(False)
        self.tabs.setDocumentMode(True)
        self.tabs.setExpanding(False)
        self.tabs.setDrawBase(False)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.tabs.tabCloseRequested.connect(lambda i: self.get_plugin().close_form(i))
        from ..branding import mascot_empty_state
        self.empty = mascot_empty_state(
            "Welcome to Bloodwork",
            "<p>No form open. Open a project with <b>File › Open Project</b>, "
            "create one with <b>File › New › Application</b>, add a form with <b>File › New › Form</b>, "
            "or pick one with <b>Shift+F12</b>.</p>")
        self.stack = QStackedWidget()
        self.stack.addWidget(self.empty)
        self.status = QLabel("")
        self.status.setProperty("bw_role", "muted")
        self.status.setObjectName("bw_selection_strip")   # mockup: "txt_email · x 108 y 74 · w 300 h 28"
        self.status.setContentsMargins(8, 2, 8, 2)
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status.setMinimumWidth(0)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.tabs)
        lay.addWidget(self.stack, 1)
        lay.addWidget(self.status)
        self.setLayout(lay)
        self.tabs.hide()

    @property
    def page(self) -> _Page | None:
        i = self.tabs.currentIndex()
        return self.pages[i] if 0 <= i < len(self.pages) else None

    @property
    def session(self) -> DesignSession | None:
        return self.page.session if self.page else None

    @property
    def canvas(self) -> FormCanvas | None:
        return self.page.canvas if self.page else None

    def add_page(self, session: DesignSession, live_render: bool = True) -> _Page:
        z = ZED[current_theme()]
        canvas = FormCanvas(session, live_render=live_render)
        scroll = QScrollArea()
        scroll.setObjectName("bw_design_scroll")
        scroll.setWidget(canvas)
        scroll.setWidgetResizable(False)
        scroll.setAlignment(Qt.AlignLeft | Qt.AlignTop)
        scroll.setFrameShape(QScrollArea.NoFrame)
        pal = scroll.palette()
        pal.setColor(QPalette.Window, QColor(z.get("canvas", z["editor"])))
        scroll.setPalette(pal)
        scroll.setAutoFillBackground(True)
        page = _Page(session, canvas, scroll)
        self.pages.append(page)
        self.stack.addWidget(scroll)
        canvas.overlay.sig_double_clicked.connect(lambda t, s=session: self.get_plugin().goto_handler(t, session=s))
        canvas.page_click = lambda host, x, y, s=session: self.get_plugin().page_click(s, host, x, y)
        canvas.overlay.sig_context_menu.connect(lambda pos, s=session: self.get_plugin().context_menu(s, pos))
        # the selection strip under the canvas follows the selected control's bounds
        session.subscribe(lambda what, s=session: (s is self.session and what in ("selection", "doc")
                                                   and self.update_titles()))
        canvas.sig_delete_requested.connect(lambda names, s=session: self.get_plugin().delete_controls(s, names))
        canvas.sig_tab_mode.connect(lambda on, c=canvas: c is self.canvas and self._sync_tab_action(on))
        canvas.sig_pending_changed.connect(lambda t, c=canvas: c is self.canvas and self.sig_pending_changed.emit(t))
        canvas.sig_status.connect(lambda m, c=canvas: c is self.canvas and self.status.setText(self._title_line() + "   " + m))
        session.subscribe(lambda what, s=session: self._session_event(s, what))
        self.tabs.addTab(session.doc.get("name", "Form"))
        self.tabs.show()
        self.tabs.setCurrentIndex(len(self.pages) - 1)
        self.update_titles()
        return page

    def _sync_tab_action(self, on: bool) -> None:
        try:
            a = self.get_action(DesignerActions.TabMode)
        except Exception:  # noqa: BLE001 - before setup
            return
        if a.isChecked() != on:
            a.blockSignals(True)
            a.setChecked(on)
            a.blockSignals(False)

    def _session_event(self, session, what) -> None:
        self.update_titles()
        self.update_actions()
        if what == "doc":
            self.sync_frame_widgets()

    def remove_page(self, index: int) -> None:
        page = self.pages.pop(index)
        if page.canvas.renderer is not None:
            page.canvas.renderer.close()
        self.stack.removeWidget(page.scroll)
        page.scroll.deleteLater()
        self.tabs.removeTab(index)
        if not self.pages:
            self.tabs.hide()
            self.stack.setCurrentWidget(self.empty)
            self.sig_session_changed.emit(None)

    def sync_frame_widgets(self) -> None:
        """The toolbar's frame box / Landscape / Touch follow the current form's canvas."""
        c = self.canvas
        try:
            box = self.frame_box
            land = self.get_action(DesignerActions.Landscape)
            touch = self.get_action(DesignerActions.Touch)
            fit = self.get_action(DesignerActions.FitPhone)
        except Exception:  # noqa: BLE001 - before setup
            return
        phone = c.phone if c is not None else None
        for w_ in (box, land, touch):
            w_.blockSignals(True)
        box.setCurrentIndex(max(0, box.findData(phone[0] if phone else "desktop")))
        land.setChecked(bool(phone and c.landscape_pref))
        touch.setChecked(bool(c is not None and c.touch))
        for w_ in (box, land, touch):
            w_.blockSignals(False)
        gui = c is not None and c.session.kind != "tui"
        box.setEnabled(gui)
        land.setEnabled(gui and phone is not None)
        touch.setEnabled(gui)
        fit.setEnabled(gui and phone is not None and tuple(c.form_size()) != tuple(phone[2]))

    def _tab_changed(self, index: int) -> None:
        page = self.page
        self.sync_frame_widgets()
        self.stack.setCurrentWidget(page.scroll if page else self.empty)
        self.sig_session_changed.emit(page.session if page else None)
        if page:
            self.sig_pending_changed.emit(page.canvas.pending_type)
            self._sync_tab_action(page.canvas.overlay.tab_mode)
        self.update_titles()

    def _title_line(self) -> str:
        s = self.session
        if s is None or s.path is None:
            return ""
        w, h = getattr(s, "view_size", None) or s.doc.get("size", [0, 0])
        mark = " •" if s.dirty else ""
        what = ("TUI form (batatui)" if s.kind == "tui" else
                f"hardware design ({s.board.get('name', '')})" if s.kind == "firmware" else
                f"Bloodcell form · {len(list(_controls(s.doc)))} controls")
        return f"{s.path.name}{mark}   {w} × {h}   {what}"

    @staticmethod
    def _form_uses(s) -> str:
        """What the form is built from: "Bloodcell", "Bloodcell + classic", "classic" or "empty"."""
        pal = s.palette
        types = set()

        def walk(nodes):
            for n in nodes:
                types.add(n.get("type", ""))
                walk(n.get("children", []))
        walk(s.doc.get("children", []))
        walk(s.doc.get("components", []))
        types.discard("")
        classic = any((pal.meta(t) or {}).get("classic") for t in types) if pal else False
        modern = any(not (pal.meta(t) or {}).get("classic") for t in types) if pal else bool(types)
        if modern and classic:
            return "Bloodcell + classic"
        if classic:
            return "classic"
        if modern:
            return "Bloodcell"
        return "empty"

    def update_titles(self) -> None:
        for i, p in enumerate(self.pages):
            t = p.session.doc.get("name", "Form") + (" •" if p.session.dirty else "")
            if self.tabs.tabText(i) != t:
                self.tabs.setTabText(i, t)
            self.tabs.setTabToolTip(i, str(p.session.path or ""))
        s = self.session
        if s is not None and hasattr(s, "status_text"):
            # A hardware design: whether the code is generated (and why not) stays in view.
            self.status.setText(self._title_line() + "   " + s.status_text())
        elif s is not None:
            sel = self._selection_line(s)
            self.status.setText(self._title_line() + "   " + (sel or "click a palette item then the form · drag "
                                "to move · Alt: no snap · double-click: event handler"))

    @staticmethod
    def _selection_line(s) -> str:
        """``txt_email · x 108 y 74 · w 300 h 28`` for one selected control (the mockup's strip)."""
        sel = list(getattr(s, "selection", None) or [])
        if len(sel) != 1:
            return f"{len(sel)} controls selected" if sel else ""
        try:
            n = s.find(sel[0])
        except Exception:  # noqa: BLE001
            n = None
        if not n or len(n.get("bounds") or []) != 4:
            return sel[0]
        x, y, w, h = (int(v) for v in n["bounds"])
        return f"{sel[0]} · x {x} y {y} · w {w} h {h}"

    def get_title(self):
        return "Design"

    def get_focus_widget(self):
        return self.canvas.overlay if self.canvas else self.empty

    def setup(self):
        acts = [
            (DesignerActions.Save, "Save form (Ctrl+S)", "filesave", lambda: self.get_plugin().save_form()),
            (DesignerActions.Undo, "Undo (Ctrl+Z)", "undo", lambda: self.session and self.session.undo()),
            (DesignerActions.Redo, "Redo (Ctrl+Y)", "redo", lambda: self.session and self.session.redo()),
            (DesignerActions.Delete, "Delete selected (Del)", "editdelete",
             lambda: self.session and self.get_plugin().delete_controls(self.session, list(self.session.selection))),
            (DesignerActions.Copy, "Copy (Ctrl+C)", "editcopy", lambda: self.canvas and self.canvas.copy()),
            (DesignerActions.Paste, "Paste (Ctrl+V)", "editpaste", lambda: self.canvas and self.canvas.paste()),
            (DesignerActions.ToCode, "Toggle form / unit (F12)", "edit", lambda: self.get_plugin().toggle_form_code()),
        ]
        toolbar = self.get_main_toolbar()
        for name, text, ic, slot in acts:
            act = self.create_action(name, text=text, icon=self.create_icon(ic), triggered=slot)
            self.add_item_to_toolbar(act, toolbar=toolbar)
        # Preview frame: the desktop window or a phone, per form (.bloodwork/settings.toml [designer.preview]).
        from qtpy.QtWidgets import QComboBox
        from .. import targets as T
        self.frame_box = QComboBox(self)
        self.frame_box.setObjectName("bw_preview_frame")
        self.frame_box.ID = "bw_preview_frame"
        for fid, (label, _) in T.FRAMES.items():
            self.frame_box.addItem(label, fid)
        self.frame_box.setToolTip("Preview this form in the desktop window or in a phone frame")
        self.frame_box.activated.connect(lambda i: self.get_plugin().set_frame(self.frame_box.itemData(i)))
        self.add_item_to_toolbar(self.frame_box, toolbar=toolbar)
        land = self.create_action(DesignerActions.Landscape, text="Landscape", icon=icon("mdi6.phone-rotate-landscape"),
                                  toggled=lambda on: self.get_plugin().set_frame(None, landscape=on), initial=False)
        self.add_item_to_toolbar(land, toolbar=toolbar)
        touch = self.create_action(DesignerActions.Touch, text="Touch density (phone)", icon=icon("mdi6.gesture-tap"),
                                   toggled=lambda on: self.get_plugin().set_touch(on), initial=False)
        self.add_item_to_toolbar(touch, toolbar=toolbar)
        fit = self.create_action(DesignerActions.FitPhone, text="Fit form to phone", icon=icon("mdi6.fit-to-screen-outline"),
                                 triggered=lambda: self.get_plugin().fit_to_phone())
        self.add_item_to_toolbar(fit, toolbar=toolbar)
        # Edit Tab Order (Qt Designer's mode) and the Tab Order dialog .
        tab_mode = self.create_action(DesignerActions.TabMode, text="Edit Tab Order",
                                      icon=icon("mdi6.order-numeric-ascending"),
                                      toggled=lambda on: self.canvas and self.canvas.overlay.set_tab_mode(on),
                                      initial=False)
        self.add_item_to_toolbar(tab_mode, toolbar=toolbar)
        tab_dlg = self.create_action(DesignerActions.TabOrder, text="Tab Order…",
                                     triggered=lambda: self.get_plugin().tab_order_dialog())
        self.add_item_to_menu(tab_dlg, menu=self.get_options_menu())
        save = self.get_action(DesignerActions.Save)
        save.setShortcut("Ctrl+S")
        save.setShortcutContext(Qt.WidgetWithChildrenShortcut)
        self.addAction(save)
        grid = self.create_action(DesignerActions.Grid, text="Show grid", toggled=self._toggle_grid, initial=True)
        self.add_item_to_menu(grid, menu=self.get_options_menu())
        self.update_actions()

    def _toggle_grid(self, value):
        for p in self.pages:
            p.canvas.overlay.show_grid = bool(value)
            p.canvas.overlay.update()

    def update_actions(self):
        try:
            s = self.session
            self.get_action(DesignerActions.Undo).setEnabled(bool(s and s.can_undo()))
            self.get_action(DesignerActions.Redo).setEnabled(bool(s and s.can_redo()))
            self.get_action(DesignerActions.Delete).setEnabled(bool(s and s.selection))
            self.get_action(DesignerActions.Copy).setEnabled(bool(s and s.selection))
        except Exception:  # noqa: BLE001
            pass

    def index_of(self, path: Path) -> int:
        path = Path(path).resolve()
        for i, p in enumerate(self.pages):
            if p.session.path is not None and p.session.path.resolve() == path:
                return i
        return -1


class FormDesignerPlugin(SpyderDockablePlugin):
    NAME = "bw_designer"
    REQUIRES = []
    OPTIONAL = [Plugins.Editor, Plugins.Projects, Plugins.StatusBar, Plugins.Layout]
    TABIFY = [Plugins.Editor]
    WIDGET_CLASS = DesignerWidget
    CONF_SECTION = NAME
    CONF_FILE = False
    CAN_BE_DISABLED = False
    FILE_EXTENSIONS = [".form", ".tui"]

    sig_form_opened = Signal(str)
    sig_form_saved = Signal(str)
    sig_session_changed = Signal(object)

    @staticmethod
    def get_name():
        return "Design"

    @staticmethod
    def get_description():
        return "Design forms visually: place controls, set their properties and events."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.application-edit-outline")

    def on_initialize(self):
        w = self.get_widget()
        self.bridge = CodeBridge(lambda: self.get_plugin(Plugins.Editor, error=False))
        w.sig_session_changed.connect(self.sig_session_changed)

    def on_close(self, cancelable=False):
        for p in self.get_widget().pages:
            if p.session.dirty and p.session.path is not None:
                try:
                    self.save_form(p.session)
                except Exception:  # noqa: BLE001
                    pass
            if p.canvas.renderer is not None:
                p.canvas.renderer.close()
        return True

    # ------------------------------------------------------------------ forms
    @property
    def session(self) -> DesignSession | None:
        return self.get_widget().session

    def open_forms(self) -> list[Path]:
        return [p.session.path for p in self.get_widget().pages if p.session.path]

    def open_file(self, filename: str) -> None:
        self.open_form(filename)

    def open_form(self, path, show: bool = True) -> bool:
        path = Path(path).resolve()
        w = self.get_widget()
        i = w.index_of(path)
        if i < 0:
            try:
                session = DesignSession.open(path, palette())
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(w, "Bloodwork", f"Cannot open {path.name}:\n{exc}")
                return False
            page = w.add_page(session)
            self.apply_preview(page)
            w.sync_frame_widgets()
            self.sig_form_opened.emit(str(path))
        else:
            w.tabs.setCurrentIndex(i)
        if show:
            self.show_designer()
        return True

    def reload_from_disk(self, paths: list) -> list[str]:
        """Forms an agent (or another program) rewrote: reload the open, unchanged ones; a form with
        unsaved designer edits is left alone and named in the status bar. Returns the reloaded paths."""
        w = self.get_widget()
        done, kept = [], []
        for p in paths:
            i = w.index_of(Path(p).resolve())
            if i < 0:
                continue
            page = w.pages[i]
            if page.session.dirty:
                kept.append(Path(p).name)
                continue
            try:
                page.session.reload_from_disk()
            except Exception as exc:  # noqa: BLE001 - a half-written file: the next change reloads it
                print("bloodwork: reload", p, exc)
                continue
            self.apply_preview(page)
            done.append(str(p))
        if kept:
            w.status.setText(f"Changed on disk, not reloaded (unsaved edits here): {', '.join(kept)}")
        elif done:
            w.status.setText("Reloaded " + ", ".join(Path(d).name for d in done))
        return done

    def close_form(self, index: int) -> None:
        w = self.get_widget()
        page = w.pages[index]
        if page.session.dirty:
            self.save_form(page.session)
        w.remove_page(index)

    def close_all_forms(self) -> None:
        w = self.get_widget()
        for i in range(len(w.pages) - 1, -1, -1):
            self.close_form(i)

    def open_project_forms(self, forms: list[Path]) -> None:
        """All of a project's forms as tabs, the first (main form) current."""
        for f in forms[1:]:
            if Path(f).exists():
                self.open_form(f, show=False)
        if forms and Path(forms[0]).exists():
            self.open_form(forms[0], show=True)

    # ------------------------------------------------------------------ phone frames
    def _project_targets(self, session: DesignSession):
        from .. import targets as T
        pdir = session.project_dir() if session is not None else None
        if pdir is None:
            return None, None
        try:
            return pdir, T.load(pdir)
        except Exception:  # noqa: BLE001
            return pdir, None

    def apply_preview(self, page) -> None:
        """A form's saved preview frame (the project settings' [designer.preview]) onto its canvas."""
        from .. import targets as T
        if page.session.kind == "tui":
            return
        pdir, cfg = self._project_targets(page.session)
        value = cfg.previews.get(page.session.doc.get("name", "")) if cfg else None
        frame, land = T.parse_frame(value)
        page.canvas.landscape_pref = land
        # Stage F1: a mobile project's forms are phone-sized and drawn plain (no frame) by default.
        page.canvas.set_mobile(T.is_mobile(cfg), T.device_of(cfg))
        page.canvas.set_phone(None if frame == "desktop" else frame, land, touch=bool(cfg and cfg.android.touch))

    def refresh_previews(self) -> None:
        w = self.get_widget()
        for p in w.pages:
            self.apply_preview(p)
        w.sync_frame_widgets()

    def set_frame(self, frame: str | None = None, landscape: bool | None = None) -> None:
        """Toolbar: show the current form in ``frame`` (None: keep it) and orientation; saved per form."""
        from .. import targets as T
        w = self.get_widget()
        c, s = w.canvas, w.session
        if c is None:
            return
        cur = c.phone[0] if c.phone else "desktop"
        frame = frame or cur
        land = c.landscape_pref if landscape is None else bool(landscape)
        c.landscape_pref = land
        c.set_phone(None if frame == "desktop" else frame, land)
        pdir = s.project_dir()
        if pdir is not None:
            try:
                T.set_preview(pdir, s.doc.get("name", ""), T.frame_value(frame, land))
            except Exception as exc:  # noqa: BLE001
                print("bloodwork: could not save the preview frame:", exc)
        w.sync_frame_widgets()

    def set_touch(self, on: bool) -> None:
        """Touch density for phone previews and the Android build ([targets.android] touch)."""
        from .. import targets as T
        w = self.get_widget()
        s = w.session
        pdir = s.project_dir() if s is not None else None
        if pdir is not None:
            try:
                T.set_touch(pdir, on)
            except Exception as exc:  # noqa: BLE001
                print("bloodwork: could not save touch density:", exc)
        for p in w.pages:
            if p.session.project_dir() == pdir:
                p.canvas.set_phone(p.canvas.phone[0] if p.canvas.phone else None, p.canvas.landscape_pref, touch=on)
        w.sync_frame_widgets()

    def fit_to_phone(self) -> None:
        """Sets the form's size to the phone screen it is previewed on (undoable)."""
        w = self.get_widget()
        c, s = w.canvas, w.session
        if c is None or c.phone is None:
            return
        sw, sh = c.phone[2]
        s.resize_form(int(sw), int(sh))
        w.sync_frame_widgets()

    # ------------------------------------------------------------------ device sizing
    def project_forms(self, root: Path) -> list[tuple[str, Path, dict]]:
        """Every form of the project as (name, path, document): an open form's current document (with
        its unsaved edits), else the file."""
        from ..project import find_project
        proj = find_project(root)
        out = []
        if proj is None:
            return out
        w = self.get_widget()
        for name, path in proj.forms():
            if path.suffix != ".form" or not path.exists():
                continue
            i = w.index_of(path)
            doc = w.pages[i].session.doc if i >= 0 else bloodcli.form_json(path)
            out.append((name, path, doc))
        return out

    def plan_device_fit(self, root: Path, device) -> list:
        from ..form_kinds import plan_fit
        from ..project import find_project
        proj = find_project(root)
        return plan_fit(self.project_forms(root), proj.main_form if proj else "MainForm", device)

    def fit_forms_to_device(self, root: Path, device, confirm: bool = True) -> list:
        """Sizes the project's forms for ``device`` (see form_kinds.plan_fit): each form that changes is
        opened as a tab and resized with its anchors as one undo step ("fit to <device>"); nothing is
        saved until you save. Asks first, listing the changes. Returns the fits applied."""
        plan = self.plan_device_fit(root, device)
        if not plan:
            return []
        if confirm:
            box = QMessageBox(self.get_widget())
            box.setObjectName("bw_fit_device")
            box.setWindowTitle("Size the forms for the device")
            box.setText(f"Resize these forms for {device.label} (screen {device.content_size()[0]} × "
                        f"{device.content_size()[1]} without the bars)?")
            box.setInformativeText("\n".join(f.line() for f in plan) + "\n\nAnchored controls move and stretch "
                                   "with each form. Each form gets one undo step (Ctrl+Z); nothing is saved "
                                   "until you save the forms.")
            box.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
            box.setDefaultButton(QMessageBox.Yes)
            if (box.exec_() if hasattr(box, "exec_") else box.exec()) != QMessageBox.Yes:
                return []
        w = self.get_widget()
        current = w.tabs.currentIndex()
        for f in plan:
            if w.index_of(f.path) < 0:
                self.open_form(f.path, show=False)
            s = w.pages[w.index_of(f.path)].session
            s.fit_to(*f.new, label=f"fit to {device.label}")
        if 0 <= current < len(w.pages):
            w.tabs.setCurrentIndex(current)
        self.refresh_previews()
        return plan

    def save_form(self, session: DesignSession | None = None) -> bool:
        """Lazarus Save: the unit (.blood) buffer is saved first (it is the truth), then
        ``bloodcli.form_write`` writes the form, regenerates the .gen.blood and syncs stubs; open buffers
        of the unit and the generated file are refreshed from disk."""
        s = session or self.session
        if s is None or s.path is None:
            return False
        files = s.files
        hit = self.bridge.find(files["rs"])
        if hit is not None and hit[2].document().isModified():
            try:
                hit[0].save(index=hit[1], force=True)
            except TypeError:
                hit[0].save(hit[1])
        try:
            report = s.save()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self.get_widget(), "Bloodwork", f"Saving {s.path.name} failed:\n{exc}")
            return False
        for key in ("rs", "gen_rs"):
            if self.bridge.is_open(files[key]) and files[key].exists():
                self.bridge.write(files[key], files[key].read_text(encoding="utf-8"), save=True)
        from ..agent_files import refresh_index_soon
        refresh_index_soon(s.project_dir())
        w = self.get_widget()
        w.update_titles()
        msg = f"Saved {s.path.name}"
        if report.get("stubs_added"):
            msg += f"; added {', '.join(report['stubs_added'])}"
        if report.get("stubs_removed"):
            msg += f"; removed empty {', '.join(report['stubs_removed'])}"
        if report.get("features_added"):
            msg += f"; features + {', '.join(report['features_added'])}"
        if report.get("errors"):
            msg += f" — code NOT generated: {report['errors'][0]}" + (f" (+{len(report['errors']) - 1} more)" if len(report["errors"]) > 1 else "")
        elif report.get("boards"):
            msg += f"; firmware for {', '.join(report['boards'])}"
        w.status.setText(msg)
        self.sig_form_saved.emit(str(s.path))
        return True

    def save_all(self) -> None:
        for p in self.get_widget().pages:
            if p.session.dirty:
                self.save_form(p.session)

    def delete_controls(self, session: DesignSession, names: list[str]) -> None:
        if not names:
            return
        session.delete(names)

    # ------------------------------------------------------------------ showing panes
    def _unmaximize(self) -> None:
        layout = self.get_plugin(Plugins.Layout, error=False)
        if layout is not None:
            try:
                layout.unmaximize_dockwidget()
            except Exception:  # noqa: BLE001
                pass

    def show_designer(self) -> None:
        self._unmaximize()
        self.switch_to_plugin()
        c = self.get_widget().canvas
        if c is not None:
            c.overlay.setFocus()

    def show_editor(self) -> None:
        self._unmaximize()
        editor = self.get_plugin(Plugins.Editor, error=False)
        if editor is not None:
            editor.switch_to_plugin(force_focus=True)

    # ------------------------------------------------------------------ code navigation
    def goto_handler(self, target: str, event: str | None = None, session: DesignSession | None = None) -> None:
        """Lazarus double-click: bind the default-named handler if needed, save (stub added),
        show the unit with the caret in the handler's body."""
        s = session or self.session
        if s is None or s.path is None:
            return
        t = s.type_of(target) if target else None
        if ((s.palette is not None and s.palette.menu_role(t))) \
                and not event:
            self.menu_editor(target, s)
            return
        if t == "PageHost" and not event and self.open_page_form(s, target):
            return
        event = event or s.default_event(target)
        if not event:
            return
        handler = s.ensure_handler(target, event)
        self.save_form(s)
        self.goto_function(s.files["rs"], handler)

    @staticmethod
    def page_form_path(s: DesignSession, host: str) -> Path | None:
        """The .form of the page a PageHost shows in the designer (its `start_page`)."""
        page = str(s.get_prop(host, "start_page") or "").strip()
        if not page or s.path is None:
            return None
        for f in sorted(Path(s.path).parent.glob("*.form")):
            try:
                head = f.read_text(errors="replace")[:400]
            except OSError:
                continue
            m = re.search(r'\bname:\s*"([^"]+)"', head)
            if m and m.group(1) == page:
                return f.resolve()
        return None

    def open_page_form(self, s: DesignSession, host: str) -> bool:
        """Double-click on a PageHost: the page it shows belongs to another form, so open
        that form (its `start_page`) in its own tab."""
        path = self.page_form_path(s, host)
        return path is not None and self.open_form(path)

    def page_click(self, s: DesignSession, host: str, x: int, y: int) -> bool:
        """A click on a control of the page drawn inside a PageHost: that control belongs to the page's
        own form, so its tab becomes current with the control selected (edits are saved there).
        False (the host is selected as before) when the click is on no control of the page."""
        path = self.page_form_path(s, host)
        if path is None:
            return False
        w = self.get_widget()
        back = w.tabs.currentIndex()
        opened = w.index_of(path) < 0
        if not self.open_form(path):
            return False
        i = w.index_of(path)
        page = w.pages[i]
        if not page.session.placed:
            page.canvas.render_sync()
        name = page.session.control_at(x, y)
        if name is None:
            if opened:
                w.remove_page(i)
            w.tabs.setCurrentIndex(min(back, w.tabs.count() - 1))
            return False
        page.session.select([name])
        page.canvas.overlay.setFocus()
        page.canvas.overlay.update()
        return True

    def goto_function(self, path: Path, handler: str) -> None:
        self.show_editor()
        self.bridge.open_at(path)
        src = self.bridge.read(path) or ""
        line = handler_line(src, handler)
        if line is None:
            return
        hit = self.bridge.find(path)
        if hit is None:
            return
        editor = hit[2]
        caret_into_handler(editor, src, line)
        if hasattr(editor, "centerCursor"):
            editor.centerCursor()
        editor.setFocus(Qt.OtherFocusReason)

    def form_of_unit(self, path) -> Path | None:
        """The form a unit belongs to: ``main_form.blood`` / ``gen/main_form.gen.blood`` -> ``main_form.form``."""
        p = Path(path).resolve()
        stem = p.name.removesuffix(".gen.blood").removesuffix(".blood")
        found = None
        for ext in (".form", ".tui"):
            cand = p.with_name(stem + ext)
            if p.parent.name == "gen" and not cand.exists():     # Bloodwork: gen/x.gen.blood -> x.form
                cand = p.parent.parent / (stem.removesuffix(".host") + ext)
            if cand.exists():
                found = cand
        return found

    def toggle_form_code(self) -> None:
        """F12 (Delphi): in the designer -> the form's unit; anywhere else -> the form of the current unit, else the
        open form, else the project's first form. A project with no forms says so instead of doing nothing."""
        w = self.get_widget()
        fw = QApplication.focusWidget()
        in_designer = fw is not None and w.isAncestorOf(fw) and w.isVisible()
        s = self.session
        if in_designer and s is not None and s.path is not None:
            if not s.files["rs"].exists():
                self.save_form(s)
            self.show_editor()
            self.bridge.open_at(s.files["rs"])
            return
        current = self.bridge.current_file()
        target = self.form_of_unit(current) if current else None
        if target is None and s is not None and s.path is not None:
            target = s.path
        if target is None:
            target = next(iter(self._project_forms()), None)
        if target is None:
            self._say("This project has no forms: its screens are written in code.")
            return
        if self.open_form(target):
            self.show_designer()

    def _project_forms(self) -> list:
        from spyder.api.plugin_registration.registry import PLUGIN_REGISTRY
        try:
            shell = PLUGIN_REGISTRY.get_plugin("bw_shell")
        except Exception:  # noqa: BLE001
            shell = None
        proj = getattr(shell, "project", None) if shell is not None else None
        try:
            return [f for _, f in proj.forms() if f.exists()] if proj is not None else []
        except Exception:  # noqa: BLE001
            return []

    def _say(self, text: str) -> None:
        try:
            self.main.statusBar().showMessage(text, 6000)
        except Exception:  # noqa: BLE001
            pass
        QMessageBox.information(self.get_widget(), "Bloodwork", text)

    # ------------------------------------------------------------------ menus, pages
    def menu_editor(self, name: str, session: DesignSession | None = None) -> None:
        from ..prop_editors import MenuEditorDialog
        s = session or self.session
        if s is None:
            return
        menu = name
        pal = s.palette

        def is_item(t):
            return t == "MenuItem" or (pal is not None and pal.is_menu_item(t))
        while is_item(s.type_of(menu)):
            p = s.parent_of(menu)
            if p is None:
                break
            menu = p["name"]
        mt = s.type_of(menu)
        if not (pal is not None and pal.menu_role(mt)):
            return
        dlg = MenuEditorDialog(s, menu, self.get_widget())
        if dlg.exec_():
            items = dlg.result_items()
            node = s.find(menu)
            with s.transaction(f"edit menu {menu}"):
                if items:
                    node["children"] = items
                else:
                    node.pop("children", None)

    def pages_editor(self, name: str, session: DesignSession | None = None) -> bool:
        """The Inspector's "Pages editor…": add, delete, rename and reorder a page control's pages (one undo step);
        an active page past the last becomes the last."""
        from ..prop_editors import PagesEditorDialog
        s = session or self.session
        if s is None or s.find(name) is None:
            return False
        page_type = s.palette.page_type(s.type_of(name)) if s.palette else None
        if not page_type:
            return False
        dlg = PagesEditorDialog(s, name, page_type, self.get_widget())
        if not dlg.exec_():
            return False
        self.apply_pages(s, name, dlg.result_pages())
        return True

    @staticmethod
    def apply_pages(s: DesignSession, name: str, pages: list) -> None:
        node = s.find(name)
        with s.transaction(f"edit pages of {name}"):
            node["children"] = pages
            props = node.setdefault("props", {})
            if isinstance(props.get("active_page"), int) and props["active_page"] >= len(pages):
                props["active_page"] = max(len(pages) - 1, 0)

    def add_page_to(self, session: DesignSession, name: str) -> None:
        t = session.type_of(name)
        sheet = (session.palette.page_type(t) if session.palette else None) or \
            "TuiTabSheet"
        n = len((session.find(name) or {}).get("children", [])) + 1
        new = session.add_child(name, sheet, {"caption": f"Page {n}"})
        session.select([new])

    def context_menu(self, session: DesignSession, pos: QPoint) -> None:
        page = next((p for p in self.get_widget().pages if p.session is session), None)
        if page is None:
            return
        sel = session.selection
        page.canvas.context_menu(pos, {
            "handler": lambda: self.goto_handler(sel[0], session=session) if sel else None,
            "menu_editor": lambda: self.menu_editor(sel[0], session) if sel else None,
            "add_page": lambda name=None: self.add_page_to(session, name or sel[0]) if (name or sel) else None,
            "pages_editor": lambda name=None: self.pages_editor(name or sel[0], session) if (name or sel) else None,
            "form_events": lambda: self.goto_handler("", session.default_event(""), session=session),
            "tab_order": lambda: self.tab_order_dialog(session),
        })

    def tab_order_dialog(self, session: DesignSession | None = None) -> bool:
        """The Tab Order… dialog for the current form; True if it changed the order."""
        from ..tab_order_dialog import TabOrderDialog
        session = session or self.get_widget().session
        if session is None:
            return False
        sel = session.selection
        par = session.parent_of(sel[0]) if sel else None
        dlg = TabOrderDialog(session, self.get_widget(), container=par["name"] if par else None)
        dlg.exec_() if hasattr(dlg, "exec_") else dlg.exec()
        return dlg.applied

    def begin_place(self, type_name: str | None) -> None:
        c = self.get_widget().canvas
        if c is None:
            return
        s = self.session
        if type_name and s is not None and s.palette and not s.palette.is_visual(type_name):
            s.add_control(type_name, 0, 0)       # components go straight into the tray
            self.get_widget().sig_pending_changed.emit(None)
            return
        c.set_pending_type(type_name)
        if type_name:
            c.overlay.setFocus()

    def place_default(self, type_name: str) -> str | None:
        """Palette double-click: drop ``type_name`` on the open form now, cascading from the
        client area's top-left (components go to the tray as with a click)."""
        c = self.get_widget().canvas
        s = self.session
        if c is None or s is None or not type_name:
            return None
        if s.palette and not s.palette.is_visual(type_name):
            return s.add_control(type_name, 0, 0)
        self._cascade = (getattr(self, "_cascade", -1) + 1) % 8
        k = 16 * self._cascade
        c.set_pending_type(None)
        name = c.place(type_name, c.client_origin() + QPoint(24 + k, 24 + k))
        c.overlay.setFocus()
        return name

    @on_plugin_available(plugin=Plugins.Editor)
    def on_editor_available(self):
        pass


_ = bloodcli
