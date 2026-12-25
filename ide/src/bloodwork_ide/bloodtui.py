"""Terminal (TUI) forms in Bloodwork: the TUI palette, the designer's character-grid preview and what the generator
needs to know about each control (Bloodcell TUI, ``Bloodcell/tui``; terminal widgets from batatui, MIT).

A TUI form is a ``.form`` with ``"kind": "Tui"``. Bounds are pixels on the designer's grid of 10 x 20 pixel cells
(the palette's ``tui_cell``), so a control at (20, 40, 100, 20) sits at cell (2, 2) and is 10 cells wide, 1 high.
The preview draws each control the way Bloodcell TUI draws it in a terminal (same characters and colours) and
paints the grid with the IDE's cell painter (tui_cells.py).
"""
from __future__ import annotations

import time
import unicodedata

CW, CH = 10, 20          # designer pixels per terminal cell


def _p(name, type_, default, doc="", choices=None, category="Appearance", shape=None):
    d = {"name": name, "type": type_, "default": default, "doc": doc, "category": category}
    if choices:
        d["choices"] = choices
    if shape:
        d["shape"] = shape
    return d


SIG = "fn {handler}(mut frmMain: MainForm)"
SIG_ARG = "fn {handler}(mut frmMain: MainForm, arg: str)"
#: events whose handler gets the event's text (a menu item, a key, a file, "ok"/"cancel", a column)
ARG_EVENTS = {"on_item", "on_key", "on_open", "on_close", "on_sort"}


def _ev(name, doc, default=False):
    return {"name": name, "doc": doc, "signature": SIG_ARG if name in ARG_EVENTS else SIG, "default": default}


CLICK = _ev("on_click", "Enter / Space on it, or a mouse click.", True)
CHANGE = _ev("on_change", "The user changed the value (read it with frmMain.ui.text / value / index / checked).", True)
ENTER = _ev("on_enter", "Enter pressed in the field.")
SELECT = _ev("on_select", "Another row was selected (frmMain.ui.index(\"name\"), frmMain.ui.item(\"name\")).", True)
OPEN = _ev("on_open", "Enter or a second click on a row; arg: the row's text (a FilePicker: the file's path).")
ITEM = _ev("on_item", "A menu item / command was picked; arg: its caption (a command palette: its id).", True)
CLOSE = _ev("on_close", "The dialog closed; arg: \"ok\" or \"cancel\".", True)
TIMER = _ev("on_timer", "Interval milliseconds passed.", True)
SORT = _ev("on_sort", "A column was sorted (click on its title, < > s keys); arg: the column number.")

LIST = {"shape": "list", "isep": "\n", "join": "\n"}
TEXT = {"shape": "text"}
BAR_LIST = {"shape": "list", "isep": "|", "join": "|"}
BORDER = _p("border", "enum", "Rounded", "Frame lines", ["Rounded", "Plain", "Double", "Thick", "None"])


def T(type_, prefix, cells, doc, props, events=(), default_event=None, visual=True, container=False, **extra):
    d = {"type": type_, "plain": type_[3:], "name_prefix": prefix, "default_size": [cells[0] * CW, cells[1] * CH],
         "doc": doc, "properties": props, "events": list(events),
         "default_event": default_event or (events[0]["name"] if events else None),
         "kinds": ["tui"], "visual": visual, "container": container, "feature": None}
    d.update(extra)
    return d


