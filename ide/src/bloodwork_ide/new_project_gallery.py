"""Projects > New Project…: a project gallery.

Left: categories. Middle: large tiles (an icon drawn in code, a title, one line). Below: the chosen tile's
description with "Runs on", "Palette" and "Example" lines, then the name and where the project goes. The
kinds: a Visual Blood app (forms), a Bloodcell app in code, a terminal UI app, a console program, and copies of
the sample projects (Bloodwork's ``projects/`` and Bloodcell's ``examples/``).

Keyboard: arrows move between tiles, Tab between the panes, Enter or a double-click creates. The last
category and tile are remembered (the IDE's config; outside the IDE a small JSON in the config folder).

The public API the shell and the self-tests use: ``group`` (one hidden radio button per tile, ``.kind`` = the
tile id; checking one selects that tile), ``name``, ``where``, ``kind()``, ``target()``, ``created`` and ``_ok()``.
"""

from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from qtpy.QtCore import QPointF, QRectF, QSize, Qt, Signal
from qtpy.QtGui import QColor, QFont, QPainter, QPainterPath, QPen
from qtpy.QtWidgets import (QAbstractItemView, QButtonGroup, QDialog, QDialogButtonBox, QFormLayout,
                            QHBoxLayout, QLabel, QLineEdit, QListView, QListWidget, QListWidgetItem, QRadioButton,
                            QStyle, QStyledItemDelegate, QVBoxLayout, QWidget)

ROLE_TILE = Qt.UserRole + 1
ALL = "All projects"
CATEGORIES = [ALL, "Visual Blood", "Code", "Console", "Samples"]


class Tile:
    """One gallery entry. ``make``: how it is created — ``blood:<kind>`` (a new Blood package of that kind) or
    ``bsample:<folder>`` (a copy of a sample package)."""

    __slots__ = ("id", "title", "short", "description", "runs_on", "palette", "example", "glyph", "color", "cats",
                 "make", "where", "planned")

    def __init__(self, id, title, short, description, runs_on, palette, example, glyph, color, cats, make,
                 where="projects", planned=""):
        self.id, self.title, self.short, self.description = id, title, short, description
        self.runs_on, self.palette, self.example = runs_on, palette, example
        self.glyph, self.color, self.cats, self.make, self.where, self.planned = glyph, color, cats, make, where, planned



# ----------------------------------------------------------------------------- Bloodwork: Blood projects only
_RUNS = "Linux, Android, Web; Windows and macOS (bundle)"
BLOOD_TILES = [
    Tile("forms", "Visual Blood app", "Forms designed in the Form Designer, code in Blood",
         "A desktop / phone app made with Visual Blood: design the form (Tool Palette, Object Inspector), write the "
         "handlers in Blood (frmMain). F9 runs it on the chosen Target: Linux, Android, the browser, or a "
         "Windows / macOS bundle.", _RUNS, "Every Tool Palette page", "A calculator, an order form, a dashboard",
         "window", "#DC1F3A", ("Visual Blood",), "blood:forms"),
    Tile("code", "Bloodcell app in code", "A screen written in Blood with cell.Ui",
         "An app written as code: a state struct, `view` draws it with cell.Ui (rows, columns and every component), "
         "`on` changes it for each event. The same targets as a Visual Blood app.", _RUNS, "All components as calls",
         "A tool, a game screen, a settings app", "code", "#F59E0B", ("Code",), "blood:code"),
    Tile("tui", "Terminal UI app", "Full-screen terminal forms, designed on a character grid",
         "A Blood app for the terminal made like a form: put Bloodcell TUI controls (edits, lists, tables, trees, "
         "tabs, menus, dialogs, charts, gauges...) on a character grid from the TUI palette page and write the "
         "handlers in Blood (frmMain.ui). F9 builds it and runs it in the Terminal pane; it runs in any terminal, "
         "also over SSH. Terminal widgets from batatui (MIT).", "Linux and macOS terminals, SSH",
         "TUI page", "A server console, an installer, a system monitor", "terminal", "#0F766E", ("Terminal",),
         "blood:tui"),
    Tile("console", "Console app", "A Blood program for the terminal",
         "A plain Blood program with `main`: prints, reads files, runs from the terminal. No window.",
         "Linux (and every Blood target)", "None", "A converter, a build script", "terminal", "#6B7280",
         ("Console",), "blood:console"),
]


