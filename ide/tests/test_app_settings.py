"""Project Options > Application, Version info and Run: .bloodwork/settings.toml [application] / [version] / [run]
and the package.blood version, written without losing comments; the build number goes up on Package when asked."""

import tomllib

import pytest

from bloodwork_ide import app_settings as A

SETTINGS = '''# my app
[run]
args = []
renderer = "cpu"   # keep me

[deploy]
icon = "assets/old.png"
'''


def make(tmp_path):
    (tmp_path / ".bloodwork").mkdir()
    (tmp_path / ".bloodwork" / "settings.toml").write_text(SETTINGS)
    (tmp_path / "package.blood").write_text('Package {\n    name: "my_app"\n    version: "0.1.0"\n    entry: "my_app.main"\n}\n')
    return tmp_path


def test_load_defaults_and_old_deploy_icon(tmp_path):
    s = A.load(make(tmp_path))
    assert (s.major, s.minor, s.release, s.build) == (0, 1, 0, 0)
    assert s.icon == "assets/old.png" and s.args == [] and s.env == {}


def test_save_round_trips_and_keeps_comments(tmp_path):
    root = make(tmp_path)
    s = A.load(root)
    s.title, s.app_id, s.company, s.copyright = "My App", "dev.example.myapp", "Example Ltd", "© 2026 Example"
    s.major, s.minor, s.release, s.build, s.auto_increment = 1, 2, 3, 7, True
    s.args, s.working_dir, s.env = ["--db", "my data.db"], "data", {"RUST_LOG": "debug"}
    s.icon = "assets/icon.png"
    A.save(root, s)
    text = (root / ".bloodwork" / "settings.toml").read_text()
    assert "# my app" in text and "# keep me" in text
    data = tomllib.loads(text)
    assert data["application"] == {"title": "My App", "version": "1.2.3", "icon": "assets/icon.png",
                                   "app_id": "dev.example.myapp"}
    assert data["version"] == {"build": 7, "auto_increment": True, "company": "Example Ltd", "copyright": "© 2026 Example"}
    assert data["run"] == {"args": ["--db", "my data.db"], "renderer": "cpu", "working_dir": "data",
                           "env": {"RUST_LOG": "debug"}}
    assert data["deploy"]["icon"] == "assets/icon.png"
    assert 'version: "1.2.3"' in (root / "package.blood").read_text()
    assert A.load(root) == s
    assert A.bump_build(root) == 8 and A.load(root).build == 8


def test_errors():
    s = A.AppSettings(app_id="not an id", env={"BAD-NAME": "1"})
    assert len(s.errors()) == 2


@pytest.mark.gui
def test_dialog_has_the_pages_and_saves(tmp_path):
    from qtpy.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])  # noqa: F841 - kept alive for the widgets
    from bloodwork_ide.project_options import ProjectOptionsDialog
    root = make(tmp_path)
    dlg = ProjectOptionsDialog(None, root)
    assert [dlg.tabs.tabText(i) for i in range(dlg.tabs.count())] == ["Application", "Version info", "Run", "Targets"]
    dlg.app_title.setText("Hello")
    dlg.ver[0].setValue(2)
    dlg.run_params.setText("--x 'a b'")
    dlg.run_env.setPlainText("A=1\nB=two")
    assert dlg.save()
    data = tomllib.loads((root / ".bloodwork" / "settings.toml").read_text())
    assert data["application"]["title"] == "Hello" and data["application"]["version"] == "2.1.0"
    assert data["run"]["args"] == ["--x", "a b"] and data["run"]["env"] == {"A": "1", "B": "two"}
