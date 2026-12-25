"""The IDE look: "Graphite" (modern flat dark, the default) / One Light colours, fonts and Qt stylesheets.

Spyder styles itself with QDarkStyle's palette (precompiled QSS + Python palette
classes). We re-map that palette's colours to Zed's, append a Zed-like QSS layer
and register Zed editor colour schemes. Applied from :mod:`bloodwork_ide.spyder_patches`.
"""

from __future__ import annotations

import re

# ------------------------------------------------------------------------- Zed colours
ZED = {
    # "Graphite" (approved mockup 2026-10-25): modern flat dark, blue accent. Base/panel/raised/line
    # are the mockup's --t-base/--t-panel/--t-raise/--t-line; selection = accent at 18 % over panel.
    "dark": {
        "title_bar": "#1c1f26", "status_bar": "#1c1f26", "panel": "#1c1f26", "surface": "#1c1f26",
        "elevated": "#23272f", "editor": "#16181d", "gutter": "#16181d", "element": "#23272f",
        "element_hover": "#2a2f39", "element_active": "#313744", "element_selected": "#273350",
        "border": "#2c313b", "border_variant": "#2c313b", "border_focused": "#5b8cff",
        "text": "#d9dde6", "text_muted": "#8a93a3", "text_placeholder": "#6b7383",
        "text_disabled": "#565d6b", "accent": "#5b8cff", "accent_fg": "#ffffff",
        "accent_hover": "#7aa2ff", "scrollbar": "#2f3541",
        "scrollbar_hover": "#3d4452", "tab_inactive": "#1c1f26", "tab_active": "#16181d",
        "selection": "#273350", "canvas": "#0f1115", "canvas_dot": "#272b34",
        "ok": "#4cc38a", "warn": "#e0af68",
    },
    "light": {
        "title_bar": "#dcdcdd", "status_bar": "#dcdcdd", "panel": "#ebebec", "surface": "#ebebec",
        "elevated": "#ebebec", "editor": "#fafafa", "gutter": "#fafafa", "element": "#ebebec",
        "element_hover": "#dfdfe0", "element_active": "#cacacb", "element_selected": "#cacacb",
        "border": "#c9c9ca", "border_variant": "#dfdfe0", "border_focused": "#7d82e8",
        "text": "#242529", "text_muted": "#58585a", "text_placeholder": "#7e7f84",
        "text_disabled": "#a2a3a7", "accent": "#5c78e2", "scrollbar": "#c4c4c6",
        "scrollbar_hover": "#a9a9ac", "tab_inactive": "#ebebec", "tab_active": "#fafafa",
        "selection": "#d5ddf8", "canvas": "#e9edf3", "canvas_dot": "#d3d9e3",
        "accent_fg": "#ffffff", "accent_hover": "#4a66d0", "ok": "#1a8f5a", "warn": "#b7791f",
    },
}

#: Theme names shown in Tools > Options (keys are the resolved themes Spyder knows).
THEME_NAMES = {"dark": "Graphite", "light": "One Light"}

#: Graphite design tokens as in the mockup (CSS variable names without --t-).
GRAPHITE = {"base": "#16181d", "panel": "#1c1f26", "raise": "#23272f", "line": "#2c313b",
            "fg": "#d9dde6", "dim": "#8a93a3", "acc": "#5b8cff", "sel": "rgba(91,140,255,.18)",
            "canvas": "#0f1115", "k": "#c792ea", "s": "#9ece6a", "f": "#7aa2f7", "c": "#5c6370"}

# QDarkStyle colour system value -> Zed replacement, per theme. Both palettes use the
# same Gray/Blue scales (dark uses the low end for backgrounds, light the high end).
_QDARK_GRAY = {
    "B0": "#000000", "B10": "#19232D", "B20": "#293544", "B30": "#37414F", "B40": "#455364",
    "B50": "#54687A", "B60": "#60798B", "B70": "#788D9C", "B80": "#9DA9B5", "B90": "#ACB1B6",
    "B100": "#B4B8BC", "B110": "#C0C4C8", "B120": "#D2D5D8", "B130": "#DFE1E2",
    "B140": "#FAFAFA", "B150": "#FFFFFF",
}
_QDARK_BLUE = {
    "B10": "#062647", "B20": "#26486B", "B30": "#375A7F", "B40": "#346792", "B50": "#1A72BB",
    "B60": "#057DCE", "B70": "#259AE9", "B80": "#37AEFE", "B90": "#73C7FF", "B100": "#9FCBFF",
    "B110": "#C2DFFA", "B120": "#CEE8FF", "B130": "#DAEDFF", "B140": "#F5FAFF",
}

_REMAP = {
    "dark": {   # Graphite
        "gray": {"B10": "#16181d", "B20": "#1c1f26", "B30": "#23272f", "B40": "#2c313b",
                 "B50": "#363c48", "B60": "#434a58", "B70": "#565d6b", "B80": "#6b7383",
                 "B90": "#8a93a3", "B100": "#a3abb9", "B110": "#bcc2cd", "B120": "#cdd2db",
                 "B130": "#d9dde6", "B140": "#eceef2"},
        "blue": {"B10": "#18213a", "B20": "#1f2c4d", "B30": "#273a66", "B40": "#34509a",
                 "B50": "#4470d8", "B60": "#5080f0", "B70": "#5b8cff", "B80": "#7aa2ff",
                 "B90": "#9ab9ff", "B100": "#b6ccff"},
    },
    "light": {
        "gray": {"B10": "#242529", "B20": "#2e2f33", "B30": "#38393d", "B40": "#45464a",
                 "B50": "#58585a", "B60": "#6a6b70", "B70": "#7e7f84", "B80": "#a2a3a7",
                 "B90": "#b4b4b8", "B100": "#c9c9ca", "B110": "#d3d3d5", "B120": "#dfdfe0",
                 "B130": "#ebebec", "B140": "#fafafa"},
        "blue": {"B60": "#3d58bf", "B70": "#4a66d0", "B80": "#5c78e2", "B90": "#8fa3ec",
                 "B100": "#b4c3f2", "B110": "#c4cff5", "B120": "#d5ddf8", "B130": "#e3e8fb",
                 "B140": "#f1f4fd"},
    },
}


#: The IDE's looks (Settings > IDE look): Graphite (the default) or macOS / LordOS (Apple's system greys, blue
#: #0A84FF / #007AFF, the Inter font). A look swaps the token tables above before the theme is applied.
LOOKS = [("Graphite", "graphite"), ("macOS-like", "macos")]

