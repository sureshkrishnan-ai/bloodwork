"""Bloodwork's Component Palette, as Delphi and Lazarus have it: one tab per page (Basic, Lists, Inputs, ... or TUI for
terminal forms), each page a grid of icon buttons, a search field that filters every page at once, and the pointer.

Click a component then click the form (the designer places it there), drag it onto the form, or double-click it to
drop it on the form at once. Keyboard: arrows move between components, Space picks, Enter drops it on the form,
Escape goes back to the pointer, Ctrl+Tab / Ctrl+PgUp / Ctrl+PgDn change the page, Down in the search field enters
the page. The categories and components are Bloodcell's (bloodcli.PALETTE); each component's icon is its PNG in
assets/palette_blood or assets/palette_tui (white glyphs, tinted here to the page's colour for the theme)."""
from __future__ import annotations

from qtpy.QtCore import QEvent, QMimeData, QPoint, QRect, QSize, Qt, Signal
from qtpy.QtGui import QColor, QIcon, QPainter, QPixmap, QStandardItem, QStandardItemModel
from qtpy.QtWidgets import (QAbstractItemView, QButtonGroup, QHBoxLayout, QLabel, QLayout, QLineEdit, QListView,
                            QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout, QWidget)

ROLE_TYPE = Qt.UserRole + 1
ROLE_NAME = Qt.UserRole + 2
ICON_PX = 24              # the glyph on a button
BAR_ICON_PX = 20          # the glyph on a palette-bar tile (the mock-up's 21 px icons over 11 px captions)
CAPTION_PX = 11           # the tile captions
CELL = QSize(40, 38)      # one icon button (no caption)
CELL_CAPTION = QSize(78, 56)

#: a few theme colours, when the caller gives only text/accent (tests, a bare widget)
_FALLBACK = {"dark": {"text": "#d9dde6", "text_muted": "#8a93a3", "accent": "#5b8cff", "element_hover": "#2a2f39",
                      "border": "#2c313b", "panel": "#1c1f26"},
             "light": {"text": "#242529", "text_muted": "#58585a", "accent": "#5c78e2", "element_hover": "#dfdfe0",
                       "border": "#c9c9ca", "panel": "#ebebec"}}


def _is_light(colour: str) -> bool:
    """A dark text colour means a light theme."""
    return QColor(colour).lightnessF() < 0.5


def page_colour(page: str, light: bool, fallback: str) -> QColor:
    """The page's colour (the palette plugin's category table: one hue per kind of page, a light-theme and a
    dark-theme tone), or ``fallback`` without it."""
    try:
        from .plugins.palette import category_colour
        return category_colour(page, "light" if light else "dark")
    except Exception:  # noqa: BLE001
        return QColor(fallback)


