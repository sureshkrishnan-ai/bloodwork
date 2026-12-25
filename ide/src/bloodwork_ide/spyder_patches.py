"""Every monkeypatch Bloodwork applies to Spyder lives here (and only here).

Spyder's plugin API covers the panes, actions and menus; it does not cover
branding (splash, icon, window title), the colour palette baked into its
QDarkStyle stylesheet, or the first-run default layout. Those are patched
before Spyder's main window is created. Each patch wraps the original and is
idempotent.
"""

from __future__ import annotations

import re

_APPLIED = False
THEME = "dark"


def current_theme() -> str:
    return THEME


# --------------------------------------------------------------------------- theme
def _patch_theme(theme: str) -> None:
    import qdarkstyle

    from . import theme as zt

    # Remap first: spyder.utils.stylesheet builds some style sheets at import time.
    zt.remap_palette_classes(theme)
    from spyder.utils import stylesheet as ss
    from spyder.widgets import dock

    orig_load = qdarkstyle.load_stylesheet

    def load_stylesheet(*args, **kwargs):
        palette = kwargs.get("palette")
        qss = orig_load(*args, **kwargs)
        which = "light" if getattr(palette, "ID", "dark") == "light" else "dark"
        return zt.remap_qss(qss, which)

    qdarkstyle.load_stylesheet = load_stylesheet

    orig_to_string = ss.AppStylesheet.to_string

    def to_string(self):
        # the new chrome's rules go in the same sheet, so the app is styled (and every widget polished) once at
        # start-up instead of twice (ide_layout.install used to append them with a second app.setStyleSheet)
        try:
            from .ide_layout import chrome_qss
            chrome = chrome_qss()
        except Exception:  # noqa: BLE001
            chrome = ""
        return orig_to_string(self) + zt.ide_qss(theme) + chrome

    ss.AppStylesheet.to_string = to_string

    orig_tabbar = dock.TabFilter._set_tabbar_stylesheet

    def _set_tabbar_stylesheet(self):
        orig_tabbar(self)
        if not self.get_conf("vertical_tabs"):
            css = re.sub(r"alignment:\s*center", "alignment: left", self.dock_tabbar.styleSheet())
            self.dock_tabbar.setStyleSheet(css + zt.dock_tabs_qss(theme))

    dock.TabFilter._set_tabbar_stylesheet = _set_tabbar_stylesheet

    # A theme's editor scheme may use a translucent background (Smooth: code on glass); Spyder writes
    # background.name() into the editor's stylesheet, which drops the alpha.
    from spyder.plugins.editor.widgets import base as editor_base
    orig_set_palette = editor_base.TextEditBaseWidget.set_palette

    def set_palette(self, background, foreground):
        orig_set_palette(self, background, foreground)
        if background.alpha() < 255:
            self.setStyleSheet("QPlainTextEdit#%s {background: rgba(%d,%d,%d,%.3f); color: %s;}" % (
                self.objectName(), background.red(), background.green(), background.blue(), background.alphaF(),
                foreground.name()))

    editor_base.TextEditBaseWidget.set_palette = set_palette


# --------------------------------------------------------------------------- branding
def _patch_branding() -> None:
    from qtpy.QtCore import Qt
    from spyder.app import mainwindow, utils

    from .branding import APP_NAME, BwSplash, app_icon, startup_trace

    def create_splash_screen(use_previous_factor=False):
        return BwSplash()

    mainwindow.create_splash_screen = create_splash_screen
    utils.create_splash_screen = create_splash_screen

    orig_create_application = mainwindow.create_application

    def create_application():
        app = orig_create_application()
        try:   # bundled IBM Plex Sans (Graphite's UI font) must exist before the fonts are applied
            from qtpy.QtGui import QFont
            from spyder.config.manager import CONF

            from .theme import register_bundled_fonts
            if register_bundled_fonts() and not CONF.get("appearance", "use_system_font", False):
                fam = CONF.get("appearance", "app_font/family", "")
                if fam:
                    app.setFont(QFont(fam, int(CONF.get("appearance", "app_font/size", 10))))
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: bundled fonts:", exc)
        app.setApplicationName(APP_NAME)
        app.setWindowIcon(app_icon())
        if hasattr(app, "setDesktopFileName"):
            app.setDesktopFileName("bloodwork")
        return app

    mainwindow.create_application = create_application

    MainWindow = mainwindow.MainWindow
    orig_title = MainWindow.set_window_title

    def set_window_title(self):
        orig_title(self)
        title = re.sub(r"Spyder(?: [\w.]+)? \(Python [\d.]+\)|\bSpyder\b", APP_NAME, self.base_title)
        self.base_title = title
        self.setWindowTitle(title)

    MainWindow.set_window_title = set_window_title

    orig_post_visible = MainWindow.post_visible_setup

    def post_visible_setup(self):
        startup_trace("post_visible_setup start")
        try:  # Zed puts pane tabs on top
            from qtpy.QtWidgets import QTabWidget
            self.setTabPosition(Qt.AllDockWidgetAreas, QTabWidget.North)
        except Exception:
            pass
        if self.splash is not None and hasattr(self.splash, "set_progress"):
            self.splash.set_progress(0.9)
            self.splash.showMessage("Arranging the window…")
        orig_post_visible(self)
        self.setWindowIcon(app_icon())
        _place_new_bottom_panes(self)
        _place_new_left_panes(self)
        _place_centre_panes(self)
        _relax_bottom_panes(self)
        dock_bars(self)            # a window state saved before the palette bar (or a hand-moved one)
        close_drawer(self)         # every start: nothing at the bottom (a saved state may have it open)
        startup_trace("post_visible_setup end")
        if not getattr(self, "_bw_held", False):
            flush_config_saves()
        reveal_window(self, "post_visible")
        # never stay hidden: a project that fails to open (or a modal dialog during start-up) still shows the
        # window. Counted from the first turn of the event loop: Spyder's create_window still applies every
        # setting (CONF.notify_all_observers, seconds on a busy machine) before the shell's _open_startup runs
        from qtpy.QtCore import QTimer
        QTimer.singleShot(0, lambda: QTimer.singleShot(12000, lambda: reveal_window(self, "fallback", force=True)))

    MainWindow.post_visible_setup = post_visible_setup

    orig_pre_visible = MainWindow.pre_visible_setup

    def pre_visible_setup(self):
        orig_pre_visible(self)
        hold_window(self)

    MainWindow.pre_visible_setup = pre_visible_setup

    orig_show = MainWindow.show

    def show(self):
        startup_trace("window show()" + (" (held off screen)" if getattr(self, "_bw_held", False) else ""))
        return orig_show(self)

    MainWindow.show = show


