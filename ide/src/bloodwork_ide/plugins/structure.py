"""Structure pane (the left column's top: the open form's controls as a tree, over the Project files)."""

from __future__ import annotations

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..structure_panel import StructurePanel
from . import icon


class StructureMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.structure = StructurePanel()
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.structure)
        self.setLayout(lay)
        self.setMinimumWidth(200)

    def get_title(self):
        return "Structure"

    def get_focus_widget(self):
        return self.structure.tree

    def setup(self):
        pass

    def update_actions(self):
        pass


class StructurePlugin(SpyderDockablePlugin):
    NAME = "bw_structure"
    REQUIRES = []
    OPTIONAL = ["bw_designer"]
    WIDGET_CLASS = StructureMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Structure"

    @staticmethod
    def get_description():
        return "The open form's controls as a tree."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.file-tree-outline")

    def on_initialize(self):
        pass

    @on_plugin_available(plugin="bw_designer")
    def on_designer_available(self):
        designer = self.get_plugin("bw_designer")
        panel = self.get_widget().structure
        panel.set_session(designer.session)
        designer.sig_session_changed.connect(lambda *_: panel.set_session(designer.session))