_MACOS = {
    "dark": {
        "title_bar": "#2a2a2c", "status_bar": "#2a2a2c", "panel": "#252527", "surface": "#252527",
        "elevated": "#2c2c2e", "editor": "#1e1e20", "gutter": "#1e1e20", "element": "#2c2c2e",
        "element_hover": "#3a3a3c", "element_active": "#444446", "element_selected": "#1d3a5f",
        "border": "#38383a", "border_variant": "#38383a", "border_focused": "#0a84ff",
        "text": "#f5f5f7", "text_muted": "#a1a1a6", "text_placeholder": "#8e8e93",
        "text_disabled": "#636366", "accent": "#0a84ff", "accent_fg": "#ffffff",
        "accent_hover": "#409cff", "scrollbar": "#48484a", "scrollbar_hover": "#5a5a5e",
        "tab_inactive": "#252527", "tab_active": "#1e1e20", "selection": "#1d3a5f",
        "canvas": "#161618", "canvas_dot": "#2c2c2e", "ok": "#30d158", "warn": "#ffd60a",
    },
    "light": {
        "title_bar": "#e8e8e8", "status_bar": "#e8e8e8", "panel": "#f2f2f2", "surface": "#f2f2f2",
        "elevated": "#ffffff", "editor": "#ffffff", "gutter": "#ffffff", "element": "#ffffff",
        "element_hover": "#e8e8ea", "element_active": "#dcdcdf", "element_selected": "#cfe3ff",
        "border": "#d8d8da", "border_variant": "#e5e5e7", "border_focused": "#007aff",
        "text": "#1d1d1f", "text_muted": "#6e6e73", "text_placeholder": "#8e8e93",
        "text_disabled": "#aeaeb2", "accent": "#007aff", "accent_fg": "#ffffff",
        "accent_hover": "#0068d9", "scrollbar": "#c7c7cc", "scrollbar_hover": "#aeaeb2",
        "tab_inactive": "#f2f2f2", "tab_active": "#ffffff", "selection": "#cfe3ff",
        "canvas": "#e9e9eb", "canvas_dot": "#d4d4d8", "ok": "#28a745", "warn": "#c77c02",
    },
}
_MACOS_REMAP = {
    "dark": {
        "gray": {"B10": "#1e1e20", "B20": "#252527", "B30": "#2c2c2e", "B40": "#38383a", "B50": "#48484a",
                 "B60": "#545458", "B70": "#636366", "B80": "#8e8e93", "B90": "#a1a1a6", "B100": "#b8b8bd",
                 "B110": "#c7c7cc", "B120": "#d8d8dc", "B130": "#f5f5f7", "B140": "#ffffff"},
        "blue": {"B10": "#0b2340", "B20": "#10305a", "B30": "#163f75", "B40": "#1d5aa3", "B50": "#0a6fd8",
                 "B60": "#0a7bef", "B70": "#0a84ff", "B80": "#409cff", "B90": "#70b5ff", "B100": "#a5cfff"},
    },
    "light": {
        "gray": {"B10": "#1d1d1f", "B20": "#2c2c2e", "B30": "#3a3a3c", "B40": "#48484a", "B50": "#6e6e73",
                 "B60": "#7c7c80", "B70": "#8e8e93", "B80": "#aeaeb2", "B90": "#c7c7cc", "B100": "#d8d8da",
                 "B110": "#e0e0e2", "B120": "#e8e8ea", "B130": "#f2f2f2", "B140": "#ffffff"},
        "blue": {"B60": "#0060cc", "B70": "#0068d9", "B80": "#007aff", "B90": "#4da3ff", "B100": "#8cc3ff",
                 "B110": "#b3d7ff", "B120": "#cfe3ff", "B130": "#e3efff", "B140": "#f2f8ff"},
    },
}
_MACOS_GRAPHITE = {"base": "#1e1e20", "panel": "#252527", "raise": "#2c2c2e", "line": "#38383a",
                   "fg": "#f5f5f7", "dim": "#a1a1a6", "acc": "#0a84ff", "sel": "rgba(10,132,255,.22)",
                   "canvas": "#161618"}
_LOOK = "graphite"


def apply_look(look: str) -> None:
    """Switches the token tables to `look` (call before the theme is applied; a restart applies it)."""
    global _LOOK, UI_FONTS
    if look != "macos" or _LOOK == "macos":
        return
    _LOOK = "macos"
    for mode in ("dark", "light"):
        ZED[mode].update(_MACOS[mode])
        _REMAP[mode]["gray"].update(_MACOS_REMAP[mode]["gray"])
        _REMAP[mode]["blue"].update(_MACOS_REMAP[mode]["blue"])
    GRAPHITE.update(_MACOS_GRAPHITE)
    THEME_NAMES.update({"dark": "macOS Dark", "light": "macOS Light"})


def look() -> str:
    return _LOOK


def color_map(theme: str) -> dict[str, str]:
    """Upper-case QDarkStyle hex -> Zed hex."""
    m = {}
    remap = _REMAP[theme]
    for k, v in remap["gray"].items():
        m[_QDARK_GRAY[k].upper()] = v
    for k, v in remap["blue"].items():
        m[_QDARK_BLUE[k].upper()] = v
    return m


def remap_qss(qss: str, theme: str) -> str:
    m = color_map(theme)
    return re.sub(r"#[0-9A-Fa-f]{6}\b", lambda x: m.get(x.group(0).upper(), x.group(0)), qss)


def remap_palette_classes(theme: str) -> None:
    """Point QDarkStyle's and Spyder's palette classes at Zed colours (must run before
    Spyder builds its widgets)."""
    from qdarkstyle.dark.palette import DarkPalette
    from qdarkstyle.light.palette import LightPalette
    from spyder.utils import palette as sp

    for cls, which in ((DarkPalette, "dark"), (sp.SpyderPaletteDark, "dark"),
                       (LightPalette, "light"), (sp.SpyderPaletteLight, "light")):
        m = color_map(which)
        for name in dir(cls):
            if not name.isupper():
                continue
            val = getattr(cls, name)
            if isinstance(val, str) and val.upper() in m:
                setattr(cls, name, m[val.upper()])
    z = ZED["dark"]
    sp.SpyderPaletteDark.ICON_1 = "#a3abb9"
    sp.SpyderPaletteDark.SPECIAL_TABS_SELECTED = z["element_selected"]
    sp.SpyderPaletteDark.SPECIAL_TABS_SEPARATOR = z["border_variant"]
    sp.SpyderPaletteDark.COLOR_HIGHLIGHT_1 = "#1f2c4d"
    sp.SpyderPaletteDark.COLOR_HIGHLIGHT_2 = "#273350"
    sp.SpyderPaletteDark.COLOR_HIGHLIGHT_3 = "#273a66"
    sp.SpyderPaletteDark.COLOR_HIGHLIGHT_4 = "#34509a"
    sp.SpyderPaletteLight.ICON_1 = "#58585a"
    sp.SpyderPaletteLight.SPECIAL_TABS_SELECTED = ZED["light"]["element_selected"]


# ------------------------------------------------------------------------- fonts
UI_FONTS = ["IBM Plex Sans", "Inter", "Noto Sans", "Cantarell", "Ubuntu", "DejaVu Sans"]
MONO_FONTS = ["Lilex", "JetBrains Mono", "Fira Code", "IBM Plex Mono", "Cascadia Code",
              "Source Code Pro", "DejaVu Sans Mono", "Monospace"]


