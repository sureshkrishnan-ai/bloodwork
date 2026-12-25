"""Terminal pane (Spyder dockable plugin): terminal apps run here on a real pseudo-terminal (F9 of a
terminal project); a shell in the project folder is one click away."""

from __future__ import annotations

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.plugins import SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..terminal_pane import TerminalPane
from . import icon


class TerminalMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.pane = TerminalPane(self)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.pane)
        self.setLayout(lay)

    def get_title(self):
        return "Terminal"

    def get_focus_widget(self):
        return self.pane.view

    def setup(self):
        pass

    def update_actions(self):
        pass


class TerminalPlugin(SpyderDockablePlugin):
    NAME = "bw_terminal"
    REQUIRES = []
    OPTIONAL = []
    WIDGET_CLASS = TerminalMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Terminal"

    @staticmethod
    def get_description():
        return "A terminal inside the IDE: terminal apps run here (F9), and a shell in the project folder."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.console")

    def on_initialize(self):
        pass

    @property
    def pane(self) -> TerminalPane:
        return self.get_widget().pane

    def on_close(self, cancelable=False):
        try:
            self.pane.stop()
        except Exception:  # noqa: BLE001
            pass
        return True
