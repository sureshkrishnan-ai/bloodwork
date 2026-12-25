"""The Git pane: the open project's repository (git_model.py) with changes, diff, commit, branches,
history, fetch / pull / push.

Every git command runs on a worker thread (the IDE never waits on git); the status is re-read every
few seconds while the pane is visible, and the tree is rebuilt only when it changed. Commands that
change files or the remote (discard, pull, push) ask first.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Callable

from qtpy.QtCore import QObject, Qt, QTimer, Signal
from qtpy.QtGui import QColor, QFont, QKeySequence, QSyntaxHighlighter, QTextCharFormat
from qtpy.QtWidgets import (QAction, QCheckBox, QHBoxLayout, QInputDialog, QLabel, QMenu, QMessageBox,
                            QPlainTextEdit, QPushButton, QShortcut, QSplitter, QTabWidget, QToolButton,
                            QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)

from . import git_model as G

#: how often the status is re-read while the pane is visible (ms)
POLL_MS = 3000


class _Bridge(QObject):
    """Carries a worker thread's result back to the GUI thread (a queued signal)."""
    done = Signal(object, object, object)


class DiffHighlighter(QSyntaxHighlighter):
    """Added lines green, removed red, hunk headers and file headers dimmed."""

    def __init__(self, doc, dark: bool):
        super().__init__(doc)
        add, rem, hunk, meta = (("#7ec699", "#f08d8d", "#7aa2ff", "#8a93a3") if dark
                                else ("#1a7f37", "#cf222e", "#3d58bf", "#6a6b70"))
        self.fmts = {}
        for key, col in (("+", add), ("-", rem), ("@", hunk), ("m", meta)):
            f = QTextCharFormat()
            f.setForeground(QColor(col))
            self.fmts[key] = f

    def highlightBlock(self, text):
        if text.startswith(("+++", "---", "diff ", "index ", "new file", "deleted file", "commit ",
                            "Author", "AuthorDate", "Commit", "CommitDate", "similarity", "rename ")):
            self.setFormat(0, len(text), self.fmts["m"])
        elif text.startswith("+"):
            self.setFormat(0, len(text), self.fmts["+"])
        elif text.startswith("-"):
            self.setFormat(0, len(text), self.fmts["-"])
        elif text.startswith("@@"):
            self.setFormat(0, len(text), self.fmts["@"])


def _is_dark(w: QWidget) -> bool:
    return w.palette().window().color().lightness() < 128