#: Fonts every Windows / macOS installation has (no fontconfig there).
PLATFORM_FONTS = {
    "win": {"ui": ["Segoe UI Variable Text", "Segoe UI"], "mono": ["Cascadia Mono", "Consolas"]},
    "darwin": {"ui": [".AppleSystemUIFont", "Helvetica Neue"], "mono": ["SF Mono", "Menlo"]},
}
_WIN_FONT_FILES = {"Segoe UI Variable Text": "SegUIVar.ttf", "Segoe UI": "segoeui.ttf",
                   "Cascadia Mono": "CascadiaMono.ttf", "Consolas": "consola.ttf"}


def _platform_font(names: list[str]) -> str | None:
    import os
    import sys
    kind = "mono" if names is MONO_FONTS else "ui"
    if sys.platform.startswith("win"):
        fonts = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
        for n in PLATFORM_FONTS["win"][kind]:
            if os.path.exists(os.path.join(fonts, _WIN_FONT_FILES[n])):
                return n
        return PLATFORM_FONTS["win"][kind][-1]
    if sys.platform == "darwin":
        return PLATFORM_FONTS["darwin"][kind][-1]
    return None


def _families_from_fc(names: list[str]) -> str:
    """Pick a font before a QApplication exists (fontconfig query on Linux)."""
    import shutil
    import subprocess
    plat = _platform_font(names)
    if plat:
        return plat
    if shutil.which("fc-list"):
        try:
            out = subprocess.run(["fc-list", ":", "family"], capture_output=True, text=True,
                                 timeout=5).stdout
            fams = {f.strip() for line in out.splitlines() for f in line.split(",")}
            for n in names:
                if n in fams:
                    return n
        except Exception:
            pass
    return names[-1]


FONT_DIR = __import__("pathlib").Path(__file__).with_name("assets") / "fonts"
BUNDLED_UI_FONT = "IBM Plex Sans"   # OFL-1.1, bundled in assets/fonts (Graphite's UI font)


def register_bundled_fonts() -> list[str]:
    """Adds the bundled fonts to Qt (needs a QApplication); returns the families added."""
    from qtpy.QtGui import QFontDatabase
    fams: list[str] = []
    for f in sorted(FONT_DIR.glob("*.ttf")):
        i = QFontDatabase.addApplicationFont(str(f))
        if i >= 0:
            fams += list(QFontDatabase.applicationFontFamilies(i))
    return sorted(set(fams))


def ui_font() -> str:
    import sys
    if _LOOK == "macos":          # Apple's San Francisco is Apple-only; Inter is the open look-alike
        fam = _families_from_fc(["Inter", "SF Pro Text", "SF Pro Display"])
        if fam:
            return fam.split(",")[0].strip().strip('"')
    if sys.platform.startswith("linux") and (FONT_DIR / "IBMPlexSans-Regular.ttf").exists():
        return BUNDLED_UI_FONT
    return _families_from_fc(UI_FONTS)


def mono_font() -> str:
    return _families_from_fc(MONO_FONTS)


# ------------------------------------------------------------------------- editor schemes
EDITOR_SCHEMES = {
    "bw_graphite": {
        "name": "Graphite",
        "background": "#16181d", "currentline": "#1c1f26", "currentcell": "#1a1d23",
        "occurrence": "#273350", "ctrlclick": "#5b8cff", "sideareas": "#16181d",
        "matched_p": "#2c3a5c", "unmatched_p": "#6e2f3a",
        "normal": ("#d9dde6", False, False), "keyword": ("#c792ea", False, False),
        "magic": ("#c792ea", False, False), "builtin": ("#7dcfff", False, False),
        "definition": ("#7aa2f7", False, False), "comment": ("#5c6370", False, True),
        "string": ("#9ece6a", False, False), "number": ("#ff9e64", False, False),
        "instance": ("#f7768e", False, True),
    },
    "zed_one_dark": {
        "name": "Zed One Dark",
        "background": "#282c33", "currentline": "#2f343e", "currentcell": "#2c3038",
        "occurrence": "#3a4559", "ctrlclick": "#74ade8", "sideareas": "#282c33",
        "matched_p": "#3e4452", "unmatched_p": "#7a3a3e",
        "normal": ("#dce0e5", False, False), "keyword": ("#b477cf", False, False),
        "magic": ("#b477cf", False, False), "builtin": ("#6eb4bf", False, False),
        "definition": ("#73ade9", False, False), "comment": ("#5d636f", False, True),
        "string": ("#a1c181", False, False), "number": ("#bf956a", False, False),
        "instance": ("#d07277", False, True),
    },
    "zed_one_light": {
        "name": "Zed One Light",
        "background": "#fafafa", "currentline": "#f0f0f1", "currentcell": "#f4f4f5",
        "occurrence": "#dfe5fa", "ctrlclick": "#5c78e2", "sideareas": "#fafafa",
        "matched_p": "#d7dbe7", "unmatched_p": "#f2c4c4",
        "normal": ("#242529", False, False), "keyword": ("#a449ab", False, False),
        "magic": ("#a449ab", False, False), "builtin": ("#3a8cb5", False, False),
        "definition": ("#5b79e3", False, False), "comment": ("#a2a3a7", False, True),
        "string": ("#649f57", False, False), "number": ("#ad6e25", False, False),
        "instance": ("#d3604f", False, True),
    },
}


# ------------------------------------------------------------------------- QSS layer
def ide_qss(theme: str, ui_family: str = "", mono_family: str = "") -> str:
    """Zed-like overrides appended after Spyder's own stylesheet (plus the active theme's own layer, e.g. Smooth)."""
    z = ZED[theme]
    return _ide_qss_base(z) + extra_qss(theme) + density_qss()


#: the mock-up's type scale and row heights (/data/tmp/smooth-mock/TOKENS.md §5-6), every theme: small labels
#: 11 px, status 12 px, Object Inspector rows 12 px text on 26 px rows, tree rows 24 px. The UI font (13 px) and
#: the editor font (12 px) are Spyder's own settings (launcher.seed_config / migrate_fonts).
DENSITY = {"label_px": 11, "status_px": 12, "prop_px": 12, "prop_row": 26, "prop_field": 22, "tree_row": 24}


def density_qss() -> str:
    d = DENSITY
    return f"""
/* ---- density: the mock-up's sizes (after the theme's layer, so every theme gets them) ---------------- */
QStatusBar, QStatusBar QLabel, QStatusBar QToolButton {{ font-size: {d['status_px']}px; }}
QLabel[bw_role="section"], QLabel#bw_island_label {{ font-size: {d['label_px']}px; }}
QTreeView#bloodwork_structure::item, DirView::item {{ height: {d['tree_row']}px; padding-top: 0; padding-bottom: 0; }}
QTreeWidget#bw_props, QTreeWidget#bw_events {{ font-size: {d['prop_px']}px; }}
QTreeWidget#bw_props::item, QTreeWidget#bw_events::item {{ height: {d['prop_row']}px; padding-top: 0; padding-bottom: 0; }}
QTreeWidget#bw_props QLineEdit, QTreeWidget#bw_props QComboBox, QTreeWidget#bw_props QSpinBox,
QTreeWidget#bw_props QDoubleSpinBox, QTreeWidget#bw_props QPushButton, QTreeWidget#bw_props QToolButton,
QTreeWidget#bw_events QLineEdit, QTreeWidget#bw_events QComboBox {{
    font-size: {d['prop_px']}px; min-height: 0px; max-height: {d['prop_field']}px; padding-top: 0; padding-bottom: 0; }}
QTreeWidget#bw_props QLineEdit:focus, QTreeWidget#bw_props QComboBox:focus, QTreeWidget#bw_props QSpinBox:focus,
QTreeWidget#bw_props QDoubleSpinBox:focus {{ padding-top: 0; padding-bottom: 0; }}
"""


