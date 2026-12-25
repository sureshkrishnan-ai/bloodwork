"""Bloodcell's further components for the form designer: palette entries, the fields and code bloodgen writes for
them, and their designer previews. The components themselves are Bloodcell/src/forms/more.blood (the same on Linux
and Android); this module only describes them to the IDE.

Each control: palette metadata (CONTROLS_MORE), runtime fields (fields_more), its screen line (view_more), what its
presses and edits do (press_more, edit_more) and how the designer draws it (preview_more)."""
from __future__ import annotations

import re
from pathlib import Path


def _p(name, type_, default, doc="", choices=None, category="Appearance"):
    d = {"name": name, "type": type_, "default": default, "doc": doc, "category": category}
    if choices:
        d["choices"] = choices
    return d


def _ev(name, doc, default=True):
    return {"name": name, "doc": doc, "signature": "fn {handler}(mut frmMain: MainForm)", "default": default}


_CLICK = _ev("on_click", "The user clicked it.")
_CHANGE = _ev("on_change", "The user changed the value (frmMain.<name> already holds it).")
_TOGGLE = _ev("on_toggle", "The user flipped it (frmMain.<name> already holds the new state).")
_CHOOSE = _ev("on_choose", "The user picked one (its index is in frmMain.<name>).")
_TEXT = lambda v, d: _p("value", "string", v, d, category="Content")   # noqa: E731