def _blood_samples() -> list[Tile]:
    from . import bloodgen, bloodgen_tui  # noqa: F401
    out = []
    from .paths import sample_roots
    for root in sample_roots():
        for d in sorted(root.glob("*")):
            if not (d / "package.blood").is_file():
                continue
            tui = bloodgen_tui.is_tui_project(d)
            kind = "a terminal app (TUI)" if tui else \
                "a Visual Blood form" if (d / "main_form.form").is_file() else "a Bloodcell app in code"
            out.append(Tile(f"bsample:{d}", d.name.replace("_", " ").replace("-", " ").title(), f"Sample: {kind}",
                            f"A copy of the sample `{d.name}` ({kind}) under your project's name.",
                            "Any terminal, SSH" if tui else _RUNS, "TUI page" if tui else "Its controls", d.name,
                            "terminal" if tui else "folder", "#0F766E" if tui else "#A855F7",
                            ("Samples", "Terminal") if tui else ("Samples",), f"bsample:{d}"))
    return out


def all_tiles() -> list[Tile]:
    return BLOOD_TILES + _blood_samples()


# ----------------------------------------------------------------------------- remembered choice
def _store_path() -> Path:
    from .launcher import conf_dir
    return Path(conf_dir()) / "new_project.json"


def conf_get(key: str, default):
    if os.environ.get("SPYDER_CONFDIR"):   # inside the IDE: its config (the launcher points Spyder at it)
        try:
            from spyder.config.manager import CONF
            return CONF.get("bloodwork", key, default)
        except Exception:  # noqa: BLE001
            pass
    try:
        return json.loads(_store_path().read_text()).get(key, default)
    except (OSError, ValueError):
        return default


def conf_set(key: str, value) -> None:
    if os.environ.get("SPYDER_CONFDIR"):
        try:
            from spyder.config.manager import CONF
            CONF.set("bloodwork", key, value)
            return
        except Exception:  # noqa: BLE001
            pass
    try:
        p = _store_path()
        data = json.loads(p.read_text()) if p.is_file() else {}
        data[key] = value
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(data, indent=1))
    except (OSError, ValueError):
        pass