# --------------------------------------------------------------------------- start-up without jumps
#: what must be done before the held window appears: Spyder's post_visible_setup (layout restore, every
#: plugin's on_mainwindow_visible, dock_bars, close_drawer) and the shell's project open (_open_startup)
REVEAL_AFTER = frozenset({"post_visible", "startup"})


def hold_window(window) -> None:
    """Spyder shows its main window and then restores the saved layout, styles the chrome and opens the
    project in front of the user (the panes visibly jump for seconds). Bloodwork builds the window OFF SCREEN
    instead: ``WA_DontShowOnScreen`` keeps Qt's visibility, layouts and events exactly as if shown (so every
    ``isVisible()`` check behaves), but nothing is mapped; the splash stays up with its progress, and
    :func:`reveal_window` maps the window once, in its final layout. $BLOODWORK_SHOW_EARLY=1 turns this off."""
    import os
    from qtpy.QtCore import Qt
    if os.environ.get("BLOODWORK_SHOW_EARLY"):
        return
    window._bw_held = True
    window._bw_reveal_parts = set()
    window.setAttribute(Qt.WA_DontShowOnScreen, True)
    splash = getattr(window, "splash", None)
    if splash is not None and hasattr(splash, "release"):
        type(splash).held = True
        splash.show()        # Spyder's pre_visible_setup hid it


def _maximized_key(window) -> str | None:
    from qtpy.QtWidgets import QApplication
    try:
        screen = window.screen() if hasattr(window, "screen") else QApplication.primaryScreen()
        g = screen.availableGeometry()
        return f"{g.x()},{g.y()},{g.width()}x{g.height()}"
    except Exception:  # noqa: BLE001
        return None


def _remember_maximized_size(window) -> None:
    """The size a maximized window really gets on this screen (the window manager takes its title bar and
    panels off): the next start lays the held window out at exactly that size."""
    try:
        if not window.isMaximized() or window.isFullScreen():
            return
        from spyder.config.manager import CONF
        key = _maximized_key(window)
        sizes = dict(CONF.get("bloodwork", "maximized_sizes", {}) or {})
        size = [window.width(), window.height()]
        if key and sizes.get(key) != size:
            sizes[key] = size
            CONF.set("bloodwork", "maximized_sizes", sizes)
    except Exception:  # noqa: BLE001
        pass


def _presize_maximized(window) -> None:
    """A held window that will appear maximized still has its normal size (nothing maps it, so the window
    manager has not resized it): give it the maximized size now, so the panes are laid out once, off screen,
    instead of jumping when the window manager maximizes it."""
    from qtpy.QtCore import QSize, Qt
    state = window.windowState()
    if not state & Qt.WindowMaximized or state & Qt.WindowFullScreen:
        return
    try:
        from spyder.config.manager import CONF
        screen = window.screen() if hasattr(window, "screen") else None
        if screen is None:
            from qtpy.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
        avail = screen.availableGeometry()
        w, h = (CONF.get("bloodwork", "maximized_sizes", {}) or {}).get(_maximized_key(window),
                                                                         [avail.width(), avail.height()])
        if window.size() == QSize(w, h):
            return
        # Spyder's normal size and position (saved as window/size, window/position) stay what they were
        owners = [o for o in (window, getattr(window, "layouts", None)) if o is not None]
        keep = [(o, a, getattr(o, a)) for o in owners for a in ("window_size", "window_position") if hasattr(o, a)]
        window.setWindowState(state & ~Qt.WindowMaximized)
        window.move(avail.topLeft())
        window.resize(w, h)
        window.setWindowState(state)
        for o, a, v in keep:
            setattr(o, a, v)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: presize:", exc)


