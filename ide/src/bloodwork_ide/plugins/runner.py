"""Output pane + Run / Build / Check / Stop / Package for Blood projects (Spyder dockable plugin).

``blood check`` / ``blood build`` / ``blood test`` run in the project folder as a child process; the output
streams into the pane. Compiler errors and warnings become clickable lines (jump to ``file:line:col``) and are
listed in the Problems strip. Forms apps run here (stdout in the pane); terminal (TUI) apps need a real
terminal, so they are built here and then run in the Terminal pane. Before Android builds the disk is checked
(< 15 GB free: warning).
"""

from __future__ import annotations

import html
import os
from pathlib import Path

from qtpy.QtCore import QProcess, QProcessEnvironment, Qt, QTimer, QUrl, Signal
from qtpy.QtGui import QFont, QTextCursor
from qtpy.QtWidgets import (QLabel, QListWidget, QListWidgetItem, QMessageBox, QSplitter, QTextBrowser,
                            QVBoxLayout)
from spyder.api.plugin_registration.decorators import on_plugin_available
from spyder.api.plugins import Plugins, SpyderDockablePlugin
from spyder.api.widgets.main_widget import PluginMainWidget

from ..build_output import ARROW, HEAD, LOCATION, LOW_DISK_GB, free_gb, parse_diagnostics
from .. import android as A
from .. import targets as T
from ..project import BloodProject
from ..theme import mono_font
from . import icon


class RunnerActions:
    Run = "bw_run"
    Build = "bw_build"
    Check = "bw_check"
    Stop = "bw_stop"
    Clear = "bw_clear_output"


