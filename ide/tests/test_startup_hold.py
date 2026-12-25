"""Start-up without visible jumps: the main window is built off screen and appears once (spyder_patches)."""

import pytest

pytestmark = pytest.mark.gui


class FakeWindow:
    """Just what hold_window / reveal_window use of Spyder's MainWindow."""

    def __init__(self, qmain):
        self.q = qmain
        self.splash = None

    def __getattr__(self, name):
        return getattr(self.q, name)

    def get_plugin(self, name, error=False):
        return None


def test_window_held_until_every_part_is_done():
    from qtpy.QtCore import Qt
    from qtpy.QtWidgets import QApplication, QDockWidget, QLabel, QMainWindow

    from bloodwork_ide import spyder_patches as sp
    app = QApplication.instance() or QApplication([])
    q = QMainWindow()
    q.setCentralWidget(QLabel("x"))
    dock = QDockWidget("d")
    q.addDockWidget(Qt.LeftDockWidgetArea, dock)
    w = FakeWindow(q)
    sp.hold_window(w)
    q.show()
    assert q.testAttribute(Qt.WA_DontShowOnScreen)
    assert q.isVisible() and dock.isVisible()        # layout code sees a shown window
    sp.reveal_window(w, "post_visible")
    assert w._bw_held                                 # the project is not open yet
    sp.reveal_window(w, "startup")
    assert not w._bw_held
    assert not q.testAttribute(Qt.WA_DontShowOnScreen)
    assert q.isVisible() and dock.isVisible()
    q.close()
    app.processEvents()


def test_menu_stylesheet_is_built_once_and_stays_editable():
    from qtpy.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from bloodwork_ide import spyder_patches as sp
    sp._patch_startup_speed()
    from spyder.api.widgets.menus import SpyderMenu
    a, b = SpyderMenu._generate_stylesheet(), SpyderMenu._generate_stylesheet()
    assert a.toString() == b.toString() and "QMenu" in a.toString()
    a["QMenu::item"].setValues(color="red")           # the editor's todo menu edits its own copy
    assert "red" in a.toString() and "red" not in b.toString()
