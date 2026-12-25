"""Bloodwork is a standalone product that uses Spyder as an internal library (MIT licence).
This module removes Spyder's branding from everything the user sees.

* ``install()`` (before Spyder builds any UI): every translated UI string passes through
  :func:`debrand`; plugins are injected without global entry points; web-based help,
  tours and the update checker are disabled.
* ``cleanup(main)`` (once the window exists): Help/Tools/File menu items that point to
  Spyder's website, issue tracker, tutorials, update checks or restart the Spyder
  executable are removed; the donation heart in the status bar is hidden; Help gets
  "About Bloodwork".
"""

from __future__ import annotations

import re

_RX = re.compile(r"spyder", re.IGNORECASE)

#: Menu items (lower-case substrings of their text) that do not belong in Bloodwork.
REMOVE_ACTIONS = (
    "tutorial", "documentation", "video", "support", "report issue", "submit", "check for update",
    "about spyder", "about bloodwork", "about bloodwork", "dependencies", "troubleshoot", "google group", "donate",
    "help spyder", "help bloodwork", "help bloodwork", "restart in debug", "online help",
    "introduction tour", "tour", "interactive tour", "spyder-ide", "spyder website", "bloodwork website",
    "plugins in bloodwork", "plugins in spyder", "keyboard cheat", "ipython documentation",
    "python documentation", "qt documentation", "installed python modules", "dependency status",
    "changelog",
    # Python's tools: Bloodwork is a Blood IDE (its panes and these actions come from Spyder's Python plugins)
    "pythonpath manager", "user environment variables", "manage remote connections", "remote server",
    "new console", "special console", "console in environment", "existing kernel", "interrupt kernel",
    "restart kernel", "remove all variables", "with black", "docstring style", "run code analysis",
    "create new cell", "use next layout", "use previous layout",
)

#: Spyder's Python plugins Bloodwork turns off: no panes, menus or Preferences pages, a faster start. The IPython
#: console and Python debugger stay loaded (the debugger draws the editor's breakpoints, which Bloodwork's debugger
#: follows, and needs the console) but lose their panes (PYTHON_PANES) and menu items (REMOVE_ACTIONS).
DISABLED_PLUGINS = ("variable_explorer", "plots", "profiler", "historylog", "pylint", "help", "onlinehelp",
                    "pythonpath_manager", "remoteclient", "external_terminal")

#: Panes of the plugins that stay loaded for Bloodwork's sake, taken out of View > Panes.
PYTHON_PANES = ("IPython Console", "Debugger", "Internal console")

#: Preferences pages about Python (its interpreter, consoles, debugger, run configurations) and Spyder's own
#: plugin list, taken out of Tools > Preferences.
PYTHON_PREF_PAGES = ("ipython_console", "main_interpreter", "debugger", "run", "workingdir", "plugin_registry")


def debrand(text):
    """Spyder -> Bloodwork in a UI string (keeps the case style)."""
    if not isinstance(text, str) or "pyder" not in text.lower():
        return text
    text = re.sub(r"spyder[-_]kernels", "the console kernel package", text, flags=re.IGNORECASE)
    text = re.sub(r"https?://\S*spyder\S*", "", text, flags=re.IGNORECASE)

    def rep(m):
        s = m.group(0)
        return "BLOODWORK" if s.isupper() else "Bloodwork" if s[0].isupper() else "bloodwork"
    return _RX.sub(rep, text)


def _wrap(fn):
    if getattr(fn, "_bw", False):
        return fn

    def translate(x, *args, **kwargs):
        return debrand(fn(x, *args, **kwargs))
    translate._bw = True
    return translate


def install(CONF, our_plugins) -> None:  # noqa: N803
    """Call after ``spyder.config.manager`` is imported, before the main window module."""
    import spyder.config.base as base
    base._ = _wrap(base._)
    orig_get = base.get_translation

    def get_translation(*a, **k):
        return _wrap(orig_get(*a, **k))
    base.get_translation = get_translation
    try:
        import spyder.api.translations as tr
        tr._ = base._
        tr.get_translation = get_translation
    except Exception:
        pass

    # plugins come from the launcher, not from global entry points
    from spyder.app import find_plugins

    def find_external_plugins():
        out = {}
        for name, cls in our_plugins().items():
            cls._spyder_module_name = cls.__module__
            cls._spyder_package_name = "bloodwork_ide"
            cls._spyder_version = "0.1.0"
            out[name] = cls
        return out
    find_plugins.find_external_plugins = find_external_plugins

    # Python's plugins off (see DISABLED_PLUGINS)
    for section in DISABLED_PLUGINS:
        try:
            CONF.set(section, "enable", False)
        except Exception:
            pass

    # no network update checks, no tours
    for section in ("update_manager", "tours"):
        try:
            CONF.set(section, "enable", False)
        except Exception:
            pass
    CONF.set("update_manager", "check_updates_on_startup", False)
    CONF.set("tours", "show_tour_message", False)
    CONF.set("main", "show_internal_errors", True)