# ----------------------------------------------------------------------------- glyphs
def paint_glyph(p: QPainter, r: QRectF, glyph: str, color: str, enabled: bool = True) -> None:
    """A rounded colour square with a white line drawing of the kind."""
    c = QColor(color if enabled else "#9CA3AF")
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(c)
    p.drawRoundedRect(r, 10, 10)
    pen = QPen(QColor("#ffffff"), max(1.6, r.width() / 22), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)
    x, y, w, h = r.x(), r.y(), r.width(), r.height()

    def R(a, b, cw, ch, rad=2.0):  # noqa: N802 - a rect in 0..1 units of the glyph box
        p.drawRoundedRect(QRectF(x + a * w, y + b * h, cw * w, ch * h), rad, rad)

    def L(a, b, c2, d):  # noqa: N802
        p.drawLine(QPointF(x + a * w, y + b * h), QPointF(x + c2 * w, y + d * h))

    if glyph == "window":
        R(.2, .25, .6, .5)
        L(.2, .37, .8, .37)
        L(.3, .5, .55, .5)
        L(.3, .6, .45, .6)
    elif glyph == "globe":
        p.drawEllipse(QRectF(x + .24 * w, y + .24 * h, .52 * w, .52 * h))
        L(.24, .5, .76, .5)
        p.drawEllipse(QRectF(x + .39 * w, y + .24 * h, .22 * w, .52 * h))
    elif glyph == "server":
        R(.25, .22, .5, .22)
        R(.25, .52, .5, .22)
        L(.33, .33, .4, .33)
        L(.33, .63, .4, .63)
    elif glyph == "phone":
        R(.36, .18, .28, .64, 4)
        L(.46, .73, .54, .73)
    elif glyph == "tiles":
        R(.2, .22, .3, .56)
        R(.55, .22, .25, .26)
        R(.55, .52, .25, .26)
    elif glyph == "terminal":
        R(.18, .24, .64, .52)
        L(.28, .4, .36, .48)
        L(.36, .48, .28, .56)
        L(.42, .57, .55, .57)
    elif glyph == "prompt":
        L(.25, .35, .4, .5)
        L(.4, .5, .25, .65)
        L(.47, .66, .72, .66)
    elif glyph == "device":
        R(.2, .27, .6, .46, 5)
        R(.27, .34, .46, .32, 2)
    elif glyph == "chip":
        R(.3, .3, .4, .4, 3)
        for t in (.38, .5, .62):
            L(t, .2, t, .3)
            L(t, .7, t, .8)
            L(.2, t, .3, t)
            L(.7, t, .8, t)
    elif glyph == "grid":
        for i in range(3):
            for j in range(3):
                R(.22 + i * .2, .22 + j * .2, .14, .14, 1.5)
    elif glyph == "db":
        p.drawEllipse(QRectF(x + .27 * w, y + .2 * h, .46 * w, .16 * h))
        L(.27, .28, .27, .72)
        L(.73, .28, .73, .72)
        path = QPainterPath()
        path.moveTo(x + .27 * w, y + .72 * h)
        path.quadTo(x + .5 * w, y + .86 * h, x + .73 * w, y + .72 * h)
        p.drawPath(path)
    elif glyph == "gear":
        p.drawEllipse(QRectF(x + .32 * w, y + .32 * h, .36 * w, .36 * h))
        for a, b, c2, d in ((.5, .18, .5, .3), (.5, .7, .5, .82), (.18, .5, .3, .5), (.7, .5, .82, .5)):
            L(a, b, c2, d)
    p.restore()



def _theme_tokens(dark: bool) -> dict:
    """The IDE theme's card colours (ZED tokens); plain neutrals outside the IDE (tests, a bare dialog)."""
    try:
        from .spyder_patches import current_theme
        from .theme import ZED, is_smooth
        mode = current_theme()
        if (mode == "dark") == dark:
            return dict(ZED[mode], _smooth=is_smooth())
    except Exception:  # noqa: BLE001
        pass
    if dark:
        return {"accent": "#3b82f6", "element": "#2a2a2a", "element_selected": "#1e3a5f", "element_hover": "#333333",
                "border": "#444444", "text": "#f2f2f2", "text_muted": "#a3a3a3"}
    return {"accent": "#3b82f6", "element": "#ffffff", "element_selected": "#e8f0fe", "element_hover": "#f5f5f4",
            "border": "#e3ded6", "text": "#252525", "text_muted": "#6b6b6b"}