def _ide_qss_base(z: dict) -> str:
    return f"""
/* ---- Bloodwork: Zed look ------------------------------------------------------ */
QMainWindow {{ background: {z['title_bar']}; }}
QMainWindow::separator {{ background: {z['border_variant']}; width: 1px; height: 1px; }}
QMainWindow::separator:hover {{ background: {z['accent']}; }}
QToolBar {{ background: {z['title_bar']}; border: none; border-bottom: 1px solid {z['border_variant']}; padding: 2px; spacing: 2px; }}
QToolBar::separator {{ background: {z['border_variant']}; width: 1px; margin: 4px 4px; }}
QToolButton {{ border: 1px solid transparent; border-radius: 4px; background: transparent; padding: 2px; color: {z['text']}; }}
QToolButton:hover {{ background: {z['element_hover']}; }}
QToolButton:pressed, QToolButton:checked {{ background: {z['element_active']}; }}
QMenuBar {{ background: {z['title_bar']}; color: {z['text']}; border: none; }}
QMenuBar::item {{ background: transparent; padding: 4px 8px; border-radius: 4px; }}
QMenuBar::item:selected {{ background: {z['element_hover']}; }}
QMenu {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']}; padding: 4px; }}
QMenu::item {{ padding: 4px 28px 4px 12px; border-radius: 4px; background: transparent; }}
QMenu::item:selected {{ background: {z['element_selected']}; }}
QMenu::separator {{ height: 1px; background: {z['border_variant']}; margin: 4px 6px; }}
QStatusBar {{ background: {z['status_bar']}; color: {z['text_muted']}; border-top: 1px solid {z['border_variant']}; }}
QStatusBar QLabel {{ color: {z['text_muted']}; }}
QToolTip {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']}; padding: 4px 6px; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 0; border: none; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 0; border: none; }}
QScrollBar::handle:vertical {{ background: {z['scrollbar']}; min-height: 24px; border-radius: 4px; margin: 1px 2px; border: none; }}
QScrollBar::handle:horizontal {{ background: {z['scrollbar']}; min-width: 24px; border-radius: 4px; margin: 2px 1px; border: none; }}
QScrollBar::handle:hover {{ background: {z['scrollbar_hover']}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; border: none; background: none; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: none; }}
QHeaderView::section {{ background: {z['panel']}; color: {z['text_muted']}; border: none; border-bottom: 1px solid {z['border_variant']}; padding: 3px 6px; }}
QTreeView, QListView, QTableView {{ background: {z['panel']}; color: {z['text']}; alternate-background-color: {z['panel']}; border: none; selection-background-color: {z['element_selected']}; selection-color: {z['text']}; outline: 0; }}
QTableView {{ gridline-color: {z['border_variant']}; }}
QTableCornerButton::section {{ background: {z['panel']}; border: none; }}
QTreeView::item, QListView::item {{ padding: 2px 0; border: none; color: {z['text']}; }}
QPlainTextEdit, QTextEdit {{ background: {z['editor']}; color: {z['text']}; selection-background-color: {z['selection']}; }}
QDialog {{ background: {z['panel']}; color: {z['text']}; }}
QDialog QLabel, QGroupBox {{ color: {z['text']}; }}
QTreeView::item:hover, QListView::item:hover {{ background: {z['element_hover']}; }}
QTreeView::item:selected, QListView::item:selected {{ background: {z['element_selected']}; color: {z['text']}; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QPlainTextEdit#bw_input {{ background: {z['editor']}; color: {z['text']}; border: 1px solid {z['border']}; border-radius: 4px; padding: 2px 6px; selection-background-color: {z['selection']}; }}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QPlainTextEdit#bw_input:focus {{ border: 1px solid {z['border_focused']}; }}
QComboBox {{ background: {z['element']}; color: {z['text']}; border: 1px solid {z['border']}; border-radius: 4px; padding: 2px 6px; }}
QComboBox:hover {{ background: {z['element_hover']}; }}
QComboBox QAbstractItemView {{ background: {z['elevated']}; color: {z['text']}; border: 1px solid {z['border']}; selection-background-color: {z['element_selected']}; selection-color: {z['text']}; }}
QPushButton {{ background: {z['element']}; color: {z['text']}; border: 1px solid {z['border']}; border-radius: 4px; padding: 4px 12px; }}
QPushButton:hover {{ background: {z['element_hover']}; }}
QPushButton:pressed {{ background: {z['element_active']}; }}
QPushButton:default {{ border: 1px solid {z['border_focused']}; }}
QCheckBox {{ color: {z['text']}; spacing: 6px; }}
QSplitter::handle {{ background: {z['border_variant']}; }}
QDockWidget {{ color: {z['text_muted']}; border: none; }}
QTabWidget::pane {{ border: none; border-top: 1px solid {z['border_variant']}; }}
QTabBar {{ background: {z['tab_inactive']}; }}
QTabBar::tab {{ background: {z['tab_inactive']}; color: {z['text_muted']}; border: none; border-right: 1px solid {z['border_variant']}; border-bottom: 1px solid {z['border_variant']}; padding: 5px 12px; }}
QTabBar::tab:selected {{ background: {z['tab_active']}; color: {z['text']}; border-bottom: 1px solid {z['tab_active']}; }}
QTabBar::tab:hover:!selected {{ background: {z['element_hover']}; color: {z['text']}; }}
QFrame[bw_role="panel_header"] {{ background: {z['panel']}; border-bottom: 1px solid {z['border_variant']}; }}
QLabel[bw_role="muted"] {{ color: {z['text_muted']}; }}
/* ---- Graphite: rounded 6-10 px, 1 px lines, accent bar on the active tab, filled Run ---- */
QMenu {{ border-radius: 8px; }}
QToolTip {{ border-radius: 6px; }}
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox, QPlainTextEdit#bw_input {{ border-radius: 7px; min-height: 20px; }}
QPushButton {{ border-radius: 7px; padding: 4px 14px; }}
QPushButton[bw_role="accent"], QPushButton:default {{ background: {z['accent']}; color: {z['accent_fg']}; border: 1px solid {z['accent']}; font-weight: 600; }}
QPushButton[bw_role="accent"]:hover, QPushButton:default:hover {{ background: {z['accent_hover']}; border-color: {z['accent_hover']}; }}
QToolButton {{ border-radius: 6px; }}
QToolButton#bw_run_button {{ background: {z['accent']}; color: {z['accent_fg']}; border: 1px solid {z['accent']}; border-radius: 7px; padding: 3px 12px 3px 8px; font-weight: 600; }}
QToolButton#bw_run_button:hover {{ background: {z['accent_hover']}; border-color: {z['accent_hover']}; }}
QToolButton#bw_run_button:disabled {{ background: {z['element']}; color: {z['text_disabled']}; border-color: {z['border']}; }}
QTabBar::tab:selected {{ border-top: 2px solid {z['accent']}; }}
QTabBar::tab {{ border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QDockWidget::title {{ background: {z['panel']}; }}
QTreeView::item, QListView::item {{ border-radius: 6px; }}
QPushButton[bw_role="chip"] {{ background: {z['element']}; color: {z['text_muted']}; border: none; border-radius: 10px; padding: 2px 9px; font-weight: 500; }}
QPushButton[bw_role="chip"]:checked {{ background: {z['element_selected']}; color: {z['accent']}; }}
QPushButton[bw_role="chip"]:hover:!checked {{ color: {z['text']}; }}
/* ---- mockup layout (2026-10-25): slim top bar, sidebar section headers, segmented Inspector ---- */
QMenuBar {{ min-height: 34px; border-bottom: 1px solid {z['border_variant']}; }}
QMenuBar::item {{ color: {z['text_muted']}; padding: 4px 7px; }}
QMenuBar::item:selected {{ color: {z['text']}; }}
QLabel#bw_logo {{ color: #ffffff; font-weight: 700; border-radius: 6px; min-width: 22px; max-width: 22px;
    min-height: 22px; max-height: 22px; qproperty-alignment: AlignCenter;
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #ff4d5e, stop:1 #a00d25); }}
QLabel#bw_crumb {{ color: {z['text_muted']}; padding-left: 8px; background: transparent; border: none; }}
QWidget#bw_top_right {{ background: transparent; }}
QWidget#bw_palette QPushButton[bw_role="chip"] {{ padding: 2px 7px; font-size: 11px; }}
QComboBox#bw_target_box {{ background: transparent; color: {z['text_muted']}; border: 1px solid {z['border']};
    border-radius: 7px; padding: 3px 10px; }}
QLabel[bw_role="section"] {{ color: {z['text_muted']}; font-size: 11px; letter-spacing: 1px; }}
QWidget#bw_palette QComboBox, QWidget#bw_palette QLineEdit {{ background: {z['editor']}; border: 1px solid {z['border']};
    border-radius: 7px; min-height: 22px; max-height: 26px; padding: 0 8px; }}
QComboBox#bw_inspector_picker {{ background: {z['editor']}; border: 1px solid {z['border']}; border-radius: 8px;
    padding: 5px 10px; margin: 4px 12px 8px 12px; }}
QTabWidget#bw_inspector_tabs::pane {{ border: none; }}
QTabWidget#bw_inspector_tabs::tab-bar {{ left: 12px; }}
QTabBar#bw_seg {{ background: {z['elevated']}; border-radius: 8px; }}
QTabBar#bw_seg::tab, QTabBar#bw_seg::tab:first, QTabBar#bw_seg::tab:last {{ background: transparent; color: {z['text_muted']};
    border: none; border-radius: 6px; margin: 3px; padding: 4px 0; min-width: 100px; }}
QTabBar#bw_seg::tab:selected {{ background: {z['panel']}; color: {z['text']}; border: none; }}
QTreeWidget#bw_props {{ font-size: 12px; }}
QLabel#bw_selection_strip {{ background: {z['canvas']}; color: {z['text_muted']}; border-top: 1px solid {z['border_variant']};
    font-family: "IBM Plex Mono", "DejaVu Sans Mono", monospace; font-size: 11px; padding: 4px 14px; }}
QStatusBar {{ min-height: 24px; font-size: 11px; }}
QLabel#bw_status_ra {{ padding-left: 6px; }}
"""


