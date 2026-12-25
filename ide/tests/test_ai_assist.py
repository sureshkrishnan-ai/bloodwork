"""The AI assistant's settings (Settings › AI; the Agent pane reads them) and the rules it gives a model for a
Blood project."""

from __future__ import annotations

from bloodwork_ide import ai_assist as A


def test_settings_default_local(tmp_path, monkeypatch):
    monkeypatch.setenv("SPYDER_CONFDIR", str(tmp_path))
    s = A.load_settings()
    assert s["provider"] == "local" and s["host"] == "127.0.0.1" and s["port"] == 8099
    assert s["gpu_layers"] == 99 and s["context"] == 8192 and s["max_tokens"] == 1400
    assert s["server"] == "llama-server" and s["model_path"] == ""      # nothing of one machine
    A.save_settings({"api_key": "x", "model": "m"})      # an old cloud-only file: local stays the default
    assert A.load_settings()["provider"] == "local"
    assert A.settings_path().parent == tmp_path


def test_blood_rules_name_blood_and_bloodcell():
    for chat in (False, True):
        rules = A.rules_for("blood", chat=chat)
        assert "Blood" in rules and "Bloodcell" in rules and "mut frmMain: MainForm" in rules
        assert "Blood" + "Shell" not in rules and "Rust" not in rules and "gp" + "ui" not in rules
