"""Bloodwork's form back end for Blood (https://github.com/anomalyco/blood, MIT): pure Python, no helper binary.

The designer, Inspector and palette call these functions:

* ``form_json`` / ``form_write``: a ``.form`` file is JSON (name, caption, size, children with bounds/props/events).
* ``regen`` / ``sync_stubs``: ``x.form`` -> ``x.gen.blood`` (rewritten every save) and ``x.blood`` (your code:
  handler stubs are added for new events, empty unbound ones removed). See ``bloodgen``.
* ``palette``: the Blood ``ui`` controls the designer offers (Button, Label, Panel, Switch, ProgressBar).
* ``Server.request("render")``: draws the form the way Blood's dark theme draws it (QPainter), for the designer.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
import time
from pathlib import Path

from . import bloodgen


class BloodError(RuntimeError):
    """A back-end error (the IDE catches this type)."""


# ---------------------------------------------------------------------------- the Blood toolchain
def blood_path() -> str:
    """The ``blood`` command: $BLOOD (e.g. a wrapper that runs the compiler under QEMU on CPUs without AVX2), then
    ``blood`` on PATH, then ``~/.blood/bin/blood``."""
    env = os.environ.get("BLOOD")
    if env:
        return env
    found = shutil.which("blood")
    if found:
        return found
    home = Path.home() / ".blood" / "bin" / "blood"
    return str(home) if home.is_file() else "blood"


def blood_cc() -> str | None:
    """$BLOOD_CC: a C compiler (wrapper) for Blood's ``ui`` package, e.g. one that points it at wgpu-native."""
    return os.environ.get("BLOOD_CC") or None


def blood_env() -> dict:
    e = dict(os.environ)
    cc = blood_cc()
    if cc:
        e["BLOOD_CC"] = cc
    e.setdefault("BLOOD_CPU", "generic")
    return e


def cli_path() -> Path | None:
    return Path(blood_path())


def ide_dir() -> Path:
    return Path(__file__).resolve().parents[2]


def build_command() -> list[str]:
    return [blood_path(), "build"]


# ---------------------------------------------------------------------------- forms
def form_json(path: str | Path) -> dict:
    try:
        doc = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise BloodError(f"cannot read {path}: {e}") from e
    doc.setdefault("children", [])
    doc.setdefault("components", [])
    doc.setdefault("size", [400, 300])
    doc.setdefault("caption", doc.get("name", "Form"))
    for n, _ in _walk(doc.get("children")):
        n.setdefault("props", {})
        n.setdefault("events", {})
        n.setdefault("anchors", ["Left", "Top"])
    return doc


def _walk(nodes, parent=None):
    for n in nodes or []:
        yield n, parent
        yield from _walk(n.get("children"), n)