def dock_tabs_qss(theme: str) -> str:
    """Zed-like pane tabs: flat, left aligned, active tab in the editor colour."""
    z = ZED[theme]
    return _dock_tabs_base(z) + extra_dock_tabs_qss(theme)


def _dock_tabs_base(z: dict) -> str:
    return f"""
QTabBar {{ alignment: left; background: {z['panel']}; }}
QTabBar::tab, QTabBar::tab:first, QTabBar::tab:last {{ margin: 0px; border-radius: 0px; padding: 5px 14px;
    border: none; border-right: 1px solid {z['border_variant']}; border-bottom: 1px solid {z['border_variant']}; }}
QTabBar::tab:!selected, QTabBar::tab:last:!selected, QTabBar::tab:next-selected,
QTabBar::tab:previous-selected {{ background: {z['panel']}; color: {z['text_muted']};
    border-right: 1px solid {z['border_variant']}; border-left: none; }}
QTabBar::tab:selected {{ background: {z['editor']}; color: {z['text']}; border-bottom: 1px solid {z['editor']};
    border-top: 2px solid {z['accent']}; border-top-left-radius: 8px; border-top-right-radius: 8px; }}
QTabBar::tab:!selected:hover, QTabBar::tab:last:!selected:hover, QTabBar::tab:next-selected:hover,
QTabBar::tab:previous-selected:hover {{ background: {z['element_hover']}; color: {z['text']}; }}
"""


# ------------------------------------------------------------------------- Blood (Bloodwork IDE's default dark look)
# blood-lang.org's palette: ground #0a0a0a, ink #f2f2f2 / #a2a2a2 / #686868, rules #262626 / #505050,
# blood red #dc1f3a (hover #e8324c, bright #f4475f, pink #ff8fb1), warm yellow #ffe6a3. White text, red accents,
# yellow strings: the site's code look. Replaces Graphite's dark tokens (Bloodwork is its own copy of Bloodwork).
_BLOOD = {
    # Bloodwork: RAD Studio's dark look (mid-grey panes and bars, a darker editor and design surface) with
    # blood-lang.org's red / yellow / white for accents, selection and code
    "title_bar": "#2b2b2b", "status_bar": "#2b2b2b", "panel": "#252526", "surface": "#252526",
    "elevated": "#333337", "editor": "#1e1e1e", "gutter": "#1e1e1e", "element": "#333337",
    "element_hover": "#3e3e42", "element_active": "#4b1a26", "element_selected": "#5c1a28",
    "border": "#3f3f46", "border_variant": "#333337", "border_focused": "#dc1f3a",
    "text": "#f1f1f1", "text_muted": "#a8a8a8", "text_placeholder": "#7a7a7a",
    "text_disabled": "#5a5a5a", "accent": "#dc1f3a", "accent_fg": "#ffffff",
    "accent_hover": "#e8324c", "scrollbar": "#3e3e42", "scrollbar_hover": "#686868",
    "tab_inactive": "#2d2d30", "tab_active": "#1e1e1e", "selection": "#5c1a28",
    "canvas": "#2b2b2b", "canvas_dot": "#454545", "ok": "#7fd18b", "warn": "#ffe6a3",
}
_BLOOD_REMAP = {
    "gray": {"B10": "#1e1e1e", "B20": "#252526", "B30": "#2d2d30", "B40": "#3f3f46", "B50": "#46464c",
             "B60": "#505056", "B70": "#5e5e64", "B80": "#787878", "B90": "#8a8a8a", "B100": "#a8a8a8",
             "B110": "#bdbdbd", "B120": "#d4d4d4", "B130": "#f2f2f2", "B140": "#ffffff"},
    # QDarkStyle's "blue" scale (selections, focus, highlights) becomes Blood's red scale
    "blue": {"B10": "#1e070b", "B20": "#2a0a10", "B30": "#3a0f18", "B40": "#4b1a26", "B50": "#a3172c",
             "B60": "#c11b33", "B70": "#dc1f3a", "B80": "#e8324c", "B90": "#f4475f", "B100": "#ff8fb1"},
}
# the original Graphite dark (before Bloodwork's own look replaced it): still offered as a theme
_GRAPHITE_DARK = (dict(ZED["dark"]), {k: dict(v) for k, v in _REMAP["dark"].items()}, dict(GRAPHITE),
                  dict(EDITOR_SCHEMES["bw_graphite"]))
