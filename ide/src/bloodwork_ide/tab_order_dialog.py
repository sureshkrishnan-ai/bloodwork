"""The "Tab Order…" dialog: each container's controls in tab order, reordered with Up/Down.

OK writes every container's order as ``tab_order`` properties in one undo step
(:meth:`DesignSession.set_tab_orders`); Cancel changes nothing. The order is per container, as the
form host applies it (Lazarus ``TabOrder``), so the dialog shows one list per container.
"""

from __future__ import annotations

from qtpy.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QListWidget,
                            QPushButton, QVBoxLayout)

from .design_model import DesignSession


class TabOrderDialog(QDialog):
    def __init__(self, session: DesignSession, parent=None, container: str | None = None):
        super().__init__(parent)
        self.setObjectName("bw_tab_order_dialog")
        self.setWindowTitle("Tab Order")
        self.session = session
        self.parents = [p for p in session.tab_parents() if session.tab_order(p)]
        self.orders: dict = {p: session.tab_order(p) for p in self.parents}
        self.applied = False

        self.container = QComboBox()
        self.container.setObjectName("bw_tab_order_container")
        for p in self.parents:
            self.container.addItem("(form)" if p is None else p, p)
        self.list = QListWidget()
        self.list.setObjectName("bw_tab_order_list")
        self.up = QPushButton("Up")
        self.up.setObjectName("bw_tab_order_up")
        self.down = QPushButton("Down")
        self.down.setObjectName("bw_tab_order_down")
        self.up.clicked.connect(lambda: self.move(-1))
        self.down.clicked.connect(lambda: self.move(1))
        self.container.currentIndexChanged.connect(lambda _i: self._fill())
        self.list.currentRowChanged.connect(lambda _r: self._update_buttons())

        side = QVBoxLayout()
        side.addWidget(self.up)
        side.addWidget(self.down)
        side.addStretch(1)
        mid = QHBoxLayout()
        mid.addWidget(self.list, 1)
        mid.addLayout(side)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        lay = QVBoxLayout(self)
        lay.addWidget(QLabel("Container:"))
        lay.addWidget(self.container)
        lay.addLayout(mid, 1)
        lay.addWidget(buttons)
        if container in self.parents:
            self.container.setCurrentIndex(self.parents.index(container))
        self._fill()
        self.resize(360, 420)

    def current_parent(self):
        return self.container.currentData() if self.parents else None

    def _fill(self) -> None:
        self.list.clear()
        for name in self.orders.get(self.current_parent(), []):
            t = self.session.type_of(name) or ""
            self.list.addItem(f"{name}  ({t})" if t else name)
        if self.list.count():
            self.list.setCurrentRow(0)
        self._update_buttons()

    def _update_buttons(self) -> None:
        r = self.list.currentRow()
        self.up.setEnabled(r > 0)
        self.down.setEnabled(0 <= r < self.list.count() - 1)

    def move(self, step: int) -> None:
        r = self.list.currentRow()
        order = self.orders.get(self.current_parent(), [])
        j = r + step
        if r < 0 or not 0 <= j < len(order):
            return
        order[r], order[j] = order[j], order[r]
        self._fill()
        self.list.setCurrentRow(j)

    def accept(self) -> None:
        changed = {p: o for p, o in self.orders.items() if o != self.session.tab_order(p)}
        if changed:
            self.session.set_tab_orders(changed)
            self.applied = True
        super().accept()