def tinted_icon(path: str, colour: QColor, px: int = ICON_PX) -> QIcon:
    """A white palette glyph tinted to ``colour``, at 1x, 2x and 3x so HiDPI screens get a sharp one."""
    icon = QIcon()
    src = QPixmap(path)
    if src.isNull():
        return icon
    for scale in (1, 2, 3):
        s = src.scaled(px * scale, px * scale, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        out = QPixmap(s.size())
        out.fill(Qt.transparent)
        p = QPainter(out)
        p.drawPixmap(0, 0, s)
        p.setCompositionMode(QPainter.CompositionMode_SourceIn)
        p.fillRect(out.rect(), colour)
        p.end()
        icon.addPixmap(out)
    return icon


def _pointer_icon(colour: str) -> QIcon:
    """The selection arrow, drawn (no icon font needed)."""
    from qtpy.QtCore import QPointF
    from qtpy.QtGui import QPen, QPolygonF
    icon = QIcon()
    for scale in (1, 2, 3):
        n = 20 * scale
        pm = QPixmap(n, n)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.scale(scale, scale)
        pen = QPen(QColor(colour), 1.5)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(QPolygonF([QPointF(5, 3), QPointF(5, 16), QPointF(8.5, 12.5), QPointF(11, 18),
                                 QPointF(13, 17), QPointF(10.5, 11.5), QPointF(15, 11.5)]))
        p.end()
        icon.addPixmap(pm)
    return icon


class _FlowLayout(QLayout):
    """Lays its widgets out left to right, wrapping to the next line (the page tabs in a narrow pane)."""

    def __init__(self, parent=None, hspace: int = 2, vspace: int = 2):
        super().__init__(parent)
        self._items = []
        self.hspace, self.vspace = hspace, vspace
        self.wrap = True            # False: one line (the palette bar), as wide as its items
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):  # noqa: N802
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):  # noqa: N802
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):  # noqa: N802
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):  # noqa: N802
        return Qt.Orientations(0)

    def hasHeightForWidth(self):  # noqa: N802
        return True

    def heightForWidth(self, width):  # noqa: N802
        return self._layout(QRect(0, 0, width, 0), dry=True)

    def setGeometry(self, rect):  # noqa: N802
        super().setGeometry(rect)
        self._layout(rect, dry=False)

    def sizeHint(self):  # noqa: N802
        return self.minimumSize()

    def minimumSize(self):  # noqa: N802
        size = QSize()
        m = self.contentsMargins()
        if not self.wrap:
            shown = [it for it in self._items if not (it.widget() is not None and it.widget().isHidden())]
            w = sum(it.sizeHint().width() for it in shown) + self.hspace * max(0, len(shown) - 1)
            h = max((it.sizeHint().height() for it in shown), default=0)
            return QSize(w + m.left() + m.right(), h + m.top() + m.bottom())
        for it in self._items:
            size = size.expandedTo(it.minimumSize())
        return size + QSize(m.left() + m.right(), m.top() + m.bottom())

    def _layout(self, rect, dry):
        m = self.contentsMargins()
        r = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line = r.x(), r.y(), 0
        for it in self._items:
            if it.widget() is not None and it.widget().isHidden():
                continue
            hint = it.sizeHint()
            if self.wrap and x + hint.width() > r.right() + 1 and line > 0:
                x, y, line = r.x(), y + line + self.vspace, 0
            if not dry:
                it.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self.hspace
            line = max(line, hint.height())
        return y + line - rect.y() + m.bottom()


class PageTabs(QWidget):
    """The palette's page tabs: Delphi's tab row, wrapping onto more lines when the pane is narrow so every page
    stays in sight (a QTabBar would hide most of them behind scroll arrows). The QTabBar calls the palette uses."""

    currentChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bloodwork_palette_tabs")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.flow = _FlowLayout(self)
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.group.idToggled.connect(self._toggled) if hasattr(self.group, "idToggled") else \
            self.group.buttonToggled[int, bool].connect(self._toggled)
        self.buttons: list[QToolButton] = []
        self._names: list[str] = []
        sp = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        sp.setHeightForWidth(True)
        self.setSizePolicy(sp)

    # QTabBar-like ------------------------------------------------------------------------------
    def count(self):
        return len(self.buttons)

    def addTab(self, text):  # noqa: N802
        b = QToolButton(self)
        b.setObjectName("bloodwork_palette_tab")
        b.setText(text)
        b.setCheckable(True)
        b.setAutoRaise(True)
        b.setFocusPolicy(Qt.TabFocus)
        b.setAccessibleName(f"{text} page")
        self.group.addButton(b, len(self.buttons))
        self.buttons.append(b)
        self._names.append(text)
        self.flow.addWidget(b)
        self._fit()
        return len(self.buttons) - 1

    def removeTab(self, i):  # noqa: N802
        b = self.buttons.pop(i)
        self._names.pop(i)
        self.group.removeButton(b)
        self.flow.removeWidget(b)
        b.hide()
        b.setParent(None)
        b.deleteLater()
        for j, other in enumerate(self.buttons):
            self.group.setId(other, j)

    def tabText(self, i):  # noqa: N802
        return self.buttons[i].text()

    def setTabText(self, i, text):  # noqa: N802
        self.buttons[i].setText(text)
        self._fit()

    def setTabToolTip(self, i, tip):  # noqa: N802
        self.buttons[i].setToolTip(tip)

    def setTabVisible(self, i, on):  # noqa: N802
        self.buttons[i].setVisible(bool(on))
        self._fit()

    def isTabVisible(self, i):  # noqa: N802
        return not self.buttons[i].isHidden()

    def setTabEnabled(self, i, on):  # noqa: N802
        self.buttons[i].setEnabled(bool(on))

    def isTabEnabled(self, i):  # noqa: N802
        return self.buttons[i].isEnabled() and not self.buttons[i].isHidden()

    def currentIndex(self):  # noqa: N802
        return self.group.checkedId() if self.buttons else -1

    def setCurrentIndex(self, i):  # noqa: N802
        if 0 <= i < len(self.buttons):
            if not self.buttons[i].isChecked():
                self.buttons[i].setChecked(True)
        elif self.group.checkedButton() is not None:
            self.group.setExclusive(False)
            self.group.checkedButton().setChecked(False)
            self.group.setExclusive(True)

    def _toggled(self, i, on):
        if on and not self.signalsBlocked():
            self.currentChanged.emit(i)

    def hasHeightForWidth(self):  # noqa: N802
        return True

    def heightForWidth(self, w):  # noqa: N802
        return self.flow.heightForWidth(w)

    def sizeHint(self):  # noqa: N802
        if not self.flow.wrap:
            return self.flow.minimumSize()
        w = self.width() if self.width() > 50 else 260
        return QSize(w, self.flow.heightForWidth(w))

    def minimumSizeHint(self):  # noqa: N802
        return self.flow.minimumSize() if not self.flow.wrap else super().minimumSizeHint()

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        self._fit()

    def _fit(self):
        """One line of tabs per line the flow needs at the current width."""
        if not self.flow.wrap:
            self.updateGeometry()
        w = self.width() if self.width() > 50 else 260
        h = self.flow.heightForWidth(w) if self.buttons else 0
        if h != self.maximumHeight() or h != self.minimumHeight():
            self.setFixedHeight(max(h, 0))