def reveal_window(window, part: str, force: bool = False) -> None:
    """``part`` of the start-up is done (see REVEAL_AFTER); when all are (or ``force``), map the held window."""
    if not getattr(window, "_bw_held", False):
        return
    window._bw_reveal_parts.add(part)
    if not force and not REVEAL_AFTER <= window._bw_reveal_parts:
        return
    from qtpy.QtCore import Qt
    from qtpy.QtWidgets import QApplication
    from .branding import startup_trace
    window._bw_held = False
    try:
        _presize_maximized(window)
        QApplication.sendPostedEvents()          # pending layout requests: the first frame is the final layout
        shell = window.get_plugin("bw_shell", error=False)
        for name in ("_apply_proportions", "_fit_palette"):      # at the final size
            fn = getattr(shell, name, None) if shell is not None else None
            if fn is not None:
                fn()
        QApplication.sendPostedEvents()
        window.setAttribute(Qt.WA_DontShowOnScreen, False)
        handle = window.windowHandle()
        if handle is not None:
            handle.setVisible(True)              # map it; QWidget already counts as shown (no hide/show events)
        else:
            window.show()
        window.raise_()
        window.activateWindow()
    except Exception as exc:  # noqa: BLE001 - never leave the IDE invisible
        print("bloodwork: reveal:", exc)
        window.setAttribute(Qt.WA_DontShowOnScreen, False)
        window.hide()
        window.show()
    startup_trace(f"window on screen ({part})")
    flush_config_saves()
    from qtpy.QtCore import QTimer
    QTimer.singleShot(3000, lambda: _remember_maximized_size(window))
    splash = getattr(window, "splash", None)
    if splash is not None and hasattr(splash, "release"):
        _release_splash_after_paint(window, splash)


def _release_splash_after_paint(window, splash) -> None:
    """The splash goes once the window has painted (not while it is still blank), at most 3 s later."""
    from qtpy.QtCore import QEvent, QObject, QTimer

    class FirstPaint(QObject):
        def eventFilter(self, obj, event):  # noqa: N802 (Qt API)
            if event.type() == QEvent.Paint:
                QTimer.singleShot(0, done)
            return False

    def done():
        if getattr(window, "_bw_first_paint", None) is None:
            return
        window.removeEventFilter(window._bw_first_paint)
        window._bw_first_paint = None
        splash.release()
    window._bw_first_paint = FirstPaint(window)
    window.installEventFilter(window._bw_first_paint)
    QTimer.singleShot(3000, done)


#: panes that belong to the bottom tab group, next to Run (see BwLayout)
BOTTOM_PANES = ("bw_terminal", "bw_debug", "bw_agent")


def _place_new_bottom_panes(window) -> None:
    """A window layout saved before a pane existed restores without it, and the new pane's
    dock then lands in a column of its own on the right. Tab each such pane next to Run, once
    per pane (remembered), so a pane the user moves later stays where they put it."""
    try:
        from spyder.config.manager import CONF
        done = list(CONF.get("bloodwork", "bottom_panes_placed", []) or [])
        runner = window.get_plugin("bw_runner", error=False)
        anchor = getattr(runner, "dockwidget", None)
        if anchor is None:
            return
        changed = False
        for name in BOTTOM_PANES:
            if name in done:
                continue
            plugin = window.get_plugin(name, error=False)
            dock = getattr(plugin, "dockwidget", None)
            if dock is None:
                continue
            if dock is not anchor and dock not in window.tabifiedDockWidgets(anchor):
                window.tabifyDockWidget(anchor, dock)
            done.append(name)
            changed = True
        if changed:
            anchor.raise_()
            CONF.set("bloodwork", "bottom_panes_placed", done)
    except Exception:  # noqa: BLE001 - layout repair must never break start-up
        pass


#: panes that belong to the left tab group, next to the file explorer
LEFT_PANES = ("bw_git",)


def _place_new_left_panes(window) -> None:
    """As `_place_new_bottom_panes`, for the left group: tab a new pane next to Files, once."""
    try:
        from spyder.api.plugins import Plugins
        from spyder.config.manager import CONF
        done = list(CONF.get("bloodwork", "left_panes_placed", []) or [])
        explorer = window.get_plugin(Plugins.Explorer, error=False)
        anchor = getattr(explorer, "dockwidget", None)
        if anchor is None:
            return
        changed = False
        for name in LEFT_PANES:
            if name in done:
                continue
            plugin = window.get_plugin(name, error=False)
            dock = getattr(plugin, "dockwidget", None)
            if dock is None:
                continue
            if dock is not anchor and dock not in window.tabifiedDockWidgets(anchor):
                window.tabifyDockWidget(anchor, dock)
            done.append(name)
            changed = True
        if changed:
            anchor.raise_()
            CONF.set("bloodwork", "left_panes_placed", done)
    except Exception:  # noqa: BLE001 - layout repair must never break start-up
        pass


def _relax_bottom_panes(window) -> None:
    """The bottom panes' natural minimum heights (Debug ~270 px) would push a 768 px high window off the
    screen once the centre has its own minimum (the ROS 2 workspace): let them shrink to 120 px."""
    for name in ("bw_runner",) + BOTTOM_PANES:
        try:
            plugin = window.get_plugin(name, error=False)
            if plugin is not None:
                plugin.get_widget().setMinimumHeight(120)
        except Exception:  # noqa: BLE001
            pass


#: panes that belong to the centre tab group, next to the editor (the ROS 2 workspace is the design
#: surface of ROS 2 projects, like the form designer; bloodwork_ide.ros2_kind shows it per kind)
CENTRE_PANES = ()


