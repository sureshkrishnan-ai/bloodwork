"""Component Palette (Spyder plugin): a category combo (every palette page, with counts), a search box
over all controls (name and description), Favourites / Recent / All chips, and a virtualised strip of
colourful control icons (each control's own palette icon on a softly tinted rounded square, coloured
by category; see :data:`CATEGORY_COLOURS`).

Pages and controls come from ``bloodcli.palette`` (the controls plus the page layout). Each project kind gets its
own palette (Forms: the Bloodcell pages; TUI: the TUI page).
Click a control then click the form (Shift keeps the tool), drag it onto the form, or double-click
it to drop it on the form at once. Favourites (right-click) and Recent live in the IDE config.
"""

from __future__ import annotations

import re

from qtpy.QtCore import QAbstractListModel, QMimeData, QModelIndex, QPoint, QRect, QRectF, QSize, Qt, Signal
from qtpy.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPixmap
from qtpy.QtWidgets import (QAbstractItemView, QApplication, QButtonGroup, QComboBox, QHBoxLayout, QLabel,
                            QLineEdit, QListView, QMenu, QPushButton, QSizePolicy, QStyle, QStyledItemDelegate,
                            QToolButton, QVBoxLayout, QWidget)
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..designer_canvas import PALETTE_MIME
from . import icon

TOOLBAR_ID = "bw_palette_toolbar"
ICON_PX = 20          # the control glyph
TILE_PX = 28          # the tinted rounded square behind it
BUTTON_PX = 34        # one grid cell
MAX_HINT_W = 760
MIN_HINT_W = 220
RECENT_MAX = 16
KIND_LABEL = {"forms": "Form", "tui": "TUI form", "console": "Console", "firmware": "Firmware"}

# --------------------------------------------------------------------------- category colours
#: The one table mapping colour groups to (dark-theme, light-theme) colours. Mid tones that read on
#: both the Graphite and the One Light backgrounds; the tile is the colour at low alpha.
CATEGORY_COLOURS = {
    "inputs": ("#60a5fa", "#2563eb"),       # blues
    "data": ("#2dd4bf", "#0d9488"),         # teals
    "charts": ("#fb923c", "#ea580c"),       # orange
    "charts2": ("#f472b6", "#db2777"),      # pink
    "layout": ("#a78bfa", "#7c3aed"),       # violets
    "media": ("#f87171", "#dc2626"),        # reds
    "dates": ("#fbbf24", "#d97706"),        # amber
    "navigation": ("#818cf8", "#4f46e5"),   # indigo
    "system": ("#9ca3af", "#64748b"),       # grey
}
#: Palette page -> colour group (pages not listed fall back by keyword, then to "system").
PAGE_GROUP = {
    "Inputs": "inputs", "Pickers": "inputs", "Choices": "inputs", "Buttons": "inputs",
    "Typography": "inputs", "Editor": "inputs", "Settings": "inputs", "Account": "inputs",
    "Onboarding": "inputs", "Standard": "inputs", "Additional": "inputs", "Fluent": "inputs",
    "Data": "data", "Data Display": "data", "Lists": "data", "Tables": "data", "Reports": "data",
    "Documents": "data", "Files": "data", "Finance": "data",
    "Charts": "charts", "HMI": "charts", "Dashboard": "charts2", "Industrial": "charts2",
    "Canvas": "charts2", "AI & Agents": "charts2",
    "Layout": "layout", "Shell": "layout", "Overlays": "layout", "Pages": "layout",
    "Common Controls": "layout", "Misc": "layout", "Flat": "layout", "Qt": "layout",
    "Media": "media", "Motion": "media", "GPU": "media",
    "Calendar": "dates", "Feedback": "dates",
    "Navigation": "navigation", "Menus": "navigation", "Maps": "navigation", "Internet": "navigation",
    "Chat & Messaging": "navigation", "Collaboration": "navigation",
    "System": "system", "Security": "system", "Dialogs": "system", "Utilities": "system",
    "Developer": "system", "TUI": "system",
}


def group_of(page: str) -> str:
    if page in PAGE_GROUP:
        return PAGE_GROUP[page]
    low = page.lower()
    for key, grp in (("input", "inputs"), ("data", "data"), ("chart", "charts"), ("layout", "layout"),
                     ("media", "media"), ("date", "dates"), ("calendar", "dates"), ("nav", "navigation")):
        if key in low:
            return grp
    return "system"


def category_colour(page: str, theme: str = "dark") -> QColor:
    dark, light = CATEGORY_COLOURS[group_of(page)]
    return QColor(light if theme == "light" else dark)


def _theme() -> str:
    try:
        from ..spyder_patches import current_theme
        return current_theme()
    except Exception:  # noqa: BLE001
        return "dark"