class _PageModel(QStandardItemModel):
    """One page's components; dragging one carries its type name to the designer."""

    def mimeTypes(self):  # noqa: N802
        from .designer_canvas import PALETTE_MIME
        return [PALETTE_MIME]

    def mimeData(self, indexes):  # noqa: N802
        from .designer_canvas import PALETTE_MIME
        md = QMimeData()
        if indexes:
            md.setData(PALETTE_MIME, str(indexes[0].data(ROLE_TYPE)).encode())
        return md


class PageView(QListView):
    """A palette page: icon buttons that wrap to the pane's width."""

    sig_pick = Signal(object)
    sig_place = Signal(str)

    def __init__(self, page: str, parent=None, row: bool = False):
        super().__init__(parent)
        self.page = page
        self.row = row               # the full-width palette bar: one row of tiles, scrolled sideways
        self.setObjectName("bloodwork_palette_page")
        self.setAccessibleName(f"{page} components")
        self.setViewMode(QListView.IconMode)
        self.setFlow(QListView.LeftToRight)
        self.setWrapping(not row)
        self.setResizeMode(QListView.Adjust)
        self.setMovement(QListView.Static)
        self.setUniformItemSizes(True)
        self.setSpacing(0)
        self.setMouseTracking(True)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragOnly)
        self.setDefaultDropAction(Qt.CopyAction)
        self.setEditTriggers(QAbstractItemView.NoEditTriggers)
        if row:
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
            self.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        else:
            self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.setIconSize(QSize(ICON_PX, ICON_PX))
        self.setFrameShape(QListView.NoFrame)
        self.setTextElideMode(Qt.ElideRight)
        self.setWordWrap(False)

    def wheelEvent(self, e):  # noqa: N802
        """In the palette bar the wheel scrolls the row sideways."""
        if self.row and not e.angleDelta().x():
            bar = self.horizontalScrollBar()
            bar.setValue(bar.value() - e.angleDelta().y())
            e.accept()
            return
        super().wheelEvent(e)

    def current_type(self):
        i = self.currentIndex()
        return i.data(ROLE_TYPE) if i.isValid() and not self.isRowHidden(i.row()) else None

    def keyPressEvent(self, e):  # noqa: N802
        t = self.current_type()
        if e.key() in (Qt.Key_Return, Qt.Key_Enter) and t:
            self.sig_place.emit(t)
            e.accept()
            return
        if e.key() == Qt.Key_Space and t:
            self.sig_pick.emit(t)
            e.accept()
            return
        if e.key() == Qt.Key_Escape:
            self.sig_pick.emit(None)
            e.accept()
            return
        super().keyPressEvent(e)