class TileDelegate(QStyledItemDelegate):
    W, H = 250, 92

    def __init__(self, dialog):
        super().__init__(dialog)
        self.dialog = dialog

    def sizeHint(self, option, index):  # noqa: N802
        return QSize(self.W, self.H)

    def paint(self, p, option, index):
        tile: Tile = index.data(ROLE_TILE)
        if tile is None:
            return
        pal = self.dialog.palette()
        dark = pal.window().color().lightness() < 128
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(option.rect).adjusted(4, 4, -4, -4)
        selected = bool(option.state & QStyle.State_Selected)
        hover = bool(option.state & QStyle.State_MouseOver)
        z = _theme_tokens(dark)
        accent = QColor(z.get("accent_text", z["accent"]))
        bg = QColor(z["element"])
        if selected:
            bg = QColor(z["element_selected"])
        elif hover:
            bg = QColor(z["element_hover"])
        p.setPen(QPen(accent if selected else QColor(z["border"]), 2 if selected else 1))
        p.setBrush(bg)
        rad = 12 if z.get("_smooth") else 8
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), rad, rad)
        planned = bool(tile.planned)
        if planned:
            p.setOpacity(0.5)
        icon = QRectF(r.left() + 12, r.top() + 12, 44, 44)
        paint_glyph(p, icon, tile.glyph, tile.color, enabled=not planned)
        tx = icon.right() + 12
        tf = QFont(option.font)
        tf.setBold(True)
        tf.setPointSizeF(max(9.5, option.font.pointSizeF() + 0.5))
        p.setFont(tf)
        p.setPen(QColor(z["text"]))
        tw = r.right() - tx - 8
        p.drawText(QRectF(tx, r.top() + 10, tw, 22), int(Qt.AlignLeft | Qt.AlignVCenter),
                   p.fontMetrics().elidedText(tile.title, Qt.ElideRight, int(tw)))
        sf = QFont(option.font)
        sf.setPointSizeF(max(8.0, option.font.pointSizeF() - 0.5))
        p.setFont(sf)
        p.setPen(QColor(z["text_muted"]))
        # Two lines at most, clear of the badge in the bottom-right corner.
        p.drawText(QRectF(tx, r.top() + 33, r.right() - tx - 10, r.bottom() - 20 - (r.top() + 33)),
                   int(Qt.AlignLeft | Qt.AlignTop | Qt.TextWordWrap), tile.short)
        p.setOpacity(1.0)
        badge = f"PLANNED · {tile.planned}" if planned else ("SAMPLE" if tile.make.startswith("bsample:") else "")
        if badge:
            bf = QFont(option.font)
            bf.setPointSizeF(6.8)
            bf.setBold(True)
            p.setFont(bf)
            fm = p.fontMetrics()
            bw = (fm.horizontalAdvance(badge) if hasattr(fm, "horizontalAdvance") else fm.width(badge)) + 10
            br = QRectF(r.right() - bw - 8, r.bottom() - 17, bw, 12)
            col = QColor("#8a8a8a" if planned else tile.color)
            fill = QColor(col)
            fill.setAlpha(40)
            p.setPen(Qt.NoPen)
            p.setBrush(fill)
            p.drawRoundedRect(br, 6, 6)
            p.setPen(col)
            p.drawText(br, int(Qt.AlignCenter), badge)
        p.restore()


class TileList(QListWidget):
    sig_activate = Signal()

    def keyPressEvent(self, e):  # noqa: N802
        if e.key() in (Qt.Key_Return, Qt.Key_Enter):
            self.sig_activate.emit()
            return
        super().keyPressEvent(e)


NAME_RE = re.compile(r"[a-z][a-z0-9_-]*")