def _place_centre_panes(window) -> None:
    """A layout saved when the ROS 2 pane lived in the right-hand column (or before it existed) puts it
    in a squeezed column of its own: tab it next to the editor, once per pane (remembered)."""
    try:
        from spyder.config.manager import CONF
        done = list(CONF.get("bloodwork", "centre_panes_placed", []) or [])
        editor = window.get_plugin("editor", error=False)
        anchor = getattr(editor, "dockwidget", None)
        if anchor is None:
            return
        changed = False
        for name in CENTRE_PANES:
            if name in done:
                continue
            plugin = window.get_plugin(name, error=False)
            dock = getattr(plugin, "dockwidget", None)
            if dock is None:
                continue
            if dock is not anchor and dock not in window.tabifiedDockWidgets(anchor):
                visible = dock.isVisible()
                if dock.isFloating():
                    dock.setFloating(False)
                window.tabifyDockWidget(anchor, dock)
                dock.setVisible(visible)
            done.append(name)
            changed = True
        if changed:
            CONF.set("bloodwork", "centre_panes_placed", done)
    except Exception:  # noqa: BLE001 - layout repair must never break start-up
        pass


#: panes of the bottom drawer (ide_layout.PANELS) and Spyder's own panes a Blood IDE never shows by itself
DRAWER_PANES = ("bw_runner", "bw_debug", "bw_terminal", "find_in_files")
SPYDER_PANES = ("ipython_console", "internal_console", "variable_explorer", "historylog", "help", "onlinehelp",
                "plots", "outline_explorer", "debugger", "profiler", "pylint", "project_explorer")


def close_drawer(window) -> None:
    """The window starts with nothing under the panes (the Smooth mock-up): the drawer (Output, Debug,
    Terminal, Find) and Spyder's own panes (IPython console, Variable explorer, History, Help, Plots, Outline...)
    are hidden whatever the saved window state (transient.ini) says. View > Panels, the status bar's Panels
    button, the shortcuts or a failed build open the drawer again."""
    for name in DRAWER_PANES + SPYDER_PANES:
        try:
            p = window.get_plugin(name, error=False)
            dock = getattr(p, "dockwidget", None) if p is not None else None
            if dock is None or not dock.isVisible():
                continue
            if hasattr(p, "toggle_view"):
                p.toggle_view(False)
            dock.hide()
        except Exception:  # noqa: BLE001 - layout repair must never break start-up
            pass


# --------------------------------------------------------------------------- layout
def _patch_layout() -> None:
    from spyder.api.plugins import Plugins
    from spyder.api.translations import _
    from spyder.plugins.layout import plugin as layout_plugin
    from spyder.plugins.layout.api import BaseGridLayoutType
    from spyder.plugins.layout.layouts import DefaultLayouts

    class BwLayout(BaseGridLayoutType):
        """The Smooth mock-up (2026-12-25, /data/tmp/smooth-mock/ide.html), the default in every theme:

            [ component palette bar: page tabs · one row of labelled tiles · filter ............... ]
            [ Structure ][ Design (form designer) ][ Code (editor) ][ Object Inspector ]
            [ Project   ][                        ][               ][                  ]
            ( Output · Debug · Terminal · Find: a hidden drawer, opened on demand )
        """

        ID = DefaultLayouts.SpyderLayout

        def __init__(self, parent_plugin):
            super().__init__(parent_plugin)
            self.add_area(["bw_palette"], row=0, column=0, col_span=4)
            self.add_area(["bw_structure"], row=1, column=0)
            self.add_area([Plugins.Explorer, "bw_git", Plugins.OutlineExplorer, Plugins.Projects],
                          row=2, column=0,
                          hidden_plugin_ids=["bw_git", Plugins.OutlineExplorer, Plugins.Projects])
            self.add_area(["bw_designer"], row=1, column=1, row_span=2, default=True)
            self.add_area([Plugins.Editor], row=1, column=2, row_span=2)
            self.add_area(["bw_inspector", "bw_agent"], row=1, column=3, row_span=2,
                          hidden_plugin_ids=["bw_agent"])
            # the drawer: hidden until View > Panels, the status bar's Panels button or a shortcut opens it
            self.add_area(["bw_runner", "bw_debug", "bw_terminal", Plugins.Find,
                           Plugins.IPythonConsole, Plugins.Console],
                          row=3, column=0, col_span=4, visible=False,
                          hidden_plugin_ids=["bw_debug", "bw_terminal", Plugins.Find,
                                             Plugins.Console, Plugins.IPythonConsole])
            # Structure / Project | Designer (the larger share) | Code | Inspector (shell._apply_proportions)
            self.set_column_stretch(0, 13)
            self.set_column_stretch(1, 40)
            self.set_column_stretch(2, 32)
            self.set_column_stretch(3, 15)
            self.set_row_stretch(0, 12)
            self.set_row_stretch(1, 30)
            self.set_row_stretch(2, 46)
            self.set_row_stretch(3, 12)

        def set_main_window_layout(self, main_window, dockable_plugins):
            super().set_main_window_layout(main_window, dockable_plugins)
            dock_bars(main_window)

        def get_name(self):
            return _("Bloodwork")

    layout_plugin.SpyderLayout = BwLayout


