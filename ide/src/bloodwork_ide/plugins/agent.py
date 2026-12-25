"""Agent pane (Spyder dockable plugin): an AI agent CLI working in the open project, with its plan,
journal and commits beside it (agent_dock.py)."""

from __future__ import annotations

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.plugins import SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..agent_dock import AgentDock
from . import icon


class AgentMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.dock = AgentDock(self)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.dock)
        self.setLayout(lay)

    def get_title(self):
        return "Agent"

    def get_focus_widget(self):
        return self.dock.term or self.dock.tabs

    def setup(self):
        pass

    def update_actions(self):
        pass


class AgentPlugin(SpyderDockablePlugin):
    NAME = "bw_agent"
    REQUIRES = []
    OPTIONAL = ["bw_designer"]
    WIDGET_CLASS = AgentMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Agent"

    @staticmethod
    def get_description():
        return "An AI agent (Claude Code, Codex, Gemini CLI, OpenCode, Aider or a local model) building the open project."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.robot-outline")

    def on_initialize(self):
        self.dock.sig_forms_changed.connect(self._forms_changed)

    @property
    def dock(self) -> AgentDock:
        return self.get_widget().dock

    def set_project(self, root) -> None:
        self.dock.set_project(root)

    def _forms_changed(self, paths: list) -> None:
        designer = self.get_plugin("bw_designer", error=False)
        if designer is not None:
            designer.reload_from_disk(paths)

    def on_close(self, cancelable=False):
        try:
            self.dock.stop_all()
        except Exception:  # noqa: BLE001
            pass
        return True
