"""The Inspector's property editors for structured text (the "…" dialogs). Each property's *shape* comes from
the palette (``properties[].shape`` in ``bloodcli.palette``).

Dialog shapes: ``list``, ``icon_list``, ``pairs``, ``filter``, ``table``, ``checks`` (rows in a typed
table), ``tree`` (a tree with drag and indent), ``text`` (several lines, code, Markdown).
Inline shapes (the Inspector row itself, with a "…" helper): ``ref`` (a control of the form),
``field`` (a column of a linked dataset), ``choice`` (one of a sibling list's values), ``icon``,
``path``, ``datetime``, ``shortcut``.

Every editor parses the property's text into rows and writes it back in the one-row-per-line
format the control already parses; an edit that changes nothing returns the original text
byte for byte (so opening and closing a dialog never touches the form).
"""

from __future__ import annotations

import copy
import csv
import io
import re

from qtpy.QtCore import QDate, QRect, QSize, Qt, QTime, Signal
from qtpy.QtGui import (QColor, QFont, QFontDatabase, QKeySequence, QPainter, QSyntaxHighlighter,
                        QTextCharFormat, QTextCursor, QTextDocument)
from qtpy.QtWidgets import (QAbstractItemView, QApplication, QCalendarWidget, QCheckBox, QColorDialog,
                            QComboBox, QCompleter, QDateEdit, QDialog, QDialogButtonBox, QDoubleSpinBox,
                            QFileDialog, QHBoxLayout, QKeySequenceEdit, QLabel, QLineEdit, QListWidget,
                            QListWidgetItem, QPlainTextEdit, QPushButton, QSpinBox, QSplitter,
                            QStyledItemDelegate, QTableWidget, QTableWidgetItem, QTextBrowser, QTimeEdit,
                            QToolButton, QTreeWidget, QTreeWidgetItem, QTreeWidgetItemIterator, QVBoxLayout,
                            QWidget)

#: Shapes edited in a dialog (the Inspector shows a summary and "…").
DIALOG_SHAPES = {"list", "icon_list", "pairs", "filter", "table", "checks", "tree", "text"}
#: Shapes edited in the Inspector row itself.
INLINE_SHAPES = {"ref", "field", "choice", "icon", "path", "datetime", "shortcut"}

TRUE_WORDS = {"true", "yes", "1", "x", "on"}
FALSE_WORDS = {"false", "no", "0", "off", ""}
RAW = Qt.UserRole + 1          # a cell's text as stored (bool cells show a check box instead)
SEP_ROLE = Qt.UserRole         # "separator" on an icon list's divider rows


# ------------------------------------------------------------------------- parsing (pure)
def split_items(s: str, isep: str = ",") -> list[str]:
    """bw_controls::common::split_items: lines if there is a newline, else ``isep`` (commas)."""
    parts = s.splitlines() if "\n" in s else s.split(isep)
    return [p.strip() for p in parts if p.strip()]


def tree_lines(s: str) -> list[tuple[int, str]]:
    lines = s.splitlines() if "\n" in s else s.split(",")
    out = []
    for line in lines:
        if not line.strip():
            continue
        trimmed = line.lstrip(" \t>")
        lead = line[:len(line) - len(trimmed)]
        if "\n" in s:
            level = sum(1 if c == " " else 2 for c in lead) // 2
        else:
            level = lead.count(">")
        out.append((level, trimmed.strip()))
    return out


def _csv_cells(line: str) -> list[str]:
    try:
        return [c.strip() for c in next(csv.reader([line], skipinitialspace=True))]
    except (StopIteration, csv.Error):
        return [c.strip() for c in line.split(",")]


def parse_table(s: str, isep: str = ",", csv_cells: bool = False) -> list[list[str]]:
    lines = s.splitlines() if "\n" in s else s.split(isep)
    if csv_cells:
        return [_csv_cells(line) for line in lines if line.strip()]
    return [[c.strip() for c in re.split(r"[|\t]", line)] for line in lines if line.strip()]


def _csv_line(cells: list[str]) -> str:
    out = []
    for c in cells:
        out.append('"' + c.replace('"', '""') + '"' if any(ch in c for ch in ',"\n;') else c)
    return ", ".join(out)


def split_icon(s: str, any_prefix: bool, icons: set[str]) -> tuple[str, str]:
    """``icon:Text`` -> (icon, text); only a built-in icon name or a file path counts as an icon."""
    if ":" in s:
        i, t = s.split(":", 1)
        if any_prefix or i in icons or "." in i:
            return i.strip(), t.strip()
    return "", s.strip()


def _row(cells=(), icon="", level=0, checked=False, separator=False) -> dict:
    return {"cells": list(cells), "icon": icon, "level": level, "checked": checked, "separator": separator}


def headers_for(spec: dict, value: str, sibling=lambda name: None) -> list[str]:
    return to_rows(spec, value, sibling)[0]


def to_rows(spec: dict, value: str, sibling=lambda name: None, icons: set[str] | None = None) -> tuple[list, list]:
    """(headers, rows). A row is a dict: cells, icon, level, checked, separator."""
    icons = icons or set()
    shape = spec.get("shape", "list")
    isep = spec.get("isep", ",")
    rows: list[dict] = []

    def row(cells, icon="", level=0, checked=False, separator=False):
        rows.append(_row(cells, icon, level, checked, separator))

    if shape == "list":
        headers = [c.get("title", "Item") for c in spec.get("columns", [])][:1] or ["Item"]
        if spec.get("number"):
            parts = [p for p in re.split(r"[\s,;]+", value) if p]
        elif isep == " " and "\n" not in value:
            parts = value.split()
        else:
            parts = split_items(value, isep)
        for it in parts:
            row([it])
    elif shape == "icon_list":
        headers = ["Icon", "Text"]
        for it in split_items(value, isep):
            if it == "-":
                row([], separator=True)
            elif spec.get("icon_set") and it in icons:
                row([""], icon=it)      # an icon alone (a toolbar's icon button)
            else:
                icon, text = split_icon(it, bool(spec.get("any_prefix")), icons)
                row([text], icon=icon)
    elif shape == "tree":
        headers = ["Level", "Icon", "Text"]
        for level, it in tree_lines(value):
            icon, text = split_icon(it, False, icons)
            row([text], icon=icon, level=level)
    elif shape == "pairs":
        headers = [spec.get("a", "A"), spec.get("b", "B")]
        sep = spec.get("sep", ":")
        for it in split_items(value, isep):
            parts = [p.strip() for p in it.split(sep)]
            if sep == "->" and len(parts) > 2:
                for a, b in zip(parts, parts[1:]):
                    row([a, b])
            elif spec.get("rsplit"):
                a, _, b = it.rpartition(sep)
                row([a.strip(), b.strip()] if a else [b.strip(), ""])
            else:
                a, _, b = it.partition(sep)
                row([a.strip(), b.strip()])
    elif shape == "filter":
        headers = ["Description", "Masks"]
        parts = value.split("|")
        for i in range(0, len(parts), 2):
            d = parts[i].strip()
            m = parts[i + 1].strip() if i + 1 < len(parts) else ""
            if d or m:
                row([d, m])
    elif shape == "table":
        t = parse_table(value, isep, bool(spec.get("csv")))
        cols = max([len(r) for r in t] + [1])
        if spec.get("headers"):        # fixed column titles (typed tables)
            fixed = list(spec["headers"])
            n = max(cols, len(fixed))
            headers = [fixed[i] if i < len(fixed) else f"Column {i + 1}" for i in range(n)]
        elif spec.get("headers_from"):
            titles = [c.split(":")[0].strip() for c in split_items(sibling(spec["headers_from"]) or "")]
            n = max(cols, len(titles))
            headers = [titles[i] if i < len(titles) else f"Column {i + 1}" for i in range(n)]
        else:
            headers = [col_letter(i) for i in range(cols)]
        for r in t:
            row((r + [""] * len(headers))[:len(headers)])
    elif shape == "checks":
        headers = ["", "Item"]
        on = set()
        for x in value.split(","):
            try:
                on.add(int(x.strip()))
            except ValueError:
                pass
        for i, it in enumerate(split_items(sibling(spec.get("items", "items")) or "")):
            row([it], checked=i in on)
    else:   # text
        headers = []
        row([value])
    return headers, rows


