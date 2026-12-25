"""Picking the IDE theme: View > Theme, the status bar's "Theme:" item (click it) and Tools > Options.

The choice is saved in the config (bloodwork/ide_theme, ide_theme_follow_system, ide_accent, reduce_motion) and
applied at start-up by the launcher. Spyder bakes colours into its widgets when it creates them, so a theme or
accent change asks to restart (one click; the project reopens); "Reduce motion" applies at once.
"""

from __future__ import annotations

from qtpy.QtCore import QEvent, QObject, QPoint, Qt
from qtpy.QtWidgets import QAction, QActionGroup, QMenu, QMessageBox

from . import theme as zt


def _conf():
    from spyder.config.manager import CONF
    return CONF


def current_choice(CONF=None) -> dict:  # noqa: N803
    CONF = CONF or _conf()
    return {"theme": CONF.get("bloodwork", "ide_theme", "") or zt.active_theme(),
            "follow": bool(CONF.get("bloodwork", "ide_theme_follow_system", False)),
            "accent": CONF.get("bloodwork", "ide_accent", "") or "",
            "reduce_motion": bool(CONF.get("bloodwork", "reduce_motion", False))}


def shown_theme(choice: dict) -> str:
    """The theme the choice shows now (Follow the system picks the family's light or dark one)."""
    if choice["follow"]:
        from .launcher import resolve_theme
        return zt.paired_theme(choice["theme"], resolve_theme("system"))
    return choice["theme"]


def needs_restart(choice: dict) -> bool:
    return shown_theme(choice) != zt.active_theme() or (choice["accent"] or "") != _running_accent()


def _running_accent() -> str:
    # Smooth's default accent is Bloodcell red (the mock-up): an empty choice and "red" look the same there
    a = zt.accent_key()
    return "" if zt.is_smooth() and a == zt.SMOOTH_ACCENT else a


def save_choice(CONF=None, **new) -> bool:  # noqa: N803
    """Store ``new`` (theme / follow / accent / reduce_motion); True when a restart is needed to show it."""
    CONF = CONF or _conf()
    choice = current_choice(CONF)
    if new.get("accent") == zt.SMOOTH_ACCENT and zt.is_smooth(new.get("theme") or choice["theme"]):
        new["accent"] = ""
    choice.update({k: v for k, v in new.items() if v is not None})
    if zt.theme_info(choice["theme"])[3] == "macos" and zt.theme_info(zt.active_theme())[3] != "macos":
        CONF.set("bloodwork", "ide_look_font_applied", False)     # the macOS looks bring Inter once
    CONF.set("bloodwork", "ide_theme", choice["theme"])
    CONF.set("bloodwork", "ide_theme_follow_system", bool(choice["follow"]))
    CONF.set("bloodwork", "ide_accent", choice["accent"] or "")
    CONF.set("bloodwork", "reduce_motion", bool(choice["reduce_motion"]))
    zt.set_reduce_motion(bool(choice["reduce_motion"]))
    return needs_restart(choice)


def ask_restart(main, what: str = "The new theme is saved") -> bool:
    """'Restart now?' (Spyder fixes colours when it creates its widgets). True when the IDE restarts."""
    box = QMessageBox(main)
    box.setWindowTitle("Theme")
    box.setIcon(QMessageBox.Information)
    box.setText(f"{what}. Restart Bloodwork to apply it?")
    box.setInformativeText("Your project and open files come back after the restart.")
    now = box.addButton("Restart Now", QMessageBox.AcceptRole)
    box.addButton("Later", QMessageBox.RejectRole)
    box.setDefaultButton(now)
    box.exec_() if hasattr(box, "exec_") else box.exec()
    if box.clickedButton() is not now:
        return False
    restart(main)
    return True


def restart(main) -> None:
    from spyder.api.plugins import Plugins
    app = main.get_plugin(Plugins.Application, error=False)
    if app is not None:
        app.restart()


def choose(main, **new) -> None:
    if save_choice(**new):
        ask_restart(main, "The accent colour is saved" if set(new) == {"accent"} else "The new theme is saved")
    refresh_status(main)


def theme_menu(main, parent=None) -> QMenu:
    """View > Theme: every theme (checked = the saved choice), Follow the system, Accent, Reduce motion."""
    m = QMenu("&Theme", parent)
    m.setObjectName("bw_theme_menu")
    m.aboutToShow.connect(lambda: _fill(main, m))
    _fill(main, m)
    return m