class GitPane(QWidget):
    """The pane. `set_project(root)` points it at a folder (any folder inside a repository)."""

    #: a file to open in the editor (absolute path)
    sig_open_file = Signal(str)

    def __init__(self, parent=None, sync: bool = False):
        super().__init__(parent)
        self.setObjectName("bw_git_pane")
        self.sync = sync                # tests: run git inline instead of on a thread
        self.folder: Path | None = None
        self.repo: Path | None = None
        self.state: G.Status | None = None
        self.busy = False
        self._gen = 0                   # a newer set_project drops older results
        self._bridge = _Bridge()
        self._bridge.done.connect(self._finished)
        #: asks the user; tests replace it
        self.confirm: Callable[[str, str], bool] = lambda title, text: QMessageBox.question(
            self, title, text, QMessageBox.Yes | QMessageBox.No, QMessageBox.No) == QMessageBox.Yes
        self._build()
        self.timer = QTimer(self)
        self.timer.setInterval(POLL_MS)
        self.timer.timeout.connect(self._poll)
        self.timer.start()
        self._show_repo()

    # ------------------------------------------------------------------------------------- UI
    def _build(self):
        lay = QVBoxLayout(self)
        lay.setContentsMargins(6, 6, 6, 6)
        lay.setSpacing(6)

        top = QHBoxLayout()
        self.branch_btn = QToolButton(self)
        self.branch_btn.setPopupMode(QToolButton.InstantPopup)
        self.branch_btn.setToolButtonStyle(Qt.ToolButtonTextOnly)
        self.branch_btn.setToolTip("Branch: switch or create")
        self.branch_menu = QMenu(self.branch_btn)
        self.branch_menu.aboutToShow.connect(self._fill_branch_menu)
        self.branch_btn.setMenu(self.branch_menu)
        top.addWidget(self.branch_btn)
        self.sync_label = QLabel(self)
        self.sync_label.setToolTip("Commits ahead (↑) and behind (↓) its upstream")
        top.addWidget(self.sync_label)
        top.addStretch(1)
        self.buttons = {}
        for key, text, tip, slot in (("refresh", "⟳", "Re-read the status", self.refresh),
                                     ("fetch", "Fetch", "Fetch from every remote", self.do_fetch),
                                     ("pull", "Pull", "Pull the upstream (fast-forward only)", self.do_pull),
                                     ("push", "Push", "Push this branch", self.do_push)):
            b = QToolButton(self)
            b.setText(text)
            b.setToolTip(tip)
            b.clicked.connect(slot)
            top.addWidget(b)
            self.buttons[key] = b
        lay.addLayout(top)

        self.message = QPlainTextEdit(self)
        self.message.setObjectName("bw_git_message")
        self.message.setPlaceholderText("Commit message (Ctrl+Enter commits)")
        self.message.setMaximumHeight(84)
        self.message.setTabChangesFocus(True)
        lay.addWidget(self.message)
        QShortcut(QKeySequence("Ctrl+Return"), self.message, activated=self.do_commit)
        row = QHBoxLayout()
        self.amend = QCheckBox("Amend last commit", self)
        self.amend.toggled.connect(self._amend_toggled)
        row.addWidget(self.amend)
        row.addStretch(1)
        self.commit_btn = QPushButton("Commit", self)
        self.commit_btn.clicked.connect(self.do_commit)
        row.addWidget(self.commit_btn)
        lay.addLayout(row)

        split = QSplitter(Qt.Vertical, self)
        self.tabs = QTabWidget(split)
        self.tree = QTreeWidget()
        self.tree.setObjectName("bw_git_changes")
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setSelectionMode(QTreeWidget.ExtendedSelection)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._changes_menu)
        self.tree.currentItemChanged.connect(lambda *_: self._show_diff())
        self.tree.itemDoubleClicked.connect(self._double_clicked)
        self.tabs.addTab(self.tree, "Changes")
        self.history = QTreeWidget()
        self.history.setObjectName("bw_git_history")
        self.history.setHeaderLabels(["Commit", "Author", "Date"])
        self.history.setRootIsDecorated(False)
        self.history.currentItemChanged.connect(lambda *_: self._show_commit())
        self.tabs.addTab(self.history, "History")
        self.tabs.currentChanged.connect(self._tab_changed)
        self.diff = QPlainTextEdit(split)
        self.diff.setObjectName("bw_git_diff")
        self.diff.setReadOnly(True)
        self.diff.setLineWrapMode(QPlainTextEdit.NoWrap)
        try:
            from .theme import mono_font
            f = QFont(mono_font().split(",")[0].strip().strip("'\""))
        except Exception:  # noqa: BLE001
            f = QFont("monospace")
        f.setStyleHint(QFont.Monospace)
        self.diff.setFont(f)
        self.highlighter = DiffHighlighter(self.diff.document(), _is_dark(self))
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 2)
        lay.addWidget(split, 1)

        self.note = QLabel(self)
        self.note.setWordWrap(True)
        self.note.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.note)
        self.init_btn = QPushButton("Create a git repository here", self)
        self.init_btn.clicked.connect(self.do_init)
        lay.addWidget(self.init_btn)
        self._repo_widgets = [self.branch_btn, self.sync_label, self.message, self.amend, self.commit_btn,
                              split, *self.buttons.values()]

    # -------------------------------------------------------------------------------- project
    def set_project(self, root) -> None:
        self.folder = Path(root) if root else None
        self._gen += 1
        self.repo = G.repo_root(self.folder) if self.folder else None
        self.state = None
        self.tree.clear()
        self.history.clear()
        self.diff.clear()
        self._show_repo()
        if self.repo:
            self.refresh()

    def _show_repo(self):
        has = self.repo is not None
        for w in self._repo_widgets:
            w.setVisible(has)
        self.init_btn.setVisible(not has and self.folder is not None and G.available())
        if not G.available():
            self.note.setText("git is not installed.")
        elif self.folder is None:
            self.note.setText("Open a project to see its git changes.")
        elif not has:
            self.note.setText(f"{self.folder.name} is not in a git repository.")
        else:
            self.note.setText("")

    # ---------------------------------------------------------------------------------- work
    def _work(self, key: str, fn: Callable[[], object], quiet: bool = False) -> None:
        """Runs `fn` off the GUI thread; `_finished(key, result, error)` takes the outcome."""
        if self.busy and not quiet:
            return
        if not quiet:
            self.busy = True
            self._set_enabled(False)
            self.note.setText({"fetch": "Fetching…", "pull": "Pulling…", "push": "Pushing…"}.get(key, ""))
        gen = self._gen
        token = (key, gen, quiet)
        if self.sync:
            try:
                self._finished(token, fn(), None)
            except Exception as exc:  # noqa: BLE001
                self._finished(token, None, exc)
            return

        def go():
            try:
                res, err = fn(), None
            except Exception as exc:  # noqa: BLE001
                res, err = None, exc
            self._bridge.done.emit(token, res, err)
        threading.Thread(target=go, name=f"git-{key}", daemon=True).start()

    def _finished(self, token, res, err):
        key, gen, quiet = token
        if not quiet:
            self.busy = False
            self._set_enabled(True)
        if gen != self._gen:
            return
        if err is not None:
            if not (quiet and key == "status"):
                self.note.setText(str(err))
            return
        if key == "status":
            st, hist = res
            if st != self.state:
                self._apply_status(st)
            if hist is not None:
                self._apply_history(hist)
            return
        if isinstance(res, str) and res.strip():
            self.note.setText(res.strip().splitlines()[-1][:300])
        elif not quiet:
            self.note.setText("")
        if key == "commit":
            self.message.clear()
            self.amend.setChecked(False)
            self.note.setText(f"Committed {res}.")
        self.refresh()

    def _set_enabled(self, on: bool):
        for w in (*self.buttons.values(), self.commit_btn, self.branch_btn):
            w.setEnabled(on)

    def _poll(self):
        if self.repo and self.isVisible() and not self.busy:
            self.refresh(quiet=True)

    def refresh(self, quiet: bool = False):
        """Re-reads the status (and the history when its tab is open)."""
        if not self.repo:
            return
        repo, want_log = self.repo, self.tabs.currentIndex() == 1 or self.history.topLevelItemCount() == 0

        def read():
            return G.status(repo), (G.log(repo) if want_log else None)
        self._work("status", read, quiet=True)

    # ----------------------------------------------------------------------------- show state
    def _apply_status(self, st: G.Status):
        self.state = st
        self.branch_btn.setText(f"⎇ {st.branch or (st.head[:8] + ' (detached)' if st.head else 'no commits')}")
        sync = []
        if st.ahead:
            sync.append(f"↑{st.ahead}")
        if st.behind:
            sync.append(f"↓{st.behind}")
        self.sync_label.setText(" ".join(sync) if st.upstream else ("not published" if st.branch else ""))
        keep = self._selected_keys()
        cur = self.tree.currentItem()
        cur_key = cur.data(0, Qt.UserRole) if cur else None
        self.tree.blockSignals(True)
        self.tree.clear()
        for group, items, letter in (("staged", st.staged, lambda c: c.staged),
                                     ("unstaged", st.unstaged, lambda c: "!" if c.conflict else c.unstaged)):
            title = "Staged changes" if group == "staged" else "Changes"
            top = QTreeWidgetItem([f"{title} ({len(items)})"])
            top.setData(0, Qt.UserRole, (group, None))
            f = top.font(0)
            f.setBold(True)
            top.setFont(0, f)
            self.tree.addTopLevelItem(top)
            for c in items:
                # the file's name first, its folder after it (long paths keep the name in view)
                name, _, folder = c.path.rstrip("/").rpartition("/")[::-1]
                name += "/" if c.path.endswith("/") else ""
                shown = f"{letter(c)}  {name}" + (f"   {folder}" if folder else "") + (f"   ← {c.orig}" if c.orig else "")
                it = QTreeWidgetItem([shown])
                it.setData(0, Qt.UserRole, (group, c.path))
                it.setToolTip(0, f"{c.path}: {G.STATE_NAMES.get(letter(c), 'conflict')}")
                top.addChild(it)
                if (group, c.path) in keep:
                    it.setSelected(True)
                if (group, c.path) == cur_key:
                    self.tree.setCurrentItem(it)
            top.setExpanded(True)
        self.tree.blockSignals(False)
        if cur_key and self.tree.currentItem() is None:
            self.diff.clear()
        elif cur_key:
            self._show_diff()

    def _apply_history(self, commits: list[G.Commit]):
        self.history.blockSignals(True)
        self.history.clear()
        for c in commits:
            subject = c.subject + (f"   ({c.refs})" if c.refs else "")
            it = QTreeWidgetItem([f"{c.short}  {subject}", c.author, c.date[:16].replace("T", " ")])
            it.setData(0, Qt.UserRole, c.id)
            it.setToolTip(0, c.subject)
            self.history.addTopLevelItem(it)
        self.history.resizeColumnToContents(1)
        self.history.blockSignals(False)

    def _selected_keys(self) -> set:
        return {it.data(0, Qt.UserRole) for it in self.tree.selectedItems()}

    def _change(self, path: str) -> G.Change | None:
        return next((c for c in (self.state.changes if self.state else []) if c.path == path), None)

    def _selected(self, group: str | None = None) -> list[G.Change]:
        out = []
        for it in self.tree.selectedItems():
            g, path = it.data(0, Qt.UserRole)
            if path is None:            # a group header selects its whole group
                items = (self.state.staged if g == "staged" else self.state.unstaged) if self.state else []
                out += [(g, c) for c in items]
            elif self._change(path):
                out.append((g, self._change(path)))
        return [c for g, c in out if group is None or g == group]

    def _show_diff(self):
        it = self.tree.currentItem()
        if not it or not self.repo:
            return
        group, path = it.data(0, Qt.UserRole)
        c = self._change(path) if path else None
        if c is None:
            self.diff.clear()
            return
        repo = self.repo
        self._run_view(lambda: G.diff(repo, c, staged=group == "staged"))

    def _show_commit(self):
        it = self.history.currentItem()
        if not it or not self.repo:
            return
        repo, cid = self.repo, it.data(0, Qt.UserRole)
        self._run_view(lambda: G.show(repo, cid))

    def _run_view(self, fn):
        """Fills the diff view (off the GUI thread; a slower, older request never wins)."""
        self._view_gen = getattr(self, "_view_gen", 0) + 1
        mine = self._view_gen

        def done(text, err):
            if mine == self._view_gen:
                self.diff.setPlainText(str(err) if err else (text or "(no changes)"))
        if self.sync:
            try:
                done(fn(), None)
            except Exception as exc:  # noqa: BLE001
                done(None, exc)
            return
        bridge = _Bridge()
        bridge.done.connect(lambda _t, r, e: done(r, e))
        self._view_bridge = bridge      # keep it alive until it fires

        def go():
            try:
                bridge.done.emit(None, fn(), None)
            except Exception as exc:  # noqa: BLE001
                bridge.done.emit(None, None, exc)
        threading.Thread(target=go, name="git-view", daemon=True).start()

    def _tab_changed(self, i: int):
        if i == 1:
            self.refresh()

    # ------------------------------------------------------------------------------- actions
    def stage(self, changes: list[G.Change] | None = None):
        paths = [c.path for c in (changes if changes is not None else self._selected("unstaged"))]
        if paths and self.repo:
            repo = self.repo
            self._work("stage", lambda: G.stage(repo, paths))

    def unstage(self, changes: list[G.Change] | None = None):
        paths = [c.path for c in (changes if changes is not None else self._selected("staged"))]
        if paths and self.repo:
            repo, has_head = self.repo, bool(self.state and self.state.head)
            self._work("unstage", lambda: G.unstage(repo, paths, has_head))

    def discard(self, changes: list[G.Change] | None = None):
        changes = changes if changes is not None else self._selected("unstaged")
        changes = [c for c in changes if not c.conflict]
        if not changes or not self.repo:
            return
        new = sum(c.untracked for c in changes)
        names = "\n".join(c.path for c in changes[:12]) + ("\n…" if len(changes) > 12 else "")
        text = f"Throw away the changes to {len(changes)} file(s)?\n\n{names}\n\nThis cannot be undone."
        if new:
            text += f"\n{new} new file(s) will be deleted."
        if not self.confirm("Discard changes", text):
            return
        repo = self.repo
        self._work("discard", lambda: G.discard(repo, changes))

    def do_commit(self):
        if not self.repo or self.busy:
            return
        msg = self.message.toPlainText()
        amend = self.amend.isChecked()
        st = self.state or G.Status()
        if not msg.strip() and not amend:
            self.note.setText("Write a commit message first.")
            self.message.setFocus()
            return
        stage_all = False
        if not st.staged and not amend:
            if not st.unstaged:
                self.note.setText("Nothing to commit.")
                return
            if not self.confirm("Commit", f"Nothing is staged. Stage all {len(st.unstaged)} change(s) and commit?"):
                return
            stage_all = True
        repo = self.repo

        def go():
            if stage_all:
                G.stage_all(repo)
            return G.commit(repo, msg, amend=amend)
        self._work("commit", go)

    def _amend_toggled(self, on: bool):
        if on and self.repo and not self.message.toPlainText().strip():
            self.message.setPlainText(G.last_message(self.repo))

    def do_fetch(self):
        if self.repo:
            repo = self.repo
            self._work("fetch", lambda: G.fetch(repo))

    def do_pull(self):
        if not self.repo:
            return
        st = self.state or G.Status()
        if not st.upstream:
            self.note.setText("This branch has no upstream to pull from.")
            return
        if not self.confirm("Pull", f"Pull {st.upstream} into {st.branch} (fast-forward only)?"):
            return
        repo = self.repo
        self._work("pull", lambda: G.pull(repo))

    def do_push(self):
        if not self.repo:
            return
        st = self.state or G.Status()
        if not st.branch:
            self.note.setText("Not on a branch: switch to one to push.")
            return
        repo = self.repo
        if st.upstream:
            n = st.ahead
            if not n:
                self.note.setText(f"Nothing to push: {st.branch} is up to date with {st.upstream}.")
                return
            if not self.confirm("Push", f"Push {n} commit(s) from {st.branch} to {st.upstream}?"):
                return
            self._work("push", lambda: G.push(repo))
            return
        remotes = G.remotes(repo)
        if not remotes:
            self.note.setText("This repository has no remote to push to.")
            return
        remote = "origin" if "origin" in remotes else remotes[0]
        if not self.confirm("Publish branch", f"Publish {st.branch} to {remote}? (git push --set-upstream)"):
            return
        self._work("push", lambda: G.push(repo, set_upstream=remote))

    def do_init(self):
        if not self.folder or self.repo:
            return
        if not self.confirm("Git", f"Create a git repository in {self.folder}?"):
            return
        try:
            G.init(self.folder)
        except G.GitError as exc:
            self.note.setText(str(exc))
            return
        self.set_project(self.folder)

    def switch_branch(self, name: str):
        st = self.state or G.Status()
        if st.changes and not self.confirm(
                "Switch branch", f"Switch to {name}? Uncommitted changes go with you (git refuses if they clash)."):
            return
        repo = self.repo
        self._work("switch", lambda: G.switch(repo, name))

    def new_branch(self, name: str | None = None):
        if not self.repo:
            return
        if name is None:
            name, ok = QInputDialog.getText(self, "New branch", "Name of the new branch:")
            if not ok:
                return
        name = name.strip()
        if name:
            repo = self.repo
            self._work("branch", lambda: G.create_branch(repo, name))

    # ---------------------------------------------------------------------------------- menus
    def _fill_branch_menu(self):
        m = self.branch_menu
        m.clear()
        if not self.repo:
            return
        try:
            bs = G.branches(self.repo)
        except G.GitError as exc:
            m.addAction(str(exc)).setEnabled(False)
            return
        m.addAction("New branch…", self.new_branch)
        m.addSeparator()
        for remote in (False, True):
            group = [b for b in bs if b.remote == remote]
            if not group:
                continue
            if remote:
                m.addSeparator()
                m.addAction("Remote branches").setEnabled(False)
            for b in group:
                a = QAction(b.name + (f"   {b.track}" if b.track else ""), m)
                a.setCheckable(True)
                a.setChecked(b.current)
                a.triggered.connect(lambda _=False, n=b.name: self.switch_branch(n))
                m.addAction(a)

    def _changes_menu(self, pos):
        it = self.tree.itemAt(pos)
        if it is None:
            return
        group, path = it.data(0, Qt.UserRole)
        if not it.isSelected():
            self.tree.clearSelection()
            it.setSelected(True)
        m = QMenu(self)
        if group == "staged":
            m.addAction("Unstage", self.unstage)
        else:
            m.addAction("Stage", self.stage)
            m.addAction("Discard changes…", self.discard)
        if path:
            m.addSeparator()
            m.addAction("Open file", lambda: self._open(path))
        m.exec_(self.tree.viewport().mapToGlobal(pos))

    def _double_clicked(self, it, _col):
        group, path = it.data(0, Qt.UserRole)
        if path is None:
            return
        c = self._change(path)
        if c is not None:
            (self.unstage if group == "staged" else self.stage)([c])

    def _open(self, path: str):
        if self.repo and (self.repo / path).is_file():
            self.sig_open_file.emit(str(self.repo / path))

    def stop(self):
        self.timer.stop()
