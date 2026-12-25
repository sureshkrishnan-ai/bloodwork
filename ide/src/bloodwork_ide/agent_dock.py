"""The Agent dock: an agent CLI (Claude Code, Codex,
Gemini CLI, OpenCode, Aider, a local model through Aider, or a shell) on a real terminal in the
project folder, a task box, and a progress panel (the plan, the journal, changed files, commits).

Bloodwork never installs or configures the agents: it offers the ones on PATH. By default an agent uses
its own login; the API key option passes the key from Settings › AI in the environment instead (never
written to the project). The agent finds the `bloodwork` tools through ``.bloodwork/bin/bloodwork`` on its PATH
and the MCP server through the project's ``.mcp.json`` (agent_files.py).
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from qtpy.QtCore import QFileSystemWatcher, Qt, QTimer, Signal
from qtpy.QtWidgets import (QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
                            QMessageBox, QPlainTextEdit, QSizePolicy, QSplitter, QTabWidget, QToolButton, QVBoxLayout,
                            QWidget)

from . import agent_files as AF
from .terminal_pane import TerminalView


@dataclass(frozen=True)
class Agent:
    key: str
    title: str
    exe: str
    args: tuple[str, ...] = ()
    local: bool = False          # talks to the local llama.cpp server (free)

    def available(self) -> bool:
        return shutil.which(self.exe) is not None


def local_base_url() -> str:
    from . import ai_assist
    s = ai_assist.load_settings()
    return f"http://{s.get('host', '127.0.0.1')}:{int(s.get('port', 8099))}/v1"


def local_model_args() -> tuple[str, ...]:
    """aider's model on this machine: Ollama's (Settings > AI: OpenAI-compatible, a 127.0.0.1 / localhost base URL,
    and its model name), else the IDE's llama.cpp server."""
    from . import ai_assist
    s = ai_assist.load_settings()
    url, model = str(s.get("oa_base_url") or ""), str(s.get("oa_model") or "")
    if s.get("provider") == "openai" and model and ("127.0.0.1" in url or "localhost" in url):
        return ("--openai-api-base", url, "--openai-api-key", s.get("oa_api_key") or "ollama", "--model",
                f"openai/{model}")
    return ("--openai-api-base", local_base_url(), "--openai-api-key", "local", "--model", "openai/local")


def agents() -> list[Agent]:
    sh = os.environ.get("SHELL") or "/bin/bash"
    # Claude Code: the project's bloodwork server given on the command line, so it is on and its tools allowed from the
    # first session (from .mcp.json alone it waits for an approval, and settings.json's allow list waits for trust)
    from .agent_mcp import allowed_tools
    return [Agent("claude", "Claude Code", "claude", ("--mcp-config=.mcp.json", "--allowedTools=" + ",".join(allowed_tools()))),
            Agent("codex", "Codex CLI", "codex"),
            Agent("gemini", "Gemini CLI", "gemini"),
            Agent("opencode", "OpenCode", "opencode"),
            # aider has no MCP and reads no AGENTS.md by itself: the guide and the coding rules go in read-only.
            Agent("aider", "Aider", "aider", ("--read", "AGENTS.md")),
            Agent("aider-local", "Aider · local model (free)", "aider",
                  (*local_model_args(), "--no-auto-commits", "--read", "AGENTS.md"), local=True),
            Agent("shell", "Shell", sh, ("-i",))]


def tools_bin(root: Path) -> Path:
    """``.bloodwork/bin`` with a ``bloodwork`` link to the IDE's entry point, first on the agent's PATH."""
    b = Path(root) / ".bloodwork" / "bin"
    b.mkdir(parents=True, exist_ok=True)
    link = b / "bloodwork"
    target = Path(AF.bloodwork_command())
    if target.is_file() and (not link.exists() or link.resolve() != target.resolve()):
        link.unlink(missing_ok=True)
        link.symlink_to(target)
    return b


