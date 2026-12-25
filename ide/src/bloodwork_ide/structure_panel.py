"""Bloodwork's Structure view (RAD Studio's Structure pane): the form and its controls as a tree, parents over
their children, non-visual components under their own node. Selecting a node selects the control on the form;
selecting on the form selects the node."""
from __future__ import annotations

from qtpy.QtCore import Qt
from qtpy.QtWidgets import QAbstractItemView, QLabel, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

ROLE_NAME = Qt.UserRole + 1


_ICONS: dict = {}


def _plain(t: str) -> str:
    try:
        from .design_model import plain_type
        return plain_type(t)
    except Exception:  # noqa: BLE001
        return t


def _type_icon(t: str):
    """The control's palette glyph, small and muted (None without one)."""
    if t in _ICONS:
        return _ICONS[t]
    icon = None
    try:
        from . import bloodcli
        from .tool_palette import tinted_icon
        from qtpy.QtGui import QColor
        from .spyder_patches import current_theme
        from .theme import ZED
        c = next((c for c in bloodcli.CONTROLS if c["type"] == t), None)
        if c and c.get("icon"):
            icon = tinted_icon(c["icon"], QColor(ZED[current_theme()]["text_muted"]), 14)
    except Exception:  # noqa: BLE001
        icon = None
    _ICONS[t] = icon
    return icon


class StructurePanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.session = None
        self._syncing = False
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        head = QLabel("Structure")
        head.setObjectName("bloodwork_pane_head")
        lay.addWidget(head)
        self.tree = QTreeWidget()
        self.tree.setObjectName("bloodwork_structure")
        self.tree.setHeaderHidden(True)
        # the mock-up's rows: icon + name, the control's type right-aligned and muted
        self.tree.setColumnCount(2)
        from qtpy.QtWidgets import QHeaderView
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.tree.setUniformRowHeights(True)
        self.tree.setIndentation(14)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.itemSelectionChanged.connect(self._picked)
        lay.addWidget(self.tree, 1)

    def set_session(self, session) -> None:
        if session is self.session:
            return
        self.session = session
        if session is not None:
            session.subscribe(self._changed)
        self.rebuild()

    def _changed(self, what: str) -> None:
        if what in ("doc", "saved"):
            self.rebuild()
        elif what == "selection":
            self._select_from_session()

    def rebuild(self) -> None:
        self._syncing = True
        try:
            self.tree.clear()
            s = self.session
            if s is None:
                return
            doc = s.doc
            root = QTreeWidgetItem([doc.get("name", "Form"), "Form"])
            root.setToolTip(0, doc.get("caption", ""))
            root.setData(0, ROLE_NAME, "")
            self._style_type(root)
            self.tree.addTopLevelItem(root)

            def add(parent_item, nodes):
                for n in nodes:
                    t = n.get("type", "")
                    it = QTreeWidgetItem([n["name"], _plain(t)])
                    it.setData(0, ROLE_NAME, n["name"])
                    it.setToolTip(0, f"{n['name']}: {t}")
                    ic = _type_icon(t)
                    if ic is not None:
                        it.setIcon(0, ic)
                    self._style_type(it)
                    parent_item.addChild(it)
                    add(it, n.get("children", []))
            add(root, doc.get("children", []))
            comps = doc.get("components", [])
            if comps:
                c_item = QTreeWidgetItem(["Components"])
                c_item.setFlags(Qt.ItemIsEnabled)
                root.addChild(c_item)
                add(c_item, comps)
            self.tree.expandAll()
        finally:
            self._syncing = False
        self._select_from_session()

    def _style_type(self, it: QTreeWidgetItem) -> None:
        it.setTextAlignment(1, int(Qt.AlignRight | Qt.AlignVCenter))
        try:
            from qtpy.QtGui import QBrush, QColor
            from .spyder_patches import current_theme
            from .theme import ZED
            it.setForeground(1, QBrush(QColor(ZED[current_theme()]["text_muted"])))
            f = it.font(1)
            f.setPointSizeF(max(7.0, f.pointSizeF() * 0.88))
            it.setFont(1, f)
        except Exception:  # noqa: BLE001 - outside the IDE
            pass

    def _select_from_session(self) -> None:
        s = self.session
        if s is None:
            return
        want = set(s.selection)
        self._syncing = True
        try:
            it = self.tree.invisibleRootItem()
            stack = [it]
            while stack:
                cur = stack.pop()
                for i in range(cur.childCount()):
                    ch = cur.child(i)
                    name = ch.data(0, ROLE_NAME)
                    ch.setSelected((name in want) if name else (not want and name == ""))
                    stack.append(ch)
        finally:
            self._syncing = False

    def _picked(self) -> None:
        if self._syncing or self.session is None:
            return
        names = [it.data(0, ROLE_NAME) for it in self.tree.selectedItems() if it.data(0, ROLE_NAME)]
        self.session.select(names)
