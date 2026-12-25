"""The Agent dock: agent start with the bloodwork tools on PATH, the
task box, live form reloads, the progress panel and Undo last task. A shell script stands in for
the agent CLI; nothing is sent anywhere."""

import os
import shutil
import subprocess
import time

import pytest
from qtpy.QtWidgets import QApplication, QMessageBox

from bloodwork_ide import agent_dock as D


@pytest.fixture
def app():
    return QApplication.instance() or QApplication([])


def wait(app, cond, timeout=10.0):
    end = time.time() + timeout
    while time.time() < end:
        app.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    return False


@pytest.fixture
def repo(project_copy, tmp_path, monkeypatch):
    monkeypatch.setenv("SPYDER_CONFDIR", str(tmp_path / "conf"))
    root = project_copy("calculator")
    for f in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".mcp.json"):
        (root / f).unlink(missing_ok=True)
    shutil.rmtree(root / ".agent", ignore_errors=True)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(g + ["add", "-A"], cwd=root, check=True)
    subprocess.run(g + ["commit", "-qm", "start"], cwd=root, check=True)
    return root


def test_env_has_tools_and_only_asked_for_keys(repo):
    a = next(x for x in D.agents() if x.key == "claude")
    s = {"api_key": "sk-test", "workspace_id": "ws1"}
    env = D.agent_env(a, repo, use_bw_key=False, settings=s)
    assert env["PATH"].split(os.pathsep)[0] == str(repo / ".bloodwork/bin")
    link = repo / ".bloodwork/bin/bloodwork"
    assert not link.exists() or link.resolve().name in ("bloodwork", "run-bloodwork.sh")
    assert env["BLOODWORK_PROJECT"] == str(repo) and "SPYDER_CONFDIR" not in env
    assert env.get("ANTHROPIC_API_KEY") != "sk-test"                      # own login by default
    env = D.agent_env(a, repo, use_bw_key=True, settings=s)
    assert env["ANTHROPIC_API_KEY"] == "sk-test" and env["ANTHROPIC_CUSTOM_HEADERS"] == "anthropic-workspace-id: ws1"
    local = next(x for x in D.agents() if x.key == "aider-local")
    assert "OPENAI_API_KEY" not in D.agent_env(local, repo, True, {"oa_api_key": "k"}) or \
        os.environ.get("OPENAI_API_KEY")                                 # a local agent never gets a cloud key


@pytest.mark.needs_cli
def test_dock_runs_an_agent_and_tracks_its_work(app, repo, monkeypatch):
    dock = D.AgentDock()
    dock.resize(1400, 600)
    dock.show()
    app.processEvents()
    dock.set_project(repo)
    flat = lambda: dock.term.text().replace("\n", "")   # noqa: E731 - long lines wrap on the screen
    # a fake agent: says where `bloodwork` is, then echoes what it is told, like an agent's input box
    fake = D.Agent("fake", "Fake agent", "sh", ("-c", 'echo "tools: $(command -v bloodwork)"; read line; echo "GOT:$line"; sleep 30'))
    assert dock.start(fake)
    assert (repo / "AGENTS.md").is_file() and (repo / ".agent/index.md").is_file()   # memory files first
    assert wait(app, lambda: "tools: " in flat())
    assert dock.send_task("Build MainForm from its spec")
    assert wait(app, lambda: "GOT:Build MainForm from its spec" in flat())

    # the agent changes the form with the bloodwork tools: the dock reports it once the writes settle
    seen = []
    dock.sig_forms_changed.connect(seen.append)
    from bloodwork_ide import agent_cli as C
    C.tool_form_edit("MainForm", [{"op": "set", "name": "lbl_display", "props": {"caption": "Agent was here"}}],
                     C.project(repo))
    assert wait(app, lambda: seen, 15)
    assert any(p.endswith("main_form.form") for p in seen[0])
    # plan and journal show in the progress panel
    (repo / "main_form.plan.md").write_text("# MainForm plan\n- ☑ btn_7 on_click\n- ◐ btn_8 on_click\n")
    C.tool_journal_add("set the status caption", "", C.project(repo))
    dock.progress.refresh()
    plan = [dock.progress.plan.item(i).text() for i in range(dock.progress.plan.count())]
    assert plan == ["☑ btn_7 on_click   (main_form)", "◐ btn_8 on_click   (main_form)"]
    assert "set the status caption" in dock.progress.journal.toPlainText()
    assert dock.plan_btn.text() == "Plan 1/2" and dock.progress.isHidden()     # closed until asked for
    dock.plan_btn.setChecked(True)
    assert not dock.progress.isHidden()

    # one task = one commit; Undo last task reverts it
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(g + ["add", "-A"], cwd=repo, check=True)
    subprocess.run(g + ["commit", "-qm", "spec: MainForm / status caption"], cwd=repo, check=True)
    for k in ("GIT_AUTHOR_NAME", "GIT_COMMITTER_NAME"):
        monkeypatch.setenv(k, "t")
    for k in ("GIT_AUTHOR_EMAIL", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(k, "t@example.com")
    monkeypatch.setattr(QMessageBox, "information", lambda *a, **k: None)
    monkeypatch.setattr(QMessageBox, "warning", lambda _p, _t, text: pytest.fail(text))
    assert dock.progress.undo_last(confirm=False).endswith("spec: MainForm / status caption")
    assert "Agent was here" not in (repo / "main_form.form").read_text()
    assert "Revert" in subprocess.run(["git", "log", "-1", "--format=%s"], cwd=repo, capture_output=True,
                                      text=True).stdout
    dock.stop()
    assert not dock.term.is_running() and dock.new_btn.isEnabled()
    # + opens a plain terminal in the project, in a tab of its own
    assert dock.new_terminal() and dock.tabs.count() == 2 and dock.tabs.currentIndex() == 1
    # closing the project leaves the sessions running (only closing a tab or quitting ends one)
    dock.set_project(None)
    assert dock.tabs.count() == 2 and dock.term.is_running() and not dock.new_btn.isEnabled()
    dock.stop_all()
    assert dock.tabs.count() == 0


def test_undo_refuses_commits_outside_the_project(tmp_path, monkeypatch):
    root = tmp_path / "ws"
    (root / "app").mkdir(parents=True)
    g = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com"]
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    (root / "other.txt").write_text("x")
    (root / "app" / "a.txt").write_text("x")
    subprocess.run(g + ["add", "-A"], cwd=root, check=True)
    subprocess.run(g + ["commit", "-qm", "both"], cwd=root, check=True)
    ok, why = D.last_commit_is_revertible(root / "app")
    assert not ok and "outside this project" in why
