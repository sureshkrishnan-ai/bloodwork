"""Object Inspector pane (Spyder dockable plugin)."""

from __future__ import annotations

from qtpy.QtWidgets import QVBoxLayout
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..inspector_widget import InspectorWidget
from . import icon


class InspectorMainWidget(PluginMainWidget):
    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.inspector = InspectorWidget()
        # the right column (mock-up): the Object Inspector alone; the Structure tree is its own pane on the left
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self.inspector)
        self.setLayout(lay)
        self.setMinimumWidth(300)          # Delphi's Object Inspector: name | value always both visible
        self.inspector.setMinimumWidth(290)

    def get_title(self):
        return "Object Inspector"

    def get_focus_widget(self):
        return self.inspector.props

    def setup(self):
        pass

    def update_actions(self):
        pass


class InspectorPlugin(SpyderDockablePlugin):
    NAME = "bw_inspector"
    REQUIRES = []
    OPTIONAL = ["bw_designer"]
    WIDGET_CLASS = InspectorMainWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    @staticmethod
    def get_name():
        return "Object Inspector"

    @staticmethod
    def get_description():
        return "Properties and events of the selected form controls."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.tune-variant")

    def on_initialize(self):
        pass

    @on_plugin_available(plugin="bw_designer")
    def on_designer_available(self):
        designer = self.get_plugin("bw_designer")
        insp = self.get_widget().inspector
        insp.set_session(designer.session)
        insp.sig_goto_handler.connect(lambda target, event: designer.goto_handler(target, event))
        insp.sig_menu_editor.connect(lambda name: designer.menu_editor(name))
        insp.sig_pages_editor.connect(lambda name: designer.pages_editor(name))
        insp.sig_status.connect(lambda m: designer.get_widget().status.setText(m))
        designer.sig_session_changed.connect(lambda *_: insp.set_session(designer.session))