def is_monochrome(img: QImage) -> bool:
    """True when every clearly coloured pixel has (about) one hue: a glyph we may re-tint."""
    hues = []
    for y in range(0, img.height(), 2):
        for x in range(0, img.width(), 2):
            c = img.pixelColor(x, y)
            if c.alpha() > 120 and c.hsvSaturationF() > 0.25:
                hues.append(c.hsvHue())
    if not hues:
        return True
    return max(hues) - min(hues) <= 24


def tinted_icon(path: str | None, page: str, theme: str, dpr: float = 1.0, fallback: QIcon | None = None) -> QPixmap:
    """The control's glyph on a softly tinted rounded square in its category colour (monochrome
    glyphs are re-tinted to the colour; multi-coloured classic glyphs are kept as drawn)."""
    col = category_colour(page, theme)
    size = int(TILE_PX * dpr)
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)
    tile = QColor(col)
    tile.setAlphaF(0.20 if theme != "light" else 0.14)
    path_ = QPainterPath()
    path_.addRoundedRect(QRectF(0, 0, size, size), 7 * dpr, 7 * dpr)
    p.fillPath(path_, tile)
    g = int(ICON_PX * dpr)
    img = QImage(path) if path else QImage()
    if img.isNull() and fallback is not None:
        img = fallback.pixmap(g, g).toImage()
    if not img.isNull():
        img = img.convertToFormat(QImage.Format_ARGB32).scaled(g, g, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        if is_monochrome(img):
            glyph = QImage(img.size(), QImage.Format_ARGB32)
            glyph.fill(col)
            gp = QPainter(glyph)
            gp.setCompositionMode(QPainter.CompositionMode_DestinationIn)
            gp.drawImage(0, 0, img)
            gp.end()
            img = glyph
        off = (size - img.width()) // 2, (size - img.height()) // 2
        p.drawImage(off[0], off[1], img)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return pm


def pointer_icon() -> QIcon:
    return icon("mdi6.cursor-default-outline")


def humanize(type_name: str) -> str:
    base = re.sub(r"^(Tui|Qt)(?=[A-Z])", "", type_name)
    return re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", base)


def describe(meta: dict | None, type_name: str, page: str) -> str:
    """A one-line description from the palette JSON (it has no doc string per control)."""
    if not meta:
        return f"{humanize(type_name)} ({page}): not ported yet"
    props = [p["name"] for p in meta.get("properties", [])][:8]
    events = [e["name"] for e in meta.get("events", []) if not e.get("common")][:4]
    kind = "component (shown in the tray)" if not meta.get("visual", True) else (
        "container" if meta.get("container") else "control")
    out = f"{humanize(type_name)}: {kind} on the {page} page"
    if props:
        out += ". Properties: " + ", ".join(props)
    if events:
        out += ". Events: " + ", ".join(events)
    return out


# --------------------------------------------------------------------------- model / view
class PaletteModel(QAbstractListModel):
    TypeRole = Qt.UserRole + 1
    PageRole = Qt.UserRole + 2
    LiveRole = Qt.UserRole + 3

    def __init__(self, widget: "PaletteWidget"):
        super().__init__(widget)
        self.w = widget
        self.items: list[tuple[str, str, bool]] = []   # (page, type, live)
        self._icons: dict = {}

    def set_items(self, items) -> None:
        self.beginResetModel()
        self.items = list(items)
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self.items)

    def flags(self, index):
        if not index.isValid():
            return Qt.NoItemFlags
        live = self.items[index.row()][2]
        return (Qt.ItemIsEnabled | Qt.ItemIsDragEnabled) if live else Qt.NoItemFlags

    def icon_for(self, page: str, type_name: str) -> QPixmap:
        theme = _theme()
        app = QApplication.instance()
        dpr = max(1.0, app.devicePixelRatio()) if app is not None else 1.0
        key = (type_name, page, theme, dpr)
        pm = self._icons.get(key)
        if pm is None:   # built lazily: the view only asks for the visible rows
            meta = self.w.meta(type_name)
            pm = tinted_icon((meta or {}).get("icon"), page, theme, dpr, icon("mdi6.puzzle-outline"))
            self._icons[key] = pm
        return pm

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        page, t, live = self.items[index.row()]
        if role == Qt.DisplayRole:
            return t
        if role == Qt.DecorationRole:
            return self.icon_for(page, t)
        if role == Qt.ToolTipRole:
            return self.w.tooltip(t, page, live)
        if role == Qt.AccessibleTextRole:
            return short_name(t)
        if role == self.TypeRole:
            return t
        if role == self.PageRole:
            return page
        if role == self.LiveRole:
            return live
        return None

    def mimeTypes(self):  # noqa: N802
        return [PALETTE_MIME]

    def mimeData(self, indexes):  # noqa: N802
        md = QMimeData()
        if indexes:
            md.setData(PALETTE_MIME, self.items[indexes[0].row()][1].encode())
        return md