CONTROLS = [
    T("TuiLabel", "lbl", (12, 1), "Text in the terminal (batatui Paragraph, wraps).",
      [_p("caption", "string", "Label", category="Content"), _p("alignment", "enum", "Left", "", ["Left", "Center", "Right"]),
       _p("bold", "bool", False), _p("color", "color", "", "Text colour (empty: the theme's)")]),
    T("TuiButton", "btn", (10, 1), "A push button: Enter / Space / click. Default: Enter anywhere presses it; Cancel: Esc.",
      [_p("caption", "string", "OK", category="Content"), _p("default", "bool", False, "Enter on the form presses it", category="Behavior"),
       _p("cancel", "bool", False, "Esc on the form presses it", category="Behavior"),
       _p("enabled", "bool", True, category="Behavior"), _p("color", "color", "", "Colour of a Default button")], [CLICK]),
    T("TuiEdit", "edt", (20, 1), "A one-line text field with a cursor.",
      [_p("text", "string", "", category="Content"), _p("placeholder", "string", "", "Shown while empty"),
       _p("password", "bool", False, "Shows • for each character", category="Behavior"),
       _p("max_length", "int", 0, "0: no limit", category="Behavior"), _p("enabled", "bool", True, category="Behavior")],
      [CHANGE, ENTER]),
    T("TuiMemo", "mmo", (30, 6), "Several lines of text: Enter adds a line, arrows move.",
      [_p("text", "text", "", category="Content", shape=TEXT), _p("title", "string", ""),
       _p("read_only", "bool", False, category="Behavior"), _p("word_wrap", "bool", True), BORDER], [CHANGE]),
    T("TuiMaskedEdit", "msk", (18, 1), "A field with a mask: 9 a digit, A a letter, * anything; other characters as written.",
      [_p("mask", "string", "(999) 999-9999", category="Content"), _p("text", "string", "", "What was typed (no mask characters)", category="Content")],
      [CHANGE, ENTER]),
    T("TuiNumberEdit", "num", (12, 1), "A number: type it, or Up / Down / PgUp / PgDn.",
      [_p("value", "float", 1.0, category="Content"), _p("min", "float", 0.0, category="Behavior"),
       _p("max", "float", 100.0, category="Behavior"), _p("step", "float", 1.0, category="Behavior"),
       _p("decimals", "int", 0)], [CHANGE]),
    T("TuiDateEdit", "dte", (14, 1), "A date YYYY-MM-DD: Left / Right pick the part, Up / Down change it.",
      [_p("date", "string", "2026-12-24", category="Content", shape={"shape": "datetime", "mode": "date"})], [CHANGE]),
    T("TuiCheckBox", "chk", (16, 1), "[x] Caption: Space / Enter / click toggle it.",
      [_p("caption", "string", "CheckBox", category="Content"), _p("checked", "bool", False, category="Content"),
       _p("enabled", "bool", True, category="Behavior")], [CHANGE]),
    T("TuiSwitch", "sw", (16, 1), "An on / off switch.",
      [_p("caption", "string", "Wi-Fi", category="Content"), _p("checked", "bool", False, category="Content"),
       _p("enabled", "bool", True, category="Behavior")], [CHANGE]),
    T("TuiRadioGroup", "rg", (20, 5), "One choice of several (Up / Down).",
      [_p("title", "string", "Choose"), _p("items", "text", "Option 1\nOption 2\nOption 3", "One a line", category="Content", shape=LIST),
       _p("item_index", "int", 0, category="Content"), BORDER], [CHANGE]),
    T("TuiComboBox", "cb", (16, 1), "A drop-down list: Enter opens it, Up / Down change the choice.",
      [_p("items", "text", "Small\nMedium\nLarge", "One a line", category="Content", shape=LIST),
       _p("item_index", "int", 0, category="Content"), _p("placeholder", "string", "", "Shown with nothing chosen")], [CHANGE]),
    T("TuiListBox", "lb", (20, 8), "A list (batatui List): arrows, PgUp / PgDn, Home / End, clicks.",
      [_p("title", "string", ""), _p("items", "text", "Item 1\nItem 2\nItem 3", "One a line", category="Content", shape=LIST),
       _p("item_index", "int", 0, category="Content"), BORDER], [SELECT, OPEN]),
    T("TuiTable", "tbl", (40, 8), "Rows and columns (batatui Table).",
      [_p("title", "string", ""), _p("columns", "string", "Name:12|City:12|Age:5", "Title:width, separated by |", category="Content", shape=BAR_LIST),
       _p("rows", "text", "Ada|London|36\nLinus|Helsinki|54\nGrace|New York|85", "One row a line, cells separated by |",
          category="Content", shape={"shape": "table"}),
       _p("row_index", "int", 0, category="Content"), BORDER], [SELECT, OPEN]),
    T("TuiDataGrid", "dg", (44, 9), "A table that sorts (click a title, or < > to pick the column and s to reverse) and "
      "colours signed numbers.",
      [_p("title", "string", ""), _p("columns", "string", "Symbol:8|Price:9|Change:8|Volume:9", "Title:width, separated by |",
                                     category="Content", shape=BAR_LIST),
       _p("rows", "text", "AAPL|227.48|+1.24|52.1M\nMSFT|415.10|-0.82|18.4M\nNVDA|138.07|+3.91|201.3M\nTSLA|249.85|-2.47|88.0M",
          "One row a line, cells separated by |", category="Content", shape={"shape": "table"}),
       _p("row_index", "int", 0, category="Content"), _p("sort_column", "int", -1, "-1: as written", category="Behavior"),
       _p("sort_descending", "bool", False, category="Behavior"),
       _p("signed_columns", "string", "Change", "Columns whose + / - numbers are green / red"), BORDER], [SELECT, OPEN, SORT]),
    T("TuiTree", "tv", (24, 10), "A tree: two leading spaces a level; Right / Left open and close, Enter opens a leaf.",
      [_p("title", "string", ""), _p("items", "text", "Animals\n  Mammals\n    Cat\n    Dog\n  Birds\n    Robin\nPlants\n  Oak",
                                     "Two spaces a level", category="Content", shape={"shape": "tree"}),
       _p("item_index", "int", 0, category="Content"), _p("expanded", "bool", True, "Every branch open at the start"), BORDER],
      [SELECT, OPEN, CHANGE]),
    T("TuiTabs", "tabs", (50, 14), "Pages with a tab strip (Left / Right, clicks). Style Wizard: no strip; Next / Back "
      "buttons change active_page.",
      [_p("active_page", "int", 0, category="Content"), _p("style", "enum", "Tabs", "", ["Tabs", "Wizard"])],
      [CHANGE], container=True, page_type="TuiTabSheet"),
    T("TuiTabSheet", "tab", (48, 11), "One page of a TuiTabs.", [_p("caption", "string", "Page", category="Content")],
      container=True),
    T("TuiPanel", "pnl", (30, 8), "A frame that holds controls.", [_p("title", "string", "Panel"), BORDER], container=True),
    T("TuiScrollBox", "sb", (30, 8), "A frame whose controls scroll (the wheel, or Tab into a control below).",
      [_p("title", "string", "Details"), BORDER], container=True),
    T("TuiSplitPane", "split", (40, 10), "Two sides: its first two controls fill them.",
      [_p("orientation", "enum", "Vertical", "Vertical: left | right", ["Vertical", "Horizontal"]),
       _p("ratio", "int", 50, "Percent for the first side")], container=True),
    T("TuiCollapsible", "col", (30, 6), "A section that opens and closes (Space / Enter / click on its header).",
      [_p("title", "string", "Advanced"), _p("open", "bool", True, category="Content")], [CHANGE], container=True),
    T("TuiMenuBar", "menu", (80, 1), "The menu bar: F10 or a click opens it. Menus: \"&File: &New|&Open|-|&Quit; "
      "&Help: &About\"; a tab and text after a caption is its shortcut label.",
      [_p("menus", "text", "&File: &New|&Open|&Save|-|&Quit; &Edit: Cu&t|&Copy|&Paste; &Help: &About", category="Content", shape=TEXT),
       _p("right_text", "string", "", "Shown at the right end")], [ITEM]),
    T("TuiPopupMenu", "pm", (16, 6), "A menu that opens on a right click (over its target control, or anywhere), or "
      "with frmMain.ui.popup(\"name\", x, y).",
      [_p("items", "string", "Cu&t|&Copy|&Paste|-|Select &All", "Separated by |", category="Content", shape=BAR_LIST),
       _p("target", "string", "", "Control it belongs to (empty: the whole form)", category="Behavior")],
      [ITEM], visual=False),
    T("TuiStatusBar", "status", (80, 1), "A status line; panels separated by |.",
      [_p("panels", "string", "Ready|Ln 1, Col 1", category="Content")]),
    T("TuiKeyHelp", "keys", (40, 1), "The keys an app uses: \"q=quit, ?=help\".",
      [_p("keys", "string", "Tab=next, Enter=open, q=quit", category="Content")]),
    T("TuiShortcuts", "sc", (4, 1), "Key bindings for the whole form: \"q=quit, F5=refresh\" fires OnItem(\"quit\").",
      [_p("keys", "string", "q=quit, F5=refresh", category="Content"), _p("enabled", "bool", True, category="Behavior")],
      [ITEM], visual=False),
    T("TuiGauge", "gauge", (30, 1), "Progress as a filled bar (batatui Gauge).",
      [_p("position", "int", 40, category="Content"), _p("max", "int", 100, category="Behavior"),
       _p("label", "string", ""), _p("title", "string", "", "A frame with this title"), _p("color", "color", "")]),
    T("TuiLineGauge", "lg", (30, 1), "Progress on one line (batatui LineGauge).",
      [_p("position", "int", 40, category="Content"), _p("max", "int", 100, category="Behavior"),
       _p("title", "string", ""), _p("color", "color", "")]),
    T("TuiSparkline", "spark", (30, 3), "A small chart of the last values (batatui Sparkline); frmMain.ui.push_value adds one.",
      [_p("values", "string", "1 4 2 6 3 8 5 9 4 7 6 8", "Numbers separated by spaces", category="Content"),
       _p("title", "string", ""), _p("color", "color", "")]),
    T("TuiBarChart", "bars", (36, 10), "Bars with labels (batatui BarChart).",
      [_p("values", "text", "Mon:4\nTue:7\nWed:5\nThu:9\nFri:6", "label:value, one a line", category="Content", shape=LIST),
       _p("title", "string", ""), _p("bar_width", "int", 5), _p("bar_gap", "int", 1), _p("horizontal", "bool", False),
       _p("max", "int", 0, "0: the largest value"), _p("color", "color", "", "Empty: a colour per bar")]),
    T("TuiChart", "chart", (40, 12), "Lines, dots or bars over time (batatui Chart, Braille dots); one series a line.",
      [_p("series", "text", "CPU: 10 30 25 50 40 70 55 80\nGPU: 5 15 30 20 45 35 60 50", "name: numbers", category="Content", shape=TEXT),
       _p("title", "string", ""), _p("graph_type", "enum", "Line", "", ["Line", "Scatter", "Bar", "Area"])]),
    T("TuiPieChart", "pie", (36, 10), "Shares of a whole (drawn on a batatui Canvas).",
      [_p("values", "text", "Rent:1200\nFood:450\nTravel:300\nOther:150", "label:value, one a line", category="Content", shape=LIST),
       _p("title", "string", ""), _p("donut", "bool", False), _p("legend", "bool", True)]),
    T("TuiCanvas", "cnv", (30, 10), "Shapes in a 0-100 world (batatui Canvas): rect x y w h colour, line x1 y1 x2 y2 colour, "
      "circle x y r colour, point x y colour, label x y text.",
      [_p("shapes", "text", "rect 10 10 80 80 cyan\nline 10 10 90 90 yellow\ncircle 50 50 20 lightgreen\nlabel 12 85 Canvas",
          category="Content", shape=TEXT), _p("title", "string", "")]),
    T("TuiCalendar", "cal", (24, 10), "A month (batatui Monthly): arrows move the day, PgUp / PgDn a month.",
      [_p("date", "string", "", "YYYY-MM-DD (empty: today)", category="Content", shape={"shape": "datetime", "mode": "date"}),
       _p("title", "string", ""), _p("show_surrounding", "bool", True, "Days of the months around")], [CHANGE, CLICK]),
    T("TuiSpinner", "spin", (20, 1), "Something is busy.",
      [_p("caption", "string", "Working…", category="Content"), _p("spinning", "bool", True, category="Behavior"),
       _p("style", "enum", "Dots", "", ["Dots", "Line"]), _p("interval_ms", "int", 100, category="Behavior"),
       _p("color", "color", "")]),
    T("TuiSlider", "sld", (24, 1), "A value along a track: Left / Right, PgUp / PgDn, clicks.",
      [_p("position", "int", 40, category="Content"), _p("min", "int", 0, category="Behavior"),
       _p("max", "int", 100, category="Behavior"), _p("step", "int", 1, category="Behavior"),
       _p("show_value", "bool", True), _p("color", "color", "")], [CHANGE]),
    T("TuiScrollbar", "scr", (1, 8), "A scroll bar (batatui Scrollbar).",
      [_p("orientation", "enum", "Vertical", "", ["Vertical", "Horizontal"]), _p("position", "int", 0, category="Content"),
       _p("content_length", "int", 100, category="Content"), _p("viewport", "int", 10, category="Content")]),
    T("TuiLog", "log", (40, 8), "Lines that come in (frmMain.ui.log(\"name\", \"INFO ...\")): ERROR / WARN / INFO coloured; "
      "follows the end unless scrolled.",
      [_p("title", "string", "Log"), _p("lines", "text", "", category="Content", shape=TEXT),
       _p("max_lines", "int", 1000, category="Behavior"), _p("show_time", "bool", True)]),
    T("TuiMessageList", "msgs", (50, 8), "Messages: from|subject|date|flags a line (u: unread, s: starred).",
      [_p("title", "string", ""), _p("items", "text", "Ada|Engine notes|09:12|u\nLinus|Patch review|Mon|\nGrace|Compiler talk|Sun|s",
                                     category="Content", shape=TEXT),
       _p("item_index", "int", 0, category="Content"), _p("dim_read", "bool", True), BORDER], [SELECT, OPEN]),
    T("TuiMarkdown", "md", (40, 10), "Markdown text: headings, lists, quotes, code, **bold**, *italic*, `code`.",
      [_p("text", "text", "# Release notes\n\nA **faster** start and a *new* menu.\n\n- Dark mode follows the system\n"
                          "- Search spans every page\n\nRun it with `blood run`.", category="Content",
          shape={"shape": "text", "lang": "markdown"}), _p("title", "string", "")]),
    T("TuiBigText", "big", (20, 3), "Large letters and digits (a 3x5 font in half blocks; Large: full blocks, 5 rows).",
      [_p("caption", "string", "12:45", category="Content"), _p("size", "enum", "Half", "", ["Half", "Large"]),
       _p("color", "color", "")]),
    T("TuiQrCode", "qr", (33, 17), "A QR code of the text (up to 106 bytes).",
      [_p("text", "string", "https://example.com", category="Content")]),
    T("TuiImage", "img", (20, 8), "A picture in true-colour half blocks (converted when the form is saved).",
      [_p("path", "string", "", "A PNG / JPEG, relative to the project", category="Content", shape={"shape": "path", "mode": "file"})]),
    T("TuiLink", "lnk", (20, 1), "A hyperlink (terminals with OSC 8 open it on click).",
      [_p("caption", "string", "example.com", category="Content"), _p("url", "string", "https://example.com", category="Content")],
      [CLICK]),
    T("TuiStatusDot", "dot", (16, 1), "● Caption, coloured by state.",
      [_p("caption", "string", "Database", category="Content"),
       _p("state", "enum", "Ok", "", ["Ok", "Warn", "Error", "Off", "Busy"], category="Content")]),
    T("TuiAlarmBanner", "alarm", (50, 1), "An alarm line: Enter acknowledges it.",
      [_p("text", "string", "Tank 2 level high (92 %)", category="Content"),
       _p("severity", "enum", "Critical", "", ["Critical", "Warning", "Info"]),
       _p("acknowledged", "bool", False, category="Content")], [CLICK, CHANGE]),
    T("TuiToast", "toast", (4, 1), "Short messages at the bottom right: frmMain.ui.toast(\"Saved\").",
      [_p("duration_ms", "int", 3000, category="Behavior")], visual=False),
    T("TuiConfirmDialog", "dlg", (40, 7), "A yes / no question: frmMain.ui.show(\"name\"); OnClose gets \"ok\" or \"cancel\".",
      [_p("title", "string", "Confirm"), _p("text", "string", "Are you sure?", category="Content"),
       _p("ok_caption", "string", "OK"), _p("cancel_caption", "string", "Cancel")], [CLOSE], visual=False),
    T("TuiInputDialog", "inp", (40, 8), "Asks for a line of text: frmMain.ui.show(\"name\"); the text is "
      "frmMain.ui.text(\"name\").",
      [_p("title", "string", "Input"), _p("prompt", "string", "Value:", category="Content"),
       _p("text", "string", "", category="Content"), _p("password", "bool", False, category="Behavior")], [CLOSE], visual=False),
    T("TuiFilePicker", "fp", (30, 12), "Folders and files: Enter opens a folder or picks a file (OnOpen gets its path).",
      [_p("directory", "string", ".", category="Content"), _p("mask", "string", "*", "*.txt: only those files"),
       _p("show_hidden", "bool", False), _p("title", "string", "Files"), BORDER], [OPEN, SELECT]),
    T("TuiCommandPalette", "cmd", (40, 8), "Ctrl+P (or the trigger key) opens it; type to filter. Commands: id=Label|key, "
      "one a line.",
      [_p("title", "string", "Command"),
       _p("commands", "text", "save=Save|Ctrl+S\nfind=Find|/\ntheme=Toggle theme|t\nquit=Quit|q", category="Content", shape=TEXT),
       _p("trigger", "string", ":", "A key that opens it (empty: Ctrl+P only)", category="Behavior"),
       _p("enabled", "bool", True, category="Behavior")], [ITEM], visual=False),
    T("TuiTerminal", "term", (40, 8), "Output of a command (lines your code adds with frmMain.ui.log). Running a shell in "
      "it is planned (needs a PTY).",
      [_p("command", "string", "make test", category="Content"), _p("title", "string", "Terminal"),
       _p("lines", "text", "", category="Content", shape=TEXT)]),
    T("TuiTimer", "tmr", (4, 1), "Calls OnTimer every Interval milliseconds while Enabled.",
      [_p("interval_ms", "int", 1000, category="Behavior"), _p("enabled", "bool", True, category="Behavior")],
      [TIMER], visual=False),
]
for _c in CONTROLS:
    if _c["visual"] and not any(p["name"] == "visible" for p in _c["properties"]):
        _c["properties"].append(_p("visible", "bool", True, "Shown when the app starts", category="Behavior"))
    if _c["visual"] and not any(e["name"] == "on_click" for e in _c["events"]):
        _c["events"].append(_ev("on_click", "A mouse click on it."))