class NewProjectGallery(QDialog):
    def __init__(self, parent, root: Path):
        super().__init__(parent)
        self.setWindowTitle("New Bloodwork Project")
        self.setObjectName("bw_new_project")
        self.root = Path(root)
        self.tiles = all_tiles()
        self.created: dict | None = None
        self._syncing = False

        outer = QVBoxLayout(self)
        top = QHBoxLayout()
        self.cats = QListWidget()
        self.cats.setObjectName("bw_new_project_categories")
        self.cats.setFixedWidth(170)
        for c in CATEGORIES:
            n = len(self._in(c))
            it = QListWidgetItem(f"{c}  ({n})" if c != ALL else c)
            it.setData(Qt.UserRole, c)
            self.cats.addItem(it)
        top.addWidget(self.cats)
        self.list = TileList()
        self.list.setObjectName("bw_new_project_tiles")
        self.list.setViewMode(QListView.IconMode)
        self.list.setResizeMode(QListView.Adjust)
        self.list.setMovement(QListView.Static)
        self.list.setSpacing(2)
        self.list.setUniformItemSizes(True)
        self.list.setSelectionMode(QAbstractItemView.SingleSelection)
        self.list.setMouseTracking(True)
        self.list.setItemDelegate(TileDelegate(self))
        self.list.setMinimumWidth(3 * TileDelegate.W + 30)
        top.addWidget(self.list, 1)
        outer.addLayout(top, 1)

        # The chosen tile: what it is, then its fields.
        self.title = QLabel()
        tf = QFont(self.font())
        tf.setBold(True)
        tf.setPointSizeF(tf.pointSizeF() + 2)
        self.title.setFont(tf)
        self.desc = QLabel()
        self.desc.setWordWrap(True)
        self.facts = QLabel()
        self.facts.setWordWrap(True)
        self.facts.setTextFormat(Qt.RichText)
        outer.addWidget(self.title)
        outer.addWidget(self.desc)
        outer.addWidget(self.facts)
        form = QFormLayout()
        self.name = QLineEdit()
        self.name.setObjectName("bw_new_project_name")
        self.name.setPlaceholderText("my-app  (lowercase letters, digits, - or _)")
        form.addRow("Name", self.name)
        self.where = QLabel()
        self.where.setProperty("bw_role", "muted")
        self.where.setTextInteractionFlags(Qt.TextSelectableByMouse)
        form.addRow("Location", self.where)
        outer.addLayout(form)
        self.error = QLabel("")
        self.error.setStyleSheet("color: #e06c75;")
        outer.addWidget(self.error)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_button = bb.button(QDialogButtonBox.Ok)
        self.ok_button.setText("Create")
        bb.accepted.connect(self._ok)
        bb.rejected.connect(self.reject)
        outer.addWidget(bb)

        # The old dialog's radio buttons, hidden: scripts pick a kind with them.
        self.group = QButtonGroup(self)
        self._radios = QWidget(self)
        self._radios.hide()
        for t in self.tiles:
            rb = QRadioButton(t.title, self._radios)
            rb.kind = t.id
            self.group.addButton(rb)
        self.group.buttonToggled.connect(lambda b, on: on and not self._syncing and self.select_tile(b.kind))

        self.cats.currentRowChanged.connect(self._filter)
        self.list.currentItemChanged.connect(lambda *_: self._tile_changed())
        self.list.itemDoubleClicked.connect(lambda *_: self._ok())
        self.list.sig_activate.connect(self._ok)
        self.name.textChanged.connect(lambda *_: self._update_where())
        self.name.returnPressed.connect(self._ok)
        self.setTabOrder(self.cats, self.list)
        self.setTabOrder(self.list, self.name)

        cat = conf_get("new_project_category", ALL)
        self.cats.setCurrentRow(CATEGORIES.index(cat) if cat in CATEGORIES else 0)
        self._filter(self.cats.currentRow())
        if not self.select_tile(conf_get("new_project_tile", "forms")):
            self._select_first()
        self.list.setFocus()
        self.resize(1040, 720)

    # ------------------------------------------------------------------ tiles
    def _in(self, cat: str) -> list[Tile]:
        return [t for t in self.tiles if cat == ALL or cat in t.cats]

    def visible_tiles(self) -> list[Tile]:
        return [self.list.item(i).data(ROLE_TILE) for i in range(self.list.count())]

    def current_tile(self) -> Tile | None:
        it = self.list.currentItem()
        return it.data(ROLE_TILE) if it is not None else None

    def _filter(self, row: int) -> None:
        cat = CATEGORIES[row] if 0 <= row < len(CATEGORIES) else ALL
        keep = self.current_tile()
        self.list.clear()
        for t in self._in(cat):
            it = QListWidgetItem()
            it.setData(ROLE_TILE, t)
            it.setToolTip(f"{t.title}: {t.short}")
            it.setSizeHint(QSize(TileDelegate.W, TileDelegate.H))
            self.list.addItem(it)
        conf_set("new_project_category", cat)
        if keep is None or not self.select_tile(keep.id, switch_category=False):
            self._select_first()

    def _select_first(self) -> None:
        if self.list.count():
            self.list.setCurrentRow(0)

    def select_tile(self, tile_id: str, switch_category: bool = True) -> bool:
        for i in range(self.list.count()):
            if self.list.item(i).data(ROLE_TILE).id == tile_id:
                self.list.setCurrentRow(i)
                return True
        if switch_category and any(t.id == tile_id for t in self.tiles):
            self.cats.setCurrentRow(0)   # All projects shows every tile
            return self.select_tile(tile_id, switch_category=False)
        return False

    def _tile_changed(self) -> None:
        t = self.current_tile()
        if t is None:
            return
        conf_set("new_project_tile", t.id)
        self._syncing = True
        for b in self.group.buttons():
            if b.kind == t.id:
                b.setChecked(True)
        self._syncing = False
        self.title.setText(t.title + (f"   (planned: stage {t.planned})" if t.planned else ""))
        self.desc.setText(t.description)
        self.facts.setText(f"<b>Runs on:</b> {t.runs_on}<br><b>Palette:</b> {t.palette}<br><b>Example:</b> {t.example}")
        self.ok_button.setEnabled(not t.planned)
        self.name.setPlaceholderText(self._suggest(t) + "   (lowercase letters, digits, - or _)")
        self._update_where()
        self.error.setText("")

    def _suggest(self, t: Tile) -> str:
        base = {"forms": "my-app", "code": "my-app", "tui": "my-tui", "console": "my-tool"}.get(t.id)
        if base is None and ":" in t.make:
            # a sample: its folder name (the tile's make holds the full path), as a valid project name
            stem = re.sub(r"[^a-z0-9_-]+", "-", Path(t.make.split(":", 1)[1]).name.lower()).strip("-_")
            base = "my-" + stem if stem else None
        return base or "my-app"

    # ------------------------------------------------------------------ fields
    def kind(self) -> str:
        t = self.current_tile()
        return t.id if t else "forms"

    def _base(self, t: Tile | None) -> Path:
        # New projects go in the projects folder ($BLOODWORK_PROJECTS, else Bloodwork's projects/): put it in a
        # Blood workspace together with Bloodcell so the `cell` path dependency resolves (see the install docs).
        from .paths import projects_dir
        return projects_dir()

    def target(self) -> Path:
        t = self.current_tile()
        name = self.name.text().strip() or (self._suggest(t) if t else "my-app")
        return self._base(t) / name

    def _update_where(self) -> None:
        self.where.setText(str(self.target()))

    # ------------------------------------------------------------------ create
    def _ok(self) -> None:
        t = self.current_tile()
        if t is None or t.planned:
            self.error.setText("This kind is planned and cannot be created yet." if t else "Choose a project kind.")
            return
        name = self.name.text().strip()
        if not name:
            name = self._suggest(t)
            self.name.setText(name)
        if not NAME_RE.fullmatch(name):
            self.error.setText("Use lowercase letters, digits, - or _, starting with a letter.")
            return
        target = self.target()
        if target.exists():
            self.error.setText(f"{target} already exists.")
            return
        try:
            self.created = create(t, target)
        except Exception as exc:  # noqa: BLE001
            self.error.setText(str(exc))
            return
        self.accept()


