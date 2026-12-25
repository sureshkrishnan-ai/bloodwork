"""``bloodwork <tool>``: the agent tools.

Short text answers for AI agents (and people) working in a Bloodwork project, from a terminal or over MCP
(agent_mcp.py serves the same functions). Every function takes plain arguments, returns text and raises
ToolError with a message the agent can act on.

    bloodwork index | agent-files
    bloodwork controls --find <words> | bloodwork control <Type>
    bloodwork form show|edit|write|new|render …
    bloodwork spec lint [<Form>] | bloodwork check | bloodwork test
    bloodwork journal add "<text>" | bloodwork journal show
    bloodwork mcp                  the same tools as an MCP server on stdio
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from . import agent_files as AF

from . import form_tools as F
from . import bloodcli, spec
from .project import BloodProject, find_project

COMMANDS = ("index", "agent-files", "controls", "control", "form", "spec", "check", "test", "journal", "mcp",
            "context", "guard")

#: Files the designer owns: agents change them with `bloodwork form …`, never by hand (`bloodwork guard` blocks it).
DESIGNER_FILES = (".form", ".gen.blood", ".tui")


class ToolError(RuntimeError):
    pass


# =========================================================================== helpers
def project(path: str | Path | None = None) -> BloodProject:
    p = find_project(path or os.environ.get("BLOODWORK_PROJECT") or Path.cwd())
    if p is None:
        raise ToolError("not inside a Bloodwork project (no package.blood here or above); cd into the project")
    return p


def palette(proj: BloodProject, form_doc: dict | None = None):
    from .design_model import Palette
    kind = "tui" if (form_doc or {}).get("kind") == "Tui" or proj.kind == "tui" else None
    try:
        return Palette.load(kind)
    except bloodcli.BloodError as e:
        raise ToolError(str(e)) from e


def form_path(proj: BloodProject, form: str) -> Path:
    for name, path in proj.forms():
        if form in (name, path.name, path.name.rsplit(".", 1)[0]):
            return path
    p = Path(form)
    if not p.is_absolute():
        p = proj.root / p
    if p.suffix in (".form", ".tui") and p.is_file():
        return p
    names = ", ".join(n for n, _ in proj.forms())
    raise ToolError(f"no form '{form}' in this project (forms: {names or 'none'}); create one with: bloodwork form new <Name>")


def _load(path: Path) -> dict:
    try:
        return bloodcli.form_json(path)
    except bloodcli.BloodError as e:
        raise ToolError(f"cannot read {path.name}: {e}") from e


def _save(proj: BloodProject, path: Path, doc: dict, only: set[str] | None = None) -> str:
    pal = palette(proj, doc)
    problems = F.check_form(doc, pal, only)
    if problems:
        raise ToolError("nothing was written; fix these and try again:\n- " + "\n- ".join(problems))
    try:
        bloodcli.form_write(path, doc, generate=True)
    except bloodcli.BloodError as e:
        raise ToolError(f"could not write {path.name}: {e}") from e
    AF.write_index(proj)
    return f"wrote {path.relative_to(proj.root)} (+ gen/*.gen.blood and handler stubs); index refreshed"


# =========================================================================== tools
def tool_index(proj: BloodProject | None = None) -> str:
    proj = proj or project()
    p = AF.write_index(proj)
    return p.read_text(encoding="utf-8")


def tool_agent_files(proj: BloodProject | None = None) -> str:
    proj = proj or project()
    changed = AF.write_all(proj.root)
    return ("updated: " + ", ".join(changed)) if changed else "agent files are up to date"


def tool_controls(words: str, classic: bool = False, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    pal = palette(proj)
    kind = "tui" if proj.kind == "tui" else "forms"
    found = F.find_controls(pal, words, kind, classic=classic)
    return "\n".join(found) if found else f"no control matches '{words}'; try fewer or other words"


def tool_control(type_name: str, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    try:
        return F.describe_control(palette(proj), type_name)
    except ValueError as e:
        raise ToolError(str(e)) from e


def tool_form_show(form: str, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    return F.show_form(_load(form_path(proj, form)))


def tool_form_edit(form: str, ops, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    if isinstance(ops, str):
        try:
            ops = json.loads(ops)
        except ValueError as e:
            raise ToolError(f"ops are not valid JSON: {e}") from e
    if isinstance(ops, dict):
        ops = [ops]
    path = form_path(proj, form)
    doc = _load(path)
    try:
        new, touched = F.apply_edits(doc, ops, palette(proj, doc))
    except (ValueError, KeyError, TypeError) as e:
        raise ToolError(f"nothing was written: {e}") from e
    return _save(proj, path, new, touched)


def tool_form_write(form: str, doc, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    if isinstance(doc, str):
        try:
            doc = json.loads(doc)
        except ValueError as e:
            raise ToolError(f"the form is not valid JSON: {e}") from e
    return _save(proj, form_path(proj, form), doc)


def tool_form_new(name: str, caption: str | None = None, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]*", name):
        raise ToolError(f"'{name}' must be a CamelCase struct name, e.g. CustomerForm")
    try:
        bloodcli.new_form(proj.root, name, caption)
    except bloodcli.BloodError as e:
        raise ToolError(f"could not create {name}: {e}") from e
    proj = BloodProject.load(proj.root)
    path = form_path(proj, name)
    sp = spec.spec_path(path)
    if not sp.is_file():
        sp.write_text(spec.skeleton(name, [("form", "on_create")]), encoding="utf-8")
    AF.write_index(proj)
    return f"created {path.relative_to(proj.root)} and {sp.name}; index refreshed"


_APP: list = []      # a QApplication made for rendering outside the IDE (kept alive)


def tool_form_render(form: str, proj: BloodProject | None = None) -> str:
    """A PNG of the form as the designer draws it (to check the layout); returns its path."""
    proj = proj or project()
    path = form_path(proj, form)
    out = proj.root / ".bloodwork" / "shots" / (path.name.rsplit(".", 1)[0] + ".png")
    out.parent.mkdir(parents=True, exist_ok=True)
    from qtpy.QtWidgets import QApplication
    if QApplication.instance() is None:          # from a shell or the MCP server: draw offscreen
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        _APP.append(QApplication([]))
    try:
        bloodcli.server().request("render", form=_load(path), out=str(out), base_dir=str(proj.root))
    except Exception as e:  # noqa: BLE001
        raise ToolError(f"render failed: {e}") from e
    return str(out) + "  (the designer's preview; Run shows the app itself)"


def tool_spec_lint(form: str | None = None, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    targets = [form_path(proj, form)] if form else [p for _n, p in proj.forms()]
    out = []
    pal = None
    for path in targets:
        sp = spec.spec_path(path)
        if not sp.is_file():
            out.append(f"{path.name}: no spec ({sp.name}); `bloodwork agent-files` writes a skeleton")
            continue
        doc = _load(path)
        pal = pal or palette(proj, doc)
        nodes = list(AF._walk(doc.get("children"))) + list(AF._walk(doc.get("components")))
        events = {"form": {e["name"] for e in pal.form_events}}
        if F.KIND_OF.get(doc.get("kind")) == "tui":
            events["form"] |= set(F.TUI_FORM_EVENTS)
        for n in nodes:
            events[n["name"]] = {e["name"] for e in (pal.meta(n["type"]) or {}).get("events", [])}
        problems = spec.lint(sp.read_text(encoding="utf-8"), {n["name"] for n in nodes}, events)
        out += [f"{sp.name} {p}" for p in problems] or [f"{sp.name}: ok"]
    return "\n".join(out)


def _blood(proj: BloodProject, sub: str, timeout: int) -> tuple[bool, str]:
    """``blood <sub>`` in the project (check / test): (passed, the lines worth reading)."""
    env = bloodcli.blood_env()
    try:
        p = subprocess.run(["nice", "-n", "10", bloodcli.blood_path(), sub], cwd=proj.root, env=env,
                           capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        raise ToolError(f"blood {sub} took longer than {timeout // 60} minutes") from None
    except OSError as e:
        raise ToolError(f"could not start blood ({bloodcli.blood_path()}): {e}; set BLOOD or put blood on PATH") from e
    out = re.sub(r"\x1b\[[0-9;]*m", "", (p.stdout or "") + (p.stderr or "")).strip()
    lines = out.splitlines()
    return p.returncode == 0, "\n".join(lines[:80] + ([f"… ({len(lines) - 80} more lines)"] if len(lines) > 80 else []))


def tool_check(proj: BloodProject | None = None) -> str:
    proj = proj or project()
    ok, out = _blood(proj, "check", 1800)
    return f"blood check ({proj.package}): passed" if ok else f"blood check ({proj.package}): FAILED\n{out}"


def tool_test(proj: BloodProject | None = None) -> str:
    proj = proj or project()
    ok, out = _blood(proj, "test", 1800)
    return f"blood test ({proj.package}): {'passed' if ok else 'FAILED'}" + (f"\n{out}" if out else "")


def tool_journal_add(text: str, who: str = "", proj: BloodProject | None = None) -> str:
    proj = proj or project()
    if not text.strip():
        raise ToolError("the journal entry is empty")
    p = AF.journal_add(proj.root, text, who)
    return f"added to {p.relative_to(proj.root)}"


def tool_journal_show(last: int = 8, proj: BloodProject | None = None) -> str:
    proj = proj or project()
    try:
        text = AF.journal_path(proj.root).read_text(encoding="utf-8")
    except OSError:
        return "no journal yet"
    entries = text.split("\n## ")
    return "## " + "\n## ".join(entries[-last:]) if len(entries) > 1 else text


def tool_context(proj: BloodProject | None = None, index_lines: int = 160) -> str:
    """What an agent should know before anything else, printed at the start of every session (a SessionStart
    hook): the last journal entries (what was decided, what is next) and the project index (forms, controls,
    handlers, specs)."""
    proj = proj or project()
    idx = AF.write_index(proj).read_text(encoding="utf-8").splitlines()
    if len(idx) > index_lines:
        idx = idx[:index_lines] + [f"… ({len(idx) - index_lines} more lines: `bloodwork index`)"]
    journal = [ln for ln in tool_journal_show(8, proj).splitlines()
               if not re.match(r"^(#+\s*)*#?\s*Journal\s*$|^Newest last\.", ln)]
    return ("# This project's memory (Bloodwork: loaded at the start of the session)\n\n"
            "## The journal: last entries\n" + "\n".join(journal).strip() + "\n\n" + "\n".join(idx) + "\n\n"
            "Change forms only with the bloodwork tools (MCP server `bloodwork`, or `bloodwork form edit`); end each "
            "task with `bloodwork check`, `bloodwork test` and `bloodwork journal add`.")


def guard(stdin_text: str) -> tuple[int, str]:
    """A PreToolUse hook: (2, why) for an edit of a file the designer owns (.form, .gen.blood), else (0, "")."""
    try:
        data = json.loads(stdin_text or "{}")
    except ValueError:
        return 0, ""
    inp = data.get("tool_input") or {}
    path = str(inp.get("file_path") or inp.get("path") or inp.get("notebook_path") or "")
    if path.endswith(DESIGNER_FILES):
        return 2, (f"{Path(path).name} belongs to the form designer: change forms with the bloodwork tools (MCP "
                   "server `bloodwork`: form_edit / form_write, or `bloodwork form edit <Form> < ops.json`); the "
                   "gen/*.gen.blood files are regenerated from the form. Handler code goes in <form>.blood.")
    return 0, ""


# =========================================================================== command line
def _stdin() -> str:
    if sys.stdin.isatty():
        raise ToolError("expected JSON on stdin (e.g. bloodwork form edit MainForm < ops.json)")
    return sys.stdin.read()


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(prog="bloodwork", description="Bloodwork agent tools (for AI agents and scripts)")
    ap.add_argument("--project", help="project folder (default: the one containing the current directory)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("index", help="refresh and print .agent/index.md")
    sub.add_parser("agent-files", help="create or refresh AGENTS.md, CLAUDE.md, .mcp.json, .agent/")
    c = sub.add_parser("controls", help="find controls")
    c.add_argument("--find", default="", help="words that must all match")
    c.add_argument("--classic", action="store_true", help=argparse.SUPPRESS)
    c = sub.add_parser("control", help="one control's properties and events")
    c.add_argument("type")
    f = sub.add_parser("form", help="show, edit, write, create or render a form")
    fs = f.add_subparsers(dest="action", required=True)
    for name in ("show", "edit", "write", "render"):
        fs.add_parser(name).add_argument("form")
    n = fs.add_parser("new")
    n.add_argument("name")
    n.add_argument("caption", nargs="?")
    s = sub.add_parser("spec", help="spec tools")
    ss = s.add_subparsers(dest="action", required=True)
    ss.add_parser("lint").add_argument("form", nargs="?")
    sub.add_parser("check", help="blood check, short errors")
    sub.add_parser("test", help="blood test, short summary")
    j = sub.add_parser("journal", help="the session journal")
    js = j.add_subparsers(dest="action", required=True)
    ja = js.add_parser("add")
    ja.add_argument("text")
    ja.add_argument("--who", default=os.environ.get("BLOODWORK_AGENT") or os.environ.get("BLOODWORK_AGENT", ""))
    js.add_parser("show").add_argument("--last", type=int, default=8)
    sub.add_parser("mcp", help="serve these tools over MCP (stdio)")
    sub.add_parser("context", help="the journal's last entries and the index (a session-start hook prints this)")
    sub.add_parser("guard", help="a pre-edit hook: blocks hand edits of .form / .gen.blood files (JSON on stdin)")
    a = ap.parse_args(argv)
    if a.cmd == "guard":
        code, why = guard(sys.stdin.read() if not sys.stdin.isatty() else "")
        if why:
            print(why, file=sys.stderr)
        return code
    if a.cmd == "mcp":
        from . import agent_mcp
        return agent_mcp.serve(a.project)
    try:
        proj = project(a.project)
        if a.cmd == "index":
            out = tool_index(proj)
        elif a.cmd == "agent-files":
            out = tool_agent_files(proj)
        elif a.cmd == "controls":
            out = tool_controls(a.find, a.classic, proj)
        elif a.cmd == "control":
            out = tool_control(a.type, proj)
        elif a.cmd == "form":
            out = {"show": lambda: tool_form_show(a.form, proj),
                   "edit": lambda: tool_form_edit(a.form, _stdin(), proj),
                   "write": lambda: tool_form_write(a.form, _stdin(), proj),
                   "render": lambda: tool_form_render(a.form, proj),
                   "new": lambda: tool_form_new(a.name, a.caption, proj)}[a.action]()
        elif a.cmd == "spec":
            out = tool_spec_lint(a.form, proj)
        elif a.cmd == "context":
            out = tool_context(proj)
        elif a.cmd == "check":
            out = tool_check(proj)
        elif a.cmd == "test":
            out = tool_test(proj)
        else:
            out = tool_journal_add(a.text, a.who, proj) if a.action == "add" else tool_journal_show(a.last, proj)
    except ToolError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    print(out)
    return 1 if re.match(r"^blood (check|test) \(\S+\): FAILED", out) else 0


# ---------------------------------------------------------------------------- the IDE's live debugger (agents)

def tool_debug(op: str, args: dict | None = None, proj: BloodProject | None = None) -> str:
    """One request to the debug session the user has open in Bloodwork (debug/agent_bridge.py), as text."""
    from .debug.agent_bridge import find_socket, request
    root = str(proj.root) if proj is not None else None
    r = request(op, args or {}, path=find_socket(root))
    if r.get("error"):
        raise ToolError(r["error"] + (f"\n{_debug_state_text(r)}" if r.get("state") else ""))
    if "frames" in r and "state" not in r:
        return "\n".join(f"#{i} {f['name']}  {f['file']}:{f['line']}" if f.get("file") else f"#{i} {f['name']}"
                         for i, f in enumerate(r["frames"]))
    if "scopes" in r:
        f = r["frame"]
        lines = [f"frame {f['name']} at {f['file']}:{f['line']}"]

        def rows(items, depth):
            for v in items:
                t = f": {v['type']}" if v.get("type") else ""
                lines.append("  " * depth + f"{v['name']}{t} = {v['value']}")
                rows(v.get("fields") or [], depth + 1)
        for name, items in r["scopes"].items():
            lines.append(f"{name}:")
            rows(items, 1)
        return "\n".join(lines)
    if "value" in r:
        return f"{r['expression']} = {r['value']}" + (f"   ({r['type']})" if r.get("type") else "")
    if "breakpoints" in r:
        bps = r["breakpoints"]
        return "\n".join(f"{b['file']}:{b['line']}" + (f" if {b['condition']}" if b["condition"] else "")
                         for b in bps) or "no breakpoints"
    if "ok" in r:
        return r["ok"]
    return _debug_state_text(r)


def _debug_state_text(r: dict) -> str:
    st = r.get("state", "idle")
    if st != "paused":
        return {"idle": "not debugging (press F5 in Bloodwork, or ask the user to)",
                "running": "the app is running (not paused)", "connecting": "the debugger is starting",
                "ended": "the debug session has ended"}.get(st, st)
    head = f"paused at {r.get('paused_at', '?')} ({r.get('reason', '')})"
    frames = "\n".join(f"  #{i} {f['name']}  {f['file']}:{f['line']}" if f.get("file") else f"  #{i} {f['name']}"
                       for i, f in enumerate(r.get("frames") or []))
    return head + ("\n" + frames if frames else "")