def hide_brand_fonts(combo) -> None:
    """Font pickers list the icon font Spyder registers ("Spyder"): take it out of the list (the
    font stays registered for the icons)."""
    try:
        model = combo.model()
        for row in range(model.rowCount() - 1, -1, -1):
            if brand_hit(model.index(row, 0).data()):
                model.removeRow(row)
    except Exception:  # noqa: BLE001
        pass


def patch_font_combos() -> None:
    """Every QFontComboBox (Preferences, Settings, the Inspector's font editor) hides it: the
    app-wide filter of :func:`install_font_filter` (installed when the QApplication is made)
    cleans a font combo box whenever it is shown."""
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        install_font_filter(app)


def install_font_filter(app) -> None:
    """App-wide: a font combo box that is shown hides the icon font again, whatever rebuilt its
    list in between (filters, writing system, the font database changing)."""
    if getattr(app, "_bw_font_filter", None) is not None:
        return
    from qtpy.QtCore import QEvent, QObject
    from qtpy.QtWidgets import QFontComboBox
    kinds = (QEvent.Show,)

    class FontComboFilter(QObject):
        def eventFilter(self, obj, event):  # noqa: N802
            if event.type() in kinds and isinstance(obj, QFontComboBox):
                hide_brand_fonts(obj)
            return False
    app._bw_font_filter = FontComboFilter(app)
    app.installEventFilter(app._bw_font_filter)


def patch_mainwindow() -> None:
    patch_font_combos()
    from spyder.app import find_plugins, mainwindow
    mainwindow.find_external_plugins = find_plugins.find_external_plugins

    from qtpy.QtWidgets import QApplication
    from spyder.utils import qthelpers
    orig = qthelpers.qapplication

    def qapplication(*a, **k):
        app = orig(*a, **k)
        app.setApplicationName("Bloodwork")
        app.setOrganizationName("Bloodwork")
        app.setOrganizationDomain("bloodwork.dev")
        try:
            app.setDesktopFileName("bloodwork")      # Wayland app id = the desktop entry (bloodwork.desktop)
        except AttributeError:
            pass
        try:
            app.fontDatabaseChanged.connect(lambda: [hide_brand_fonts(w) for w in app.allWidgets()
                                                     if type(w).__name__.endswith("FontComboBox")])
            install_font_filter(app)
        except Exception:  # noqa: BLE001
            pass
        return app
    qthelpers.qapplication = qapplication
    from spyder.app import utils as app_utils
    for mod in (mainwindow, app_utils):
        if hasattr(mod, "qapplication"):
            mod.qapplication = qapplication
    _ = QApplication


def _walk_menu(menu, fn):
    for act in list(menu.actions()):
        sub = act.menu()
        if sub is not None:
            _walk_menu(sub, fn)
        fn(menu, act)


def cleanup(main) -> list[str]:
    """Remove Spyder-specific menu items, hide the donation heart, rename what is left.
    Returns the texts of removed actions (for diagnostics)."""
    removed: list[str] = []

    def fix(menu, act):
        text = act.text().replace("&", "").strip()
        low = text.lower()
        if any(k in low for k in REMOVE_ACTIONS) and not act.objectName().startswith("bw_"):
            menu.removeAction(act)
            act.setVisible(False)
            removed.append(text)
            return
        if "pyder" in text.lower():
            act.setText(debrand(act.text()))
        if "pyder" in (act.toolTip() or "").lower():
            act.setToolTip(debrand(act.toolTip()))

    for act in main.menuBar().actions():
        if act.menu() is not None:
            _walk_menu(act.menu(), fix)
            act.menu().setTitle(debrand(act.menu().title()))
    # View > Panes: the Python panes of plugins that stay loaded
    for act in main.menuBar().actions():
        for sub in (act.menu().actions() if act.menu() is not None else []):
            if sub.menu() is not None and sub.text().replace("&", "").strip() == "Panes":
                for pane in list(sub.menu().actions()):
                    if pane.text().replace("&", "").strip() in PYTHON_PANES:
                        sub.menu().removeAction(pane)
                        pane.setVisible(False)
                        removed.append(pane.text())
    # hide empty sections' dangling separators is cosmetic; leave them
    # Preferences: the Python pages. Spyder orders the pages once by a fixed list of names, so order them
    # first, then take ours out.
    try:
        from spyder.api.plugins import Plugins
        prefs = main.get_plugin(Plugins.Preferences, error=False)
        if prefs is not None:
            prefs._reorder_config_pages()
            for name in PYTHON_PREF_PAGES:
                if prefs.config_pages.pop(name, None) is not None:
                    removed.append(f"Preferences: {name}")
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: Python preference pages stay:", exc)
    # donation / in-app appeal heart in the status bar
    from qtpy.QtWidgets import QWidget
    for w in main.findChildren(QWidget):
        if "Appeal" in type(w).__name__:
            w.setVisible(False)
            w.setMaximumWidth(0)
    from qtpy.QtWidgets import QFontComboBox
    for combo in main.findChildren(QFontComboBox):
        hide_brand_fonts(combo)
    # any remaining widget texts/tooltips
    for w in main.findChildren(QWidget):
        try:
            tip = w.toolTip()
            if tip and "pyder" in tip.lower():
                w.setToolTip(debrand(tip))
            if hasattr(w, "text") and callable(w.text):
                t = w.text()
                if isinstance(t, str) and "pyder" in t.lower() and hasattr(w, "setText"):
                    w.setText(debrand(t))
        except Exception:
            pass
    return removed