class PaletteDelegate(QStyledItemDelegate):
    def __init__(self, widget: "PaletteWidget"):
        super().__init__(widget)
        self.w = widget

    def sizeHint(self, option, index):  # noqa: N802
        if self.w.view.grid:
            return self.w.view.gridSize()
        if self.w.show_names:
            fm = option.fontMetrics
            return QSize(TILE_PX + 12 + fm.horizontalAdvance(index.data(Qt.DisplayRole) or ""), BUTTON_PX)
        return QSize(BUTTON_PX, BUTTON_PX)

    def paint(self, p: QPainter, option, index):
        from ..theme import ZED
        z = ZED.get(_theme(), ZED["dark"])
        if self.w.view.grid:
            return self._paint_tile(p, option, index, z)
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(option.rect).adjusted(1, 1, -1, -1)
        t = index.data(PaletteModel.TypeRole)
        live = index.data(PaletteModel.LiveRole)
        checked = t == self.w._checked
        if checked:
            sel = QColor(z["accent"])
            sel.setAlphaF(0.22)
            p.setPen(QColor(z["accent"]))
            p.setBrush(sel)
            p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 8, 8)
        elif option.state & QStyle.State_MouseOver and live:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(z["element_hover"]))
            p.drawRoundedRect(r, 8, 8)
        pm = index.data(Qt.DecorationRole)
        if not live:
            p.setOpacity(0.35)
        x = int(r.x() + (3 if self.w.show_names else (r.width() - TILE_PX) / 2))
        y = int(r.y() + (r.height() - TILE_PX) / 2)
        if isinstance(pm, QPixmap):
            p.drawPixmap(x, y, pm)
        if self.w.show_names:
            p.setPen(QColor(z["text"]))
            p.drawText(QRect(x + TILE_PX + 6, int(r.y()), int(r.width()) - TILE_PX - 8, int(r.height())),
                       int(Qt.AlignVCenter | Qt.AlignLeft), index.data(Qt.DisplayRole) or "")
        p.restore()

    def _paint_tile(self, p: QPainter, option, index, z: dict) -> None:
        """Sidebar grid tile (mockup .pal .grid span): raised rounded box, tinted icon, short name below."""
        p.save()
        p.setRenderHint(QPainter.Antialiasing, True)
        r = QRectF(option.rect).adjusted(3, 3, -3, -3)
        t = index.data(PaletteModel.TypeRole)
        live = index.data(PaletteModel.LiveRole)
        checked = t == self.w._checked
        hover = bool(option.state & QStyle.State_MouseOver) and live
        bg = QColor(z["elevated"])
        if checked:
            bg = QColor(z["accent"])
            bg.setAlphaF(0.22)
        p.setPen(QColor(z["accent"] if (checked or hover) else z["border"]))
        p.setBrush(bg)
        p.drawRoundedRect(r.adjusted(0.5, 0.5, -0.5, -0.5), 9, 9)
        if not live:
            p.setOpacity(0.35)
        pm = index.data(Qt.DecorationRole)
        x = int(r.x() + (r.width() - TILE_PX) / 2)
        y = int(r.y() + 5)
        if isinstance(pm, QPixmap):
            p.drawPixmap(x, y, pm)
        f = p.font()
        f.setPixelSize(10)
        p.setFont(f)
        p.setPen(QColor(z["text"] if (checked or hover) else z["text_muted"]))
        name = short_name(index.data(Qt.DisplayRole) or "")
        tr = QRect(int(r.x()) + 2, y + TILE_PX + 1, int(r.width()) - 4, int(r.bottom()) - (y + TILE_PX + 1))
        p.drawText(tr, int(Qt.AlignHCenter | Qt.AlignTop), p.fontMetrics().elidedText(name, Qt.ElideRight, tr.width()))
        p.restore()


def short_name(type_name: str) -> str:
    """Tile caption: ``TuiButton`` -> ``Button`` (the family prefix is the same on every tile of a page)."""
    from ..design_model import plain_type
    return plain_type(type_name)


#: sidebar grid: tile height and the narrowest tile before a column is dropped
GRID_TILE_H = 58
GRID_MIN_W = 70
#: the top palette bar (Delphi): page tabs + search line, then one row of tiles
TOP_BAR_H = 74