_ONE_LIGHT = (dict(ZED["light"]), {k: dict(v) for k, v in _REMAP["light"].items()})
ZED["dark"].update(_BLOOD)
_REMAP["dark"]["gray"].update(_BLOOD_REMAP["gray"])
_REMAP["dark"]["blue"].update(_BLOOD_REMAP["blue"])
GRAPHITE.update({"base": "#1e1e1e", "panel": "#252526", "raise": "#333337", "line": "#3f3f46",
                 "fg": "#f2f2f2", "dim": "#a2a2a2", "acc": "#dc1f3a", "sel": "rgba(220,31,58,.22)",
                 "canvas": "#2b2b2b", "k": "#f4475f", "s": "#ffe6a3", "f": "#ffffff", "c": "#686868"})
THEME_NAMES["dark"] = "Bloodwork Dark"
LOOKS[0] = ("Blood", "graphite")
EDITOR_SCHEMES["bw_graphite"] = {
    "name": "Blood",
    "background": "#1e1e1e", "currentline": "#262628", "currentcell": "#222224",
    "occurrence": "#3a0f18", "ctrlclick": "#e8324c", "sideareas": "#1e1e1e",
    "matched_p": "#4b1a26", "unmatched_p": "#6e1020",
    "normal": ("#f2f2f2", False, False),          # white ink
    "keyword": ("#dc1f3a", False, False),         # blood red (fn, let, pub, needs, provide ...)
    "magic": ("#f4475f", False, False),
    "builtin": ("#ff8fb1", False, False),         # pink: types and std names
    "definition": ("#ffffff", False, False),      # names being defined: white
    "comment": ("#686868", False, True),          # grey italic
    "string": ("#ffe6a3", False, False),          # warm yellow
    "number": ("#ffe484", False, False),          # yellow
    "instance": ("#f1d5e3", False, True),
}


# ------------------------------------------------------------------------- theme registry (View > Theme)
# A theme is one full look: tokens (ZED[mode]), QDarkStyle remap, editor scheme and an optional extra QSS layer.
# Spyder itself only knows "dark" / "light" (its icons and base stylesheet), so a theme has a mode and the
# rest of the IDE keeps reading ZED[current_theme()]. apply_theme() runs once, before Spyder builds its widgets;
# switching later saves the choice and restarts the IDE (Spyder bakes colours into widgets as it creates them).
EDITOR_SCHEMES["bw_graphite_classic"] = dict(_GRAPHITE_DARK[3], name="Graphite")
_BLOOD_DARK = (dict(ZED["dark"]), {k: dict(v) for k, v in _REMAP["dark"].items()}, dict(GRAPHITE))

#: (id, label, mode, family) in menu order; the default developer looks first, Smooth last.
THEME_LIST = [
    ("bloodwork_dark", "Bloodwork Dark", "dark", "bloodwork"),
    ("one_light", "One Light", "light", "bloodwork"),
    ("graphite", "Graphite", "dark", "graphite"),
    ("macos_dark", "macOS Dark", "dark", "macos"),
    ("macos_light", "macOS Light", "light", "macos"),
    ("smooth_dark", "Smooth Dark", "dark", "smooth"),
    ("smooth_light", "Smooth Light", "light", "smooth"),
]
DEFAULT_THEME = "bloodwork_dark"

#: accent choices (Theme settings): key -> per mode (text/icon colour, fill under white text)
ACCENTS = {
    "blue": {"label": "Blue", "dark": ("#8fb4ff", "#3368e0"), "light": ("#2f62d0", "#2f62d0")},
    "red": {"label": "Bloodwork red", "dark": ("#e8566b", "#d7354f"), "light": ("#c42a47", "#c42a47")},
    "green": {"label": "Green", "dark": ("#4fd69c", "#137a51"), "light": ("#117a4b", "#117a4b")},
    "purple": {"label": "Purple", "dark": ("#c8a2f5", "#7c4ddb"), "light": ("#7a3fc0", "#7a3fc0")},
    "orange": {"label": "Orange", "dark": ("#f5a04a", "#b0560a"), "light": ("#a8530b", "#a8530b")},
}
#: Smooth's default accent: Bloodcell red (TOKENS.md brand-500 / brand-400; the mock-up's Run and selection)
SMOOTH_ACCENT = "red"
ACCENT_CHOICES = [("Theme default", "")] + [(v["label"], k) for k, v in ACCENTS.items()]

_ACTIVE = {"id": DEFAULT_THEME, "accent": "", "reduce_motion": False}


def theme_ids() -> list[str]:
    return [t[0] for t in THEME_LIST]


def theme_info(theme_id: str) -> tuple[str, str, str, str]:
    return next((t for t in THEME_LIST if t[0] == theme_id), THEME_LIST[0])


def theme_mode(theme_id: str) -> str:
    return theme_info(theme_id)[2]


def theme_label(theme_id: str) -> str:
    return theme_info(theme_id)[1]


def paired_theme(theme_id: str, mode: str) -> str:
    """The theme of the same family in ``mode`` (Follow the system); the theme itself when it has no pair."""
    fam = theme_info(theme_id)[3]
    for t in THEME_LIST:
        if t[3] == fam and t[2] == mode:
            return t[0]
    return theme_id


def legacy_theme_id(choice: str, look: str = "graphite") -> str:
    """theme_choice2 (dark / light / system) + ide_look (graphite / macos) of earlier versions -> a theme id."""
    if look == "macos":
        return "macos_light" if choice == "light" else "macos_dark"
    return "one_light" if choice == "light" else DEFAULT_THEME


def active_theme() -> str:
    return _ACTIVE["id"]


def is_smooth(theme_id: str | None = None) -> bool:
    return theme_info(theme_id or _ACTIVE["id"])[3] == "smooth"


def reduce_motion() -> bool:
    return bool(_ACTIVE["reduce_motion"])