def _fill(main, m: QMenu) -> None:
    m.clear()
    c = current_choice()
    group = QActionGroup(m)
    fam_prev = None
    for tid, label, mode, fam in zt.THEME_LIST:
        if fam_prev is not None and (fam == "smooth") != (fam_prev == "smooth"):
            m.addSeparator()
        fam_prev = fam
        a = QAction(label, m)
        a.setCheckable(True)
        a.setChecked(tid == c["theme"])
        a.setData(tid)
        a.triggered.connect(lambda _=False, t=tid: choose(main, theme=t))
        group.addAction(a)
        m.addAction(a)
    m.addSeparator()
    follow = QAction("Follow the System Light/Dark", m)
    follow.setCheckable(True)
    follow.setChecked(c["follow"])
    follow.setToolTip("Switch between the light and dark theme of the same family with the desktop")
    follow.triggered.connect(lambda on: choose(main, follow=bool(on)))
    m.addAction(follow)
    acc = m.addMenu("Accent Colour")
    agroup = QActionGroup(acc)
    for label, key in zt.ACCENT_CHOICES:
        a = QAction(label + (" (blue on Smooth)" if not key else ""), acc)
        a.setCheckable(True)
        a.setChecked((c["accent"] or "") == key)
        a.triggered.connect(lambda _=False, k=key: choose(main, accent=k))
        agroup.addAction(a)
        acc.addAction(a)
    rm = QAction("Reduce Motion", m)
    rm.setCheckable(True)
    rm.setChecked(c["reduce_motion"])
    rm.setToolTip("No hover fades or sliding notifications (applies at once)")
    rm.triggered.connect(lambda on: save_choice(reduce_motion=bool(on)))
    m.addAction(rm)
    m.addSeparator()
    more = QAction("Theme Settings…", m)
    more.triggered.connect(lambda: _open_settings(main))
    m.addAction(more)


def _open_settings(main) -> None:
    from spyder.api.plugin_registration.registry import PLUGIN_REGISTRY
    shell = PLUGIN_REGISTRY.get_plugin("bw_shell") if "bw_shell" in PLUGIN_REGISTRY else None
    if shell is not None and hasattr(shell, "settings"):
        shell.settings()


def status_text(z: dict) -> str:
    acc = zt.accent_key()
    dot = f"<span style='color:{z.get('accent_text', z['accent'])}'>●</span>&nbsp;" if acc else ""
    return (f"Theme: {dot}<b style='color:{z['text']}; font-weight:500'>"
            f"{zt.theme_label(zt.active_theme())}</b>&nbsp;▾")


def refresh_status(main) -> None:
    from qtpy.QtWidgets import QLabel
    lab = main.findChild(QLabel, "bw_status_theme")
    if lab is not None:
        mode = zt.theme_mode(zt.active_theme())
        lab.setText(status_text(zt.ZED[mode]))


class _StatusClick(QObject):
    """The status bar's theme item opens the theme menu."""

    def __init__(self, main, label):
        super().__init__(label)
        self.main, self.label = main, label
        label.setCursor(Qt.PointingHandCursor)
        label.setToolTip("Change the IDE theme (also View › Theme)")
        label.installEventFilter(self)

    def eventFilter(self, obj, e):  # noqa: N802
        if e.type() == QEvent.MouseButtonRelease and e.button() == Qt.LeftButton:
            m = theme_menu(self.main, self.label)
            tl = self.label.mapToGlobal(self.label.rect().topLeft())
            m.exec_(QPoint(tl.x(), tl.y() - m.sizeHint().height()))
            return True
        return False


def install(main) -> None:
    """After the main window is up: the clickable status item, the Smooth chrome and its build pill."""
    from qtpy.QtWidgets import QLabel
    lab = main.findChild(QLabel, "bw_status_theme")
    if lab is not None and not hasattr(lab, "_bw_theme_click"):
        lab._bw_theme_click = _StatusClick(main, lab)
    zt.set_reduce_motion(bool(_conf().get("bloodwork", "reduce_motion", False)))
    try:
        from . import smooth_chrome
        parts = smooth_chrome.install(main)
        if parts:
            runner = main.get_plugin("bw_runner", error=False)
            sig = getattr(runner, "sig_finished", None)
            if sig is not None and not getattr(main, "_bw_pill_hooked", False):
                main._bw_pill_hooked = True
                sig.connect(lambda what, code, r=runner: _build_pill(main, r, what, code))
    except Exception as exc:  # noqa: BLE001
        print("bloodwork: smooth chrome:", exc)


def _build_pill(main, runner, what: str, code: int) -> None:
    from . import smooth_chrome
    if what in ("logcat",):
        return
    ok = code == 0
    name = ""
    try:
        name = runner.project.root.name if getattr(runner, "project", None) is not None else ""
    except Exception:  # noqa: BLE001
        pass
    verb = {"build": "Built", "check": "Checked", "run": "Ran", "package": "Packaged"}.get(what, what.capitalize())
    title = f"{verb} {name}".strip() if ok else f"{what.capitalize()} failed"
    try:
        sub = runner.get_widget().status.text()
    except Exception:  # noqa: BLE001
        sub = f"exit {code}"
    smooth_chrome.notify(main, title, sub, "ok" if ok else "bad")