def dock_bars(window) -> None:
    """Spyder's grid puts every pane in the left dock area and cannot make one span all columns: the palette
    bar goes to the top dock area and the drawer (Output, Debug, Terminal, Find) to the bottom one, both
    owning the window's corners, so they run the full width (Qt saves this in the window state)."""
    from qtpy.QtCore import Qt
    try:
        for corner in (Qt.TopLeftCorner, Qt.TopRightCorner):
            window.setCorner(corner, Qt.TopDockWidgetArea)
        for corner in (Qt.BottomLeftCorner, Qt.BottomRightCorner):
            window.setCorner(corner, Qt.BottomDockWidgetArea)

        def dock(name):
            p = window.get_plugin(name, error=False)
            return getattr(p, "dockwidget", None) if p is not None else None
        pal = dock("bw_palette")
        if pal is not None and not pal.isFloating() and window.dockWidgetArea(pal) != Qt.TopDockWidgetArea:
            shown = pal.isVisible()
            window.addDockWidget(Qt.TopDockWidgetArea, pal)
            pal.setVisible(shown)
        anchor = None
        for name in ("bw_runner", "bw_debug", "bw_terminal", "find_in_files", "ipython_console", "internal_console"):
            d = dock(name)
            if d is None:
                continue
            if not d.isFloating() and window.dockWidgetArea(d) != Qt.BottomDockWidgetArea:
                shown = d.isVisible()
                if anchor is None:
                    window.addDockWidget(Qt.BottomDockWidgetArea, d)
                else:
                    window.tabifyDockWidget(anchor, d)
                d.setVisible(shown)
            anchor = anchor or d
    except Exception as exc:  # noqa: BLE001 - layout repair must never break start-up
        print("bloodwork: dock bars:", exc)


# --------------------------------------------------------------------------- editor
def _patch_editor() -> None:
    """Spyder opens a scratch ``temp.py`` when no files are open. Bloodwork opens the
    project's own files instead, and on a fresh configuration that temp-file load
    intermittently crashed start-up (the editor stack had no current editor yet)."""
    from spyder.plugins.editor.widgets.main_widget import EditorMainWidget

    EditorMainWidget._EditorMainWidget__load_temp_file = lambda self: None

    # Opening a Bloodwork project shows its forms and their code only (the shell opens them):
    # Spyder's project/session restore (files open when the folder was last used, the last
    # session's files) is skipped. Crash-recovered files still open.
    orig_setup = EditorMainWidget.setup_open_files

    def setup_open_files(self, close_previous_files=True):
        if bw_project_active(self):
            self.set_create_new_file_if_empty(False)
            recovered = list(getattr(getattr(self, "autosave", None), "recover_files_to_open", []) or [])
            if recovered:
                self.load(recovered)
            return
        try:
            return orig_setup(self, close_previous_files)
        except Exception as exc:  # noqa: BLE001 - one file failing to restore must not stop start-up
            print("bloodwork: could not restore the last session's files:", exc)
            return None
    EditorMainWidget.setup_open_files = setup_open_files


def bw_project_active(editor_widget=None) -> bool:
    """True when the IDE has (or is opening) a Bloodwork project: the active workspace folder or
    the project given on the command line has a ``package.blood``."""
    import os
    from pathlib import Path
    roots = [os.environ.get("BLOODWORK_OPEN")]
    try:
        roots.append(editor_widget.get_active_project_path() if editor_widget is not None else None)
    except Exception:  # noqa: BLE001
        pass
    try:   # the project Bloodwork reopens at start-up when no workspace is active
        from spyder.config.manager import CONF
        roots.append(CONF.get("bloodwork", "last_project", "") or None)
    except Exception:  # noqa: BLE001
        pass
    for r in roots:
        if not r:
            continue
        p = Path(r)
        for cand in [p] + list(p.parents):
            if (cand / "package.blood").is_file():
                return True
    return False