def create(t: Tile, target: Path) -> dict:
    """Makes the project for tile ``t`` at ``target``; returns ``{"dir": ...}``."""
    kind, _, arg = t.make.partition(":")
    if kind == "blood":
        return new_blood_project(arg, target)
    if kind == "bsample":
        return copy_blood_sample(Path(arg), target)
    raise ValueError(f"cannot create {t.id}")


# ----------------------------------------------------------------------------- Bloodwork: Blood projects
def _cell_dep(target: Path) -> str:
    from .bloodgen import cell_dep
    return cell_dep(target)


def new_blood_project(kind: str, target: Path) -> dict:
    """A new Blood project: a Visual Blood form app, a Bloodcell app in code, or a console program."""
    from . import bloodgen
    if kind == "forms":
        return bloodgen.new_project(target)
    if kind == "tui":
        from . import bloodgen_tui
        made = bloodgen_tui.new_project(target)
        return {**made, "template": "blood:tui"}
    target.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^a-z0-9_]", "_", target.name.lower()).strip("_") or "app"
    if kind == "console":
        (target / "package.blood").write_text(
            f'Package {{\n    name: "{name}"\n    version: "0.1.0"\n    entry: "{name}.main"\n'
            f'    caps: [.Fs, .Stdio, .Env, .Process, .Clock, .Net, .Tty, .Random]\n}}\n', encoding="utf-8")
        (target / "main.blood").write_text(
            f'namespace {name}\n\npub fn main() -> u8 {{\n    provide {{ std.sys.Host }} {{ run() }}\n}}\n\n'
            f'fn run() -> u8 needs {{ std.sys.Stdio }} {{\n    std.sys.Stdio.println("Hello from Blood")\n    0u8\n}}\n',
            encoding="utf-8")
        return {"dir": str(target), "template": "blood:console"}
    (target / "package.blood").write_text(
        f'Package {{\n    name: "{name}"\n    version: "0.1.0"\n    entry: "{name}.main"\n    caps: [.Fs]\n    deps: [\n'
        f'        Dep {{ name: "ui", source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }}\n'
        f'        {_cell_dep(target)}\n    ]\n}}\n', encoding="utf-8")
    title = target.name.replace("_", " ").replace("-", " ").title()
    (target / "main.blood").write_text(f"""namespace {name}

// A Bloodcell app written in Blood: the state, how it looks (view) and what each event does (on).

pub struct App {{
    count: i64 = 0
    name: str = ""
}}

impl cell.App for App {{
    fn view(s: Self, mut ui: cell.Ui) {{
        ui.col(cell.Layout {{ gap: 12.0, pad: 20.0 }}) {{ mut ui =>
            ui.title("{title}")
            ui.text_box("name", s.name, "Your name")
            ui.label(if s.name == "" {{ "Count: ${{s.count}}" }} else {{ "${{s.name}}: ${{s.count}}" }})
            ui.row(cell.Layout {{ gap: 8.0 }}) {{ mut ui =>
                ui.button("minus", "−")
                ui.primary("plus", "+")
            }}
        }}
    }}

    fn on(mut s: Self, e: cell.Event) {{
        if e.pressed("plus") {{ s.count = s.count + 1 }}
        if e.pressed("minus") {{ s.count = s.count - 1 }}
        if e.changed("name") {{ s.name = e.text.clone() }}
    }}
}}

pub fn main() -> u8 {{
    provide {{ std.sys.SystemFs }} {{ provide {{ ui.WindowHost }} {{ cell.run("{title}", 400.0, 320.0, App {{}}) }} }}
}}
""", encoding="utf-8")
    return {"dir": str(target), "template": "blood:code"}


