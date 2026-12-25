"""IDE themes: the registry (View > Theme), Smooth Dark / Smooth Light tokens and contrast, accents, the saved
choice, and the Smooth chrome (wallpaper backdrop, islands, tile motion, pill)."""

from __future__ import annotations

import pytest

from bloodwork_ide import theme as T


@pytest.fixture(autouse=True)
def _restore_theme():
    yield
    T.apply_theme("one_light")
    T.apply_theme("bloodwork_dark")
    T.set_reduce_motion(False)


def _qcolor_hex(v: str) -> tuple[str, float]:
    """'#AARRGGBB' or '#RRGGBB' -> ('#rrggbb', alpha)."""
    v = v.lstrip("#")
    if len(v) == 8:
        return "#" + v[2:], int(v[:2], 16) / 255
    return "#" + v, 1.0


def _over(fg: str, alpha: float, bg: str) -> str:
    return T.mix(bg, fg, alpha)


def test_registry_lists_every_theme_and_keeps_the_default():
    ids = T.theme_ids()
    assert ids[0] == T.DEFAULT_THEME == "bloodwork_dark"
    assert {"bloodwork_dark", "one_light", "graphite", "macos_dark", "macos_light", "smooth_dark", "smooth_light"} <= set(ids)
    assert T.paired_theme("smooth_dark", "light") == "smooth_light"
    assert T.paired_theme("graphite", "light") == "graphite"          # no light Graphite: stays
    assert T.legacy_theme_id("light") == "one_light" and T.legacy_theme_id("dark", "macos") == "macos_dark"


@pytest.mark.parametrize("tid", [t[0] for t in T.THEME_LIST])
def test_each_theme_applies_full_tokens(tid):
    mode = T.apply_theme(tid)
    assert mode == T.theme_mode(tid) and T.active_theme() == tid
    z = T.ZED[mode]
    for key in ("panel", "editor", "text", "text_muted", "accent", "accent_fg", "element_selected", "border",
                "canvas", "canvas_dot", "ok", "warn", "accent_text"):
        assert key in z, key
    assert T.THEME_NAMES[mode] == T.theme_label(tid)
    sch = T.EDITOR_SCHEMES[T.scheme_for(mode)]
    assert {"background", "keyword", "string", "comment", "normal"} <= set(sch)
    # body text stays readable on panes and in the editor
    assert T.contrast(z["text"], z["panel"]) >= 7
    assert T.contrast(z["text_muted"], z["panel"]) >= 4.5
    assert (T.extra_qss(mode) != "") == T.is_smooth(tid)


@pytest.mark.parametrize("tid", ["smooth_dark", "smooth_light"])
def test_smooth_code_colours_are_readable(tid):
    mode = T.apply_theme(tid)
    sch = T.EDITOR_SCHEMES[T.scheme_for(mode)]
    bg_hex, alpha = _qcolor_hex(sch["background"])
    bg = _over(bg_hex, alpha, T.ZED[mode]["editor"])       # the translucent editor over the island's glass
    for key in ("normal", "keyword", "builtin", "definition", "string", "number", "instance", "comment"):
        assert T.contrast(sch[key][0], bg) >= 4.5, (key, sch[key][0], bg)
    assert sch["comment"][2] is True                       # italic comments (TOKENS.md)


def test_smooth_tokens_follow_the_spec():
    T.apply_theme("smooth_dark")
    assert T.SMOOTH["dark"]["glass"] == (30, 17, 26, 0.58) and T.SMOOTH["light"]["glass"] == (255, 249, 250, 0.60)
    qss = T.ide_qss("dark")
    assert "border-radius: 11px" in qss and "QMainWindow::separator" in qss
    assert T.accent_key() == "red"                         # Smooth's default accent: Bloodcell red (mock-up)
    assert T.ZED["dark"]["accent"] == T.ACCENTS["red"]["dark"][1]
    T.apply_theme("bloodwork_dark")
    assert T.extra_qss("dark") == "" and T.ZED["dark"]["accent"] == "#dc1f3a"


@pytest.mark.parametrize("key", list(T.ACCENTS))
@pytest.mark.parametrize("tid", ["smooth_dark", "smooth_light"])
def test_accents(key, tid):
    mode = T.apply_theme(tid, key)
    z = T.ZED[mode]
    assert z["accent"] == T.ACCENTS[key][mode][1]
    assert T.contrast(z["accent_fg"], z["accent"]) >= 4.5, "white text on the accent fill"
    assert T.contrast(z["accent_text"], z["panel"]) >= 3.0, "accent text / icons on panes"
    assert T.color_map(mode)  # the QDarkStyle blue scale was rebuilt around the accent


