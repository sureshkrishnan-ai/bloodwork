"""The Agent pane is a plugin; there is no separate AI Assistant pane."""

from pathlib import Path


def test_no_ai_assistant_pane():
    from bloodwork_ide import launcher
    plugins = launcher.bw_plugins()
    assert "bw_ai" not in plugins and "bw_agent" in plugins
    src = Path(launcher.__file__).with_name("spyder_patches.py").read_text()
    assert '["bw_inspector", "bw_agent"]' in src