def col_letter(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def from_rows(spec: dict, rows: list[dict]) -> tuple[str, dict]:
    """Rows -> (text, extra props to set)."""
    shape = spec.get("shape", "list")
    join = spec.get("join", "\n")
    extra: dict = {}
    if shape == "list":
        lines = [r["cells"][0].strip() for r in rows if r["cells"] and r["cells"][0].strip()]
        if spec.get("join") is None and len(lines) == 1 and "," in lines[0]:
            return lines[0] + "\n", extra       # one item with a comma: a line break keeps it whole
    elif shape == "icon_list":
        lines = []
        for r in rows:
            if r.get("separator"):
                lines.append("-")
                continue
            t = r["cells"][0] if r["cells"] else ""
            if t:
                lines.append(f"{r['icon']}:{t}" if r.get("icon") else t)
            elif r.get("icon") and spec.get("icon_set"):
                lines.append(r["icon"])
    elif shape == "tree":
        lines = []
        for r in rows:
            t = r["cells"][0] if r["cells"] else ""
            if r.get("icon"):
                t = f"{r['icon']}:{t}"
            if t:
                lines.append("  " * int(r.get("level", 0)) + t)
    elif shape == "pairs":
        sep = spec.get("sep", ":")
        lines = []
        for r in rows:
            a, b = (r["cells"] + ["", ""])[:2]
            if not a:
                continue
            lines.append(a if not b else f"{a}{sep}{b}")
    elif shape == "filter":
        pairs = [f"{(r['cells'] + ['', ''])[0]}|{(r['cells'] + ['', ''])[1]}" for r in rows
                 if any((r["cells"] + ["", ""])[:2])]
        return "|".join(pairs), extra
    elif shape == "table":
        if spec.get("grow_counts"):
            cols = max([len(r["cells"]) for r in rows] + [1])
            extra = {"col_count": max(cols, 1), "row_count": max(len(rows), 1)}
        if spec.get("csv"):
            lines = [_csv_line(r["cells"]) for r in rows]
        else:
            lines = ["|".join(c.replace("|", " ").replace("\n", " ") for c in r["cells"]) for r in rows]
            # trailing empty cells beyond the declared columns are dropped
    elif shape == "checks":
        return ", ".join(str(i) for i, r in enumerate(rows) if r.get("checked")), extra
    else:
        return (rows[0]["cells"][0] if rows else ""), extra
    return join.join(lines), extra


def summary(spec: dict, value: str) -> str:
    shape = spec.get("shape")
    if shape == "table":
        t = parse_table(value, spec.get("isep", ","), bool(spec.get("csv")))
        return f"{len(t)} rows × {max([len(r) for r in t] + [0])} columns"
    if shape == "tree":
        return f"{len(tree_lines(value))} nodes"
    if shape == "checks":
        return "(none)" if not value.strip() else f"[{value.strip()}]"
    if shape == "text":
        lines = value.splitlines()
        return f"{lines[0]}  … ({len(lines)} lines)" if len(lines) > 1 else (lines[0] if lines else "")
    if shape == "pairs":
        n = len(split_items(value, spec.get("isep", ",")))
        first = ", ".join(split_items(value, spec.get("isep", ","))[:3])
        return f"{first}{' …' if n > 3 else ''}  ({n})" if n else ""
    if shape == "list" and spec.get("number"):
        return " ".join(p for p in re.split(r"[\s,;]+", value) if p)
    if shape in INLINE_SHAPES:
        return value
    return ", ".join(split_items(value, spec.get("isep", ",")))


# ------------------------------------------------------------------------- typed cells
def columns_for(spec: dict, headers: list[str]) -> list[dict]:
    """The column specs of a rows editor: (role, title, type …) for each column shown."""
    shape = spec.get("shape", "list")
    declared = list(spec.get("columns") or [])
    if shape == "icon_list":
        return [{"role": "icon", "title": "Icon", "type": "icon", "icon_set": spec.get("icon_set")},
                {"role": "cell0", "title": "Text", "type": "text"}]
    if shape == "checks":
        return [{"role": "check", "title": "", "type": "check"}, {"role": "cell0", "title": "Item", "type": "label"}]
    out = []
    for i, h in enumerate(headers):
        c = dict(declared[i]) if i < len(declared) and isinstance(declared[i], dict) else {"type": "text"}
        c["title"] = h if h else c.get("title", "")
        c["role"] = f"cell{i}"
        c.setdefault("type", "text")
        out.append(c)
    return out


_DATE = re.compile(r"^(\d{4}-\d{2}-\d{2}|today([+-]\d+[dw]?)*)$")
_TIME = re.compile(r"^\d{1,2}:\d{2}(:\d{2})?$")


def truthy(col: dict, raw: str) -> bool:
    on = col.get("on")
    t = raw.strip().lower()
    if on:
        return t == on.lower() or (t in TRUE_WORDS and t != "")
    return t in TRUE_WORDS


def validate(col: dict, raw: str) -> str | None:
    """None when ``raw`` suits the column, else why not (shown under the table, the cell marked)."""
    t = raw.strip()
    ty = col.get("type", "text")
    if not t:
        return "required" if col.get("required") else None
    if ty in ("int", "float"):
        try:
            v = int(t) if ty == "int" else float(t)
        except ValueError:
            return "not a whole number" if ty == "int" else "not a number"
        if col.get("min") is not None and v < col["min"]:
            return f"below {col['min']:g}"
        if col.get("max") is not None and v > col["max"]:
            return f"above {col['max']:g}"
        return None
    if ty == "bool":
        ok = {w.lower() for w in (col.get("on"), col.get("off")) if w is not None} | TRUE_WORDS | FALSE_WORDS
        return None if t.lower() in ok else f"use {col.get('on') or 'true'} or {col.get('off') or 'false'}"
    if ty == "enum":
        ch = col.get("choices") or []
        return None if not ch or t in ch or t.lower() in {c.lower() for c in ch} else f"one of {', '.join(c for c in ch if c)}"
    if ty == "flags":
        ch = {c.lower() for c in col.get("choices") or []}
        bad = [w for w in re.split(r"[ ,]+", t) if w and w.lower() not in ch]
        return f"unknown: {' '.join(bad)}" if bad and ch else None
    if ty == "color":
        if t in (col.get("choices") or []) or re.fullmatch(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})", t):
            return None
        return None if QColor(t).isValid() else "not a colour (#RRGGBB)"
    if ty == "date":
        return None if _DATE.match(t) else "a date: YYYY-MM-DD or today+N"
    if ty == "time":
        return None if _TIME.match(t) else "a time: HH:MM"
    return None


# ------------------------------------------------------------------------- what the form offers
def component_fields(find, get_prop, name: str, depth: int = 0) -> list[str]:
    """Column names of the dataset ``name`` as far as the form says (a MemDataSet's ``fields`` or its
    first row, a SqlQuery's select list, the dataset behind a DataSource / DataFilter …)."""
    node = find(name) if name else None
    if node is None or depth > 6:
        return []
    t = node.get("type", "")
    g = lambda p: str(get_prop(name, p) or "")
    if t in ("DataSource", "DataFilter", "CalculatedField", "LookupField", "OfflineCache", "ChangeLog"):
        out = component_fields(find, get_prop, g("dataset").strip(), depth + 1)
        if t == "CalculatedField" and g("field_name"):
            out.append(g("field_name"))
        return out
    if t == "MemDataSet":
        fs = [f.split(":")[0].strip() for f in split_items(g("fields"))]
        if not fs and g("rows"):
            rows = parse_table(g("rows"), ";", True)
            fs = rows[0] if rows else []
        return [f for f in fs if f]
    if t in ("SqlQuery",):
        return sql_columns(g("sql"))
    if t == "Table":
        return [g("key_field")] if g("key_field") else []
    return []


def sql_columns(sql: str) -> list[str]:
    """The result columns of ``select a, b as c, t.d from …`` (none for ``*``)."""
    m = re.search(r"\bselect\b(.*?)\bfrom\b", sql, re.I | re.S)
    if not m:
        return []
    out, depth, cur = [], 0, ""
    for ch in m.group(1):
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == "," and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += ch
    out.append(cur)
    cols = []
    for c in out:
        c = c.strip()
        if not c or c == "*" or c.endswith(".*"):
            continue
        a = re.search(r"\bas\s+([\w\"]+)\s*$", c, re.I) or re.search(r"\s([\w\"]+)\s*$", c)
        name = a.group(1) if a else c.split(".")[-1]
        cols.append(name.strip('"'))
    return cols


# ------------------------------------------------------------------------- cell editors
def _mono() -> QFont:
    f = QFontDatabase.systemFont(QFontDatabase.FixedFont)
    f.setStyleHint(QFont.Monospace)
    return f


class _Combo(QComboBox):
    """An editable combo whose items are asked for when it opens (the form may have changed)."""

    def __init__(self, items_fn=None, editable=True, parent=None):
        super().__init__(parent)
        self.setEditable(editable)
        self.setInsertPolicy(QComboBox.NoInsert)
        self._items_fn = items_fn
        if editable:
            comp = QCompleter([], self)
            comp.setFilterMode(Qt.MatchContains)
            comp.setCaseSensitivity(Qt.CaseInsensitive)
            self.setCompleter(comp)
        self.refill()

    def refill(self) -> None:
        if self._items_fn is None:
            return
        cur = self.currentText()
        items = [""] + [i for i in self._items_fn() if i]
        self.blockSignals(True)
        self.clear()
        self.addItems(list(dict.fromkeys(items)))
        self.setCurrentText(cur)
        self.blockSignals(False)
        if self.completer() is not None:
            self.completer().setModel(self.model())

    def showPopup(self) -> None:
        self.refill()
        super().showPopup()