def agent_env(agent: Agent, root: Path, use_bw_key: bool, settings: dict | None = None) -> dict:
    """The agent's environment: PATH with the bloodwork tools, the project, and (only when asked) the
    API key from Settings › AI for that agent's provider."""
    from . import ai_assist
    s = settings if settings is not None else ai_assist.load_settings()
    env = dict(os.environ)
    for k in ("QT_API", "QT_QPA_PLATFORM", "SPYDER_CONFDIR", "PYTHONPATH"):
        env.pop(k, None)
    env["PATH"] = f"{tools_bin(root)}{os.pathsep}{env.get('PATH', '')}"
    env["BLOODWORK_PROJECT"] = str(root)
    env["BLOODWORK_AGENT"] = env["BLOODWORK_AGENT"] = agent.key
    env.setdefault("TERM", "xterm-256color")
    env.setdefault("COLORTERM", "truecolor")
    if use_bw_key and not agent.local:
        if agent.key == "claude" and (s.get("api_key") or os.environ.get("ANTHROPIC_API_KEY")):
            env["ANTHROPIC_API_KEY"] = s.get("api_key") or os.environ["ANTHROPIC_API_KEY"]
            ws = s.get("workspace_id") or os.environ.get("ANTHROPIC_WORKSPACE_ID")
            if ws:
                env["ANTHROPIC_CUSTOM_HEADERS"] = f"anthropic-workspace-id: {ws}"
        elif s.get("oa_api_key") or s.get("oa_base_url"):
            # Ollama and other local OpenAI-compatible servers need no key: tools still want one set.
            env["OPENAI_API_KEY"] = s.get("oa_api_key") or "ollama"
            if s.get("oa_base_url"):
                env["OPENAI_BASE_URL"] = env["OPENAI_API_BASE"] = s["oa_base_url"]
            if agent.key == "gemini":
                env["GEMINI_API_KEY"] = s["oa_api_key"]
    return env



# =========================================================================== progress
def git(root: Path, *args: str, timeout: float = 10) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        return 1, str(e)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def changed_files(root: Path) -> list[str]:
    code, out = git(root, "status", "--short", "--", ".")
    return [ln for ln in out.splitlines() if ln.strip()] if code == 0 else []


def plan_items(root: Path) -> list[tuple[str, str]]:
    """(form file, task line) for every task in the project's ``*.plan.md`` files."""
    out = []
    for p in sorted(Path(root).glob("**/*.plan.md")):
        for ln in p.read_text(encoding="utf-8").splitlines():
            if re.match(r"^\s*[-*]?\s*[☐◐☑✗]", ln):
                out.append((p.name, ln.strip().lstrip("-* ")))
    return out


def last_commit_is_revertible(root: Path) -> tuple[bool, str]:
    """True when HEAD touches only files inside this project (an agent task), with its subject."""
    code, top = git(root, "rev-parse", "--show-toplevel")
    if code != 0:
        return False, "not a git repository"
    code, files = git(root, "show", "--name-only", "--format=%h %s", "HEAD")
    if code != 0:
        return False, files.strip()
    lines = [ln for ln in files.splitlines() if ln.strip()]
    subject, paths = lines[0], lines[1:]
    rel = Path(root).resolve().relative_to(Path(top.strip()).resolve()).as_posix()
    outside = [p for p in paths if rel not in (".", "") and not p.startswith(rel + "/")]
    if outside:
        return False, f"{subject} also changes files outside this project ({outside[0]}…)"
    return True, subject


