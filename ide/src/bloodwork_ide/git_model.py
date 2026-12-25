"""Git for the Git pane (git_pane.py): the `git` command line, read and run, no Qt.

Everything is one `git` call with `-C <repo>`, `GIT_TERMINAL_PROMPT=0` (a remote that needs a password
fails instead of waiting for a prompt nobody sees) and plain output (no colour, no pager). Commands that
change the working tree or the remote (discard, pull, push) are separate functions; the pane asks the
user before it calls them.
"""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

#: the longest a local command may take; network commands (fetch, pull, push) get NET_TIMEOUT
TIMEOUT = 20
NET_TIMEOUT = 120
#: untracked files bigger than this show as "(large file)" in the diff view
MAX_PREVIEW = 512 * 1024


class GitError(RuntimeError):
    """A git command failed; the message is git's own (stderr, else stdout)."""


def available() -> bool:
    return shutil.which("git") is not None


def env() -> dict:
    e = dict(os.environ)
    e.update(GIT_TERMINAL_PROMPT="0", GIT_PAGER="cat", PAGER="cat", LC_ALL="C", GIT_OPTIONAL_LOCKS="0")
    # a commit message editor must never open: messages are always passed with -m / -F
    e.setdefault("GIT_EDITOR", "true")
    return e


def run(repo: Path | str, *args: str, timeout: float = TIMEOUT, ok: tuple[int, ...] = (0,),
        input: str | None = None, report: bool = False) -> str:
    """`git -C repo args...`'s stdout (`report`: stderr and stdout, for commands that report on
    stderr, as push and fetch do). Raises GitError on another exit code."""
    cmd = ["git", "-C", str(repo), "-c", "color.ui=false", "-c", "core.quotepath=false", *args]
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env(), input=input,
                           encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"git {args[0]} took longer than {timeout:.0f} s") from exc
    except OSError as exc:
        raise GitError(f"git could not run: {exc}") from exc
    if p.returncode not in ok:
        raise GitError((p.stderr or p.stdout).strip() or f"git {args[0]} failed ({p.returncode})")
    return (p.stderr + p.stdout).strip() if report else p.stdout


def repo_root(path: Path | str | None) -> Path | None:
    """The top folder of the git repository `path` is in, or None."""
    if path is None or not available():
        return None
    p = Path(path)
    if not p.is_dir():
        p = p.parent
    if not p.is_dir():
        return None
    try:
        out = run(p, "rev-parse", "--show-toplevel").strip()
    except GitError:
        return None
    return Path(out) if out else None


# ------------------------------------------------------------------------------------- status

#: what the status letters mean, for the pane's tooltips
STATE_NAMES = {"M": "modified", "A": "added", "D": "deleted", "R": "renamed", "C": "copied",
               "T": "type changed", "U": "unmerged", "?": "untracked"}


@dataclass
class Change:
    """One path in `git status`. `staged` / `unstaged` are a status letter (M, A, D, R, ...) or ''."""
    path: str
    staged: str = ""
    unstaged: str = ""
    orig: str = ""          # a rename's old path
    conflict: bool = False

    @property
    def untracked(self) -> bool:
        return self.unstaged == "?"


@dataclass
class Status:
    branch: str = ""        # "" on a detached HEAD
    head: str = ""          # the commit id, "" before the first commit
    upstream: str = ""
    ahead: int = 0
    behind: int = 0
    changes: list[Change] = field(default_factory=list)

    @property
    def staged(self) -> list[Change]:
        return [c for c in self.changes if c.staged and not c.conflict]

    @property
    def unstaged(self) -> list[Change]:
        return [c for c in self.changes if c.unstaged or c.conflict]