def form_write(path: str | Path, doc: dict, generate: bool = True) -> dict:
    clean = {k: v for k, v in doc.items() if not k.startswith("$")}
    Path(path).write_text(json.dumps(clean, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    report = {"written": str(path)}
    if generate:
        report.update(_generate(path, clean))
    return report


def regen(path: str | Path) -> dict:
    return _generate(path, form_json(path))


def sync_stubs(path: str | Path) -> dict:
    return _generate(path, form_json(path))


def _generate(path, doc: dict) -> dict:
    """A terminal form (kind Tui) -> bloodgen_tui (Bloodcell TUI); other forms -> bloodgen (Bloodcell GPU/Android)."""
    if doc.get("kind") == "Tui":
        from . import bloodgen_tui
        return bloodgen_tui.generate(path, doc)
    return bloodgen.generate(path, doc)


def new_project(kind: str, directory: str | Path) -> dict:
    if kind == "tui":
        from . import bloodgen_tui
        return bloodgen_tui.new_project(directory)
    return bloodgen.new_project(directory)


def new_form(project: str | Path, name: str = "", caption: str | None = None) -> dict:
    try:
        from . import bloodgen_tui
        if bloodgen_tui.is_tui_project(project):
            return bloodgen_tui.new_form(project, name, caption)
        return bloodgen.new_form(project, name, caption)
    except (ValueError, FileExistsError) as e:
        raise BloodError(str(e)) from e


# ---------------------------------------------------------------------------- palette
def _p(name, type_, default, doc="", choices=None, category="Appearance"):
    d = {"name": name, "type": type_, "default": default, "doc": doc, "category": category}
    if choices:
        d["choices"] = choices
    return d


_CLICK = {"name": "on_click", "doc": "The user clicked the control (or pressed Enter / Space on it).",
          "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}

CONTROLS = [
    {"type": "Button", "plain": "Button", "name_prefix": "btn", "default_size": [96, 36],
     "doc": "A push button: Blood ui `v.button_box` (sends a message when clicked).",
     "properties": [
         _p("caption", "string", "Button", "The text on the button", category="Content"),
         _p("color", "color", "#3a3a3c", "Fill colour"),
         _p("text_color", "color", "#ffffff", "Text colour"),
         _p("font_size", "float", 14.0, "Text size in points"),
         _p("radius", "float", 8.0, "Corner radius in points"),
         _p("bold", "bool", False, "Semibold text"),
     ],
     "events": [_CLICK], "default_event": "on_click"},
    {"type": "Label", "plain": "Label", "name_prefix": "lbl", "default_size": [120, 24],
     "doc": "Text: Blood ui `v.text_box`. Change it at run time with `frmMain.<name> = \"...\"`, its colour with "
            "`frmMain.<name>_color = \"#30d158\"` (\"\": the designer's Text colour).",
     "properties": [
         _p("caption", "string", "Label", "The text", category="Content"),
         _p("text_color", "color", "#ffffff", "Text colour"),
         _p("font_size", "float", 13.0, "Text size in points"),
         _p("align", "enum", "Left", "Horizontal alignment", ["Left", "Center", "Right"]),
         _p("bold", "bool", False, "Semibold text"),
         _p("fit_text", "bool", False, "Long text gets smaller to stay on one line (a calculator's result)"),
     ],
     "events": [], "default_event": None},
    {"type": "Panel", "plain": "Panel", "name_prefix": "pnl", "default_size": [160, 100],
     "doc": "A coloured rounded box: Blood ui `v.rect`. Clickable when you bind on_click. Its fill at run time: "
            "`frmMain.<name>_color` (\"\": the designer's Color).",
     "properties": [
         _p("color", "color", "#1c1c1e", "Fill colour"),
         _p("radius", "float", 10.0, "Corner radius in points"),
         _p("border_color", "color", "", "Border colour (empty: none)"),
     ],
     "events": [{**_CLICK, "default": False}], "default_event": "on_click"},
    {"type": "Switch", "plain": "Switch", "name_prefix": "sw", "default_size": [180, 32],
     "doc": "An on/off switch with a label: Blood `ui.kit.switch`. Its state is `frmMain.<name>` (bool).",
     "properties": [
         _p("caption", "string", "Switch", "The label", category="Content"),
         _p("checked", "bool", False, "On when the app starts", category="Content"),
     ],
     "events": [{"name": "on_toggle", "doc": "The user flipped the switch (frmMain.<name> already holds the new state).",
                 "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}],
     "default_event": "on_toggle"},
    {"type": "ProgressBar", "plain": "ProgressBar", "name_prefix": "pb", "default_size": [200, 8],
     "doc": "A bar filled from 0 to 100 %. Its value is `frmMain.<name>` (f32, 0..1).",
     "properties": [
         _p("value", "float", 0.5, "Fill, 0 to 1", category="Content"),
         _p("color", "color", "#0a84ff", "Fill colour"),
         _p("track_color", "color", "#3a3a3c", "Track colour"),
     ],
     "events": [], "default_event": None},
]
_CHANGE = {"name": "on_change", "doc": "The user changed the value (frmMain.<name> already holds it).",
           "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}
_TOGGLE = {"name": "on_toggle", "doc": "The user flipped it (frmMain.<name> already holds the new state).",
           "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}
_ITEMS_DOC = "One item a line (\"icon:Text\" shows Text)"

CONTROLS += [
    {"type": "Divider", "plain": "Divider", "name_prefix": "div", "default_size": [200, 1],
     "doc": "A thin line between groups.",
     "properties": [_p("color", "color", "#48484a", "Line colour")], "events": [], "default_event": None},
    {"type": "Badge", "plain": "Badge", "name_prefix": "bdg", "default_size": [44, 20],
     "doc": "A small pill with a count or a word. Its text is `frmMain.<name>`.",
     "properties": [_p("caption", "string", "3", "The text", category="Content"),
                    _p("color", "color", "#ff453a", "Fill colour"), _p("text_color", "color", "#ffffff", "Text colour")],
     "events": [], "default_event": None},
    {"type": "Input", "plain": "TextBox", "name_prefix": "txt", "default_size": [220, 36],
     "doc": "A one-line text field. Its text is `frmMain.<name>` (str).",
     "properties": [_p("value", "string", "", "The text it starts with", category="Content"),
                    _p("placeholder", "string", "", "Grey hint when empty", category="Content"),
                    _p("color", "color", "", "Fill colour (empty: the theme's)"),
                    _p("text_color", "color", "", "Text colour (empty: the theme's)"),
                    _p("font_size", "float", 13.0, "Text size in points")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "NumberInput", "plain": "NumberInput", "name_prefix": "num", "default_size": [160, 36],
     "doc": "A number with − and + buttons. Its value is `frmMain.<name>` (f64).",
     "properties": [_p("value", "float", 0.0, "The number it starts with", category="Content"),
                    _p("step", "float", 1.0, "What − and + change it by", category="Content"),
                    _p("color", "color", "", "Fill colour (empty: the theme's)"),
                    _p("font_size", "float", 13.0, "Text size in points")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "CheckBox", "plain": "CheckBox", "name_prefix": "chk", "default_size": [180, 28],
     "doc": "A check box with a label. Its state is `frmMain.<name>` (bool).",
     "properties": [_p("caption", "string", "CheckBox", "The label", category="Content"),
                    _p("checked", "bool", False, "Ticked when the app starts", category="Content"),
                    _p("accent", "color", "#0a84ff", "Tick colour")],
     "events": [_TOGGLE], "default_event": "on_toggle"},
    {"type": "Radio", "plain": "RadioButton", "name_prefix": "rb", "default_size": [160, 28],
     "doc": "One of a group of choices. Radio buttons with the same `group` turn each other off. Its state is "
            "`frmMain.<name>` (bool).",
     "properties": [_p("caption", "string", "Option", "The label", category="Content"),
                    _p("group", "string", "group1", "Buttons with the same group: one is on", category="Content"),
                    _p("checked", "bool", False, "On when the app starts", category="Content"),
                    _p("accent", "color", "#0066cc", "Colour when on")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Slider", "plain": "Slider", "name_prefix": "sld", "default_size": [200, 28],
     "doc": "Drag to pick a value between min and max. Its value is `frmMain.<name>` (f32).",
     "properties": [_p("value", "float", 0.5, "The value it starts at", category="Content"),
                    _p("min", "float", 0.0, "Left end", category="Content"),
                    _p("max", "float", 1.0, "Right end", category="Content"),
                    _p("accent", "color", "#0066cc", "Filled part and thumb")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Toggle", "plain": "ToggleButton", "name_prefix": "tgl", "default_size": [120, 36],
     "doc": "A button that stays down while on. Its state is `frmMain.<name>` (bool), its text `frmMain.<name>_caption`.",
     "properties": [_p("caption", "string", "Toggle", "The text", category="Content"),
                    _p("checked", "bool", False, "Down when the app starts", category="Content"),
                    _p("color", "color", "#3a3a3c", "Fill when up"), _p("accent", "color", "#0066cc", "Fill when down"),
                    _p("font_size", "float", 13.0, "Text size in points")],
     "events": [_TOGGLE], "default_event": "on_toggle"},
    {"type": "Tabs", "plain": "Tabs", "name_prefix": "tab", "default_size": [300, 38],
     "doc": "A row of tabs. The chosen index is `frmMain.<name>` (i64); its titles `frmMain.<name>_items`.",
     "properties": [_p("items", "text", "General\nAdvanced", _ITEMS_DOC, category="Content"),
                    _p("selected", "int", 0, "Chosen when the app starts", category="Content"),
                    _p("accent", "color", "#0066cc", "The line under the chosen tab")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "ListBox", "plain": "ListBox", "name_prefix": "lst", "default_size": [200, 140],
     "doc": "A scrolling list; one row is chosen. The index is `frmMain.<name>` (i64); its rows `frmMain.<name>_items`.",
     "properties": [_p("items", "text", "One\nTwo\nThree", _ITEMS_DOC, category="Content"),
                    _p("selected", "int", 0, "Chosen when the app starts", category="Content"),
                    _p("color", "color", "", "Fill (empty: the theme's)")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Segmented", "plain": "Segmented", "name_prefix": "seg", "default_size": [240, 32],
     "doc": "One choice of a few, side by side. The chosen index is `frmMain.<name>` (i64); its items `f.<name>_items`.",
     "properties": [_p("items", "text", "One\nTwo\nThree", _ITEMS_DOC, category="Content"),
                    _p("selected", "int", 0, "Chosen when the app starts", category="Content"),
                    _p("color", "color", "", "Track colour (empty: the theme's)"),
                    _p("selected_color", "color", "", "Chosen item's colour (empty: the theme's)")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Select", "plain": "ComboBox", "name_prefix": "cmb", "default_size": [200, 36],
     "doc": "A drop-down list. The chosen index is `frmMain.<name>` (i64); its items `f.<name>_items` (set them at run time).",
     "properties": [_p("items", "text", "One\nTwo\nThree", _ITEMS_DOC, category="Content"),
                    _p("selected", "int", 0, "Chosen when the app starts", category="Content"),
                    _p("color", "color", "", "Fill colour (empty: the theme's)"),
                    _p("font_size", "float", 13.0, "Text size in points")],
     "events": [_CHANGE], "default_event": "on_change"},
]
from . import bloodcell_more as _more
CONTROLS += _more.CONTROLS_MORE
_ICON_DIR = Path(__file__).with_name("assets") / "palette_blood"
try:
    _more.make_icons(_ICON_DIR)              # drawn once from Bloodcell's icon paths
except Exception:                            # no Qt SVG: the palette shows names instead
    pass
for _c in CONTROLS:
    # a Panel holds other controls (the designer drops into it; the generator nests their ids)
    _c.update(kinds=["forms"], visual=True, container=_c["type"] == "Panel", feature=None)
    if (_ICON_DIR / f"{_c['type']}.png").is_file():
        _c["icon"] = str(_ICON_DIR / f"{_c['type']}.png")     # white MDI glyph, tinted by the palette
    _c["doc"] = _c["doc"].replace("Blood ui `v.button_box` (sends a message when clicked)", "Bloodcell button") \
        .replace("Blood ui `v.text_box`", "Bloodcell label").replace("Blood ui `v.rect`", "Bloodcell panel") \
        .replace("Blood `ui.kit.switch`", "Bloodcell switch")
    if _c["type"] == "Switch":
        _c["properties"].append(_p("accent", "color", "#0a84ff", "Colour when on"))

# Delphi's TTimer: a non-visual control (the designer shows a marker); OnTimer every Interval ms while Enabled
CONTROLS.append({"type": "Timer", "plain": "Timer", "name_prefix": "tmr", "default_size": [32, 32],
                 "doc": "Calls its OnTimer handler every Interval milliseconds while Enabled (`frmMain.<name>_enabled`, "
                        "`frmMain.<name>_interval`). Linux and Web: real ticks; Android: not yet.",
                 "properties": [_p("interval", "int", 1000, "Milliseconds between OnTimer calls", category="Behavior"),
                                _p("enabled", "bool", True, "Ticking when the app starts", category="Behavior")],
                 "events": [{"name": "on_timer", "doc": "Interval milliseconds passed.",
                             "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}],
                 "default_event": "on_timer", "kinds": ["forms"], "visual": False, "container": False, "feature": None})

# Delphi's TAction: a non-visual component with a key combination; OnExecute runs when the keys are pressed
CONTROLS.append({"type": "Action", "plain": "Action", "name_prefix": "act", "default_size": [32, 32],
                 "doc": "A keyboard command: pressing Shortcut (\"mod+b\": mod is Ctrl, or Cmd on a Mac; several combinations "
                        "separated by commas; f1, escape, enter, up, down...) runs its OnExecute handler while Enabled "
                        "(`frmMain.<name>_enabled`). Linux and Web; Android has no keyboard shortcuts.",
                 "properties": [_p("shortcut", "string", "mod+s", "Key combination(s), e.g. mod+b or mod+enter", category="Behavior"),
                                _p("enabled", "bool", True, "Runs when the keys are pressed", category="Behavior")],
                 "events": [{"name": "on_execute", "doc": "The shortcut was pressed.",
                             "signature": "fn {handler}(mut frmMain: MainForm)", "default": True}],
                 "default_event": "on_execute", "kinds": ["forms"], "visual": False, "container": False, "feature": None})
if (_ICON_DIR / "Action.png").is_file():
    CONTROLS[-1]["icon"] = str(_ICON_DIR / "Action.png")

# Delphi's TMainMenu / TPopupMenu: non-visual components (the designer's tray), edited in the Menu editor;
# their MenuItems have a caption, a shortcut, Enabled and OnClick.
_ITEM_CLICK = {"name": "on_click", "doc": "The user picked this menu item.", "signature": "fn {handler}(mut frmMain: MainForm)",
               "default": True}
CONTROLS += [
    {"type": "MainMenu", "plain": "MainMenu", "name_prefix": "mainMenu", "default_size": [32, 32],
     "doc": "The form's menu bar (over the form's controls). Double-click it or use \"Menu editor…\" to add menus and "
            "items; each item's OnClick runs when it is picked.",
     "properties": [], "events": [], "default_event": None, "kinds": ["forms"], "visual": False, "container": False,
     "feature": None, "menu": "bar", "menu_item": "MenuItem"},
    {"type": "PopupMenu", "plain": "PopupMenu", "name_prefix": "popupMenu", "default_size": [32, 32],
     "doc": "A menu your code opens at a point: `frmMain.<name>_popup(x, y)`. Items as the main menu's.",
     "properties": [], "events": [], "default_event": None, "kinds": ["forms"], "visual": False, "container": False,
     "feature": None, "menu": "popup", "menu_item": "MenuItem"},
    {"type": "MenuItem", "plain": "MenuItem", "name_prefix": "mnu", "default_size": [0, 0],
     "doc": "One item of a menu: Caption (- for a separator), ShortCut, Enabled; OnClick.",
     "properties": [_p("caption", "string", "Item", "The text (- : a separator)", category="Content"),
                    _p("shortcut", "string", "", "Shown at the right (Ctrl+S)", category="Content"),
                    _p("enabled", "bool", True, "Can be picked", category="Behavior")],
     "events": [_ITEM_CLICK], "default_event": "on_click", "kinds": ["forms"], "visual": False, "container": False,
     "feature": None},
]

# Palette icons for the controls added after the loop above (Timer, MainMenu, PopupMenu, ...)
for _c in CONTROLS:
    if not _c.get("icon") and (_ICON_DIR / f"{_c['type']}.png").is_file():
        _c["icon"] = str(_ICON_DIR / f"{_c['type']}.png")

# Every control: Visible (frmMain.<name>_visible at run time) and OnClick (the whole control presses)
_CLICK_ANY = {"name": "on_click", "doc": "The user clicked the control.", "signature": "fn {handler}(mut frmMain: MainForm)",
              "default": False}
for _c in CONTROLS:
    if _c["type"] in ("Timer", "Action", "MainMenu", "PopupMenu", "MenuItem"):
        continue
    if not any(pp["name"] == "visible" for pp in _c["properties"]):
        _c["properties"].append(_p("visible", "bool", True, "Shown when the app starts (frmMain.<name>_visible)",
                                   category="Behavior"))
    if not any(e["name"] == "on_click" for e in _c["events"]):
        _c["events"].append(dict(_CLICK_ANY))

# The Object Inspector's "…" editors (prop_editors.py shapes) for every property that holds more than one value,
# a file, a date or a time: a list of items, a table of rows, a tree, several lines of text, a path picker.
_LIST = {"shape": "list", "isep": "\n", "join": "\n"}
_TEXT = {"shape": "text"}
_SHAPES = {
    ("*", "items"): _LIST, ("*", "labels"): _LIST, ("*", "buttons"): _LIST,
    ("TreeView", "items"): {"shape": "tree"}, ("TreeTable", "items"): {"shape": "tree"},
    ("Table", "rows"): {"shape": "table"}, ("Table", "columns"): {"shape": "list", "isep": "|", "join": "|"},
    ("DataTable", "rows"): {"shape": "table"}, ("DataTable", "columns"): _TEXT,
    ("Accordion", "items"): _TEXT, ("Timeline", "items"): _TEXT, ("ListView", "items"): _TEXT,
    ("MenuBar", "items"): _TEXT, ("ContextMenu", "items"): _TEXT, ("Notebook", "items"): _TEXT,
    ("PageStack", "items"): _TEXT,
    ("TextArea", "value"): _TEXT, ("Markdown", "value"): {"shape": "text", "lang": "markdown"},
    ("DiffView", "old"): _TEXT, ("DiffView", "new"): _TEXT, ("LineChart", "series"): _TEXT,
    ("MultiBarChart", "series"): _TEXT, ("AreaChart", "series"): _TEXT, ("ScatterChart", "points"): _TEXT,
    ("Image", "src"): {"shape": "path", "mode": "file"}, ("Video", "src"): {"shape": "path", "mode": "file"},
    ("Carousel", "items"): _TEXT,
    ("Calendar", "value"): {"shape": "datetime", "mode": "date"}, ("DatePicker", "value"): {"shape": "datetime", "mode": "date"},
    ("TimeField", "value"): {"shape": "datetime", "mode": "time"},
}
for _c in CONTROLS:
    for _prop in _c["properties"]:
        sh = _SHAPES.get((_c["type"], _prop["name"])) or (
            _SHAPES.get(("*", _prop["name"])) if _prop["type"] == "text" else None)
        if sh is None and _prop["type"] == "text":
            sh = _TEXT                 # any other several-lines property: the text editor
        if sh is not None and not _prop.get("shape"):
            _prop["shape"] = dict(sh)

# Pages as the component gallery groups them (layout after the Apache-2.0 NSH gallery); each component works on Linux (GPU) and Android (views).
PAGES = [
    ("Basic", ["Label", "Button", "Toggle", "Panel", "Divider", "Badge"] + _more.PAGES_MORE["Basic"]
     + ["Timer", "Action", "MainMenu", "PopupMenu"]),
    ("Lists", ["ListBox", "Tabs"] + _more.PAGES_MORE["Lists"]),
    ("Inputs", ["Input", "NumberInput", "CheckBox", "Radio", "Switch", "Slider", "Segmented", "Select"]
     + _more.PAGES_MORE["Inputs"]),
    ("Dates", _more.PAGES_MORE["Dates"]),
    ("Data", _more.PAGES_MORE["Data"]),
    ("Feedback", ["ProgressBar"] + _more.PAGES_MORE["Feedback"]),
    ("Media", _more.PAGES_MORE["Media"]),
]
PAGES += [(_k, _v) for _k, _v in _more.PAGES_MORE.items() if _k not in {_pg[0] for _pg in PAGES}]   # Layout, Menus

# Terminal (TUI) controls: Bloodcell TUI on batatui (bloodtui.py); only TUI forms (kind "tui") show their page.
from . import bloodtui as _tui
try:
    _tui.install_icons()
except Exception:                            # no icons: the palette shows names
    pass
CONTROLS += _tui.CONTROLS
PAGES.append(_tui.PAGE)

PALETTE = {
    "controls": CONTROLS,
    "pages": [{"name": n, "types": t, "unported": []} for n, t in PAGES],
    "form_events": [{"name": "on_create", "doc": "The form was made, before it shows (set up your data here).",
                     "signature": "fn {handler}(mut frmMain: MainForm)", "default": True},
                    {"name": "on_key", "doc": "A key no control used; arg: its name (q, 7, +, Enter, Escape, Backspace, F5, Ctrl+C, Up). "
                            "Ctrl+V: frmMain.clipboard holds the clipboard's text. (A Bloodcell form with OnKey takes the "
                            "keys before its fields.)",
                     "signature": "fn {handler}(mut frmMain: MainForm, key: str)", "default": False}],
    "icons": [],
    "menu_bar_h": 0,
    "tui_cell": [_tui.CW, _tui.CH],
}


def palette(kind: str | None = None) -> dict:
    return PALETTE


def meta(type_name: str) -> dict | None:
    return next((c for c in CONTROLS if c["type"] == type_name), None)


def prop(node: dict, name: str):
    """A control's property, or its palette default."""
    if name in (node.get("props") or {}):
        return node["props"][name]
    m = meta(node.get("type", "")) or {}
    return next((p["default"] for p in m.get("properties", []) if p["name"] == name), None)


# ---------------------------------------------------------------------------- preview (designer)
class Server:
    """The designer's preview host: draws the form with QPainter in Blood's dark-theme look."""

    def __init__(self, exe=None, env=None):
        self._lock = threading.Lock()
        self.owner = None

    def alive(self) -> bool:
        return True

    def request(self, cmd: str, **kw) -> dict:
        with self._lock:
            if cmd == "render":
                try:
                    density = float(kw.get("density") or 1.0)
                except (TypeError, ValueError):     # a named density ("standard", "compact"): 1:1 here
                    density = 1.0
                self._last_form = kw["form"]
                if kw["form"].get("kind") == "Tui":
                    return _tui.render(kw["form"], kw.get("out"), density, project=kw.get("base_dir"))
                return render(kw["form"], kw.get("out"), density, project=kw.get("base_dir"))
            if cmd == "design_click" and (getattr(self, "_last_form", None) or {}).get("kind") == "Tui":
                return _tui.tab_click(self._last_form, kw.get("name", ""), int(kw.get("x", 0)), int(kw.get("y", 0)))
            if cmd in ("design_click", "quit"):
                return {"ok": True}
            raise BloodError(f"Bloodwork's preview has no '{cmd}' command")

    def close(self):
        pass


_SERVER: Server | None = None


def server() -> Server:
    global _SERVER
    if _SERVER is None:
        _SERVER = Server()
    return _SERVER


BG = "#1c1c1e"


def _qcolor(s, fallback="#000000"):
    from qtpy.QtGui import QColor
    c = QColor(s or fallback)
    return c if c.isValid() else QColor(fallback)


def render(form: dict, out: str | None, density: float = 1.0, project: str | Path | None = None) -> dict:
    """Draws `form` into `out` (raw RGBA). `project`: the project folder (asset:/ pictures come from its assets)."""
    from qtpy.QtCore import QRectF, Qt
    from qtpy.QtGui import QFont, QImage, QPainter, QPen

    t0 = time.perf_counter()
    fw, fh = (int(v) for v in form.get("size", [400, 300]))
    w, h = max(1, int(fw * density)), max(1, int(fh * density))
    img = QImage(w, h, QImage.Format_RGBA8888)
    img.fill(_qcolor(form.get("props", {}).get("color") if isinstance(form.get("props"), dict) else None, BG))
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing)
    p.setRenderHint(QPainter.TextAntialiasing)
    p.scale(density, density)
    placed = []
    _more.begin_form(form, project)
    TH = _more._theme()                             # the form's scheme: field, raised and text colours for light forms
    paged_out = _more.hidden_by_page_stacks(form.get("children"), prop)     # on a page stack's other pages
    markers = []                                    # closed overlays: drawn last, over the controls

    def font(node, default_size):
        f = QFont("Inter")
        f.setPixelSize(max(1, int(round(float(prop(node, "font_size") or default_size)))))
        if prop(node, "bold"):
            f.setWeight(QFont.DemiBold)
        return f

    origin = {}                                     # a container's corner in form coordinates (children count from it)
    for n, _par in _walk(form.get("children")):
        x, y, cw, ch = (int(v) for v in n.get("bounds", [0, 0, 80, 24]))
        ox, oy = origin.get(_par["name"], (0, 0)) if _par is not None else (0, 0)
        origin[n["name"]] = (ox + x, oy + y)
        r = QRectF(x, y, cw, ch)
        t = n.get("type")
        p.save()
        p.translate(ox, oy)                         # a panel's children: their bounds are inside the panel
        p.setPen(Qt.NoPen)
        shown = _more.is_shown_overlay(n, prop)
        if shown is False or n.get("name") in paged_out:
            # a closed overlay: a marker only (it does not cover the form); a control on another page: nothing
            if shown is False:
                markers.append((n, ox + x, oy + y, cw, ch))
            p.restore()
            placed.append({"name": n["name"], "rect": [ox + x, oy + y, cw, ch], "visible": True, "container": False})
            continue
        p.setClipRect(QRectF(x - 1, y - 1, cw + 2, ch + 2))     # a control draws inside its bounds
        if t == "Button":
            p.setBrush(_qcolor(prop(n, "color"), "#3a3a3c"))
            rad = float(prop(n, "radius") or 0)
            p.drawRoundedRect(r, rad, rad)
            p.setPen(_qcolor(prop(n, "text_color"), "#ffffff"))
            p.setFont(font(n, 15))
            p.drawText(r, Qt.AlignCenter, str(prop(n, "caption") or ""))
        elif t == "Label":
            p.setPen(_qcolor(prop(n, "text_color"), "#ffffff"))
            p.setFont(font(n, 14))
            al = {"Center": Qt.AlignHCenter, "Right": Qt.AlignRight}.get(prop(n, "align"), Qt.AlignLeft)
            p.drawText(r, al | Qt.AlignVCenter, str(prop(n, "caption") or ""))
        elif t == "Panel":
            p.setBrush(_qcolor(prop(n, "color"), "#1c1c1e"))
            if prop(n, "border_color"):
                p.setPen(QPen(_qcolor(prop(n, "border_color")), 1))
            rad = float(prop(n, "radius") or 0)
            p.drawRoundedRect(r, rad, rad)
        elif t == "Switch":
            on = bool(prop(n, "checked"))
            tw, th = 40, 24
            tr = QRectF(x + cw - tw, y + (ch - th) / 2, tw, th)
            p.setBrush(_qcolor("#0a84ff" if on else "#48484a"))
            p.drawRoundedRect(tr, th / 2, th / 2)
            p.setBrush(_qcolor("#ffffff"))
            d = th - 4
            p.drawEllipse(QRectF(tr.right() - d - 2 if on else tr.left() + 2, tr.top() + 2, d, d))
            p.setPen(_qcolor("#ffffff"))
            p.setFont(font(n, 14))
            p.drawText(QRectF(x, y, cw - tw - 8, ch), Qt.AlignLeft | Qt.AlignVCenter, str(prop(n, "caption") or ""))
        elif t == "ProgressBar":
            p.setBrush(_qcolor(prop(n, "track_color"), "#3a3a3c"))
            p.drawRoundedRect(r, ch / 2, ch / 2)
            v = max(0.0, min(1.0, float(prop(n, "value") or 0)))
            p.setBrush(_qcolor(prop(n, "color"), "#0a84ff"))
            p.drawRoundedRect(QRectF(x, y, cw * v, ch), ch / 2, ch / 2)
        elif t == "Divider":
            p.setBrush(_qcolor(prop(n, "color"), "#48484a"))
            p.drawRect(r)
        elif t == "Badge":
            p.setBrush(_qcolor(prop(n, "color"), "#ff453a"))
            p.drawRoundedRect(r, ch / 2, ch / 2)
            p.setPen(_qcolor(prop(n, "text_color"), "#ffffff"))
            f = QFont("Inter"); f.setPixelSize(15); f.setWeight(QFont.DemiBold); p.setFont(f)
            p.drawText(r, Qt.AlignCenter, str(prop(n, "caption") or ""))
        elif t in ("Input", "NumberInput", "Select"):
            p.setBrush(_qcolor(prop(n, "color"), TH["field"]))
            p.drawRoundedRect(r, 8, 8)
            p.setFont(font(n, 14))
            if t == "Input":
                txt = str(prop(n, "value") or "")
                p.setPen(_qcolor(TH["fg"] if txt else "#8e8e93"))
                p.drawText(r.adjusted(10, 0, -10, 0), Qt.AlignLeft | Qt.AlignVCenter, txt or str(prop(n, "placeholder") or ""))
            elif t == "NumberInput":
                p.setPen(_qcolor(TH["fg"]))
                v = float(prop(n, "value") or 0)
                p.drawText(r, Qt.AlignCenter, str(int(v)) if v == int(v) else str(v))
                p.drawText(QRectF(x, y, ch, ch), Qt.AlignCenter, "−")
                p.drawText(QRectF(x + cw - ch, y, ch, ch), Qt.AlignCenter, "+")
            else:
                items = str(prop(n, "items") or "").split("\n")
                i = int(prop(n, "selected") or 0)
                shown = items[i] if 0 <= i < len(items) else ""
                shown = shown.split(":", 1)[1] if ":" in shown and " " not in shown.split(":", 1)[0] else shown
                p.setPen(_qcolor(TH["fg"]))
                p.drawText(r.adjusted(10, 0, -24, 0), Qt.AlignLeft | Qt.AlignVCenter, shown)
                p.setPen(_qcolor("#8e8e93"))
                p.drawText(r.adjusted(0, 0, -10, 0), Qt.AlignRight | Qt.AlignVCenter, "▾")
        elif t == "Toggle":
            on = bool(prop(n, "checked"))
            p.setBrush(_qcolor(prop(n, "accent"), "#0066cc") if on else _qcolor(prop(n, "color"), "#3a3a3c"))
            p.drawRoundedRect(r, 8, 8)
            p.setPen(_qcolor("#ffffff" if on else TH["fg"])); p.setFont(font(n, 14))
            p.drawText(r, Qt.AlignCenter, str(prop(n, "caption") or ""))
        elif t == "Tabs":
            items = [it.split(":", 1)[1] if ":" in it and " " not in it.split(":", 1)[0] else it for it in str(prop(n, "items") or "").split("\n")]
            sel = int(prop(n, "selected") or 0)
            p.setBrush(_qcolor(TH["field"])); p.drawRect(QRectF(x, y + ch - 1, cw, 1))
            p.setFont(font(n, 14)); fm = p.fontMetrics(); tx = x
            for i, it in enumerate(items):
                tw = fm.horizontalAdvance(it) + 28
                p.setPen(_qcolor(TH["fg"] if i == sel else "#8e8e93")); p.drawText(QRectF(tx, y, tw, ch - 2), Qt.AlignCenter, it)
                if i == sel:
                    p.setPen(Qt.NoPen); p.setBrush(_qcolor(prop(n, "accent"), "#0066cc")); p.drawRect(QRectF(tx + 8, y + ch - 2, tw - 16, 2))
                tx += tw
        elif t == "ListBox":
            p.setBrush(_qcolor(prop(n, "color"), "#1c1c1e")); p.drawRoundedRect(r, 8, 8)
            items = [it.split(":", 1)[1] if ":" in it and " " not in it.split(":", 1)[0] else it for it in str(prop(n, "items") or "").split("\n")]
            sel = int(prop(n, "selected") or 0); p.setFont(font(n, 14)); ry = y + 4
            for i, it in enumerate(items):
                if ry + 34 > y + ch: break
                if i == sel:
                    p.setPen(Qt.NoPen); p.setBrush(_qcolor(TH["field"])); p.drawRoundedRect(QRectF(x + 4, ry, cw - 8, 34), 6, 6)
                p.setPen(_qcolor(TH["fg"])); p.drawText(QRectF(x + 14, ry, cw - 20, 34), Qt.AlignLeft | Qt.AlignVCenter, it)
                ry += 36
        elif t == "Slider":
            lo, hi, val = float(prop(n, "min") or 0), float(prop(n, "max") or 1), float(prop(n, "value") or 0)
            r_ = 0 if hi <= lo else max(0.0, min(1.0, (val - lo) / (hi - lo)))
            cy = y + ch / 2
            p.setBrush(_qcolor("#48484a")); p.drawRoundedRect(QRectF(x + 10, cy - 2, cw - 20, 4), 2, 2)
            p.setBrush(_qcolor(prop(n, "accent"), "#0066cc")); p.drawRoundedRect(QRectF(x + 10, cy - 2, (cw - 20) * r_, 4), 2, 2)
            p.setBrush(_qcolor("#ffffff")); p.drawEllipse(QRectF(x + (cw - 20) * r_, cy - 10, 20, 20))
        elif t == "Radio":
            on = bool(prop(n, "checked"))
            b = QRectF(x, y + (ch - 20) / 2, 20, 20)
            p.setBrush(Qt.NoBrush); p.setPen(QPen(_qcolor(prop(n, "accent"), "#0066cc") if on else _qcolor("#8e8e93"), 2))
            p.drawEllipse(b.adjusted(1, 1, -1, -1))
            if on:
                p.setPen(Qt.NoPen); p.setBrush(_qcolor(prop(n, "accent"), "#0066cc")); p.drawEllipse(b.adjusted(5, 5, -5, -5))
            p.setPen(_qcolor(TH["fg"])); p.setFont(font(n, 14))
            p.drawText(QRectF(x + 30, y, cw - 30, ch), Qt.AlignLeft | Qt.AlignVCenter, str(prop(n, "caption") or ""))
        elif t == "CheckBox":
            on = bool(prop(n, "checked"))
            b = QRectF(x, y + (ch - 20) / 2, 20, 20)
            if on:
                p.setBrush(_qcolor(prop(n, "accent"), "#0a84ff")); p.drawRoundedRect(b, 5, 5)
                p.setPen(_qcolor("#ffffff")); p.setFont(font(n, 12)); p.drawText(b, Qt.AlignCenter, "✓")
            else:
                p.setBrush(Qt.NoBrush); p.setPen(QPen(_qcolor("#8e8e93"), 2)); p.drawRoundedRect(b, 5, 5)
            p.setPen(_qcolor(TH["fg"])); p.setFont(font(n, 14))
            p.drawText(QRectF(x + 30, y, cw - 30, ch), Qt.AlignLeft | Qt.AlignVCenter, str(prop(n, "caption") or ""))
        elif t == "Segmented":
            p.setBrush(_qcolor(prop(n, "color"), TH["field"]))
            p.drawRoundedRect(r, 8, 8)
            items = [it.split(":", 1)[1] if ":" in it and " " not in it.split(":", 1)[0] else it
                     for it in str(prop(n, "items") or "").split("\n")]
            sel = int(prop(n, "selected") or 0)
            seg = (cw - 4) / max(1, len(items))
            p.setFont(font(n, 13))
            for i, it in enumerate(items):
                sr = QRectF(x + 2 + i * seg, y + 2, seg - 2, ch - 4)
                if i == sel:
                    p.setPen(Qt.NoPen); p.setBrush(_qcolor(prop(n, "selected_color"), "#636366" if _more._CTX["dark"] else "#ffffff")); p.drawRoundedRect(sr, 6, 6)
                p.setPen(_qcolor(TH["fg"])); p.drawText(sr, Qt.AlignCenter, it)
        elif _more.preview_more(p, n, prop, _qcolor, font):
            pass
        else:
            p.setPen(QPen(_qcolor("#ff453a"), 1, Qt.DashLine))
            p.setBrush(Qt.NoBrush)
            p.drawRect(r)
            p.drawText(r, Qt.AlignCenter, f"{t}?")
        p.restore()
        placed.append({"name": n["name"], "rect": [ox + x, oy + y, cw, ch], "visible": True, "container": False})
    taken = []                                      # markers side by side, not over each other
    for n, x, y, cw, ch in markers:
        mx, my, mw = x, y, _more.marker_width(n)
        moved = True
        while moved:
            moved = False
            for tx, ty, tw in taken:
                if mx < tx + tw + 4 and tx < mx + mw and abs(my - ty) < 26:
                    mx, moved = tx + tw + 6, True
            if mx + mw > fw and mx > x:
                mx, my, moved = x, my + 28, True
        _more.draw_marker(p, n, mx, my)
        taken.append((mx, my, mw))
    p.end()
    img = img.convertToFormat(QImage.Format_RGBA8888)
    if out:
        ptr = img.constBits()
        ptr.setsize(img.sizeInBytes())
        Path(out).write_bytes(bytes(ptr))
    ms = (time.perf_counter() - t0) * 1000
    return {"ok": True, "w": w, "h": h, "placed": placed, "warnings": [], "ms": {"total": ms}}