class ToolPalette(QWidget):
    """Search + pointer + caption toggle over page tabs, each page an icon grid. The same signals as the old
    palette (the designer uses them)."""

    sig_pick = Signal(object)    # type name, or None for the pointer
    sig_place = Signal(str)      # double-click / Enter: drop on the form now

    #: the palette bar's tile (icon over its name, as in the Smooth mock-up)
    CELL_BAR = QSize(68, 46)

    def __init__(self, parent=None, text_colour: str = "#e8e8e8", accent: str = "#dc1f3a", theme: dict | None = None,
                 captions: bool | None = None, horizontal: bool = False):
        super().__init__(parent)
        self.setObjectName("bloodwork_tool_palette")
        #: horizontal: the full-width bar under the top row (page tabs left, the filter right, one row of
        #: labelled tiles); else the classic pane (search, wrapping tabs, an icon grid)
        self.horizontal = bool(horizontal)
        self._caption_key = "palette_bar_captions" if self.horizontal else "palette_captions"
        light = _is_light(text_colour)
        self.z = dict(_FALLBACK["light" if light else "dark"])
        self.z.update(theme or {})
        self.z["text"], self.z["accent"] = text_colour, accent
        self.text_colour, self.accent, self.light = text_colour, accent, light
        self.kind = "forms"
        self._checked: str | None = None
        self._persist = captions is None        # the IDE's palette remembers the caption setting; a test's does not
        self.captions = bool(self._conf(self._caption_key, self.horizontal) if captions is None else captions)
        self.views: list[PageView] = []
        self._icons: dict = {}
        self._before_search: str | None = None

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        top = QHBoxLayout()
        top.setContentsMargins(6, 6, 6, 4)
        top.setSpacing(4)
        self.pointer = QToolButton()
        self.pointer.setObjectName("bloodwork_palette_pointer")
        self.pointer.setIcon(_pointer_icon(text_colour))
        self.pointer.setIconSize(QSize(20, 20))
        self.pointer.setToolTip("<b>Pointer</b><br>Select controls on the form (cancels placing; Esc)")
        self.pointer.setAccessibleName("Pointer")
        self.pointer.setCheckable(True)
        self.pointer.setChecked(True)
        self.pointer.setAutoRaise(True)
        self.pointer.clicked.connect(lambda: self.pick(None))
        self.search = QLineEdit()
        self.search.setPlaceholderText("Filter components" if self.horizontal else "Search components")
        self.search.setClearButtonEnabled(True)
        self.search.setObjectName("bloodwork_palette_search")
        self.search.setToolTip("Find a component on any page by name or description (Enter drops the first match, "
                               "Down enters the page)")
        self.search.textChanged.connect(self.refresh)
        self.search.returnPressed.connect(self._enter)
        self.search.installEventFilter(self)
        self.caption_btn = QToolButton()
        self.caption_btn.setObjectName("bloodwork_palette_captions")
        self.caption_btn.setText("Aa")
        self.caption_btn.setToolTip("Show names under the icons")
        self.caption_btn.setCheckable(True)
        self.caption_btn.setChecked(self.captions)
        self.caption_btn.setAutoRaise(True)
        self.caption_btn.toggled.connect(self.set_captions)
        self.tabs = PageTabs()
        self.tabs.flow.setContentsMargins(6, 0, 6, 0)
        self.tabs.currentChanged.connect(self._tab_changed)
        self.stack = QStackedWidget()
        self.stack.setObjectName("bloodwork_palette_stack")
        if self.horizontal:
            # [page tabs ............ pointer | Filter components | Aa]
            # [tile tile tile tile tile tile ... (scrolls sideways)   ]
            top.setContentsMargins(8, 0, 8, 0)
            self.search.setFixedHeight(26)
            self.tabs.flow.wrap = False
            top.addWidget(self.tabs, 0, Qt.AlignVCenter)
            top.addStretch(1)
            top.addWidget(self.pointer)
            self.search.setMaximumWidth(260)
            self.search.setMinimumWidth(180)
            top.addWidget(self.search)
            top.addWidget(self.caption_btn)
            lay.addLayout(top)
            lay.addWidget(self.stack)
            self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        else:
            top.addWidget(self.pointer)
            top.addWidget(self.search, 1)
            top.addWidget(self.caption_btn)
            lay.addLayout(top)
            lay.addWidget(self.tabs)
            line = QWidget()
            line.setObjectName("bloodwork_palette_rule")
            line.setFixedHeight(1)
            lay.addWidget(line)
            lay.addWidget(self.stack, 1)
        self.empty = QLabel("No component matches")
        self.empty.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.empty.setContentsMargins(8, 12, 8, 8)
        self.stack.addWidget(self.empty)
        self._style()
        self.rebuild()

    # -- look ------------------------------------------------------------------------------------
    @staticmethod
    def _conf(key, default):
        try:
            from spyder.config.manager import CONF
            return CONF.get("bloodwork", key, default)
        except Exception:  # noqa: BLE001
            return default

    def _style(self):
        z = self.z
        sel = QColor(z["accent"])
        sel.setAlphaF(0.22)
        sel_css = f"rgba({sel.red()},{sel.green()},{sel.blue()},{sel.alphaF():.2f})"
        self.setStyleSheet(
            f"QToolButton#bloodwork_palette_tab {{ background: transparent; color: {z['text_muted']};"
            f" padding: 3px 7px; border: none; border-bottom: 2px solid transparent; border-radius: 0px; }}"
            f"QToolButton#bloodwork_palette_tab:checked {{ color: {z['text']}; border-bottom: 2px solid {z['accent']}; }}"
            f"QToolButton#bloodwork_palette_tab:hover {{ color: {z['text']}; background: {z['element_hover']}; }}"
            f"QToolButton#bloodwork_palette_tab:disabled {{ color: {z.get('text_disabled', z['text_muted'])}; }}"
            f"QWidget#bloodwork_palette_rule {{ background: {z['border']}; }}"
            f"QListView#bloodwork_palette_page {{ background: transparent; border: none; outline: none;"
            f" color: {z['text_muted']}; font-size: {CAPTION_PX}px; }}"   # beats Spyder's QListView 10 pt
            f"QListView#bloodwork_palette_page::item {{ border: 1px solid transparent; border-radius: 6px;"
            f" margin: 1px; padding: 2px; }}"
            f"QListView#bloodwork_palette_page::item:hover {{ background: {z['element_hover']}; color: {z['text']}; }}"
            f"QListView#bloodwork_palette_page::item:selected {{ background: {sel_css}; border: 1px solid {z['accent']};"
            f" color: {z['text']}; }}"
            f"QToolButton#bloodwork_palette_pointer:checked, QToolButton#bloodwork_palette_captions:checked"
            f" {{ background: {sel_css}; border: 1px solid {z['accent']}; border-radius: 5px; }}"
            f"QLabel {{ color: {z['text_muted']}; }}"
            # the palette bar's sideways scroll bar: a thin line under the tiles (the row has 4 px for it)
            f"QListView#bloodwork_palette_page QScrollBar:horizontal {{ height: 4px; background: transparent; }}"
            f"QListView#bloodwork_palette_page QScrollBar::handle:horizontal {{ margin: 0; min-width: 24px; }}")
        try:   # Smooth themes: rounded tabs on wells, 11 px tiles (smooth_style)
            from .theme import is_smooth
            if is_smooth() and "accent_text" in z:
                from .smooth_style import palette_qss
                self.setStyleSheet(self.styleSheet() + palette_qss(z))
        except Exception:  # noqa: BLE001
            pass

    def _icon(self, c: dict, page: str) -> QIcon:
        path = c.get("icon")
        if not path:
            return QIcon()
        key = (path, page)
        if key not in self._icons:
            self._icons[key] = tinted_icon(path, page_colour(page, self.light, self.text_colour))
        return self._icons[key]

    def set_captions(self, on: bool):
        self.captions = bool(on)
        if self.caption_btn.isChecked() != self.captions:
            self.caption_btn.setChecked(self.captions)
        if self._persist:
            try:
                from spyder.config.manager import CONF
                CONF.set("bloodwork", self._caption_key, self.captions)
            except Exception:  # noqa: BLE001
                pass
        self.rebuild()

    # -- data -----------------------------------------------------------------------------------
    def _pages(self):
        """The pages for the open form's kind: a terminal (TUI) form gets the TUI page only, other forms the rest."""
        from . import bloodcli
        by_type = {c["type"]: c for c in bloodcli.CONTROLS}
        kind = "tui" if getattr(self, "kind", "forms") == "tui" else "forms"
        for page in bloodcli.PALETTE["pages"]:
            controls = [by_type[t] for t in page["types"] if t in by_type and kind in (by_type[t].get("kinds") or ["forms"])]
            if controls:
                yield page["name"], controls

    def page_names(self) -> list[str]:
        return [v.page for v in self.views]

    def page_counts(self) -> dict[str, int]:
        return {v.page: v.model().rowCount() for v in self.views}

    def current_page(self) -> str | None:
        i = self.tabs.currentIndex()
        return self.views[i].page if 0 <= i < len(self.views) else None

    def select_page(self, name: str) -> bool:
        for i, v in enumerate(self.views):
            if v.page == name:
                self.tabs.setCurrentIndex(i)
                return True
        return False

    def rebuild(self):
        """(Re)makes the page tabs and their icon grids for the current kind."""
        current = self.current_page() if self.views else None
        self.tabs.blockSignals(True)
        while self.tabs.count():
            self.tabs.removeTab(0)
        for v in self.views:
            self.stack.removeWidget(v)
            v.deleteLater()
        self.views = []
        cell = (self.CELL_BAR if self.horizontal else CELL_CAPTION) if self.captions else CELL
        for name, controls in self._pages():
            model = _PageModel(self)
            for c in controls:
                plain = c.get("plain") or c["type"]
                it = QStandardItem(self._icon(c, name), plain if self.captions else "")
                it.setData(c["type"], ROLE_TYPE)
                it.setData(plain, ROLE_NAME)
                it.setData(plain, Qt.AccessibleTextRole)
                it.setToolTip(f"<b>{plain}</b>&nbsp;&nbsp;<span style='color:{self.z['text_muted']}'>{name}</span>"
                              f"<br>{c.get('doc', '')}<br><i>click, then click the form · drag onto the form ·"
                              f" double-click to drop it now</i>")
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable | Qt.ItemIsDragEnabled)
                if not c.get("icon"):          # no glyph: show the name so the button is not blank
                    it.setText(plain)
                model.appendRow(it)
            v = PageView(name, row=self.horizontal)
            v.setModel(model)
            try:   # Smooth themes: tiles fade their hover in and ripple on press
                from .smooth_chrome import install_tile_hover
                install_tile_hover(v)
            except Exception:  # noqa: BLE001
                pass
            v.setGridSize(cell)
            if self.horizontal:
                v.setIconSize(QSize(BAR_ICON_PX, BAR_ICON_PX))
            if self.captions:                  # small captions, as under Lazarus's palette buttons
                f = v.font()
                f.setPixelSize(CAPTION_PX)
                v.setFont(f)
            v.clicked.connect(self._clicked)
            v.doubleClicked.connect(self._double)
            v.sig_pick.connect(self.pick)
            v.sig_place.connect(self._place)
            self.views.append(v)
            self.stack.addWidget(v)
            self.tabs.addTab(name)
            self.tabs.setTabToolTip(self.tabs.count() - 1, f"{name}: {len(controls)} components")
        self.tabs.blockSignals(False)
        if self.horizontal:
            self._fit_bar(cell)
        idx = next((i for i, v in enumerate(self.views) if v.page == current), 0)
        self.tabs.setCurrentIndex(idx if self.views else -1)
        self.refresh()
        if self._checked:
            self.set_checked(self._checked)

    def _fit_bar(self, cell: QSize) -> None:
        """The bar's height: one line of tabs over one row of tiles (and room for a thin scroll bar)."""
        self.tabs.updateGeometry()
        # the sideways scroll bar is a 4 px line under the tiles (palette_bar_qss), so the row needs little slack
        self.stack.setFixedHeight(cell.height() + 4)
        top = max(28, self.search.height(), self.tabs.sizeHint().height())
        self.setFixedHeight(self.stack.height() + top + 2)

    def _matches(self, q: str, it_type: str, c: dict | None) -> bool:
        if not q:
            return True
        c = c or {}
        hay = " ".join((it_type, c.get("plain", ""), c.get("doc", ""))).lower()
        return all(w in hay for w in q.split())

    def refresh(self, *_):
        """Filters every page by the search text; pages with no match lose their tab until the search changes."""
        from . import bloodcli
        by_type = {c["type"]: c for c in bloodcli.CONTROLS}
        q = self.search.text().strip().lower()
        if q and self._before_search is None:          # a search starts: come back to this page when it ends
            self._before_search = self.current_page()
        first_hit = None
        for i, v in enumerate(self.views):
            m = v.model()
            shown = 0
            for r in range(m.rowCount()):
                t = m.item(r).data(ROLE_TYPE)
                ok = self._matches(q, t, by_type.get(t))
                v.setRowHidden(r, not ok)
                shown += ok
            self.tabs.setTabText(i, f"{v.page} ({shown})" if q else v.page)
            self.tabs.setTabVisible(i, shown > 0 or not q)
            self.tabs.setTabEnabled(i, shown > 0 or not q)
            if shown and first_hit is None:
                first_hit = i
        if not q and self._before_search is not None:
            back, self._before_search = self._before_search, None
            self.select_page(back)
        cur = self.tabs.currentIndex()
        if q and first_hit is not None and not self.tabs.isTabEnabled(cur):
            self.tabs.setCurrentIndex(first_hit)
        self._tab_changed(self.tabs.currentIndex(), nothing=q and first_hit is None)

    def _tab_changed(self, i, nothing=False):
        if nothing or not (0 <= i < len(self.views)):
            self.empty.setText("No component matches" if self.views else "No components for this kind of project")
            self.stack.setCurrentWidget(self.empty)
            return
        self.stack.setCurrentWidget(self.views[i])

    def visible_types(self) -> list[str]:
        """The components shown on the current page (after the search)."""
        v = self.stack.currentWidget()
        if not isinstance(v, PageView):
            return []
        m = v.model()
        return [m.item(r).data(ROLE_TYPE) for r in range(m.rowCount()) if not v.isRowHidden(r)]

    # -- the designer's side ---------------------------------------------------------------------
    def pick(self, type_name):
        self.set_checked(type_name)
        self.sig_pick.emit(type_name)

    def set_checked(self, type_name):
        """Shows ``type_name`` as the component being placed (None: the designer finished or cancelled: the pointer)."""
        self._checked = type_name
        self.pointer.setChecked(type_name is None)
        for v in self.views:
            m = v.model()
            row = next((r for r in range(m.rowCount()) if m.item(r).data(ROLE_TYPE) == type_name), None)
            if row is None:
                v.clearSelection()
            else:
                v.setCurrentIndex(m.index(row, 0))

    def set_kind(self, kind):
        kind = kind or "forms"
        if kind != getattr(self, "kind", None):
            self.kind = kind
            self._checked = None
            self.rebuild()
            self.tabs.setCurrentIndex(0 if self.views else -1)
            self.pointer.setChecked(True)

    def set_hw_palette(self, pal):
        pass

    def _clicked(self, index):
        t = index.data(ROLE_TYPE)
        if t:
            self.pick(None if t == self._checked else t)

    def _double(self, index):
        t = index.data(ROLE_TYPE)
        if t:
            self._place(t)

    def _place(self, t):
        self.set_checked(None)
        self.sig_place.emit(t)

    def _enter(self):
        types = self.visible_types()
        if types and self.search.text().strip():
            self._place(types[0])

    def eventFilter(self, obj, e):  # noqa: N802
        if obj is self.search and e.type() == QEvent.KeyPress and e.key() == Qt.Key_Down:
            v = self.stack.currentWidget()
            if isinstance(v, PageView):
                m = v.model()
                row = next((r for r in range(m.rowCount()) if not v.isRowHidden(r)), None)
                if row is not None:
                    v.setFocus()
                    v.setCurrentIndex(m.index(row, 0))
                    return True
        return super().eventFilter(obj, e)

    def keyPressEvent(self, e):  # noqa: N802
        """Ctrl+PgUp / Ctrl+PgDn / Ctrl+Tab: the previous / next page."""
        n = self.tabs.count()
        if n and e.modifiers() & Qt.ControlModifier and e.key() in (Qt.Key_PageUp, Qt.Key_PageDown, Qt.Key_Tab,
                                                                     Qt.Key_Backtab):
            step = -1 if e.key() in (Qt.Key_PageUp, Qt.Key_Backtab) else 1
            i = self.tabs.currentIndex()
            for _ in range(n):
                i = (i + step) % n
                if self.tabs.isTabEnabled(i):
                    break
            self.tabs.setCurrentIndex(i)
            e.accept()
            return
        super().keyPressEvent(e)
