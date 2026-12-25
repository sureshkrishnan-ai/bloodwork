"""Help > About Bloodwork."""

from __future__ import annotations

from qtpy.QtCore import Qt
from qtpy.QtGui import QFont
from qtpy.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLabel, QPlainTextEdit,
                            QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from . import licensing
from .branding import mascot_pixmap


class AboutDialog(QDialog):
    def __init__(self, parent=None, tab: int = 0):
        super().__init__(parent)
        self.setWindowTitle("About Bloodwork")
        self.setObjectName("bw_about")
        lay = QVBoxLayout(self)
        text = QLabel(
            "<h2 style='color:#dc1f3a'>Bloodwork</h2>"
            f"<p>RAD IDE for the Blood language — version {licensing.VERSION}</p>"
            "<p>Design forms on Bloodcell's components, write the logic in Blood, run and debug on Linux and "
            "Android. Any Blood package opens as a project (<i>package.blood</i>).</p>"
            "<p style='color:#a2a2a2'>Built on Spyder (MIT) and Qt; Blood by Anomaly (MIT).</p>")
        text.setWordWrap(True)
        text.setOpenExternalLinks(True)
        text.setTextInteractionFlags(Qt.TextBrowserInteraction)
        lay.addWidget(text)
        bb = QDialogButtonBox(QDialogButtonBox.Close)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        self.resize(460, 240)

    @staticmethod
    def _jump(edit: QPlainTextEdit, name: str) -> None:
        doc = edit.document()
        cur = doc.find(f"\n{name} ")
        if not cur.isNull():
            edit.setTextCursor(cur)
            edit.centerCursor()