class _FlagsEditor(QWidget):
    def __init__(self, choices, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(2, 0, 2, 0)
        self.boxes = []
        for c in choices:
            if not c:
                continue
            cb = QCheckBox(c)
            lay.addWidget(cb)
            self.boxes.append(cb)
        lay.addStretch(1)

    def set_text(self, s: str) -> None:
        on = {w.lower() for w in re.split(r"[ ,]+", s) if w}
        for b in self.boxes:
            b.setChecked(b.text().lower() in on)

    def text(self) -> str:
        return " ".join(b.text() for b in self.boxes if b.isChecked())


class _PathEditor(QWidget):
    def __init__(self, mode, base_dir, parent=None):
        super().__init__(parent)
        self.setAutoFillBackground(True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.line = QLineEdit()
        b = QToolButton()
        b.setText("…")
        b.clicked.connect(lambda: self._browse(mode, base_dir))
        lay.addWidget(self.line, 1)
        lay.addWidget(b)

    def _browse(self, mode, base_dir):
        p = pick_path(self, mode, self.line.text(), base_dir)
        if p is not None:
            self.line.setText(p)


class CellDelegate(QStyledItemDelegate):
    """Editors by column type: spin boxes for numbers, combos for enums / icons / references,
    check boxes for flags, a colour dialog, a date or time edit, a path with a browse button."""

    def __init__(self, dialog):
        super().__init__(dialog.table)
        self.d = dialog

    def _col(self, index):
        return self.d._cols[index.column()] if index.column() < len(self.d._cols) else {"type": "text"}

    def createEditor(self, parent, option, index):
        col = self._col(index)
        ty = col.get("type", "text")
        raw = index.data(RAW) if index.data(RAW) is not None else (index.data(Qt.EditRole) or "")
        if ty in ("check", "label", "bool"):
            return None
        if ty == "int":
            e = QSpinBox(parent)
            e.setRange(int(col.get("min", -2_000_000_000)), int(col.get("max", 2_000_000_000)))
            e.setSingleStep(int(col.get("step", 1) or 1))
            return e
        if ty == "float":
            e = QDoubleSpinBox(parent)
            e.setRange(float(col.get("min", -1e12)), float(col.get("max", 1e12)))
            step = float(col.get("step", 0.1) or 0.1)
            e.setSingleStep(step)
            e.setDecimals(max(2, len(f"{step:g}".split(".")[-1]) if "." in f"{step:g}" else 2))
            return e
        if ty == "enum":
            e = QComboBox(parent)
            items = list(col.get("choices") or [])
            if raw and raw not in items:
                items.append(raw)
            e.addItems(items)
            return e
        if ty == "flags":
            return _FlagsEditor(col.get("choices") or [], parent)
        if ty == "icon":
            e = _Combo(lambda: self.d.icon_names(col.get("icon_set")), True, parent)
            return e
        if ty in ("ref", "field"):
            return _Combo(lambda: self.d.candidates(col), True, parent)
        if ty == "color":
            e = _Combo(lambda: [c for c in (col.get("choices") or []) if c], True, parent)
            pick = e.lineEdit().addAction(_swatch_icon("#808080"), QLineEdit.TrailingPosition)
            pick.setToolTip("Pick a colour")
            pick.triggered.connect(lambda: self._pick_colour(e))
            return e
        if ty == "date" and (not raw or re.fullmatch(r"\d{4}-\d{2}-\d{2}", raw)):
            e = QDateEdit(parent)
            e.setCalendarPopup(True)
            e.setDisplayFormat("yyyy-MM-dd")
            return e
        if ty == "time" and (not raw or _TIME.match(raw)):
            e = QTimeEdit(parent)
            e.setDisplayFormat("HH:mm:ss" if raw.count(":") == 2 else "HH:mm")
            return e
        if ty == "path":
            return _PathEditor(col.get("mode", "file"), self.d.base_dir, parent)
        return super().createEditor(parent, option, index)

    def _pick_colour(self, e):
        c0 = QColor(e.currentText()[:7]) if e.currentText().startswith("#") else QColor("#808080")
        c = QColorDialog.getColor(c0, e, "Colour")
        if c.isValid():
            e.setCurrentText(f"#{c.red():02X}{c.green():02X}{c.blue():02X}")

    def updateEditorGeometry(self, editor, option, index):
        r = QRect(option.rect)
        if isinstance(editor, _FlagsEditor):
            r.setWidth(max(r.width(), editor.sizeHint().width()))
        editor.setGeometry(r)

    def setEditorData(self, e, index):
        raw = index.data(RAW)
        raw = raw if raw is not None else (index.data(Qt.EditRole) or "")
        if isinstance(e, QSpinBox):
            try:
                e.setValue(int(float(raw)))
            except ValueError:
                e.setValue(max(e.minimum(), 0))
        elif isinstance(e, QDoubleSpinBox):
            try:
                e.setValue(float(raw))
            except ValueError:
                e.setValue(max(e.minimum(), 0.0))
        elif isinstance(e, _FlagsEditor):
            e.set_text(raw)
        elif isinstance(e, QComboBox):
            e.setCurrentText(raw)
        elif isinstance(e, QDateEdit):
            d = QDate.fromString(raw, "yyyy-MM-dd")
            e.setDate(d if d.isValid() else QDate.currentDate())
        elif isinstance(e, QTimeEdit):
            t = QTime.fromString(raw, "HH:mm:ss" if raw.count(":") == 2 else "HH:mm")
            e.setTime(t if t.isValid() else QTime(9, 0))
        elif isinstance(e, _PathEditor):
            e.line.setText(raw)
        else:
            super().setEditorData(e, index)

    def setModelData(self, e, model, index):
        if isinstance(e, QSpinBox):
            v = str(e.value())
        elif isinstance(e, QDoubleSpinBox):
            v = f"{e.value():.{e.decimals()}f}".rstrip("0").rstrip(".")
        elif isinstance(e, _FlagsEditor):
            v = e.text()
        elif isinstance(e, QComboBox):
            v = e.currentText().strip()
        elif isinstance(e, QDateEdit):
            v = e.date().toString("yyyy-MM-dd")
        elif isinstance(e, QTimeEdit):
            v = e.time().toString(e.displayFormat())
        elif isinstance(e, _PathEditor):
            v = e.line.text().strip()
        else:
            super().setModelData(e, model, index)
            return
        old = index.data(RAW)
        old = old if old is not None else index.data(Qt.EditRole)
        if v != (old or ""):
            model.setData(index, v, Qt.EditRole)


def _swatch_icon(col: str):
    from qtpy.QtGui import QIcon, QPixmap
    pm = QPixmap(14, 14)
    pm.fill(QColor(col) if QColor(col).isValid() else QColor("#808080"))
    return QIcon(pm)


# ------------------------------------------------------------------------- the rows editor
class _RowsEditor(QWidget):
    """A typed table of rows with add / insert / delete / duplicate / move, paste from a spreadsheet,
    CSV import and export, per-cell validation, a live preview of the value, and undo."""

    changed = Signal()

    def __init__(self, dialog, spec, value, sibling, icons):
        super().__init__(dialog)
        self.d = dialog
        self.spec = spec
        self.shape = spec.get("shape", "list")
        self._loading = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        headers, rows = to_rows(spec, value or "", sibling, set(icons))
        self._cols = columns_for(spec, headers)
        self.table = QTableWidget(0, len(self._cols))
        self.table.setObjectName("bw_rows_table")
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.verticalHeader().setVisible(True)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                                   | QAbstractItemView.AnyKeyPressed)
        self.table.setItemDelegate(CellDelegate(self))
        self._set_headers()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.itemChanged.connect(self._item_changed)
        self.table.installEventFilter(self)
        lay.addWidget(self.table, 1)
        # buttons
        bar = QHBoxLayout()
        self.buttons = {}

        def btn(key, text, fn, tip=""):
            b = QPushButton(text)
            b.setObjectName(f"bw_rows_{key}")
            b.setToolTip(tip)
            b.clicked.connect(fn)
            bar.addWidget(b)
            self.buttons[key] = b
        if self.shape != "checks":
            btn("add", "+ Row", self.add_row, "Add a row at the end")
            btn("insert", "Insert", self.insert_row, "Insert a row above the current one")
            btn("delete", "Delete", self.delete_rows, "Delete the selected rows")
            btn("duplicate", "Duplicate", self.duplicate_rows, "Copy the selected rows below them")
            btn("up", "▲", lambda: self.move_rows(-1), "Move the selected rows up")
            btn("down", "▼", lambda: self.move_rows(1), "Move the selected rows down")
        if self.shape == "icon_list":
            btn("separator", "+ Separator", lambda: self.add_row(separator=True), "Add a divider")
        if self.shape == "table" and not spec.get("headers"):
            btn("column", "+ Column", self.add_column, "Add a column")
        bar.addStretch(1)
        if self.shape not in ("checks",):
            btn("paste", "Paste", self.paste_clipboard, "Paste rows from a spreadsheet or CSV (Ctrl+V)")
            btn("import", "Import…", lambda: self.import_csv(), "Replace the rows with a CSV file's")
            btn("export", "Export…", lambda: self.export_csv(), "Save the rows as a CSV file")
        btn("undo", "Undo", self.undo, "Undo the last change in this dialog (Ctrl+Z)")
        btn("redo", "Redo", self.redo, "Redo (Ctrl+Shift+Z)")
        lay.addLayout(bar)
        self.problems = QLabel("")
        self.problems.setObjectName("bw_rows_problems")
        self.problems.setWordWrap(True)
        self.problems.setStyleSheet("color: #d97706;")
        lay.addWidget(self.problems)
        cap = QLabel("Value")
        cap.setProperty("bw_role", "muted")
        lay.addWidget(cap)
        self.preview = QPlainTextEdit()
        self.preview.setObjectName("bw_rows_preview")
        self.preview.setReadOnly(True)
        self.preview.setFont(_mono())
        self.preview.setMaximumHeight(84)
        lay.addWidget(self.preview)
        self._load(rows)
        self._initial = self.rows()
        self._undo: list[list[dict]] = []
        self._redo: list[list[dict]] = []
        self._last = copy.deepcopy(self._initial)
        self._refresh()

    # -------------------------------------------------------------- building
    def _set_headers(self):
        self.table.setColumnCount(len(self._cols))
        labels = []
        for c in self._cols:
            t = c.get("title", "")
            if c.get("type") not in ("text", "label", "check", None):
                t = f"{t} ({c['type']})" if t else c["type"]
            labels.append(t)
        self.table.setHorizontalHeaderLabels(labels)
        for i, c in enumerate(self._cols):
            tip = c.get("type", "text")
            if c.get("choices"):
                tip += ": " + ", ".join(x for x in c["choices"] if x)
            if c.get("min") is not None or c.get("max") is not None:
                tip += f" {c.get('min', '')}…{c.get('max', '')}"
            item = self.table.horizontalHeaderItem(i)
            if item is not None:
                item.setToolTip(tip)

    def _load(self, rows: list[dict]) -> None:
        self._loading = True
        self.table.setRowCount(0)
        for r in rows:
            self._append(r)
        self._loading = False
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)

    def _cell_item(self, col: dict, raw: str) -> QTableWidgetItem:
        it = QTableWidgetItem()
        ty = col.get("type", "text")
        if ty == "bool":
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsUserCheckable)
            it.setData(RAW, raw)
            it.setCheckState(Qt.Checked if truthy(col, raw) else Qt.Unchecked)
            return it
        if ty == "label":
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
        it.setText(raw)
        if ty == "color" and raw:
            c = QColor(raw)
            if c.isValid():
                it.setData(Qt.DecorationRole, c)
        return it

    def _append(self, r: dict, at: int | None = None) -> None:
        t = self.table
        i = t.rowCount() if at is None else at
        t.insertRow(i)
        cells = r.get("cells", [])
        for c, col in enumerate(self._cols):
            role = col["role"]
            if r.get("separator") and role != "check":
                it = QTableWidgetItem("—— separator ——" if c == 0 else "")
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                it.setData(SEP_ROLE, "separator")
                t.setItem(i, c, it)
                continue
            if role == "icon":
                t.setItem(i, c, self._cell_item(col, r.get("icon", "")))
            elif role == "check":
                it = QTableWidgetItem()
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable | Qt.ItemIsSelectable)
                it.setCheckState(Qt.Checked if r.get("checked") else Qt.Unchecked)
                t.setItem(i, c, it)
            else:
                k = int(role[4:])
                t.setItem(i, c, self._cell_item(col, cells[k] if k < len(cells) else ""))

    def rows(self) -> list[dict]:
        out = []
        t = self.table
        for i in range(t.rowCount()):
            r = _row()
            cells: dict[int, str] = {}
            for c, col in enumerate(self._cols):
                it = t.item(i, c)
                role = col["role"]
                if it is not None and it.data(SEP_ROLE) == "separator":
                    r["separator"] = True
                    continue
                if role == "icon":
                    r["icon"] = it.text().strip() if it else ""
                elif role == "check":
                    r["checked"] = bool(it) and it.checkState() == Qt.Checked
                elif it is None:
                    cells[int(role[4:])] = ""
                elif col.get("type") == "bool":
                    cells[int(role[4:])] = (it.data(RAW) or "").strip()
                else:
                    cells[int(role[4:])] = it.text().strip()
            r["cells"] = [cells[k] for k in sorted(cells)] if not r["separator"] else []
            out.append(r)
        return out

    # -------------------------------------------------------------- changes
    def _item_changed(self, it: QTableWidgetItem) -> None:
        if self._loading:
            return
        col = self._cols[it.column()] if it.column() < len(self._cols) else {}
        if col.get("type") == "bool":
            want = it.checkState() == Qt.Checked
            raw = it.data(RAW) or ""
            if truthy(col, raw) != want:
                self._loading = True
                it.setData(RAW, (col.get("on") or "true") if want else (col.get("off") if col.get("off") is not None else "false"))
                self._loading = False
        elif col.get("type") == "color":
            self._loading = True
            c = QColor(it.text())
            it.setData(Qt.DecorationRole, c if c.isValid() and it.text() else None)
            self._loading = False
        self._commit()

    def _commit(self) -> None:
        """A change happened: remember the state before it (undo) and refresh preview and checks."""
        now = self.rows()
        if now != self._last:
            self._undo.append(self._last)
            self._redo.clear()
            self._last = copy.deepcopy(now)
        self._refresh()

    def _refresh(self) -> None:
        text = self.value()[0]
        self.preview.setPlainText(text)
        problems = []
        self._loading = True
        for i in range(self.table.rowCount()):
            for c, col in enumerate(self._cols):
                it = self.table.item(i, c)
                if it is None or it.data(SEP_ROLE) == "separator" or col["role"] in ("check", "icon"):
                    continue
                raw = (it.data(RAW) or "") if col.get("type") == "bool" else it.text()
                msg = validate(col, raw)
                if msg:
                    problems.append(f"row {i + 1}, {col.get('title') or col['role']}: {msg}")
                    it.setBackground(QColor(217, 119, 6, 70))
                    it.setToolTip(msg)
                else:
                    it.setBackground(Qt.transparent)
                    it.setToolTip("")
        self._loading = False
        self.problems.setText(("⚠ " + "; ".join(problems[:4]) + (f" (+{len(problems) - 4} more)" if len(problems) > 4
                                                                    else "")) if problems else "")
        self.problem_list = problems
        self.buttons["undo"].setEnabled(bool(self._undo))
        self.buttons["redo"].setEnabled(bool(self._redo))
        self.changed.emit()

    def _selected(self) -> list[int]:
        rows = sorted({i.row() for i in self.table.selectedIndexes()})
        if not rows and self.table.currentRow() >= 0:
            rows = [self.table.currentRow()]
        return rows

    def _blank(self, separator=False) -> dict:
        return _row([""] * len([c for c in self._cols if c["role"].startswith("cell")]), separator=separator)

    def add_row(self, separator: bool = False) -> None:
        self._append(self._blank(separator))
        self.table.selectRow(self.table.rowCount() - 1)
        self._commit()

    def insert_row(self) -> None:
        at = max(self.table.currentRow(), 0)
        self._append(self._blank(), at)
        self.table.selectRow(at)
        self._commit()

    def delete_rows(self) -> None:
        for r in reversed(self._selected()):
            self.table.removeRow(r)
        self._commit()

    def duplicate_rows(self) -> None:
        sel = self._selected()
        if not sel:
            return
        rows = self.rows()
        copies = [copy.deepcopy(rows[i]) for i in sel]
        new = rows[:sel[-1] + 1] + copies + rows[sel[-1] + 1:]
        self._load(new)
        self._select_range(sel[-1] + 1, len(copies))
        self._commit()

    def move_rows(self, d: int) -> None:
        sel = self._selected()
        rows = self.rows()
        if not sel or (d < 0 and sel[0] == 0) or (d > 0 and sel[-1] >= len(rows) - 1):
            return
        block = [rows[i] for i in sel]
        rest = [r for i, r in enumerate(rows) if i not in sel]
        at = sel[0] + d
        new = rest[:at] + block + rest[at:]
        self._load(new)
        self._select_range(at, len(block))
        self._commit()

    def _select_range(self, start: int, n: int) -> None:
        self.table.clearSelection()
        for i in range(start, start + n):
            self.table.selectRow(i) if n == 1 else None
        if n > 1:
            from qtpy.QtCore import QItemSelection, QItemSelectionModel
            sm = self.table.selectionModel()
            m = self.table.model()
            sm.select(QItemSelection(m.index(start, 0), m.index(start + n - 1, max(0, m.columnCount() - 1))),
                      QItemSelectionModel.ClearAndSelect)
        self.table.setCurrentCell(start, 0)

    def add_column(self) -> None:
        n = len(self._cols)
        self._cols.append({"role": f"cell{n}", "title": col_letter(n), "type": "text"})
        self._set_headers()
        for i in range(self.table.rowCount()):
            self.table.setItem(i, n, QTableWidgetItem(""))
        self._commit()

    def undo(self) -> None:
        if not self._undo:
            return
        self._redo.append(self.rows())
        prev = self._undo.pop()
        self._load(prev)
        self._last = copy.deepcopy(prev)
        self._refresh()

    def redo(self) -> None:
        if not self._redo:
            return
        self._undo.append(self.rows())
        nxt = self._redo.pop()
        self._load(nxt)
        self._last = copy.deepcopy(nxt)
        self._refresh()

    # -------------------------------------------------------------- clipboard and CSV
    def eventFilter(self, obj, ev):
        from qtpy.QtCore import QEvent
        if obj is self.table and ev.type() == QEvent.KeyPress and self.table.state() != QAbstractItemView.EditingState:
            if ev.matches(QKeySequence.Paste):
                self.paste_clipboard()
                return True
            if ev.matches(QKeySequence.Copy):
                QApplication.clipboard().setText(self.selection_tsv())
                return True
            if ev.matches(QKeySequence.Undo):
                self.undo()
                return True
            if ev.matches(QKeySequence.Redo):
                self.redo()
                return True
            if ev.key() == Qt.Key_Delete:
                for i in self.table.selectedItems():
                    if self._cols[i.column()].get("type") not in ("check", "label", "bool"):
                        i.setText("")
                return True
        return super().eventFilter(obj, ev)

    def selection_tsv(self) -> str:
        rows = self.rows()
        return "\n".join("\t".join(([r["icon"]] if self.shape == "icon_list" else []) + r["cells"])
                         for i, r in enumerate(rows) if i in self._selected())

    @staticmethod
    def parse_grid(text: str) -> list[list[str]]:
        """Rows from a spreadsheet's clipboard (tab separated) or CSV text."""
        text = text.replace("\r\n", "\n").strip("\n")
        if not text:
            return []
        if "\t" in text:
            return [line.split("\t") for line in text.split("\n")]
        return [[c.strip() for c in r] for r in csv.reader(io.StringIO(text), skipinitialspace=True)]

    def _cells_to_row(self, cells: list[str]) -> dict:
        if self.shape == "icon_list":
            if len(cells) >= 2:
                return _row([cells[1]], icon=cells[0])
            return _row(cells[:1])
        return _row(cells)

    def paste_clipboard(self) -> None:
        self.paste_text(QApplication.clipboard().text())

    def paste_text(self, text: str) -> None:
        """Pastes a grid from the current cell on: over the rows below it, adding rows as needed."""
        grid = self.parse_grid(text)
        if not grid:
            return
        rows = self.rows()
        start = self.table.currentRow() if self.table.currentRow() >= 0 else len(rows)
        col0 = max(self.table.currentColumn(), 0)
        cell_cols = [i for i, c in enumerate(self._cols) if c["role"].startswith("cell")]
        first = sum(1 for i in cell_cols if i < col0)
        for k, cells in enumerate(grid):
            i = start + k
            while i >= len(rows):
                rows.append(self._blank())
            if self.shape == "icon_list":
                rows[i] = self._cells_to_row(cells)
                continue
            cur = list(rows[i]["cells"]) + [""] * max(0, len(cell_cols) - len(rows[i]["cells"]))
            for j, v in enumerate(cells):
                if first + j < len(cur):
                    cur[first + j] = v.strip()
                elif self.shape == "table" and not self.spec.get("headers"):
                    cur.append(v.strip())
            rows[i]["cells"] = cur
        while self.shape == "table" and not self.spec.get("headers") and \
                max(len(r["cells"]) for r in rows) > len(cell_cols):
            n = len(self._cols)
            self._cols.append({"role": f"cell{n}", "title": col_letter(n), "type": "text"})
            cell_cols.append(n)
            self._set_headers()
        self._load(rows)
        self._commit()

    def import_csv(self, path: str | None = None) -> bool:
        if path is None:
            path, _ = QFileDialog.getOpenFileName(self, "Import rows", "", "CSV files (*.csv *.tsv *.txt);;All files (*)")
            if not path:
                return False
        with open(path, encoding="utf-8", newline="") as f:
            text = f.read()
        grid = self.parse_grid(text)
        titles = [c.get("title", "").lower() for c in self._cols if c["role"].startswith("cell")]
        if grid and titles and [g.strip().lower() for g in grid[0][:len(titles)]] == titles[:len(grid[0])]:
            grid = grid[1:]         # a header row like ours
        self._load([self._cells_to_row([c.strip() for c in r]) for r in grid if any(c.strip() for c in r)])
        self._commit()
        return True

    def export_csv(self, path: str | None = None) -> bool:
        if path is None:
            path, _ = QFileDialog.getSaveFileName(self, "Export rows", "rows.csv", "CSV files (*.csv)")
            if not path:
                return False
        with open(path, "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            cell_titles = [c.get("title", "") for c in self._cols if c["role"].startswith("cell")]
            w.writerow((["Icon"] if self.shape == "icon_list" else []) + cell_titles)
            for r in self.rows():
                if r.get("separator"):
                    w.writerow(["-"])
                else:
                    w.writerow(([r["icon"]] if self.shape == "icon_list" else []) + r["cells"])
        return True

    # -------------------------------------------------------------- result
    def icon_names(self, icon_set):
        return self.d.icon_names(icon_set)

    def candidates(self, col):
        return self.d.candidates(col)

    @property
    def base_dir(self):
        return self.d.base_dir

    def is_changed(self) -> bool:
        return self.rows() != self._initial

    def value(self) -> tuple[str, dict]:
        if not self.is_changed():
            return self.d.original, {}
        return from_rows(self.spec, self.rows())


# ------------------------------------------------------------------------- the tree editor
class _TreeEditor(QWidget):
    """Nodes in a real tree: add a sibling or a child, delete, indent / outdent, move, drag."""

    changed = Signal()

    def __init__(self, dialog, spec, value, icons):
        super().__init__(dialog)
        self.d = dialog
        self.spec = spec
        self.icons = sorted(icons)
        self.with_icons = bool(self.icons) or bool(spec.get("icon_set"))
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.tree = QTreeWidget()
        self.tree.setObjectName("bw_tree_editor")
        self.tree.setHeaderLabels(["Text", "Icon"] if self.with_icons else ["Text"])
        self.tree.setDragDropMode(QAbstractItemView.InternalMove)
        self.tree.setDefaultDropAction(Qt.MoveAction)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed
                                  | QAbstractItemView.SelectedClicked)
        if self.with_icons:
            self.tree.setItemDelegateForColumn(1, _IconDelegate(self))
            from qtpy.QtWidgets import QHeaderView
            self.tree.header().setStretchLastSection(False)
            self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
            self.tree.header().resizeSection(1, 160)
        self.tree.itemChanged.connect(lambda *_: self._commit())
        self.tree.model().rowsMoved.connect(lambda *_: self._commit())
        self.tree.model().rowsInserted.connect(lambda *_: self._commit())
        self.tree.model().rowsRemoved.connect(lambda *_: self._commit())
        lay.addWidget(self.tree, 1)
        bar = QHBoxLayout()
        self.buttons = {}
        for key, text, fn in (("add", "+ Item", self.add_sibling), ("child", "+ Child", self.add_child),
                              ("delete", "Delete", self.delete), ("outdent", "← Outdent", self.outdent),
                              ("indent", "Indent →", self.indent), ("up", "▲", lambda: self.move(-1)),
                              ("down", "▼", lambda: self.move(1)), ("undo", "Undo", self.undo), ("redo", "Redo", self.redo)):
            b = QPushButton(text)
            b.setObjectName(f"bw_tree_{key}")
            b.clicked.connect(fn)
            bar.addWidget(b)
            self.buttons[key] = b
        bar.addStretch(1)
        lay.addLayout(bar)
        cap = QLabel("Value")
        cap.setProperty("bw_role", "muted")
        lay.addWidget(cap)
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setFont(_mono())
        self.preview.setMaximumHeight(84)
        lay.addWidget(self.preview)
        self._loading = False
        _, rows = to_rows(spec, value or "", icons=set(icons))
        self._load(rows)
        self._initial = self.rows()
        self._last = copy.deepcopy(self._initial)
        self._undo, self._redo = [], []
        self._refresh()

    def _item(self, text, icon=""):
        w = QTreeWidgetItem([text, icon] if self.with_icons else [text])
        w.setFlags(w.flags() | Qt.ItemIsEditable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        return w

    def _load(self, rows):
        self._loading = True
        self.tree.clear()
        stack: list[QTreeWidgetItem] = []
        for r in rows:
            level = int(r.get("level", 0))
            w = self._item(r["cells"][0] if r["cells"] else "", r.get("icon", ""))
            stack = stack[:level]
            (stack[-1].addChild(w) if stack else self.tree.addTopLevelItem(w))
            stack.append(w)
        self.tree.expandAll()
        self._loading = False

    def rows(self):
        out = []

        def walk(w, level):
            out.append(_row([w.text(0).strip()], icon=w.text(1).strip() if self.with_icons else "", level=level))
            for i in range(w.childCount()):
                walk(w.child(i), level + 1)
        for i in range(self.tree.topLevelItemCount()):
            walk(self.tree.topLevelItem(i), 0)
        return out

    def _commit(self):
        if self._loading:
            return
        now = self.rows()
        if now != self._last:
            self._undo.append(self._last)
            self._redo.clear()
            self._last = copy.deepcopy(now)
        self._refresh()

    def _refresh(self):
        self.preview.setPlainText(self.value()[0])
        self.buttons["undo"].setEnabled(bool(self._undo))
        self.buttons["redo"].setEnabled(bool(self._redo))
        self.changed.emit()

    def _siblings(self, w):
        p = w.parent()
        return (p, p.indexOfChild(w)) if p else (None, self.tree.indexOfTopLevelItem(w))

    def _take(self, w):
        p, i = self._siblings(w)
        return p.takeChild(i) if p else self.tree.takeTopLevelItem(i)

    def _put(self, parent, i, w):
        (parent.insertChild(i, w) if parent else self.tree.insertTopLevelItem(i, w))
        w.setExpanded(True)
        self.tree.setCurrentItem(w)

    def add_sibling(self, text="Item"):
        cur = self.tree.currentItem()
        w = self._item(text if isinstance(text, str) else "Item")
        if cur is None:
            self.tree.addTopLevelItem(w)
            self.tree.setCurrentItem(w)
        else:
            p, i = self._siblings(cur)
            self._put(p, i + 1, w)
        self._commit()

    def add_child(self):
        cur = self.tree.currentItem()
        if cur is None:
            return self.add_sibling()
        w = self._item("Item")
        cur.addChild(w)
        cur.setExpanded(True)
        self.tree.setCurrentItem(w)
        self._commit()

    def delete(self):
        cur = self.tree.currentItem()
        if cur is not None:
            self._take(cur)
            self._commit()

    def indent(self):
        """The node becomes the last child of the sibling above it."""
        cur = self.tree.currentItem()
        if cur is None:
            return
        p, i = self._siblings(cur)
        if i == 0:
            return
        above = p.child(i - 1) if p else self.tree.topLevelItem(i - 1)
        w = self._take(cur)
        self._put(above, above.childCount(), w)
        self._commit()

    def outdent(self):
        """The node moves out of its parent, right after it."""
        cur = self.tree.currentItem()
        if cur is None or cur.parent() is None:
            return
        parent = cur.parent()
        gp, gi = self._siblings(parent)
        w = self._take(cur)
        self._put(gp, gi + 1, w)
        self._commit()

    def move(self, d):
        cur = self.tree.currentItem()
        if cur is None:
            return
        p, i = self._siblings(cur)
        n = p.childCount() if p else self.tree.topLevelItemCount()
        j = i + d
        if not 0 <= j < n:
            return
        w = self._take(cur)
        self._put(p, j, w)
        self._commit()

    def undo(self):
        if self._undo:
            self._redo.append(self.rows())
            prev = self._undo.pop()
            self._load(prev)
            self._last = copy.deepcopy(prev)
            self._refresh()

    def redo(self):
        if self._redo:
            self._undo.append(self.rows())
            nxt = self._redo.pop()
            self._load(nxt)
            self._last = copy.deepcopy(nxt)
            self._refresh()

    def is_changed(self):
        return self.rows() != self._initial

    def value(self):
        if not self.is_changed():
            return self.d.original, {}
        return from_rows(self.spec, self.rows())


class _IconDelegate(QStyledItemDelegate):
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner

    def createEditor(self, parent, option, index):
        return _Combo(lambda: self.owner.icons, True, parent)

    def setEditorData(self, e, index):
        e.setCurrentText(index.data(Qt.EditRole) or "")

    def setModelData(self, e, model, index):
        if e.currentText().strip() != (index.data(Qt.EditRole) or ""):
            model.setData(index, e.currentText().strip(), Qt.EditRole)


# ------------------------------------------------------------------------- text and code
class _Highlighter(QSyntaxHighlighter):
    """Pygments colours, a line at a time (Spyder's editor uses the same lexers)."""

    def __init__(self, doc, lang: str):
        super().__init__(doc)
        self.lexer = lexer_for(lang)
        dark = QApplication.palette().window().color().lightness() < 128
        from pygments.token import Comment, Keyword, Name, Number, Operator, String, Generic
        pal = {
            Keyword: "#c678dd" if dark else "#8839ef", Name.Builtin: "#56b6c2" if dark else "#0b7285",
            Name.Function: "#61afef" if dark else "#1e66f5", Name.Class: "#e5c07b" if dark else "#b35900",
            Name.Tag: "#e06c75" if dark else "#d20f39", Name.Attribute: "#d19a66" if dark else "#a15c00",
            String: "#98c379" if dark else "#40a02b", Number: "#d19a66" if dark else "#fe640b",
            Comment: "#7f848e" if dark else "#7c7f93", Operator: "#56b6c2" if dark else "#179299",
            Generic.Heading: "#61afef" if dark else "#1e66f5", Generic.Strong: "#e5c07b" if dark else "#b35900",
            Generic.Emph: "#c678dd" if dark else "#8839ef", Name.Variable: "#e06c75" if dark else "#d20f39",
        }
        self.formats = {}
        for tok, col in pal.items():
            f = QTextCharFormat()
            f.setForeground(QColor(col))
            if tok in (Generic.Heading, Generic.Strong, Keyword):
                f.setFontWeight(QFont.Bold)
            if tok in (Comment, Generic.Emph):
                f.setFontItalic(True)
            self.formats[tok] = f

    def _fmt(self, tok):
        while tok is not None:
            if tok in self.formats:
                return self.formats[tok]
            tok = tok.parent
        return None

    def highlightBlock(self, text):
        if self.lexer is None:
            return
        pos = 0
        for tok, val in self.lexer.get_tokens(text):
            n = len(val.encode("utf-16-le")) // 2
            f = self._fmt(tok)
            if f is not None and val.strip():
                self.setFormat(pos, n, f)
            pos += n


def lexer_for(lang: str):
    """A pygments lexer for a language name (``blood``, ``json``, ``markdown``…), None for plain text."""
    if not lang or lang.lower() in ("text", "plain", "ansi", "csv", "mermaid", ""):
        return None
    try:
        from pygments.lexers import get_lexer_by_name, get_lexer_for_filename
    except ImportError:
        return None
    name = lang.strip().lower()
    alias = {"latex": "tex", "c++": "cpp", "shell": "bash", "sh": "bash", "js": "javascript", "ts": "typescript",
             "py": "python", "md": "markdown", "yml": "yaml", "toml": "toml", "graphql": "graphql"}.get(name, name)
    try:
        return get_lexer_by_name(alias, stripnl=False, ensurenl=False)
    except Exception:
        try:
            return get_lexer_for_filename(lang, stripnl=False, ensurenl=False)
        except Exception:
            return None


def language_of(spec: dict, sibling=lambda n: None) -> str:
    if spec.get("lang"):
        return spec["lang"]
    if spec.get("lang_from"):
        return str(sibling(spec["lang_from"]) or "")
    if spec.get("lang_from_path"):
        p = str(sibling(spec["lang_from_path"]) or "")
        ext = p.rsplit(".", 1)[-1].lower() if "." in p else ""
        return {"rs": "rust", "py": "python", "md": "markdown", "json": "json", "toml": "toml", "yaml": "yaml",
                "yml": "yaml", "sql": "sql", "js": "javascript", "ts": "typescript", "xml": "xml"}.get(ext, ext)
    return ""


class _LineNumbers(QWidget):
    def __init__(self, ed):
        super().__init__(ed)
        self.ed = ed

    def sizeHint(self):
        return QSize(self.ed.number_width(), 0)

    def paintEvent(self, ev):
        p = QPainter(self)
        base = self.ed.palette().base().color()
        dark = base.lightness() < 128
        p.fillRect(ev.rect(), base.lighter(118) if dark else base.darker(106))
        fg = QColor(self.ed.palette().text().color())
        fg.setAlpha(120)
        p.setPen(fg)
        block = self.ed.firstVisibleBlock()
        n = block.blockNumber()
        top = round(self.ed.blockBoundingGeometry(block).translated(self.ed.contentOffset()).top())
        h = self.ed.fontMetrics().height()
        while block.isValid() and top <= ev.rect().bottom():
            if block.isVisible():
                p.drawText(0, top, self.width() - 4, h, Qt.AlignRight, str(n + 1))
            block = block.next()
            top += round(self.ed.blockBoundingRect(block).height()) if block.isValid() else h
            n += 1


class CodeEdit(QPlainTextEdit):
    """A plain text editor with line numbers (monospace for code)."""

    def __init__(self, text="", parent=None):
        super().__init__(parent)
        self.setPlainText(text)
        self.document().setModified(False)
        self.numbers = _LineNumbers(self)
        self.blockCountChanged.connect(lambda _: self._margins())
        self.updateRequest.connect(self._scroll_numbers)
        self._margins()

    def number_width(self):
        return 10 + self.fontMetrics().horizontalAdvance("9") * max(2, len(str(self.blockCount())))

    def _margins(self):
        self.setViewportMargins(self.number_width(), 0, 0, 0)

    def _scroll_numbers(self, rect, dy):
        if dy:
            self.numbers.scroll(0, dy)
        else:
            self.numbers.update(0, rect.y(), self.numbers.width(), rect.height())

    def resizeEvent(self, ev):
        super().resizeEvent(ev)
        cr = self.contentsRect()
        self.numbers.setGeometry(QRect(cr.left(), cr.top(), self.number_width(), cr.height()))


class _TextEditor(QWidget):
    changed = Signal()

    def __init__(self, dialog, spec, value, sibling):
        super().__init__(dialog)
        self.d = dialog
        self.spec = spec
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.lang = language_of(spec, sibling)
        mono = bool(spec.get("mono")) or bool(self.lang and self.lang.lower() not in ("markdown",))
        self.markdown = spec.get("preview") == "markdown" or self.lang.lower() == "markdown"
        top = QHBoxLayout()
        self.lang_label = QLabel(f"Language: {self.lang}" if self.lang else "Plain text")
        self.lang_label.setProperty("bw_role", "muted")
        top.addWidget(self.lang_label)
        top.addStretch(1)
        self.wrap = QCheckBox("Wrap lines")
        self.wrap.setChecked(not mono)
        top.addWidget(self.wrap)
        lay.addLayout(top)
        self.text = CodeEdit(value or "")
        self.text.setObjectName("bw_text_editor")
        if mono:
            self.text.setFont(_mono())
        self.wrap.toggled.connect(lambda on: self.text.setLineWrapMode(QPlainTextEdit.WidgetWidth if on
                                                                       else QPlainTextEdit.NoWrap))
        self.text.setLineWrapMode(QPlainTextEdit.WidgetWidth if not mono else QPlainTextEdit.NoWrap)
        self.highlighter = _Highlighter(self.text.document(), self.lang) if lexer_for(self.lang) else None
        if self.markdown:
            split = QSplitter(Qt.Horizontal)
            split.addWidget(self.text)
            self.browser = QTextBrowser()
            self.browser.setObjectName("bw_markdown_preview")
            self.browser.setOpenExternalLinks(False)
            split.addWidget(self.browser)
            split.setSizes([1, 1])
            lay.addWidget(split, 1)
        else:
            self.browser = None
            lay.addWidget(self.text, 1)
        # find bar
        fb = QHBoxLayout()
        self.find = QLineEdit()
        self.find.setObjectName("bw_text_find")
        self.find.setPlaceholderText("Find (Ctrl+F)")
        self.find.returnPressed.connect(lambda: self.find_next())
        self.case = QCheckBox("Aa")
        self.case.setToolTip("Match case")
        prev = QToolButton()
        prev.setText("▲")
        prev.clicked.connect(lambda: self.find_next(backward=True))
        nxt = QToolButton()
        nxt.setText("▼")
        nxt.clicked.connect(lambda: self.find_next())
        self.found = QLabel("")
        self.found.setProperty("bw_role", "muted")
        fb.addWidget(self.find, 1)
        fb.addWidget(self.case)
        fb.addWidget(prev)
        fb.addWidget(nxt)
        fb.addWidget(self.found)
        lay.addLayout(fb)
        from qtpy.QtWidgets import QShortcut
        QShortcut(QKeySequence.Find, self, activated=lambda: (self.find.setFocus(), self.find.selectAll()))
        QShortcut(QKeySequence.FindNext, self, activated=lambda: self.find_next())
        self._loaded = self.text.toPlainText()     # the text as the editor holds it (CRLF -> LF)
        self.text.textChanged.connect(self._changed)
        self._changed()

    def _changed(self):
        if self.browser is not None:
            self.browser.setMarkdown(self.text.toPlainText())
        self.changed.emit()

    def find_next(self, needle: str | None = None, backward: bool = False) -> bool:
        needle = self.find.text() if needle is None else needle
        if not needle:
            return False
        flags = QTextDocument.FindFlags()
        if backward:
            flags |= QTextDocument.FindBackward
        if self.case.isChecked():
            flags |= QTextDocument.FindCaseSensitively
        ok = self.text.find(needle, flags)
        if not ok:      # wrap around
            cur = self.text.textCursor()
            cur.movePosition(QTextCursor.End if backward else QTextCursor.Start)
            self.text.setTextCursor(cur)
            ok = self.text.find(needle, flags)
        self.found.setText("" if ok else "not found")
        return ok

    def is_changed(self):
        return self.text.toPlainText() != self._loaded

    def value(self):
        if not self.is_changed():
            return self.d.original, {}
        return self.text.toPlainText(), {}


# ------------------------------------------------------------------------- the dialog
class ShapeEditorDialog(QDialog):
    """The "…" dialog of a structured property: rows, a tree or text, by its shape.

    ``candidates(column_spec)`` lists what a ``ref`` / ``field`` cell offers (the form's controls,
    a dataset's columns); ``base_dir`` is where a ``path`` cell's browse starts (the project)."""

    def __init__(self, title: str, spec: dict, value: str, sibling=lambda n: None, icons=(), parent=None,
                 candidates=None, base_dir=None, icon_names=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setObjectName("bw_shape_editor")
        self.spec = spec
        self.original = value or ""
        self.icons = sorted(icons)
        self.base_dir = base_dir
        self._candidates = candidates
        self._icon_names = icon_names
        self.shape = spec.get("shape", "list")
        lay = QVBoxLayout(self)
        if spec.get("help"):
            note = QLabel(spec["help"])
            note.setProperty("bw_role", "muted")
            note.setWordWrap(True)
            lay.addWidget(note)
        self.text = None
        self.table = None
        self.tree = None
        if self.shape == "text":
            self.editor = _TextEditor(self, spec, self.original, sibling)
            self.text = self.editor.text
            self.resize(820 if self.editor.markdown else 680, 480)
        elif self.shape == "tree":
            self.editor = _TreeEditor(self, spec, self.original, self.icons)
            self.tree = self.editor.tree
            self.resize(560, 460)
        else:
            self.editor = _RowsEditor(self, spec, self.original, sibling, self.icons)
            self.table = self.editor.table
            self.resize(max(560, min(1100, 140 * len(self.editor._cols) + 120)), 480)
        lay.addWidget(self.editor, 1)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def icon_names(self, icon_set):
        if self._icon_names is not None:
            return self._icon_names(icon_set)
        return self.icons

    def candidates(self, col: dict) -> list[str]:
        return list(self._candidates(col)) if self._candidates else []

    def rows(self) -> list[dict]:
        return self.editor.rows() if hasattr(self.editor, "rows") else []

    def is_changed(self) -> bool:
        return self.editor.is_changed()

    def value(self) -> tuple[str, dict]:
        return self.editor.value()


# ------------------------------------------------------------------------- small pickers
def pick_path(parent, mode: str, current: str, base_dir=None) -> str | None:
    """A file or folder chooser; the answer is relative to ``base_dir`` (the project) when inside it."""
    from pathlib import Path
    start = str(Path(base_dir, current)) if (base_dir and current) else (current or str(base_dir or ""))
    if mode == "dir":
        p = QFileDialog.getExistingDirectory(parent, "Choose a folder", start)
    elif mode == "save":
        p, _ = QFileDialog.getSaveFileName(parent, "Choose a file", start)
    else:
        filt = "Pictures (*.png *.jpg *.jpeg *.gif *.svg *.webp);;All files (*)" if mode == "image" else "All files (*)"
        p, _ = QFileDialog.getOpenFileName(parent, "Choose a file", start, filt)
    if not p:
        return None
    return relative_to(p, base_dir)


def relative_to(p: str, base_dir) -> str:
    from pathlib import Path
    if base_dir:
        try:
            return str(Path(p).resolve().relative_to(Path(base_dir).resolve()))
        except ValueError:
            pass
    return p


class DateTimeDialog(QDialog):
    """A calendar (and a time) for a date / time property; relative words (``today+3``, ``now-90m``)
    stay available as text."""

    def __init__(self, title: str, mode: str, value: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setObjectName("bw_datetime_editor")
        self.mode = mode
        lay = QVBoxLayout(self)
        self.line = QLineEdit(value)
        self.line.setObjectName("bw_datetime_text")
        self.cal = self.cal2 = self.time = self.zones = None
        v = value.strip()
        if mode in ("date", "datetime", "range"):
            self.cal = QCalendarWidget()
            lay.addWidget(self.cal)
            d = QDate.fromString(v.split("|")[0].split(" ")[0].split("T")[0], "yyyy-MM-dd")
            if d.isValid():
                self.cal.setSelectedDate(d)
            self.cal.clicked.connect(self._from_widgets)
        if mode == "range":
            self.cal2 = QCalendarWidget()
            lay.addWidget(self.cal2)
            d2 = QDate.fromString(v.split("|")[-1].strip(), "yyyy-MM-dd")
            if d2.isValid():
                self.cal2.setSelectedDate(d2)
            self.cal2.clicked.connect(self._from_widgets)
        if mode in ("time", "datetime"):
            self.time = QTimeEdit()
            self.time.setDisplayFormat("HH:mm")
            m = re.search(r"(\d{1,2}:\d{2})", v)
            if m:
                self.time.setTime(QTime.fromString(m.group(1).zfill(5), "HH:mm"))
            self.time.timeChanged.connect(self._from_widgets)
            lay.addWidget(self.time)
        if mode == "zone":
            try:
                from zoneinfo import available_timezones
                zones = sorted(available_timezones())
            except Exception:
                zones = []
            self.zones = QListWidget()
            self.zones.addItems(zones)
            for i in range(self.zones.count()):
                if self.zones.item(i).text() == v:
                    self.zones.setCurrentRow(i)
            self.line.textEdited.connect(self._filter_zones)
            self.zones.currentTextChanged.connect(lambda t: self.line.setText(t) if t else None)
            lay.addWidget(self.zones, 1)
        words = {"date": ["today", "today+1", "today-1", "today+1w"], "range": ["today-7|today", "today|today+7"],
                 "moment": ["now", "now-1h", "now-1d", "now+10m"], "instant": ["now", "now-95s", "now+10m"],
                 "datetime": ["today 09:00", "now"]}.get(mode, [])
        if words:
            row = QHBoxLayout()
            for wd in words:
                b = QPushButton(wd)
                b.clicked.connect(lambda _=False, wd=wd: self.line.setText(wd))
                row.addWidget(b)
            row.addStretch(1)
            lay.addLayout(row)
        lay.addWidget(self.line)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)

    def _filter_zones(self, t):
        for i in range(self.zones.count()):
            self.zones.item(i).setHidden(t.lower() not in self.zones.item(i).text().lower())

    def _from_widgets(self, *_):
        d = self.cal.selectedDate().toString("yyyy-MM-dd") if self.cal else ""
        t = self.time.time().toString("HH:mm") if self.time else ""
        if self.mode == "range":
            self.line.setText(f"{d}|{self.cal2.selectedDate().toString('yyyy-MM-dd')}")
        elif self.mode == "datetime":
            self.line.setText(f"{d} {t}")
        elif self.mode == "time":
            self.line.setText(t)
        else:
            self.line.setText(d)

    def value(self) -> str:
        return self.line.text().strip()


class ShortcutDialog(QDialog):
    """Press the keys of a shortcut (written as Qt / the controls spell it: ``Ctrl+Shift+S``)."""

    def __init__(self, title: str, value: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setObjectName("bw_shortcut_editor")
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Press the shortcut:"))
        self.keys = QKeySequenceEdit(QKeySequence(value))
        lay.addWidget(self.keys)
        clear = QPushButton("No shortcut")
        clear.clicked.connect(self.keys.clear)
        lay.addWidget(clear)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.original = value

    def value(self) -> str:
        s = self.keys.keySequence().toString(QKeySequence.PortableText)
        return self.original if QKeySequence(self.original) == self.keys.keySequence() else s.split(",")[0].strip()


# ------------------------------------------------------------------------- menu editor
class MenuEditorDialog(QDialog):
    """Edits a MainMenu / PopupMenu's item tree (captions, shortcuts, sub-menus, separators).
    Works on a copy of the component's ``children``; the designer applies it as one undo step."""

    def __init__(self, session, menu_name: str, parent=None):
        super().__init__(parent)
        self.session = session
        self.menu_name = menu_name
        self.setWindowTitle(f"Menu editor — {menu_name}")
        self.setObjectName("bw_menu_editor")
        menu = session.find(menu_name)
        pal = getattr(session, "palette", None)
        #: The menu's item type (``menu_item`` in the palette JSON).
        self.item_type = pal.menu_item_type(menu.get("type")) if pal is not None else "MenuItem"
        self.items = copy.deepcopy(menu.get("children", []))
        lay = QVBoxLayout(self)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels(["Caption", "Shortcut", "Name"])
        self.tree.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        lay.addWidget(self.tree, 1)
        row = QHBoxLayout()
        for text, fn in (("+ Item", self.add_item), ("+ Sub-item", self.add_sub), ("+ Separator", self.add_sep),
                         ("Delete", self.delete), ("▲", lambda: self.move(-1)), ("▼", lambda: self.move(1))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        note = QLabel("Captions: & marks the access key, '-' is a separator. Double-click a cell to edit. "
                      "Each item's on_click handler is set in the Object Inspector.")
        note.setWordWrap(True)
        note.setProperty("bw_role", "muted")
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._fill()
        self.resize(560, 440)

    def _taken(self) -> set:
        names = set(self.session.names())

        def walk(items):
            for it in items:
                names.add(it["name"])
                walk(it.get("children", []))
        walk(self.items)
        return names

    def _fill(self) -> None:
        self.tree.clear()

        def add(parent, items):
            for it in items:
                props = it.get("props", {})
                w = QTreeWidgetItem([props.get("caption", ""), props.get("shortcut", ""), it["name"]])
                w.setFlags(w.flags() | Qt.ItemIsEditable)
                w.setData(0, Qt.UserRole, it["name"])
                (parent.addChild(w) if parent is not None else self.tree.addTopLevelItem(w))
                add(w, it.get("children", []))
        add(None, self.items)
        self.tree.expandAll()

    def _sync_from_tree(self) -> None:
        """Pull edited cells back into self.items (in tree order)."""
        by_name = {}

        def index(items):
            for it in items:
                by_name[it["name"]] = it
                index(it.get("children", []))
        index(self.items)

        def build(w):
            name = w.data(0, Qt.UserRole)
            it = dict(by_name.get(name, {"type": self.item_type, "name": name, "props": {}}))
            props = dict(it.get("props", {}))
            props["caption"] = w.text(0)
            if w.text(1).strip():
                props["shortcut"] = w.text(1).strip()
            else:
                props.pop("shortcut", None)
            it["props"] = dict(sorted(props.items()))
            new_name = w.text(2).strip() or name
            it["name"] = new_name
            kids = [build(w.child(i)) for i in range(w.childCount())]
            if kids:
                it["children"] = kids
            else:
                it.pop("children", None)
            return it
        self.items = [build(self.tree.topLevelItem(i)) for i in range(self.tree.topLevelItemCount())]

    def _new(self, caption: str) -> dict:
        self._sync_from_tree()
        base = "mnu_sep" if caption == "-" else "mnu_item1"
        name = self.session.unique_name(base, self._taken())
        return {"type": self.item_type, "name": name, "props": {"caption": caption}}

    def _locate(self, name: str):
        def go(items):
            for i, it in enumerate(items):
                if it["name"] == name:
                    return items, i
                r = go(it.get("children", []))
                if r:
                    return r
            return None
        return go(self.items)

    def _current(self) -> str | None:
        w = self.tree.currentItem()
        return w.data(0, Qt.UserRole) if w else None

    def _select(self, name: str) -> None:
        it = QTreeWidgetItemIterator(self.tree)
        while it.value():
            if it.value().data(0, Qt.UserRole) == name:
                self.tree.setCurrentItem(it.value())
                return
            it += 1

    def add_item(self, caption: str = "Item"):
        it = self._new(caption if isinstance(caption, str) else "Item")
        cur = self._current()
        loc = self._locate(cur) if cur else None
        if loc:
            loc[0].insert(loc[1] + 1, it)
        else:
            self.items.append(it)
        self._fill()
        self._select(it["name"])

    def add_sep(self):
        self.add_item("-")

    def add_sub(self):
        it = self._new("Item")
        cur = self._current()
        loc = self._locate(cur) if cur else None
        if loc:
            loc[0][loc[1]].setdefault("children", []).append(it)
        else:
            self.items.append(it)
        self._fill()
        self._select(it["name"])

    def delete(self):
        self._sync_from_tree()
        cur = self._current()
        loc = self._locate(cur) if cur else None
        if loc:
            del loc[0][loc[1]]
        self._fill()

    def move(self, d: int):
        self._sync_from_tree()
        cur = self._current()
        loc = self._locate(cur) if cur else None
        if not loc:
            return
        lst, i = loc
        j = i + d
        if 0 <= j < len(lst):
            lst[i], lst[j] = lst[j], lst[i]
        self._fill()
        self._select(cur)

    def result_items(self) -> list:
        self._sync_from_tree()
        return self.items


class PagesEditorDialog(QDialog):
    """Edits a page control's pages (Tabs, TuiTabs): add, delete, rename, reorder. Works on a copy
    of the control's ``children`` (each page keeps the controls on it); the designer applies it as one undo step."""

    def __init__(self, session, control: str, page_type: str, parent=None):
        super().__init__(parent)
        self.session = session
        self.control = control
        self.page_type = page_type
        self.setWindowTitle(f"Pages — {control}")
        self.setObjectName("bw_pages_editor")
        self.pages = copy.deepcopy(session.find(control).get("children", []))
        lay = QVBoxLayout(self)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Caption", "Icon", "Name"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.itemChanged.connect(self._edited)
        lay.addWidget(self.table, 1)
        row = QHBoxLayout()
        for text, fn in (("+ Page", self.add_page), ("Delete", self.delete), ("▲", lambda: self.move(-1)),
                         ("▼", lambda: self.move(1))):
            b = QPushButton(text)
            b.clicked.connect(fn)
            row.addWidget(b)
        row.addStretch(1)
        lay.addLayout(row)
        note = QLabel("Double-click a caption or icon to change it. Deleting a page deletes the controls on it "
                      "(Edit > Undo brings them back).")
        note.setWordWrap(True)
        note.setProperty("bw_role", "muted")
        lay.addWidget(note)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self._fill()
        self.resize(520, 380)

    def _fill(self, select: int | None = None) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self.pages))
        for r, p in enumerate(self.pages):
            props = p.get("props", {})
            cells = [props.get("caption", ""), props.get("icon", ""), p["name"]]
            for c, text in enumerate(cells):
                it = QTableWidgetItem(str(text))
                if c == 2:
                    it.setFlags(it.flags() & ~Qt.ItemIsEditable)
                self.table.setItem(r, c, it)
        self.table.blockSignals(False)
        if select is not None and 0 <= select < len(self.pages):
            self.table.selectRow(select)

    def _edited(self, it) -> None:
        key = {0: "caption", 1: "icon"}.get(it.column())
        if key is None:
            return
        props = self.pages[it.row()].setdefault("props", {})
        if it.text():
            props[key] = it.text()
        else:
            props.pop(key, None)

    def _row(self) -> int:
        rows = self.table.selectionModel().selectedRows()
        return rows[0].row() if rows else -1

    def add_page(self) -> None:
        taken = set(self.session.names()) | {p["name"] for p in self.pages}
        name = self.session.unique_name("tab1", taken)
        self.pages.append({"type": self.page_type, "name": name, "bounds": [0, 0, 100, 100],
                           "anchors": ["Left", "Top"], "props": {"caption": f"Page {len(self.pages) + 1}"}})
        self._fill(len(self.pages) - 1)

    def delete(self) -> None:
        r = self._row()
        if r < 0:
            return
        del self.pages[r]
        self._fill(min(r, len(self.pages) - 1))

    def move(self, d: int) -> None:
        r = self._row()
        if r < 0 or not 0 <= r + d < len(self.pages):
            return
        self.pages[r], self.pages[r + d] = self.pages[r + d], self.pages[r]
        self._fill(r + d)

    def result_pages(self) -> list:
        return self.pages