class PaletteView(QListView):
    """One row of cells, horizontally scrolled; uniform sizes so only the visible cells are laid out
    and painted (~890 controls cost nothing until they scroll into view)."""

    sig_double = Signal(str)

    def __init__(self, parent=None, grid: bool = False):
        super().__init__(parent)
        self.grid = bool(grid)
        self.setObjectName("bw_palette_view")
        self.setViewMode(QListView.ListMode)
        self.setFlow(QListView.LeftToRight)
        self.setWrapping(False)
        self.setUniformItemSizes(True)
        self.setLayoutMode(QListView.Batched)
        self.setBatchSize(64)
        self.setSpacing(0)
        self.setMouseTracking(True)
        self.setSelectionMode(QAbstractItemView.NoSelection)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragOnly)
        self.setDefaultDropAction(Qt.CopyAction)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setFrameShape(QListView.NoFrame)
        self.setFixedHeight(BUTTON_PX + 2)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.setStyleSheet("QListView#bw_palette_view { background: transparent; border: none; }")
        if self.grid:   # the sidebar's tile grid: wraps, scrolls vertically
            self.setWrapping(True)
            self.setResizeMode(QListView.Adjust)
            self.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
            self.setMinimumHeight(GRID_TILE_H + 4)
            self.setMaximumHeight(16777215)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.setGridSize(QSize(76, GRID_TILE_H))

    def resizeEvent(self, e):  # noqa: N802
        if self.grid:
            # The columns come from the widget's width with the scroll bar's room always set aside: from the
            # viewport's, the bar showing (a longer list) narrowed it, the tiles re-wrapped, the bar went, and
            # the grid flickered between the two layouts.
            bar = self.style().pixelMetric(QStyle.PM_ScrollBarExtent, None, self)
            vw = max(GRID_MIN_W, self.width() - 2 * self.frameWidth() - bar)
            cols = max(1, vw // GRID_MIN_W) if vw < 3 * GRID_MIN_W else max(3, vw // 92)
            size = QSize(vw // cols, GRID_TILE_H)
            if size != self.gridSize():
                self.setGridSize(size)
        super().resizeEvent(e)

    def wheelEvent(self, e):  # noqa: N802
        if self.grid:
            return super().wheelEvent(e)
        d = e.angleDelta()
        step = d.x() if abs(d.x()) > abs(d.y()) else d.y()
        bar = self.horizontalScrollBar()
        bar.setValue(bar.value() - step)
        e.accept()

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        idx = self.indexAt(e.pos())
        if idx.isValid() and idx.data(PaletteModel.LiveRole):
            self.sig_double.emit(idx.data(PaletteModel.TypeRole))
            e.accept()
            return
        super().mouseDoubleClickEvent(e)

    def sizeHint(self):  # noqa: N802
        return QSize(240, 320) if self.grid else QSize(MAX_HINT_W, BUTTON_PX + 2)


# --------------------------------------------------------------------------- the widget
class PaletteWidget(QWidget):
    """Category combo + search + Favourites/Recent/All chips + the pointer + the icon strip."""

    sig_pick = Signal(object)    # type name, or None for the pointer
    sig_place = Signal(str)      # double-click: drop on the form now

    def __init__(self, parent=None, show_names: bool = False, show_classic: bool = False, store=None,
                 grid: bool = False, top: bool = False):
        super().__init__(parent)
        #: True (with grid): Delphi's palette bar: page tabs and search over one row of named tiles
        self.top = bool(top)
        #: True: the sidebar layout (header, combo, search, chips stacked over a tile grid);
        #: False: the one-row strip (combo, search, chips and a scrolled icon row).
        self.grid = bool(grid)
        self.action_id = "bw_palette_widget"  # Spyder toolbar item id
        self.setObjectName("bw_palette")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet("QWidget#bw_palette { background: transparent; }")
        self.show_names = bool(show_names)
        #: Bloodwork > Settings "Show classic controls": the older controls newer ones replace (``classic`` in
        #: the palette JSON) are hidden unless this is on. Forms that use them still open and render.
        self.show_classic = bool(show_classic)
        #: get/set for favourites and recent (default: Spyder's CONF section "bloodwork").
        self.store = store or _ConfStore()
        self.kind = "forms"
        self._palette = None
        self._hw_palette = None
        self.show_unported = True
        self.mode = "all"                       # all | fav | recent
        self.buttons: dict[str, str] = {}       # every live control listed for this kind -> its page
        self._classes: list[tuple[str, str]] = []
        self._unported: list[tuple[str, str]] = []
        self._pages: list[dict] = []
        self._checked: str | None = None
        self._desc: dict[str, str] = {}

        row = QHBoxLayout(self)
        row.setContentsMargins(6, 2, 6, 2)
        row.setSpacing(6)
        self.category = QComboBox()
        self.category.setObjectName("bw_palette_category")
        self.category.setToolTip("Palette page (category)")
        self.category.setMinimumContentsLength(14)
        self.category.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.category.setMaxVisibleItems(30)
        self.search = QLineEdit()
        self.search.setObjectName("bw_palette_search")
        self.search.setPlaceholderText("Search all controls")
        self.search.setClearButtonEnabled(True)
        if not self.grid:
            self.search.setFixedWidth(170)
        self.search.setToolTip("Find a control on any page by name or description (Enter places the first match)")
        self.chips = QButtonGroup(self)
        self.chips.setExclusive(True)
        self.chip_buttons = {}
        for key, label in (("fav", "★ Favourites"), ("recent", "Recent"), ("all", "All")):
            b = QPushButton(label)
            b.setCheckable(True)
            b.setProperty("bw_role", "chip")
            b.setObjectName(f"bw_palette_chip_{key}")
            b.setFocusPolicy(Qt.NoFocus)
            b.clicked.connect(lambda _=False, k=key: self.set_mode(k))
            self.chips.addButton(b)
            self.chip_buttons[key] = b
        self.chip_buttons["all"].setChecked(True)
        self.pointer = QToolButton()
        self.pointer.setObjectName("bw_pbtn")
        self.pointer.setIcon(pointer_icon())
        self.pointer.setIconSize(QSize(ICON_PX, ICON_PX))
        self.pointer.setFixedSize(BUTTON_PX, BUTTON_PX)
        self.pointer.setCheckable(True)
        self.pointer.setChecked(True)
        self.pointer.setToolTip("<b>Pointer</b><br>Select controls (cancel placing)")
        self.pointer.clicked.connect(lambda: self.pick(None))
        self.model = PaletteModel(self)
        # the top bar: small icon buttons in one row (Delphi), names on hover; the sidebar: named tiles
        self.view = PaletteView(grid=self.grid and not self.top)
        self.view.setModel(self.model)
        self.view.setItemDelegate(PaletteDelegate(self))
        self.view.clicked.connect(self._clicked)
        self.view.sig_double.connect(self._double)
        self.view.setContextMenuPolicy(Qt.CustomContextMenu)
        self.view.customContextMenuRequested.connect(self._context_menu)
        self.empty_hint = "no controls"
        if self.grid and self.top:
            self._top_layout(row)
        elif self.grid:
            self._grid_layout(row)
        else:
            row.addWidget(self.category)
            row.addWidget(self.search)
            for k in ("fav", "recent", "all"):
                row.addWidget(self.chip_buttons[k])
            row.addWidget(self.pointer)
            row.addWidget(self.view, 1)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.category.currentIndexChanged.connect(lambda *_: self.refresh())
        self.search.textChanged.connect(lambda *_: self.refresh())
        self.search.returnPressed.connect(self._search_enter)
        self.populate()

    def _make_page_tabs(self) -> None:
        # Delphi's component palette: one tab per page (the combo stays, hidden, as the page model)
        from qtpy.QtWidgets import QTabBar
        self.page_tabs = QTabBar()
        self.page_tabs.setObjectName("bw_palette_tabs")
        self.page_tabs.setExpanding(False)
        self.page_tabs.setDrawBase(False)
        self.page_tabs.setUsesScrollButtons(True)
        self.page_tabs.currentChanged.connect(lambda i: i >= 0 and self.category.currentIndex() != i and self.category.setCurrentIndex(i))
        self.category.currentIndexChanged.connect(lambda i: i >= 0 and self.page_tabs.currentIndex() != i and self.page_tabs.setCurrentIndex(i))
        self.category.setVisible(False)
        try:
            from .. import theme as zt
            z = zt.ZED[_theme() if _theme() in zt.ZED else "dark"]
            self.page_tabs.setStyleSheet(
                f"QTabBar#bw_palette_tabs::tab {{ background: transparent; color: {z['text_muted']}; padding: 4px 9px;"
                f" border: none; border-bottom: 2px solid transparent; margin-right: 2px; }}"
                f"QTabBar#bw_palette_tabs::tab:selected {{ color: {z['text']}; border-bottom: 2px solid {z['accent']}; }}"
                f"QTabBar#bw_palette_tabs::tab:hover {{ color: {z['text']}; }}")
        except Exception as exc:  # noqa: BLE001
            print("bloodwork: palette tabs style:", exc)

    def _top_layout(self, row: QHBoxLayout) -> None:
        """Delphi's component palette: page tabs (and search, chips) on one line, the page's components as one
        row of named tiles under it, the pointer first. The pane sits above the designer, full width."""
        row.setContentsMargins(0, 0, 0, 0)
        col = QVBoxLayout()
        col.setContentsMargins(10, 2, 10, 4)
        col.setSpacing(2)
        row.addLayout(col)
        self._make_page_tabs()
        head = QHBoxLayout()
        head.setSpacing(6)
        head.addWidget(self.page_tabs)
        head.addStretch(1)
        self.search.setFixedWidth(220)
        head.addWidget(self.search)
        for k in ("fav", "recent", "all"):
            head.addWidget(self.chip_buttons[k])
        col.addLayout(head)
        line = QHBoxLayout()
        line.setSpacing(6)
        line.addWidget(self.pointer, 0, Qt.AlignTop)
        self.view.setWrapping(False)
        self.view.setFlow(QListView.LeftToRight)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.setFixedHeight(BUTTON_PX + 2)
        line.addWidget(self.view, 1)
        col.addLayout(line)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def _grid_layout(self, row: QHBoxLayout) -> None:
        """Mockup sidebar section: PALETTE n header, category combo, search, chips + pointer, tile grid."""
        row.setContentsMargins(0, 0, 0, 0)
        col = QVBoxLayout()
        col.setContentsMargins(10, 0, 10, 8)
        col.setSpacing(6)
        row.addLayout(col)
        hd = QHBoxLayout()
        hd.setContentsMargins(2, 10, 2, 0)
        title = QLabel("PALETTE")
        title.setProperty("bw_role", "section")
        self.count_label = QLabel("")
        self.count_label.setProperty("bw_role", "section")
        self.count_label.setObjectName("bw_palette_count")
        hd.addWidget(title)
        hd.addStretch(1)
        hd.addWidget(self.count_label)
        col.addLayout(hd)
        self._make_page_tabs()
        col.addWidget(self.page_tabs)
        col.addWidget(self.search)
        chips = QHBoxLayout()
        chips.setSpacing(4)
        for k in ("fav", "recent", "all"):
            chips.addWidget(self.chip_buttons[k])
        chips.addStretch(1)
        self.pointer.setFixedSize(26, 26)
        self.pointer.setIconSize(QSize(16, 16))
        chips.addWidget(self.pointer)
        col.addLayout(chips)
        col.addWidget(self.view, 1)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    # -- size --------------------------------------------------------------------------------
    def sizeHint(self):  # noqa: N802
        if self.grid:
            return QSize(240, 420)
        return QSize(MAX_HINT_W + 2 * BUTTON_PX, BUTTON_PX + 6)

    def minimumSizeHint(self):  # noqa: N802
        if self.grid:
            return QSize(160, 200)
        return QSize(MIN_HINT_W, BUTTON_PX + 6)

    # -- data --------------------------------------------------------------------------------
    def load_palette(self):
        if self.kind == "firmware":
            return self._hw_palette
        if self._palette is None:
            try:
                from ..design_model import Palette
                from ..branding import splash_step
                splash_step("Loading the Component Palette…")
                self._palette = Palette.load()
            except Exception as exc:  # noqa: BLE001
                self._palette_error = str(exc)
                return None
        return self._palette

    def meta(self, type_name: str) -> dict | None:
        pal = self.load_palette()
        try:
            return pal.meta(type_name) if pal is not None else None
        except Exception:  # noqa: BLE001
            return None

    def pages_for(self, kind: str) -> list[dict]:
        pal = self.load_palette()
        if pal is None or kind == "console":
            return []
        pages = pal.pages_for(kind)
        if self.show_classic:
            return pages
        out = []
        for p in pages:
            types = [t for t in p["types"] if not pal.is_classic(t)]
            if types:
                out.append({**p, "types": types, "unported": []})
        return out

    def description(self, type_name: str) -> str:
        if type_name not in self._desc:
            page = self.buttons.get(type_name, "")
            self._desc[type_name] = describe(self.meta(type_name), type_name, page)
        return self._desc[type_name]

    def tooltip(self, type_name: str, page: str, live: bool) -> str:
        shown = short_name(type_name)
        if not live:
            return f"<b>{shown}</b> — not available yet"
        meta = self.meta(type_name) or {}
        fav = "  ★" if type_name in self.favourites() else ""
        return (f"<b>{shown}</b>{fav}&nbsp;&nbsp;<span style='color:#8a93a3'>"
                f"{KIND_LABEL.get(self.kind, self.kind)} · {page}</span><br>{self.description(type_name)}"
                "<br><i>click, then click the form · drag onto the form · double-click to drop it now"
                " · right-click: favourite</i>")

    # -- favourites / recent -----------------------------------------------------------------
    def favourites(self) -> list[str]:
        return list(self.store.get("palette_favourites", []) or [])

    def recent(self) -> list[str]:
        return list(self.store.get("palette_recent", []) or [])

    def toggle_favourite(self, type_name: str) -> bool:
        favs = self.favourites()
        on = type_name not in favs
        favs = favs + [type_name] if on else [t for t in favs if t != type_name]
        self.store.set("palette_favourites", favs)
        if self.mode == "fav":
            self.refresh()
        return on

    def note_recent(self, type_name: str) -> None:
        rec = [type_name] + [t for t in self.recent() if t != type_name]
        self.store.set("palette_recent", rec[:RECENT_MAX])
        if self.mode == "recent":
            self.refresh()

    def set_mode(self, mode: str) -> None:
        self.mode = mode if mode in ("all", "fav", "recent") else "all"
        b = self.chip_buttons[self.mode]
        if not b.isChecked():
            b.setChecked(True)
        self.refresh()

    # -- pages -------------------------------------------------------------------------------
    def set_show_classic(self, on: bool) -> None:
        if bool(on) != self.show_classic:
            self.show_classic = bool(on)
            self.rebuild()

    def set_kind(self, kind: str) -> None:
        kind = kind or "forms"
        if kind == self.kind:
            return
        self.kind = kind
        self.rebuild()

    def set_hw_palette(self, pal) -> None:
        if pal is not self._hw_palette:
            self._hw_palette = pal
            if self.kind == "firmware":
                self.rebuild()

    def rebuild(self) -> None:
        self.populate()
        self.updateGeometry()

    def page_names(self) -> list[str]:
        return [p["name"] for p in self._pages]

    def current_page(self) -> str | None:
        return self.category.currentData()

    def select_page(self, name: str) -> bool:
        i = self.category.findData(name)
        if i < 0:
            return False
        self.search.clear()
        self.set_mode("all")
        self.category.setCurrentIndex(i)
        return True

    def populate(self) -> None:
        self._pages = self.pages_for(self.kind)
        self._classes, self._unported, self.buttons, self._desc = [], [], {}, {}
        for p in self._pages:
            for t in p["types"]:
                self._classes.append((p["name"], t))
                self.buttons.setdefault(t, p["name"])
            for t in p.get("unported", []) if self.show_unported else []:
                self._unported.append((p["name"], t))
        self.category.blockSignals(True)
        self.category.clear()
        if not self._pages:
            msg = getattr(self, "_palette_error", None)
            self.empty_hint = ("Console projects have no forms" if self.kind == "console" else
                               (msg or "no controls")).splitlines()[0][:160]
            self.category.addItem(self.empty_hint, None)
        th = _theme()
        for p in self._pages:
            sw = QPixmap(12, 12)
            sw.fill(Qt.transparent)
            sp = QPainter(sw)
            sp.setRenderHint(QPainter.Antialiasing, True)
            sp.setPen(Qt.NoPen)
            sp.setBrush(category_colour(p["name"], th))
            sp.drawRoundedRect(QRectF(1, 1, 10, 10), 3, 3)
            sp.end()
            self.category.addItem(QIcon(sw), f"{p['name']}  ({len(p['types'])})", p["name"])
            total = len(p["types"]) + len(p.get("unported", []))
            self.category.setItemData(self.category.count() - 1, f"{len(p['types'])} of {total} controls ported",
                                      Qt.ToolTipRole)
        self.category.setCurrentIndex(0)
        self.category.blockSignals(False)
        tabs = getattr(self, "page_tabs", None)
        if tabs is not None:
            tabs.blockSignals(True)
            while tabs.count():
                tabs.removeTab(0)
            for p in self._pages:
                tabs.addTab(p["name"])
                tabs.setTabToolTip(tabs.count() - 1, f"{len(p['types'])} components")
            tabs.setCurrentIndex(0)
            tabs.blockSignals(False)
        n = len(self.buttons)
        self.search.setPlaceholderText(f"Search {n} controls" if n else "Search all controls")
        if getattr(self, "count_label", None) is not None:
            self.count_label.setText(str(n) if n else "")
        self.refresh()

    def visible_items(self) -> list[tuple[str, str, bool]]:
        text = self.search.text().strip()
        if text:
            return [(p, t, True) for p, t in self.matches(text)]
        if self.mode in ("fav", "recent"):
            order = self.favourites() if self.mode == "fav" else self.recent()
            return [(self.buttons[t], t, True) for t in order if t in self.buttons]
        page = self.current_page()
        items = [(p, t, True) for p, t in self._classes if p == page]
        items += [(p, t, False) for p, t in self._unported if p == page]
        return items

    def visible_types(self) -> list[str]:
        return [t for _, t, _ in self.model.items]

    def refresh(self) -> None:
        self.model.set_items(self.visible_items())
        self.view.horizontalScrollBar().setValue(0)
        self.view.setToolTip("" if self.model.items else
                             ("no matching control" if self.search.text().strip() else
                              {"fav": "No favourites yet: right-click a control › Add to Favourites",
                               "recent": "Controls you place show up here"}.get(self.mode, self.empty_hint)))

    # -- search ------------------------------------------------------------------------------
    def matches(self, text: str) -> list[tuple[str, str]]:
        """Controls whose name (first) or description (then) contains every word of ``text``."""
        words = text.strip().lower().split()
        if not words:
            return []
        by_name, by_desc = [], []
        for p, c in self._classes:
            name = c.lower()
            if all(w in name for w in words):
                by_name.append((p, c))
            elif all(w in name or w in self.description(c).lower() for w in words):
                by_desc.append((p, c))
        return by_name + by_desc

    def _search_enter(self) -> None:
        if self.model.items:
            self.pick(self.model.items[0][1])

    # -- picking -----------------------------------------------------------------------------
    def _clicked(self, index) -> None:
        if not index.data(PaletteModel.LiveRole):
            return
        t = index.data(PaletteModel.TypeRole)
        self.pick(None if t == self._checked else t)

    def _double(self, type_name: str) -> None:
        self.set_checked(None)
        self.note_recent(type_name)
        self.sig_place.emit(type_name)

    def _context_menu(self, pos: QPoint) -> None:
        idx = self.view.indexAt(pos)
        if not idx.isValid() or not idx.data(PaletteModel.LiveRole):
            return
        t = idx.data(PaletteModel.TypeRole)
        m = QMenu(self)
        fav = t in self.favourites()
        m.addAction("Remove from Favourites" if fav else "Add to Favourites", lambda: self.toggle_favourite(t))
        m.addAction(f"Show the {self.buttons.get(t, '')} page", lambda: self.select_page(self.buttons.get(t, "")))
        m.exec_(self.view.viewport().mapToGlobal(pos)) if hasattr(m, "exec_") else m.exec(
            self.view.viewport().mapToGlobal(pos))

    def set_show_names(self, on: bool) -> None:
        self.show_names = bool(on)
        self.view.setUniformItemSizes(self.grid or not self.show_names)
        self.model.set_items(list(self.model.items))

    def pick(self, type_name):
        self.set_checked(type_name)
        if type_name:
            self.note_recent(type_name)
        self.sig_pick.emit(type_name)

    def set_checked(self, type_name):
        self._checked = type_name
        self.pointer.setChecked(type_name is None)
        self.view.viewport().update()


class _ConfStore:
    """Favourites / recent in Spyder's config (section "bloodwork"); an in-memory dict without Spyder."""

    def __init__(self):
        self._mem: dict = {}

    def get(self, key, default=None):
        try:
            from spyder.config.manager import CONF
            return CONF.get("bloodwork", key, default)
        except Exception:  # noqa: BLE001
            return self._mem.get(key, default)

    def set(self, key, value) -> None:
        try:
            from spyder.config.manager import CONF
            CONF.set("bloodwork", key, value)
        except Exception:  # noqa: BLE001
            self._mem[key] = value


def conf(option: str, default):
    try:
        from spyder.config.manager import CONF
        return CONF.get("bloodwork", option, default)
    except Exception:  # noqa: BLE001
        return default


class PaletteMainWidget(PluginMainWidget):
    """The palette as a sidebar pane (left column, under the project tree; see BwLayout)."""

    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        # Bloodwork: Delphi's Component Palette (right column, under Projects): page tabs of icon buttons + search
        from ..spyder_patches import current_theme
        from ..theme import ZED
        from ..tool_palette import ToolPalette
        z = ZED[current_theme()]
        # the full-width bar under the top row (BwLayout row 0): page tabs, one row of labelled tiles, the filter
        self.palette = ToolPalette(text_colour=z["text"], accent=z["accent"], theme=z, horizontal=True)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.palette)
        self.setLayout(lay)
        self.setMinimumWidth(200)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def get_title(self):
        return "Tool Palette"

    def get_focus_widget(self):
        return self.palette.search

    def setup(self):
        pass

    def update_actions(self):
        pass


class PalettePlugin(SpyderDockablePlugin):
    NAME = "bw_palette"
    REQUIRES = []
    OPTIONAL = ["bw_designer"]
    WIDGET_CLASS = PaletteMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Tool Palette"

    @staticmethod
    def get_description():
        return "Bloodcell controls and TUI controls to place on forms."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.palette-swatch-outline")

    @property
    def widget(self) -> PaletteWidget:
        return self.get_widget().palette

    def on_initialize(self):
        pass

    @on_plugin_available(plugin="bw_designer")
    def on_designer_available(self):
        designer = self.get_plugin("bw_designer")
        self.widget.sig_pick.connect(designer.begin_place)
        self.widget.sig_place.connect(designer.place_default)
        designer.get_widget().sig_pending_changed.connect(self.widget.set_checked)

        def follow(s):
            if s is None:
                return
            if s.kind == "firmware":
                self.widget.set_hw_palette(s.palette)
            self.widget.set_kind(s.kind)
        designer.sig_session_changed.connect(follow)

