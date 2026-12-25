"""Git pane (Spyder dockable plugin): the open project's changes, diff, commit, branches, history,
fetch / pull / push (git_pane.py), beside the file explorer."""

from __future__ import annotations

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.plugins import Plugins, SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..git_pane import GitPane
from . import icon


class GitMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.pane = GitPane(self)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.pane)
        self.setLayout(lay)

    def get_title(self):
        return "Git"

    def get_focus_widget(self):
        return self.pane.message

    def setup(self):
        pass

    def update_actions(self):
        pass


class GitPlugin(SpyderDockablePlugin):
    NAME = "bw_git"
    REQUIRES = []
    OPTIONAL = [Plugins.Editor]
    WIDGET_CLASS = GitMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Git"

    @staticmethod
    def get_description():
        return "The project's git repository: changes, diff, commit, branches, history, fetch, pull and push."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.source-branch")

    def on_initialize(self):
        self.pane.sig_open_file.connect(self._open_file)

    @property
    def pane(self) -> GitPane:
        return self.get_widget().pane

    def set_project(self, root) -> None:
        self.pane.set_project(root)

    def _open_file(self, path: str) -> None:
        editor = self.get_plugin(Plugins.Editor, error=False)
        if editor is not None:
            editor.load(path)

    def on_close(self, cancelable=False):
        try:
            self.pane.stop()
        except Exception:  # noqa: BLE001
            pass
        return True