def set_reduce_motion(on: bool) -> None:
    _ACTIVE["reduce_motion"] = bool(on)


def accent_key() -> str:
    return _ACTIVE["accent"]


# ---- colour helpers
def _rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def mix(a: str, b: str, t: float) -> str:
    """``a`` moved ``t`` (0..1) towards ``b`` (hex colours)."""
    x, y = _rgb(a), _rgb(b)
    return "#%02x%02x%02x" % tuple(round(x[i] + (y[i] - x[i]) * t) for i in range(3))


def rgba(h: str, alpha: float) -> str:
    r, g, b = _rgb(h)
    return f"rgba({r},{g},{b},{alpha:g})"


def luminance(h: str) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = _rgb(h)
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# ---- Smooth (spec: /data/tmp/smooth-mock/TOKENS.md). ZED tokens are the *solid* look of glass over the
# wallpaper (Python painters need plain colours); SMOOTH holds the translucent values the QSS layer uses.
_SMOOTH_ZED = {
    "dark": {
        "title_bar": "transparent", "status_bar": "transparent", "panel": "#24141f", "surface": "#24141f",
        "elevated": "#2c1925", "editor": "#1f1119", "gutter": "#1f1119", "element": "#301e29",
        "element_hover": "#3a2733", "element_active": "#45303d", "element_selected": "#3c1d2c",
        "border": "#3d2a35", "border_variant": "#33222c", "border_focused": "#8fb4ff",
        "text": "#f7ecef", "text_muted": "#b9acb1", "text_placeholder": "#8e8187", "text_disabled": "#6c5f65",
        "accent": "#3368e0", "accent_fg": "#ffffff", "accent_hover": "#4a7cf0", "accent_text": "#8fb4ff",
        "scrollbar": "#4a3743", "scrollbar_hover": "#5e4855", "tab_inactive": "#24141f", "tab_active": "#2c1925",
        "selection": "#3c2a4a", "canvas": "#1a0e15", "canvas_dot": "#3b2a34", "ok": "#4fd69c", "warn": "#f5b94a",
        "down": "#ff8c6b", "info": "#8fb4ff",
    },
    "light": {
        "title_bar": "transparent", "status_bar": "transparent", "panel": "#fbeef1", "surface": "#fbeef1",
        "elevated": "#fffafb", "editor": "#fff8f9", "gutter": "#fff8f9", "element": "#ffffff",
        "element_hover": "#f6e3e8", "element_active": "#efd6dd", "element_selected": "#f6dbe2",
        "border": "#e8d3d9", "border_variant": "#f0e0e4", "border_focused": "#2f62d0",
        "text": "#2b1419", "text_muted": "#6e555b", "text_placeholder": "#977f86", "text_disabled": "#bfadb2",
        "accent": "#2f62d0", "accent_fg": "#ffffff", "accent_hover": "#2552b8", "accent_text": "#2f62d0",
        "scrollbar": "#e2cdd3", "scrollbar_hover": "#cdb3ba", "tab_inactive": "#fbeef1", "tab_active": "#ffffff",
        "selection": "#d9e2f7", "canvas": "#f7e9ed", "canvas_dot": "#e2ccd3", "ok": "#138a55", "warn": "#b87a0c",
        "down": "#cf4a2a", "info": "#2f6bd8",
    },
}
#: translucent values for the QSS layer and the backdrop painter (TOKENS.md §2)
SMOOTH = {
    "dark": {"glass": (30, 17, 26, 0.58), "glass_strong": (26, 14, 22, 0.78), "well": "rgba(255,240,244,0.055)",
             "well_hi": "rgba(255,240,244,0.09)", "rim": (255, 228, 236, 0.10), "rim_top": (255, 236, 242, 0.14),
             "divider": "rgba(255,228,236,0.08)", "text2": "rgba(247,236,239,0.66)", "text3": "rgba(247,236,239,0.42)",
             "shadow": [(0, 24, 60, -12, (8, 0, 6, 0.60)), (0, 4, 14, 0, (8, 0, 6, 0.35))],
             "wallpaper": {"base": "#120a12", "wp": ["#6e1a3a", "#3a2466", "#c0582f", "#1b2a55"],
                           "ribbon": ["#d7354f", "#c0582f", "#6a3cc8"]}},
    "light": {"glass": (255, 249, 250, 0.60), "glass_strong": (255, 250, 251, 0.86), "well": "rgba(255,255,255,0.62)",
              "well_hi": "rgba(255,255,255,0.85)", "rim": (255, 255, 255, 0.75), "rim_top": (255, 255, 255, 0.95),
              "divider": "rgba(70,20,32,0.08)", "text2": "#6e555b", "text3": "#a08990",
              "shadow": [(0, 24, 60, -14, (110, 40, 55, 0.22)), (0, 3, 10, 0, (110, 40, 55, 0.08))],
              "wallpaper": {"base": "#f7eeec", "wp": ["#f2bfc4", "#dccbf0", "#fad6b8", "#c7dbf0"],
                            "ribbon": ["#ffffff", "#f2bfc4", "#dccbf0"]}},
}
_SMOOTH_REMAP = {
    "dark": {"gray": {"B10": "#1f1119", "B20": "#24141f", "B30": "#2c1925", "B40": "#3d2a35", "B50": "#45303d",
                      "B60": "#544050", "B70": "#6c5f65", "B80": "#8e8187", "B90": "#a99ca1", "B100": "#b9acb1",
                      "B110": "#cdc1c5", "B120": "#ddd2d5", "B130": "#f7ecef", "B140": "#ffffff"}},
    "light": {"gray": {"B10": "#2b1419", "B20": "#3a2228", "B30": "#4a3036", "B40": "#5a4046", "B50": "#6e555b",
                       "B60": "#806870", "B70": "#977f86", "B80": "#bfadb2", "B90": "#d6c4c9", "B100": "#e8d3d9",
                       "B110": "#eedbe0", "B120": "#f0e0e4", "B130": "#fbeef1", "B140": "#fff8f9"}},
}
#: Smooth editor colours (TOKENS.md "Code syntax"; comments lifted to >= 4.5:1 on the editor background)
EDITOR_SCHEMES["bw_smooth_dark"] = {
    "name": "Smooth Dark",
    # translucent (#AARRGGBB): the code sits on the island's glass, as in the mock-up
    "background": "#3a1f1119", "currentline": "#14fff0f4", "currentcell": "#0afff0f4",
    "occurrence": "#3a2a4a", "ctrlclick": "#8fb4ff", "sideareas": "#3a1f1119",
    "matched_p": "#45303d", "unmatched_p": "#6e2030",
    "normal": ("#ede2e5", False, False), "keyword": ("#f27c95", False, False),
    "magic": ("#f27c95", False, False), "builtin": ("#f0a86a", False, False),
    "definition": ("#9dc2ff", False, False), "comment": ("#998a91", False, True),
    "string": ("#b8d98a", False, False), "number": ("#e7c46a", False, False),
    "instance": ("#c8a2f5", False, True),
}
EDITOR_SCHEMES["bw_smooth_light"] = {
    "name": "Smooth Light",
    "background": "#80fff8f9", "currentline": "#10c42a47", "currentcell": "#08c42a47",
    "occurrence": "#e3e9f8", "ctrlclick": "#2f62d0", "sideareas": "#80fff8f9",
    "matched_p": "#efd6dd", "unmatched_p": "#f6c6c6",
    "normal": ("#2b1419", False, False), "keyword": ("#b3243f", False, False),
    "magic": ("#b3243f", False, False), "builtin": ("#a55a12", False, False),
    "definition": ("#2d5fbf", False, False), "comment": ("#82696f", False, True),
    "string": ("#3d7a22", False, False), "number": ("#8f6200", False, False),
    "instance": ("#7a3fc0", False, True),
}
_SCHEME = {"dark": "bw_graphite", "light": "zed_one_light"}
_SCHEMES_ORIG: dict = {}