class ProgressPanel(QWidget):
    """Plan tasks and the newest journal entry; Undo task. (Uncommitted files and commits are the Git pane's.)"""

    sig_undone = Signal(str)
    sig_refreshed = Signal(str)          # "Plan 2/5", for the dock's button

    def __init__(self, parent=None):
        super().__init__(parent)
        self.root: Path | None = None
        self.summary = "Plan"
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)
        self.plan = QListWidget()
        self.journal = QPlainTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setMaximumBlockCount(200)
        for w, title in ((self.plan, "Plan"), (self.journal, "Journal")):
            self.tabs.addTab(w, title)
        self.undo_btn = QToolButton()
        self.undo_btn.setText("Undo last task")
        self.undo_btn.setToolTip("git revert the newest commit (only when it changes this project alone)")
        self.undo_btn.clicked.connect(lambda: self.undo_last())
        self.tabs.setCornerWidget(self.undo_btn, Qt.TopRightCorner)
        lay.addWidget(self.tabs)

    def set_root(self, root: Path | None) -> None:
        self.root = Path(root) if root else None
        self.refresh()

    def refresh(self) -> None:
        self.plan.clear()
        self.journal.setPlainText("")
        if self.root is None:
            return
        items = plan_items(self.root)
        if not items:
            self.plan.addItem("No plan yet: ask the agent to plan a form from its spec "
                              "(it writes <form>.plan.md).")
        for form, task in items:
            QListWidgetItem(f"{task}   ({form.removesuffix('.plan.md')})", self.plan)
        try:
            text = AF.journal_path(self.root).read_text(encoding="utf-8")
            self.journal.setPlainText("## " + text.split("\n## ")[-1] if "\n## " in text else text)
        except OSError:
            self.journal.setPlainText("No journal yet.")
        done = sum(t.startswith("☑") for _f, t in items)
        self.summary = f"Plan {done}/{len(items)}" if items else "Plan"
        self.tabs.setTabText(0, self.summary)
        self.sig_refreshed.emit(self.summary)

    def undo_last(self, confirm: bool = True) -> str | None:
        if self.root is None:
            return None
        ok, subject = last_commit_is_revertible(self.root)
        if not ok:
            QMessageBox.information(self, "Undo last task", f"Nothing undone: {subject}")
            return None
        if changed_files(self.root):
            QMessageBox.information(self, "Undo last task", "Commit or discard the uncommitted changes first.")
            return None
        if confirm and QMessageBox.question(self, "Undo last task", f"Revert “{subject}”?\n\nThis adds a new "
                                            "commit that undoes it; nothing is lost.") != QMessageBox.Yes:
            return None
        code, out = git(self.root, "revert", "--no-edit", "HEAD", timeout=60)
        if code != 0:
            QMessageBox.warning(self, "Undo last task", out.strip()[-800:])
            return None
        self.refresh()
        self.sig_undone.emit(subject)
        return subject