PAGE = ("TUI", [c["type"] for c in CONTROLS if c["type"] != "TuiTabSheet"] + ["TuiTabSheet"])
FORM_EVENTS = [_ev("on_create", "The form was made, before it shows (set up your data here).", True),
               _ev("on_key", "A key no control used; arg: its name (\"q\", \"F5\", \"Ctrl+S\", \"Up\").")]
BY_TYPE = {c["type"]: c for c in CONTROLS}

# Palette icons: white Lucide glyphs (ISC) like the Visual Blood page's, the palette tints them; the glyph per
# control is Bloodwork's (tui_icons.py). Made by tools/make_tui_icons.py into assets/palette_tui.
def icon_dir():
    from pathlib import Path
    return Path(__file__).with_name("assets") / "palette_tui"


def install_icons() -> None:
    """Points each TUI control at its icon (assets/palette_tui/<Type>.png)."""
    out = icon_dir()
    for c in CONTROLS:
        f = out / f"{c['type']}.png"
        if f.is_file():
            c["icon"] = str(f)


# ---------------------------------------------------------------------------------------------- properties
def prop(node: dict, name: str):
    props = node.get("props") or {}
    if name in props:
        return props[name]
    m = BY_TYPE.get(node.get("type", ""))
    for p in (m or {}).get("properties", []):
        if p["name"] == name:
            return p["default"]
    return None


def cells(node: dict) -> tuple[int, int, int, int]:
    x, y, w, h = (int(v) for v in node.get("bounds", [0, 0, 100, 20]))
    return round(x / CW), round(y / CH), max(1, round(w / CW)), max(1, round(h / CH))


def lines(s) -> list[str]:
    return [ln for ln in str(s or "").split("\n") if ln.strip() != ""]


def numbers(s) -> list[float]:
    out = []
    for p in str(s or "").replace(",", " ").split():
        try:
            out.append(float(p))
        except ValueError:
            pass
    return out


# ---------------------------------------------------------------------------------------------- preview: a cell grid
THEME = {"bg": "#0d1117", "surface": "#161b22", "text": "#e6edf3", "muted": "#7d8590", "border": "#30363d",
         "accent": "#dc1f3a", "accent_text": "#ffffff", "select_bg": "#264f78", "select_fg": "#ffffff", "field": "#21262d",
         "ok": "#3fb950", "warn": "#d29922", "err": "#f85149", "info": "#58a6ff"}
LIGHT = {"bg": "#ffffff", "surface": "#f6f8fa", "text": "#1f2328", "muted": "#656d76", "border": "#d0d7de",
         "accent": "#c4122f", "accent_text": "#ffffff", "select_bg": "#0969da", "select_fg": "#ffffff", "field": "#eaeef2",
         "ok": "#1a7f37", "warn": "#9a6700", "err": "#cf222e", "info": "#0969da"}
SERIES = ["#58a6ff", "#ff6375", "#3fb950", "#d29922", "#bc8cff", "#39c5cf", "#ffa657", "#8b949e"]
NAMED = {"black": "#000000", "red": "#cd3131", "green": "#0dbc79", "yellow": "#e5e510", "blue": "#2472c8",
         "magenta": "#bc3fbc", "cyan": "#11a8cd", "gray": "#e5e5e5", "grey": "#e5e5e5", "darkgray": "#666666",
         "lightred": "#f14c4c", "lightgreen": "#23d18b", "lightyellow": "#f5f543", "lightblue": "#3b8eea",
         "lightmagenta": "#d670d6", "lightcyan": "#29b8db", "white": "#ffffff"}
B, I, U, R, D = 1, 2, 4, 8, 16
BORDERS = {"Plain": "┌┐└┘│─", "Rounded": "╭╮╰╯│─", "Double": "╔╗╚╝║═", "Thick": "┏┓┗┛┃━"}


def col(s, fallback):
    s = str(s or "").strip()
    if s.startswith("#") and len(s) == 7:
        return s
    return NAMED.get(s.lower(), fallback)


def cw(ch: str) -> int:
    if not ch or unicodedata.combining(ch):
        return 0
    return 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1


