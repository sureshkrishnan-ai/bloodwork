"""Closing or switching projects ends what the old project started; F9 in the new project runs it."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest
from qtpy.QtCore import QProcess
from qtpy.QtWidgets import QApplication

from bloodwork_ide.plugins.runner import RunnerPlugin


class _Pane:
    def __init__(self):
        self.running, self.stopped = True, 0

    def is_running(self):
        return self.running

    def stop(self):
        self.stopped += 1
        self.running = False


@pytest.fixture
def runner():
    QApplication.instance() or QApplication([])
    r = RunnerPlugin.__new__(RunnerPlugin)
    r.proc, r.after, r.what, r.project = None, None, "", None
    r.proc_root = r.term_root = None
    r.android_running = None
    r.pane = _Pane()
    term = SimpleNamespace(pane=r.pane)
    r.get_plugin = lambda name, error=False: term if name == "bw_terminal" else None
    r.get_widget = lambda: SimpleNamespace(base=None)
    yield r
    if r.proc is not None and r.proc.state() != QProcess.NotRunning:
        r.proc.kill()
        r.proc.waitForFinished(2000)


def _project(root: str):
    return SimpleNamespace(root=Path(root), workspace=lambda: Path(root))


def _sleep(r, root):
    proc = QProcess()
    proc.start("sleep", ["30"])
    assert proc.waitForStarted(3000)
    r.proc, r.proc_root = proc, Path(root)
    return proc


def test_switching_project_stops_old_app_but_not_a_plain_shell(runner):
    runner.set_project(_project("/p/old"))
    proc = _sleep(runner, "/p/old")
    runner.after = lambda code: pytest.fail("the old project's next step must not run")
    runner.set_project(_project("/p/new"))
    assert proc.state() == QProcess.NotRunning
    assert runner.pane.stopped == 0          # the terminal pane held a shell, not the old app
    assert runner.proc_root is None and runner.after is None


def test_closing_project_stops_its_app_in_the_terminal(runner):
    runner.set_project(_project("/p/old"))
    runner.term_root = Path("/p/old")
    runner.set_project(None)
    assert runner.pane.stopped == 1
    assert runner.term_root is None


def test_same_project_keeps_running(runner):
    runner.set_project(_project("/p/a"))
    proc = _sleep(runner, "/p/a")
    runner.set_project(_project("/p/a"))
    assert proc.state() != QProcess.NotRunning


def test_restart_reopens_the_project_open_now():
    from bloodwork_ide.restart import restart_argv
    gym, blocks = "/p/bloodwork-gym", "/p/blocks-gallery"
    assert restart_argv([gym, "--dark"], blocks) == [blocks, "--dark"]
    assert restart_argv([gym], None) == []                    # closed project: start with none
    assert restart_argv(["--light", gym, "--", "-x"], blocks) == [blocks, "--light", "--", "-x"]