def parse_status(out: str) -> Status:
    """`git status --porcelain=v2 -z --branch` output."""
    st = Status()
    parts = out.split("\0")
    i = 0
    while i < len(parts):
        rec = parts[i]
        i += 1
        if not rec:
            continue
        kind = rec[0]
        if kind == "#":
            key, _, val = rec[2:].partition(" ")
            if key == "branch.oid":
                st.head = "" if val == "(initial)" else val
            elif key == "branch.head":
                st.branch = "" if val == "(detached)" else val
            elif key == "branch.upstream":
                st.upstream = val
            elif key == "branch.ab":
                a, b = val.split()
                st.ahead, st.behind = int(a), -int(b)
        elif kind == "1":
            f = rec.split(" ", 8)
            xy = f[1]
            st.changes.append(Change(f[8], staged=xy[0].strip("."), unstaged=xy[1].strip(".")))
        elif kind == "2":
            f = rec.split(" ", 9)
            xy = f[1]
            orig = parts[i] if i < len(parts) else ""
            i += 1
            st.changes.append(Change(f[9], staged=xy[0].strip("."), unstaged=xy[1].strip("."), orig=orig))
        elif kind == "u":
            f = rec.split(" ", 10)
            st.changes.append(Change(f[10], staged="U", unstaged="U", conflict=True))
        elif kind == "?":
            st.changes.append(Change(rec[2:], unstaged="?"))
    st.changes.sort(key=lambda c: c.path.lower())
    return st


def status(repo: Path) -> Status:
    # an untracked folder is one entry (`dir/`), as `git status` shows it: a big unignored folder (a
    # build output, node_modules) would otherwise list every file in it on every poll
    return parse_status(run(repo, "status", "--porcelain=v2", "-z", "--branch", "--untracked-files=normal"))


# --------------------------------------------------------------------------------------- diff

def diff(repo: Path, change: Change, staged: bool) -> str:
    """The change as a unified diff (an untracked file: its whole text as added lines)."""
    if change.untracked and change.path.endswith("/"):
        files = sorted(str(f.relative_to(repo)) for f in (repo / change.path).rglob("*") if f.is_file())
        more = f"\n… and {len(files) - 200} more" if len(files) > 200 else ""
        return f"new folder {change.path} ({len(files)} files)\n" + "\n".join(files[:200]) + more
    if change.untracked:
        p = repo / change.path
        try:
            if p.stat().st_size > MAX_PREVIEW:
                return f"new file {change.path} (large file, {p.stat().st_size // 1024} KB)"
            data = p.read_bytes()
        except OSError as exc:
            return f"new file {change.path} ({exc.strerror})"
        if b"\0" in data[:8000]:
            return f"new file {change.path} (binary)"
        lines = data.decode("utf-8", "replace").splitlines()
        head = f"new file {change.path}\n--- /dev/null\n+++ b/{change.path}\n@@ -0,0 +1,{len(lines)} @@\n"
        return head + "".join(f"+{ln}\n" for ln in lines)
    args = ["diff", "--no-ext-diff", "--find-renames"]
    if staged:
        args.append("--cached")
    paths = [change.path] + ([change.orig] if change.orig and staged else [])
    return run(repo, *args, "--", *paths)


def show(repo: Path, commit: str) -> str:
    """A commit's message, file list and diff."""
    return run(repo, "show", "--no-ext-diff", "--stat", "--patch", "--format=fuller", commit)


# ------------------------------------------------------------------------------- stage, commit

def stage(repo: Path, paths: list[str]) -> None:
    if paths:
        run(repo, "add", "--all", "--", *paths)


def stage_all(repo: Path) -> None:
    run(repo, "add", "--all")


def unstage(repo: Path, paths: list[str], has_head: bool = True) -> None:
    if not paths:
        return
    if has_head:
        run(repo, "restore", "--staged", "--", *paths)
    else:                       # before the first commit there is no HEAD to restore from
        run(repo, "rm", "--cached", "--quiet", "-r", "--", *paths)


def discard(repo: Path, changes: list[Change]) -> None:
    """Throws away working-tree changes: tracked files go back to the index, untracked files are
    deleted. The pane asks first."""
    tracked = [c.path for c in changes if not c.untracked]
    untracked = [c.path for c in changes if c.untracked]
    if tracked:
        run(repo, "restore", "--worktree", "--", *tracked)
    if untracked:
        run(repo, "clean", "--force", "-d", "--quiet", "--", *untracked)