class Grid:
    def __init__(self, w: int, h: int, t: dict):
        self.w, self.h, self.t = w, h, t
        self.cells = [[[" ", t["text"], t["bg"], 0] for _ in range(w)] for _ in range(h)]
        self.clip = (0, 0, w, h)

    def set(self, x, y, ch, fg=None, bg=None, fl=None):
        cx, cy, cw_, ch_ = self.clip
        if not (cx <= x < cx + cw_ and cy <= y < cy + ch_ and 0 <= x < self.w and 0 <= y < self.h):
            return
        c = self.cells[y][x]
        c[0] = ch
        if fg is not None:
            c[1] = fg
        if bg is not None:
            c[2] = bg
        if fl is not None:
            c[3] = fl

    def text(self, x, y, w, s, fg=None, bg=None, fl=None) -> int:
        n = 0
        for ch in str(s):
            k = cw(ch)
            if k == 0:
                continue
            if n + k > w:
                break
            self.set(x + n, y, ch, fg, bg, fl)
            if k == 2:
                self.set(x + n + 1, y, "", fg, bg, fl)
            n += k
        return n

    def fill(self, x, y, w, h, fg=None, bg=None, fl=None, ch=" "):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.set(xx, yy, ch, fg, bg, fl)

    def box(self, x, y, w, h, title="", kind="Rounded", focused=False):
        t = self.t
        if kind == "None":
            if title:
                self.text(x, y, w, title, t["text"], None, B)
                return x, y + 1, w, max(0, h - 1)
            return x, y, w, h
        if w < 2 or h < 2:
            return x, y, 0, 0
        tl, tr, bl, br, v, hz = BORDERS.get(kind, BORDERS["Rounded"])
        bc = t["accent"] if focused else t["border"]
        for xx in range(x + 1, x + w - 1):
            self.set(xx, y, hz, bc)
            self.set(xx, y + h - 1, hz, bc)
        for yy in range(y + 1, y + h - 1):
            self.set(x, yy, v, bc)
            self.set(x + w - 1, yy, v, bc)
        self.set(x, y, tl, bc)
        self.set(x + w - 1, y, tr, bc)
        self.set(x, y + h - 1, bl, bc)
        self.set(x + w - 1, y + h - 1, br, bc)
        if title:
            self.text(x + 1, y, w - 2, f" {title} ", t["accent"] if focused else t["text"], None, B)
        return x + 1, y + 1, w - 2, h - 2

    def runs(self) -> list:
        out = []
        for row in self.cells:
            runs = []
            for ch, fg, bg, fl in row:
                if ch == "":
                    continue
                if runs and runs[-1][1] == fg and runs[-1][2] == bg and runs[-1][3] == fl:
                    runs[-1][0] += ch
                else:
                    runs.append([ch, fg, bg, fl])
            out.append(runs)
        return out

    def plain(self) -> str:
        return "\n".join("".join(c[0] for c in row) for row in self.cells)


def client_inset(node: dict) -> tuple[int, int]:
    """Cells from a container's corner to where its children's x/y count from (= Bloodcell TUI's client_of)."""
    t = node.get("type")
    if t in ("TuiPanel", "TuiScrollBox"):
        if prop(node, "border") == "None":
            return (0, 1) if prop(node, "title") else (0, 0)
        return 1, 1
    if t == "TuiTabs":
        return (0, 0) if prop(node, "style") == "Wizard" else (1, 2)
    if t == "TuiCollapsible":
        return 0, 1
    return 0, 0


GLYPHS = {"0": "####.##.##.####", "1": ".#.##..#..#.###", "2": "###..#####..###", "3": "###..####..####",
          "4": "#.##.####..#..#", "5": "####..###..####", "6": "####..####.####", "7": "###..#..#..#..#",
          "8": "####.#####.####", "9": "####.####..####", "A": ".#.#.####.##.#", "B": "##.#.###.#.###.",
          "C": ".###..#..#...##", "D": "##.#.##.##.###.", "E": "####..##.#..###", "F": "####..##.#..#..",
          "G": ".###..#.##.#.##", "H": "#.##.####.##.##", "I": "###.#..#..#.###", "J": "..#..#..##.#.#.",
          "K": "#.##.###.#.##.#", "L": "#..#..#..#..###", "M": "#.#######.##.##", "N": "##.#.##.##.##.#",
          "O": ".#.#.##.##.#.#.", "P": "##.#.###.#..#..", "Q": ".#.#.##.###..##", "R": "##.#.###.#.##.#",
          "S": ".###...#...###.", "T": "###.#..#..#..#.", "U": "#.##.##.##.####", "V": "#.##.##.##.#.#.",
          "W": "#.##.#######.##", "X": "#.##.#.#.#.##.#", "Y": "#.##.#.#..#..#.", "Z": "###..#.#.#..###",
          ":": "....#.....#....", ".": "............#..", "-": "......###......", "%": "#.#..#.#.#..#.#",
          "/": "..#..#.#.#..#..", "!": ".#..#..#.....#.", "?": "##...#.#.....#.", "+": "....#.###.#...."}


def _lit(g, x, y):
    return 0 <= y < 5 and 0 <= x < 3 and y * 3 + x < len(g) and g[y * 3 + x] == "#"


def draw_big(g: Grid, x, y, w, s, style, color):
    for ch in str(s):
        gl = GLYPHS.get(ch.upper(), "")
        if style == "Large":
            for yy in range(5):
                for xx in range(3):
                    if _lit(gl, xx, yy):
                        g.set(x + xx * 2, y + yy, "█", color)
                        g.set(x + xx * 2 + 1, y + yy, "█", color)
            x += 8
        else:
            for row in range(3):
                for xx in range(3):
                    top, bot = _lit(gl, xx, row * 2), _lit(gl, xx, row * 2 + 1)
                    sym = "█" if top and bot else "▀" if top else "▄" if bot else None
                    if sym:
                        g.set(x + xx, y + row, sym, color)
            x += 4