def copy_blood_sample(src: Path, target: Path) -> dict:
    """A Blood sample under a new name: its files (not build output), the package and namespace renamed, the
    Bloodcell dependency pointed at from the new place."""
    shutil.copytree(src, target, ignore=shutil.ignore_patterns(".bloodwork", ".blood", "package.lock"))
    old_ns = None
    for f in target.rglob("*.blood"):
        m = re.search(r"^namespace\s+(\S+)", f.read_text(encoding="utf-8"), re.M)
        if m:
            old_ns = m.group(1)
            break
    new = re.sub(r"[^a-z0-9_]", "_", target.name.lower()).strip("_") or "app"
    for f in target.rglob("*.blood"):
        text = f.read_text(encoding="utf-8")
        if f.name == "package.blood":
            text = re.sub(r'name:\s*"[^"]*"', f'name: "{new}"', text, count=1)
            text = re.sub(r'entry:\s*"[^".]*\.', f'entry: "{new}.', text, count=1)
            text = re.sub(r'Dep \{ name: "bloodcell", source: \.Path \{ path: "[^"]*" \}, allow_ffi: true \}', _cell_dep(target), text)
            if '"bloodcell_tui"' in text:
                from . import bloodgen_tui
                text = re.sub(r'Dep \{ name: "bloodcell_tui"[^\n]*\n\s*Dep \{ name: "batatui"[^\n]*', bloodgen_tui.tui_dep(target), text)
        elif old_ns:
            text = re.sub(rf"^namespace {re.escape(old_ns)}\b", f"namespace {new}", text, flags=re.M)
        f.write_text(text, encoding="utf-8")
    return {"dir": str(target), "template": f"bsample:{src.name}"}