def commit(repo: Path, message: str, amend: bool = False) -> str:
    """Commits the staged changes; returns the new commit's short id."""
    if not message.strip() and not amend:
        raise GitError("the commit message is empty")
    args = ["commit", "--quiet", "--file=-"]
    if amend:
        args.append("--amend")
        if not message.strip():
            args = ["commit", "--quiet", "--amend", "--no-edit"]
    run(repo, *args, input=message if message.strip() else None)
    return run(repo, "rev-parse", "--short", "HEAD").strip()


def last_message(repo: Path) -> str:
    try:
        return run(repo, "log", "-1", "--format=%B").rstrip("\n")
    except GitError:
        return ""


# ----------------------------------------------------------------------------------- branches

@dataclass
class Branch:
    name: str
    current: bool = False
    remote: bool = False
    upstream: str = ""
    track: str = ""         # "[ahead 1, behind 2]"


def branches(repo: Path) -> list[Branch]:
    fmt = "%(HEAD)%00%(refname)%00%(refname:short)%00%(upstream:short)%00%(upstream:track)"
    out = run(repo, "for-each-ref", f"--format={fmt}", "refs/heads", "refs/remotes")
    res = []
    for line in out.splitlines():
        head, ref, short, up, track = (line.split("\0") + [""] * 5)[:5]
        if ref.endswith("/HEAD"):
            continue
        res.append(Branch(short, current=head == "*", remote=ref.startswith("refs/remotes/"), upstream=up,
                          track=track))
    return res


def switch(repo: Path, name: str) -> None:
    """Switches to a local branch, or makes a local branch that tracks a remote one (`origin/x`)."""
    local = {b.name for b in branches(repo) if not b.remote}
    if name in local:
        run(repo, "switch", "--quiet", name)
        return
    remote, _, short = name.partition("/")
    if short and short not in local:
        run(repo, "switch", "--quiet", "--track", name)
    else:
        run(repo, "switch", "--quiet", name)


def create_branch(repo: Path, name: str, switch_to: bool = True) -> None:
    run(repo, "check-ref-format", "--branch", name)
    if switch_to:
        run(repo, "switch", "--quiet", "-c", name)
    else:
        run(repo, "branch", name)


# ---------------------------------------------------------------------------------------- log

@dataclass
class Commit:
    id: str
    short: str
    author: str
    date: str               # ISO 8601
    subject: str
    refs: str = ""


def log(repo: Path, limit: int = 200, path: str | None = None) -> list[Commit]:
    fmt = "%H%x00%h%x00%an%x00%aI%x00%s%x00%D%x1e"
    args = ["log", f"--max-count={limit}", f"--format={fmt}"]
    if path:
        args += ["--", path]
    try:
        out = run(repo, *args)
    except GitError as exc:
        if "does not have any commits" in str(exc) or "bad default revision" in str(exc):
            return []
        raise
    res = []
    for rec in out.split("\x1e"):
        rec = rec.strip("\n")
        if not rec:
            continue
        f = (rec.split("\0") + [""] * 6)[:6]
        res.append(Commit(*f))
    return res


# ------------------------------------------------------------------------------------ remotes

def remotes(repo: Path) -> list[str]:
    return run(repo, "remote").split()


def fetch(repo: Path) -> str:
    return run(repo, "fetch", "--all", "--prune", timeout=NET_TIMEOUT, report=True)


def pull(repo: Path) -> str:
    """Fast-forward only: a pull never makes a merge commit or starts a rebase behind the user's back."""
    return run(repo, "pull", "--ff-only", timeout=NET_TIMEOUT, report=True)


def push(repo: Path, set_upstream: str | None = None) -> str:
    """Pushes the current branch (`set_upstream`: the remote to create it on, first push)."""
    if not set_upstream:
        return run(repo, "push", timeout=NET_TIMEOUT, report=True)
    st = status(repo)
    if not st.branch:
        raise GitError("not on a branch (detached HEAD)")
    return run(repo, "push", "--set-upstream", set_upstream, st.branch, timeout=NET_TIMEOUT, report=True)


def init(path: Path) -> None:
    run(path, "init", "--quiet")