CONTROLS_MORE = [
    # ---- Basic
    {"type": "Image", "plain": "Image", "name_prefix": "img", "default_size": [120, 90],
     "doc": "A picture (png, jpeg, webp, gif, bmp): a file path, or asset:/name.png from the project's assets folder. "
            "Its source is `frmMain.<name>` (str).",
     "properties": [_p("src", "string", "asset:/picture.png", "File path or asset:/name", category="Content"),
                    _p("fit", "enum", "cover", "cover fills the box, contain shows all of it", ["cover", "contain", "stretch"]),
                    _p("radius", "float", 8.0, "Corner radius (Android)")],
     "events": [], "default_event": None},
    {"type": "Link", "plain": "Link", "name_prefix": "lnk", "default_size": [120, 24],
     "doc": "Text that acts like a button. Its text is `frmMain.<name>`.",
     "properties": [_p("caption", "string", "Learn more", "The text", category="Content"),
                    _p("text_color", "color", "#0066cc", "Text colour"), _p("font_size", "float", 13.0, "Text size")],
     "events": [_CLICK], "default_event": "on_click"},
    {"type": "Avatar", "plain": "Avatar", "name_prefix": "av", "default_size": [40, 40],
     "doc": "Someone's initials in a circle. The name is `frmMain.<name>`.",
     "properties": [_p("caption", "string", "Ada Lovelace", "The name (its initials show)", category="Content"),
                    _p("color", "color", "#0066cc", "Fill colour"), _p("text_color", "color", "#ffffff", "Initials colour")],
     "events": [], "default_event": None},
    {"type": "Chip", "plain": "Chip", "name_prefix": "chp", "default_size": [90, 30],
     "doc": "A pill that is on or off (a filter). Its state is `frmMain.<name>` (bool).",
     "properties": [_p("caption", "string", "Vegan", "The text", category="Content"),
                    _p("checked", "bool", False, "On when the app starts", category="Content"),
                    _p("accent", "color", "#0066cc", "Fill when on")],
     "events": [_TOGGLE], "default_event": "on_toggle"},
    # ---- Inputs
    {"type": "TextArea", "plain": "Memo", "name_prefix": "mem", "default_size": [240, 100],
     "doc": "Several lines of text (Delphi's TMemo). Its text is `frmMain.<name>` (lines joined with \\n).",
     "properties": [_TEXT("", "The text it starts with"),
                    _p("placeholder", "string", "", "Grey hint when empty", category="Content"),
                    _p("color", "color", "", "Fill (empty: the theme's)"), _p("font_size", "float", 13.0, "Text size")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Password", "plain": "PasswordBox", "name_prefix": "pwd", "default_size": [220, 36],
     "doc": "A field that shows dots. Its text is `frmMain.<name>`.",
     "properties": [_TEXT("", "The text it starts with"),
                    _p("placeholder", "string", "Password", "Grey hint when empty", category="Content"),
                    _p("color", "color", "", "Fill (empty: the theme's)"), _p("font_size", "float", 13.0, "Text size")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "SearchBox", "plain": "SearchBox", "name_prefix": "sch", "default_size": [220, 36],
     "doc": "A search field with × to clear it. Its text is `frmMain.<name>`.",
     "properties": [_TEXT("", "The text it starts with"),
                    _p("placeholder", "string", "Search", "Grey hint when empty", category="Content"),
                    _p("color", "color", "", "Fill (empty: the theme's)"), _p("font_size", "float", 13.0, "Text size")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Rating", "plain": "Rating", "name_prefix": "rt", "default_size": [140, 28],
     "doc": "Stars. The stars given are `frmMain.<name>` (i64).",
     "properties": [_p("value", "int", 3, "Stars when the app starts", category="Content"),
                    _p("count", "int", 5, "How many stars", category="Content"),
                    _p("accent", "color", "#ffcc00", "Filled star colour")],
     "events": [_CHANGE], "default_event": "on_change"},
    # ---- Dates
    {"type": "Calendar", "plain": "Calendar", "name_prefix": "cal", "default_size": [280, 260],
     "doc": "A month calendar. The picked date is `frmMain.<name>` (\"YYYY-MM-DD\"); the month shown "
            "`frmMain.<name>_month` (\"YYYY-MM\", empty: the date's).",
     "properties": [_TEXT("2026-12-24", "The date it starts with (YYYY-MM-DD)")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "DatePicker", "plain": "DatePicker", "name_prefix": "dt", "default_size": [180, 36],
     "doc": "A date field that opens a calendar. The date is `frmMain.<name>` (\"YYYY-MM-DD\").",
     "properties": [_TEXT("", "The date it starts with (YYYY-MM-DD, empty: none)"),
                    _p("placeholder", "string", "Pick a date", "Shown with no date", category="Content")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "TimeField", "plain": "TimeField", "name_prefix": "tm", "default_size": [240, 36],
     "doc": "A time with − and + for hours and minutes. The time is `frmMain.<name>` (\"HH:MM\").",
     "properties": [_TEXT("09:30", "The time it starts with (HH:MM)"),
                    _p("step", "int", 5, "Minutes per − / +", category="Content")],
     "events": [_CHANGE], "default_event": "on_change"},
    # ---- Data
    {"type": "Table", "plain": "Grid", "name_prefix": "grd", "default_size": [320, 180],
     "doc": "A table (Delphi's TStringGrid). Columns `frmMain.<name>_columns` (tab-separated), rows "
            "`frmMain.<name>_rows` (one a line, cells tab-separated), the chosen row `frmMain.<name>` (i64). "
            "In the designer separate cells with |.",
     "properties": [_p("columns", "string", "Item|Qty|Price", "Column titles, separated by |", category="Content"),
                    _p("rows", "text", "Apples|3|1.20\nBread|1|2.50\nMilk|2|0.99", "One row a line, cells separated by |",
                       category="Content"),
                    _p("selected", "int", -1, "Chosen row (-1: none)", category="Content")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "TreeView", "plain": "TreeView", "name_prefix": "tv", "default_size": [220, 200],
     "doc": "A tree: items one a line, two leading spaces per level. The chosen line is `frmMain.<name>` (i64), "
            "open rows `frmMain.<name>_expanded`.",
     "properties": [_p("items", "text", "Documents\n  Tax\n  Letters\nPictures\n  Holidays", "Two spaces per level",
                       category="Content"),
                    _p("expanded", "string", ",0,", "Open rows, e.g. ,0,3,", category="Content"),
                    _p("selected", "int", -1, "Chosen line (-1: none)", category="Content")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "BarChart", "plain": "BarChart", "name_prefix": "chr", "default_size": [280, 160],
     "doc": "Bars. Values `frmMain.<name>` (comma-separated), labels `frmMain.<name>_labels` (one a line).",
     "properties": [_p("values", "string", "12,19,7,15,22", "Comma-separated numbers", category="Content"),
                    _p("labels", "text", "Mon\nTue\nWed\nThu\nFri", "One a line", category="Content"),
                    _p("color", "color", "#0066cc", "Bar colour")],
     "events": [], "default_event": None},
    {"type": "Pagination", "plain": "Pagination", "name_prefix": "pg", "default_size": [300, 32],
     "doc": "Page buttons. The page (from 0) is `frmMain.<name>` (i64), the count `frmMain.<name>_pages`.",
     "properties": [_p("pages", "int", 5, "How many pages", category="Content"),
                    _p("selected", "int", 0, "The page it starts on (from 0)", category="Content")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Breadcrumb", "plain": "Breadcrumb", "name_prefix": "bc", "default_size": [260, 24],
     "doc": "A path of places, one a line. The place pressed is `frmMain.<name>` (i64).",
     "properties": [_p("items", "text", "Home\nDocuments\nTax", "One a line", category="Content")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "Menu", "plain": "PopupMenu", "name_prefix": "mnu", "default_size": [110, 36],
     "doc": "A button that opens a list of commands. The command picked is `frmMain.<name>` (i64).",
     "properties": [_p("caption", "string", "Actions", "Button text (empty: ⋯)", category="Content"),
                    _p("items", "text", "Copy\nRename\nDelete", "One a line", category="Content")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    # ---- Feedback
    {"type": "Alert", "plain": "Alert", "name_prefix": "alr", "default_size": [300, 64],
     "doc": "A message box in the colour of its kind. Title `frmMain.<name>`, line `frmMain.<name>_message`, kind "
            "`frmMain.<name>_kind`.",
     "properties": [_p("caption", "string", "Saved", "The title", category="Content"),
                    _p("message", "string", "Your order is on its way.", "The line under it", category="Content"),
                    _p("kind", "enum", "success", "Its colour", ["info", "success", "warning", "error"])],
     "events": [], "default_event": None},
    {"type": "Steps", "plain": "Steps", "name_prefix": "stp", "default_size": [320, 28],
     "doc": "Steps of a task, done up to `frmMain.<name>` (i64).",
     "properties": [_p("items", "text", "Cart\nAddress\nPay", "One a line", category="Content"),
                    _p("selected", "int", 1, "The current step (from 0)", category="Content")],
     "events": [_CHOOSE], "default_event": None},
    {"type": "Spinner", "plain": "Spinner", "name_prefix": "spn", "default_size": [24, 24],
     "doc": "A busy spinner. Hide it with `frmMain.<name> = false`.",
     "properties": [_p("checked", "bool", True, "Shown when the app starts", category="Content"),
                    _p("color", "color", "#0066cc", "Colour")],
     "events": [], "default_event": None},
    {"type": "Toast", "plain": "Toast", "name_prefix": "tst", "default_size": [200, 36],
     "doc": "A short message at the bottom of the form. Text `frmMain.<name>`, shown while `frmMain.<name>_shown`.",
     "properties": [_p("caption", "string", "Copied", "The message", category="Content"),
                    _p("checked", "bool", False, "Shown when the app starts", category="Content")],
     "events": [], "default_event": None},
    {"type": "Tooltip", "plain": "Hint", "name_prefix": "hnt", "default_size": [140, 26],
     "doc": "A small dark label. Text `frmMain.<name>`, shown while `frmMain.<name>_shown`.",
     "properties": [_p("caption", "string", "Saved 2 min ago", "The text", category="Content"),
                    _p("checked", "bool", True, "Shown when the app starts", category="Content")],
     "events": [], "default_event": None},
    {"type": "Dialog", "plain": "Dialog", "name_prefix": "dlg", "default_size": [300, 160],
     "doc": "A modal dialog over the form (open with `frmMain.<name> = true`). Title `frmMain.<name>_title`, text "
            "`frmMain.<name>_message`; the button pressed is `frmMain.<name>_choice` (i64) and closes it.",
     "properties": [_p("caption", "string", "Delete file?", "The title", category="Content"),
                    _p("message", "string", "This cannot be undone.", "The text", category="Content"),
                    _p("items", "text", "Cancel\nDelete", "Buttons, one a line (the last is the main one)",
                       category="Content"),
                    _p("checked", "bool", False, "Open when the app starts", category="Content")],
     "events": [_CHOOSE], "default_event": "on_choose"},
]

PAGES_MORE = {
    "Basic": ["Image", "Link", "Avatar", "Chip"],
    "Lists": ["Menu", "Breadcrumb"],
    "Inputs": ["TextArea", "Password", "SearchBox", "Rating"],
    "Dates": ["Calendar", "DatePicker", "TimeField"],
    "Data": ["Table", "TreeView", "BarChart", "Pagination"],
    "Feedback": ["Alert", "Steps", "Spinner", "Toast", "Tooltip", "Dialog"],
}

# palette icons: Bloodcell's own icon paths (24 x 24), drawn white
ICON_PATHS = {
    "MainMenu": "M3 4H21V8H3ZM5 6H8M10 6H13M15 6H18M6 10H14V20H6ZM8 13H12M8 16H12",
    "PopupMenu": "M5 4H17V18H5ZM8 8H14M8 11H14M8 14H12",
    "Timer": "M12 4a8 8 0 1 0 0 16a8 8 0 1 0 0-16M12 8v4l3 2M9 2h6",
    "Action": "M13 2L4 14H11L10 22L20 10H13Z",
    "Image": "M3 5H21V19H3ZM3 16L9 11L13 15L16 12L21 16M15 8h1",
    "Link": "M10 14L14 10M8 11L6 13a3 3 0 0 0 5 5L13 16M16 13L18 11a3 3 0 0 0-5-5L11 8",
    "Avatar": "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8M4 21L7 15H17L20 21",
    "Chip": "M7 7H17a5 5 0 0 1 0 10H7a5 5 0 0 1 0-10",
    "TextArea": "M4 5H20V19H4ZM7 9H17M7 12H17M7 15H13",
    "Password": "M5 11H19V20H5ZM8 11V8a4 4 0 0 1 8 0V11",
    "SearchBox": "M11 4a7 7 0 1 0 0 14a7 7 0 1 0 0-14M16 16l4 4",
    "Rating": "M12 3L14.8 8.7L21 9.6L16.5 14L17.6 20.2L12 17.3L6.4 20.2L7.5 14L3 9.6L9.2 8.7Z",
    "Calendar": "M4 6H20V20H4ZM4 10H20M8 3V7M16 3V7",
    "DatePicker": "M4 6H20V20H4ZM4 10H20M8 3V7M16 3V7M8 14H10M14 14H16",
    "TimeField": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v5l3 3",
    "Table": "M3 5H21V19H3ZM3 10H21M3 15H21M9 5V19M15 5V19",
    "TreeView": "M5 4V20M5 8H11M5 14H11M5 20H11M13 6H19V10H13ZM13 12H19V16H13Z",
    "BarChart": "M4 20H20M7 20V12M11 20V6M15 20V14M19 20V9",
    "Pagination": "M8 8L4 12L8 16M16 8L20 12L16 16M11 12h2",
    "Breadcrumb": "M3 12H7M9 9L12 12L9 15M14 12H21",
    "Menu": "M4 6h16M4 12h16M4 18h16",
    "Alert": "M12 3L22 20H2ZM12 10v4M12 17v1",
    "Steps": "M5 12a2 2 0 1 0 0.1 0M12 12a2 2 0 1 0 0.1 0M19 12a2 2 0 1 0 0.1 0M7 12H10M14 12H17",
    "Spinner": "M12 3V7M12 17V21M3 12H7M17 12H21M5.6 5.6L8.5 8.5M15.5 15.5L18.4 18.4M5.6 18.4L8.5 15.5M15.5 8.5L18.4 5.6",
    "Toast": "M4 15H20V20H4ZM8 17.5H16",
    "Tooltip": "M4 5H20V15H13L10 19V15H4Z",
    "Dialog": "M3 4H21V20H3ZM3 8H21M12 16H18",
    "Radio": "M8 5a3 3 0 1 0 0 6a3 3 0 1 0 0-6M8 7.5a.5 .5 0 1 0 0 1a.5 .5 0 1 0 0-1M8 14a3 3 0 1 0 0 6a3 3 0 1 0 0-6"
             "M14 8H21M14 17H21",
    "Slider": "M3 12H21M9 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8M3 6H5M3 18H5M19 6H21M19 18H21",
}


def make_icons(icon_dir: Path) -> None:
    """Draws the palette icons that are missing (64 x 64, white strokes), with Qt."""
    from qtpy.QtCore import QByteArray
    from qtpy.QtGui import QImage, QPainter
    from qtpy.QtSvg import QSvgRenderer
    icon_dir.mkdir(parents=True, exist_ok=True)
    for t, d in ICON_PATHS.items():
        out = icon_dir / f"{t}.png"
        if out.is_file():
            continue
        svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="white" '
               f'stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{d}"/></svg>')
        img = QImage(64, 64, QImage.Format_RGBA8888)
        img.fill(0)
        p = QPainter(img)
        QSvgRenderer(QByteArray(svg.encode())).render(p)
        p.end()
        img.save(str(out))


# ---------------------------------------------------------------------------------------------- code

def _bar(s) -> str:
    return str(s or "").replace("|", "\t")


def fields_more(n, prop, blood_str, f32) -> list[tuple[str, str, str]] | None:
    """The fields a further control adds to the form struct, or None for a type this module does not know."""
    t, name = n.get("type"), n["name"]
    two = fields_more2(n, prop, blood_str)
    if two is not None:
        return two
    s = lambda key: blood_str(str(prop(n, key) or ""))       # noqa: E731
    i = lambda key, d=0: str(int(prop(n, key) if prop(n, key) is not None else d))   # noqa: E731
    b = lambda key: "true" if prop(n, key) else "false"       # noqa: E731
    if t == "Image":
        return [(name, "str", s("src"))]
    if t in ("Link", "Avatar"):
        return [(name, "str", s("caption"))]
    if t == "Chip":
        return [(name, "bool", b("checked"))]
    if t in ("TextArea", "Password", "SearchBox", "TimeField"):
        return [(name, "str", s("value"))]
    if t == "Rating":
        return [(name, "i64", i("value", 3)), (f"{name}_count", "i64", i("count", 5))]
    if t == "Calendar":
        return [(name, "str", s("value")), (f"{name}_month", "str", '""')]
    if t == "DatePicker":
        return [(name, "str", s("value")), (f"{name}_month", "str", '""'), (f"{name}_open", "bool", "false")]
    if t == "Table":
        return [(name, "i64", i("selected", -1)), (f"{name}_columns", "str", blood_str(_bar(prop(n, "columns")))),
                (f"{name}_rows", "str", blood_str(_bar(prop(n, "rows"))))]
    if t == "TreeView":
        return [(name, "i64", i("selected", -1)), (f"{name}_items", "str", s("items")),
                (f"{name}_expanded", "str", s("expanded"))]
    if t == "BarChart":
        return [(name, "str", s("values")), (f"{name}_labels", "str", s("labels"))]
    if t == "Pagination":
        return [(name, "i64", i("selected")), (f"{name}_pages", "i64", i("pages", 5))]
    if t == "Breadcrumb":
        return [(name, "i64", "-1"), (f"{name}_items", "str", s("items"))]
    if t == "Steps":
        return [(name, "i64", i("selected")), (f"{name}_items", "str", s("items"))]
    if t == "Menu":
        return [(name, "i64", "-1"), (f"{name}_items", "str", s("items")), (f"{name}_open", "bool", "false")]
    if t == "Alert":
        return [(name, "str", s("caption")), (f"{name}_message", "str", s("message")), (f"{name}_kind", "str", s("kind"))]
    if t == "Spinner":
        return [(name, "bool", b("checked"))]
    if t in ("Toast", "Tooltip"):
        return [(name, "str", s("caption")), (f"{name}_shown", "bool", b("checked"))]
    if t == "Dialog":
        return [(name, "bool", b("checked")), (f"{name}_title", "str", s("caption")),
                (f"{name}_message", "str", s("message")), (f"{name}_items", "str", s("items")),
                (f"{name}_choice", "i64", "-1")]
    return None


def view_more(n, at, g) -> tuple[str, bool] | None:
    """(the screen line for a further control, whether it floats over the others) or None."""
    t, name = n.get("type"), n["name"]
    if view_more2(n, at, g) is not None:
        return view_more2(n, at, g)
    prop, css, f32 = g["prop"], g["css"], g["f32"]
    fg, field_bg, muted, size = g["fg"], g["field_bg"], g["muted"], g["size"]
    raised = g["raised"]
    tc = css(prop(n, "text_color"), fg)
    acc = css(prop(n, "accent"), "#0066cc")
    fill = css(prop(n, "color"), g["field_raw"])      # css() takes a raw colour
    w = f32((n.get("bounds") or [0, 0, 80, 24])[2])
    if t == "Image":
        return f"    o.picture({at}, f.{name}, {g['blood_str'](prop(n, 'fit') or 'cover')}, {f32(prop(n, 'radius') or 0)})", False
    if t == "Link":
        return f"    o.link({at}, f.{name}, {css(prop(n, 'text_color'), '#0066cc')}, {size})", False
    if t == "Avatar":
        return f"    o.avatar({at}, f.{name}, {css(prop(n, 'color'), '#0066cc')}, {css(prop(n, 'text_color'), '#ffffff')})", False
    if t == "Chip":
        return (f"    o.chip({at}, {g['blood_str'](prop(n, 'caption') or '')}, f.{name}, {raised}, {acc}, {fg}, \"#ffffff\", "
                f"{size})"), False
    if t == "TextArea":
        return f"    o.text_area({at}, f.{name}, {g['blood_str'](prop(n, 'placeholder') or '')}, {fill}, {fg}, {size})", False
    if t == "Password":
        return f"    o.password({at}, f.{name}, {g['blood_str'](prop(n, 'placeholder') or '')}, {fill}, {fg}, {size})", False
    if t == "SearchBox":
        return f"    o.search({at}, f.{name}, {g['blood_str'](prop(n, 'placeholder') or '')}, {fill}, {fg}, {muted}, {size})", False
    if t == "Rating":
        return f"    o.rating({at}, f.{name}, f.{name}_count, {css(prop(n, 'accent'), '#ffcc00')}, {muted}, 20.0)", False
    if t == "Calendar":
        return (f"    o.calendar({at}, f.{name}, f.{name}_month, {raised}, {fg}, {muted}, \"#0066cc\", \"#ffffff\", "
                f"{size})"), False
    if t == "DatePicker":
        return (f"    o.date_picker({at}, f.{name}, f.{name}_month, f.{name}_open, "
                f"{g['blood_str'](prop(n, 'placeholder') or '')}, {field_bg}, {fg}, {muted}, \"#0066cc\", \"#ffffff\", "
                f"{size})"), True
    if t == "TimeField":
        return f"    o.time_field({at}, f.{name}, {field_bg}, {fg}, {size})", False
    if t == "Table":
        return (f"    o.table({at}, f.{name}_columns, f.{name}_rows, f.{name}, {field_bg}, {raised}, \"#0066cc\", {fg}, "
                f"{muted}, {size})"), False
    if t == "TreeView":
        return (f"    o.tree({at}, f.{name}_items, f.{name}_expanded, f.{name}, {field_bg}, \"#0066cc\", {fg}, {muted}, "
                f"{size})"), False
    if t == "BarChart":
        return f"    o.bar_chart({at}, f.{name}, f.{name}_labels, {css(prop(n, 'color'), '#0066cc')}, {muted}, {size})", False
    if t == "Pagination":
        return (f"    o.pagination({at}, f.{name}_pages, f.{name}, {raised}, \"#0066cc\", {fg}, \"#ffffff\", "
                f"{size})"), False
    if t == "Breadcrumb":
        return f"    o.breadcrumb({at}, f.{name}_items, {fg}, {muted}, {size})", False
    if t == "Steps":
        return f"    o.steps({at}, f.{name}_items, f.{name}, \"#0066cc\", \"#ffffff\", {muted}, {fg}, {size})", False
    if t == "Menu":
        return (f"    o.menu({at}, {g['blood_str'](prop(n, 'caption') or '')}, f.{name}_items, f.{name}_open, {raised}, "
                f"{fg}, {size})"), True
    if t == "Alert":
        return f"    o.alert({at}, f.{name}_kind, f.{name}, f.{name}_message, {fg}, {size})", False
    if t == "Spinner":
        return f"    if f.{name} {{ o.spinner({at}, {css(prop(n, 'color'), '#0066cc')}) }}", False
    if t == "Toast":
        return f"    o.toast({g['k']}, f.{name}, f.{name}_shown, \"#e5e5ea\", \"#1c1c1e\", {size})", True
    if t == "Tooltip":
        return f"    o.tooltip({at}, f.{name}, f.{name}_shown, \"#3a3a3c\", \"#ffffff\")", True
    if t == "Dialog":
        return (f"    o.dialog({g['k']}, {w}, f.{name}, f.{name}_title, f.{name}_message, f.{name}_items, {raised}, {fg}, "
                f"{muted}, {field_bg}, \"#0066cc\", \"#ffffff\", {size})"), True
    return None


def press_more(n, k, call, prop) -> list[str] | None:
    """What presses on a further control do (lines of Blood in `press`), or None."""
    t, name = n.get("type"), n["name"]
    if press_more2(n, k, call) is not None:
        return press_more2(n, k, call)
    if t in ("Image", "Avatar", "BarChart", "Alert", "Spinner", "Toast", "Tooltip", "Password", "TextArea"):
        return []
    if t == "Link":
        return [f"    if k == {k} {{{call(n, 'on_click')} }}"] if call(n, "on_click") else []
    if t == "Chip":
        return [f"    if k == {k} {{ f.{name} = !f.{name};{call(n, 'on_toggle')} }}"]
    if t == "SearchBox":
        return [f"    if k == {k} && part == 5 {{ f.{name} = \"\";{call(n, 'on_change')} }}"]
    if t == "Rating":
        return [f"    if k == {k} && part >= 10 {{ f.{name} = ((part - 10) / 10).to_i64() + 1;{call(n, 'on_change')} }}"]
    if t in ("Calendar", "DatePicker"):
        out = []
        if t == "DatePicker":
            out.append(f"    if k == {k} && part == 900 {{ f.{name}_open = !f.{name}_open }}")
        out.append(f"    if k == {k} && (part == 2 || part == 6) {{ f.{name}_month = cell.month_step(f.{name}_month, f.{name}, "
                   f"if part == 2 {{ -1 }} else {{ 1 }}) }}")
        close = f" f.{name}_open = false;" if t == "DatePicker" else ""
        out.append(f"    if k == {k} && cell.date_of_part(f.{name}_month, f.{name}, part) != \"\" {{ "
                   f"f.{name} = cell.date_of_part(f.{name}_month, f.{name}, part);{close}{call(n, 'on_change')} }}")
        return out
    if t == "TimeField":
        st = int(prop(n, "step") or 5)
        return [f"    if k == {k} && part >= 1 && part <= 7 {{ f.{name} = cell.time_step(f.{name}, part, {st});"
                f"{call(n, 'on_change')} }}"]
    if t == "Table":
        return [f"    if k == {k} && part >= 20 {{ f.{name} = ((part - 20) / 20).to_i64();{call(n, 'on_choose')} }}"]
    if t == "TreeView":
        return [f"    if k == {k} && part >= 10 && (part - 10) % 4 == 3 {{ f.{name}_expanded = cell.tree_toggle(f.{name}_expanded, "
                f"(part - 10) / 4) }}",
                f"    if k == {k} && part >= 10 && (part - 10) % 4 != 3 {{ f.{name} = ((part - 10) / 4).to_i64();"
                f"{call(n, 'on_choose')} }}"]
    if t == "Pagination":
        return [f"    if k == {k} && part != 0 {{ f.{name} = cell.page_of_part(part, f.{name}, f.{name}_pages);"
                f"{call(n, 'on_change')} }}"]
    if t in ("Breadcrumb", "Steps"):
        ev = "on_choose"
        return [f"    if k == {k} && part >= 10 {{ f.{name} = ((part - 10) / 10).to_i64();{call(n, ev)} }}"]
    if t == "Menu":
        return [f"    if k == {k} {{ if part >= 10 {{ f.{name} = ((part - 10) / 10).to_i64(); f.{name}_open = false;"
                f"{call(n, 'on_choose')} }} else {{ f.{name}_open = !f.{name}_open }} }}"]
    if t == "Dialog":
        return [f"    if k == {k} && part >= 10 {{ f.{name}_choice = ((part - 10) / 10).to_i64(); f.{name} = false;"
                f"{call(n, 'on_choose')} }}"]
    return None


def edit_more(n, k, call) -> list[str] | None:
    t, name = n.get("type"), n["name"]
    if edit_more2(n, k, call) is not None:
        return edit_more2(n, k, call)
    if t in ("TextArea", "Password", "SearchBox"):
        return [f"    if k == {k} {{ f.{name} = text.clone();{call(n, 'on_change')} }}"]
    return None


# ---------------------------------------------------------------------------------------------- designer preview

def preview_more(p, n, prop, qcolor, font) -> bool:
    """Draws a further control in the designer as the running app shows it. False for a type it does not know."""
    t = n.get("type")
    if preview_more2(p, n, prop, qcolor, font):
        return True
    x, y, cw, ch = (float(v) for v in n.get("bounds", [0, 0, 80, 24]))
    if not any(c["type"] == t for c in CONTROLS_MORE):
        return False
    _run(p, x, y, cw, ch, lambda o: _recipe1(n, prop, o, cw, ch))
    return True


_MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
           "November", "December"]


def _month_title(v: str) -> str:
    try:
        y, m = int(v[0:4]), int(v[5:7])
        return f"{_MONTHS[m - 1]} {y}"
    except (ValueError, IndexError):
        return "January 2026"


def _month_grid(v: str) -> tuple[int, int, int]:
    import calendar
    import datetime
    try:
        y, m, d = int(v[0:4]), int(v[5:7]), int(v[8:10])
    except (ValueError, IndexError):
        y, m, d = 2026, 1, 0
    return datetime.date(y, m, 1).weekday(), calendar.monthrange(y, m)[1], d


# ============================================================================================== batch 2
_C = lambda key, v, doc, t="string": _p(key, t, v, doc, category="Content")    # noqa: E731

CONTROLS_MORE2 = [
    {"type": "LineChart", "plain": "LineChart", "name_prefix": "lc", "default_size": [300, 180],
     "doc": "Lines over a light grid. Series `frmMain.<name>` (one a line, comma-separated), labels `_labels`.",
     "properties": [_C("series", "12,19,7,15,22\n8,11,14,9,16", "One series a line", "text"),
                    _C("labels", "Mon\nTue\nWed\nThu\nFri", "Under the x axis, one a line", "text"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "DonutChart", "plain": "DonutChart", "name_prefix": "dc", "default_size": [300, 130],
     "doc": "A ring of shares with a legend. Values `frmMain.<name>` (comma-separated), labels `_labels`.",
     "properties": [_C("values", "45,25,20,10", "Comma-separated"), _C("labels", "Food\nRent\nTravel\nOther", "One a line", "text"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "Accordion", "plain": "Accordion", "name_prefix": "acc", "default_size": [300, 140],
     "doc": "Sections that open and close (\"Title\\tText\" a line). The open one is `frmMain.<name>` (i64, -1 none).",
     "properties": [_C("items", "Shipping\tTwo to four days.\nReturns\tWithin 30 days.", "Title<TAB>Text a line", "text"),
                    _C("selected", 0, "Open when the app starts (-1: none)", "int")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "ToggleGroup", "plain": "ToggleGroup", "name_prefix": "tg", "default_size": [260, 34],
     "doc": "Choices that can all be on. `frmMain.<name>` lists the ones on (\",0,2,\").",
     "properties": [_C("items", "Bold\nItalic\nUnderline", "One a line", "text"), _C("selected", ",0,", "On, e.g. ,0,2,")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Toolbar", "plain": "Toolbar", "name_prefix": "tb", "default_size": [300, 40],
     "doc": "Tool buttons: cell:icon, cell:icon:Label or text a line, | a separator. The one pressed is `frmMain.<name>`.",
     "properties": [_C("items", "cell:plus:New\ncell:folder\ncell:file\n|\ncell:search", "One a line", "text")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "NavBar", "plain": "NavBar", "name_prefix": "nav", "default_size": [400, 48],
     "doc": "A title bar with ‹ Back and actions. Title `frmMain.<name>`; the press: `_choice` (-1 back, else the action).",
     "properties": [_C("caption", "Orders", "Title"), _C("back", "Back", "Back text (empty: none)"),
                    _C("items", "cell:search\ncell:more", "Actions, one a line", "text")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "Popover", "plain": "Popover", "name_prefix": "pop", "default_size": [260, 90],
     "doc": "A raised card with a title and text, shown while `frmMain.<name>` (bool); × closes it.",
     "properties": [_C("caption", "Tip", "Title"), _C("message", "Swipe left to delete.", "Text"),
                    _C("checked", True, "Shown when the app starts", "bool")],
     "events": [], "default_event": None},
    {"type": "Sheet", "plain": "BottomSheet", "name_prefix": "sht", "default_size": [400, 220],
     "doc": "A panel from the bottom of the form while `frmMain.<name>` (bool). The button pressed is `_choice`.",
     "properties": [_C("caption", "Share", "Title"), _C("message", "Send this to a friend.", "Text"),
                    _C("items", "Cancel\nShare", "Buttons, one a line", "text"), _C("checked", False, "Open when the app starts", "bool")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "CommandPalette", "plain": "CommandPalette", "name_prefix": "cmdp", "default_size": [360, 300],
     "doc": "Search-and-run commands over the form while `frmMain.<name>` (bool). The command run is `_choice`.",
     "properties": [_C("items", "New file\nOpen file\nSave\nSettings", "Commands, one a line", "text"),
                    _C("checked", False, "Open when the app starts", "bool")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "Combobox", "plain": "Combobox", "name_prefix": "cbo", "default_size": [220, 36],
     "doc": "A field with suggestions. The text is `frmMain.<name>`; items `_items`.",
     "properties": [_C("value", "", "The text it starts with"), _C("items", "Apple\nApricot\nBanana\nCherry", "Suggestions", "text"),
                    _C("placeholder", "Fruit", "Grey hint")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "ColorPicker", "plain": "ColorPicker", "name_prefix": "clr", "default_size": [300, 140],
     "doc": "Swatches and a code field. The colour is `frmMain.<name>` (\"#rrggbb\").",
     "properties": [_C("value", "#0a84ff", "The colour it starts with")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "OtpInput", "plain": "OtpInput", "name_prefix": "otp", "default_size": [240, 48],
     "doc": "A one-time code in cells. The code is `frmMain.<name>`.",
     "properties": [_C("length", 4, "Characters", "int")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Carousel", "plain": "Carousel", "name_prefix": "car", "default_size": [320, 200],
     "doc": "Pictures one at a time with ‹ › and dots. The one shown is `frmMain.<name>` (i64); pictures `_items`.",
     "properties": [_C("items", "asset:/picture.png", "One file or asset:/ name a line", "text")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "WebView", "plain": "WebBrowser", "name_prefix": "web", "default_size": [320, 240],
     "doc": "A web page (Android: its own web view; Linux shows the address). The address is `frmMain.<name>`.",
     "properties": [_C("src", "https://example.com", "The address")], "events": [], "default_event": None},
    {"type": "Video", "plain": "MediaPlayer", "name_prefix": "vid", "default_size": [320, 180],
     "doc": "A video with controls (Android: its own player; Linux shows the name). Source `frmMain.<name>`.",
     "properties": [_C("src", "asset:/clip.mp4", "File, asset:/ name or URL")], "events": [], "default_event": None},
    {"type": "Markdown", "plain": "Markdown", "name_prefix": "md", "default_size": [320, 200],
     "doc": "Markdown text: headings, lists, quotes, code. The text is `frmMain.<name>`.",
     "properties": [_C("value", "# Title\nSome **text**.\n- one\n- two", "Markdown", "text")], "events": [], "default_event": None},
    {"type": "DiffView", "plain": "DiffView", "name_prefix": "dif", "default_size": [320, 160],
     "doc": "Two texts compared line by line. Old `frmMain.<name>_old`, new `frmMain.<name>_new`.",
     "properties": [_C("old", "a\nb\nc", "Old text", "text"), _C("new", "a\nB\nc\nd", "New text", "text")],
     "events": [], "default_event": None},
    {"type": "Stat", "plain": "StatCard", "name_prefix": "kpi", "default_size": [140, 90],
     "doc": "A number at a glance: caption, value `frmMain.<name>`, change `_change`.",
     "properties": [_C("caption", "Orders", "Caption"), _C("value", "1,284", "Value"), _C("change", "+12%", "Change")],
     "events": [], "default_event": None},
    {"type": "Timeline", "plain": "Timeline", "name_prefix": "tl", "default_size": [280, 160],
     "doc": "Events (\"When\\tWhat\" a line) on a line with dots. Items `frmMain.<name>`.",
     "properties": [_C("items", "09:00\tPlaced\n10:30\tPacked\n13:15\tOut for delivery", "When<TAB>What a line", "text")],
     "events": [], "default_event": None},
    {"type": "EmptyState", "plain": "EmptyState", "name_prefix": "emp", "default_size": [300, 200],
     "doc": "An icon, a title, a line and a button for an empty screen.",
     "properties": [_C("icon", "cell:folder", "cell: icon"), _C("caption", "No files yet", "Title"),
                    _C("message", "Files you add show here.", "Text"), _C("button", "Add a file", "Button (empty: none)")],
     "events": [_CLICK], "default_event": "on_click"},
    {"type": "Skeleton", "plain": "Skeleton", "name_prefix": "skl", "default_size": [260, 60],
     "doc": "Grey bars where content will come; shown while `frmMain.<name>`.",
     "properties": [_C("count", 3, "Bars", "int"), _C("checked", True, "Shown when the app starts", "bool")],
     "events": [], "default_event": None},
    {"type": "Kbd", "plain": "KeyCap", "name_prefix": "kbd", "default_size": [44, 22],
     "doc": "A key on the keyboard. Text `frmMain.<name>`.",
     "properties": [_C("caption", "Ctrl", "The key")], "events": [], "default_event": None},
    {"type": "AvatarGroup", "plain": "AvatarGroup", "name_prefix": "avg", "default_size": [140, 36],
     "doc": "Overlapping avatars (names one a line), at most `limit`. Names `frmMain.<name>`.",
     "properties": [_C("items", "Ada Lovelace\nAlan Turing\nGrace Hopper\nLinus Torvalds", "Names", "text"),
                    _C("count", 3, "At most", "int")], "events": [], "default_event": None},
]
CONTROLS_MORE += CONTROLS_MORE2
PAGES_MORE["Lists"] += ["Accordion", "Toolbar", "NavBar", "Combobox"]
PAGES_MORE["Inputs"] += ["ToggleGroup", "ColorPicker", "OtpInput"]
PAGES_MORE["Data"] += ["LineChart", "DonutChart", "Stat", "Timeline", "DiffView", "Markdown"]
PAGES_MORE["Feedback"] += ["Popover", "Sheet", "CommandPalette", "EmptyState", "Skeleton", "Kbd", "AvatarGroup"]
PAGES_MORE["Media"] = ["Carousel", "WebView", "Video"]
ICON_PATHS.update({
    "LineChart": "M4 20H20M4 16L9 10L13 14L20 6", "DonutChart": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 8a4 4 0 1 0 0 8a4 4 0 1 0 0-8",
    "Accordion": "M4 5H20V9H4ZM4 11H20V19H4ZM16 6.5L17 7.5L18 6.5", "ToggleGroup": "M3 8H9V16H3ZM10 8H15V16H10ZM16 8H21V16H16Z",
    "Toolbar": "M3 8H21V16H3ZM7 12h1M11 12h1M15 12h1", "NavBar": "M3 5H21V10H3ZM6 7.5L5 7.5M10 7.5H14",
    "Popover": "M5 4H19V14H13L12 16L11 14H5Z", "Sheet": "M3 13H21V21H3ZM10 15H14", "CommandPalette": "M4 4H20V20H4ZM8 9L10 11L8 13M12 13H16",
    "Combobox": "M3 8H21V16H3ZM16 11L17.5 12.5L19 11", "ColorPicker": "M12 3a9 9 0 1 0 0 18c1 0 2-1 1-3s1-3 3-3h3a2 2 0 0 0 2-2a9 9 0 0 0-9-9M8 9h1M12 7h1M16 9h1",
    "OtpInput": "M3 8H8V16H3ZM10 8H15V16H10ZM17 8H22V16H17Z", "Carousel": "M6 6H18V18H6ZM2 9V15M22 9V15",
    "WebView": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M3 12H21M12 3c3 3 3 15 0 18c-3-3-3-15 0-18", "Video": "M3 5H21V19H3ZM10 9L15 12L10 15Z",
    "Markdown": "M3 6H21V18H3ZM6 15V9L9 12L12 9V15M15 12L17 14L19 12M17 9V14", "DiffView": "M5 4V20M19 4V20M8 8H11M9.5 6.5V9.5M13 16H16",
    "Stat": "M4 4H20V20H4ZM7 15L10 11L13 13L17 8", "Timeline": "M6 4V20M6 6h1M6 12h1M6 18h1M10 6H18M10 12H18M10 18H16",
    "EmptyState": "M3 6H10L12 8H21V19H3Z", "Skeleton": "M4 7H20M4 12H20M4 17H13", "Kbd": "M4 7H20V17H4ZM8 12H16",
    "AvatarGroup": "M8 8a3 3 0 1 0 0 6a3 3 0 1 0 0-6M16 8a3 3 0 1 0 0 6a3 3 0 1 0 0-6M3 20L5 16H11L13 20M11 20L13 16H19L21 20",
})


def fields_more2(n, prop, blood_str):
    t, name = n.get("type"), n["name"]
    three = fields_more3(n, prop, blood_str)
    if three is not None:
        return three
    s = lambda key: blood_str(str(prop(n, key) if prop(n, key) is not None else ""))   # noqa: E731
    i = lambda key, d=0: str(int(prop(n, key) if prop(n, key) is not None else d))     # noqa: E731
    b = lambda key: "true" if prop(n, key) else "false"                                 # noqa: E731
    return {
        "LineChart": lambda: [(name, "str", s("series")), (f"{name}_labels", "str", s("labels"))],
        "DonutChart": lambda: [(name, "str", s("values")), (f"{name}_labels", "str", s("labels"))],
        "Accordion": lambda: [(name, "i64", i("selected")), (f"{name}_items", "str", s("items"))],
        "ToggleGroup": lambda: [(name, "str", s("selected")), (f"{name}_items", "str", s("items"))],
        "Toolbar": lambda: [(name, "i64", "-1"), (f"{name}_items", "str", s("items"))],
        "NavBar": lambda: [(name, "str", s("caption")), (f"{name}_back", "str", s("back")), (f"{name}_items", "str", s("items")),
                   (f"{name}_choice", "i64", "-2")],
        "Popover": lambda: [(name, "bool", b("checked")), (f"{name}_title", "str", s("caption")), (f"{name}_text", "str", s("message"))],
        "Sheet": lambda: [(name, "bool", b("checked")), (f"{name}_title", "str", s("caption")), (f"{name}_text", "str", s("message")),
                  (f"{name}_items", "str", s("items")), (f"{name}_choice", "i64", "-1")],
        "CommandPalette": lambda: [(name, "bool", b("checked")), (f"{name}_query", "str", '""'), (f"{name}_items", "str", s("items")),
                           (f"{name}_choice", "i64", "-1")],
        "Combobox": lambda: [(name, "str", s("value")), (f"{name}_items", "str", s("items")), (f"{name}_open", "bool", "false")],
        "ColorPicker": lambda: [(name, "str", s("value"))],
        "OtpInput": lambda: [(name, "str", '""'), (f"{name}_length", "i64", i("length", 4))],
        "Carousel": lambda: [(name, "i64", "0"), (f"{name}_items", "str", s("items"))],
        "WebView": lambda: [(name, "str", s("src"))], "Video": lambda: [(name, "str", s("src"))],
        "Markdown": lambda: [(name, "str", s("value"))],
        "DiffView": lambda: [(f"{name}_old", "str", s("old")), (f"{name}_new", "str", s("new"))],
        "Stat": lambda: [(name, "str", s("value")), (f"{name}_caption", "str", s("caption")), (f"{name}_change", "str", s("change"))],
        "Timeline": lambda: [(name, "str", s("items"))],
        "EmptyState": lambda: [(name, "str", s("caption")), (f"{name}_text", "str", s("message"))],
        "Skeleton": lambda: [(name, "bool", b("checked"))],
        "Kbd": lambda: [(name, "str", s("caption"))],
        "AvatarGroup": lambda: [(name, "str", s("items"))],
    }.get(t, lambda: None)()


def view_more2(n, at, g):
    three = view_more3(n, at, g)
    if three is not None:
        return three
    t, name, prop, css, f32, bs = n.get("type"), n["name"], g["prop"], g["css"], g["f32"], g["blood_str"]
    fg, field, muted, raised, size, k = g["fg"], g["field_bg"], g["muted"], g["raised"], g["size"], g["k"]
    acc, on = '"#0066cc"', '"#ffffff"'
    w = f32((n.get("bounds") or [0, 0, 80, 24])[2])
    lines = {
        "LineChart": (f"    o.line_chart({at}, f.{name}, f.{name}_labels, {bs(prop(n, 'colors') or '')}, {raised}, {muted}, {size})", False),
        "DonutChart": (f"    o.donut_chart({at}, f.{name}, f.{name}_labels, {bs(prop(n, 'colors') or '')}, {fg}, {muted}, {size})", False),
        "Accordion": (f"    o.accordion({at}, f.{name}_items, f.{name}, {field}, {raised}, {fg}, {muted}, {size})", False),
        "ToggleGroup": (f"    o.toggle_group({at}, f.{name}_items, f.{name}, {raised}, {acc}, {fg}, {on}, {size})", False),
        "Toolbar": (f"    o.toolbar({at}, f.{name}_items, {field}, {raised}, {fg}, {size})", False),
        "NavBar": (f"    o.nav_bar({at}, f.{name}, f.{name}_back, f.{name}_items, \"#1c1c1e\", {raised}, {fg}, {acc}, {size})", False),
        "Popover": (f"    o.popover({at}, f.{name}, f.{name}_title, f.{name}_text, {raised}, {field}, {fg}, {muted}, {size})", True),
        "Sheet": (f"    o.sheet({k}, f.{name}, f.{name}_title, f.{name}_text, f.{name}_items, {raised}, {fg}, {muted}, {field}, {acc}, {on}, {size})", True),
        "CommandPalette": (f"    o.command_palette({k}, {w}, f.{name}, f.{name}_query, f.{name}_items, {raised}, {field}, {fg}, {muted}, {acc}, {size})", True),
        "Combobox": (f"    o.combobox({at}, f.{name}, f.{name}_items, f.{name}_open, {bs(prop(n, 'placeholder') or '')}, {field}, {fg}, {muted}, {size})", True),
        "ColorPicker": (f"    o.color_picker({at}, f.{name}, {raised}, {field}, {fg}, {size})", False),
        "OtpInput": (f"    o.otp({at}, f.{name}, f.{name}_length, {field}, {acc}, {fg}, {size})", False),
        "Carousel": (f"    o.carousel({at}, f.{name}_items, f.{name}, {acc}, {muted})", False),
        "WebView": (f"    o.web_view({at}, f.{name}, {field}, {muted})", False),
        "Video": (f"    o.video({at}, f.{name}, \"#000000\", {muted})", False),
        "Markdown": (f"    o.markdown({at}, f.{name}, {fg}, {muted}, {field}, {acc}, {size})", False),
        "DiffView": (f"    o.diff_view({at}, f.{name}_old, f.{name}_new, {field}, {fg}, {muted}, {size})", False),
        "Stat": (f"    o.stat({at}, f.{name}_caption, f.{name}, f.{name}_change, {raised}, {fg}, {muted})", False),
        "Timeline": (f"    o.timeline({at}, f.{name}, {acc}, {raised}, {fg}, {muted}, {size})", False),
        "EmptyState": (f"    o.empty_state({at}, {bs(prop(n, 'icon') or 'cell:folder')}, f.{name}, f.{name}_text, "
                       f"{bs(prop(n, 'button') or '')}, {fg}, {muted}, {acc}, {on})", False),
        "Skeleton": (f"    if f.{name} {{ o.skeleton({at}, {int(prop(n, 'count') or 3)}, {raised}) }}", False),
        "Kbd": (f"    o.kbd({at}, f.{name}, {field}, {raised}, {fg})", False),
        "AvatarGroup": (f"    o.avatar_group({at}, f.{name}, {int(prop(n, 'count') or 3)}, \"#1c1c1e\", \"#ffffff\")", False),
    }
    return lines.get(t)


def press_more2(n, k, call):
    t, name = n.get("type"), n["name"]
    three = press_more3(n, k, call)
    if three is not None:
        return three
    if t in ("LineChart", "DonutChart", "ColorPicker", "OtpInput", "WebView", "Video", "Markdown", "DiffView", "Stat",
             "Timeline", "Skeleton", "Kbd", "AvatarGroup") and t != "ColorPicker":
        return []
    return {
        "Accordion": [f"    if k == {k} && part >= 10 {{ let i = ((part - 10) / 10).to_i64(); f.{name} = if f.{name} == i {{ -1 }} else {{ i }};{call(n, 'on_change')} }}"],
        "ToggleGroup": [f"    if k == {k} && part >= 10 {{ f.{name} = cell.tree_toggle(f.{name}, (part - 10) / 10);{call(n, 'on_change')} }}"],
        "Toolbar": [f"    if k == {k} && part >= 10 {{ f.{name} = ((part - 10) / 10).to_i64();{call(n, 'on_choose')} }}"],
        "NavBar": [f"    if k == {k} && (part == 1 || part >= 10) {{ f.{name}_choice = if part == 1 {{ -1 }} else {{ ((part - 10) / 10).to_i64() }};{call(n, 'on_choose')} }}"],
        "Popover": [f"    if k == {k} && part == 5 {{ f.{name} = false }}"],
        "Sheet": [f"    if k == {k} && (part == 1 || part >= 10) {{ f.{name} = false; f.{name}_choice = if part == 1 {{ -1 }} else {{ ((part - 10) / 10).to_i64() }};{call(n, 'on_choose')} }}"],
        "CommandPalette": [f"    if k == {k} && part == 0 {{ f.{name} = false }}",
                           f"    if k == {k} && part >= 10 {{ f.{name} = false; f.{name}_choice = ((part - 10) / 4).to_i64();{call(n, 'on_choose')} }}"],
        "Combobox": [f"    if k == {k} && part == 5 {{ f.{name}_open = !f.{name}_open }}",
                     f"    if k == {k} && part >= 10 {{ f.{name} = cell.item_text(f.{name}_items.split(\"\\n\")[(part - 10) / 4]); f.{name}_open = false;{call(n, 'on_change')} }}"],
        "ColorPicker": [f"    if k == {k} && part >= 10 {{ f.{name} = cell.swatch((part - 10) / 4);{call(n, 'on_change')} }}"],
        "Carousel": [f"    if k == {k} && part != 0 {{ let n = f.{name}_items.split(\"\\n\").len().to_i64(); let want = if part == 1 {{ f.{name} - 1 }} else if part == 3 {{ f.{name} + 1 }} else if part >= 10 {{ ((part - 10) / 4).to_i64() }} else {{ f.{name} }}; f.{name} = ((want % n) + n) % n;{call(n, 'on_change')} }}"],
        "EmptyState": [f"    if k == {k} && part == 7 {{{call(n, 'on_click')} }}"] if call(n, "on_click") else [],
    }.get(t)


def edit_more2(n, k, call):
    t, name = n.get("type"), n["name"]
    three = edit_more3(n, k, call)
    if three is not None:
        return three
    if t == "CommandPalette":
        return [f"    if k == {k} {{ f.{name}_query = text.clone() }}"]
    if t in ("Combobox", "ColorPicker"):
        extra = f" f.{name}_open = true;" if t == "Combobox" else ""
        return [f"    if k == {k} {{ f.{name} = text.clone();{extra}{call(n, 'on_change')} }}"]
    if t == "OtpInput":
        return [f"    if k == {k} {{ f.{name} = text.clone();{call(n, 'on_change')} }}"]
    return None


def preview_more2(p, n, prop, qcolor, font) -> bool:
    """Designer previews for batch 2: the recipe's own elements, laid out and painted as the running app shows them."""
    t = n.get("type")
    if preview_more3(p, n, prop, qcolor, font):
        return True
    if not any(c["type"] == t for c in CONTROLS_MORE2):
        return False
    x, y, cw, ch = (float(v) for v in n.get("bounds", [0, 0, 80, 24]))
    _run(p, x, y, cw, ch, lambda o: _recipe2(n, prop, o, cw, ch))
    return True


# ============================================================================================== batch 3 (wave A)
# Bloodcell/src/forms/more3.blood: data table, tree table, list view, page stack, split view, date range, more
# charts, emoji picker, title bar, menu bar, context menu, split button, tri-state check, busy bar, range slider,
# status badge, tag input, card and hero.
_SORT = _ev("on_sort", "A column header was pressed (frmMain.<name>_sort is the column, _desc the direction; the rows are sorted).", False)
_CHECK = _ev("on_check", "A row's check box was pressed (frmMain.<name>_checked lists the checked rows).", False)
_MENUS = ("File\n  New\tCtrl+N\n  Open\tCtrl+O\n  Recent\n    notes.txt\n    plan.md\n  -\n  ~Print\n  Quit\tCtrl+Q\n"
          "Edit\n  Undo\tCtrl+Z\n  -\n  Copy\tCtrl+C\n  Paste\tCtrl+V\nHelp\n  About")

CONTROLS_MORE3 = [
    {"type": "DataTable", "plain": "DataGrid", "name_prefix": "dg", "default_size": [360, 250],
     "doc": "A data table: sortable columns (Name:3 weights a column), striped rows, a chosen row `frmMain.<name>` (i64), "
            "an optional check box column (`_checked`, \",1,4,\"), a row count. Columns `_columns`, rows `_rows` (tab-separated "
            "cells; | in the designer). Pressing a header sorts the rows (`_sort`, `_desc`).",
     "properties": [_C("columns", "Item:3|Qty:1|Price:1", "Titles separated by |, :weight optional"),
                    _C("rows", "Apples|3|1.20\nBread|1|2.50\nMilk|2|0.99\nCheese|1|4.75", "One a line, cells separated by |", "text"),
                    _C("checks", False, "A check box column", "bool"), _C("empty", "No rows", "Shown with no rows"),
                    _C("selected", -1, "Chosen row (-1: none)", "int")],
     "events": [_CHOOSE, _SORT, _CHECK], "default_event": "on_choose"},
    {"type": "TreeTable", "plain": "TreeGrid", "name_prefix": "tt", "default_size": [340, 220],
     "doc": "A tree with columns: items one a line, two leading spaces per level, cells separated by | in the designer. "
            "The chosen line is `frmMain.<name>` (i64), open rows `_expanded`.",
     "properties": [_C("columns", "Name:3|Size:1", "Titles separated by |"),
                    _C("items", "Documents|3 items\n  Tax.pdf|240 KB\n  Letters|2 items\n    Bank.txt|2 KB\nPictures|1 item\n  Beach.png|3 MB",
                       "Two spaces per level, cells by |", "text"),
                    _C("expanded", ",0,", "Open rows, e.g. ,0,2,"), _C("selected", -1, "Chosen line (-1: none)", "int")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "ListView", "plain": "ListView", "name_prefix": "lv", "default_size": [320, 230],
     "doc": "Phone-style rows: lead|Title|Subtitle|Value a line (lead cell:icon, @Name or a picture), #Title a section. "
            "The row pressed is `frmMain.<name>` (i64, its line); items `_items`.",
     "properties": [_C("items", "#Account\ncell:user|Profile|Ada Lovelace|\ncell:clock|Screen time|This week|3 h\n#About\ncell:info|Version||0.3",
                       "One a line, fields separated by |", "text"), _C("selected", -1, "Chosen line (-1: none)", "int")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "PageStack", "plain": "Notebook", "name_prefix": "nb", "default_size": [300, 200],
     "doc": "Pages without tabs (Delphi's TNotebook): each line names the controls on one page (comma-separated); "
            "only page `frmMain.<name>` (i64) shows. Set it from your code (a button, a list...).",
     "properties": [_C("items", "lblOne,btnNext\nlblTwo", "One page a line: control names, comma-separated", "text"),
                    _C("selected", 0, "The page shown when the app starts", "int"),
                    _p("border", "color", "", "Frame colour (empty: no frame)")],
     "events": [], "default_event": None},
    {"type": "SplitView", "plain": "SplitView", "name_prefix": "spv", "default_size": [400, 240],
     "doc": "A left pane of fixed width, a divider and a right pane (place controls over them). The left width is "
            "`frmMain.<name>` (f32).",
     "properties": [_C("left_width", 140.0, "Left pane width", "float"),
                    _p("left_color", "color", "", "Left pane colour (empty: the theme's)"),
                    _p("right_color", "color", "", "Right pane colour (empty: none)")],
     "events": [], "default_event": None},
    {"type": "DateRange", "plain": "DateRangePicker", "name_prefix": "dr", "default_size": [280, 300],
     "doc": "A month calendar picking a range: `frmMain.<name>` is \"YYYY-MM-DD..YYYY-MM-DD\" (end empty while only the "
            "start is picked); the month shown `_month`.",
     "properties": [_C("value", "2026-12-21..2026-12-27", "Start..end")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "AreaChart", "plain": "AreaChart", "name_prefix": "ac", "default_size": [300, 180],
     "doc": "Lines with their areas filled. Series `frmMain.<name>` (one a line, comma-separated), labels `_labels`.",
     "properties": [_C("series", "12,19,7,15,22\n4,8,5,9,11", "One series a line", "text"),
                    _C("labels", "Mon\nTue\nWed\nThu\nFri", "Under the x axis, one a line", "text"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "ScatterChart", "plain": "ScatterChart", "name_prefix": "sc", "default_size": [300, 200],
     "doc": "Dots: series `frmMain.<name>` one a line, each \"x,y x,y ...\"; names `_names` (a legend).",
     "properties": [_C("series", "1,2 2,3.5 3,3 4,5 5,4.2\n1,5 2,4 3,4.5 4,3 5,2.5", "One series a line", "text"),
                    _C("names", "Sales\nReturns", "Series names, one a line", "text"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "PieChart", "plain": "PieChart", "name_prefix": "pc", "default_size": [300, 130],
     "doc": "Filled slices with a legend. Values `frmMain.<name>` (comma-separated), labels `_labels`.",
     "properties": [_C("values", "45,25,20,10", "Comma-separated"), _C("labels", "Food\nRent\nTravel\nOther", "One a line", "text"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "MultiBarChart", "plain": "StackedBarChart", "name_prefix": "mb", "default_size": [300, 200],
     "doc": "Bars of several series, stacked or side by side. Series `frmMain.<name>` (one a line), groups `_labels`, "
            "series names `_names`.",
     "properties": [_C("series", "5,7,4,8\n3,2,5,4", "One series a line, a value per group", "text"),
                    _C("labels", "Q1\nQ2\nQ3\nQ4", "Groups, one a line", "text"), _C("names", "North\nSouth", "Series, one a line", "text"),
                    _C("stacked", True, "Stacked (else grouped)", "bool"),
                    _p("colors", "string", "", "Comma-separated colours (empty: the palette)")],
     "events": [], "default_event": None},
    {"type": "Sparkline", "plain": "Sparkline", "name_prefix": "spk", "default_size": [110, 30],
     "doc": "A small line. Values `frmMain.<name>` (comma-separated); its colour `_color` at run time (\"\": Color).",
     "properties": [_C("values", "3,5,4,8,6,9,7,11", "Comma-separated"), _p("color", "color", "#0066cc", "Line colour")],
     "events": [], "default_event": None},
    {"type": "EmojiPicker", "plain": "EmojiPicker", "name_prefix": "emo", "default_size": [320, 320],
     "doc": "Category tabs, a search field and a grid of emoji. The emoji picked is `frmMain.<name>`; the category "
            "`_category`, the search `_query`.",
     "properties": [_C("category", 0, "Category shown first (0 smileys .. 6 symbols)", "int")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "TitleBar", "plain": "TitleBar", "name_prefix": "ttl", "default_size": [400, 38],
     "doc": "A window title bar: icon, title `frmMain.<name>`, − ☐ ×; the button pressed is `_choice` (0 minimise, "
            "1 maximise, 2 close).",
     "properties": [_C("caption", "My app", "Title"), _C("icon", "cell:grid", "cell: icon (empty: none)")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "MenuBar", "plain": "MainMenu", "name_prefix": "mm", "default_size": [400, 34],
     "doc": "Menus: top-level lines without indent, items two spaces in, sub-menu items four; - a separator, ~Text "
            "disabled, Text<TAB>Ctrl+S a shortcut. The line picked is `frmMain.<name>` (i64), its path `_path` "
            "(\"File/Recent/notes.txt\"); menus `_items`.",
     "properties": [_C("items", _MENUS, "The menus", "text")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "ContextMenu", "plain": "ContextMenu", "name_prefix": "ctx", "default_size": [180, 160],
     "doc": "A menu that opens at its place (`_x`, `_y`; move it from your code) while `frmMain.<name>` (bool). Items as "
            "the main menu's (sub-menus two spaces in). The line picked is `_choice`, its path `_path`.",
     "properties": [_C("items", "Open\nRename\tF2\nShare\n  Email\n  Messages\n-\nDelete\tDel", "Items", "text"),
                    _C("checked", False, "Open when the app starts", "bool")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "SplitButton", "plain": "SplitButton", "name_prefix": "sb", "default_size": [140, 36],
     "doc": "A button with ▾ beside it that opens more commands. The command picked is `frmMain.<name>` (i64).",
     "properties": [_C("caption", "Save", "Button text"), _C("items", "Save as…\nSave a copy\nExport", "Commands, one a line", "text")],
     "events": [_CLICK, _CHOOSE], "default_event": "on_click"},
    {"type": "CheckBox3", "plain": "TriStateCheckBox", "name_prefix": "chk3", "default_size": [180, 28],
     "doc": "A check box with three states: `frmMain.<name>` 0 off, 1 on, 2 mixed (a press turns mixed / off on, on off).",
     "properties": [_C("caption", "All toppings", "Caption"), _C("value", 2, "State (0 off, 1 on, 2 mixed)", "int"),
                    _p("accent", "color", "#0066cc", "Fill colour")],
     "events": [_TOGGLE], "default_event": "on_toggle"},
    {"type": "BusyBar", "plain": "BusyBar", "name_prefix": "bsy", "default_size": [220, 6],
     "doc": "A progress bar without an end: its segment moves one step each time your code adds 1 to `frmMain.<name>` "
            "(i64; 40 steps go across).",
     "properties": [_C("value", 10, "Step it starts at", "int"), _p("color", "color", "#0066cc", "Segment colour")],
     "events": [], "default_event": None},
    {"type": "RangeSlider", "plain": "RangeSlider", "name_prefix": "rng", "default_size": [260, 90],
     "doc": "A range as two sliders, From and To. `frmMain.<name>` is \"lo..hi\" (cell.range_lo / range_hi read it).",
     "properties": [_C("lo", 20.0, "From", "float"), _C("hi", 80.0, "To", "float"),
                    _C("min", 0.0, "Smallest", "float"), _C("max", 100.0, "Largest", "float")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "StatusBadge", "plain": "StatusBadge", "name_prefix": "sbg", "default_size": [80, 22],
     "doc": "A badge in a status colour. Text `frmMain.<name>`, kind `_kind`, variant `_variant`.",
     "properties": [_C("caption", "Paid", "Text"),
                    _p("kind", "enum", "success", "Colour", ["info", "success", "warning", "error", "neutral"]),
                    _p("variant", "enum", "soft", "Look", ["solid", "soft", "outline", "dot"])],
     "events": [], "default_event": None},
    {"type": "TagInput", "plain": "TagEdit", "name_prefix": "tag", "default_size": [300, 80],
     "doc": "Tags as chips with × and a field for a new one (+ or a comma adds it). Tags `frmMain.<name>` (one a line).",
     "properties": [_C("value", "blood\nui", "Tags, one a line", "text"), _C("placeholder", "Add a tag", "Grey hint")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Card", "plain": "Card", "name_prefix": "crd", "default_size": [300, 290],
     "doc": "A card: picture, title `frmMain.<name>`, subtitle, text and action buttons; the action pressed is `_choice`.",
     "properties": [_C("caption", "Lake weekend", "Title"), _C("subtitle", "2 nights", "Subtitle"),
                    _C("src", "asset:/picture.png", "Picture (empty: none)"), _C("message", "A cabin by the water.", "Text"),
                    _C("items", "Later\nBook", "Actions, one a line (the last is the main one)", "text")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "Hero", "plain": "Banner", "name_prefix": "hro", "default_size": [380, 200],
     "doc": "A hero banner: a big title `frmMain.<name>`, text `_text` and a button over a colour or a picture.",
     "properties": [_C("caption", "Welcome", "Title"), _C("message", "Everything in one place.", "Text"),
                    _C("button", "Get started", "Button (empty: none)"), _C("src", "", "Picture (empty: the colour)"),
                    _p("color", "color", "#5a1220", "Colour")],
     "events": [_CLICK], "default_event": "on_click"},
]
CONTROLS_MORE += CONTROLS_MORE3
PAGES_MORE["Lists"] += ["ListView"]
PAGES_MORE["Inputs"] += ["EmojiPicker", "CheckBox3", "RangeSlider", "TagInput"]
PAGES_MORE["Dates"] += ["DateRange"]
PAGES_MORE["Data"] += ["DataTable", "TreeTable", "AreaChart", "ScatterChart", "PieChart", "MultiBarChart", "Sparkline"]
PAGES_MORE["Feedback"] += ["BusyBar", "StatusBadge"]
PAGES_MORE["Layout"] = ["PageStack", "SplitView", "Card", "Hero"]
PAGES_MORE["Menus"] = ["TitleBar", "MenuBar", "ContextMenu", "SplitButton"]
ICON_PATHS.update({
    "DataTable": "M3 5H21V19H3ZM3 9H21M3 14H21M9 9V19M15 9V19M17 6.5L18 7.5L19 6.5",
    "TreeTable": "M3 5H21V19H3ZM3 9H21M5 12H7M7 15H9M13 9V19",
    "ListView": "M4 6a1 1 0 1 0 0.1 0M8 6H20M4 12a1 1 0 1 0 0.1 0M8 12H20M4 18a1 1 0 1 0 0.1 0M8 18H20",
    "PageStack": "M6 4H20V18H6ZM3 7V21H17",
    "SplitView": "M3 5H21V19H3ZM10 5V19",
    "DateRange": "M4 6H20V20H4ZM4 10H20M8 3V7M16 3V7M7 14H17",
    "AreaChart": "M4 20H20M4 18L9 11L13 14L20 7V18Z",
    "ScatterChart": "M4 20H20M4 4V20M8 15h1M11 11h1M14 13h1M17 7h1M9 8h1",
    "PieChart": "M12 3a9 9 0 1 0 9 9H12ZM15 3a6 6 0 0 1 6 6H15Z",
    "MultiBarChart": "M4 20H20M7 20V10M7 14H7M11 20V5M15 20V12M19 20V8M5 14H9M9 10H13M13 16H17",
    "Sparkline": "M3 14L7 10L10 13L14 7L17 11L21 8",
    "EmojiPicker": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M8 14c1 2 7 2 8 0M9 9h.5M15 9h.5",
    "TitleBar": "M3 5H21V19H3ZM3 9H21M14 7H15M17 7H18M5 7H10",
    "MenuBar": "M3 5H21V9H3ZM5 7H8M10 7H13M5 11H12V19H5Z",
    "ContextMenu": "M5 4H17V18H5ZM8 8H14M8 11H14M8 14H12M19 18L21 21",
    "SplitButton": "M3 8H21V16H3ZM16 8V16M18 11L19 12.5L20 11",
    "CheckBox3": "M5 5H19V19H5ZM8 12H16",
    "BusyBar": "M3 11H21V13H3ZM8 10H13V14H8Z",
    "RangeSlider": "M3 12H21M8 9V15M16 9V15",
    "StatusBadge": "M5 8H19a4 4 0 0 1 0 8H5a4 4 0 0 1 0-8M7 12h1",
    "TagInput": "M3 6H11L14 9L11 12H3ZM3 15H21V20H3Z",
    "Card": "M4 3H20V21H4ZM4 10H20M7 13H17M7 16H13",
    "Hero": "M2 5H22V19H2ZM5 12H14M5 15H10",
})


def fields_more3(n, prop, blood_str):
    t, name = n.get("type"), n["name"]
    four = fields_more4(n, prop, blood_str)
    if four is not None:
        return four
    s = lambda key: blood_str(str(prop(n, key) if prop(n, key) is not None else ""))   # noqa: E731
    bar = lambda key: blood_str(_bar(prop(n, key)))                                     # noqa: E731
    i = lambda key, d=0: str(int(prop(n, key) if prop(n, key) is not None else d))     # noqa: E731
    fl = lambda key, d=0.0: _f(prop(n, key), d)                                          # noqa: E731
    b = lambda key: "true" if prop(n, key) else "false"                                 # noqa: E731
    x, y = (n.get("bounds") or [0, 0])[:2]
    return {
        "DataTable": lambda: [(name, "i64", i("selected", -1)), (f"{name}_columns", "str", bar("columns")),
                              (f"{name}_rows", "str", bar("rows")), (f"{name}_sort", "i64", "-1"),
                              (f"{name}_desc", "bool", "false"), (f"{name}_checked", "str", '""')],
        "TreeTable": lambda: [(name, "i64", i("selected", -1)), (f"{name}_columns", "str", bar("columns")),
                              (f"{name}_items", "str", bar("items")), (f"{name}_expanded", "str", s("expanded"))],
        "ListView": lambda: [(name, "i64", i("selected", -1)), (f"{name}_items", "str", bar("items"))],
        "PageStack": lambda: [(name, "i64", i("selected", 0))],
        "SplitView": lambda: [(name, "f32", fl("left_width", 140.0))],
        "DateRange": lambda: [(name, "str", s("value")), (f"{name}_month", "str", '""')],
        "AreaChart": lambda: [(name, "str", s("series")), (f"{name}_labels", "str", s("labels"))],
        "ScatterChart": lambda: [(name, "str", s("series")), (f"{name}_names", "str", s("names"))],
        "PieChart": lambda: [(name, "str", s("values")), (f"{name}_labels", "str", s("labels"))],
        "MultiBarChart": lambda: [(name, "str", s("series")), (f"{name}_labels", "str", s("labels")),
                                  (f"{name}_names", "str", s("names"))],
        "Sparkline": lambda: [(name, "str", s("values")), (f"{name}_color", "str", '""')],
        "EmojiPicker": lambda: [(name, "str", '""'), (f"{name}_category", "i64", i("category", 0)), (f"{name}_query", "str", '""')],
        "TitleBar": lambda: [(name, "str", s("caption")), (f"{name}_choice", "i64", "-1")],
        "MenuBar": lambda: [(name, "i64", "-1"), (f"{name}_items", "str", s("items")), (f"{name}_open", "i64", "-1"),
                            (f"{name}_sub", "i64", "-1"), (f"{name}_path", "str", '""')],
        "ContextMenu": lambda: [(name, "bool", b("checked")), (f"{name}_items", "str", s("items")),
                                (f"{name}_x", "f32", _f(x, 0.0)), (f"{name}_y", "f32", _f(y, 0.0)),
                                (f"{name}_sub", "i64", "-1"), (f"{name}_choice", "i64", "-1"), (f"{name}_path", "str", '""')],
        "SplitButton": lambda: [(name, "i64", "-1"), (f"{name}_items", "str", s("items")), (f"{name}_open", "bool", "false")],
        "CheckBox3": lambda: [(name, "i64", i("value", 2))],
        "BusyBar": lambda: [(name, "i64", i("value", 10))],
        "RangeSlider": lambda: [(name, "str", blood_str(f"{_num(prop(n, 'lo'), 20)}..{_num(prop(n, 'hi'), 80)}"))],
        "StatusBadge": lambda: [(name, "str", s("caption")), (f"{name}_kind", "str", s("kind")), (f"{name}_variant", "str", s("variant"))],
        "TagInput": lambda: [(name, "str", s("value")), (f"{name}_draft", "str", '""')],
        "Card": lambda: [(name, "str", s("caption")), (f"{name}_subtitle", "str", s("subtitle")), (f"{name}_media", "str", s("src")),
                         (f"{name}_text", "str", s("message")), (f"{name}_actions", "str", s("items")), (f"{name}_choice", "i64", "-1")],
        "Hero": lambda: [(name, "str", s("caption")), (f"{name}_text", "str", s("message"))],
    }.get(t, lambda: None)()


def _f(v, d) -> str:
    x = float(v if v is not None else d)
    return f"{x:.1f}" if x == int(x) else repr(x)


def _num(v, d):
    x = float(v if v is not None else d)
    return int(x) if x == int(x) else x


def view_more3(n, at, g):
    four = view_more4(n, at, g)
    if four is not None:
        return four
    t, name, prop, css, f32, bs = n.get("type"), n["name"], g["prop"], g["css"], g["f32"], g["blood_str"]
    fg, field, muted, raised, size, k = g["fg"], g["field_bg"], g["muted"], g["raised"], g["size"], g["k"]
    acc, on = '"#0066cc"', '"#ffffff"'
    bx, by, bw, bh = (n.get("bounds") or [0, 0, 80, 24])
    soft_acc = f"cell.mix_colour({acc}, {field}, 0.35)"
    if t == "PageStack":
        block = g.get("block") or {}
        pages = []
        for line in str(prop(n, "items") or "").split("\n"):
            pages.append(",".join(str(block[nm.strip()]) for nm in line.split(",") if nm.strip() in block))
        border = prop(n, "border") or ""
        return (f"    o.page_stack({at}, f.{name}, {bs(chr(10).join(pages))}, "
                f"{bs(border if border.startswith('#') else '')})"), True
    lines = {
        "DataTable": (f"    o.data_table({at}, f.{name}_columns, f.{name}_rows, f.{name}_sort, f.{name}_desc, f.{name}, "
                      f"{'true' if prop(n, 'checks') else 'false'}, f.{name}_checked, {bs(prop(n, 'empty') or 'No rows')}, "
                      f"{field}, {raised}, cell.mix_colour({raised}, {field}, 0.4), {soft_acc}, {acc}, {fg}, {muted}, {size})", False),
        "TreeTable": (f"    o.tree_table({at}, f.{name}_columns, f.{name}_items, f.{name}_expanded, f.{name}, {field}, {raised}, "
                      f"{soft_acc}, {fg}, {muted}, {size})", False),
        "ListView": (f"    o.list_view({at}, f.{name}_items, f.{name}, {field}, {raised}, {raised}, {acc}, {fg}, {muted}, {size})", False),
        "SplitView": (f"    o.split_view({at}, f.{name}, {css(prop(n, 'left_color'), g['field_raw'])}, "
                      f"{css(prop(n, 'right_color'), '#00000000') if prop(n, 'right_color') else bs('transparent')}, {raised})", False),
        "DateRange": (f"    o.date_range({at}, f.{name}, f.{name}_month, {raised}, {fg}, {muted}, {acc}, {on}, {size})", False),
        "AreaChart": (f"    o.area_chart({at}, f.{name}, f.{name}_labels, {bs(prop(n, 'colors') or '')}, {css(None, '#1c1c1e' if g.get('dark', True) else '#ffffff')}, "
                      f"{raised}, {muted}, {size})", False),
        "ScatterChart": (f"    o.scatter_chart({at}, f.{name}, f.{name}_names, {bs(prop(n, 'colors') or '')}, {raised}, {fg}, {size})", False),
        "PieChart": (f"    o.pie_chart({at}, f.{name}, f.{name}_labels, {bs(prop(n, 'colors') or '')}, {fg}, {muted}, {size})", False),
        "MultiBarChart": (f"    o.multi_bar_chart({at}, f.{name}, f.{name}_labels, f.{name}_names, {'true' if prop(n, 'stacked') else 'false'}, "
                          f"{bs(prop(n, 'colors') or '')}, {fg}, {muted}, {size})", False),
        "Sparkline": (f"    o.sparkline({at}, f.{name}, if f.{name}_color != \"\" {{ f.{name}_color.clone() }} else {{ {css(prop(n, 'color'), '#0066cc')} }})", False),
        "EmojiPicker": (f"    o.emoji_picker({at}, f.{name}_category, f.{name}_query, {raised}, {field}, {acc}, {fg}, {muted}, {size})", False),
        "TitleBar": (f"    o.title_bar({at}, {bs(prop(n, 'icon') or '')}, f.{name}, {field}, {fg}, {muted}, {size})", False),
        "MenuBar": (f"    o.menu_bar({at}, f.{name}_items, f.{name}_open, {field}, {fg}, cell.mix_colour({acc}, {field}, 0.45), {size}); "
                    f"o.menu_bar_drop({k}, {f32(bx)}, {f32(by + bh)}, f.{name}_items, f.{name}_open, f.{name}_sub, {raised}, {field}, "
                    f"{fg}, {muted}, {acc}, {size})", True),
        "ContextMenu": (f"    o.context_menu({k}, f.{name}, f.{name}_x, f.{name}_y, f.{name}_items, f.{name}_sub, {g.get('form_w', '10000.0')}, "
                        f"{g.get('form_h', '10000.0')}, {raised}, {field}, {fg}, {muted}, {acc}, {size})", True),
        "SplitButton": (f"    o.split_button({at}, {bs(prop(n, 'caption') or '')}, f.{name}_items, f.{name}_open, {raised}, {field}, {fg}, 14.0)", True),
        "CheckBox3": (f"    o.check3({at}, {bs(prop(n, 'caption') or '')}, f.{name}, {css(prop(n, 'accent'), '#0066cc')}, {muted}, {fg}, {size})", False),
        "BusyBar": (f"    o.busy_bar({at}, f.{name}, {css(prop(n, 'color'), '#0066cc')}, {raised})", False),
        "RangeSlider": (f"    o.range_slider({at}, cell.range_lo(f.{name}), cell.range_hi(f.{name}), {f32(prop(n, 'min') or 0)}, "
                        f"{f32(prop(n, 'max') if prop(n, 'max') is not None else 100)}, {acc}, {fg}, {muted}, {size})", False),
        "StatusBadge": (f"    o.status_badge({at}, f.{name}, f.{name}_kind, f.{name}_variant, {fg})", False),
        "TagInput": (f"    o.tag_input({at}, f.{name}, f.{name}_draft, {bs(prop(n, 'placeholder') or '')}, {field}, {raised}, {fg}, {muted}, {acc}, {size})", False),
        "Card": (f"    o.content_card({at}, f.{name}, f.{name}_subtitle, f.{name}_media, f.{name}_text, f.{name}_actions, {field}, {raised}, "
                 f"{fg}, {muted}, {acc}, {on}, {size})", False),
        "Hero": (f"    o.hero({at}, f.{name}, f.{name}_text, {bs(prop(n, 'button') or '')}, {bs(prop(n, 'src') or '')}, "
                 f"{css(prop(n, 'color'), '#5a1220')}, \"#ffffff\", \"#ffffff\", {acc}, {size})", False),
    }
    return lines.get(t)


def press_more3(n, k, call):
    t, name = n.get("type"), n["name"]
    four = press_more4(n, k, call)
    if four is not None:
        return four
    if t in ("PageStack", "SplitView", "AreaChart", "ScatterChart", "PieChart", "MultiBarChart", "Sparkline", "BusyBar",
             "RangeSlider", "StatusBadge"):
        return []
    c = lambda ev: call(n, ev)          # noqa: E731
    return {
        "DataTable": [
            f"    if k == {k} && part >= 10 && part < 60 {{ let c = ((part - 10) / 6).to_i64(); f.{name}_desc = cell.sort_turn(c, f.{name}_sort, "
            f"f.{name}_desc) == \"desc\"; f.{name}_sort = c; f.{name}_rows = cell.sort_rows(f.{name}_rows, c, f.{name}_desc); f.{name} = -1; "
            f"f.{name}_checked = \"\";{c('on_sort')} }}",
            f"    if k == {k} && (part == 2 || part == 3) {{ let n = if f.{name}_rows == \"\" {{ 0u64 }} else {{ f.{name}_rows.split(\"\\n\").len() }}; "
            f"f.{name}_checked = if cell.count_marked(f.{name}_checked) >= n {{ \"\" }} else {{ cell.all_rows(n) }};{c('on_check')} }}",
            f"    if k == {k} && part >= 100 && ((part - 100) % 20 == 1 || (part - 100) % 20 == 2) {{ f.{name}_checked = "
            f"cell.tree_toggle(f.{name}_checked, (part - 100) / 20);{c('on_check')} }}",
            f"    if k == {k} && part >= 100 && (part - 100) % 20 != 1 && (part - 100) % 20 != 2 {{ f.{name} = ((part - 100) / 20).to_i64();"
            f"{c('on_choose')} }}"],
        "TreeTable": [
            f"    if k == {k} && part >= 100 && ((part - 100) % 12 == 2 || (part - 100) % 12 == 3) {{ f.{name}_expanded = "
            f"cell.tree_toggle(f.{name}_expanded, (part - 100) / 12) }}",
            f"    if k == {k} && part >= 100 && (part - 100) % 12 != 2 && (part - 100) % 12 != 3 {{ f.{name} = ((part - 100) / 12).to_i64();"
            f"{c('on_choose')} }}"],
        "ListView": [f"    if k == {k} && part >= 10 {{ f.{name} = ((part - 10) / 14).to_i64();{c('on_choose')} }}"],
        "DateRange": [
            f"    if k == {k} && (part == 2 || part == 6) {{ f.{name}_month = cell.month_step(f.{name}_month, cell.range_start(f.{name}), "
            f"if part == 2 {{ -1 }} else {{ 1 }}) }}",
            f"    if k == {k} && cell.date_of_part(f.{name}_month, cell.range_start(f.{name}), part) != \"\" {{ f.{name} = cell.range_pick(f.{name}, "
            f"cell.date_of_part(f.{name}_month, cell.range_start(f.{name}), part));{c('on_change')} }}"],
        "EmojiPicker": [
            f"    if k == {k} && part >= 10 && part < 40 {{ f.{name}_category = ((part - 10) / 4).to_i64(); f.{name}_query = \"\" }}",
            f"    if k == {k} && (part == 55 || part == 56) {{ f.{name}_query = \"\" }}",
            f"    if k == {k} && part >= 100 {{ f.{name} = cell.emoji_at((part - 100) / 3);{c('on_change')} }}"],
        "TitleBar": [f"    if k == {k} && part >= 10 {{ f.{name}_choice = ((part - 10) / 10).to_i64();{c('on_choose')} }}"],
        "MenuBar": [f"    if k == {k} {{ let (mo, ms, mc) = cell.menubar_press(f.{name}_items, f.{name}_open, f.{name}_sub, part); "
                    f"f.{name}_open = mo; f.{name}_sub = ms; if mc >= 0 {{ f.{name} = mc; f.{name}_path = cell.menu_path(f.{name}_items, "
                    f"mc.to_u64());{c('on_choose')} }} }}"],
        "ContextMenu": [f"    if k == {k} {{ let (co, cs, cc) = cell.context_press(f.{name}_items, f.{name}_sub, part); f.{name} = co; "
                        f"f.{name}_sub = cs; if cc >= 0 {{ f.{name}_choice = cc; f.{name}_path = cell.menu_path(f.{name}_items, "
                        f"cc.to_u64());{c('on_choose')} }} }}"],
        "SplitButton": [
            f"    if k == {k} && (part == 1 || part == 2) {{ f.{name}_open = false;{c('on_click')} }}",
            f"    if k == {k} && (part == 5 || part == 6) {{ f.{name}_open = !f.{name}_open }}",
            f"    if k == {k} && part >= 10 {{ f.{name} = ((part - 10) / 10).to_i64(); f.{name}_open = false;{c('on_choose')} }}"],
        "CheckBox3": [f"    if k == {k} {{ f.{name} = cell.check3_next(f.{name});{c('on_toggle')} }}"],
        "TagInput": [
            f"    if k == {k} && (part == 5 || part == 6) {{ f.{name} = cell.tag_add(f.{name}, f.{name}_draft); f.{name}_draft = \"\";{c('on_change')} }}",
            f"    if k == {k} && part >= 100 && (part - 100) % 6 >= 3 {{ f.{name} = cell.tag_remove(f.{name}, (part - 100) / 6);{c('on_change')} }}"],
        "Card": [f"    if k == {k} && part >= 10 {{ f.{name}_choice = ((part - 10) / 10).to_i64();{c('on_choose')} }}"],
        "Hero": [f"    if k == {k} && (part == 7 || part == 8) {{{c('on_click')} }}"] if c("on_click") else [],
    }.get(t)


def edit_more3(n, k, call):
    t, name = n.get("type"), n["name"]
    four = edit_more4(n, k, call)
    if four is not None:
        return four
    if t == "EmojiPicker":
        return [f"    if k == {k} {{ f.{name}_query = text.clone() }}"]
    if t == "RangeSlider":
        return [f"    if k == {k} {{ let v = (std.num.parse_f64(text.trim()) ?? 0.0).to_f32(); f.{name} = cell.range_move(cell.range_lo(f.{name}), "
                f"cell.range_hi(f.{name}), id % 1000, v);{call(n, 'on_change')} }}"]
    if t == "TagInput":
        return [f"    if k == {k} {{ if text.ends_with(\",\") {{ f.{name} = cell.tag_add(f.{name}, text); f.{name}_draft = \"\";"
                f"{call(n, 'on_change')} }} else {{ f.{name}_draft = text.clone() }} }}"]
    return None


def preview_more3(p, n, prop, qcolor, font) -> bool:
    """Designer previews for wave 3: the recipe's own elements, laid out and painted as the running app shows them."""
    t = n.get("type")
    if preview_more4(p, n, prop, qcolor, font):
        return True
    if not any(c["type"] == t for c in CONTROLS_MORE3):
        return False
    x, y, cw, ch = (float(v) for v in n.get("bounds", [0, 0, 80, 24]))
    if t == "PageStack":
        _page_stack_frame(p, n, prop, x, y, cw, ch)
        return True
    _run(p, x, y, cw, ch, lambda o: _recipe3(n, prop, o, cw, ch))
    return True


def _page_stack_frame(p, n, prop, x, y, w, h):
    """A page stack draws nothing in the app (only its frame with a `border` colour); the designer adds a faint
    dashed outline so it can be found and picked."""
    from qtpy.QtCore import QRectF, Qt
    from qtpy.QtGui import QColor, QPen
    border = str(prop(n, "border") or "")
    p.save()
    p.setRenderHint(p.Antialiasing, True)
    p.setBrush(Qt.NoBrush)
    if border.startswith("#"):
        p.setPen(QPen(_css(border) or QColor("#8e8e93"), 1))
        p.drawRoundedRect(QRectF(x + 0.5, y + 0.5, w - 1, h - 1), 10, 10)
    else:
        c = QColor("#8e8e93")
        c.setAlpha(110)
        p.setPen(QPen(c, 1, Qt.DashLine))
        p.drawRoundedRect(QRectF(x + 0.5, y + 0.5, w - 1, h - 1), 10, 10)
    p.restore()


def hidden_by_page_stacks(form_children, prop) -> set:
    """The names of the controls a page stack hides (those on its other pages), as the running app hides them."""
    out = set()

    def walk(nodes):
        for n in nodes or []:
            if n.get("type") == "PageStack":
                sel = int(prop(n, "selected") or 0)
                for k, line in enumerate(str(prop(n, "items") or "").split("\n")):
                    if k != sel:
                        out.update(nm.strip() for nm in line.split(",") if nm.strip())
            walk(n.get("children"))
    walk(form_children)
    return out


# ============================================================================================== recipe previews
# The designer draws these controls the way the running app does: each Bloodcell recipe (more*.blood) is
# mirrored here as the same element tree (views, texts, icons, plots, inputs), laid out with the same flexbox
# rules as Bloodcell's core (src/core/flex.blood: Yoga's; lines as tall as the phone's font makes them, Android
# sends its line height to the core: Roboto's ascent + descent, 1.17 x the font size) and painted with
# QPainter. Only the drawing is here: presses and edits stay in the generated Blood code.

_UNB = 1.0e9
_LINE = 1.17            # line height / font size (MainActivity.environment(): Roboto's descent - ascent)
_CTX = {"dark": True, "project": None, "form_w": 400.0, "form_h": 300.0}

BUILTIN_ICONS = {
    "cell:chevron-down": "M6 9l6 6 6-6", "cell:chevron-up": "M6 15l6-6 6 6", "cell:chevron-right": "M9 6l6 6-6 6",
    "cell:chevron-left": "M15 6l-6 6 6 6", "cell:check": "M5 12l5 5 9-10", "cell:close": "M6 6l12 12M18 6L6 18",
    "cell:search": "M11 4a7 7 0 1 0 0 14a7 7 0 1 0 0-14M16 16l4 4", "cell:plus": "M12 5v14M5 12h14", "cell:minus": "M5 12h14",
    "cell:star": "M12 3L14.8 8.7L21 9.6L16.5 14L17.6 20.2L12 17.3L6.4 20.2L7.5 14L3 9.6L9.2 8.7Z",
    "cell:calendar": "M4 6H20V20H4ZM4 10H20M8 3V7M16 3V7", "cell:clock": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 7v5l3 3",
    "cell:menu": "M4 6h16M4 12h16M4 18h16", "cell:more": "M5 12h2M11 12h2M17 12h2",
    "cell:info": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M12 11v6M12 7v1", "cell:alert": "M12 3L22 20H2ZM12 10v4M12 17v1",
    "cell:user": "M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8M4 21L7 15H17L20 21", "cell:folder": "M3 6H10L12 8H21V19H3Z",
    "cell:file": "M6 3H14L19 8V21H6ZM14 3V8H19", "cell:maximize": "M5 5H19V19H5V5",
    "cell:grid": "M4 4H10V10H4ZM14 4H20V10H14ZM4 14H10V20H4ZM14 14H20V20H14Z",
}
PALETTE = ["#0066cc", "#0a84ff", "#30d158", "#ff9f0a", "#bf5af2", "#64d2ff", "#ffd60a", "#ff375f"]
SWATCHES = ["#ff453a", "#ff9f0a", "#ffd60a", "#30d158", "#64d2ff", "#0a84ff", "#5e5ce6", "#bf5af2", "#ff375f", "#ac8e68",
            "#8e8e93", "#ffffff", "#0066cc", "#1c1c1e", "#2c6e49", "#004e89", "#f4a261", "#6d597a"]


def begin_form(form: dict, project=None) -> None:
    """render() calls this first: the form's scheme (dark / light), size and project folder (for asset:/ pictures)."""
    bg = (form.get("props") or {}).get("color") if isinstance(form.get("props"), dict) else None
    c = _css(bg or "#1c1c1e")
    _CTX["dark"] = c is None or (0.299 * c.red() + 0.587 * c.green() + 0.114 * c.blue()) < 140
    _CTX["project"] = str(project) if project else None
    size = form.get("size") or [400, 300]
    _CTX["form_w"], _CTX["form_h"] = float(size[0]), float(size[1])


def _theme():
    d = _CTX["dark"]
    return {"fg": "#ffffff" if d else "#1c1c1e", "field": "#2c2c2e" if d else "#f2f2f7", "raised": "#3a3a3c" if d else "#e5e5ea",
            "muted": "#8e8e93", "acc": "#0066cc", "on": "#ffffff", "bg": "#1c1c1e" if d else "#ffffff"}


def _css(s):
    """A CSS colour (#rgb, #rgba, #rrggbb, #rrggbbaa, rgb()/rgba(), transparent, white, black) as a QColor, or None."""
    from qtpy.QtGui import QColor
    s = str(s or "").strip()
    if not s or s == "none":
        return None
    if s == "transparent":
        return QColor(0, 0, 0, 0)
    if s in ("white", "black"):
        return QColor(s)
    if s.startswith("#"):
        h = s[1:]
        try:
            if len(h) in (3, 4):
                r, g, b = (int(h[i], 16) * 17 for i in range(3))
                return QColor(r, g, b, int(h[3], 16) * 17 if len(h) == 4 else 255)
            if len(h) in (6, 8):
                return QColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), int(h[6:8], 16) if len(h) == 8 else 255)
        except ValueError:
            return None
        return None
    if s.startswith("rgb"):
        inner = s[s.find("(") + 1:s.find(")") if ")" in s else len(s)].replace("/", " ").replace(",", " ")
        parts = [float(v) for v in inner.split() if v]
        if len(parts) < 3:
            return None
        return QColor(int(parts[0]), int(parts[1]), int(parts[2]), int(255 * (parts[3] if len(parts) > 3 else 1.0)))
    c = QColor(s)
    return c if c.isValid() else None


def mix_colour(c, under, amount):
    a, b = _css(c), _css(under)
    a = a if a is not None else _css("#0a84ff")
    b = b if b is not None else _css("#000000")
    m = [int(x * amount + y * (1 - amount) + 0.5) for x, y in ((a.red(), b.red()), (a.green(), b.green()), (a.blue(), b.blue()))]
    return "#%02x%02x%02x" % tuple(m)


def _n(v, none=0.0):
    s = str(v if v is not None else "").strip()
    if s.endswith("px"):
        s = s[:-2]
    try:
        return float(s)
    except ValueError:
        return none


def item_text(s: str) -> str:
    c = s.find(":")
    if c <= 0:
        return s
    if all(ch.islower() or ch.isdigit() or ch in "-_" for ch in s[:c]) and s[:c].isascii():
        return s[c + 1:]
    return s


def initials(name: str) -> str:
    return "".join(w[0].upper() for w in str(name).split(" ") if w)[:2]


class _El:
    __slots__ = ("id", "tag", "style", "props", "content", "kids", "text", "parent", "look")

    def __init__(self, id_, tag):
        self.id, self.tag, self.style, self.props, self.content = id_, tag, {}, {}, {}
        self.kids, self.text, self.parent, self.look = [], "", None, None


class _Ops:
    """Bloodcell's FormOps as an element tree (what the core builds from the operations)."""

    def __init__(self):
        self.el = {}

    def create(self, i, tag):
        old = self.el.get(i)
        if old is not None and old.parent in self.el:
            kids = self.el[old.parent].kids
            if i in kids:
                kids.remove(i)
        self.el[i] = _El(i, tag)

    def style(self, i, k, v):
        self.el[i].style[k] = str(v)

    def prop(self, i, k, v):
        self.el[i].props[k] = str(v)

    def cstyle(self, i, k, v):
        """o.line("y\\t<id>\\tc\\t<key>\\t<value>"): a scroll view's content style."""
        self.el[i].content[k] = str(v)

    def add(self, parent, i):
        e = self.el[i]
        if e.parent in self.el and i in self.el[e.parent].kids:
            self.el[e.parent].kids.remove(i)
        self.el[parent].kids.append(i)
        e.parent = parent

    def place(self, parent, i, tag, x, y, w, h):
        self.create(i, tag)
        if x >= 0:
            self.style(i, "position", "absolute")
            self.style(i, "left", x)
            self.style(i, "top", y)
        if w >= 0:
            self.style(i, "width", w)
        if h >= 0:
            self.style(i, "height", h)
        self.add(parent, i)

    def text(self, parent, i, text, color, size, bold):
        self.create(i, "text")
        self.style(i, "color", color)
        self.style(i, "fontSize", size)
        if bold:
            self.style(i, "fontWeight", "600")
        self.el[i].text = str(text)
        self.add(parent, i)

    def icon(self, parent, i, src, size, tint):
        self.create(i, "image")
        self.prop(i, "src", src)
        self.style(i, "width", size)
        self.style(i, "height", size)
        if tint:
            self.style(i, "tintColor", tint)
        self.add(parent, i)

    def view(self, parent, i, **st):
        """A view with styles (keyword names as the style keys) added to `parent`."""
        self.create(i, "view")
        for k, v in st.items():
            self.style(i, k, v)
        self.add(parent, i)
        return i

    def styles(self, i, **st):
        for k, v in st.items():
            self.style(i, k, v)


# ---------------------------------------------------------------------------------------------- layout

class _Look:
    pass


def _len(s):
    s = str(s or "").strip()
    if not s:
        return None
    if s.endswith("%"):
        v = _n(s[:-1], -1)
        return ("full", 1.0) if v >= 100 else (("pct", v / 100) if v >= 0 else None)
    v = _n(s, -1)
    return ("pt", v) if v >= 0 else None


def _resolve(ln, room):
    if ln is None:
        return -1.0
    if ln[0] == "pt":
        return ln[1]
    if room >= _UNB:
        return -1.0
    return room * ln[1]


def _edge(s, what, side, axis):
    for k in (what + side, what + axis, what):
        if s.get(k, "") != "":
            return _n(s[k], 0.0)
    return 0.0


def _look(e):
    if e.look is not None:
        return e.look
    s, c, L = e.style, e.content, _Look()
    L.row = s.get("flexDirection", "") in ("row", "row-reverse")
    L.w, L.h = _len(s.get("width")), _len(s.get("height"))
    L.flex = _n(s.get("flex"), _n(s.get("flexGrow"), 0.0))
    L.gap = _n(s.get("gap"), _n(s.get("rowGap"), _n(s.get("columnGap"), 0.0)))
    L.pad = [_edge(s, "padding", "Left", "Horizontal"), _edge(s, "padding", "Top", "Vertical"),
             _edge(s, "padding", "Right", "Horizontal"), _edge(s, "padding", "Bottom", "Vertical")]
    L.margin = [_edge(s, "margin", "Left", "Horizontal"), _edge(s, "margin", "Top", "Vertical"),
                _edge(s, "margin", "Right", "Horizontal"), _edge(s, "margin", "Bottom", "Vertical")]
    a = s.get("alignItems", "")
    L.align = "center" if a == "center" else ("end" if a in ("flex-end", "end") else "start")
    L.stretch = a in ("", "stretch")
    j = s.get("justifyContent", "")
    L.justify = {"center": "center", "flex-end": "end", "end": "end", "space-between": "between",
                 "space-around": "around", "space-evenly": "evenly"}.get(j, "start")
    L.font = _n(s.get("fontSize"), 14.0)
    fw = s.get("fontWeight", "")
    L.bold = (700.0 if fw == "bold" else _n(fw, 400.0)) >= 600 if fw not in ("", "normal") else False
    L.radius, L.bw = _n(s.get("borderRadius"), 0.0), _n(s.get("borderWidth"), 0.0)
    L.min_w, L.max_w = _n(s.get("minWidth"), 0.0), _n(s.get("maxWidth"), 0.0)
    L.min_h, L.max_h = _n(s.get("minHeight"), 0.0), _n(s.get("maxHeight"), 0.0)
    L.absolute = s.get("position") == "absolute"
    L.left, L.top = _n(s.get("left"), -1.0), _n(s.get("top"), -1.0)
    L.right, L.bottom = _n(s.get("right"), -1.0), _n(s.get("bottom"), -1.0)
    L.hidden = s.get("display") == "none" or e.props.get("visible") == "false"
    L.wrap = s.get("flexWrap") == "wrap"
    L.c_pad = [_edge(c, "padding", "Left", "Horizontal"), _edge(c, "padding", "Top", "Vertical"),
               _edge(c, "padding", "Right", "Horizontal"), _edge(c, "padding", "Bottom", "Vertical")]
    L.c_gap = _n(c.get("gap"), 0.0)
    L.c_row = c.get("flexDirection") == "row"
    L.c_wrap = c.get("flexWrap") == "wrap"
    ca = c.get("alignItems", "")
    L.c_align = "center" if ca == "center" else ("end" if ca in ("flex-end", "end") else "start")
    L.c_stretch = ca in ("", "stretch")
    fl = _n(s.get("flex"), 0.0)
    L.shrink = _n(s.get("flexShrink"), 1.0 if fl > 0 else 0.0)
    L.basis = _n(s.get("flexBasis"), 0.0 if fl > 0 else -1.0)
    L.self_align = s.get("alignSelf", "")
    e.look = L
    return L


def _clamp(v, lo, hi):
    a = hi if hi > 0 and v > hi else v
    return lo if a < lo else a


_FONTS = {}


def _is_emoji(text) -> bool:
    return any(ord(c) >= 0x1F000 or c == "\ufe0f" for c in str(text))


def _font(size, bold=False, emoji=False):
    from qtpy.QtGui import QFont
    key = (round(size * 4), bold, emoji)
    f = _FONTS.get(key)
    if f is None:
        f = QFont("Roboto")
        f.setFamilies(["Noto Color Emoji", "Roboto", "Inter"] if emoji else ["Roboto", "Inter", "Noto Color Emoji"])
        f.setPixelSize(max(1, int(round(size))))
        f.setWeight(QFont.Medium if bold else QFont.Normal)
        _FONTS[key] = f
    return f


_ROBOTO_ADV = [  # advance of characters 32..126 at 1 pt in Roboto (Android's sans-serif): what the phone measures
    0.248, 0.2578, 0.2733, 0.6156, 0.5619, 0.7323, 0.622, 0.1277, 0.3422, 0.3481, 0.4306, 0.5673, 0.1967, 0.2762, 0.2636, 0.3141,
    0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.5619, 0.2422, 0.2114, 0.5083, 0.5487, 0.5228, 0.4727,
    0.8978, 0.6523, 0.623, 0.6508, 0.6562, 0.5683, 0.5527, 0.6811, 0.7133, 0.2719, 0.5517, 0.6273, 0.5384, 0.873, 0.7133, 0.688,
    0.6308, 0.688, 0.6161, 0.5938, 0.6036, 0.6484, 0.6367, 0.8872, 0.6269, 0.6083, 0.5991, 0.265, 0.4106, 0.265, 0.418, 0.4511,
    0.3091, 0.5439, 0.5614, 0.5234, 0.5639, 0.5302, 0.3477, 0.5614, 0.5508, 0.2431, 0.2392, 0.5067, 0.2431, 0.8769, 0.5522, 0.5703,
    0.5614, 0.5683, 0.3387, 0.5161, 0.327, 0.5513, 0.4844, 0.7514, 0.4961, 0.4731, 0.4961, 0.3383, 0.2441, 0.3383, 0.6802,
]


def _text_w(text, size, bold) -> float:
    """A line's width as the phone measures it (Roboto's advances; medium about 2 % wider; other characters with the
    designer's own font)."""
    w, other = 0.0, ""
    for c in str(text):
        o_ = ord(c)
        if 32 <= o_ < 127:
            w += _ROBOTO_ADV[o_ - 32]
        else:
            other += c
    w *= size * (1.02 if bold else 1.0)
    if other:
        w += _fm(size, bold, _is_emoji(other)).horizontalAdvance(other)
    return w


def _fm(size, bold, emoji=False):
    from qtpy.QtGui import QFontMetricsF
    return QFontMetricsF(_font(size, bold, emoji))


def _wrap_lines(text, size, bold, max_w):
    out = []
    for para in str(text).split("\n"):
        line = ""
        for word in para.split(" "):
            cand = word if not line else f"{line} {word}"
            if line and _text_w(cand, size, bold) > max_w:
                out.append(line)
                line = word
            else:
                line = cand
        out.append(line)
    return out


def _is_picture(src):
    s = str(src or "")
    return bool(s) and not s.startswith("cell:")


class _Layout:
    def __init__(self, ops):
        self.ops, self.fr, self.cache = ops, {}, {}

    def in_flow(self, i):
        return [k for k in self.ops.el[i].kids if k in self.ops.el and self.ops.el[k].tag != "#text"
                and not _look(self.ops.el[k]).hidden and not _look(self.ops.el[k]).absolute]

    def nat(self, i, rw, rh):
        key = (i, round(rw, 2), round(rh, 2))
        s = self.cache.get(key)
        if s is None:
            s = self.cache[key] = self.measure(i, rw, rh)
        return s

    def measure(self, i, rw, rh):
        e = self.ops.el[i]
        L = _look(e)
        fw, fh = _resolve(L.w, rw), _resolve(L.h, rh)
        pw, ph = L.pad[0] + L.pad[2] + 2 * L.bw, L.pad[1] + L.pad[3] + 2 * L.bw
        t = e.tag
        if t == "text":
            limit = (fw - pw) if fw >= 0 else (rw - pw)
            lines = _wrap_lines(e.text, L.font, L.bold, limit if limit > 0 else _UNB)
            cw, chh = max((_text_w(ln, L.font, L.bold) for ln in lines), default=0) + 1, len(lines) * _LINE * L.font
        elif t == "input":
            cw, chh = 160.0, L.font * _LINE
        elif t == "textarea":
            n = len(e.props.get("value", "").split("\n"))
            cw, chh = 200.0, max(3, n) * L.font * 1.6
        elif t == "code":
            n = len(e.props.get("value", "").split("\n"))
            cw, chh = 320.0, max(4, n) * L.font * 1.6
        elif t == "image":
            cw = chh = 64.0 if _is_picture(e.props.get("src")) else 16.0
        elif t == "spinner":
            cw = chh = 24.0
        elif t == "plot":
            cw, chh = 200.0, 120.0
        elif t in ("checkbox", "radio"):
            cw = chh = 20.0
        elif t == "switch":
            cw, chh = 40.0, 24.0
        elif t == "slider":
            cw, chh = 160.0, 28.0
        elif t == "progress":
            cw, chh = 160.0, 6.0
        else:
            cw, chh = self.flow_size(i, (fw - pw) if fw >= 0 else (rw - pw))
        w = fw if fw >= 0 else cw + pw
        h = fh if fh >= 0 else (34.0 if t == "input" and chh + ph < 34 else chh + ph)
        return _clamp(w, L.min_w, L.max_w), _clamp(h, L.min_h, L.max_h)

    def flow_size(self, i, rw):
        e = self.ops.el[i]
        L = _look(e)
        scroll = e.tag == "scroll"
        row = L.c_row if scroll else L.row
        wraps = L.c_wrap if scroll else L.wrap
        gap = L.c_gap if scroll and L.c_gap > 0 else L.gap
        main = cross = lm = lc = 0.0
        n = 0
        for k in self.in_flow(i):
            kl = _look(self.ops.el[k])
            sw, sh = self.nat(k, _UNB if row else rw, _UNB)
            km = sw + kl.margin[0] + kl.margin[2] if row else sh + kl.margin[1] + kl.margin[3]
            kc = sh + kl.margin[1] + kl.margin[3] if row else sw + kl.margin[0] + kl.margin[2]
            if row and wraps and n > 0 and lm + gap + km > rw:
                main = max(main, lm)
                cross += lc + gap
                lm, lc = km, kc
            else:
                lm = km if n == 0 else lm + gap + km
                lc = max(lc, kc)
            n += 1
        main = max(main, lm)
        cross += lc
        return (main, cross) if row else (cross, main)

    def arrange(self, i, f):
        self.fr[i] = f
        e = self.ops.el[i]
        if e.tag in ("text", "input", "textarea", "code", "image", "plot", "checkbox", "radio", "switch", "slider", "progress", "spinner"):
            return
        L = _look(e)
        x, y, w, h = f
        inner = (x + L.pad[0] + L.bw, y + L.pad[1] + L.bw, w - L.pad[0] - L.pad[2] - 2 * L.bw, h - L.pad[1] - L.pad[3] - 2 * L.bw)
        if e.tag == "scroll":
            horiz = e.props.get("horizontal") == "true"
            cp = L.c_pad
            rw = _UNB if horiz else inner[2] - cp[0] - cp[2]
            nw, nh = self.flow_size(i, rw)
            box = (inner[0] + cp[0], inner[1] + cp[1], nw if horiz else rw, inner[3] - cp[1] - cp[3] if horiz else nh)
            self.flow(i, box, L.c_row, L.c_gap if L.c_gap > 0 else L.gap, L.c_wrap, L.c_align, L.c_stretch, "start")
        else:
            self.flow(i, inner, L.row, L.gap, L.wrap, L.align, L.stretch, L.justify)
        pb = (x + L.bw, y + L.bw, w - 2 * L.bw, h - 2 * L.bw)
        for k in e.kids:
            ke = self.ops.el.get(k)
            if ke is None or ke.tag == "#text":
                continue
            kl = _look(ke)
            if kl.hidden or not kl.absolute:
                continue
            nw, nh = self.nat(k, pb[2], pb[3])
            kw = _resolve(kl.w, pb[2]) if _resolve(kl.w, pb[2]) >= 0 else (pb[2] - kl.left - kl.right if kl.left >= 0 and kl.right >= 0 else nw)
            kh = _resolve(kl.h, pb[3]) if _resolve(kl.h, pb[3]) >= 0 else (pb[3] - kl.top - kl.bottom if kl.top >= 0 and kl.bottom >= 0 else nh)
            kx = pb[0] + kl.left if kl.left >= 0 else (pb[0] + pb[2] - kl.right - kw if kl.right >= 0 else inner[0])
            ky = pb[1] + kl.top if kl.top >= 0 else (pb[1] + pb[3] - kl.bottom - kh if kl.bottom >= 0 else inner[1])
            self.arrange(k, (kx + kl.margin[0], ky + kl.margin[1], kw, kh))

    def flow(self, i, box, row, gap, wrap, align, stretch, justify):
        kids = self.in_flow(i)
        if not kids:
            return
        main_room, cross_room = (box[2], box[3]) if row else (box[3], box[2])
        el = self.ops.el
        bases = []
        for k in kids:
            kl = _look(el[k])
            fixed = _resolve(kl.w if row else kl.h, main_room)
            if kl.basis >= 0:
                b = kl.basis
            elif fixed >= 0:
                b = fixed
            else:
                sw, sh = self.nat(k, box[2] if row else cross_room, cross_room if row else _UNB)
                b = sw if row else sh
            bases.append(_clamp(b, kl.min_w if row else kl.min_h, kl.max_w if row else kl.max_h))
        lines, cur, used = [], [], 0.0
        for j, k in enumerate(kids):
            kl = _look(el[k])
            outer = bases[j] + (kl.margin[0] + kl.margin[2] if row else kl.margin[1] + kl.margin[3])
            if wrap and cur and used + gap + outer > main_room:
                lines.append(cur)
                cur, used = [], 0.0
            used = outer if not cur else used + gap + outer
            cur.append(j)
        lines.append(cur)
        line_y = 0.0
        for line in lines:
            sizes = [bases[j] for j in line]
            mg = lambda kl: (kl.margin[0] + kl.margin[2]) if row else (kl.margin[1] + kl.margin[3])   # noqa: E731
            total = sum(bases[j] + mg(_look(el[kids[j]])) for j in line) + gap * (len(line) - 1)
            grow = sum(_look(el[kids[j]]).flex for j in line)
            shrink = sum(_look(el[kids[j]]).shrink * bases[j] for j in line)
            free = main_room - total
            if main_room < _UNB and free > 0 and grow > 0:
                for q, j in enumerate(line):
                    sizes[q] += free * _look(el[kids[j]]).flex / grow
            elif main_room < _UNB and free < 0 and shrink > 0:
                for q, j in enumerate(line):
                    kl = _look(el[kids[j]])
                    sizes[q] = _clamp(sizes[q] - (-free) * kl.shrink * bases[j] / shrink, kl.min_w if row else kl.min_h, 0.0)
            after = sum(sizes[q] + mg(_look(el[kids[j]])) for q, j in enumerate(line)) + gap * (len(line) - 1)
            left = main_room - after if main_room < _UNB and main_room > after else 0.0
            n = float(len(line))
            start = {"center": left / 2, "end": left, "around": left / n / 2, "evenly": left / (n + 1)}.get(justify, 0.0)
            between = {"between": left / (n - 1) if n > 1 else 0.0, "around": left / n, "evenly": left / (n + 1)}.get(justify, 0.0)
            crosses, line_cross = [], 0.0
            for q, j in enumerate(line):
                k = kids[j]
                kl = _look(el[k])
                fixed = _resolve(kl.h if row else kl.w, cross_room)
                sa = kl.self_align
                stretches = fixed < 0 and (sa == "stretch" if sa else stretch)
                if fixed >= 0:
                    c = fixed
                else:
                    sw, sh = self.nat(k, sizes[q] if row else cross_room, _UNB if row else sizes[q])
                    c = sh if row else sw
                margins = (kl.margin[1] + kl.margin[3]) if row else (kl.margin[0] + kl.margin[2])
                crosses.append(-1.0 if stretches else c)
                line_cross = max(line_cross, c + margins)
            room = cross_room if len(lines) == 1 and cross_room < _UNB else line_cross
            pos = start
            for q, j in enumerate(line):
                k = kids[j]
                kl = _look(el[k])
                m_lead, m_trail = (kl.margin[0], kl.margin[2]) if row else (kl.margin[1], kl.margin[3])
                c_lead, c_trail = (kl.margin[1], kl.margin[3]) if row else (kl.margin[0], kl.margin[2])
                c = room - c_lead - c_trail if crosses[q] < 0 else crosses[q]
                sa = kl.self_align
                a = "center" if sa == "center" else ("end" if sa in ("flex-end", "end") else ("start" if sa in ("flex-start", "start") else align))
                cpos = (room - c - c_lead - c_trail) / 2 + c_lead if a == "center" else (room - c - c_trail if a == "end" else c_lead)
                at = pos + m_lead
                fr = (box[0] + at, box[1] + line_y + cpos, sizes[q], c) if row else (box[0] + line_y + cpos, box[1] + at, c, sizes[q])
                self.arrange(k, fr)
                pos = at + sizes[q] + m_trail + gap + between
            line_y += room + gap


# ---------------------------------------------------------------------------------------------- painting

_PICS = {}


def _picture(src):
    """A QImage for a picture source (asset:/name from the project's assets folder, or a file path), or None."""
    from qtpy.QtGui import QImage
    src = str(src or "")
    if not src or src.startswith("cell:"):
        return None
    path = None
    if src.startswith("asset:/"):
        if _CTX["project"]:
            path = Path(_CTX["project"]) / "assets" / src[len("asset:/"):].lstrip("/")
    else:
        path = Path(src)
        if not path.is_absolute() and _CTX["project"]:
            path = Path(_CTX["project"]) / src
    if path is None or not path.is_file():
        return None
    key = (str(path), path.stat().st_mtime)
    if key not in _PICS:
        img = QImage(str(path))
        _PICS[key] = None if img.isNull() else img
    return _PICS[key]


def draw_icon(p, src_or_path, rect, color, stroke=2.0):
    """A Bloodcell icon (cell:name or an SVG path in a 24 x 24 box), stroked in `color`, centred in `rect`."""
    from qtpy.QtCore import QByteArray, QRectF
    from qtpy.QtSvg import QSvgRenderer
    d = BUILTIN_ICONS.get(src_or_path, src_or_path if not str(src_or_path).startswith("cell:") else "")
    if not d:
        return
    c = _css(color) if not hasattr(color, "name") else color
    if c is None or c.alpha() == 0:
        return
    k = min(rect.width(), rect.height()) / 24.0
    box = QRectF(rect.x() + (rect.width() - 24 * k) / 2, rect.y() + (rect.height() - 24 * k) / 2, 24 * k, 24 * k)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{c.name()}" '
           f'stroke-opacity="{c.alphaF():.3f}" stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">'
           f'<path d="{d}"/></svg>')
    QSvgRenderer(QByteArray(svg.encode())).render(p, box)


def _paint(p, ops, lay, i, parent_row=False, parent_align=""):
    from qtpy.QtCore import QPointF, QRectF, Qt
    from qtpy.QtGui import QPainterPath, QPen
    e = ops.el.get(i)
    if e is None or i not in lay.fr:
        return
    L = _look(e)
    if L.hidden:
        return
    s = e.style
    x, y, w, h = lay.fr[i]
    r = QRectF(x, y, w, h)
    rad = min(L.radius, w / 2, h / 2)
    if e.tag not in ("text", "image"):
        bg = _css(s.get("backgroundColor"))
        if bg is not None and bg.alpha() > 0:
            p.setPen(Qt.NoPen)
            p.setBrush(bg)
            p.drawRoundedRect(r, rad, rad)
        if L.bw > 0:
            bc = _css(s.get("borderColor")) or _css("#8e8e93")
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(bc, L.bw))
            hb = L.bw / 2
            p.drawRoundedRect(r.adjusted(hb, hb, -hb, -hb), max(0.0, rad - hb), max(0.0, rad - hb))
    t = e.tag
    if t == "text":
        col = _css(s.get("color")) or _css("#ffffff")
        if col.alpha() == 0:
            return
        ta = s.get("textAlign", "")
        if ta in ("center",):
            al = Qt.AlignHCenter
        elif ta in ("right", "end"):
            al = Qt.AlignRight
        elif ta:
            al = Qt.AlignLeft
        else:
            pa = "" if parent_row else parent_align
            al = Qt.AlignHCenter if pa == "center" else (Qt.AlignRight if pa in ("flex-end", "end") else Qt.AlignLeft)
        lines = _wrap_lines(e.text, L.font, L.bold, max(1.0, w - L.pad[0] - L.pad[2]) + 1.5)
        lh = _LINE * L.font
        room = max(1, int((h + 0.5) // lh)) if h > lh * 1.9 else 1
        lines = lines[:room] if len(lines) > room else lines
        ty = y + (h - lh * len(lines)) / 2
        emoji = _is_emoji(e.text)
        p.setFont(_font(L.font, L.bold, emoji))
        fm = _fm(L.font, L.bold, emoji)
        p.setPen(col)
        bw_ = max(1.0, w - L.pad[0] - L.pad[2])
        for ln in lines:
            # the designer's font is a little wider than the phone's Roboto: a line is drawn as wide as the phone's
            qw, tw = fm.horizontalAdvance(ln), min(bw_ + 1, _text_w(ln, L.font, L.bold))
            k = tw / qw if qw > tw > 0 and not emoji else 1.0
            lx = x + L.pad[0] + ((bw_ - tw) / 2 if al == Qt.AlignHCenter else ((bw_ - tw) if al == Qt.AlignRight else 0.0))
            if k < 1.0:
                p.save()
                p.translate(lx, ty)
                p.scale(k, 1.0)
                p.drawText(QRectF(0, 0, qw + 2, lh), Qt.AlignLeft | Qt.AlignVCenter, ln)
                p.restore()
            else:
                p.drawText(QRectF(x + L.pad[0], ty, bw_, lh), al | Qt.AlignVCenter, ln)
            ty += lh
        return
    if t == "image":
        src = e.props.get("src", "")
        if src.startswith("cell:"):
            draw_icon(p, src, r, s.get("tintColor") or s.get("color") or "#8e8e93")
            return
        img = _picture(src)
        p.save()
        if rad > 0:
            path = QPainterPath()
            path.addRoundedRect(r, rad, rad)
            p.setClipPath(path, Qt.IntersectClip)
        else:
            p.setClipRect(r, Qt.IntersectClip)
        if img is None:
            p.fillRect(r, _css("#3a3a3c"))
            draw_icon(p, ICON_PATHS["Image"], QRectF(r.center().x() - 16, r.center().y() - 16, 32, 32), "#8e8e93", 1.5)
        else:
            fit = e.props.get("resizeMode", "cover")
            iw, ih = img.width(), img.height()
            if fit == "stretch":
                tgt = r
            else:
                k = (max if fit != "contain" else min)(w / iw, h / ih)
                tgt = QRectF(x + (w - iw * k) / 2, y + (h - ih * k) / 2, iw * k, ih * k)
            p.setRenderHint(p.SmoothPixmapTransform, True)
            p.drawImage(tgt, img)
        p.restore()
        return
    if t == "plot":
        strokes = [st.strip().split(" ") for st in e.props.get("$$paint", "").split("|")]
        for parts in strokes:                       # fills first ("F colour x,y ..."), as the hosts draw them
            if len(parts) < 5 or parts[0] != "F":
                continue
            path = QPainterPath()
            for q, pt in enumerate(parts[2:]):
                xy = pt.split(",")
                if len(xy) == 2:
                    qp = QPointF(x + _n(xy[0]) / 10000 * w, y + _n(xy[1]) / 10000 * h)
                    path.moveTo(qp) if q == 0 else path.lineTo(qp)
            path.closeSubpath()
            p.setPen(Qt.NoPen)
            p.setBrush(_css(parts[1]) or _css("#0a84ff"))
            p.drawPath(path)
        for parts in strokes:                       # texts last ("T colour size x,y text")
            if len(parts) < 5 or parts[0] != "T":
                continue
            xy = parts[3].split(",")
            if len(xy) != 2:
                continue
            p.setFont(_font(_n(parts[2], 12.0), False))
            p.setPen(_css(parts[1]) or _css("#ffffff"))
            tx, ty = x + _n(xy[0]) / 10000 * w, y + _n(xy[1]) / 10000 * h
            p.drawText(QRectF(tx, ty, max(1.0, w - (tx - x)), _n(parts[2], 12.0) * 1.4), Qt.AlignLeft | Qt.AlignTop,
                       " ".join(parts[4:]).replace("%7C", "|").replace("%25", "%"))
        for parts in strokes:
            if len(parts) < 4 or parts[0] in ("F", "T"):
                continue
            pen = QPen(_css(parts[0]) or _css("#0a84ff"), _n(parts[1], 1.0))
            pen.setCapStyle(Qt.FlatCap)
            pen.setJoinStyle(Qt.RoundJoin)
            path = QPainterPath()
            first = True
            for pt in parts[2:]:
                xy = pt.split(",")
                if len(xy) != 2:
                    continue
                q = QPointF(x + _n(xy[0]) / 10000 * w, y + _n(xy[1]) / 10000 * h)
                if first:
                    path.moveTo(q)
                    first = False
                else:
                    path.lineTo(q)
            p.setBrush(Qt.NoBrush)
            p.setPen(pen)
            p.drawPath(path)
        return
    if t in ("input", "textarea", "code"):
        val = e.props.get("value", "")
        col = _css(s.get("color")) or _css("#ffffff")
        if e.props.get("secure") == "true":
            val = "•" * len(val)
        shown, c = (val, col) if val else (e.props.get("placeholder", ""), _css("#8e8e93"))
        if c.alpha() == 0 or not shown:
            return
        p.setFont(_font(L.font, False))
        p.setPen(c)
        inner = r.adjusted(L.pad[0], L.pad[1], -L.pad[2], -L.pad[3])
        if t in ("textarea", "code"):
            p.drawText(inner, Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap, shown)
        else:
            p.save()
            p.setClipRect(r, Qt.IntersectClip)
            p.drawText(QRectF(r.x() + L.pad[0], r.y(), max(1.0, w - L.pad[0] - L.pad[2]), h), Qt.AlignLeft | Qt.AlignVCenter, shown)
            p.restore()
        return
    if t == "spinner":
        col = _css(s.get("tintColor")) or _css("#0066cc")
        d = min(w, h) * 0.8
        pen = QPen(col, max(2.0, d * 0.1))
        pen.setCapStyle(Qt.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawArc(QRectF(x + (w - d) / 2, y + (h - d) / 2, d, d), 90 * 16, 270 * 16)
        return
    if t == "slider":                               # Android's SeekBar: a thin track, the part up to the thumb tinted
        col = _css(s.get("tintColor")) or _css("#0066cc")
        mn, mx, v = _n(e.props.get("min"), 0.0), _n(e.props.get("max"), 1.0), _n(e.props.get("value"), 0.0)
        f = 0.0 if mx <= mn else max(0.0, min(1.0, (v - mn) / (mx - mn)))
        x0, x1, cy = x + 10, x + w - 10, y + h / 2
        p.setPen(QPen(_css("#8e8e93aa"), 2))
        p.drawLine(QPointF(x0, cy), QPointF(x1, cy))
        p.setPen(QPen(col, 2))
        p.drawLine(QPointF(x0, cy), QPointF(x0 + (x1 - x0) * f, cy))
        p.setPen(Qt.NoPen)
        p.setBrush(col)
        p.drawEllipse(QPointF(x0 + (x1 - x0) * f, cy), 6, 6)
        return
    clip = t in ("scroll", "web", "video")
    if clip:
        p.save()
        p.setClipRect(r, Qt.IntersectClip)
    for k in e.kids:
        _paint(p, ops, lay, k, L.row, s.get("alignItems", ""))
    if clip:
        p.restore()


def _run(p, x, y, w, h, build):
    """Builds a recipe's elements in a root `w` x `h` (the control's bounds), lays them out and paints them at x, y,
    clipped to the bounds."""
    from qtpy.QtCore import QRectF, Qt
    o = _Ops()
    o.create(1, "view")
    o.style(1, "width", w)
    o.style(1, "height", h)
    build(o)
    lay = _Layout(o)
    lay.arrange(1, (0.0, 0.0, w, h))
    p.save()
    p.translate(x, y)
    p.setClipRect(QRectF(0, 0, w, h), Qt.IntersectClip)
    p.setRenderHint(p.Antialiasing, True)
    for k in o.el[1].kids:
        _paint(p, o, lay, k)
    p.restore()


def marker_width(n) -> float:
    return _fm(11, True).horizontalAdvance(str(n.get("name") or n.get("type"))) + 34


def draw_marker(p, n, x, y):
    """A closed overlay (dialog, sheet, toast, ...): a small dashed box with its name at its place, like Delphi's
    non-visual components; it does not cover the form."""
    from qtpy.QtCore import QRectF, Qt
    from qtpy.QtGui import QColor, QPen
    name = str(n.get("name") or n.get("type"))
    p.save()
    p.setFont(_font(11, True))
    r = QRectF(x, y, marker_width(n), 24)
    p.setRenderHint(p.Antialiasing, True)
    p.setBrush(QColor(28, 28, 30, 215))
    p.setPen(QPen(QColor("#8e8e93"), 1, Qt.DashLine))
    p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 5, 5)
    icon = ICON_PATHS.get(n.get("type"), "")
    if icon:
        draw_icon(p, icon, QRectF(r.x() + 5, r.y() + 4, 16, 16), "#c7c7cc", 1.8)
    p.setPen(QColor("#c7c7cc"))
    p.drawText(r.adjusted(26, 0, -4, 0), Qt.AlignLeft | Qt.AlignVCenter, name)
    p.restore()


def is_shown_overlay(n, prop) -> bool | None:
    """None for a control that is always drawn; else whether this overlay (dialog, sheet, toast, ...) is shown:
    its `open` (the designer's "show") or its `checked` ("Shown / Open when the app starts")."""
    t = n.get("type")
    meta = next((c for c in CONTROLS_MORE if c["type"] == t), None)
    if meta is None:
        return None
    shown = next((q for q in meta["properties"] if q["name"] == "checked"
                  and str(q.get("doc", "")).startswith(("Shown", "Open"))), None)
    if shown is None:
        return None
    return bool((n.get("props") or {}).get("open")) or bool(prop(n, "checked"))


# ---------------------------------------------------------------------------------------------- recipes (more2.blood)

def _p10k(v):
    return str(int(v * 10000.0))


def _numbers(csv):
    out = []
    for s in str(csv).split(","):
        if s.strip():
            try:
                out.append(float(s.strip()))
            except ValueError:
                out.append(0.0)
    return out


def chart_colour(colors, i):
    cs = str(colors or "").split(",")
    if i < len(cs) and cs[i].strip():
        return cs[i].strip()
    return PALETTE[i % 8]


def _is_expanded(sel, i):
    return f",{i}," in str(sel or "")


def r_line_chart(o, par, i, x, y, w, h, series, labels, colors, grid, muted, size):
    rows = [_numbers(ln) for ln in str(series).split("\n") if ln.strip()]
    lo = hi = 0.0
    n = 0
    for r in rows:
        n = max(n, len(r))
        for v in r:
            hi, lo = max(hi, v), min(lo, v)
    if hi == lo:
        hi = lo + 1.0
    paint = []
    for g in range(5):
        gy = 0.04 + 0.92 * g / 4.0
        paint.append(f"{grid} 1 0,{_p10k(gy)} 10000,{_p10k(gy)}")
    for si, r in enumerate(rows):
        if len(r) < 2:
            continue
        pts = " ".join(f"{_p10k(k / (n - 1) if n > 1 else 0)},{_p10k(0.04 + 0.92 * (1 - (v - lo) / (hi - lo)))}" for k, v in enumerate(r))
        paint.append(f"{chart_colour(colors, si)} 2.5 {pts}")
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "180")
    o.style(i, "gap", "4")
    o.create(i + 1, "plot")
    o.style(i + 1, "flex", "1")
    o.prop(i + 1, "$$paint", "|".join(paint))
    o.add(i, i + 1)
    o.view(i, i + 2, flexDirection="row", justifyContent="space-between")
    for k, nm in enumerate(str(labels).split("\n")[:98]):
        if nm:
            o.text(i + 2, i + 10 + k * 4, nm, muted, size - 2, False)


def _ring_paint(vs, colors, d, ring, rad0=0.4, pie=False):
    import math
    total = sum(vs)
    paint, at = [], 0.0
    for k, v in enumerate(vs):
        if total <= 0:
            break
        share = v / total
        steps = int(share * 160.0) + 2
        rings = int(ring / 1.5) + 1
        rn = ring / d
        for ri in range(rings):
            rad = (rad0 - rn / 2 + rn * ri / max(1, rings - 1)) if not pie else rad0 * ri / max(1, rings - 1)
            pts = " ".join(f"{_p10k(0.5 + rad * math.sin((at + share * q / steps) * 6.283185307))},"
                           f"{_p10k(0.5 - rad * math.cos((at + share * q / steps) * 6.283185307))}" for q in range(steps + 1))
            paint.append(f"{chart_colour(colors, k)} 2 {pts}")
        at += share
    return "|".join(paint)


def _legend_row(o, parent, k, colour, label, pct, color, muted, size):
    o.view(parent, k, flexDirection="row", alignItems="center", gap="8")
    o.view(k, k + 1, width="10", height="10", borderRadius="5", backgroundColor=colour)
    o.text(k, k + 2, label, color, size - 1, False)
    o.style(k + 2, "flex", "1")
    if pct is not None:
        o.text(k, k + 4, pct, muted, size - 1, False)


def r_donut_chart(o, par, i, x, y, w, h, values, labels, colors, color, muted, size):
    vs = _numbers(values)
    total = sum(vs)
    d = h if h > 0 else 140.0
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="16")
    o.create(i + 1, "plot")
    o.styles(i + 1, width=d, height=d)
    o.prop(i + 1, "$$paint", _ring_paint(vs, colors, d, d * 0.2))
    o.add(i, i + 1)
    o.view(i, i + 2, gap="6", flex="1")
    names = str(labels).split("\n")
    for k in range(min(len(vs), 60)):
        pct = int(vs[k] / total * 100.0 + 0.5) if total > 0 else 0
        _legend_row(o, i + 2, i + 10 + k * 10, chart_colour(colors, k), names[k] if k < len(names) else "", f"{pct}%", color, muted, size)


def r_accordion(o, par, i, x, y, w, h, items, open_, bg, line, color, muted, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="10")
    for k, part in enumerate(str(items).split("\n")[:98]):
        b = i + 10 + k * 10
        title, _, body = part.partition("\t")
        on = k == open_
        if k > 0:
            o.view(i, b + 8, height="1", backgroundColor=line)
        o.view(i, b, flexDirection="row", alignItems="center", height="44", paddingLeft="14", paddingRight="12")
        o.text(b, b + 1, title, color, size, True)
        o.style(b + 1, "flex", "1")
        o.icon(b, b + 3, "cell:chevron-up" if on else "cell:chevron-down", 16, muted)
        if on and body:
            o.view(i, b + 4, paddingLeft="14", paddingRight="14", paddingBottom="12")
            o.text(b + 4, b + 5, body, muted, size - 1, False)


def r_toggle_group(o, par, i, x, y, w, h, items, selected, bg, on_bg, color, on_color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", gap="6")
    for k, part in enumerate(str(items).split("\n")):
        b = i + 10 + k * 10
        on = _is_expanded(selected, k)
        o.view(i, b, flex="1", height=h if h > 0 else 34, borderRadius="8", justifyContent="center", alignItems="center",
               backgroundColor=on_bg if on else bg)
        o.text(b, b + 1, item_text(part), on_color if on else color, size, on)


def r_toolbar(o, par, i, x, y, w, h, items, bg, line, color, size):
    hh = h if h > 0 else 40.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "40")
    o.styles(i, flexDirection="row", alignItems="center", gap="2", paddingLeft="4", paddingRight="4", backgroundColor=bg, borderRadius="10")
    for k, part in enumerate(str(items).split("\n")):
        b = i + 10 + k * 10
        it = part.strip()
        if it == "|":
            o.view(i, b, width="1", height=hh * 0.5, backgroundColor=line, marginLeft="4", marginRight="4")
            continue
        o.view(i, b, flexDirection="row", alignItems="center", gap="6", height=hh - 8, minWidth=hh - 8, paddingLeft="8",
               paddingRight="8", borderRadius="7", justifyContent="center")
        if it.startswith("cell:"):
            rest = it[len("cell:"):]
            name, colon, label = rest.partition(":")
            o.icon(b, b + 3, f"cell:{name}", 18, color)
            if colon:
                o.text(b, b + 1, label, color, size - 1, False)
        else:
            o.text(b, b + 1, it, color, size - 1, False)


def r_nav_bar(o, par, i, x, y, w, h, title, back, actions, bg, line, color, accent, size):
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "48")
    o.styles(i, flexDirection="row", alignItems="center", paddingLeft="6", paddingRight="6", backgroundColor=bg)
    o.view(i, i + 9, position="absolute", left="0", right="0", bottom="0", height="1", backgroundColor=line)
    o.view(i, i + 3, flex="1", flexDirection="row")
    if back:
        o.view(i + 3, i + 1, flexDirection="row", alignItems="center", height="36", paddingRight="8")
        o.icon(i + 1, i + 2, "cell:chevron-left", 20, accent)
        o.text(i + 1, i + 4, back, accent, size, False)
    o.text(i, i + 6, title, color, size + 1, True)
    o.view(i, i + 8, flex="1", flexDirection="row", justifyContent="flex-end", gap="4")
    if not actions:
        return
    for k, part in enumerate(str(actions).split("\n")):
        b = i + 10 + k * 10
        o.view(i + 8, b, height="36", minWidth="36", paddingLeft="6", paddingRight="6", justifyContent="center", alignItems="center")
        if part.startswith("cell:"):
            o.icon(b, b + 3, part, 20, accent)
        else:
            o.text(b, b + 1, part, accent, size, False)


def r_popover(o, par, i, x, y, w, h, open_, title, text, bg, border, color, muted, size):
    if not open_:
        return
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="12", borderWidth="1", borderColor=border, padding="14", gap="6")
    o.view(i, i + 1, flexDirection="row", alignItems="center")
    o.text(i + 1, i + 2, title, color, size, True)
    o.style(i + 2, "flex", "1")
    o.view(i + 1, i + 5, width="24", height="24", justifyContent="center", alignItems="center")
    o.icon(i + 5, i + 6, "cell:close", 14, muted)
    if text:
        o.text(i, i + 8, text, muted, size - 1, False)


def r_sheet(o, i, open_, title, text, buttons, bg, color, muted, raised, accent, on_accent, size):
    if not open_:
        return
    o.view(1, i, position="absolute", left="0", top="0", right="0", bottom="0", justifyContent="flex-end")
    o.view(i, i + 1, flex="1", backgroundColor="#0000008c")
    pn = i + 2
    o.view(i, pn, backgroundColor=bg, borderRadius="16", padding="18", paddingTop="10", gap="10")
    o.view(pn, i + 3, alignSelf="center", width="40", height="5", borderRadius="3", backgroundColor=muted)
    o.text(pn, i + 4, title, color, size + 3, True)
    if text:
        o.text(pn, i + 6, text, muted, size, False)
    parts = str(buttons).split("\n")
    for k, part in enumerate(parts):
        if not part:
            continue
        b = i + 10 + k * 10
        main = k + 1 == len(parts)
        o.view(pn, b, height="44", borderRadius="10", justifyContent="center", alignItems="center", backgroundColor=accent if main else raised)
        o.text(b, b + 1, part, on_accent if main else color, size, main)


def r_search(o, par, i, x, y, w, h, value, placeholder, bg, color, muted, size):
    hh = h if h > 0 else 36.0
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", backgroundColor=bg, borderRadius=hh / 2, paddingLeft="12", paddingRight="6", gap="6")
    if h < 0:
        o.style(i, "height", "36")
    o.icon(i, i + 3, "cell:search", 16, muted)
    o.create(i + 1, "input")
    _field_box(o, i + 1, hh, size)
    o.styles(i + 1, flex="1", color=color, fontSize=size)
    o.prop(i + 1, "value", value)
    o.prop(i + 1, "placeholder", placeholder)
    o.add(i, i + 1)
    o.view(i, i + 5, width="26", height="26", justifyContent="center", alignItems="center")
    o.icon(i + 5, i + 6, "cell:close", 14, muted if value else "transparent")


def _field_box(o, i, h, size):
    pad = max(0.0, (h - size * 1.55) / 2)
    o.styles(i, height=h, paddingTop=pad, paddingBottom=pad, backgroundColor="transparent")


def r_command_palette(o, i, w, open_, query, items, bg, field, color, muted, accent, size):
    if not open_:
        return
    o.view(1, i, position="absolute", left="0", top="0", right="0", bottom="0", backgroundColor="#00000073", alignItems="center",
           paddingTop="60")
    o.view(i, i + 1, width=w, backgroundColor=bg, borderRadius="14", padding="8", gap="6")
    r_search(o, i + 1, i + 2, -1, -1, -1, 40, query, "Type a command", field, color, muted, size)
    parts = str(items).split("\n")
    hits = [k for k, s in enumerate(parts) if not query or query.lower() in s.lower()]
    lst = i + 9
    o.create(lst, "scroll")
    o.styles(lst, maxHeight="300", height=min(len(hits), 8) * 36)
    o.add(i + 1, lst)
    for q, k in enumerate(hits[:247]):
        b = i + 10 + k * 4
        o.view(lst, b, height="36", justifyContent="center", paddingLeft="12", borderRadius="8")
        if q == 0:
            o.style(b, "backgroundColor", accent)
        o.text(b, b + 1, item_text(parts[k]), color, size, False)


def r_combobox(o, par, i, x, y, w, h, value, items, open_, placeholder, bg, color, muted, size):
    hh = h if h > 0 else 36.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "36")
    o.styles(i, flexDirection="row", alignItems="center", backgroundColor=bg, borderRadius="8", borderWidth="1", borderColor="#48484a",
             paddingLeft="10")
    o.create(i + 1, "input")
    _field_box(o, i + 1, hh - 2, size)
    o.styles(i + 1, flex="1", color=color, fontSize=size)
    o.prop(i + 1, "value", value)
    o.prop(i + 1, "placeholder", placeholder)
    o.add(i, i + 1)
    o.view(i, i + 5, width="32", height=hh - 2, justifyContent="center", alignItems="center")
    o.icon(i + 5, i + 6, "cell:chevron-up" if open_ else "cell:chevron-down", 16, muted)


def r_color_picker(o, par, i, x, y, w, h, value, bg, field, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="12", padding="12", gap="10")
    o.view(i, i + 1, flexDirection="row", alignItems="center", gap="10")
    o.view(i + 1, i + 2, width="36", height="36", borderRadius="8", borderWidth="1", borderColor="#48484a", backgroundColor=value)
    o.view(i + 1, i + 4, flex="1", height="36", backgroundColor=field, borderRadius="8", justifyContent="center")
    o.create(i + 3, "input")
    _field_box(o, i + 3, 36, size)
    o.styles(i + 3, color=color, fontSize=size, paddingLeft="10")
    o.prop(i + 3, "value", value)
    o.add(i + 4, i + 3)
    o.view(i, i + 5, flexDirection="row", flexWrap="wrap", gap="8")
    for k, sw in enumerate(SWATCHES):
        on = sw.lower() == str(value).lower()
        o.view(i + 5, i + 10 + k * 4, width="28", height="28", borderRadius="14", backgroundColor=sw, borderWidth="3" if on else "1",
               borderColor=color if on else "#48484a")


def r_otp(o, par, i, x, y, w, h, value, length, bg, border, color, size):
    hh = h if h > 0 else 48.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "48")
    o.styles(i, flexDirection="row", gap="8")
    n = max(1, min(12, int(length)))
    chars = list(str(value))
    for k in range(n):
        b = i + 10 + k * 4
        o.view(i, b, width=hh * 0.85, height=hh, borderRadius="10", borderWidth="2" if k == len(chars) else "1", borderColor=border,
               backgroundColor=bg, justifyContent="center", alignItems="center")
        o.text(b, b + 1, chars[k] if k < len(chars) else "", color, size + 6, True)


def r_carousel(o, par, i, x, y, w, h, items, index, accent, muted):
    parts = str(items).split("\n")
    n = len(parts)
    k0 = 0 if index < 0 else min(index, n - 1)
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "200")
    o.style(i, "gap", "8")
    o.view(i, i + 5, flex="1")
    o.create(i + 6, "image")
    o.prop(i + 6, "src", parts[k0] if n else "")
    o.prop(i + 6, "resizeMode", "cover")
    o.styles(i + 6, position="absolute", left="0", top="0", right="0", bottom="0", borderRadius="12")
    o.add(i + 5, i + 6)
    for side in (1, 3):
        o.view(i + 5, i + side, position="absolute", top="0", bottom="0", width="44", justifyContent="center", alignItems="center",
               **{"left" if side == 1 else "right": "0"})
        o.view(i + side, i + side + 100, width="30", height="30", borderRadius="15", backgroundColor="#00000066",
               justifyContent="center", alignItems="center")
        o.icon(i + side + 100, i + side + 1, "cell:chevron-left" if side == 1 else "cell:chevron-right", 16, "#ffffff")
    o.view(i, i + 8, flexDirection="row", justifyContent="center", gap="6")
    for d in range(min(n, 60)):
        o.view(i + 8, i + 10 + d * 4, width="18" if d == k0 else "7", height="7", borderRadius="4",
               backgroundColor=accent if d == k0 else muted)


def r_web_view(o, par, i, x, y, w, h, url, bg, muted):
    o.place(par, i, "web", x, y, w, h)
    o.prop(i, "src", url)
    o.styles(i, backgroundColor=bg, borderRadius="10", justifyContent="center", alignItems="center")
    o.text(i, i + 1, url, muted, 13, False)


def r_video(o, par, i, x, y, w, h, src, bg, muted):
    o.place(par, i, "video", x, y, w, h)
    o.prop(i, "src", src)
    o.styles(i, backgroundColor=bg, borderRadius="10", justifyContent="center", alignItems="center")
    o.text(i, i + 1, f"▶ {src}", muted, 13, False)


def _plain(s):
    return s.replace("**", "").replace("__", "").replace("`", "")


def _numbered(ln):
    d = 0
    while d < len(ln) and ln[d].isdigit():
        d += 1
    return d if d > 0 and d + 1 < len(ln) and ln[d] == "." and ln[d + 1] == " " else 0


def _starts_block(ln):
    return ln.startswith(("#", "- ", "* ", "> ", "```")) or _numbered(ln) > 0


def _bullet(o, parent, k, mark, text, color, muted, size):
    o.view(parent, k, flexDirection="row", gap="8", paddingLeft="4")
    o.text(k, k + 1, mark, muted, size, False)
    o.text(k, k + 3, text, color, size, False)
    o.style(k + 3, "flex", "1")


def r_markdown(o, par, i, x, y, w, h, text, color, muted, code_bg, accent, size):
    o.place(par, i, "scroll" if h >= 0 else "view", x, y, w, h)
    if h >= 0:
        o.cstyle(i, "gap", "8")
    else:
        o.style(i, "gap", "8")
    lines = str(text).split("\n")
    b = q = 0
    while q < len(lines) and b < 120:
        ln = lines[q]
        k = i + 10 + b * 8
        if not ln.strip():
            q += 1
            continue
        if ln.startswith("```"):
            code = []
            q += 1
            while q < len(lines) and not lines[q].startswith("```"):
                code.append(lines[q])
                q += 1
            q += 1
            o.view(i, k, backgroundColor=code_bg, borderRadius="8", padding="10")
            o.text(k, k + 1, "\n".join(code), color, size - 1, False)
            b += 1
            continue
        hashes = len(ln) - len(ln.lstrip("#"))
        if 0 < hashes < 7 and hashes < len(ln) and ln[hashes] == " ":
            fs = size + 10 if hashes == 1 else (size + 6 if hashes == 2 else size + 2)
            o.text(i, k, _plain(ln[hashes + 1:]), color, fs, True)
        elif ln.startswith(("- ", "* ")):
            _bullet(o, i, k, "•", _plain(ln[2:]), color, muted, size)
        elif ln.startswith("> "):
            o.view(i, k, flexDirection="row", gap="10")
            o.view(k, k + 3, width="3", borderRadius="2", backgroundColor=accent)
            o.text(k, k + 1, _plain(ln[2:]), muted, size, False)
            o.style(k + 1, "flex", "1")
        elif _numbered(ln) > 0:
            dot = _numbered(ln)
            _bullet(o, i, k, ln[:dot + 1], _plain(ln[dot + 2:]), color, muted, size)
        else:
            para = ln.strip()
            while q + 1 < len(lines) and lines[q + 1].strip() and not _starts_block(lines[q + 1]):
                q += 1
                para += " " + lines[q].strip()
            o.text(i, k, _plain(para), color, size, False)
        b += 1
        q += 1


def r_diff_view(o, par, i, x, y, w, h, old, new, bg, color, muted, size):
    a, b = str(old).split("\n")[:120], str(new).split("\n")[:120]
    n, m = len(a), len(b)
    t = [[0] * (m + 1) for _ in range(n + 1)]
    for p_ in range(n - 1, -1, -1):
        for q in range(m - 1, -1, -1):
            t[p_][q] = t[p_ + 1][q + 1] + 1 if a[p_] == b[q] else max(t[p_ + 1][q], t[p_][q + 1])
    o.place(par, i, "scroll" if h >= 0 else "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="8")
    if h >= 0:
        o.cstyle(i, "paddingTop", "4")
        o.cstyle(i, "paddingBottom", "4")
    else:
        o.styles(i, paddingTop="4", paddingBottom="4")
    row = x0 = y0 = 0

    def line(k, mark, text, bgc, col):
        o.view(i, k, flexDirection="row", paddingLeft="8", paddingRight="8", minHeight="22", alignItems="center")
        if bgc:
            o.style(k, "backgroundColor", bgc)
        o.text(k, k + 1, f"{mark} {text}", col, size - 1, False)
    while (x0 < n or y0 < m) and row < 247:
        k = i + 10 + row * 4
        if x0 < n and y0 < m and a[x0] == b[y0]:
            line(k, " ", a[x0], "", color)
            x0 += 1
            y0 += 1
        elif x0 < n and (y0 >= m or t[x0 + 1][y0] >= t[x0][y0 + 1]):
            line(k, "−", a[x0], "#ff453a26", "#ff6961")
            x0 += 1
        else:
            line(k, "+", b[y0], "#30d15826", "#30d158")
            y0 += 1
        row += 1


def r_stat(o, par, i, x, y, w, h, caption, value, change, bg, color, muted):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="12", padding="14", gap="4")
    o.text(i, i + 1, caption, muted, 12, False)
    o.text(i, i + 3, value, color, 26, True)
    if change:
        c = "#30d158" if change.startswith("+") else ("#ff453a" if change.startswith(("-", "−")) else muted)
        o.text(i, i + 5, change, c, 12, True)


def r_timeline(o, par, i, x, y, w, h, items, accent, line, color, muted, size):
    o.place(par, i, "view", x, y, w, h)
    parts = str(items).split("\n")[:98]
    for k, part in enumerate(parts):
        b = i + 10 + k * 10
        when, tab, what = part.partition("\t")
        o.view(i, b, flexDirection="row", gap="12")
        o.view(b, b + 1, width="12", alignItems="center")
        o.view(b + 1, b + 2, width="10", height="10", borderRadius="5", marginTop="4", backgroundColor=accent)
        if k + 1 < len(parts):
            o.view(b + 1, b + 3, width="2", flex="1", minHeight="18", backgroundColor=line)
        o.view(b, b + 4, flex="1", paddingBottom="14")
        o.text(b + 4, b + 5, when, muted, size - 2, False)
        if tab:
            o.text(b + 4, b + 7, what, color, size, False)


def r_empty_state(o, par, i, x, y, w, h, icon, title, text, button, color, muted, accent, on_accent):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, alignItems="center", justifyContent="center", gap="8", padding="20")
    o.icon(i, i + 1, icon or "cell:folder", 40, muted)
    o.text(i, i + 2, title, color, 17, True)
    if text:
        o.text(i, i + 4, text, muted, 14, False)
        o.style(i + 4, "textAlign", "center")
    if button:
        o.view(i, i + 7, height="36", paddingLeft="16", paddingRight="16", marginTop="6", borderRadius="8", justifyContent="center",
               backgroundColor=accent)
        o.text(i + 7, i + 8, button, on_accent, 14, True)


def r_skeleton(o, par, i, x, y, w, h, lines, bg):
    o.place(par, i, "view", x, y, w, h)
    o.style(i, "gap", "10")
    n = max(1, min(60, int(lines)))
    for k in range(n):
        o.view(i, i + 10 + k, height="14", borderRadius="7", backgroundColor=bg)
        if k + 1 == n and n > 1:
            o.style(i + 10 + k, "width", "60%")


def r_kbd(o, par, i, x, y, w, h, text, bg, border, color):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderWidth="1", borderColor=border, borderRadius="5", paddingLeft="6", paddingRight="6", height="22",
             justifyContent="center", alignItems="center")
    o.text(i, i + 1, text, color, 12, True)


def r_avatar_group(o, par, i, x, y, w, h, names, limit, ring, color):
    d = h if h > 0 else 36.0
    parts = str(names).split("\n")
    lim = max(1, int(limit))
    shown = min(len(parts), lim)
    more = len(parts) - shown
    total = shown + (1 if more > 0 else 0)
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, width=d + (total - 1) * d * 0.7, height=d)
    for k in range(total):
        b = i + 10 + k * 4
        o.view(i, b, position="absolute", left=k * d * 0.7, top="0", width=d, height=d, borderRadius=d / 2, borderWidth="2",
               borderColor=ring, backgroundColor=PALETTE[k % 8] if k < shown else "#636366", justifyContent="center",
               alignItems="center")
        o.text(b, b + 1, initials(parts[k]) if k < shown else f"+{more}", color, d * 0.36, True)


def _recipe2(n, prop, o, w, h):
    """Builds a batch-2 control's elements (as bloodgen's view_more2 line calls the recipe). False: not batch 2."""
    t = n.get("type")
    th = _theme()
    fg, field, muted, raised, acc, on = th["fg"], th["field"], th["muted"], th["raised"], th["acc"], th["on"]
    size = float(prop(n, "font_size") or 13)
    s = lambda k: "" if prop(n, k) is None else str(prop(n, k))     # noqa: E731
    at = (1, 1000, 0.0, 0.0, w, h)
    if t == "LineChart":
        r_line_chart(o, *at, s("series"), s("labels"), s("colors"), raised, muted, size)
    elif t == "DonutChart":
        r_donut_chart(o, *at, s("values"), s("labels"), s("colors"), fg, muted, size)
    elif t == "Accordion":
        r_accordion(o, *at, s("items"), int(prop(n, "selected") if prop(n, "selected") is not None else 0), field, raised, fg, muted, size)
    elif t == "ToggleGroup":
        r_toggle_group(o, *at, s("items"), s("selected"), raised, acc, fg, on, size)
    elif t == "Toolbar":
        r_toolbar(o, *at, s("items"), field, raised, fg, size)
    elif t == "NavBar":
        r_nav_bar(o, *at, s("caption"), s("back"), s("items"), "#1c1c1e" if _CTX["dark"] else "#ffffff", raised, fg, acc, size)
    elif t == "Popover":
        r_popover(o, *at, True, s("caption"), s("message"), raised, field, fg, muted, size)
    elif t == "Sheet":
        r_sheet(o, 1000, True, s("caption"), s("message"), s("items"), raised, fg, muted, field, acc, on, size)
    elif t == "CommandPalette":
        r_command_palette(o, 1000, w, True, "", s("items"), raised, field, fg, muted, acc, size)
        o.styles(1000, paddingTop="0", backgroundColor="transparent")
    elif t == "Combobox":
        r_combobox(o, *at, s("value"), s("items"), False, s("placeholder"), field, fg, muted, size)
    elif t == "ColorPicker":
        r_color_picker(o, *at, s("value"), raised, field, fg, size)
    elif t == "OtpInput":
        r_otp(o, *at, "", int(prop(n, "length") or 4), field, acc, fg, size)
    elif t == "Carousel":
        r_carousel(o, *at, s("items"), 0, acc, muted)
    elif t == "WebView":
        r_web_view(o, *at, s("src"), field, muted)
    elif t == "Video":
        r_video(o, *at, s("src"), "#000000", muted)
    elif t == "Markdown":
        r_markdown(o, *at, s("value"), fg, muted, field, acc, size)
    elif t == "DiffView":
        r_diff_view(o, *at, s("old"), s("new"), field, fg, muted, size)
    elif t == "Stat":
        r_stat(o, *at, s("caption"), s("value"), s("change"), raised, fg, muted)
    elif t == "Timeline":
        r_timeline(o, *at, s("items"), acc, raised, fg, muted, size)
    elif t == "EmptyState":
        r_empty_state(o, *at, s("icon") or "cell:folder", s("caption"), s("message"), s("button"), fg, muted, acc, on)
    elif t == "Skeleton":
        r_skeleton(o, *at, int(prop(n, "count") or 3), raised)
    elif t == "Kbd":
        r_kbd(o, *at, s("caption"), field, raised, fg)
    elif t == "AvatarGroup":
        r_avatar_group(o, *at, s("items"), int(prop(n, "count") or 3), "#1c1c1e", "#ffffff")
    else:
        return False
    return True


# ---------------------------------------------------------------------------------------------- recipes (form.blood, more.blood)

def r_input(o, par, i, x, y, w, h, value, placeholder, bg, color, size, secure=False):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, justifyContent="center", backgroundColor=bg, borderRadius="8")
    o.create(i + 1, "input")
    _field_box(o, i + 1, h, size)
    o.styles(i + 1, color=color, fontSize=size, paddingLeft="10", paddingRight="10")
    o.prop(i + 1, "value", value)
    o.prop(i + 1, "placeholder", placeholder)
    if secure:
        o.prop(i + 1, "secure", "true")
    o.add(i, i + 1)


def r_picture(o, par, i, x, y, w, h, src, fit, radius):
    o.place(par, i, "image", x, y, w, h)
    o.prop(i, "src", src)
    o.prop(i, "resizeMode", fit)
    if radius > 0:
        o.style(i, "borderRadius", radius)


def r_text_area(o, par, i, x, y, w, h, value, placeholder, bg, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="8")
    o.create(i + 1, "textarea")
    if h >= 0:
        o.style(i + 1, "flex", "1")
    o.styles(i + 1, color=color, fontSize=size, padding="8")
    o.prop(i + 1, "value", value)
    o.prop(i + 1, "placeholder", placeholder)
    o.add(i, i + 1)


def r_link(o, par, i, x, y, w, h, text, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, justifyContent="center", alignItems="flex-start")
    o.view(i, i + 3, gap="1")
    o.text(i + 3, i + 1, text, color, size, False)
    o.view(i + 3, i + 5, height="1", backgroundColor=color)


def r_dialog(o, i, w, title, message, buttons, bg, color, muted, raised, accent, on_accent, size, dim=True):
    o.view(1, i, position="absolute", left="0", top="0", right="0", bottom="0", backgroundColor="#0000008c" if dim else "transparent",
           justifyContent="center", alignItems="center")
    card = i + 1
    o.view(i, card, width=w, backgroundColor=bg, borderRadius="14", padding="20", gap="10")
    o.text(card, i + 2, title, color, size + 3, True)
    if message:
        o.text(card, i + 4, message, muted, size, False)
    o.view(card, i + 6, flexDirection="row", justifyContent="flex-end", gap="8", marginTop="6")
    parts = str(buttons).split("\n")
    for k, part in enumerate(parts):
        b = i + 10 + k * 10
        main = k + 1 == len(parts)
        o.view(i + 6, b, height="36", paddingLeft="16", paddingRight="16", borderRadius="8", justifyContent="center", alignItems="center",
               backgroundColor=accent if main else raised)
        o.text(b, b + 1, part, on_accent if main else color, size, main)


def r_toast(o, i, text, bg, color, size, bottom=28):
    o.view(1, i, position="absolute", left="0", right="0", bottom=bottom, alignItems="center")
    o.view(i, i + 1, backgroundColor=bg, borderRadius="18", paddingLeft="16", paddingRight="16", paddingTop="9", paddingBottom="9")
    o.text(i + 1, i + 2, text, color, size, False)


def r_tooltip(o, par, i, x, y, w, h, text, bg, color):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="6", paddingLeft="8", paddingRight="8", paddingTop="4", paddingBottom="4",
             justifyContent="center")
    o.text(i, i + 1, text, color, 12, False)


def r_menu(o, par, i, x, y, w, h, caption, bg, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", justifyContent="center", gap="6", backgroundColor=bg, borderRadius="8",
             paddingLeft="10", paddingRight="10")
    if h < 0:
        o.style(i, "height", "36")
    if caption:
        o.text(i, i + 1, caption, color, size, False)
        o.icon(i, i + 3, "cell:chevron-down", 14, color)
    else:
        o.icon(i, i + 3, "cell:more", 18, color)


def r_table(o, par, i, x, y, w, h, columns, rows, selected, bg, head_bg, sel_bg, color, muted, size):
    heads = str(columns).split("\t")[:8]
    lines = [] if not rows else str(rows).split("\n")[:48]
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="8")
    o.view(i, i + 1, flexDirection="row", alignItems="center", height="32", paddingLeft="10", paddingRight="10", backgroundColor=head_bg,
           borderRadius="8")
    for c, hd in enumerate(heads):
        o.text(i + 1, i + 2 + c * 2, hd, muted, size - 1, True)
        o.style(i + 2 + c * 2, "flex", "1")
    body = i + 18
    o.create(body, "scroll")
    if h >= 0:
        o.style(body, "flex", "1")
    else:
        o.style(body, "height", min(len(lines), 8) * 32)
    o.add(i, body)
    for r_, ln in enumerate(lines):
        k = i + 20 + r_ * 20
        o.view(body, k, flexDirection="row", alignItems="center", height="32", paddingLeft="10", paddingRight="10")
        if r_ == selected:
            o.style(k, "backgroundColor", sel_bg)
        cells = ln.split("\t")
        for c in range(len(heads)):
            o.text(k, k + 2 + c * 2, cells[c] if c < len(cells) else "", color, size, False)
            o.style(k + 2 + c * 2, "flex", "1")


def _depth(line):
    return (len(line) - len(line.lstrip(" "))) // 2


def r_tree(o, par, i, x, y, w, h, items, expanded, selected, bg, sel_bg, color, muted, size):
    o.place(par, i, "scroll", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="8")
    o.cstyle(i, "padding", "4")
    lines = str(items).split("\n")[:247]
    hide = -1
    for k, ln in enumerate(lines):
        d = _depth(ln)
        if hide >= 0 and d > hide:
            continue
        hide = -1
        kids = k + 1 < len(lines) and _depth(lines[k + 1]) > d
        opened = kids and _is_expanded(expanded, k)
        if kids and not opened:
            hide = d
        b = i + 10 + k * 4
        o.view(i, b, flexDirection="row", alignItems="center", height="30", paddingLeft=4 + d * 16, gap="4", borderRadius="6")
        if k == selected:
            o.style(b, "backgroundColor", sel_bg)
        if kids:
            o.icon(b, b + 3, "cell:chevron-down" if opened else "cell:chevron-right", 14, muted)
        else:
            o.view(b, b + 3, width="14")
        o.text(b, b + 1, ln.strip(), color, size, False)


def _show_value(v):
    return str(int(v)) if v == int(v) else repr(v)


def r_bar_chart(o, par, i, x, y, w, h, values, labels, color, muted, size):
    vs = _numbers(values)[:98]
    names = str(labels).split("\n")
    top = max([0.0] + vs)
    room = (h if h > 0 else 160.0) - 44.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "160")
    o.styles(i, flexDirection="row", alignItems="flex-end", gap="6", padding="4")
    for k, v in enumerate(vs):
        b = i + 10 + k * 10
        frac = v / top if top > 0 else 0.0
        o.view(i, b, flex="1", alignItems="center", gap="3")
        o.text(b, b + 4, _show_value(v), muted, size - 3, False)
        o.view(b, b + 1, width="70%", height=frac * room + 1, backgroundColor=color, borderRadius="4")
        o.text(b, b + 2, names[k] if k < len(names) else "", muted, size - 2, False)


def _page_arrow(o, parent, i, icon_id, icon, bg, color):
    o.view(parent, i, width="32", height="32", borderRadius="8", justifyContent="center", alignItems="center", backgroundColor=bg)
    o.icon(i, icon_id, icon, 16, color)


def r_pagination(o, par, i, x, y, w, h, pages, current, bg, on_bg, color, on_color, size):
    np_ = max(1, min(98, pages))
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="4")
    _page_arrow(o, i, i + 1, i + 2, "cell:chevron-left", bg, color)
    first = 0 if np_ <= 7 else (0 if current - 3 < 0 else (np_ - 7 if current + 4 > np_ else current - 3))
    for q in range(first, min(first + 7, np_)):
        b = i + 10 + q * 10
        on = q == current
        o.view(i, b, minWidth="32", height="32", paddingLeft="6", paddingRight="6", borderRadius="8", justifyContent="center",
               alignItems="center", backgroundColor=on_bg if on else bg)
        o.text(b, b + 1, str(q + 1), on_color if on else color, size, on)
    _page_arrow(o, i, i + 3, i + 4, "cell:chevron-right", bg, color)


def _ymd(v):
    try:
        return int(v[0:4]), int(v[5:7]), int(v[8:10]) if len(v) >= 10 else 0
    except (ValueError, IndexError):
        return 0, 0, 0


def r_calendar(o, par, i, x, y, w, h, value, month, bg, color, muted, accent, on_accent, size, range_=None):
    import calendar as _cal
    src = month if len(month) >= 7 else value
    try:
        yy, mm = int(src[0:4]), int(src[5:7])
        if not 1 <= mm <= 12:
            mm = 1
    except (ValueError, IndexError):
        yy, mm = 2026, 1
    vy, vm, vd = _ymd(value)
    o.place(par, i, "view", x, y, w, h)
    if w < 0:
        o.style(i, "width", "280")
    o.styles(i, backgroundColor=bg, borderRadius="12", padding="10", gap="4")
    o.view(i, i + 1, flexDirection="row", alignItems="center", height="32")
    _page_arrow(o, i + 1, i + 2, i + 3, "cell:chevron-left", bg, color)
    o.text(i + 1, i + 4, f"{_MONTHS[mm - 1]} {yy}", color, size, True)
    o.styles(i + 4, flex="1", textAlign="center")
    _page_arrow(o, i + 1, i + 6, i + 7, "cell:chevron-right", bg, color)
    o.view(i, i + 8, flexDirection="row")
    for d, nm in enumerate(["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]):
        o.text(i + 8, i + 20 + d * 2, nm, muted, size - 3, False)
        o.styles(i + 20 + d * 2, flex="1", textAlign="center")
    lead = _cal.weekday(yy, mm, 1)
    days = _cal.monthrange(yy, mm)[1]
    row, wk, cell = i + 40, 0, 0
    for q in range(lead + days):
        if cell % 7 == 0:
            row = i + 40 + wk
            wk += 1
            o.view(i, row, flexDirection="row", height="32")
        if q < lead:
            o.view(row, i + 60 + q, flex="1")
        else:
            d = q - lead + 1
            k = i + 100 + d * 4
            if range_ is None:
                on = d == vd and mm == vm and yy == vy
                o.view(row, k, flex="1", justifyContent="center", alignItems="center", borderRadius="16")
                if on:
                    o.style(k, "backgroundColor", accent)
                o.text(k, k + 1, str(d), on_accent if on else color, size - 1, on)
            else:
                range_(o, row, k, yy, mm, d)
        cell += 1
    for j in range((7 - cell % 7) % 7):
        o.view(row, i + 70 + j, flex="1")


def r_date_picker(o, par, i, x, y, w, h, value, placeholder, bg, color, muted, size):
    face = i + 900
    o.place(par, face, "view", x, y, w, h)
    if h < 0:
        o.style(face, "height", "36")
    o.styles(face, flexDirection="row", alignItems="center", backgroundColor=bg, borderRadius="8", borderWidth="1", borderColor="#48484a",
             paddingLeft="10", paddingRight="10")
    o.text(face, face + 1, value or placeholder, color if value else muted, size, False)
    o.style(face + 1, "flex", "1")
    o.icon(face, face + 3, "cell:calendar", 16, color)


def _step_button(o, parent, i, text, h, bg, color, size):
    o.view(parent, i, width=h, height=h, backgroundColor=bg, borderRadius="8", justifyContent="center", alignItems="center")
    o.text(i, i + 100, text, color, size + 2, False)


def _time_box(o, parent, i, text, h, bg, color, size):
    o.view(parent, i, width=h + 8, height=h, borderRadius="8", backgroundColor=bg, justifyContent="center", alignItems="center")
    o.text(i, i + 1, text, color, size + 2, True)


def r_time_field(o, par, i, x, y, w, h, value, bg, color, size):
    hh = h if h > 0 else 36.0
    hr, _, mi = str(value).partition(":")
    try:
        hr, mi = int(hr.strip()) % 24, int(mi.strip()) % 60
    except ValueError:
        hr, mi = 0, 0
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="4")
    _step_button(o, i, i + 1, "−", hh, bg, color, size)
    _time_box(o, i, i + 10, f"{hr:02d}", hh, bg, color, size)
    _step_button(o, i, i + 3, "+", hh, bg, color, size)
    o.text(i, i + 20, ":", color, size + 4, True)
    _step_button(o, i, i + 5, "−", hh, bg, color, size)
    _time_box(o, i, i + 30, f"{mi:02d}", hh, bg, color, size)
    _step_button(o, i, i + 7, "+", hh, bg, color, size)
    for b in (1, 3, 5, 7):
        o.style(i + b, "width", hh * 0.8)


def r_avatar(o, par, i, x, y, w, h, name, bg, color):
    d = w if w > 0 else 40.0
    o.place(par, i, "view", x, y, d, d)
    o.styles(i, borderRadius=d / 2, backgroundColor=bg, justifyContent="center", alignItems="center")
    o.text(i, i + 1, initials(name), color, d * 0.4, True)


def r_chip(o, par, i, x, y, w, h, text, on, bg, on_bg, color, on_color, size):
    hh = h if h > 0 else 30.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "30")
    o.styles(i, borderRadius=hh / 2, paddingLeft="12", paddingRight="12", justifyContent="center", alignItems="center",
             backgroundColor=on_bg if on else bg)
    o.text(i, i + 1, text, on_color if on else color, size - 1, on)


def alert_colour(kind):
    return {"success": "#30d158", "warning": "#ff9f0a", "error": "#ff453a"}.get(kind, "#0a84ff")


def r_alert(o, par, i, x, y, w, h, kind, title, message, color, size):
    c = alert_colour(kind)
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", gap="10", padding="12", borderRadius="10", borderWidth="1", borderColor=c, backgroundColor=f"{c}26")
    o.icon(i, i + 1, "cell:check" if kind == "success" else ("cell:info" if kind == "info" else "cell:alert"), 18, c)
    o.view(i, i + 2, flex="1", gap="2")
    o.text(i + 2, i + 3, title, color, size, True)
    if message:
        o.text(i + 2, i + 5, message, color, size - 1, False)


def r_rating(o, par, i, x, y, w, h, value, count, accent, muted, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="2")
    for k in range(min(count, 20)):
        b = i + 10 + k * 10
        o.view(i, b, width=size + 6, height=size + 6, justifyContent="center", alignItems="center")
        o.icon(b, b + 1, "cell:star", size, accent if k < value else muted)


def r_breadcrumb(o, par, i, x, y, w, h, items, color, muted, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="6")
    parts = str(items).split("\n")
    for k, part in enumerate(parts):
        b = i + 10 + k * 10
        last = k + 1 == len(parts)
        o.view(i, b, justifyContent="center")
        o.text(b, b + 1, item_text(part), color if last else muted, size, last)
        if not last:
            o.icon(i, b + 5, "cell:chevron-right", 12, muted)


def r_steps(o, par, i, x, y, w, h, items, current, accent, on_accent, muted, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="8")
    parts = str(items).split("\n")
    for k, part in enumerate(parts):
        b = i + 10 + k * 10
        done, now = k < current, k == current
        o.view(i, b, flexDirection="row", alignItems="center", gap="6")
        o.view(b, b + 1, width="24", height="24", borderRadius="12", justifyContent="center", alignItems="center")
        if done or now:
            o.style(b + 1, "backgroundColor", accent)
        else:
            o.styles(b + 1, borderWidth="1", borderColor=muted)
        if done:
            o.icon(b + 1, b + 2, "cell:check", 14, on_accent)
        else:
            o.text(b + 1, b + 2, str(k + 1), on_accent if now else muted, size - 2, True)
        o.text(b, b + 4, item_text(part), color if done or now else muted, size - 1, now)
        if k + 1 < len(parts):
            o.view(i, b + 6, flex="1", minWidth="12", height="2", backgroundColor=accent if done else muted)


def r_spinner(o, par, i, x, y, w, h, color):
    o.place(par, i, "spinner", x, y, w, h)
    o.style(i, "tintColor", color)


def _recipe1(n, prop, o, w, h):
    """Builds a batch-1b control's elements as bloodgen's view_more line calls its recipe. False: not one."""
    t = n.get("type")
    th = _theme()
    fg, field, muted, raised, acc = th["fg"], th["field"], th["muted"], th["raised"], th["acc"]
    size = float(prop(n, "font_size") or 13)
    s = lambda k: "" if prop(n, k) is None else str(prop(n, k))     # noqa: E731
    iv = lambda k, d=0: int(prop(n, k)) if prop(n, k) is not None else d   # noqa: E731
    fill = s("color") or field
    at = (1, 1000, 0.0, 0.0, w, h)
    if t == "Image":
        r_picture(o, *at, s("src"), s("fit") or "cover", float(prop(n, "radius") or 0))
    elif t == "Link":
        r_link(o, *at, s("caption"), s("text_color") or "#0066cc", size)
    elif t == "Avatar":
        r_avatar(o, *at, s("caption"), s("color") or "#0066cc", s("text_color") or "#ffffff")
    elif t == "Chip":
        r_chip(o, *at, s("caption"), bool(prop(n, "checked")), raised, s("accent") or acc, fg, "#ffffff", size)
    elif t == "TextArea":
        r_text_area(o, *at, s("value"), s("placeholder"), fill, fg, size)
    elif t == "Password":
        r_input(o, *at, s("value"), s("placeholder"), fill, fg, size, secure=True)
    elif t == "SearchBox":
        r_search(o, *at, s("value"), s("placeholder"), fill, fg, muted, size)
    elif t == "Rating":
        r_rating(o, *at, iv("value", 3), iv("count", 5), s("accent") or "#ffcc00", muted, 20.0)
    elif t == "Calendar":
        r_calendar(o, *at, s("value"), "", raised, fg, muted, "#0066cc", "#ffffff", size)
    elif t == "DatePicker":
        r_date_picker(o, *at, s("value"), s("placeholder"), field, fg, muted, size)
    elif t == "TimeField":
        r_time_field(o, *at, s("value"), field, fg, size)
    elif t == "Table":
        r_table(o, *at, _bar(prop(n, "columns")), _bar(prop(n, "rows")), iv("selected", -1), field, raised, "#0066cc", fg, muted, size)
    elif t == "TreeView":
        r_tree(o, *at, s("items"), s("expanded"), iv("selected", -1), field, "#0066cc", fg, muted, size)
    elif t == "BarChart":
        r_bar_chart(o, *at, s("values"), s("labels"), s("color") or "#0066cc", muted, size)
    elif t == "Pagination":
        r_pagination(o, *at, iv("pages", 5), iv("selected", 0), raised, "#0066cc", fg, "#ffffff", size)
    elif t == "Breadcrumb":
        r_breadcrumb(o, *at, s("items"), fg, muted, size)
    elif t == "Steps":
        r_steps(o, *at, s("items"), iv("selected", 0), "#0066cc", "#ffffff", muted, fg, size)
    elif t == "Menu":
        r_menu(o, *at, s("caption"), raised, fg, size)
    elif t == "Alert":
        r_alert(o, *at, s("kind") or "info", s("caption"), s("message"), fg, size)
    elif t == "Spinner":
        r_spinner(o, *at, s("color") or "#0066cc")
    elif t == "Toast":
        r_toast(o, 1000, s("caption"), "#e5e5ea", "#1c1c1e", size, bottom=0)
        o.styles(1000, top="0")
        o.style(1000, "justifyContent", "center")
    elif t == "Tooltip":
        r_tooltip(o, *at, s("caption"), "#3a3a3c", "#ffffff")
    elif t == "Dialog":
        r_dialog(o, 1000, w, s("caption"), s("message"), s("items"), raised, fg, muted, field, "#0066cc", "#ffffff", size, dim=False)
    else:
        return False
    return True


# ---------------------------------------------------------------------------------------------- recipes (more3.blood)

def _is_number(t):
    digits = sum(ch.isdigit() for ch in t)
    return digits > 0 and all(ch.isdigit() or ch == "." or (ch == "-" and k == 0) for k, ch in enumerate(t))


def col_title(s):
    parts = s.split(":")
    if len(parts) < 2:
        return s
    return s[:len(s) - len(parts[-1]) - 1] if _is_number(parts[-1].strip()) else s


def col_weight(s):
    parts = s.split(":")
    if len(parts) < 2:
        return 1.0
    try:
        w = float(parts[-1].strip())
    except ValueError:
        w = 1.0
    return w if w > 0 else 1.0


def _tick_box(o, parent, i, state, accent, border):
    o.view(parent, i, width="20", height="20", borderRadius="5", justifyContent="center", alignItems="center")
    if state == 0:
        o.styles(i, borderWidth="2", borderColor=border)
    else:
        o.style(i, "backgroundColor", accent)
        o.icon(i, i + 1, "cell:check" if state == 1 else "cell:minus", 14, "#ffffff")


def _count_marked(lst):
    return sum(1 for q in str(lst).split(",") if q.strip())


def r_data_table(o, par, i, x, y, w, h, columns, rows, sort, desc, selected, checks, checked, empty, bg, head_bg, stripe, sel_bg,
                 accent, color, muted, size):
    heads = str(columns).split("\t")[:8]
    lines = [] if not rows else str(rows).split("\n")
    nr = min(len(lines), 44)
    marked = _count_marked(checked)
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="10")
    o.view(i, i + 1, flexDirection="row", alignItems="center", height="36", gap="8", paddingLeft="10", paddingRight="10",
           backgroundColor=head_bg, borderRadius="10")
    if checks:
        _tick_box(o, i + 1, i + 2, 1 if lines and marked >= len(lines) else (2 if marked > 0 else 0), accent, muted)
    for c, hd in enumerate(heads):
        k = i + 10 + c * 6
        on = sort == c
        o.view(i + 1, k, flex=col_weight(hd), flexDirection="row", alignItems="center", gap="4", height="36")
        o.text(k, k + 1, col_title(hd), color if on else muted, size - 1, True)
        if on:
            o.icon(k, k + 3, "cell:chevron-down" if desc else "cell:chevron-up", 12, color)
    body = i + 60
    o.create(body, "scroll")
    if h >= 0:
        o.style(body, "flex", "1")
    else:
        o.style(body, "height", 60 if nr == 0 else min(nr, 8) * 34)
    o.add(i, body)
    if nr == 0:
        o.view(body, i + 64, height="60", justifyContent="center", alignItems="center")
        o.text(i + 64, i + 61, empty, muted, size, False)
    for r_ in range(nr):
        k = i + 100 + r_ * 20
        o.view(body, k, flexDirection="row", alignItems="center", height="34", gap="8", paddingLeft="10", paddingRight="10")
        if r_ == selected:
            o.style(k, "backgroundColor", sel_bg)
        elif r_ % 2 == 1:
            o.style(k, "backgroundColor", stripe)
        if checks:
            _tick_box(o, k, k + 1, 1 if _is_expanded(checked, r_) else 0, accent, muted)
        cells = lines[r_].split("\t")
        for c, hd in enumerate(heads):
            o.text(k, k + 4 + c * 2, cells[c] if c < len(cells) else "", color, size, False)
            o.style(k + 4 + c * 2, "flex", col_weight(hd))
    o.view(i, i + 92, flexDirection="row", paddingLeft="10", paddingRight="10", paddingTop="6", paddingBottom="8")
    count = f"Showing {nr} of {len(lines)} rows" if len(lines) > nr else ("1 row" if len(lines) == 1 else f"{len(lines)} rows")
    o.text(i + 92, i + 90, f"{count} · {marked} selected" if checks and marked > 0 else count, muted, size - 2, False)


def r_tree_table(o, par, i, x, y, w, h, columns, items, expanded, selected, bg, head_bg, sel_bg, color, muted, size):
    heads = str(columns).split("\t")[:4]
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="10")
    o.view(i, i + 1, flexDirection="row", alignItems="center", height="34", paddingLeft="10", paddingRight="10", backgroundColor=head_bg,
           borderRadius="10")
    for c, hd in enumerate(heads):
        o.text(i + 1, i + 10 + c * 2, col_title(hd), muted, size - 1, True)
        o.style(i + 10 + c * 2, "flex", col_weight(hd))
    body = i + 30
    o.create(body, "scroll")
    o.style(body, "flex" if h >= 0 else "height", "1" if h >= 0 else "240")
    o.add(i, body)
    lines = str(items).split("\n")[:74]
    hide = -1
    for q, ln in enumerate(lines):
        d = _depth(ln)
        if hide >= 0 and d > hide:
            continue
        hide = -1
        kids = q + 1 < len(lines) and _depth(lines[q + 1]) > d
        opened = kids and _is_expanded(expanded, q)
        if kids and not opened:
            hide = d
        k = i + 100 + q * 12
        o.view(body, k, flexDirection="row", alignItems="center", height="32", paddingLeft="10", paddingRight="10")
        if q == selected:
            o.style(k, "backgroundColor", sel_bg)
        cells = ln.strip().split("\t")
        o.view(k, k + 1, flex=col_weight(heads[0]) if heads else 1, flexDirection="row", alignItems="center", gap="4", paddingLeft=d * 16)
        if kids:
            o.view(k + 1, k + 3, width="22", height="28", justifyContent="center", alignItems="center")
            o.icon(k + 3, k + 2, "cell:chevron-down" if opened else "cell:chevron-right", 14, muted)
        else:
            o.view(k + 1, k + 3, width="22")
        o.text(k + 1, k + 4, cells[0] if cells else "", color, size, kids)
        for c in range(1, len(heads)):
            t = k + 6 + (c - 1) * 2
            o.text(k, t, cells[c] if c < len(cells) else "", muted, size, False)
            o.style(t, "flex", col_weight(heads[c]))


def r_list_view(o, par, i, x, y, w, h, items, selected, bg, line, sel_bg, accent, color, muted, size):
    o.place(par, i, "scroll" if h > 0 else "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="12")
    lines = str(items).split("\n")[:70]
    n = len(lines)
    for q, ln in enumerate(lines):
        k = i + 10 + q * 14
        if ln.startswith("#"):
            o.view(i, k, paddingLeft="16", paddingTop="10" if q == 0 else "18", paddingBottom="6")
            o.text(k, k + 4, ln[1:], muted, size - 2, True)
            continue
        f = ln.split("\t")
        lead = f[0] if len(f) > 1 else ""
        title = f[1] if len(f) > 1 else f[0]
        sub = f[2] if len(f) > 2 else ""
        value = f[3] if len(f) > 3 else ""
        o.view(i, k, flexDirection="row", alignItems="center", gap="12", height="58" if sub else "46", paddingLeft="14", paddingRight="10")
        if q == selected:
            o.style(k, "backgroundColor", sel_bg)
        if lead.startswith("cell:"):
            o.view(k, k + 1, width="30", height="30", borderRadius="8", backgroundColor=accent, justifyContent="center", alignItems="center")
            o.icon(k + 1, k + 2, lead, 18, "#ffffff")
        elif lead.startswith("@"):
            r_avatar(o, k, k + 1, -1, -1, 36, 36, lead[1:], accent, "#ffffff")
        elif lead:
            r_picture(o, k, k + 1, -1, -1, 36, 36, lead, "cover", 18)
        o.view(k, k + 4, flex="1", gap="2")
        o.text(k + 4, k + 5, title, color, size + 1, False)
        if sub:
            o.text(k + 4, k + 7, sub, muted, size - 1, False)
        if value:
            o.text(k, k + 9, value, muted, size, False)
        o.icon(k, k + 11, "cell:chevron-right", 16, muted)
        if q + 1 < n and not lines[q + 1].startswith("#"):
            o.view(i, k + 12, height="1", marginLeft="56" if lead else "14", backgroundColor=line)


def r_split_view(o, par, i, x, y, w, h, left_w, left_bg, right_bg, line):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", borderRadius="10")
    o.view(i, i + 1, width=left_w, backgroundColor=left_bg, borderRadius="10")
    o.view(i, i + 2, width="1", backgroundColor=line)
    o.view(i, i + 3, flex="1", backgroundColor=right_bg, borderRadius="10")


def r_content_card(o, par, i, x, y, w, h, title, subtitle, media, body, actions, bg, raised, color, muted, accent, on_accent, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="14", paddingBottom="12", gap="8")
    if media:
        r_picture(o, i, i + 1, -1, -1, -1, 140, media, "cover", 14)
    o.view(i, i + 2, paddingLeft="14", paddingRight="14", paddingTop="4" if media else "14", gap="2")
    o.text(i + 2, i + 3, title, color, size + 3, True)
    if subtitle:
        o.text(i + 2, i + 5, subtitle, muted, size - 1, False)
    if body:
        o.view(i, i + 7, paddingLeft="14", paddingRight="14")
        o.text(i + 7, i + 80, body, color, size, False)
    if not actions:
        return
    o.view(i, i + 9, flexDirection="row", justifyContent="flex-end", gap="8", paddingLeft="14", paddingRight="14", marginTop="4")
    parts = str(actions).split("\n")
    for k in range(min(len(parts), 8)):
        b = i + 10 + k * 10
        main = k + 1 == len(parts)
        o.view(i + 9, b, height="34", paddingLeft="14", paddingRight="14", borderRadius="8", justifyContent="center", alignItems="center",
               backgroundColor=accent if main else raised)
        o.text(b, b + 1, parts[k], on_accent if main else color, 14, main)


def r_hero(o, par, i, x, y, w, h, title, text, button, picture, bg, color, accent, on_accent, size):
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "minHeight", "190")
    o.styles(i, backgroundColor=bg, borderRadius="16", padding="20", gap="8", justifyContent="flex-end")
    if picture:
        o.create(i + 1, "image")
        o.prop(i + 1, "src", picture)
        o.prop(i + 1, "resizeMode", "cover")
        o.styles(i + 1, left="0", top="0", right="0", bottom="0", position="absolute", borderRadius="16")
        o.add(i, i + 1)
        o.view(i, i + 2, left="0", top="0", right="0", bottom="0", position="absolute", borderRadius="16", backgroundColor="#00000073")
    o.text(i, i + 3, title, color, size + 13, True)
    if text:
        o.text(i, i + 5, text, color, size + 1, False)
    if not button:
        return
    o.view(i, i + 7, alignSelf="flex-start", height="38", paddingLeft="18", paddingRight="18", marginTop="6", borderRadius="19",
           justifyContent="center", backgroundColor=accent)
    o.text(i + 7, i + 8, button, on_accent, 14, True)


def r_date_range(o, par, i, x, y, w, h, value, month, bg, color, muted, accent, on_accent, size):
    a, _, b = str(value).partition("..")
    a, b = a.strip(), b.strip()
    band = mix_colour(accent, bg, 0.3)

    def day(o, row, k, yy, mm, d):
        ds = f"{yy}-{mm:02d}-{d:02d}"
        end = ds in (a, b) and ds != ""
        inside = a != "" and b != "" and a < ds < b
        o.view(row, k, flex="1", justifyContent="center", alignItems="center")
        if end:
            o.styles(k, backgroundColor=accent, borderRadius="16")
        elif inside:
            o.style(k, "backgroundColor", band)
        o.text(k, k + 1, str(d), on_accent if end else color, size - 1, end)
    r_calendar(o, par, i, x, y, w, h, a, month if len(month) >= 7 else a, bg, color, muted, accent, on_accent, size, range_=day)
    words = "Pick the first day" if not a else (f"{a} – pick the last day" if not b else f"{a} – {b}")
    o.text(i, i + 90, words, muted, size - 2, False)
    o.style(i + 90, "textAlign", "center")


def _chart_rows(series):
    return [_numbers(ln) for ln in str(series).split("\n") if ln.strip()]


def _grid(grid):
    return [f"{grid} 1 0,{_p10k(0.04 + 0.92 * g / 4.0)} 10000,{_p10k(0.04 + 0.92 * g / 4.0)}" for g in range(5)]


def _chart_labels(o, parent, i, labels, muted, size):
    o.view(parent, i, flexDirection="row", justifyContent="space-between")
    for k, nm in enumerate(str(labels).split("\n")[:60]):
        if nm:
            o.text(i, i + 1 + k * 2, nm, muted, size - 2, False)


def _chart_legend(o, parent, i, names, colors, color, size):
    if not names:
        return
    o.view(parent, i, flexDirection="row", flexWrap="wrap", gap="12")
    for k, nm in enumerate(str(names).split("\n")[:8]):
        b = i + 1 + k * 6
        o.view(i, b, flexDirection="row", alignItems="center", gap="6")
        o.view(b, b + 1, width="10", height="10", borderRadius="5", backgroundColor=chart_colour(colors, k))
        o.text(b, b + 2, nm, color, size - 1, False)


def r_area_chart(o, par, i, x, y, w, h, series, labels, colors, bg, grid, muted, size):
    rows = _chart_rows(series)
    lo = min([0.0] + [v for r in rows for v in r])
    hi = max([0.0] + [v for r in rows for v in r])
    if hi == lo:
        hi = lo + 1.0
    paint = _grid(grid)
    base = 0.04 + 0.92 * (1.0 - (0.0 - lo) / (hi - lo))
    cols = int(w / 2.0) + 2 if w > 0 else 300
    for si, r in enumerate(rows):
        if len(r) < 2:
            continue
        fill = mix_colour(chart_colour(colors, si), bg, 0.35)
        n = len(r)
        for j in range(cols):
            px = j / (cols - 1)
            pos = px * (n - 1)
            i0 = int(pos)
            i1 = i0 + 1 if i0 + 1 < n else i0
            t = pos - i0
            v = r[i0] * (1 - t) + r[i1] * t
            py = 0.04 + 0.92 * (1.0 - (v - lo) / (hi - lo))
            paint.append(f"{fill} 3 {_p10k(px)},{_p10k(py)} {_p10k(px)},{_p10k(base)}")
    for si, r in enumerate(rows):
        if len(r) < 2:
            continue
        paint.append(f"{chart_colour(colors, si)} 2.5 " + " ".join(
            f"{_p10k(k / (len(r) - 1))},{_p10k(0.04 + 0.92 * (1.0 - (v - lo) / (hi - lo)))}" for k, v in enumerate(r)))
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "180")
    o.style(i, "gap", "4")
    o.create(i + 1, "plot")
    o.style(i + 1, "flex", "1")
    o.prop(i + 1, "$$paint", "|".join(paint))
    o.add(i, i + 1)
    _chart_labels(o, i, i + 10, labels, muted, size)


def r_scatter_chart(o, par, i, x, y, w, h, series, names, colors, grid, color, size):
    pts = []
    for ln in str(series).split("\n"):
        if not ln.strip():
            continue
        row = []
        for pt in ln.strip().split(" "):
            xy = pt.split(",")
            if len(xy) == 2:
                row.append((_n(xy[0]), _n(xy[1])))
        pts.append(row)
    allp = [q for r in pts for q in r]
    x0, x1 = (min(q[0] for q in allp), max(q[0] for q in allp)) if allp else (0.0, 0.0)
    y0, y1 = (min(q[1] for q in allp), max(q[1] for q in allp)) if allp else (0.0, 0.0)
    x1 = x0 + 1 if x1 == x0 else x1
    y1 = y0 + 1 if y1 == y0 else y1
    paint = _grid(grid)
    for si, r in enumerate(pts):
        c = chart_colour(colors, si)
        for a, b in r:
            px = 0.03 + 0.94 * (a - x0) / (x1 - x0)
            py = 0.04 + 0.92 * (1.0 - (b - y0) / (y1 - y0))
            paint.append(f"{c} 6 {_p10k(px - 0.007)},{_p10k(py)} {_p10k(px + 0.007)},{_p10k(py)}")
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "200")
    o.style(i, "gap", "6")
    o.create(i + 1, "plot")
    o.style(i + 1, "flex", "1")
    o.prop(i + 1, "$$paint", "|".join(paint))
    o.add(i, i + 1)
    _chart_legend(o, i, i + 10, names, colors, color, size)


def r_pie_chart(o, par, i, x, y, w, h, values, labels, colors, color, muted, size):
    import math
    vs = _numbers(values)
    total = sum(vs)
    d = h if h > 0 else 140.0
    radius = 0.47
    rings = int(d * radius / 2.0) + 1
    paint, at = [], 0.0
    for k, v in enumerate(vs):
        if total <= 0:
            break
        share = v / total
        for ri in range(rings):
            rad = radius * (ri + 0.5) / rings
            steps = int(share * 6.283185307 * rad * d / 3.0) + 2
            paint.append(f"{chart_colour(colors, k)} 3 " + " ".join(
                f"{_p10k(0.5 + rad * math.sin((at + share * q / steps) * 6.283185307))},"
                f"{_p10k(0.5 - rad * math.cos((at + share * q / steps) * 6.283185307))}" for q in range(steps + 1)))
        at += share
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="16")
    o.create(i + 1, "plot")
    o.styles(i + 1, width=d, height=d)
    o.prop(i + 1, "$$paint", "|".join(paint))
    o.add(i, i + 1)
    o.view(i, i + 2, gap="6", flex="1")
    names = str(labels).split("\n")
    for k in range(min(len(vs), 60)):
        b = i + 10 + k * 10
        pct = int(vs[k] / total * 100.0 + 0.5) if total > 0 else 0
        _legend_row(o, i + 2, b, chart_colour(colors, k), names[k] if k < len(names) else "", f"{pct}%", color, muted, size)
        o.style(b + 1, "borderRadius", "2")


def r_multi_bar_chart(o, par, i, x, y, w, h, series, labels, names, stacked, colors, color, muted, size):
    rows = _chart_rows(series)[:8]
    ns = len(rows)
    ng = min(max([0] + [len(r) for r in rows]), 70)
    top = 0.0
    for g in range(ng):
        vals = [r[g] if g < len(r) else 0.0 for r in rows]
        top = max(top, sum(vals) if stacked else max([0.0] + vals))
    hh = h if h > 0 else 200.0
    room = hh - (64.0 if names else 40.0)
    groups = str(labels).split("\n")
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "200")
    o.style(i, "gap", "6")
    o.view(i, i + 1, flex="1", flexDirection="row", alignItems="flex-end", gap="8")
    for g in range(ng):
        k = i + 10 + g * 12
        o.view(i + 1, k, flex="1", alignItems="center", gap="4")
        o.view(k, k + 1, width="70%" if stacked else "100%", flexDirection="column" if stacked else "row")
        if not stacked:
            o.styles(k + 1, alignItems="flex-end", gap="2")
        for j in range(ns):
            s = ns - 1 - j if stacked else j
            v = rows[s][g] if g < len(rows[s]) else 0.0
            px = v / top * room if top > 0 else 0.0
            b = k + 2 + s
            o.view(k + 1, b, height=px + (0.0 if stacked else 1.0), backgroundColor=chart_colour(colors, s))
            if not stacked:
                o.styles(b, flex="1", borderRadius="3")
        o.text(k, k + 10, groups[g] if g < len(groups) else "", muted, size - 2, False)
    _chart_legend(o, i, i + 900, names, colors, color, size)


def r_sparkline(o, par, i, x, y, w, h, values, color):
    vs = _numbers(values)
    lo, hi = (min(vs), max(vs)) if vs else (0.0, 0.0)
    if hi == lo:
        hi = lo + 1.0
    paint = f"{color} 2"
    lx, ly = 0.0, 0.5
    for k, v in enumerate(vs):
        lx = 0.03 + 0.94 * k / (len(vs) - 1) if len(vs) > 1 else 0.5
        ly = 0.12 + 0.76 * (1.0 - (v - lo) / (hi - lo))
        paint += f" {_p10k(lx)},{_p10k(ly)}"
    if vs:
        paint += f"|{color} 5 {_p10k(lx - 0.02)},{_p10k(ly)} {_p10k(lx + 0.01)},{_p10k(ly)}"
    o.place(par, i, "plot", x, y, w if w > 0 else 100.0, h if h > 0 else 28.0)
    o.prop(i, "$$paint", paint)


_EMOJI_NAMES = ["Smileys", "People", "Nature", "Food", "Travel", "Objects", "Symbols"]
_EMOJI = [
    '😀 grinning|😃 smiley|😄 smile|😁 grin|😆 laughing|😅 sweat smile|🤣 rofl|😂 joy tears|🙂 slight smile|🙃 upside down|😉 wink|😊 blush|😇 innocent halo|🥰 smiling hearts|😍 heart eyes|🤩 star struck|😘 kiss|😋 yum|😛 tongue|😜 wink tongue|🤪 zany|🤑 money mouth|🤗 hug|🤭 hand over mouth|🤫 shush|🤔 thinking|🤐 zipper mouth|😐 neutral|😑 expressionless|😶 no mouth|😏 smirk|😒 unamused|🙄 eye roll|😬 grimace|😌 relieved|😔 pensive|😴 sleeping|😷 mask|🤒 sick thermometer|🤢 nauseated|🤧 sneeze|🥵 hot|🥶 cold|🤯 mind blown|🤠 cowboy|🥳 party|😎 cool sunglasses|🤓 nerd|😕 confused|😟 worried|😮 open mouth|😳 flushed|🥺 pleading|😢 cry|😭 sob|😱 scream|😡 angry rage|😈 devil|💀 skull|💩 poo|👻 ghost|👽 alien|🤖 robot',
    '👋 wave hello|✋ raised hand|🖖 vulcan|👌 ok hand|✌️ victory peace|🤞 crossed fingers|🤟 love you|🤘 rock on|🤙 call me|👈 point left|👉 point right|👆 point up|👇 point down|👍 thumbs up yes|👎 thumbs down no|✊ fist|👊 punch|👏 clap|🙌 raised hands|🤝 handshake|🙏 pray thanks please|💪 muscle strong|👀 eyes look|🧠 brain|👶 baby|🧒 child|👩 woman|👨 man|🧓 older person|💃 dancer|🕺 dancing man|🏃 runner|🚶 walking',
    '🐶 dog|🐱 cat|🐭 mouse|🐹 hamster|🐰 rabbit bunny|🦊 fox|🐻 bear|🐼 panda|🐨 koala|🐯 tiger|🦁 lion|🐮 cow|🐷 pig|🐸 frog|🐵 monkey|🐔 chicken|🐧 penguin|🐦 bird|🦆 duck|🦉 owl|🐴 horse|🦄 unicorn|🐝 bee|🦋 butterfly|🐢 turtle|🐍 snake|🐙 octopus|🐬 dolphin|🐳 whale|🐘 elephant|🌸 cherry blossom flower|🌻 sunflower|🌲 tree|🌵 cactus|🍀 clover luck|🍁 maple leaf',
    '🍎 apple|🍐 pear|🍊 orange|🍋 lemon|🍌 banana|🍉 watermelon|🍇 grapes|🍓 strawberry|🍒 cherries|🍑 peach|🥭 mango|🍍 pineapple|🥥 coconut|🥝 kiwi|🍅 tomato|🥑 avocado|🥕 carrot|🌽 corn|🌶️ hot pepper chili|🥔 potato|🍞 bread|🧀 cheese|🥚 egg|🍳 cooking|🥞 pancakes|🍔 burger|🍟 fries|🍕 pizza|🌮 taco|🍣 sushi|🍜 noodles ramen|🍛 curry rice|🍩 doughnut|🍪 cookie|🎂 birthday cake|🍫 chocolate|🍦 ice cream|☕ coffee|🍵 tea|🍺 beer',
    '🚗 car|🚕 taxi|🚌 bus|🚑 ambulance|🚒 fire engine|🚓 police car|🚚 truck|🚲 bicycle bike|🛵 scooter|🚂 train|✈️ airplane plane|🚀 rocket|🚁 helicopter|⛵ sailboat|🚢 ship|🏠 house home|🏢 office building|🏥 hospital|🏫 school|🗽 statue of liberty|🏖️ beach|🏔️ mountain|🌋 volcano|🌍 globe earth world|🌙 moon night|☀️ sun|⭐ star|🌈 rainbow|☔ umbrella rain|⚡ lightning|❄️ snowflake|🔥 fire',
    '⚽ soccer football|🏀 basketball|🏈 american football|⚾ baseball|🎾 tennis|🏏 cricket|🎮 video game|🎲 dice|🎯 target dart|🎸 guitar|🎹 piano|🎧 headphones|🎤 microphone|🎬 movie clapper|📷 camera|📱 phone mobile|💻 laptop|⌨️ keyboard|🖨️ printer|💡 light bulb idea|🔋 battery|📦 package box|✉️ envelope mail|📅 calendar date|📌 pin|📎 paperclip|✂️ scissors|🔒 lock|🔑 key|🔨 hammer|🔧 wrench|⚙️ gear settings|💰 money bag|💳 credit card|🎁 gift present|🎈 balloon|🎉 party popper tada',
    '❤️ red heart love|🧡 orange heart|💛 yellow heart|💚 green heart|💙 blue heart|💜 purple heart|🖤 black heart|💔 broken heart|💯 hundred|✅ check done|❌ cross no|❓ question|❗ exclamation|⚠️ warning|🚫 prohibited|♻️ recycle|✨ sparkles|💤 zzz sleep|💬 speech bubble|🔔 bell|🎵 music note|➕ plus|➖ minus|➗ divide|🔴 red circle|🟢 green circle|🔵 blue circle|⬆️ up arrow|⬇️ down arrow|➡️ right arrow|⬅️ left arrow|🔄 repeat|🆕 new|🆗 ok|🏁 chequered flag',
]


def r_emoji_picker(o, par, i, x, y, w, h, category, query, bg, field, accent, color, muted, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="12", padding="8", gap="8")
    o.view(i, i + 1, flexDirection="row", gap="2")
    for c in range(7):
        k = i + 10 + c * 4
        o.view(i + 1, k, flex="1", height="34", borderRadius="8", justifyContent="center", alignItems="center")
        if not query and c == category:
            o.style(k, "backgroundColor", field)
        o.text(k, k + 1, _EMOJI[c].split(" ")[0], color, 18, False)
    r_search(o, i, i + 50, -1, -1, -1, 34, query, "Search emoji", field, color, muted, size)
    o.text(i, i + 58, "Results" if query else (_EMOJI_NAMES[category] if 0 <= category < 7 else ""), muted, size - 2, True)
    grid = i + 60
    o.create(grid, "scroll")
    o.style(grid, "flex" if h >= 0 else "height", "1" if h >= 0 else "220")
    o.cstyle(grid, "flexDirection", "row")
    o.cstyle(grid, "flexWrap", "wrap")
    o.cstyle(grid, "gap", "2")
    o.add(i, grid)
    cat = _EMOJI[category if 0 <= category < 7 else 0].split("|")
    for g, e in enumerate([c.split(" ")[0] for c in cat][:60]):
        k = i + 100 + g * 3
        o.view(grid, k, width="40", height="40", borderRadius="8", justifyContent="center", alignItems="center")
        o.text(k, k + 1, e, color, 24, False)


def r_title_bar(o, par, i, x, y, w, h, icon, title, bg, color, muted, size):
    hh = h if h > 0 else 38.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "38")
    o.styles(i, flexDirection="row", alignItems="center", gap="8", paddingLeft="10", backgroundColor=bg)
    if icon:
        o.icon(i, i + 1, icon, 16, color)
    o.text(i, i + 2, title, color, size, True)
    o.style(i + 2, "flex", "1")
    for k, ic in enumerate(["cell:minus", "cell:maximize", "cell:close"]):
        b = i + 10 + k * 10
        o.view(i, b, width="44", height=hh, justifyContent="center", alignItems="center")
        o.icon(b, b + 1, ic, 14, muted)


def _menu_label(line):
    t = line.strip()
    s = t.split("\t")[0].strip()
    return s[1:] if s.startswith("~") else s


def _menu_shortcut(line):
    t = line.strip()
    return t.split("\t", 1)[1].strip() if "\t" in t else ""


def r_menu_bar(o, par, i, x, y, w, h, menus, open_, bg, color, accent, size):
    hh = h if h > 0 else 34.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "34")
    o.styles(i, flexDirection="row", alignItems="center", paddingLeft="4", backgroundColor=bg)
    n = 0
    for ln in str(menus).replace("\r", "").split("\n")[:110]:
        if _depth(ln) != 0 or not ln.strip():
            continue
        if n >= 10:
            break
        k = i + 10 + n * 4
        o.view(i, k, width=len(_menu_label(ln)) * size * 0.62 + 22, height=hh - 6, borderRadius="6", justifyContent="center",
               alignItems="center")
        if n == open_:
            o.style(k, "backgroundColor", accent)
        o.text(k, k + 1, _menu_label(ln), color, size, False)
        n += 1


def r_menu_panel(o, i, panel, x, y, menus, head, bg, line, color, muted, size):
    ls = str(menus).replace("\r", "").split("\n")
    frm = 0 if head < 0 else head + 1
    d = 0 if head < 0 else _depth(ls[head]) + 1
    rows, widest, tall = [], 120.0, 8.0
    for q in range(frm, min(len(ls), 110)):
        dq = _depth(ls[q])
        if head >= 0 and dq < d:
            break
        if dq != d:
            continue
        rows.append(q)
        tall += 9.0 if ls[q].strip() == "-" else 32.0
        widest = max(widest, (len(_menu_label(ls[q])) + len(_menu_shortcut(ls[q]))) * size * 0.62 + 70.0)
    o.place(1, panel, "view", x, y, widest, tall)
    o.styles(panel, backgroundColor=bg, borderRadius="8", borderWidth="1", borderColor=line, padding="4")
    for q in rows:
        k = i + 100 + q * 8
        if ls[q].strip() == "-":
            o.view(panel, k, height="1", marginTop="4", marginBottom="4", backgroundColor=line)
            continue
        off = ls[q].strip().startswith("~")
        o.view(panel, k, height="32", flexDirection="row", alignItems="center", gap="10", paddingLeft="10", paddingRight="8", borderRadius="6")
        o.text(k, k + 1, _menu_label(ls[q]), muted if off else color, size, False)
        o.style(k + 1, "flex", "1")
        sc = _menu_shortcut(ls[q])
        if sc:
            o.text(k, k + 3, sc, muted, size - 1, False)
        if q + 1 < len(ls) and _depth(ls[q + 1]) > _depth(ls[q]):
            o.icon(k, k + 5, "cell:chevron-right", 14, muted)
    return widest


def r_split_button(o, par, i, x, y, w, h, caption, bg, line, color, size):
    hh = h if h > 0 else 36.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "36")
    o.styles(i, flexDirection="row", alignItems="center", backgroundColor=bg, borderRadius="8")
    o.view(i, i + 1, height=hh, paddingLeft="16", paddingRight="12", justifyContent="center", alignItems="center")
    if w > 0:
        o.style(i + 1, "flex", "1")
    o.text(i + 1, i + 2, caption, color, size, False)
    o.view(i, i + 4, width="1", height=hh * 0.6, backgroundColor=line)
    o.view(i, i + 5, width="34", height=hh, justifyContent="center", alignItems="center")
    o.icon(i + 5, i + 6, "cell:chevron-down", 14, color)


def r_check3(o, par, i, x, y, w, h, caption, state, accent, border, color, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, flexDirection="row", alignItems="center", gap="10")
    _tick_box(o, i, i + 1, state, accent, border)
    o.text(i, i + 3, caption, color, size, False)


def r_busy_bar(o, par, i, x, y, w, h, phase, color, track):
    hh = h if h > 0 else 6.0
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "6")
    o.styles(i, flexDirection="row", backgroundColor=track, borderRadius=hh / 2)
    p_ = ((phase % 40) + 40) % 40
    a = p_ / 39.0 * 1.3 - 0.3
    frm, to = max(0.0, a), min(1.0, a + 0.3)
    for k, part in enumerate([frm, to - frm, 1.0 - to]):
        o.view(i, i + 1 + k, flex=part * 100.0)
        if k == 1:
            o.styles(i + 1 + k, backgroundColor=color, borderRadius=hh / 2)


def _show_amount(v, lo, hi):
    return str(int(v + 0.5)) if hi - lo >= 10 else _show_value(int(v * 100 + 0.5) / 100.0)


def r_range_slider(o, par, i, x, y, w, h, lo, hi, mn, mx, accent, color, muted, size):
    o.place(par, i, "view", x, y, w, h)
    o.style(i, "gap", "2")
    o.view(i, i + 1, flexDirection="row")
    o.text(i + 1, i + 2, f"{_show_amount(lo, mn, mx)} – {_show_amount(hi, mn, mx)}", color, size, True)
    for q in range(2):
        k = i + 10 + q * 10
        o.view(i, k, flexDirection="row", alignItems="center", gap="8", height="32")
        o.text(k, k + 4, "From" if q == 0 else "To", muted, size - 1, False)
        o.style(k + 4, "width", "40")
        o.create(k + 1, "slider")
        o.styles(k + 1, flex="1", tintColor=accent)
        o.prop(k + 1, "value", lo if q == 0 else hi)
        o.prop(k + 1, "min", mn)
        o.prop(k + 1, "max", mx)
        o.add(k, k + 1)


def status_colour(kind):
    return alert_colour(kind) if kind in ("info", "success", "warning", "error") else "#8e8e93"


def r_status_badge(o, par, i, x, y, w, h, text, kind, variant, color):
    c = status_colour(kind)
    o.place(par, i, "view", x, y, w, h)
    if h < 0:
        o.style(i, "height", "22")
    o.styles(i, flexDirection="row", alignItems="center", justifyContent="center", gap="6", paddingLeft="9", paddingRight="9", borderRadius="11")
    if variant == "solid":
        o.style(i, "backgroundColor", c)
    elif variant == "outline":
        o.styles(i, borderWidth="1", borderColor=c)
    elif variant == "dot":
        o.styles(i, borderWidth="1", borderColor="#48484a")
    else:
        o.style(i, "backgroundColor", f"{c}33")
    if variant == "dot":
        o.view(i, i + 3, width="8", height="8", borderRadius="4", backgroundColor=c)
    o.text(i, i + 1, text, "#ffffff" if variant == "solid" else (color if variant == "dot" else c), 12, True)


def r_tag_input(o, par, i, x, y, w, h, tags, draft, placeholder, bg, chip_bg, color, muted, accent, size):
    o.place(par, i, "view", x, y, w, h)
    o.styles(i, backgroundColor=bg, borderRadius="10", padding="6", gap="6")
    o.view(i, i + 1, flexDirection="row", flexWrap="wrap", gap="6")
    parts = [] if not tags else str(tags).split("\n")
    for q, tg in enumerate(parts[:140]):
        k = i + 100 + q * 6
        o.view(i + 1, k, flexDirection="row", alignItems="center", height="28", paddingLeft="10", paddingRight="2", gap="2", borderRadius="14",
               backgroundColor=chip_bg)
        o.text(k, k + 1, tg, color, size, False)
        o.view(k, k + 3, width="24", height="24", justifyContent="center", alignItems="center")
        o.icon(k + 3, k + 4, "cell:close", 12, muted)
    o.view(i, i + 2, flexDirection="row", alignItems="center", gap="6")
    o.create(i + 3, "input")
    _field_box(o, i + 3, 32, size)
    o.styles(i + 3, flex="1", color=color, fontSize=size, paddingLeft="6")
    o.prop(i + 3, "value", draft)
    o.prop(i + 3, "placeholder", placeholder)
    o.add(i + 2, i + 3)
    o.view(i + 2, i + 5, width="32", height="32", borderRadius="8", justifyContent="center", alignItems="center", backgroundColor=accent)
    o.icon(i + 5, i + 6, "cell:plus", 16, "#ffffff")


def _recipe3(n, prop, o, w, h):
    """Builds a wave-3 control's elements as bloodgen's view_more3 line calls its recipe. False: not one."""
    t = n.get("type")
    th = _theme()
    fg, field, muted, raised, acc, on = th["fg"], th["field"], th["muted"], th["raised"], th["acc"], th["on"]
    size = float(prop(n, "font_size") or 13)
    s = lambda k: "" if prop(n, k) is None else str(prop(n, k))     # noqa: E731
    iv = lambda k, d=0: int(prop(n, k)) if prop(n, k) is not None else d   # noqa: E731
    fl = lambda k, d=0.0: float(prop(n, k)) if prop(n, k) is not None else d   # noqa: E731
    soft_acc = mix_colour(acc, field, 0.35)
    at = (1, 1000, 0.0, 0.0, w, h)
    if t == "DataTable":
        r_data_table(o, *at, _bar(prop(n, "columns")), _bar(prop(n, "rows")), -1, False, iv("selected", -1), bool(prop(n, "checks")), "",
                     s("empty") or "No rows", field, raised, mix_colour(raised, field, 0.4), soft_acc, acc, fg, muted, size)
    elif t == "TreeTable":
        r_tree_table(o, *at, _bar(prop(n, "columns")), _bar(prop(n, "items")), s("expanded"), iv("selected", -1), field, raised, soft_acc,
                     fg, muted, size)
    elif t == "ListView":
        r_list_view(o, *at, _bar(prop(n, "items")), iv("selected", -1), field, raised, raised, acc, fg, muted, size)
    elif t == "SplitView":
        r_split_view(o, *at, fl("left_width", 140.0), s("left_color") or field, s("right_color") or "transparent", raised)
    elif t == "DateRange":
        r_date_range(o, *at, s("value"), "", raised, fg, muted, acc, on, size)
    elif t == "AreaChart":
        r_area_chart(o, *at, s("series"), s("labels"), s("colors"), th["bg"], raised, muted, size)
    elif t == "ScatterChart":
        r_scatter_chart(o, *at, s("series"), s("names"), s("colors"), raised, fg, size)
    elif t == "PieChart":
        r_pie_chart(o, *at, s("values"), s("labels"), s("colors"), fg, muted, size)
    elif t == "MultiBarChart":
        r_multi_bar_chart(o, *at, s("series"), s("labels"), s("names"), bool(prop(n, "stacked")), s("colors"), fg, muted, size)
    elif t == "Sparkline":
        r_sparkline(o, *at, s("values"), s("color") or "#0066cc")
    elif t == "EmojiPicker":
        r_emoji_picker(o, *at, iv("category", 0), "", raised, field, acc, fg, muted, size)
    elif t == "TitleBar":
        r_title_bar(o, *at, s("icon"), s("caption"), field, fg, muted, size)
    elif t == "MenuBar":
        r_menu_bar(o, *at, s("items"), -1, field, fg, mix_colour(acc, field, 0.45), size)
    elif t == "ContextMenu":
        r_menu_panel(o, 1000, 1050, 0.0, 0.0, s("items"), -1, raised, field, fg, muted, size)
    elif t == "SplitButton":
        r_split_button(o, *at, s("caption"), raised, field, fg, 14.0)
    elif t == "CheckBox3":
        r_check3(o, *at, s("caption"), iv("value", 2), s("accent") or "#0066cc", muted, fg, size)
    elif t == "BusyBar":
        r_busy_bar(o, *at, iv("value", 10), s("color") or "#0066cc", raised)
    elif t == "RangeSlider":
        r_range_slider(o, *at, fl("lo", 20.0), fl("hi", 80.0), fl("min", 0.0), fl("max", 100.0), acc, fg, muted, size)
    elif t == "StatusBadge":
        r_status_badge(o, *at, s("caption"), s("kind"), s("variant"), fg)
    elif t == "TagInput":
        r_tag_input(o, *at, s("value"), "", s("placeholder"), field, raised, fg, muted, acc, size)
    elif t == "Card":
        r_content_card(o, *at, s("caption"), s("subtitle"), s("src"), s("message"), s("items"), field, raised, fg, muted, acc, on, size)
    elif t == "Hero":
        r_hero(o, *at, s("caption"), s("message"), s("button"), s("src"), s("color") or "#5a1220", "#ffffff", "#ffffff", acc, size)
    else:
        return False
    return True


# ============================================================================================== batch 4 (host features)
# Bloodcell/src/forms/more4.blood: controls that need drags, hover, key recording, scroll offsets or canvas
# presses from the host: splitter, drag-and-drop list, canvas, hover card, shortcut field, virtual list,
# terminal view, code editor, rich text editor, dock.
_DROP = _ev("on_drop", "A row was dropped (frmMain.<name>_from the row, _to where it went: before row N, -2 the target); "
                       "the rows are already moved.")
_TAP = _ev("on_tap", "The canvas was pressed at (frmMain.<name>_x, frmMain.<name>_y).")
_SUBMIT = _ev("on_submit", "Enter in the input line: the command is frmMain.<name>_command (add the answer to frmMain.<name>).")

CONTROLS_MORE4 = [
    {"type": "Splitter", "plain": "Splitter", "name_prefix": "spl", "default_size": [360, 160],
     "doc": "Two panes with a handle you drag between them (side by side, or one over the other). The first pane's share "
            "is `frmMain.<name>` (f32, 0..1).",
     "properties": [_C("ratio", 0.4, "First pane's share (0..1)", "float"), _C("vertical", False, "One over the other", "bool"),
                    _p("left_color", "color", "", "First pane colour (empty: the theme's)"),
                    _p("right_color", "color", "", "Second pane colour (empty: the theme's)")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "DragList", "plain": "DragListBox", "name_prefix": "dl", "default_size": [300, 280],
     "doc": "Rows you drag to reorder, or onto a drop target under them. Rows `frmMain.<name>` (one a line); the last drop "
            "is `_from` / `_to`.",
     "properties": [_C("items", "Write the plan\nBuy milk\nCall the bank\nFix the bike", "One a line", "text"),
                    _C("target", "Drop here to remove", "Drop target caption (empty: none)")],
     "events": [_DROP], "default_event": "on_drop"},
    {"type": "Canvas", "plain": "PaintBox", "name_prefix": "cv", "default_size": [300, 200],
     "doc": "A canvas: what `frmMain.<name>` says to draw (build it with cell.Paint.new(w, h): line, rect, fill_rect, circle, "
            "fill_circle, arc, pie, polyline, fill_poly, text; then .ops()). Presses report where (`_x`, `_y`).",
     "properties": [_p("color", "color", "", "Background (empty: the theme's field colour)")],
     "events": [_TAP], "default_event": "on_tap"},
    {"type": "HoverCard", "plain": "HoverCard", "name_prefix": "hc", "default_size": [120, 28],
     "doc": "A text that shows a card with a title and text while the pointer is over it (on a phone: a long press; a "
            "press on the card closes it). `frmMain.<name>` is true while it shows.",
     "properties": [_C("caption", "@ada", "The text to hover"), _C("title", "Ada Lovelace", "Card title"),
                    _C("message", "Wrote the first program.", "Card text", "text")],
     "events": [], "default_event": None},
    {"type": "ShortcutInput", "plain": "HotKey", "name_prefix": "hk", "default_size": [220, 36],
     "doc": "A field that records a key combination: click it and press the keys. `frmMain.<name>` is the combination "
            "(\"mod+shift+k\", as shortcuts are written; \"\" none).",
     "properties": [_C("value", "mod+shift+k", "Combination"), _C("placeholder", "Click and press keys", "Grey hint")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "VirtualList", "plain": "VirtualListBox", "name_prefix": "vl", "default_size": [280, 300],
     "doc": "A long list that only makes the rows on the screen. Rows `frmMain.<name>_items` (one a line; set thousands "
            "from code, e.g. cell.numbered_rows(10000, \"Row \")); the chosen row is `frmMain.<name>` (i64).",
     "properties": [_C("items", "Row 1\nRow 2\nRow 3\nRow 4\nRow 5\nRow 6\nRow 7\nRow 8", "One a line", "text"),
                    _C("row_height", 36.0, "Row height", "float"), _C("selected", -1, "Chosen row (-1: none)", "int")],
     "events": [_CHOOSE], "default_event": "on_choose"},
    {"type": "Terminal", "plain": "Console", "name_prefix": "con", "default_size": [380, 220],
     "doc": "A terminal-style view: output `frmMain.<name>` (lines; ANSI colour codes show as colours, the last 40 "
            "lines) and an input line; Enter puts the command in `_command`. It runs no programs: your handler answers.",
     "properties": [_C("value", "Ready.", "Output", "text"), _C("prompt", "$", "Prompt")],
     "events": [_SUBMIT], "default_event": "on_submit"},
    {"type": "CodeEditor", "plain": "SynEdit", "name_prefix": "ce", "default_size": [380, 220],
     "doc": "A code editor: line numbers, monospace, syntax colours (Blood: keywords, types, strings, comments, numbers). "
            "The text is `frmMain.<name>`.",
     "properties": [_C("value", "pub fn add(a: i64, b: i64) -> i64 {\n    // the sum\n    a + b\n}", "Code", "text"),
                    _p("lang", "enum", "blood", "Syntax", ["blood", "plain"]), _C("numbers", True, "Line numbers", "bool")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "RichEditor", "plain": "RichEdit", "name_prefix": "re", "default_size": [360, 220],
     "doc": "A rich text editor over markdown: B, I, heading and list buttons (they change the last line: the editor does "
            "not know the selection) and a Preview. The markdown is `frmMain.<name>`.",
     "properties": [_C("value", "# Notes\nSome **bold** words.\n- one\n- two", "Markdown", "text")],
     "events": [_CHANGE], "default_event": "on_change"},
    {"type": "Dock", "plain": "DockPanel", "name_prefix": "dk", "default_size": [420, 240],
     "doc": "Groups of tabs side by side: drag a tab onto another group, or to the left / right edge to split it off "
            "(up to three groups); a tap opens it. The layout is `frmMain.<name>` (\"*Files,Search|*Editor\": groups by |, "
            "tabs by commas, * the open one).",
     "properties": [_C("value", "*Files,Search|*Editor,Preview", "Layout")],
     "events": [_CHANGE], "default_event": "on_change"},
]
CONTROLS_MORE += CONTROLS_MORE4
PAGES_MORE["Layout"] += ["Splitter", "Dock"]
PAGES_MORE["Lists"] += ["DragList", "VirtualList"]
PAGES_MORE["Inputs"] += ["ShortcutInput", "CodeEditor", "RichEditor"]
PAGES_MORE["Feedback"] += ["HoverCard"]
PAGES_MORE["Data"] += ["Canvas", "Terminal"]
ICON_PATHS.update({
    "Splitter": "M3 5H21V19H3ZM12 5V19M10 11L8 12L10 13M14 11L16 12L14 13",
    "DragList": "M4 6H20M4 12H20M4 18H14M18 15V21M16 19L18 21L20 19",
    "Canvas": "M4 4H20V20H4ZM7 16L11 9L14 13L17 8",
    "HoverCard": "M4 4H14V10H4ZM8 12H20V20H8ZM6 10V12",
    "ShortcutInput": "M3 7H21V17H3ZM6 10H8M10 10H12M14 10H16M7 14H17",
    "VirtualList": "M4 5H20M4 9H20M4 13H20M4 17H20M4 21H12",
    "Terminal": "M3 4H21V20H3ZM6 9L9 12L6 15M11 15H16",
    "CodeEditor": "M8 7L3 12L8 17M16 7L21 12L16 17M14 5L10 19",
    "RichEditor": "M4 5H20M4 9H14M4 13H20M4 17H11M16 15L18 19",
    "Dock": "M3 5H21V19H3ZM3 9H21M9 5V9M12 9V19",
})


def fields_more4(n, prop, blood_str):
    t, name = n.get("type"), n["name"]
    s = lambda key: blood_str(str(prop(n, key) if prop(n, key) is not None else ""))   # noqa: E731
    i = lambda key, d=0: str(int(prop(n, key) if prop(n, key) is not None else d))     # noqa: E731
    fl = lambda key, d=0.0: _f(prop(n, key), d)                                          # noqa: E731
    return {
        "Splitter": lambda: [(name, "f32", fl("ratio", 0.4)), (f"{name}_start", "f32", fl("ratio", 0.4)), (f"{name}_drag", "bool", "false")],
        "DragList": lambda: [(name, "str", s("items")), (f"{name}_drag", "str", '""'), (f"{name}_from", "i64", "-1"), (f"{name}_to", "i64", "-1")],
        "Canvas": lambda: [(name, "str", '""'), (f"{name}_x", "f32", "0.0"), (f"{name}_y", "f32", "0.0")],
        "HoverCard": lambda: [(name, "bool", "false"), (f"{name}_x", "f32", "0.0"), (f"{name}_y", "f32", "0.0")],
        "ShortcutInput": lambda: [(name, "str", s("value")), (f"{name}_rec", "bool", "false")],
        "VirtualList": lambda: [(name, "i64", i("selected", -1)), (f"{name}_items", "str", s("items")), (f"{name}_offset", "f32", "0.0")],
        "Terminal": lambda: [(name, "str", s("value")), (f"{name}_input", "str", '""'), (f"{name}_command", "str", '""')],
        "CodeEditor": lambda: [(name, "str", s("value"))],
        "RichEditor": lambda: [(name, "str", s("value")), (f"{name}_preview", "bool", "false")],
        "Dock": lambda: [(name, "str", s("value")), (f"{name}_drag", "str", '""')],
    }.get(t, lambda: None)()


def view_more4(n, at, g):
    t, name, prop, css, f32, bs = n.get("type"), n["name"], g["prop"], g["css"], g["f32"], g["blood_str"]
    fg, field, muted, raised, size, k = g["fg"], g["field_bg"], g["muted"], g["raised"], g["size"], g["k"]
    acc = '"#0066cc"'
    dark = "true" if g.get("dark", True) else "false"
    bh = (n.get("bounds") or [0, 0, 80, 24])[3]
    lines = {
        "Splitter": (f"    o.resizable({at}, f.{name}, {'true' if prop(n, 'vertical') else 'false'}, "
                     f"{css(prop(n, 'left_color'), g['field_raw'])}, {css(prop(n, 'right_color'), g['field_raw'])}, {raised}, f.{name}_drag, {acc})", False),
        "DragList": (f"    o.drag_list({at}, f.{name}, cell.drag_state(f.{name}_drag, 0), cell.drag_state(f.{name}_drag, 1), "
                     f"{bs(prop(n, 'target') or '')}, {raised}, {acc}, {fg}, {muted}, {size})", False),
        "Canvas": (f"    o.canvas({at}, f.{name}, {css(prop(n, 'color'), g['field_raw'])}, 8.0, true)", False),
        "HoverCard": (f"    o.hover_card({at}, {bs(prop(n, 'caption') or '')}, {bs(prop(n, 'title') or '')}, {bs(prop(n, 'message') or '')}, "
                      f"f.{name}, f.{name}_x, f.{name}_y, {raised}, {muted}, {acc}, {fg}, {muted}, {size})", True),
        "ShortcutInput": (f"    o.shortcut_input({at}, f.{name}, f.{name}_rec, {bs(prop(n, 'placeholder') or '')}, {field}, {fg}, {muted}, {acc}, {size})", False),
        "VirtualList": (f"    o.virtual_list({at}, f.{name}_items, f.{name}, f.{name}_offset, {f32(prop(n, 'row_height') or 36)}, {field}, {raised}, "
                        f"cell.mix_colour({acc}, {field}, 0.35), {fg}, {size})", False),
        "Terminal": (f"    o.terminal({at}, f.{name}, f.{name}_input, {bs(prop(n, 'prompt') or '$')}, 40, \"#0d0f12\", \"#d0d0d0\", \"#7f8c98\", 13.0)", False),
        "CodeEditor": (f"    o.code_editor({at}, f.{name}, {bs(prop(n, 'lang') or 'blood')}, {'false' if prop(n, 'numbers') is False else 'true'}, {dark}, "
                       f"{css(None, '#121417' if g.get('dark', True) else '#ffffff')}, {fg}, {muted}, 13.0)", False),
        "RichEditor": (f"    o.rich_editor({at}, f.{name}, f.{name}_preview, {field}, {raised}, {acc}, {fg}, {muted}, {size})", False),
        "Dock": (f"    o.dock({at}, f.{name}, cell.drag_state(f.{name}_drag, 0), cell.drag_state(f.{name}_drag, 1), cell.drag_state(f.{name}_drag, 2), "
                 f"{field}, {raised}, {raised}, {acc}, {fg}, {muted}, {size})", False),
    }
    _ = bh
    return lines.get(t)


def press_more4(n, k, call):
    t, name = n.get("type"), n["name"]
    if t in ("Splitter", "DragList", "Canvas", "ShortcutInput", "Terminal", "CodeEditor", "Dock"):
        return []
    c = lambda ev: call(n, ev)          # noqa: E731
    return {
        "HoverCard": [f"    if k == {k} && part == 5 {{ f.{name} = false }}"],
        "VirtualList": [f"    if k == {k} && part >= 10 {{ let n = if f.{name}_items == \"\" {{ 0u64 }} else {{ f.{name}_items.split(\"\\n\").len() }}; "
                        f"f.{name} = cell.vlist_row(part, n, {_f(_prop4(n, 'row_height', 36.0), 36.0)}, "
                        f"{_f((n.get('bounds') or [0, 0, 0, 300])[3], 300.0)}, f.{name}_offset);{c('on_choose')} }}"],
        "RichEditor": [f"    if k == {k} && part >= 10 && part < 70 {{ let i = ((part - 10) / 10).to_i64(); if i == 5 {{ f.{name}_preview = !f.{name}_preview }} "
                       f"else {{ f.{name} = cell.rich_apply(f.{name}, i);{c('on_change')} }} }}"],
    }.get(t)


def edit_more4(n, k, call):
    t, name = n.get("type"), n["name"]
    c = lambda ev: call(n, ev)          # noqa: E731
    tgt = "true" if _prop4(n, "target", "") else "false"
    vert = "true" if _prop4(n, "vertical", False) else "false"
    return {
        "Splitter": [f"    if k == {k} {{ let d = cell.drag_of(text); if d.phase == \"s\" {{ f.{name}_start = f.{name} }}; "
                     f"f.{name} = cell.split_ratio_from(f.{name}_start, text, {vert}); f.{name}_drag = !d.ended();{c('on_change')} }}"],
        "DragList": [f"    if k == {k} {{ let (rows, st, from, to) = cell.drag_list_after(f.{name}, id % 1000, text, {tgt}); f.{name} = rows; "
                     f"f.{name}_drag = st; if from >= 0 {{ f.{name}_from = from; f.{name}_to = to;{c('on_drop')} }} }}"],
        "Canvas": [f"    if k == {k} {{ f.{name}_x = cell.tap_x(text); f.{name}_y = cell.tap_y(text);{c('on_tap')} }}"],
        "HoverCard": [f"    if k == {k} {{ let h = cell.hover_of(text); f.{name} = h.on; if h.on {{ let (cx, cy) = cell.hover_spot(h, 240.0, 10000.0); "
                      f"f.{name}_x = cx; f.{name}_y = cy }} }}"],
        "ShortcutInput": [f"    if k == {k} {{ if text == \"@focus\" {{ f.{name}_rec = true }} else if text == \"@blur\" {{ f.{name}_rec = false }} "
                          f"else {{ f.{name} = text.clone();{c('on_change')} }} }}"],
        "VirtualList": [f"    if k == {k} {{ f.{name}_offset = (std.num.parse_f64(text.trim()) ?? 0.0).to_f32() }}"],
        "Terminal": [f"    if k == {k} {{ if text.ends_with(\"\\n\") {{ f.{name}_command = text[0..text.len() - 1].clone(); f.{name}_input = \"\";"
                     f"{c('on_submit')} }} else {{ f.{name}_input = text.clone() }} }}"],
        "CodeEditor": [f"    if k == {k} {{ f.{name} = text.clone();{c('on_change')} }}"],
        "RichEditor": [f"    if k == {k} {{ f.{name} = text.clone();{c('on_change')} }}"],
        "Dock": [f"    if k == {k} {{ let (lay, st) = cell.dock_after(f.{name}, id % 1000, text); let moved = lay != f.{name}; f.{name} = lay; "
                 f"f.{name}_drag = st; if moved {{{c('on_change')} }} }}"],
    }.get(t)


def _prop4(n, key, none):
    """A batch-4 control's property (or its palette default)."""
    from . import bloodcli
    v = bloodcli.prop(n, key)
    return none if v is None else v


def preview_more4(p, n, prop, qcolor, font) -> bool:
    """Designer previews for batch 4: simplified recipes (the same elements the running app makes)."""
    t = n.get("type")
    if not any(c["type"] == t for c in CONTROLS_MORE4):
        return False
    x, y, cw, ch = (float(v) for v in n.get("bounds", [0, 0, 80, 24]))
    _run(p, x, y, cw, ch, lambda o: _recipe4(n, prop, o, cw, ch))
    return True


_CODE_KW = {"fn", "pub", "let", "mut", "if", "else", "match", "for", "in", "while", "loop", "return", "break", "continue",
            "struct", "enum", "impl", "trait", "namespace", "use", "const", "true", "false", "move", "needs", "provide",
            "try", "catch", "defer", "is", "self", "Self", "type", "as", "priv", "test", "assert"}


def _recipe4(n, prop, o, w, h):
    t = n.get("type")
    th = _theme()
    fg, field, muted, raised, acc = th["fg"], th["field"], th["muted"], th["raised"], th["acc"]
    size = float(prop(n, "font_size") or 13)
    s = lambda k: "" if prop(n, k) is None else str(prop(n, k))     # noqa: E731
    i = 1000
    o.place(1, i, "view", 0.0, 0.0, w, h)
    if t == "Splitter":
        r = max(0.05, min(0.95, float(prop(n, "ratio") or 0.4)))
        vert = bool(prop(n, "vertical"))
        o.styles(i, flexDirection="column" if vert else "row")
        o.view(i, i + 1, flex=str(r * 1000), backgroundColor=s("left_color") or field, borderRadius="8")
        o.view(i, i + 2, **({"height": "10"} if vert else {"width": "10"}), justifyContent="center", alignItems="center")
        o.view(i + 2, i + 3, **({"height": "1", "width": "100%"} if vert else {"width": "1", "height": "100%"}), backgroundColor=raised)
        o.view(i, i + 4, flex=str((1 - r) * 1000), backgroundColor=s("right_color") or field, borderRadius="8")
    elif t == "DragList":
        o.styles(i, gap="4")
        for q, row in enumerate(s("items").split("\n")[:20]):
            k = i + 10 + q * 4
            o.view(i, k, height="40", flexDirection="row", alignItems="center", gap="10", paddingLeft="10", borderRadius="8", backgroundColor=raised)
            o.text(k, k + 2, "≡", muted, size + 2, False)
            o.text(k, k + 1, row, fg, size, False)
        if s("target"):
            o.view(i, i + 6, height="52", marginTop="8", borderRadius="10", borderWidth="2", borderColor=muted, justifyContent="center", alignItems="center")
            o.text(i + 6, i + 7, s("target"), muted, size, False)
    elif t == "Canvas":
        o.create(i + 1, "plot")
        o.styles(i + 1, flex="1", backgroundColor=s("color") or field, borderRadius="8")
        o.prop(i + 1, "$$paint", "F #0a84ff 500,1000 4000,1000 4000,4500 500,4500|F #30d158 6000,1500 8000,1500 8000,4500|"
                                 "#ffd60a 3 500,9000 2500,6000 4500,8000 6500,5500 9500,7500|T #8e8e93 12 500,5200 Canvas")
        o.add(i, i + 1)
    elif t == "HoverCard":
        o.styles(i, justifyContent="center")
        o.text(i, i + 1, s("caption"), acc, size, False)
    elif t == "ShortcutInput":
        o.styles(i, justifyContent="center", backgroundColor=field, borderRadius="8", borderWidth="1", borderColor=mix_colour(muted, field, 0.4),
                 paddingLeft="10")
        v = s("value")
        label = "+".join({"mod": "Ctrl", "ctrl": "Ctrl", "alt": "Alt", "shift": "Shift"}.get(q, q.upper() if len(q) == 1 else q.capitalize())
                         for q in v.split("+")) if v else s("placeholder")
        o.text(i, i + 1, label, fg if v else muted, size, False)
    elif t == "VirtualList":
        o.styles(i, backgroundColor=field, borderRadius="8")
        rh = float(prop(n, "row_height") or 36)
        for q, row in enumerate(s("items").split("\n")[:int(h / rh) + 1]):
            k = i + 10 + q * 3
            o.view(i, k, height=str(rh), justifyContent="center", paddingLeft="12")
            o.text(k, k + 1, row, fg, size, False)
    elif t == "Terminal":
        o.styles(i, backgroundColor="#0d0f12", borderRadius="8", padding="8", gap="4")
        o.view(i, i + 1, flex="1")
        for q, ln in enumerate(s("value").split("\n")[-12:]):
            o.text(i + 1, i + 10 + q * 2, re.sub(r"\x1b\[[0-9;]*[A-Za-z]", "", ln), "#d0d0d0", size, False)
        o.view(i, i + 2, flexDirection="row", gap="6", height=str(size * 1.9), alignItems="center")
        o.text(i + 2, i + 4, s("prompt") or "$", "#7f8c98", size, True)
    elif t == "CodeEditor":
        o.styles(i, backgroundColor="#121417" if th.get("dark", True) else "#ffffff", borderRadius="8", padding="8", gap="0")
        pal = ["#ff7ab2", "#5dd8ff", "#fc6a5d", "#7f8c98", "#d0bf69"]
        for q, ln in enumerate(s("value").split("\n")[:40]):
            k = i + 10 + q * 60
            o.view(i, k, flexDirection="row", gap="10", height=str(size * 1.5))
            if prop(n, "numbers") is not False:
                o.text(k, k + 1, str(q + 1), muted, size, False)
            o.view(k, k + 2, flexDirection="row")
            for z, tok in enumerate(re.findall(r'//.*|"[^"]*"?|\w+|\s+|.', ln)[:55]):
                col = (pal[3] if tok.startswith("//") else pal[2] if tok.startswith('"') else pal[0] if tok in _CODE_KW
                       else pal[4] if tok[:1].isdigit() else pal[1] if tok[:1].isupper() else fg) if s("lang") != "plain" else fg
                o.text(k + 2, k + 3 + z, tok.replace(" ", "\u00a0"), col, size, False)
    elif t == "RichEditor":
        o.styles(i, backgroundColor=field, borderRadius="8", padding="6", gap="6")
        o.view(i, i + 1, flexDirection="row", gap="4")
        for q, tool in enumerate(["B", "I", "H", "•", "1.", "Preview"]):
            k = i + 10 + q * 10
            if q == 5:
                o.view(i + 1, i + 5, flex="1")
            o.view(i + 1, k, height="30", minWidth="34", paddingLeft="8", paddingRight="8", borderRadius="6", justifyContent="center",
                   alignItems="center", backgroundColor=raised)
            o.text(k, k + 1, tool, fg, size, q in (0, 2))
        o.create(i + 100, "textarea")
        o.styles(i + 100, flex="1", color=fg, fontSize=str(size), padding="8")
        o.prop(i + 100, "value", s("value"))
        o.add(i, i + 100)
    elif t == "Dock":
        o.styles(i, flexDirection="row", gap="6")
        for g, grp in enumerate([x for x in s("value").split("|") if x.strip()][:3]):
            b = i + 100 + g * 200
            o.view(i, b, flex="1", backgroundColor=field, borderRadius="8", borderWidth="1", borderColor=raised)
            o.view(b, b + 1, flexDirection="row", height="34", backgroundColor=raised)
            tabs = [tb.strip() for tb in grp.split(",") if tb.strip()]
            open_ = next((tb for tb in tabs if tb.startswith("*")), tabs[0] if tabs else "")
            for q, tb in enumerate(tabs[:8]):
                k = b + 10 + q * 6
                on = tb == open_
                o.view(b + 1, k, paddingLeft="12", paddingRight="12", justifyContent="center", backgroundColor=field if on else raised)
                o.text(k, k + 1, tb.lstrip("*"), fg if on else muted, size, on)
            o.view(b, b + 2, flex="1", padding="10")
            o.text(b + 2, b + 3, open_.lstrip("*"), muted, size, False)
    else:
        return False
    return True