class OutputWidget(PluginMainWidget):
    sig_open_location = Signal(str, int, int)

    def __init__(self, name, plugin, parent=None):
        super().__init__(name, plugin, parent)
        self.view = QTextBrowser()
        self.view.setObjectName("bw_output")
        self.view.setOpenLinks(False)
        self.view.anchorClicked.connect(self._anchor)
        f = QFont(mono_font())
        f.setStyleHint(QFont.Monospace)
        f.setPointSizeF(9.5)
        self.view.setFont(f)
        self.problems = QListWidget()
        self.problems.setObjectName("bw_problems")
        self.problems.itemActivated.connect(self._problem)
        self.problems.itemClicked.connect(self._problem)
        self.status = QLabel("")
        self.status.setProperty("bw_role", "muted")
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.view)
        split.addWidget(self.problems)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        lay = QVBoxLayout()
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(split, 1)
        lay.addWidget(self.status)
        self.setLayout(lay)
        self._text = ""
        self.base = Path(".")
        # A program can print far faster than rich text renders (a library warning per message once
        # froze the IDE): output is batched, the view keeps the newest MAX_LINES lines, and a burst
        # bigger than BURST_LINES shows its head and tail only. output_text() keeps the newest
        # MAX_TEXT characters for the Problems list.
        self.view.document().setMaximumBlockCount(self.MAX_LINES)
        self._pending: list[tuple[str, str]] = []
        self._flush_timer = QTimer(self)
        self._flush_timer.setSingleShot(True)
        self._flush_timer.setInterval(80)
        self._flush_timer.timeout.connect(self.flush)

    MAX_LINES = 5000
    BURST_LINES = 600
    MAX_TEXT = 4_000_000

    def get_title(self):
        return "Output"

    def get_focus_widget(self):
        return self.view

    def setup(self):
        tb = self.get_main_toolbar()
        for name, text, ic, slot in (
                (RunnerActions.Run, "Run (F9)", "mdi6.play", lambda: self.get_plugin().run()),
                (RunnerActions.Build, "Build (Ctrl+F9)", "mdi6.hammer", lambda: self.get_plugin().build("build")),
                (RunnerActions.Check, "Check", "mdi6.check-all", lambda: self.get_plugin().build("check")),
                (RunnerActions.Stop, "Stop (Ctrl+F2)", "mdi6.stop", lambda: self.get_plugin().stop()),
                (RunnerActions.Clear, "Clear", "mdi6.notification-clear-all", self.clear)):
            act = self.create_action(name, text=text, icon=icon(ic), triggered=slot)
            self.add_item_to_toolbar(act, toolbar=tb)

    def update_actions(self):
        pass

    # ------------------------------------------------------------------ text
    def clear(self) -> None:
        self._pending.clear()
        self.view.clear()
        self.problems.clear()
        self._text = ""

    def append(self, text: str, kind: str = "out") -> None:
        self._chunks.append(text)
        self._size += len(text)
        if self._size > self.MAX_TEXT:
            self._text = self.output_text()[-self.MAX_TEXT // 2:]
        if self._pending and self._pending[-1][1] == kind:
            self._pending[-1][0].append(text)
        else:
            self._pending.append(([text], kind))
        if not self._flush_timer.isActive():
            self._flush_timer.start()

    def flush(self) -> None:
        """Renders the batched output (the timer calls it; tests may call it directly)."""
        pending = [("".join(parts), kind) for parts, kind in self._pending]
        self._pending = []
        lines = sum(t.count("\n") for t, _k in pending)
        if lines > self.BURST_LINES:            # keep the head and the tail of a flood
            keep = self.BURST_LINES // 2
            flat = [(ln, k) for t, k in pending for ln in t.splitlines(True)]
            skipped = len(flat) - 2 * keep
            pending = flat[:keep] + [(f"… {skipped} lines not shown (too fast to display) …\n", "info")] + flat[-keep:]
        for text, kind in pending:
            self._render(text, kind)

    def _render(self, text: str, kind: str) -> None:
        out = []
        colour = {"err": "#e5c07b", "info": "#61afef", "ok": "#98c379", "bad": "#e06c75"}.get(kind)
        for line in text.splitlines(True):
            esc = html.escape(line.rstrip("\n"))
            m = ARROW.match(line) or None
            loc = LOCATION.search(line)
            if loc:
                f, ln, col = loc.group(1), loc.group(2), loc.group(3)
                path = f if os.path.isabs(f) else str(self.base / f)
                link = f"<a href='loc:{html.escape(path)}:{ln}:{col}' style='color:#61afef'>" \
                       f"{html.escape(loc.group(0))}</a>"
                esc = html.escape(line[:loc.start()].rstrip("\n")) + link + html.escape(line[loc.end():].rstrip("\n"))
            h = HEAD.match(line.strip())
            style = colour
            if h:
                style = "#e06c75" if h.group(1) == "error" else "#e5c07b"
            if style:
                esc = f"<span style='color:{style}'>{esc}</span>"
            out.append(esc + ("<br>" if line.endswith("\n") else ""))
            _ = m
        cur = self.view.textCursor()
        cur.movePosition(QTextCursor.End)
        cur.insertHtml("".join(out))
        self.view.setTextCursor(cur)
        self.view.ensureCursorVisible()

    @property
    def _text(self) -> str:
        if len(self._chunks) > 1:
            self._chunks = ["".join(self._chunks)]
        return self._chunks[0] if self._chunks else ""

    @_text.setter
    def _text(self, value: str) -> None:
        self._chunks = [value] if value else []
        self._size = len(value)

    def output_text(self) -> str:
        return self._text

    def show_problems(self) -> list[dict]:
        diags = parse_diagnostics(self._text, self.base)
        self.problems.clear()
        for d in diags:
            where = f"{Path(d['file']).name}:{d['line']}:{d['col']}" if d["file"] else ""
            it = QListWidgetItem(f"{'✖' if d['level'] == 'error' else '⚠'} {where}  {d['message']}")
            it.setData(Qt.UserRole, d)
            it.setToolTip(f"{d['level']}{'[' + d['code'] + ']' if d['code'] else ''}: {d['message']}\n{d['file'] or ''}")
            self.problems.addItem(it)
        return diags

    def _anchor(self, url: QUrl) -> None:
        s = url.toString()
        if s.startswith("loc:"):
            path, line, col = s[4:].rsplit(":", 2)
            self.sig_open_location.emit(path, int(line), int(col))

    def _problem(self, item: QListWidgetItem) -> None:
        d = item.data(Qt.UserRole)
        if d and d.get("file"):
            self.sig_open_location.emit(d["file"], d["line"], d["col"])


class RunnerPlugin(SpyderDockablePlugin):
    NAME = "bw_runner"
    REQUIRES = []
    OPTIONAL = [Plugins.Editor, "bw_designer", "bw_terminal", "bw_shell"]
    WIDGET_CLASS = OutputWidget
    CONF_SECTION = NAME
    CONF_FILE = False

    sig_finished = Signal(str, int)     # what ("build", "check", "run", "package"), exit code

    @staticmethod
    def get_name():
        return "Output"

    @staticmethod
    def get_description():
        return "Build, run and package Blood projects."

    @classmethod
    def get_icon(cls):
        return icon("mdi6.console-line")

    def on_initialize(self):
        self.proc: QProcess | None = None
        self.what = ""
        self.after = None
        self.project: BloodProject | None = None
        self.ask_low_disk = True
        self.ask_no_device = True      # message box when no phone is ready (tests turn it off)
        self.ask_each_time = False     # several phones: ask again on every run
        self.serial: str | None = None
        self.android = None            # the last Android wrapper (android.Wrapper)
        self.android_running = None    # (serial, wrapper) while the app runs on a phone
        self.emu_proc = None           # the emulator this IDE started (subprocess.Popen; it keeps running)
        self.emu_serial: str | None = None
        self.emu_timer: QTimer | None = None   # polls the emulator's boot
        self.proc_root: Path | None = None   # the project whose build/app self.proc is
        self.term_root: Path | None = None   # the project whose app runs in the terminal pane
        self.get_widget().sig_open_location.connect(self.open_location)

    # ------------------------------------------------------------------ project
    def set_project(self, project: BloodProject | None) -> None:
        old = self.project
        if old is not None and (project is None or project.root != old.root):
            self.stop_project()
        self.project = project
        if project is not None:
            self.get_widget().base = project.workspace()

    def _require(self) -> BloodProject | None:
        if self.project is None:
            shell = self.get_plugin("bw_shell", error=False)
            if shell is not None:
                self.project = shell.project
        if self.project is None:
            QMessageBox.information(self.get_widget(), "Bloodwork", "Open a project first.")
        return self.project

    def _save_all(self) -> None:
        designer = self.get_plugin("bw_designer", error=False)
        if designer is not None:
            designer.save_all()
        editor = self.get_plugin(Plugins.Editor, error=False)
        if editor is not None:
            try:
                editor.save_all()
            except Exception:  # noqa: BLE001
                pass

    def _disk_ok(self, ws: Path) -> bool:
        gb = free_gb(ws / "target")
        if gb is not None and gb < LOW_DISK_GB:
            msg = f"Only {gb:.0f} GB free on this disk. A build can fail halfway when the disk fills."
            self.get_widget().append(msg + "\n", "bad")
            if self.ask_low_disk:
                r = QMessageBox.warning(self.get_widget(), "Low disk space", msg + "\n\nBuild anyway?",
                                        QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
                return r == QMessageBox.Yes
        return True

    # ------------------------------------------------------------------ commands
    def active_target(self, p: BloodProject | None = None) -> str:
        """The toolbar's target ([targets] active in .bloodwork/settings.toml): "desktop" or "android"."""
        p = p or self.project
        if p is None:
            return "desktop"
        try:
            return T.load(p.root).active
        except Exception:  # noqa: BLE001
            return "desktop"


    def run_blood(self, p, sub: str, after=None) -> bool:
        """A Blood project: ``blood check`` / ``blood build -o <name>`` / ``blood test``; Run builds, then starts
        the app (native code; the compiler itself may run under QEMU on CPUs without AVX2, see bloodcli)."""
        from .. import bloodcli
        self._save_all()
        env = bloodcli.blood_env()
        env.update(p.run_env)
        exe = p.root / ".bloodwork" / "bin" / p.package     # the program, out of the Project Manager
        exe.parent.mkdir(parents=True, exist_ok=True)
        blood = bloodcli.blood_path()
        if sub == "run":
            from .. import bloodgen_tui
            tui = bloodgen_tui.is_tui_project(p.root)

            def started(code: int) -> None:
                if code == 0 and tui:
                    self._run_in_terminal(p)      # a terminal app needs a real terminal: the Terminal pane
                elif code == 0:
                    self._start("run", str(exe), list(p.run_args), p.root, env, None, clear=False)
            self._start("build", blood, ["build", "-o", str(exe)], p.root, env, started)
        elif sub == "test":
            self._start("test", blood, ["test"], p.root, env, after)
        elif sub == "check":
            self._start("check", blood, ["check"], p.root, env, after)
        else:
            self._start("build", blood, ["build", "-o", str(exe)], p.root, env, after)
        return True

    def build(self, sub: str = "build", after=None) -> bool:
        p = self._require()
        if p is None or self.is_running():
            return False
        return self.run_blood(p, "check" if sub == "check" else "build", after)

    def build_with(self, args: list[str], what: str, after=None) -> bool:
        """``blood <args>`` (the debugger's build: ``build --dev --symbols``, DWARF line tables for the
        .blood files)."""
        p = self._require()
        if p is None or self.is_running():
            return False
        self._save_all()
        from .. import bloodcli
        env = bloodcli.blood_env()
        env.update(p.run_env)
        self._start(what, bloodcli.blood_path(), args, p.root, env, after)
        return True

    def run(self) -> bool:
        p = self._require()
        if p is None:
            return False
        if self.is_running():
            if self.proc_root == p.root:
                self.stop()
                return False
            self.stop_project()   # another project's build or app: end it and run this one
        return self.run_blood(p, "run")

    def run_tests(self) -> bool:
        """Run > Run Tests: ``blood test``."""
        p = self._require()
        if p is None or self.is_running():
            return False
        return self.run_blood(p, "test")

    def _python_module(self, what: str, args: list[str]) -> bool:
        import sys
        p = self._require()
        if p is None or self.is_running():
            return False
        self._save_all()
        env = dict(os.environ)
        env["PYTHONUNBUFFERED"] = "1"
        self._start(what, sys.executable, args, p.workspace(), env, None)
        return True

    def executable(self, p: BloodProject) -> Path:
        return p.root / ".bloodwork" / "bin" / p.package

    def _run_in_terminal(self, p: BloodProject) -> None:
        term = self.get_plugin("bw_terminal", error=False)
        exe = self.executable(p)
        env = dict(os.environ)
        env["BLOODWORK_PROJECT_DIR"] = str(p.root)
        env.update(p.run_env)
        if term is None:
            self.get_widget().append(f"no terminal pane: run {exe} yourself\n", "bad")
            return
        term.switch_to_plugin()
        self.term_root = p.root
        term.pane.run([str(exe)] + p.run_args, cwd=str(p.run_dir or p.root), env=env, what=p.package)

    def package(self, target: str) -> bool:
        """Project > Package: scripts/package.sh <project> deb|appimage|snap (output in <project>/dist)."""
        p = self._require()
        if p is None or self.is_running():
            return False
        ws = p.workspace()
        if not self._disk_ok(ws):
            return False
        self._save_all()
        from .. import app_settings
        build = app_settings.bump_build(p.root)
        if build is not None:
            self.get_widget().append(f"build number {build}\n", "info")
        script = ws / "scripts" / "package.sh"
        self._start("package", "bash", [str(script), str(p.root), target], ws, dict(os.environ), None)
        return True

    def _start(self, what, program, args, cwd: Path, env: dict, after, clear: bool = True) -> None:
        w = self.get_widget()
        if clear:
            w.clear()
        w.base = cwd
        self.reveal()
        w.append(f"$ {program} {' '.join(args)}   (in {cwd})\n", "info")
        self.what = what
        self.after = after
        proc = QProcess(self.get_widget())
        penv = QProcessEnvironment()
        for k, v in env.items():
            penv.insert(k, v)
        proc.setProcessEnvironment(penv)
        proc.setWorkingDirectory(str(cwd))
        proc.setProcessChannelMode(QProcess.SeparateChannels)
        proc.readyReadStandardOutput.connect(lambda: w.append(bytes(proc.readAllStandardOutput()).decode(errors="replace")))
        proc.readyReadStandardError.connect(lambda: w.append(bytes(proc.readAllStandardError()).decode(errors="replace"), "err"))
        proc.finished.connect(self._finished)
        proc.errorOccurred.connect(lambda e: w.append(f"cannot start {program}: {e}\n", "bad"))
        self.proc = proc
        self.proc_root = self.project.root if self.project is not None else None
        w.status.setText(f"{what}…")
        proc.start(program, args)

    def _finished(self, code: int, status) -> None:
        w = self.get_widget()
        diags = w.show_problems()
        errors = sum(1 for d in diags if d["level"] == "error")
        warns = sum(1 for d in diags if d["level"] == "warning")
        ok = code == 0
        if self.what in self.QUIET_STEPS:
            if not ok and self.what != "logcat":
                w.append(f"[{self.what} failed (exit {code})]\n", "bad")
        else:
            w.append(f"\n[{self.what} {'finished' if ok else 'failed'} (exit {code}); {errors} error(s), "
                     f"{warns} warning(s)]\n", "ok" if ok else "bad")
        w.status.setText(f"{self.what}: {'ok' if ok else 'failed'} · {errors} errors · {warns} warnings")
        what, after = self.what, self.after
        self.proc = None
        self.after = None
        self.sig_finished.emit(what, code)
        if errors and diags and diags[0].get("file"):
            first = next(d for d in diags if d["level"] == "error")
            if first.get("file"):
                self.open_location(first["file"], first["line"], first["col"])
        if after is not None:
            after(code)

    # ------------------------------------------------------------------ Android
    #: Steps of the Android pipeline that print their own outcome (no "[x finished; 0 errors]" line).
    QUIET_STEPS = ("adb install", "adb force-stop", "adb start", "logcat")

    def build_android(self, then=None, clear: bool = True, abi: str = "arm64-v8a") -> bool:
        """Build > Android: Bloodcell's APK build (tools/android/build-apk.sh: the form or the cell.Ui app as
        real Android views, debug-signed); ``then(wrapper)`` after a good build."""
        p = self._require()
        if p is None or self.is_running():
            return False
        self._save_all()
        from .. import blood_android as BA
        if BA.is_blood(p.root):
            # a Blood project: Bloodcell's APK build (the form or the cell.Ui app, real Android views)
            try:
                wr, script = BA.prepare(p.root, abi)
            except Exception as exc:  # noqa: BLE001
                self.get_widget().append(f"Android: {exc}\n", "bad")
                return False
            self.android = wr
            from .. import bloodcli
            self._start("android build", "sh", ["-c", script], wr.dir,
                        dict(bloodcli.blood_env(), BLOOD=bloodcli.blood_path()), clear=clear,
                        after=lambda code: code == 0 and self._apk_done(wr, then))
            self.get_widget().append(f"target: Android ({wr.options.package_id}, {abi}): Bloodcell views\n", "info")
            return True
        self.get_widget().append("Android: this project is not a Blood package (no package.blood)\n", "bad")
        return False

    def _apk_done(self, wr, then) -> None:
        try:
            mb = wr.apk.stat().st_size / 1e6
            self.get_widget().append(f"APK: {wr.apk} ({mb:.1f} MB, debug-signed)\n", "ok")
        except OSError:
            pass
        if then is not None:
            then(wr)

    def choose_device(self, devs: list) -> object | None:
        """Several phones: ask which (the choice is kept for this session). Tests replace this."""
        from qtpy.QtWidgets import QInputDialog
        labels = [d.label() for d in devs]
        cur = next((i for i, d in enumerate(devs) if d.serial == self.serial), 0)
        item, ok = QInputDialog.getItem(self.get_widget(), "Run on Android", "Phone:", labels, cur, False)
        return devs[labels.index(item)] if ok else None

    def pick_device(self):
        w = self.get_widget()
        try:
            devs = A.devices()
        except Exception as exc:  # noqa: BLE001
            w.append(f"{exc}\n", "bad")
            return None
        devs = [d for d in devs if not A.is_emulator(d.serial)]   # the emulator has its own target (x86_64 APK)
        ready = [d for d in devs if d.ready]
        if not ready:
            msg = A.no_device_message(devs)
            w.append(msg + "\n", "bad")
            w.status.setText("no phone ready")
            if self.ask_no_device:
                QMessageBox.information(w, "Run on Android", msg)
            return None
        if len(ready) == 1:
            dev = ready[0]
        else:
            known = [d for d in ready if d.serial == self.serial]
            dev = known[0] if known and not self.ask_each_time else self.choose_device(ready)
        if dev is not None:
            self.serial = dev.serial
        return dev

    def run_android(self) -> bool:
        """Run (F9) with the Android target: build the APK, install it on the phone, start it and
        stream its log (``adb logcat``, the app's tag only) into this pane. Stop ends the app."""
        return self.build_android(then=self._install_and_start)

    def install_android(self, wr=None) -> bool:
        wr = wr or getattr(self, "android", None)
        if wr is None:
            return False
        self._install_and_start(wr)
        return True

    def _install_and_start(self, wr, dev=None) -> None:
        dev = dev or self.pick_device()
        if dev is None:
            return
        adb = A.adb_path()
        w = self.get_widget()
        w.append(f"phone: {dev.label()}\n", "info")
        steps = [("adb install", A.install_args(dev.serial, wr)), ("adb force-stop", A.stop_args(dev.serial, wr)),
                 ("adb start", A.start_args(dev.serial, wr))]

        def step(i: int, code: int = 0) -> None:
            if code != 0:
                return
            if i == len(steps):
                self.android_running = (dev.serial, wr)
                w.append(f"--- {wr.options.app_name} is running on the phone; its log ({wr.options.log_tag}) "
                         "follows. Stop (Ctrl+F2) ends the app. ---\n", "ok")
                self._start("logcat", adb, A.logcat_args(dev.serial, wr), wr.dir, dict(os.environ), None,
                            clear=False)
                return
            what, args = steps[i]
            self._start(what, adb, args, wr.dir, dict(os.environ), clear=False,
                        after=lambda c, i=i: step(i + 1, c))
        step(0)

    # ------------------------------------------------------------------ Android emulator
    #: Longest wait for an emulator to boot (a cold boot on a slow PC takes 2-3 minutes).
    EMU_BOOT_TIMEOUT = 360

    def run_android_emulator(self) -> bool:
        """Run (F9) with the "Android emulator" target: start the emulator (the AVD from install.sh
        --with-android, with its window) unless one is running, wait until it has booted, build the APK for its
        ABI (x86_64), install it there with ``adb -s emulator-NNNN``, start it and stream its log here. Only
        emulators are used: a phone on USB is never touched. Stop ends the app; the emulator stays up for the
        next run (close its window to end it)."""
        import subprocess
        import time
        p = self._require()
        if p is None or self.is_running() or self.emu_timer is not None:
            return False
        w = self.get_widget()
        w.clear()
        w.base = p.root
        self.reveal()
        try:
            devs = A.devices()
        except Exception as exc:  # noqa: BLE001
            w.append(f"{exc}\n", "bad")
            return False
        emus = [d.serial for d in devs if A.is_emulator(d.serial) and d.ready]
        if emus:
            serial = self.emu_serial if self.emu_serial in emus else emus[0]
            w.append(f"emulator: {serial} (already running)\n", "info")
        else:
            emu = A.emulator_path()
            if emu is None:
                w.append("No Android emulator: install it with ./install.sh --with-android (the SDK's emulator "
                         "and an x86_64 system image).\n", "bad")
                return False
            avds = A.list_avds()
            avd = A.avd_name()
            if avd not in avds:
                if not avds:
                    w.append(f"No emulator (AVD) \"{avd}\": create it with ./install.sh --with-android.\n", "bad")
                    return False
                avd = avds[0]
            port = A.free_emulator_port(devs)
            serial = f"emulator-{port}"
            from ..paths import state_dir
            log_path = state_dir(p.root) / "android" / "emulator.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            env = dict(os.environ, ANDROID_HOME=str(A.android_home()), ANDROID_SDK_ROOT=str(A.android_home()))
            # the emulator's Qt has no Wayland plugin (only xcb/vnc/offscreen): on a Wayland desktop it opens
            # through XWayland, else it exits at once with "no Qt platform plugin could be initialized"
            env["QT_QPA_PLATFORM"] = "xcb"
            with open(log_path, "wb") as log:
                self.emu_proc = subprocess.Popen([emu, *A.emulator_args(avd, port)], stdout=log,
                                                 stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                                 env=env, start_new_session=True)
            w.append(f"$ {emu} {' '.join(A.emulator_args(avd, port))}\n", "info")
            w.append(f"starting the emulator {avd} ({serial}); a cold boot takes a minute or two…\n", "info")
        self.emu_serial = serial
        w.status.setText("waiting for the emulator…")
        t0 = time.monotonic()
        timer = QTimer()
        timer.setInterval(2000)
        self.emu_timer = timer

        def poll() -> None:
            proc = self.emu_proc
            if proc is not None and proc.poll() is not None and not emus:
                self._emu_stop_wait()
                w.append(f"the emulator exited (code {proc.returncode}); see "
                         f"{state_dir_log(p)}\n", "bad")
                return
            if A.boot_completed(serial):
                self._emu_stop_wait()
                abi = A.device_abi(serial)
                w.append(f"emulator {serial} ready after {time.monotonic() - t0:.0f} s ({abi})\n", "ok")
                dev = A.Device(serial, "device", "Android emulator")
                self.build_android(then=lambda wr: self._install_and_start(wr, dev), clear=False, abi=abi)
                return
            if time.monotonic() - t0 > self.EMU_BOOT_TIMEOUT:
                self._emu_stop_wait()
                w.append(f"the emulator did not finish booting in {self.EMU_BOOT_TIMEOUT} s\n", "bad")

        def state_dir_log(proj) -> str:
            from ..paths import state_dir
            return str(state_dir(proj.root) / "android" / "emulator.log")
        timer.timeout.connect(poll)
        timer.start()
        poll()
        return True

    def _emu_stop_wait(self) -> None:
        if self.emu_timer is not None:
            self.emu_timer.stop()
            self.emu_timer.deleteLater()
            self.emu_timer = None
        self.get_widget().status.setText("")

    def package_android(self) -> bool:
        """Project > Package: Android APK: the debug-signed APK copied to ``<project>/dist``."""
        def copy(wr):
            import shutil
            dist = wr.project_root / "dist"
            dist.mkdir(exist_ok=True)
            out = dist / getattr(wr, "apk_name", wr.apk.name)
            shutil.copy2(wr.apk, out)
            self.get_widget().append(f"packaged: {out}\n", "ok")
        return self.build_android(then=copy)

    def reveal(self) -> None:
        """A build or run starts. The Output panel is a drawer, hidden by default: it comes to the front only
        when it is already open (or Tools > Options turned "output_on_run" on); otherwise results show in the
        status bar's centre pill and the Running card, and a failed build opens Problems (ide_layout)."""
        try:
            from spyder.config.manager import CONF
            always = bool(CONF.get("bloodwork", "output_on_run", False))
        except Exception:  # noqa: BLE001 - tests without a config
            always = True
        dock = getattr(self, "dockwidget", None)
        if always or dock is None or dock.isVisible():
            self.switch_to_plugin()

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.state() != QProcess.NotRunning

    def stop_project(self) -> None:
        """Closing or switching projects: end everything the old project started (its build or app,
        its app in the terminal pane, a phone run). A plain shell in the terminal pane is left alone."""
        self.after = None   # no next step (run after build) for a project that is gone
        if self.term_root is None:
            self._stop(terminal=False)
        else:
            self._stop(terminal=True)
        self.proc_root = self.term_root = None

    def stop(self) -> None:
        self._stop(terminal=True)

    def _stop(self, terminal: bool) -> None:
        if self.__dict__.get("emu_timer") is not None:
            self._emu_stop_wait()
            self.get_widget().append("stopped waiting for the emulator (it keeps booting; Run again uses it)\n", "info")
        running = getattr(self, "android_running", None)
        if running is not None:
            serial, wr = running
            self.android_running = None
            adb = A.adb_path()
            if adb:
                import subprocess
                try:
                    subprocess.run([adb, *A.stop_args(serial, wr)], capture_output=True, timeout=15)
                    self.get_widget().append(f"stopped {wr.options.package_id} on the phone\n", "info")
                except Exception as exc:  # noqa: BLE001
                    self.get_widget().append(f"could not stop the app: {exc}\n", "bad")
        if self.is_running():
            self.proc.terminate()
            if not self.proc.waitForFinished(3000):
                self.proc.kill()
        term = self.get_plugin("bw_terminal", error=False)
        if terminal and term is not None and term.pane.is_running():
            term.pane.stop()

    def open_location(self, path: str, line: int, col: int) -> None:
        editor = self.get_plugin(Plugins.Editor, error=False)
        if editor is None:
            return
        editor.load(path, goto=line)
        try:
            ed = editor.get_current_editor()
            block = ed.document().findBlockByNumber(max(0, line - 1))
            cur = ed.textCursor()
            cur.setPosition(block.position() + max(0, min(col - 1, block.length() - 1)))
            ed.setTextCursor(cur)
            ed.setFocus()
        except Exception:  # noqa: BLE001
            pass
        editor.switch_to_plugin()

    def on_close(self, cancelable=False):
        if self.is_running():
            self.proc.kill()
        return True

    @on_plugin_available(plugin=Plugins.Editor)
    def on_editor_available(self):
        pass