# --------------------------------------------------------------------------- language server
def _trace(direction: str, method: str, params) -> None:
    import json
    import os
    path = os.environ.get("BLOODWORK_LSP_TRACE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps({"dir": direction, "method": method, "params": params}, default=str)[:4000] + "\n")
    except Exception:  # noqa: BLE001
        pass


def _patch_lsp() -> None:
    """Spyder's LSP client fixes for the Blood language server (request ids, a byte-exact transport, tracing);
    Python's language server gets no slow linters (the IDE barely edits Python)."""
    from spyder.plugins.completion.providers.languageserver import client as lsp_client
    from spyder.plugins.completion.providers.languageserver import provider as lsp_provider

    cls = lsp_client.LSPClient
    orig_send = cls.send if hasattr(cls, "send") else None

    def send(self, method, params, kind):
        if self.language == "blood":
            _trace("out", method, params)
        # Spyder answers a server request (workDoneProgress/create, workspace/configuration,
        # client/registerCapability...) by setting its own request counter to the server's id, so
        # the client's next request ids restart at the server's small numbers and clash with
        # requests still pending: their replies (completion, go to definition...) are dropped or
        # handed to the wrong handler. Keep the client's own counter apart from reply ids.
        nxt = getattr(self, "_bw_next_id", None)
        if nxt is None:
            nxt = self._bw_next_id = self.request_seq
        if kind == lsp_client.MessageKind.RESPONSE:
            try:
                return orig_send(self, method, params, kind)   # id = the server's request id
            finally:
                self.request_seq = self._bw_next_id
        self.request_seq = nxt
        try:
            return orig_send(self, method, params, kind)
        finally:
            self._bw_next_id = self.request_seq

    if orig_send is not None:
        cls.send = send

    # The transport process reads the server through Bloodwork's byte-exact reader (lsp_transport.py):
    # Spyder's pexpect reader lost message boundaries with some servers and then died silently.
    orig_targs = cls.transport_args

    def transport_args(self):
        args = list(orig_targs.fget(self))
        for i, a in enumerate(args):
            if str(a).replace("\\", "/").endswith("languageserver/transport/main.py"):
                args[i:i + 1] = ["-m", "bloodwork_ide.lsp_transport"]
                break
        return args
    cls.transport_args = property(transport_args)

    import os
    if os.environ.get("BLOODWORK_LSP_TRACE") and hasattr(cls, "start"):
        orig_start = cls.start

        class _TracingSocket:
            """Logs every message the language server sends back (responses included)."""
            def __init__(self, sock):
                self._sock = sock

            def recv_pyobj(self, *a, **k):
                resp = self._sock.recv_pyobj(*a, **k)
                try:
                    _trace("in", resp.get("method") or f"response#{resp.get('id')}",
                           {k2: resp[k2] for k2 in ("id", "error", "result") if k2 in resp})
                except Exception:  # noqa: BLE001
                    pass
                return resp

            def __getattr__(self, name):
                return getattr(self._sock, name)

        def start(self, *a, **k):
            out = orig_start(self, *a, **k)
            if self.language == "blood" and getattr(self, "zmq_in_socket", None) is not None:
                self.zmq_in_socket = _TracingSocket(self.zmq_in_socket)
            return out
        cls.start = start

    try:   # BLOODWORK_LSP_TRACE=<file>: what the Blood server publishes (diagnostics), for diagnosis
        from spyder.plugins.completion.providers.languageserver.providers import document as doc_mod
        dcls = doc_mod.DocumentProvider
        orig_diag = dcls.process_document_diagnostics

        def process_document_diagnostics(self, response, *args):
            if self.language == "blood":
                _trace("in", "publishDiagnostics", response)
            return orig_diag(self, response, *args)
        process_document_diagnostics._handle = getattr(orig_diag, "_handle", None)
        dcls.process_document_diagnostics = process_document_diagnostics
    except Exception:  # noqa: BLE001
        pass


    pcls = lsp_provider.LanguageServerProvider
    orig_root = pcls.get_root_path

    def get_root_path(self, language):
        """The open Bloodwork project is the language servers' root (no Spyder workspace is opened)."""
        import os
        root = os.environ.get("BLOODWORK_OPEN")
        if root and os.path.isdir(root):
            return root
        return orig_root(self, language)
    pcls.get_root_path = get_root_path
    orig = pcls.generate_python_config

    def generate_python_config(self):
        cfg = orig(self)
        plugins = cfg["configurations"]["pylsp"]["plugins"]
        for slow in ("mccabe", "pydocstyle", "pycodestyle", "flake8", "pylint"):
            plugins.setdefault(slow, {})["enabled"] = False
        return cfg

    pcls.generate_python_config = generate_python_config


def _patch_blood_breakpoints() -> None:
    """Spyder's breakpoint gutter (F8 / click) is only attached to Python editors: Blood files get it
    too (the Debug pane sends them to gdb)."""
    try:
        from spyder.plugins.debugger import plugin as dbg_plugin
        from spyder.plugins.debugger.utils import breakpointsmanager as bm
    except Exception:  # noqa: BLE001
        return
    orig_is_py = dbg_plugin.Debugger._is_python_editor

    def _is_python_editor(self, codeeditor):
        if str(getattr(codeeditor, "filename", "") or "").endswith(".blood"):
            return True
        return orig_is_py(self, codeeditor)
    dbg_plugin.Debugger._is_python_editor = _is_python_editor

    orig_toggle = bm.BreakpointsManager.toogle_breakpoint

    def toogle_breakpoint(self, *args, **kwargs):
        ed = self.editor
        if str(getattr(ed, "filename", "") or "").endswith(".blood") and not ed.is_python_like():
            ed.is_python_like = lambda: True
            try:
                return orig_toggle(self, *args, **kwargs)
            finally:
                del ed.is_python_like
        return orig_toggle(self, *args, **kwargs)
    bm.BreakpointsManager.toogle_breakpoint = toogle_breakpoint


def _patch_completion_insert() -> None:
    """Spyder turns an LSP completion's ``textEdit`` range into editor positions with
    ``get_position_line_number``, which moves ``col + 1`` characters: one too far. When a server sends
    a range on every item, an item accepted at the end of a line went to the start of the next
    line ("Enter jumps to the next line"). Convert the range here (LSP columns are UTF-16 code
    units, the same as Qt's positions) and hand Spyder plain positions."""
    from spyder.plugins.editor.widgets import base

    orig = base.TextEditBaseWidget.insert_completion

    def to_pos(editor, p):
        block = editor.document().findBlockByNumber(p["line"])
        if not block.isValid():
            return editor.document().characterCount() - 1
        return block.position() + max(0, min(p["character"], block.length() - 1))

    def insert_completion(self, completion, completion_position):
        if isinstance(completion, dict) and isinstance(completion.get("textEdit"), dict):
            rng = completion["textEdit"].get("range")
            if isinstance(rng, dict) and isinstance(rng.get("start"), dict):
                completion = dict(completion)
                completion["textEdit"] = dict(completion["textEdit"])
                completion["textEdit"]["range"] = {"start": to_pos(self, rng["start"]),
                                                   "end": to_pos(self, rng["end"])}
        return orig(self, completion, completion_position)

    base.TextEditBaseWidget.insert_completion = insert_completion


def _patch_fallback_keywords() -> None:
    """Spyder's fallback completer takes keywords straight from the Pygments lexer; for some languages that
    list also holds ``words(...)`` groups and token types, and its ``.lower()`` on them raised on
    every completion request in such a file. Expand the groups and keep only strings."""
    from pygments.lexer import words
    from spyder.plugins.completion.providers.fallback import actor

    orig = actor.get_keywords

    def get_keywords(lexer):
        out = []
        for k in orig(lexer):
            if isinstance(k, words):
                out.extend(w for w in k.words if isinstance(w, str))
            elif isinstance(k, str):
                out.append(k)
        return list(dict.fromkeys(out))

    actor.get_keywords = get_keywords


# --------------------------------------------------------------------------- consoles
def _patch_kernel_env() -> None:
    """Consoles (and so Debug, F5) run user code with the apps' Qt binding: PySide6."""
    from spyder.plugins.ipythonconsole.utils import kernelspec as ks
    prop = ks.SpyderKernelSpec.env

    def setter(self, env_vars):
        env_vars = dict(env_vars)
        env_vars["QT_API"] = "pyside6"
        prop.fset(self, env_vars)

    ks.SpyderKernelSpec.env = property(prop.fget, setter)


# --------------------------------------------------------------------------- restart
def _patch_restart() -> None:
    """Every restart path (Restart action, reset to defaults, "restart required" prompts)
    relaunches Bloodwork through its launcher, never ``spyder``."""
    import json
    import os

    from spyder.api.plugins import Plugins
    from spyder.plugins.application import plugin as app_plugin

    from . import restart as restart_mod

    def restart(self, reset=False, close_immediately=False):
        console = self.get_plugin(Plugins.Console, error=False)
        argv = restart_mod.restart_argv(json.loads(os.environ.get("BLOODWORK_ARGV", "[]")), os.environ.get("BLOODWORK_OPEN"))
        if self.main.closing(True, close_immediately=close_immediately):
            restart_mod.spawn_restart(argv, reset)
            if console is not None:
                console.quit()
            else:
                from qtpy.QtWidgets import QApplication
                QApplication.quit()

    app_plugin.Application.restart = restart


# --------------------------------------------------------------------------- errors
def _patch_errors() -> None:
    """Internal errors: log to stderr and show a neutral Bloodwork dialog (no Spyder issue
    reporter, no GitHub submission)."""
    import sys

    from qtpy.QtWidgets import (QApplication, QDialog, QDialogButtonBox, QLabel, QPlainTextEdit,
                                QVBoxLayout)
    from spyder.plugins.console.widgets import main_widget as cmw

    def handle_exception(self, error_data, sender=None):
        text = error_data.get("text") or ""
        if not text.strip() or getattr(self, "dismiss_error", False):
            return
        # The real stderr: Spyder's sys.stderr feeds this handler again (endless recursion).
        err = sys.__stderr__
        if err is not None:
            err.write("[bloodwork internal error]\n" + text + "\n")
            err.flush()
        if not error_data.get("is_traceback", False):
            return
        dlg = getattr(self, "_bw_error_dlg", None)
        if dlg is None:
            dlg = QDialog(self)
            dlg.setWindowTitle("Bloodwork \u2014 internal problem")
            lay = QVBoxLayout(dlg)
            lay.addWidget(QLabel("<b>Bloodwork encountered an internal problem.</b><br>"
                                 "Your work is not lost. The details below can be copied into a bug report."))
            dlg._text = QPlainTextEdit()
            dlg._text.setReadOnly(True)
            lay.addWidget(dlg._text)
            bb = QDialogButtonBox(QDialogButtonBox.Close)
            copy = bb.addButton("Copy details", QDialogButtonBox.ActionRole)
            copy.clicked.connect(lambda: QApplication.clipboard().setText(dlg._text.toPlainText()))
            bb.rejected.connect(dlg.hide)
            lay.addWidget(bb)
            dlg.resize(720, 420)
            self._bw_error_dlg = dlg
        dlg._text.appendPlainText(text)
        dlg.show()
        dlg.raise_()

    cmw.ConsoleWidget.handle_exception = handle_exception


def _patch_no_untitled() -> None:
    """Spyder's editor opens a new ``untitledN.py`` whenever its last file is closed (and turns that
    back on after every project switch). In Bloodwork the designer is the home screen, so an empty
    editor is fine: never create those files."""
    try:
        from spyder.plugins.editor.widgets.editorstack.editorstack import EditorStack
    except Exception:  # noqa: BLE001 - layout differs between versions
        return
    EditorStack.create_new_file_if_empty = property(lambda self: False, lambda self, value: None)


def _patch_input_method_query() -> None:
    """Typing lag: Spyder's ``inputMethodQuery`` (for Chinese input methods) set the cursor width to 1 and back on
    every query, and Qt asks a dozen queries per keystroke; each width change repaints and makes the editor's panels
    lay themselves out again. An input method needs only the cursor's place: no width changes at all, the two
    rectangle queries' rectangle widened to 1 where the editor draws its own cursor (width 0)."""
    from qtpy.QtCore import QPoint, Qt
    from qtpy.QtWidgets import QPlainTextEdit, QTextEdit
    from spyder.widgets import mixins

    rect_queries = (Qt.ImCursorRectangle, Qt.ImInputItemClipRectangle)

    def base(self, query):
        if isinstance(self, QPlainTextEdit):
            return QPlainTextEdit.inputMethodQuery(self, query)
        return QTextEdit.inputMethodQuery(self, query)

    def inputMethodQuery(self, query):  # noqa: N802
        if query not in rect_queries:
            return base(self, query)
        # The cursor's place is all an input method needs: no width change (each one repainted), the rectangle
        # widened to 1 when the editor draws its own cursor (width 0).
        rect = self.cursorRect() if query == Qt.ImInputItemClipRectangle else base(self, query)
        if query == Qt.ImInputItemClipRectangle:
            margins = self.viewportMargins()
            rect.moveTopLeft(rect.topLeft() + QPoint(margins.left(), margins.top()))
        if hasattr(rect, "width") and rect.width() < 1:
            rect.setWidth(1)
        return rect

    mixins.BaseEditMixin.inputMethodQuery = inputMethodQuery


def apply(theme: str = "dark") -> None:
    """Apply all patches. Must run after ``spyder.config.manager.CONF`` is configured and
    before ``spyder.app.mainwindow`` creates the window."""
    global _APPLIED, THEME
    if _APPLIED:
        return
    _APPLIED = True
    THEME = theme
    _patch_theme(theme)
    _patch_branding()
    _patch_layout()
    _patch_editor()
    _patch_input_method_query()
    _patch_no_untitled()
    _patch_errors()
    _patch_restart()
    _patch_lsp()
    from .blood_lang import apply as _blood_apply
    _blood_apply()
    _patch_fallback_keywords()
    _patch_completion_insert()
    _patch_blood_breakpoints()
    _patch_startup_speed()


# --------------------------------------------------------------------------- start-up speed
_DEFERRED_SAVES: dict | None = None


def defer_config_saves() -> None:
    """Spyder rewrites its whole .ini file on every ``CONF.set`` (about 300 times while starting: seconds on a
    busy machine). From here until :func:`flush_config_saves` (the window appearing, or exit) a set only marks
    its file; each file is written once at the end."""
    global _DEFERRED_SAVES
    if _DEFERRED_SAVES is not None:
        return
    import atexit
    from spyder.config.user import DefaultsConfig
    _DEFERRED_SAVES = {}
    orig = DefaultsConfig._save
    if getattr(orig, "_bw_deferring", False):
        orig = orig._bw_orig

    def _save(self):
        if _DEFERRED_SAVES is None:
            return orig(self)
        _DEFERRED_SAVES[id(self)] = self
    _save._bw_deferring = True
    _save._bw_orig = orig
    DefaultsConfig._save = _save
    atexit.register(flush_config_saves)


def flush_config_saves() -> None:
    """Write every .ini file changed while saves were deferred, and save directly from now on."""
    global _DEFERRED_SAVES
    pending, _DEFERRED_SAVES = _DEFERRED_SAVES, None
    if not pending:
        return
    from spyder.config.user import DefaultsConfig
    for conf in pending.values():
        try:
            DefaultsConfig._save(conf)
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: could not save settings:", exc)


def _patch_startup_speed() -> None:
    """The largest start-up costs Bloodwork does not need (measured with cProfile, docs in reveal_window)."""
    # 1. The IPython console starts a Python kernel (a subprocess, then seconds of prompt handling on the GUI
    # thread) for a pane Bloodwork hides and never uses. The plugin stays loaded (the debugger needs it); a
    # console starts only when something asks the plugin for one.
    try:
        from spyder.plugins.ipythonconsole.plugin import IPythonConsole
        IPythonConsole.on_mainwindow_visible = lambda self: None
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: console start-up:", exc)
    # 2. Every SpyderMenu (and each toolbar's overflow menu) builds the same qstylizer style sheet, slowly
    # (~110 menus). The text is built once per menu class; the editable qstylizer object only when a menu
    # actually changes its sheet (the editor's todo/warning menus).
    try:
        from spyder.api.widgets.menus import SpyderMenu
        orig = SpyderMenu._generate_stylesheet.__func__
        cache: dict = {}

        class LazyCss:
            def __init__(self, cls, text):
                self._cls, self._text, self._real = cls, text, None

            def _sheet(self):
                if self._real is None:
                    self._real = orig(self._cls)
                return self._real

            def toString(self):  # noqa: N802 (qstylizer API)
                return self._text if self._real is None else self._real.toString()

            def __getitem__(self, key):
                return self._sheet()[key]

            def __getattr__(self, name):
                return getattr(self._sheet(), name)

        def _generate_stylesheet(cls):
            try:
                from spyder.api.fonts import SpyderFontType
                key = (cls, cls.get_font(SpyderFontType.Interface).toString())
            except Exception:  # noqa: BLE001
                return orig(cls)
            if key not in cache:
                cache[key] = orig(cls).toString()
            return LazyCss(cls, cache[key])
        SpyderMenu._generate_stylesheet = classmethod(_generate_stylesheet)
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: menu styles:", exc)