def test_accent_does_not_leak_into_the_next_theme():
    T.apply_theme("bloodwork_dark", "green")
    assert T.ZED["dark"]["accent"] == T.ACCENTS["green"]["dark"][1]
    T.apply_theme("bloodwork_dark")
    assert T.ZED["dark"]["accent"] == "#dc1f3a"
    assert T.EDITOR_SCHEMES["bw_graphite"]["ctrlclick"] == "#e8324c"


class _Conf:
    def __init__(self):
        self.d = {}

    def get(self, section, key, default=None):
        return self.d.get((section, key), default)

    def set(self, section, key, value):
        self.d[(section, key)] = value


def test_saving_a_choice_asks_for_a_restart_only_when_needed():
    from bloodwork_ide import theme_switch as S
    T.apply_theme("bloodwork_dark")
    c = _Conf()
    assert S.save_choice(c, theme="smooth_dark") is True
    assert c.get("bloodwork", "ide_theme") == "smooth_dark"
    assert S.save_choice(c, theme="bloodwork_dark") is False      # what runs now
    assert S.save_choice(c, reduce_motion=True) is False and T.reduce_motion()
    T.apply_theme("smooth_dark")
    assert S.save_choice(c, theme="smooth_dark", accent="red") is False     # red is Smooth's default
    assert S.save_choice(c, accent="purple") is True


def test_settings_dialog_lists_the_themes():
    from bloodwork_ide.settings_dialog import THEMES
    assert THEMES[0] == ("Bloodwork Dark", "bloodwork_dark")
    assert ("Smooth Dark", "smooth_dark") in THEMES and ("Smooth Light", "smooth_light") in THEMES


@pytest.mark.gui
def test_smooth_chrome_paints_islands_and_moves():
    from qtpy.QtCore import Qt
    from qtpy.QtGui import QStandardItem, QStandardItemModel
    from qtpy.QtWidgets import QApplication, QDockWidget, QLabel, QListView, QMainWindow, QPushButton
    app = QApplication.instance() or QApplication([])
    from bloodwork_ide import smooth_chrome as C
    T.apply_theme("smooth_dark")
    T.set_reduce_motion(True)                       # values jump: deterministic
    img = C.wallpaper("dark", 320, 180)
    assert not img.isNull() and img.width() == 320
    main = QMainWindow()
    main.resize(800, 500)
    main.setCentralWidget(QLabel("centre"))
    dock = QDockWidget("Pane", main)
    dock.setWidget(QLabel("pane"))
    main.addDockWidget(Qt.LeftDockWidgetArea, dock)
    main.show()
    parts = C.install(main)
    assert set(parts) == {"backdrop", "pill", "buttons"}
    app.processEvents()
    islands = parts["backdrop"]._islands()
    assert any(r == dock.geometry() for r, _rad, _s in islands)
    parts["backdrop"]._rebuild()
    pm = parts["backdrop"]._cache
    assert pm is not None and not pm.isNull()
    # the island is lighter than the wallpaper next to it is not guaranteed; it must differ from it
    im = pm.toImage()
    g = dock.geometry()
    assert im.pixelColor(g.center().x(), g.center().y()) != im.pixelColor(2, 2)
    view = QListView()
    m = QStandardItemModel()
    m.appendRow(QStandardItem("Button"))
    view.setModel(m)
    C.install_tile_hover(view)
    d = view.itemDelegate()
    assert isinstance(d, C.TileHover)
    d._entered(m.index(0, 0))
    assert d.hover[0] == 1.0
    d._pressed(m.index(0, 0))
    assert d.press[0] == 0.0
    b = QPushButton("OK", main)
    b.show()
    parts["buttons"].hook_all()
    app.sendEvent(b, __import__("qtpy.QtCore", fromlist=["QEvent"]).QEvent(
        __import__("qtpy.QtCore", fromlist=["QEvent"]).QEvent.Enter))
    assert getattr(b, "_bw_sheen", None) is not None and b._bw_sheen.hover == 1.0
    assert C.notify(main, "Built calculator", "0 errors")
    assert parts["pill"].isVisible()
    main.close()
