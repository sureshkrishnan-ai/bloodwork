"""Typing in an agent terminal must not rename its tab on every key (a rename re-lays out every dock: the
designer and palette flickered); a spinner in front of the title is ignored."""

import pytest

pytestmark = pytest.mark.gui


def test_tab_renamed_only_when_the_words_change(tmp_path):
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widgets
    from bloodwork_ide.agent_dock import AgentDock
    from bloodwork_ide.terminal_pane import TerminalView
    dock = AgentDock()
    term = TerminalView(dock)
    dock.tabs.addTab(term, "Terminal 1")
    renames = []
    orig = dock.tabs.setTabText
    dock.tabs.setTabText = lambda i, s: (renames.append(s), orig(i, s))
    for spinner in ("✳ Claude Code", "✶ Claude Code", "⠂ Claude Code", "✻ Claude Code"):
        dock._titled(term, spinner)
    assert renames == ["Claude Code"]