def _gauge(g, x, y, w, ratio, label, color, t):
    fill = ratio * w
    for k in range(w):
        if k < int(fill):
            g.set(x + k, y, "█", color, t["field"])
        elif k == int(fill) and fill - int(fill) > 0:
            g.set(x + k, y, "▏▎▍▌▋▊▉"[min(6, int((fill - int(fill)) * 8))], color, t["field"])
        else:
            g.set(x + k, y, " ", None, t["field"])
    lx = x + max(0, (w - len(label)) // 2)
    for i, ch in enumerate(label[:w]):
        inside = lx + i - x < int(fill)
        g.set(lx + i, y, ch, t["text"], color if inside else t["field"], B)


def _md(s, t):
    """Markdown lines as (text, fg, flags) runs per line (roughly what celltui.markdown makes)."""
    out = []
    fence = False
    for ln in str(s).split("\n"):
        if ln.strip().startswith("```"):
            fence = not fence
            continue
        if fence:
            out.append([("  " + ln, t["warn"], 0)])
        elif ln.startswith("# "):
            out.append([(ln[2:], t["accent"], B | U)])
        elif ln.startswith("## ") or ln.startswith("### "):
            out.append([(ln.split(" ", 1)[1], t["info"], B)])
        elif ln.strip().startswith(("- ", "* ")):
            out.append([("  • ", t["accent"], 0)] + _inline(ln.strip()[2:], t["text"], t))
        elif ln.startswith("> "):
            out.append([("▌ ", t["border"], 0)] + _inline(ln[2:], t["muted"], t, I))
        else:
            out.append(_inline(ln, t["text"], t))
    return out


def _inline(s, fg, t, base=0):
    runs, cur, bold, ital, code = [], "", False, False, False
    i = 0

    def flush():
        nonlocal cur
        if cur:
            runs.append((cur, t["warn"] if code else fg, base | (B if bold else 0) | (I if ital else 0)))
            cur = ""
    while i < len(s):
        if not code and s.startswith("**", i):
            flush()
            bold = not bold
            i += 2
            continue
        if s[i] == "`" or (not code and s[i] in "*_"):
            flush()
            if s[i] == "`":
                code = not code
            else:
                ital = not ital
            i += 1
            continue
        cur += s[i]
        i += 1
    flush()
    return runs


def draw_control(g: Grid, n: dict, x, y, w, h, t, pages=None):
    """One control at cell (x, y), w x h (the look of celltui.draw_control)."""
    ty = n.get("type", "")
    pr = lambda k: prop(n, k)          # noqa: E731
    text_c = col(pr("color"), t["text"]) if pr("color") is not None else t["text"]
    on = pr("enabled") is not False
    if not on:
        text_c = t["muted"]
    if ty == "TuiLabel":
        s = str(pr("caption") or "")
        al = pr("alignment")
        for k, ln in enumerate(s.split("\n")[:h]):
            off = 0 if al not in ("Center", "Right") else (max(0, w - len(ln)) // (2 if al == "Center" else 1))
            g.text(x + off, y + k, w - off, ln, text_c, None, B if pr("bold") else 0)
    elif ty == "TuiButton":
        fg, bg = (t["accent_text"], col(pr("color"), t["accent"])) if pr("default") else (t["text"], t["border"])
        if not on:
            fg, bg = t["muted"], t["surface"]
        g.fill(x, y, w, h, fg, bg)
        cap = f" {pr('caption')} "
        g.text(x + max(0, (w - len(cap)) // 2), y + (h - 1) // 2, w, cap, fg, bg)
    elif ty in ("TuiEdit", "TuiMaskedEdit", "TuiNumberEdit", "TuiDateEdit"):
        g.fill(x, y, w, 1, t["text"], t["field"])
        if ty == "TuiEdit":
            v = str(pr("text") or "")
            if pr("password"):
                v = "•" * len(v)
            if v:
                g.text(x + 1, y, w - 2, v, t["text"], t["field"])
            else:
                g.text(x + 1, y, w - 2, str(pr("placeholder") or ""), t["muted"], t["field"], I)
        elif ty == "TuiMaskedEdit":
            ent, out = list(str(pr("text") or "")), ""
            for ch in str(pr("mask") or ""):
                out += (ent.pop(0) if ent else "_") if ch in "9A*" else ch
            g.text(x + 1, y, w - 2, out, t["text"], t["field"])
        elif ty == "TuiNumberEdit":
            d = int(pr("decimals") or 0)
            g.text(x + 1, y, w - 4, f"{float(pr('value') or 0):.{d}f}", t["text"], t["field"])
            g.text(x + w - 3, y, 3, "▲▼ ", t["muted"], t["field"])
        else:
            g.text(x + 1, y, w - 4, str(pr("date") or time.strftime("%Y-%m-%d")), t["text"], t["field"])
            g.text(x + w - 3, y, 3, "▾▴ ", t["muted"], t["field"])
    elif ty == "TuiMemo":
        ix, iy, iw, ih = g.box(x, y, w, h, pr("title") or "", pr("border") or "Rounded")
        rows = []
        for ln in str(pr("text") or "").split("\n"):
            while pr("word_wrap") and iw > 0 and len(ln) > iw:
                rows.append(ln[:iw])
                ln = ln[iw:]
            rows.append(ln)
        for k, ln in enumerate(rows[:ih]):
            g.text(ix, iy + k, iw, ln, t["text"])
    elif ty in ("TuiCheckBox", "TuiSwitch"):
        ck = bool(pr("checked"))
        mark = ("[x] " if ck else "[ ] ") if ty == "TuiCheckBox" else ("[━━●] " if ck else "[●━━] ")
        mc = (t["ok"] if ty == "TuiSwitch" else t["accent"]) if ck else t["muted"]
        k = g.text(x, y, w, mark, mc, None, B if ck else 0)
        g.text(x + k, y, w - k, str(pr("caption") or ""), text_c)
    elif ty == "TuiRadioGroup":
        ix, iy, iw, ih = g.box(x, y, w, h, pr("title") or "", pr("border") or "Rounded")
        for k, it in enumerate(lines(pr("items"))[:ih]):
            sel = k == int(pr("item_index") or 0)
            fg = t["accent"] if sel else t["text"]
            g.text(ix, iy + k, iw, ("(•) " if sel else "( ) ") + it, fg, None, B if sel else 0)
    elif ty == "TuiComboBox":
        g.fill(x, y, w, 1, t["text"], t["field"])
        items, idx = lines(pr("items")), int(pr("item_index") if pr("item_index") is not None else -1)
        g.text(x + 1, y, w - 3, items[idx] if 0 <= idx < len(items) else str(pr("placeholder") or ""), t["text"], t["field"])
        g.text(x + w - 2, y, 2, "▾", t["text"], t["field"])
    elif ty in ("TuiListBox", "TuiFilePicker", "TuiMessageList", "TuiTree"):
        title = pr("title") or ""
        if ty == "TuiFilePicker":
            title = f"{title}  {pr('directory')}" if title else str(pr("directory"))
        ix, iy, iw, ih = g.box(x, y, w, h, title, pr("border") or "Rounded")
        idx = int(pr("item_index") or 0) if ty != "TuiFilePicker" else 0
        if ty == "TuiFilePicker":
            rows = ["../", "docs/", "src/", "README.md", "package.blood"]
        elif ty == "TuiTree":
            rows = []
            for it in lines(pr("items")):
                depth = (len(it) - len(it.lstrip(" "))) // 2
                rows.append(("  " * depth) + "  " + it.strip().replace("folder:", ""))
            all_items = lines(pr("items"))
            for k, it in enumerate(all_items):
                nxt = all_items[k + 1] if k + 1 < len(all_items) else ""
                if nxt and len(nxt) - len(nxt.lstrip(" ")) > len(it) - len(it.lstrip(" ")):
                    d = (len(it) - len(it.lstrip(" "))) // 2
                    rows[k] = ("  " * d) + "▾ " + it.strip()
        elif ty == "TuiMessageList":
            rows = []
            fw = min(18, iw // 4)
            for it in lines(pr("items")):
                p = (it.split("|") + ["", "", "", ""])[:4]
                dot = "● " if "u" in p[3] else ("★ " if "s" in p[3] else "  ")
                sw = max(0, iw - fw - 13)
                rows.append(dot + p[0][:fw].ljust(fw + 1) + p[1][:sw].ljust(sw + 1) + p[2])
        else:
            rows = lines(pr("items"))
        for k, it in enumerate(rows[:ih]):
            sel = k == idx
            prefix = "› " if sel and ty in ("TuiListBox", "TuiFilePicker") else ("  " if ty in ("TuiListBox", "TuiFilePicker") else "")
            fg = t["select_fg"] if sel else (t["info"] if it.endswith("/") or "▾" in it else t["text"])
            if sel:
                g.fill(ix, iy + k, iw, 1, t["select_fg"], t["select_bg"])
            g.text(ix, iy + k, iw, prefix + it, fg, t["select_bg"] if sel else None,
                   B if (ty == "TuiMessageList" and it.startswith("●")) else 0)
    elif ty in ("TuiTable", "TuiDataGrid"):
        ix, iy, iw, ih = g.box(x, y, w, h, pr("title") or "", pr("border") or "Rounded")
        specs = []
        for c in str(pr("columns") or "").split("|"):
            nm, _, cw_ = c.partition(":")
            specs.append((nm.strip(), int(cw_) if cw_.strip().isdigit() else 12))
        cx = ix + 2
        sort_col = int(pr("sort_column") if pr("sort_column") is not None else -1)
        for k, (nm, wd) in enumerate(specs):
            mark = (" ▼" if pr("sort_descending") else " ▲") if ty == "TuiDataGrid" and k == sort_col else ""
            g.text(cx, iy, min(wd, ix + iw - cx), nm + mark, t["accent"], None, B)
            cx += wd + 1
        signed = str(pr("signed_columns") or "") if ty == "TuiDataGrid" else ""
        for r_, row in enumerate(lines(pr("rows"))[:max(0, ih - 1)]):
            sel = r_ == int(pr("row_index") or 0)
            yy = iy + 1 + r_
            if sel:
                g.fill(ix, yy, iw, 1, t["select_fg"], t["select_bg"])
                g.text(ix, yy, 2, "› ", t["select_fg"], t["select_bg"])
            cx = ix + 2
            for k, cell in enumerate(row.split("|")):
                if k >= len(specs):
                    break
                v = cell.strip()
                fg = t["select_fg"] if sel else t["text"]
                if signed and specs[k][0] and specs[k][0] in signed and not sel:
                    fg = t["ok"] if v.startswith("+") else t["err"] if v.startswith("-") else fg
                g.text(cx, yy, min(specs[k][1], ix + iw - cx), v, fg, t["select_bg"] if sel else None)
                cx += specs[k][1] + 1
    elif ty == "TuiTabs":
        wizard = pr("style") == "Wizard"
        if not wizard:
            cx = x
            for k, cap in enumerate(pages or []):
                if k:
                    cx += g.text(cx, y, x + w - cx, "│", t["muted"])
                cx += g.text(cx, y, x + w - cx, " ", t["muted"])
                sel = k == int(pr("active_page") or 0)
                cx += g.text(cx, y, x + w - cx, cap, t["accent"] if sel else t["muted"], None, (B | U) if sel else 0)
                cx += g.text(cx, y, x + w - cx, " ", t["muted"])
            g.box(x, y + 1, w, h - 1, "", "Rounded")
    elif ty in ("TuiPanel", "TuiScrollBox"):
        g.box(x, y, w, h, pr("title") or "", pr("border") or "Rounded")
    elif ty == "TuiSplitPane":
        r = int(pr("ratio") or 50)
        if pr("orientation") == "Horizontal":
            yy = y + h * r // 100
            for xx in range(x, x + w):
                g.set(xx, yy, "─", t["border"])
        else:
            xx = x + w * r // 100
            for yy in range(y, y + h):
                g.set(xx, yy, "│", t["border"])
    elif ty == "TuiCollapsible":
        k = g.text(x, y, w, ("▾ " if pr("open") else "▸ ") + str(pr("title") or ""), t["text"], None, B)
        for xx in range(x + k + 1, x + w):
            g.set(xx, y, "─", t["border"])
    elif ty == "TuiMenuBar":
        g.fill(x, y, w, 1, t["text"], t["surface"])
        cx = x + 1
        for part in str(pr("menus") or "").split(";"):
            if part.strip():
                cx += g.text(cx, y, x + w - cx, f" {part.split(':')[0].strip().replace('&', '')} ", t["text"], t["surface"])
        rt = str(pr("right_text") or "")
        if rt:
            g.text(x + w - len(rt) - 1, y, len(rt), rt, t["muted"], t["surface"])
    elif ty == "TuiStatusBar":
        g.fill(x, y, w, 1, t["text"], t["surface"])
        cx = x
        for k, part in enumerate(str(pr("panels") or "").split("|")):
            if k:
                cx += g.text(cx, y, x + w - cx, " │", t["border"], t["surface"])
            cx += g.text(cx, y, x + w - cx, " " + part.strip(), t["text"], t["surface"])
    elif ty == "TuiKeyHelp":
        cx = x
        for part in str(pr("keys") or "").split(","):
            kv = part.strip().split("=")
            if len(kv) < 2:
                continue
            cx += g.text(cx, y, x + w - cx, f" {kv[0]} ", t["accent_text"], t["accent"], B)
            cx += g.text(cx, y, x + w - cx, f" {kv[1]}  ", t["muted"])
    elif ty == "TuiGauge":
        ix, iy, iw, ih = (x, y, w, h) if not pr("title") else g.box(x, y, w, h, pr("title"), "Rounded")
        mx = max(1, int(pr("max") or 100))
        ratio = max(0.0, min(1.0, int(pr("position") or 0) / mx))
        label = (f"{pr('label')} " if pr("label") else "") + f"{round(ratio * 100)}%"
        for yy in range(iy, iy + max(1, ih)):
            _gauge(g, ix, yy, iw, ratio, label if yy == iy + (max(1, ih) - 1) // 2 else "", col(pr("color"), t["accent"]), t)
    elif ty == "TuiLineGauge":
        mx = max(1, int(pr("max") or 100))
        ratio = max(0.0, min(1.0, int(pr("position") or 0) / mx))
        label = (f"{pr('title')} " if pr("title") else "") + f"{round(ratio * 100)}%"
        k = g.text(x, y, w, label, t["text"]) + 1
        end = x + k + int((w - k) * ratio)
        for xx in range(x + k, x + w):
            g.set(xx, y, "━" if xx < end else "─", col(pr("color"), t["accent"]) if xx < end else t["border"])
    elif ty == "TuiSparkline":
        ix, iy, iw, ih = (x, y, w, h) if not pr("title") else g.box(x, y, w, h, pr("title"), "Rounded")
        vals = numbers(pr("values"))[-iw:]
        peak = max(vals) if vals else 1
        for k, v in enumerate(vals):
            eighths = int(round(max(0, v) / (peak or 1) * ih * 8))
            for row in range(ih):
                lvl = max(0, min(8, eighths - row * 8))
                g.set(ix + k, iy + ih - 1 - row, " ▁▂▃▄▅▆▇█"[lvl], col(pr("color"), t["ok"]))
    elif ty == "TuiBarChart":
        ix, iy, iw, ih = (x, y, w, h) if not pr("title") else g.box(x, y, w, h, pr("title"), "Rounded")
        items = []
        for it in lines(pr("values")):
            lab, _, v = it.partition(":")
            try:
                items.append((lab.strip(), float(v)))
            except ValueError:
                items.append((lab.strip(), 0.0))
        peak = float(pr("max") or 0) or max([v for _, v in items] or [1])
        bw, gap = max(1, int(pr("bar_width") or 1)), int(pr("bar_gap") or 0)
        if pr("horizontal"):
            lw = max([len(lab) for lab, _ in items] or [0]) + 1
            for k, (lab, v) in enumerate(items[:ih]):
                g.text(ix, iy + k, lw, lab, t["muted"])
                n_ = int((iw - lw) * v / (peak or 1))
                c = col(pr("color"), SERIES[k % 8])
                for xx in range(n_):
                    g.set(ix + lw + xx, iy + k, "█", c)
                g.text(ix + lw, iy + k, iw - lw, f"{v:g}", t["bg"], c, B)
        else:
            hh = ih - 1
            for k, (lab, v) in enumerate(items):
                bx = ix + k * (bw + gap)
                if bx + bw > ix + iw:
                    break
                c = col(pr("color"), SERIES[k % 8])
                ticks = int(round(v / (peak or 1) * hh * 8))
                for row in range(hh):
                    lvl = max(0, min(8, ticks - row * 8))
                    for xx in range(bw):
                        g.set(bx + xx, iy + hh - 1 - row, " ▁▂▃▄▅▆▇█"[lvl], c)
                val = f"{v:g}"
                if len(val) <= bw:
                    g.text(bx + (bw - len(val)) // 2, iy + hh - 1, bw, val, t["bg"], c, B)
                g.text(bx + max(0, (bw - len(lab)) // 2), iy + hh, bw, lab, t["muted"])
    elif ty in ("TuiChart", "TuiPieChart", "TuiCanvas"):
        _draw_dots(g, n, x, y, w, h, t)
    elif ty == "TuiCalendar":
        ix, iy, iw, ih = g.box(x, y, w, h, pr("title") or "", "Rounded")
        _calendar(g, ix, iy, iw, ih, str(pr("date") or ""), bool(pr("show_surrounding")), t)
    elif ty == "TuiSpinner":
        k = g.text(x, y, w, ("⠋ " if pr("spinning") else "✓ "), col(pr("color"), t["accent"]), None, B)
        g.text(x + k, y, w - k, str(pr("caption") or ""), text_c)
    elif ty == "TuiSlider":
        val = int(pr("position") or 0)
        lo, hi = int(pr("min") or 0), int(pr("max") or 100)
        lab = f" {val}" if pr("show_value") else ""
        track = max(1, w - len(lab))
        pos = round((val - lo) / max(1, hi - lo) * (track - 1)) if hi > lo else 0
        c = col(pr("color"), t["info"])
        for k in range(track):
            g.set(x + k, y, "●" if k == pos else ("━" if k < pos else "─"), c if k <= pos else t["border"])
        g.text(x + track, y, len(lab), lab, t["text"])
    elif ty == "TuiScrollbar":
        if pr("orientation") == "Horizontal":
            g.set(x, y, "◄", t["text"])
            g.set(x + w - 1, y, "►", t["text"])
            for xx in range(x + 1, x + w - 1):
                g.set(xx, y, "═", t["border"])
            g.set(x + 1 + int((w - 3) * int(pr("position") or 0) / max(1, int(pr("content_length") or 1))), y, "█", t["text"])
        else:
            g.set(x, y, "▲", t["text"])
            g.set(x, y + h - 1, "▼", t["text"])
            for yy in range(y + 1, y + h - 1):
                g.set(x, yy, "║", t["border"])
            g.set(x, y + 1 + int((h - 3) * int(pr("position") or 0) / max(1, int(pr("content_length") or 1))), "█", t["text"])
    elif ty in ("TuiLog", "TuiTerminal"):
        title = pr("title") or ("Terminal" if ty == "TuiTerminal" else "")
        ix, iy, iw, ih = g.box(x, y, w, h, title, "Rounded")
        rows = lines(pr("lines"))
        if ty == "TuiTerminal" and pr("command"):
            rows = [f"$ {pr('command')}"] + rows
        for k, ln in enumerate(rows[-ih:] if ih else []):
            fg = t["text"]
            if ty == "TuiTerminal":
                fg = t["ok"] if ln.startswith("$ ") else t["text"]
            elif "ERROR" in ln or "FAIL" in ln:
                fg = t["err"]
            elif "WARN" in ln:
                fg = t["warn"]
            elif "INFO" in ln:
                fg = t["info"]
            elif "DEBUG" in ln:
                fg = t["muted"]
            g.text(ix, iy + k, iw, ln, fg)
    elif ty == "TuiMarkdown":
        ix, iy, iw, ih = g.box(x, y, w, h, pr("title") or "", "Rounded")
        row = 0
        for runs in _md(pr("text") or "", t):
            cx = ix
            for s, fg, fl in runs:
                for ch in s:
                    if cx >= ix + iw:
                        row += 1
                        cx = ix
                    if row >= ih:
                        break
                    g.set(cx, iy + row, ch, fg, None, fl)
                    cx += 1
            row += 1
            if row >= ih:
                break
    elif ty == "TuiBigText":
        draw_big(g, x, y, w, pr("caption") or "", pr("size"), col(pr("color"), t["accent"]))
    elif ty == "TuiQrCode":
        _qr(g, x, y, w, h, str(pr("text") or ""))
    elif ty == "TuiImage":
        px = n.get("$pixels")
        if px:
            pw, ph, data = px
            for yy in range(min(h, ph // 2)):
                for xx in range(min(w, pw)):
                    top = data[(yy * 2) * pw + xx]
                    bot = data[(yy * 2 + 1) * pw + xx]
                    g.set(x + xx, y + yy, "▀", top, bot)
        else:
            ix, iy, iw, ih = g.box(x, y, w, h, "Image", "Rounded")
            s = f"🖼 {pr('path') or '(no picture)'}"
            g.text(ix + max(0, (iw - len(s)) // 2), iy + ih // 2, iw, s, t["muted"])
    elif ty == "TuiLink":
        g.text(x, y, w, str(pr("caption") or ""), t["info"], None, U)
    elif ty == "TuiStatusDot":
        c = {"Warn": t["warn"], "Error": t["err"], "Off": t["muted"], "Busy": t["info"]}.get(pr("state"), t["ok"])
        k = g.text(x, y, w, "● ", c)
        g.text(x + k, y, w - k, str(pr("caption") or ""), text_c)
    elif ty == "TuiAlarmBanner":
        bg = {"Info": t["info"], "Warning": t["warn"]}.get(pr("severity"), t["err"])
        if pr("acknowledged"):
            g.fill(x, y, w, h, t["muted"], t["surface"])
            g.text(x, y + (h - 1) // 2, w, f" ✓ {pr('text')}  (acknowledged)", t["muted"], t["surface"])
        else:
            g.fill(x, y, w, h, "#ffffff", bg, B)
            g.text(x, y + (h - 1) // 2, w, f" ⚠ {pr('text')}", "#ffffff", bg, B)


def _calendar(g, x, y, w, h, date, surrounding, t):
    import calendar
    import datetime
    try:
        d = datetime.date.fromisoformat(date)
    except ValueError:
        d = datetime.date.today()
    title = f"{calendar.month_name[d.month]} {d.year}"
    g.text(x + max(0, (w - len(title)) // 2), y, w, title, t["accent"], None, B)
    g.text(x, y + 1, w, " Su Mo Tu We Th Fr Sa", t["muted"])
    first = d.replace(day=1)
    start = first - datetime.timedelta(days=(first.weekday() + 1) % 7)
    for wk in range(6):
        for dd in range(7):
            day = start + datetime.timedelta(days=wk * 7 + dd)
            if y + 2 + wk >= y + h:
                return
            if day.month != d.month and not surrounding:
                continue
            fg = t["text"] if day.month == d.month else t["border"]
            sel = day == d
            g.text(x + 1 + dd * 3, y + 2 + wk, 2, f"{day.day:2d}", t["select_fg"] if sel else fg, t["select_bg"] if sel else None)


BRAILLE_BASE = 0x2800
_DOT = [[0x01, 0x08], [0x02, 0x10], [0x04, 0x20], [0x40, 0x80]]


def _draw_dots(g, n, x, y, w, h, t):
    """Charts, pies and canvases as Braille dots (2 x 4 a cell), like batatui's Canvas with Marker.Braille."""
    import math
    ty = n.get("type")
    title = prop(n, "title") or ""
    ix, iy, iw, ih = g.box(x, y, w, h, title, "Rounded")
    if iw <= 0 or ih <= 0:
        return
    dots = {}

    def dot(px, py, c):
        cx, cy = int(px) // 2, int(py) // 4
        if 0 <= cx < iw and 0 <= cy < ih and px >= 0 and py >= 0:
            m, _ = dots.get((cx, cy), (0, c))
            dots[(cx, cy)] = (m | _DOT[int(py) % 4][int(px) % 2], c)

    def line(x1, y1, x2, y2, c):
        steps = int(max(abs(x2 - x1), abs(y2 - y1))) + 1
        for k in range(steps + 1):
            f = k / steps
            dot(x1 + (x2 - x1) * f, y1 + (y2 - y1) * f, c)
    W, H = iw * 2, ih * 4
    legend = []
    if ty == "TuiChart":
        series = []
        for ln in lines(prop(n, "series")):
            nm, _, rest = ln.partition(":") if ":" in ln else ("", "", ln)
            series.append((nm.strip(), numbers(rest)))
        allv = [v for _, vs in series for v in vs] or [0, 1]
        lo, hi = min(0, min(allv)), max(allv)
        hi = hi if hi > lo else lo + 1
        longest = max([len(vs) for _, vs in series] or [2])
        gy = ih - 1
        lab_w = max(len(f"{hi:.0f}"), len(f"{lo:.0f}"))
        g.text(ix, iy, lab_w, f"{hi:.0f}", t["muted"])
        g.text(ix, iy + gy - 1, lab_w, f"{lo:.0f}", t["muted"])
        ax = ix + lab_w
        for yy in range(iy, iy + gy):
            g.set(ax, yy, "│", t["border"])
        for xx in range(ax, ix + iw):
            g.set(xx, iy + gy, "─", t["border"])
        g.set(ax, iy + gy, "└", t["border"])
        pw = (iw - lab_w - 1) * 2
        ph = gy * 4
        kind = prop(n, "graph_type")
        for k, (nm, vs) in enumerate(series):
            c = SERIES[k % 8]
            pts = [((j / max(1, longest - 1)) * (pw - 1), (ph - 1) - (v - lo) / (hi - lo) * (ph - 1)) for j, v in enumerate(vs)]
            for j, (px, py) in enumerate(pts):
                if kind == "Bar":
                    line(px, py, px, ph - 1, c)
                elif kind != "Scatter" and j:
                    line(pts[j - 1][0], pts[j - 1][1], px, py, c)
                else:
                    dot(px, py, c)
            legend.append((nm, c))
        for (cx, cy), (m, c) in dots.items():
            g.set(ax + 1 + cx, iy + cy, chr(BRAILLE_BASE + m), c)
        for k, (nm, c) in enumerate(legend):
            if nm:
                g.text(ix + iw - len(nm) - 2, iy + k, len(nm) + 2, "■ " + nm, c)
        return
    if ty == "TuiPieChart":
        items = []
        for it in lines(prop(n, "values")):
            lab, _, v = it.partition(":")
            try:
                items.append((lab.strip(), max(0.0, float(v))))
            except ValueError:
                pass
        total = sum(v for _, v in items) or 1
        lw = min(iw // 2, 22) if prop(n, "legend") is not False else 0
        pw = (iw - lw) * 2
        cx_, cy_ = pw / 2, H / 2
        rad = min(cx_, cy_) - 0.5
        for py in range(H):
            for px in range(pw):
                dx, dy = px + 0.5 - cx_, cy_ - py - 0.5
                d = math.hypot(dx, dy)
                if d > rad or (prop(n, "donut") and d < rad * 0.5):
                    continue
                a = math.atan2(dx, dy) % (2 * math.pi)
                at, acc, sl = a / (2 * math.pi) * total, 0.0, 0
                for k, (_, v) in enumerate(items):
                    acc += v
                    if at <= acc:
                        sl = k
                        break
                dot(px, py, SERIES[sl % 8])
        for (cx, cy), (m, c) in dots.items():
            g.set(ix + cx, iy + cy, chr(BRAILLE_BASE + m), c)
        if lw:
            for k, (lab, v) in enumerate(items[:ih]):
                g.text(ix + iw - lw, iy + k, 2, "■ ", SERIES[k % 8])
                g.text(ix + iw - lw + 2, iy + k, lw - 2, f"{lab} {round(v / total * 100)}%", t["text"])
        return
    labels = []
    for ln in lines(prop(n, "shapes")):
        p = ln.split()
        if not p:
            continue

        def num(k):
            try:
                return float(p[k])
            except (IndexError, ValueError):
                return 0.0
        to_x = lambda v: v / 100 * (W - 1)          # noqa: E731
        to_y = lambda v: (H - 1) - v / 100 * (H - 1)  # noqa: E731
        c = col(p[-1] if p else "", t["text"])
        if p[0] == "rect":
            x0, y0, x1, y1 = to_x(num(1)), to_y(num(2)), to_x(num(1) + num(3)), to_y(num(2) + num(4))
            line(x0, y0, x1, y0, c), line(x1, y0, x1, y1, c), line(x1, y1, x0, y1, c), line(x0, y1, x0, y0, c)
        elif p[0] == "line":
            line(to_x(num(1)), to_y(num(2)), to_x(num(3)), to_y(num(4)), c)
        elif p[0] == "circle":
            for k in range(360):
                a = math.radians(k)
                dot(to_x(num(1) + num(3) * math.cos(a)), to_y(num(2) + num(3) * math.sin(a)), c)
        elif p[0] == "point":
            dot(to_x(num(1)), to_y(num(2)), c)
        elif p[0] == "label":
            labels.append((int(num(1) / 100 * (iw - 1)), int((100 - num(2)) / 100 * (ih - 1)), " ".join(p[3:])))
    for (cx, cy), (m, c) in dots.items():
        g.set(ix + cx, iy + cy, chr(BRAILLE_BASE + m), c)
    for lx, ly, s in labels:
        g.text(ix + lx, iy + ly, iw - lx, s, t["text"])


# --- a QR encoder matching celltui's (byte mode, level L, versions 1-5, mask 0) -----------------------------------
def qr_matrix(s: str) -> list[list[bool]]:
    data_cw, ecc_cw = [0, 19, 34, 55, 80, 108], [0, 7, 10, 15, 20, 26]
    b = s.encode()
    ver = next((v for v in range(1, 6) if len(b) + 2 <= data_cw[v]), 0)
    if not ver:
        return []
    bits = [int(c) for c in f"{4:04b}{len(b):08b}" + "".join(f"{x:08b}" for x in b)]
    cap = data_cw[ver] * 8
    bits += [0] * min(4, cap - len(bits))
    bits += [0] * (-len(bits) % 8)
    pad = 0xEC
    while len(bits) < cap:
        bits += [int(c) for c in f"{pad:08b}"]
        pad = 0x11 if pad == 0xEC else 0xEC
    data = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]

    def mul(a, c):
        r = 0
        while c:
            if c & 1:
                r ^= a
            a <<= 1
            if a & 256:
                a ^= 0x11D
            c >>= 1
        return r
    gpoly, root = [1], 1
    for _ in range(ecc_cw[ver]):
        ng = [0] * (len(gpoly) + 1)
        for j, gv in enumerate(gpoly):
            ng[j] ^= gv
            ng[j + 1] ^= mul(gv, root)
        gpoly, root = ng, mul(root, 2)
    rem = [0] * ecc_cw[ver]
    for d in data:
        f = d ^ rem[0]
        rem = rem[1:] + [0]
        for j in range(len(rem)):
            rem[j] ^= mul(gpoly[j + 1], f)
    allc = data + rem
    n = 17 + 4 * ver
    m = [[False] * n for _ in range(n)]
    fn = [[False] * n for _ in range(n)]

    def setf(x, y, v):
        m[y][x] = v
        fn[y][x] = True
    for k in range(n):
        setf(6, k, k % 2 == 0)
        setf(k, 6, k % 2 == 0)
    for cx, cy in ((3, 3), (n - 4, 3), (3, n - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                if 0 <= cx + dx < n and 0 <= cy + dy < n:
                    setf(cx + dx, cy + dy, max(abs(dx), abs(dy)) not in (2, 4))
    if ver >= 2:
        a = 4 * ver + 10
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                setf(a + dx, a + dy, max(abs(dx), abs(dy)) != 1)
    fd = 8
    r = fd
    for _ in range(10):
        r = (r << 1) ^ ((r >> 9) * 0x537)
    fb = ((fd << 10) | r) ^ 0x5412
    bit = lambda k: (fb >> k) & 1 != 0    # noqa: E731
    for k in range(6):
        setf(8, k, bit(k))
    setf(8, 7, bit(6))
    setf(8, 8, bit(7))
    setf(7, 8, bit(8))
    for k in range(9, 15):
        setf(14 - k, 8, bit(k))
    for k in range(8):
        setf(n - 1 - k, 8, bit(k))
    for k in range(8, 15):
        setf(8, n - 15 + k, bit(k))
    setf(8, n - 8, True)
    i, total = 0, len(allc) * 8
    right = n - 1
    while right >= 1:
        if right == 6:
            right = 5
        for vert in range(n):
            for j in range(2):
                x = right - j
                y = n - 1 - vert if ((right + 1) & 2) == 0 else vert
                if not fn[y][x] and i < total:
                    m[y][x] = (allc[i >> 3] >> (7 - (i & 7))) & 1 == 1
                    i += 1
        right -= 2
    for y in range(n):
        for x in range(n):
            if not fn[y][x] and (x + y) % 2 == 0:
                m[y][x] = not m[y][x]
    return m


def _qr(g, x, y, w, h, s):
    m = qr_matrix(s)
    if not m:
        g.text(x, y, w, "QR: text too long", "#ff0000")
        return
    n, q = len(m), 2
    tot = n + 2 * q

    def dark(cx, cy):
        return q <= cx < n + q and q <= cy < n + q and m[cy - q][cx - q]
    for row in range(min(h, (tot + 1) // 2)):
        for cx in range(min(w, tot)):
            g.set(x + cx, y + row, "▀", "#000000" if dark(cx, row * 2) else "#ffffff",
                  "#000000" if dark(cx, row * 2 + 1) else "#ffffff")


# ---------------------------------------------------------------------------------------------- the whole form
def walk(nodes, parent=None):
    for n in nodes or []:
        yield n, parent
        yield from walk(n.get("children"), n)


def grid_of(form: dict, theme: str = "dark") -> tuple[Grid, list[dict]]:
    """The form as a cell grid + the designer's placed rectangles (pixels, with client insets for containers)."""
    fw, fh = (int(v) for v in form.get("size", [800, 480]))
    t = LIGHT if theme == "light" else THEME
    g = Grid(max(1, fw // CW), max(1, fh // CH), t)
    placed = []
    rects: dict[str, tuple[int, int, int, int]] = {}
    shown: dict[str, bool] = {}
    for n, par in walk(form.get("children")):
        name = n.get("name", "")
        x, y, w, h = cells(n)
        vis = prop(n, "visible") is not False
        if par is not None:
            px, py, pw, ph = rects[par["name"]]
            ox, oy = client_inset(par)
            vis = vis and shown[par["name"]]
            if par.get("type") == "TuiCollapsible":
                vis = vis and bool(prop(par, "open"))
            if n.get("type") == "TuiTabSheet":
                sheets = [c for c in par.get("children", []) if c.get("type") == "TuiTabSheet"]
                k = sheets.index(n) if n in sheets else 0
                x, y = px + ox, py + oy
                if prop(par, "style") == "Wizard":
                    w, h = pw, ph
                else:
                    w, h = max(1, pw - 2), max(1, ph - 3)
                vis = vis and k == int(prop(par, "active_page") or 0)
            elif par.get("type") == "TuiSplitPane":
                kids = [c for c in par.get("children", [])]
                k = kids.index(n)
                cut = (ph if prop(par, "orientation") == "Horizontal" else pw) * int(prop(par, "ratio") or 50) // 100
                if prop(par, "orientation") == "Horizontal":
                    x, y, w, h = (px, py, pw, cut) if k == 0 else (px, py + cut + 1, pw, max(1, ph - cut - 1)) if k == 1 else (px + x, py + y, w, h)
                else:
                    x, y, w, h = (px, py, cut, ph) if k == 0 else (px + cut + 1, py, max(1, pw - cut - 1), ph) if k == 1 else (px + x, py + y, w, h)
            else:
                x, y = px + ox + x, py + oy + y
        rects[name] = (x, y, w, h)
        shown[name] = vis
        meta = BY_TYPE.get(n.get("type", ""), {})
        ins = client_inset(n)
        entry = {"name": name, "rect": [x * CW, y * CH, w * CW, h * CH], "visible": vis,
                 "container": bool(meta.get("container")), "fills": n.get("type") == "TuiTabSheet",
                 "inset": [ins[0] * CW, ins[1] * CH, ins[0] * CW, ins[0] * CH]}
        placed.append(entry)
        if not vis:
            continue
        pages = [str(prop(c, "caption") or "") for c in n.get("children", []) if c.get("type") == "TuiTabSheet"]
        g.clip = (x, y, w, h)
        try:
            draw_control(g, n, x, y, w, h, t, pages)
        except Exception:  # noqa: BLE001 - a bad property never breaks the designer
            g.text(x, y, w, f"<{n.get('type')}>", t["err"])
        g.clip = (0, 0, g.w, g.h)
    return g, placed


def render(form: dict, out: str | None, density: float = 1.0, project=None) -> dict:
    """The designer's preview of a TUI form: an RGBA image of the form size (10 x 20 px a cell) in `out`."""
    from qtpy.QtGui import QColor, QFont, QImage, QPainter
    from .tui_cells import CellPainter, mono_font
    t0 = time.perf_counter()
    _attach_pixels(form, project)
    g, placed = grid_of(form, (form.get("props") or {}).get("theme") or "dark")
    fw, fh = (int(v) for v in form.get("size", [800, 480]))
    w, h = max(1, int(fw * density)), max(1, int(fh * density))
    f = QFont(mono_font())
    f.setPixelSize(15)
    cp = CellPainter(f, g.t["text"], g.t["bg"])
    cp.cw, cp.ch = float(CW), float(CH)
    img = QImage(w, h, QImage.Format_RGBA8888)
    img.fill(QColor(g.t["bg"]))
    p = QPainter(img)
    p.setRenderHint(QPainter.TextAntialiasing, True)
    p.scale(density, density)
    cp.paint(p, g.runs())
    p.end()
    if out:
        bits = img.constBits()
        data = bytes(bits.asarray(w * h * 4)) if hasattr(bits, "asarray") else bytes(bits)[: w * h * 4]
        with open(out, "wb") as fh_:
            fh_.write(data)
    return {"ok": True, "w": w, "h": h, "placed": placed, "warnings": [],
            "ms": {"total": (time.perf_counter() - t0) * 1000.0}}


def tab_click(form: dict, name: str, x: int, y: int) -> dict:
    """The designer's click at (x, y) pixels inside control `name`: a TuiTabs' tab switches its active page."""
    for n, _ in walk(form.get("children")):
        if n.get("name") != name or n.get("type") != "TuiTabs" or prop(n, "style") == "Wizard" or y >= CH:
            continue
        cx = 0
        sheets = [c for c in n.get("children", []) if c.get("type") == "TuiTabSheet"]
        for k, c in enumerate(sheets):
            wd = (len(str(prop(c, "caption") or "")) + 3) * CW
            if x < cx + wd:
                return {"ok": True, "change": {"prop": "active_page", "value": k}}
            cx += wd
    return {"ok": True}


# ---------------------------------------------------------------------------------------------- pictures
def image_pixels(path, w: int, h: int) -> tuple[int, int, list[str]] | None:
    """A picture scaled to w x 2h pixels (half blocks: two pixels a cell, top and bottom) as '#rrggbb' strings."""
    from qtpy.QtCore import Qt
    from qtpy.QtGui import QImage
    img = QImage(str(path))
    if img.isNull():
        return None
    img = img.scaled(w, h * 2, Qt.IgnoreAspectRatio, Qt.SmoothTransformation).convertToFormat(QImage.Format_RGB32)
    out = []
    for yy in range(h * 2):
        for xx in range(w):
            c = img.pixelColor(xx, yy)
            out.append(f"#{c.red():02x}{c.green():02x}{c.blue():02x}")
    return w, h * 2, out


def _attach_pixels(form: dict, project) -> None:
    from pathlib import Path
    for n, _ in walk(form.get("children")):
        if n.get("type") != "TuiImage" or not prop(n, "path"):
            continue
        p = Path(str(prop(n, "path")))
        if not p.is_absolute() and project:
            p = Path(project) / p
        _x, _y, w, h = cells(n)
        try:
            px = image_pixels(p, w, h)
        except Exception:  # noqa: BLE001
            px = None
        if px:
            n["$pixels"] = px