# =========================================================================== the dock
class AgentDock(QWidget):
    """Agent picker + Start/Stop over a terminal and the progress panel."""

    sig_forms_changed = Signal(list)       # .form files written while the agent runs (the designer reloads them)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bw_agent_dock")
        self.root: Path | None = None
        self.agent: Agent | None = None
        # terminal tabs: + opens a shell in the project (the bloodwork tools on PATH, the agent files written); run
        # any agent CLI in it yourself (claude, codex, gemini, opencode…), as many side by side as you like
        self.new_btn = QToolButton()
        self.new_btn.setObjectName("bw_agent_new_terminal")
        self.new_btn.setText("+")
        self.new_btn.setToolTip("New terminal in the project: run claude, codex, gemini, opencode or any agent CLI in it")
        self.files_btn = QToolButton()
        self.files_btn.setText("Files")
        self.files_btn.setToolTip("Create or refresh AGENTS.md, the index, the skill and .mcp.json")
        # the agent's plan and journal: a side panel, closed by default so the terminal has the width
        self.plan_btn = QToolButton()
        self.plan_btn.setText("Plan")
        self.plan_btn.setCheckable(True)
        self.plan_btn.setToolTip("The agent's plan (<form>.plan.md) and journal, and Undo last task. Changes "
                                 "and commits are in the Git pane.")
        self.status = QLabel("Open a project, then + for a terminal")
        self.status.setProperty("bw_role", "muted")
        self.status.setWordWrap(True)
        self.status.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.status.setContentsMargins(8, 0, 8, 2)
        bar = QHBoxLayout()
        bar.setContentsMargins(6, 4, 6, 2)
        bar.setSpacing(4)
        for w in (self.new_btn, self.files_btn, self.plan_btn):
            bar.addWidget(w)
        bar.addStretch(1)
        self.tabs = QTabWidget(self)
        self.tabs.setObjectName("bw_agent_tabs")
        self.tabs.setTabsClosable(True)
        self.tabs.setMovable(True)
        self.tabs.setDocumentMode(True)
        self.tabs.tabCloseRequested.connect(self.close_terminal)
        self.tabs.currentChanged.connect(lambda _i: self._buttons())
        left = QWidget()
        ll = QVBoxLayout(left)
        ll.setContentsMargins(0, 0, 0, 0)
        ll.setSpacing(0)
        ll.addWidget(self.tabs, 1)        # you type in the terminal itself; no second input box
        self.progress = ProgressPanel(self)
        self.progress.hide()
        self.plan_btn.toggled.connect(self.progress.setVisible)
        self.progress.sig_refreshed.connect(self.plan_btn.setText)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(left)
        split.addWidget(self.progress)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addLayout(bar)
        lay.addWidget(self.status)
        lay.addWidget(split, 1)
        self.new_btn.clicked.connect(lambda: self.new_terminal())
        self.files_btn.clicked.connect(self.write_agent_files)
        self.watcher = QFileSystemWatcher(self)
        self.watcher.fileChanged.connect(self._file_changed)
        self.watcher.directoryChanged.connect(lambda *_: self._poke())
        self._changed_forms: set[str] = set()
        self._settle = QTimer(self)                 # writes come in bursts: act once they stop
        self._settle.setSingleShot(True)
        self._settle.setInterval(700)
        self._settle.timeout.connect(self._settled)
        self._buttons()

    # ------------------------------------------------------------------ project

    def set_project(self, root: Path | None) -> None:
        if self.root is not None and root is not None and Path(root) == self.root:
            return
        # the terminals stay: closing or switching projects never ends a session (closing its tab or quitting
        # the IDE does); new ones (+) open in the new project
        self.root = Path(root) if root else None
        for paths in (self.watcher.files(), self.watcher.directories()):
            if paths:
                self.watcher.removePaths(paths)
        if self.root is not None:
            dirs = [d for d in (self.root, self.root / "src", self.root / ".agent") if d.is_dir()]
            self.watcher.addPaths([str(d) for d in dirs])
            files = [str(f) for f in self._form_files()]
            if files:
                self.watcher.addPaths(files)
        self.progress.set_root(self.root)
        self._buttons()

    def write_agent_files(self) -> list[str] | None:
        if self.root is None:
            return None
        try:
            changed = AF.write_all(self.root)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Agent files", str(exc))
            return None
        self.status.setText("Agent files: " + (", ".join(changed) if changed else "up to date"))
        self.progress.refresh()
        return changed

    # ------------------------------------------------------------------ the terminals
    @property
    def term(self) -> TerminalView | None:
        """The terminal of the current tab."""
        w = self.tabs.currentWidget()
        return w if isinstance(w, TerminalView) else None

    def _form_files(self) -> list[Path]:
        """The project's forms: ``*.form`` in the package folder and its source folders (a Blood package), or under
        ``src/``."""
        if self.root is None:
            return []
        from .project import blood_source_dirs
        out = [f for d in blood_source_dirs(self.root) for f in d.glob("*.form")]
        return out + [f for f in self.root.glob("src/**/*.form") if f not in out]

    def new_terminal(self) -> bool:
        """+: a shell in the project; run any agent CLI in it."""
        shell = next(a for a in agents() if a.key == "shell")
        return self.start(shell)

    def start(self, agent: Agent | None = None, extra: tuple[str, ...] = ()) -> bool:
        """Runs `agent` (default: a shell) in a new tab in the project folder, with the agent files refreshed (the
        memory files, the bloodwork skill and the bloodwork MCP server, generated parts only) and the bloodwork tools on PATH."""
        if self.root is None:
            return False
        agent = agent or next(a for a in agents() if a.key == "shell")
        self.write_agent_files()
        env = agent_env(agent, self.root, False)
        args = (*agent.args, *(AF.codex_args() if agent.key == "codex" else ()))
        argv = [shutil.which(agent.exe) or agent.exe, *args, *extra]
        term = TerminalView(self)
        n = self.tabs.count() + 1
        title = "Terminal" if agent.key == "shell" else agent.title
        i = self.tabs.addTab(term, f"{title} {n}")
        self.tabs.setTabToolTip(i, f"Runs in {self.root}")
        self.tabs.setCurrentIndex(i)
        term.sig_exited.connect(lambda code, term=term: self._exited(term, code))
        term.sig_title.connect(lambda text, term=term: self._titled(term, text))
        banner = ("\x1b[2mThe project's terminal: run claude, codex, gemini, opencode or any agent here. AGENTS.md, the "
                  "bloodwork skill and its MCP tools are set up.\x1b[0m\n") if agent.key == "shell" else ""
        term.start(argv, cwd=str(self.root), env=env, banner=banner)
        term.setFocus()
        self._buttons()
        return True

    def close_terminal(self, index: int) -> None:
        w = self.tabs.widget(index)
        if isinstance(w, TerminalView) and w.is_running():
            w.stop()
        self.tabs.removeTab(index)
        if w is not None:
            w.deleteLater()
        self._buttons()

    def stop(self) -> None:
        """Ends the current tab's program."""
        if self.term is not None and self.term.is_running():
            self.term.stop()
        self._buttons()

    def stop_all(self) -> None:
        while self.tabs.count():
            self.close_terminal(0)

    def send_task(self, text: str) -> bool:
        """Types `text` into the current terminal's program and presses Enter (for commands that hand an agent a
        task)."""
        term = self.term
        text = text.strip()
        if not text or term is None or not term.is_running():
            return False
        if term.screen.bracketed_paste:
            term.send(b"\x1b[200~" + text.encode() + b"\x1b[201~")
        else:
            term.send(text)
        QTimer.singleShot(120, lambda: term.send("\r"))   # after the paste lands, like a person pressing Enter
        term.setFocus()
        return True

    def _titled(self, term: TerminalView, text: str) -> None:
        """The program's title on its tab, without the spinner some agents animate in front of it (Claude Code):
        renaming a tab re-lays out the window's docks, so it happens only when the words change."""
        name = re.sub(r"^[^\w(]+", "", text).strip()[:24]
        i = self.tabs.indexOf(term)
        if i >= 0 and name and self.tabs.tabText(i) != name:
            self.tabs.setTabText(i, name)

    def _exited(self, term: TerminalView, code: int) -> None:
        i = self.tabs.indexOf(term)
        if i >= 0:
            self.tabs.setTabText(i, self.tabs.tabText(i) + " (ended)")
        self._buttons()
        self.progress.refresh()

    def _buttons(self) -> None:
        self.new_btn.setEnabled(self.root is not None)
        self.files_btn.setEnabled(self.root is not None)

    # ------------------------------------------------------------------ live IDE
    def _file_changed(self, path: str) -> None:
        if path.endswith((".form", ".tui")):
            self._changed_forms.add(path)
            if path not in self.watcher.files() and Path(path).exists():
                self.watcher.addPath(path)      # rewritten files drop out of the watch list
        self._poke()

    def _poke(self) -> None:
        if self.root is not None:
            for f in self._form_files():
                if str(f) not in self.watcher.files():
                    self.watcher.addPath(str(f))
        self._settle.start()

    def _settled(self) -> None:
        self.progress.refresh()
        if self._changed_forms:
            forms, self._changed_forms = sorted(self._changed_forms), set()
            self.sig_forms_changed.emit(forms)