def scheme_for(theme: str) -> str:
    """The active theme's editor scheme for ``theme`` (its mode: dark / light)."""
    return _SCHEME.get(theme, _SCHEME["dark"])


def _set_tokens(mode: str, zed: dict, gray: dict | None = None, blue: dict | None = None) -> None:
    ZED[mode].clear()
    ZED[mode].update(zed)
    if gray:
        _REMAP[mode]["gray"].update(gray)
    if blue:
        _REMAP[mode]["blue"].update(blue)


def _accent_scale(mode: str, fill: str, ground: str) -> dict:
    """QDarkStyle's blue scale (selection, focus, highlights) rebuilt around ``fill``."""
    if mode == "dark":
        steps = {"B10": .10, "B20": .18, "B30": .28, "B40": .45, "B50": .75, "B60": .88, "B70": 1.0}
        out = {k: mix(ground, fill, t) for k, t in steps.items()}
        out.update({"B80": mix(fill, "#ffffff", .15), "B90": mix(fill, "#ffffff", .3), "B100": mix(fill, "#ffffff", .5)})
        return out
    out = {"B60": mix(fill, "#000000", .2), "B70": mix(fill, "#000000", .1), "B80": fill}
    out.update({k: mix(fill, "#ffffff", t) for k, t in
                (("B90", .35), ("B100", .55), ("B110", .68), ("B120", .8), ("B130", .88), ("B140", .94))})
    return out


def _apply_accent(mode: str, key: str) -> None:
    a = ACCENTS.get(key)
    if not a:
        return
    text, fill = a[mode]
    z = ZED[mode]
    z.update({"accent": fill, "accent_hover": mix(fill, "#ffffff" if mode == "dark" else "#000000", .14),
              "accent_fg": "#ffffff", "accent_text": text, "border_focused": text,
              "element_selected": mix(z["panel"], fill, .26 if mode == "dark" else .16),
              "selection": mix(z["editor"], fill, .30 if mode == "dark" else .18)})
    _REMAP[mode]["blue"].update(_accent_scale(mode, fill, z["panel"]))
    GRAPHITE.update({"acc": fill, "sel": rgba(fill, .22)})
    sch = EDITOR_SCHEMES.get(_SCHEME[mode])
    if sch is not None:
        sch["ctrlclick"] = text
        sch["occurrence"] = mix(ZED[mode]["editor"], fill, .28 if mode == "dark" else .16)


def apply_theme(theme_id: str, accent: str = "", reduce_motion_on: bool | None = None) -> str:
    """Make ``theme_id`` the IDE's look (before Spyder builds widgets). Returns its mode (dark / light)."""
    if theme_id not in theme_ids():
        theme_id = DEFAULT_THEME
    _id, label, mode, fam = theme_info(theme_id)
    global _LOOK
    if not _SCHEMES_ORIG:          # accents edit the active scheme: start each apply from the pristine ones
        _SCHEMES_ORIG.update({k: dict(v) for k, v in EDITOR_SCHEMES.items()})
    for k, v in _SCHEMES_ORIG.items():
        EDITOR_SCHEMES[k] = dict(v)
    _LOOK = "macos" if fam == "macos" else "graphite"
    if theme_id == "bloodwork_dark":
        _set_tokens("dark", _BLOOD_DARK[0], _BLOOD_DARK[1]["gray"], _BLOOD_DARK[1]["blue"])
        GRAPHITE.update(_BLOOD_DARK[2])
        _SCHEME["dark"] = "bw_graphite"
    elif theme_id == "graphite":
        _set_tokens("dark", _GRAPHITE_DARK[0], _GRAPHITE_DARK[1]["gray"], _GRAPHITE_DARK[1]["blue"])
        GRAPHITE.update(_GRAPHITE_DARK[2])
        _SCHEME["dark"] = "bw_graphite_classic"
    elif theme_id == "one_light":
        _set_tokens("light", _ONE_LIGHT[0], _ONE_LIGHT[1]["gray"], _ONE_LIGHT[1]["blue"])
        _SCHEME["light"] = "zed_one_light"
    elif fam == "macos":
        base = _BLOOD_DARK[0] if mode == "dark" else _ONE_LIGHT[0]
        _set_tokens(mode, dict(base, **_MACOS[mode]), _MACOS_REMAP[mode]["gray"], _MACOS_REMAP[mode]["blue"])
        if mode == "dark":
            GRAPHITE.update(_MACOS_GRAPHITE)
            _SCHEME["dark"] = "bw_graphite"
        else:
            _SCHEME["light"] = "zed_one_light"
    elif fam == "smooth":
        _set_tokens(mode, _SMOOTH_ZED[mode], _SMOOTH_REMAP[mode]["gray"])
        _REMAP[mode]["blue"].update(_accent_scale(mode, _SMOOTH_ZED[mode]["accent"], _SMOOTH_ZED[mode]["panel"]))
        if mode == "dark":
            z = _SMOOTH_ZED["dark"]
            GRAPHITE.update({"base": z["editor"], "panel": z["panel"], "raise": z["elevated"], "line": z["border"],
                             "fg": z["text"], "dim": z["text_muted"], "acc": z["accent"],
                             "sel": rgba(z["accent"], .22), "canvas": z["canvas"]})
        _SCHEME[mode] = f"bw_smooth_{mode}"
        accent = accent or SMOOTH_ACCENT
    ZED[mode].setdefault("accent_text", ZED[mode]["accent"])
    _apply_accent(mode, accent)
    THEME_NAMES[mode] = label
    _ACTIVE.update({"id": theme_id, "accent": accent})
    if reduce_motion_on is not None:
        _ACTIVE["reduce_motion"] = bool(reduce_motion_on)
    return mode


def extra_qss(theme: str) -> str:
    """The active theme's own QSS layer (after the shared one)."""
    if not is_smooth() or theme_mode(_ACTIVE["id"]) != theme:
        return ""
    from .smooth_style import smooth_qss
    return smooth_qss(theme)


def extra_dock_tabs_qss(theme: str) -> str:
    if not is_smooth() or theme_mode(_ACTIVE["id"]) != theme:
        return ""
    from .smooth_style import smooth_dock_tabs_qss
    return smooth_dock_tabs_qss(theme)
