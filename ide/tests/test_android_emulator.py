"""The "Android emulator" target: starts the AVD when no emulator runs, waits for its boot, builds for its ABI and
uses only `adb -s emulator-NNNN` (a phone on USB is never touched). Fake adb + emulator, no SDK needed."""
from __future__ import annotations

import os
import stat
from pathlib import Path
from types import SimpleNamespace

import pytest
from qtpy.QtCore import QCoreApplication, QElapsedTimer
from qtpy.QtWidgets import QApplication

from bloodwork_ide import android as A
from bloodwork_ide.plugins.runner import RunnerPlugin

ADB = """#!/bin/sh
echo "$*" >> "{log}"
if [ "$1" = devices ]; then
  echo "List of devices attached"
  echo "PHONE123 device product:x model:Real_Phone"
  [ -f "{up}" ] && echo "emulator-5554 device product:sdk model:Android_SDK_built_for_x86_64"
  exit 0
fi
case "$*" in
  *sys.boot_completed*) [ -f "{up}" ] && echo 1 ;;
  *abilist*) echo x86_64 ;;
esac
"""

EMULATOR = """#!/bin/sh
if [ "$1" = -list-avds ]; then echo Bloodwork_Phone; exit 0; fi
echo "$*" > "{args}"
touch "{up}"
exec sleep 30
"""


def _script(path: Path, text: str) -> str:
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IEXEC)
    return str(path)


class _Widget:
    def __init__(self):
        self.lines: list[str] = []
        self.base = None
        self.status = SimpleNamespace(setText=lambda t: None)

    def append(self, text, kind="out"):
        self.lines.append(text)

    def clear(self):
        self.lines.clear()


@pytest.fixture
def runner(tmp_path, monkeypatch):
    app = QApplication.instance() or QApplication([])
    up, log, args = tmp_path / "up", tmp_path / "adb.log", tmp_path / "emu.args"
    monkeypatch.setenv("BLOODWORK_ADB", _script(tmp_path / "adb", ADB.format(log=log, up=up)))
    monkeypatch.setenv("BLOODWORK_EMULATOR", _script(tmp_path / "emulator", EMULATOR.format(args=args, up=up)))
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    r = RunnerPlugin.__new__(RunnerPlugin)
    r.proc, r.after, r.what = None, None, ""
    r.proc_root = r.term_root = None
    r.android_running = None
    r.emu_proc, r.emu_serial, r.emu_timer = None, None, None
    r.serial, r.ask_no_device, r.ask_each_time = None, False, False
    root = tmp_path / "proj"
    root.mkdir()
    r.project = SimpleNamespace(root=root, workspace=lambda: root)
    w = _Widget()
    r.get_widget = lambda: w
    r.switch_to_plugin = r.reveal = lambda: None
    r.get_plugin = lambda name, error=False: None
    built = {}

    def fake_build(then=None, clear=True, abi="arm64-v8a"):
        built["abi"] = abi
        built["then"] = then
        return True
    r.build_android = fake_build
    yield SimpleNamespace(r=r, w=w, built=built, log=log, args=args, app=app)
    if r.emu_proc is not None:
        r.emu_proc.kill()
        r.emu_proc.wait(5)


def _wait(cond, ms=8000):
    t = QElapsedTimer()
    t.start()
    while not cond() and t.elapsed() < ms:
        QCoreApplication.processEvents()
    return cond()


def test_starts_the_emulator_then_builds_x86_64(runner):
    r = runner.r
    assert r.run_android_emulator()
    assert _wait(lambda: "abi" in runner.built), "\n".join(runner.w.lines)
    assert runner.built["abi"] == "x86_64"
    assert r.emu_serial == "emulator-5554"
    assert "-avd Bloodwork_Phone -port 5554" in runner.args.read_text()
    # every adb call that names a device names the emulator, never the phone on USB
    calls = runner.log.read_text().splitlines()
    assert not any("PHONE123" in c for c in calls)
    assert any(c.startswith("-s emulator-5554") for c in calls)


def test_phone_target_leaves_the_emulator_out(runner, tmp_path):
    (tmp_path / "up").touch()             # an emulator is up
    dev = runner.r.pick_device()
    assert dev is not None and dev.serial == "PHONE123"


def test_device_abi_and_port():
    devs = [A.Device("emulator-5554", "device"), A.Device("X", "device")]
    assert A.free_emulator_port(devs) == 5556
    assert A.is_emulator("emulator-5554") and not A.is_emulator("PHONE123")
