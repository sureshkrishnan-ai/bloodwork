"""The window layout after the Smooth mock-up (ide_layout.py, spyder_patches.BwLayout): the palette bar on top,
Structure / Project | Design | Code | Inspector, no bottom panel by default (a drawer opened on demand), the
status pills, the horizontal palette, the inspector's Style tab and the layout migration."""

from __future__ import annotations

from pathlib import Path

import pytest


@pytest.fixture
def app():
    from qtpy.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


def test_default_layout_has_no_bottom_panel():
    src = (Path(__file__).parents[1] / "src/bloodwork_ide/spyder_patches.py").read_text()
    body = src[src.index("class BwLayout"):src.index("def dock_bars")]
    assert 'self.add_area(["bw_palette"], row=0, column=0, col_span=4)' in body
    assert '["bw_structure"], row=1, column=0' in body and "[Plugins.Editor], row=1, column=2" in body
    drawer = body[body.index('["bw_runner"'):]
    assert "visible=False" in drawer[:400]          # Output / Debug / Terminal / Find: hidden until asked for


def test_layout_version_bumped_and_structure_is_a_pane():
    from bloodwork_ide import launcher
    assert launcher.LAYOUT_VERSION >= 11              # the saved window state is dropped once: new default
    assert "bw_structure" in launcher.bw_plugins()


@pytest.mark.gui
def test_palette_bar_is_one_row_with_the_filter_on_the_right(app):
    from bloodwork_ide.tool_palette import ToolPalette
    w = ToolPalette(captions=None, horizontal=True)
    w.resize(1800, 140)
    w.show()
    app.processEvents()
    assert w.captions is True                          # labelled tiles, as in the mock-up
    assert w.search.placeholderText() == "Filter components"
    v = w.views[0]
    assert v.row and not v.isWrapping()
    assert w.tabs.height() < 40                        # one line of page tabs
    assert w.search.geometry().left() > w.tabs.geometry().right()
    assert w.height() < 140
    # the same behaviour as the pane: filter, pick, place
    w.search.setText("chart")
    app.processEvents()
    assert "BarChart" in w.visible_types()
    picked = []
    w.sig_pick.connect(picked.append)
    w.search.setText("")
    w.pick("Button")
    assert picked == ["Button"] and not w.pointer.isChecked()


@pytest.mark.gui
def test_inspector_style_tab_filters_look_categories(app):
    from bloodwork_ide.inspector_widget import InspectorWidget
    w = InspectorWidget()
    assert [w.switch.tabText(i) for i in range(w.switch.count())] == ["Properties", "Events", "Style"]
    a = w._category("Appearance")
    b = w._category("Behavior")
    w.switch.setCurrentIndex(2)
    assert w.tabs.currentIndex() == 0 and not a.isHidden() and b.isHidden()
    w.switch.setCurrentIndex(1)
    assert w.tabs.currentIndex() == 1
    w.switch.setCurrentIndex(0)
    assert not b.isHidden()
    w.tabs.setCurrentIndex(1)                          # code switching pages directly: the switch follows
    assert w.switch.currentIndex() == 1


def test_status_helpers(tmp_path, monkeypatch):
    from bloodwork_ide import ide_layout as L
    (tmp_path / ".git").mkdir()
    (tmp_path / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
    (tmp_path / "app").mkdir()
    assert L.git_branch(tmp_path / "app") == "main"
    assert L.git_branch(Path("/")) == ""
    monkeypatch.setattr(L, "_BLOOD_VERSION", None)
    monkeypatch.setenv("BLOODWORK_BLOOD_VERSION", "0.0.22")
    assert L.blood_version() == "0.0.22"


def test_runner_does_not_pop_the_drawer(monkeypatch):
    """A build or run brings Output to the front only when it is already open (or output_on_run is on)."""
    from bloodwork_ide.plugins.runner import RunnerPlugin

    class Dock:
        def __init__(self, vis):
            self.vis = vis

        def isVisible(self):  # noqa: N802
            return self.vis

    shown = []
    fake = type("R", (), {"switch_to_plugin": lambda self: shown.append(1)})()
    fake.dockwidget = Dock(False)
    RunnerPlugin.reveal(fake)
    assert shown == []
    fake.dockwidget = Dock(True)
    RunnerPlugin.reveal(fake)
    assert shown == [1]


class _Conf:
    """A dict-backed stand-in for Spyder's CONF (get/set by section and option)."""

    def __init__(self, values):
        self.v = dict(values)

    def get(self, section, option, default=None):
        return self.v.get((section, option), default)

    def set(self, section, option, value):
        self.v[(section, option)] = value


def test_font_migration_keeps_a_users_own_sizes():
    from bloodwork_ide import launcher
    shipped = _Conf({("appearance", "font/size"): 11, ("appearance", "app_font/size"): 10})
    assert launcher.migrate_fonts(shipped) == ["font/size"]          # the 11 pt we shipped -> 12 px code
    assert shipped.get("appearance", "font/size") == launcher.EDITOR_FONT_PT == 9
    assert shipped.get("appearance", "app_font/size") == launcher.UI_FONT_PT == 10
    own = _Conf({("appearance", "font/size"): 14, ("appearance", "app_font/size"): 12})
    assert launcher.migrate_fonts(own) == []                         # a deliberate choice stays
    assert own.get("appearance", "font/size") == 14 and own.get("appearance", "app_font/size") == 12
    shipped.set("appearance", "font/size", 11)                       # once only
    assert launcher.migrate_fonts(shipped) == [] and shipped.get("appearance", "font/size") == 11
    assert launcher.LAYOUT_VERSION >= 12


def test_drawer_closed_on_every_start_and_density_in_every_theme():
    from bloodwork_ide import spyder_patches, theme
    assert {"bw_runner", "bw_debug", "bw_terminal", "find_in_files"} <= set(spyder_patches.DRAWER_PANES)
    assert {"ipython_console", "variable_explorer", "historylog", "help", "plots"} <= set(spyder_patches.SPYDER_PANES)
    src = (Path(__file__).parents[1] / "src/bloodwork_ide/spyder_patches.py").read_text()
    assert "close_drawer(self)" in src[src.index("def post_visible_setup"):]
    for t in ("dark", "light"):
        qss = theme.ide_qss(t)
        assert qss.rstrip().endswith(theme.density_qss().rstrip())   # last, so a theme layer cannot undo it
    assert "height: 26px" in theme.density_qss() and "height: 24px" in theme.density_qss()


@pytest.mark.gui
def test_palette_bar_is_slim(app):
    from bloodwork_ide.tool_palette import ToolPalette
    w = ToolPalette(captions=True, horizontal=True)
    w.resize(1800, 140)
    w.show()
    app.processEvents()
    assert w.height() <= 84                              # + the island's padding: the mock-up's ~96 px bar
    assert w.views[0].iconSize().width() == 20