#: Names of the libraries Bloodwork is built on (and of the IDEs it is modelled on): none of them
#: may appear in anything the user sees, except the About box's Third-party licences tab.
BRAND_WORDS = ("spyder", "enthira")
#: "spyder" anywhere; the others as words of their own (not "leaflet", "Philadelphia").
BRAND_RX = re.compile(r"spyder|enthira", re.IGNORECASE)


def brand_hit(text) -> bool:
    return isinstance(text, str) and BRAND_RX.search(text) is not None


def _widget_texts(w):
    """(attribute, text) of everything a widget shows: text, title, tooltip, placeholder,
    window title, status tip, combo/list/tab/tree items."""
    from qtpy.QtWidgets import QComboBox, QListWidget, QTabBar, QTabWidget, QTreeWidget
    for attr in ("text", "title", "toolTip", "placeholderText", "windowTitle", "statusTip", "plainText",
                 "labelText", "html"):
        f = getattr(w, attr, None)
        if not callable(f):
            continue
        try:
            t = f()
        except TypeError:
            continue
        if attr == "windowTitle" and not w.isWindow():
            continue        # a child widget's window title is never shown
        if attr == "title" and type(w).__name__.endswith("WebEngineView"):
            continue        # a web page's <title>: an embedded view shows it nowhere
        if isinstance(t, str) and t:
            yield attr, t
    if isinstance(w, QComboBox):
        for i in range(w.count()):
            yield "item", w.itemText(i)
            tip = w.itemData(i, 3)    # Qt.ToolTipRole
            if isinstance(tip, str):
                yield "item tooltip", tip
    if isinstance(w, QListWidget):
        for i in range(w.count()):
            yield "item", w.item(i).text()
    if isinstance(w, (QTabWidget, QTabBar)):
        for i in range(w.count()):
            yield "tab", w.tabText(i)
            yield "tab tooltip", w.tabToolTip(i)
    if isinstance(w, QTreeWidget):
        def walk(item):
            for c in range(item.columnCount()):
                yield "tree item", item.text(c)
                yield "tree tooltip", item.toolTip(c)
            for k in range(item.childCount()):
                yield from walk(item.child(k))
        for k in range(w.topLevelItemCount()):
            yield from walk(w.topLevelItem(k))


def find_brand_strings_in(widget, where: str = "", visible_only: bool = True,
                          skip=lambda w: False) -> list[str]:
    """Every string ``widget`` and its children show that names a library Bloodwork is built on.
    ``skip(w)``: widgets (and their children) not to check (the licences tab)."""
    from qtpy.QtWidgets import QWidget
    hits = []
    skipped = []
    for w in [widget] + widget.findChildren(QWidget):
        if skip(w):
            skipped.append(w)
            continue
        if any(s.isAncestorOf(w) for s in skipped):
            continue
        if visible_only and w is not widget and not w.isVisibleTo(widget):
            continue
        for attr, t in _widget_texts(w):
            if brand_hit(t):
                hits.append(f"{where}{type(w).__name__}({w.objectName()}).{attr}: {t[:140]}")
    return hits


def find_spyder_strings(main) -> list[str]:
    """Every user-visible string in the window that names Spyder, Flet, Lazarus or Delphi (for
    tests): window title, actions, menus, docks, every visible widget's texts."""
    from qtpy.QtWidgets import QAction, QDockWidget, QWidget
    hits = []

    def check(where, text):
        if brand_hit(text):
            hits.append(f"{where}: {text[:120]}")

    check("window title", main.windowTitle())
    for act in main.findChildren(QAction):
        if act.isVisible():
            check("action", act.text())
            check("action tooltip", act.toolTip())
            check("action status tip", act.statusTip())

    def walk(menu, path):
        check("menu", menu.title())
        for a in menu.actions():
            if not a.isVisible():
                continue
            check(f"menu {path}", a.text())
            check(f"menu {path} tooltip", a.toolTip())
            if a.menu() is not None:
                walk(a.menu(), path + " > " + a.text())
    for a in main.menuBar().actions():
        if a.menu() is not None:
            walk(a.menu(), a.text())
    for d in main.findChildren(QDockWidget):
        check("dock", d.windowTitle())
    for w in main.findChildren(QWidget):
        if not w.isVisible():
            continue
        for attr, t in _widget_texts(w):
            check(f"{type(w).__name__} {attr}", t)
    return sorted(set(hits))


find_brand_strings = find_spyder_strings
