"""``bloodwork mcp``: the agent tools (agent_cli.py) as an MCP server on stdio (JSON-RPC 2.0, one message
per line). No SDK: initialize, ping, tools/list and tools/call are all an agent needs.

Registered per project in ``.mcp.json`` (agent_files.py). Logs go to stderr only; stdout carries
protocol messages and nothing else.
"""

from __future__ import annotations

import base64
import json
import sys
from pathlib import Path

from . import agent_cli as C

PROTOCOL = "2025-06-18"
#: The server's name in .mcp.json and in tool names (mcp__bloodwork__index …).
SERVER = "bloodwork"


def _s(desc: str, **props) -> dict:
    required = [k for k, v in props.items() if not v.pop("optional", False)]
    return {"description": desc, "inputSchema": {"type": "object", "properties": props, "required": required}}


def _str(desc: str, optional: bool = False) -> dict:
    return {"type": "string", "description": desc, **({"optional": True} if optional else {})}


TOOLS = {
    "index": (_s("Refresh and return .agent/index.md: forms, controls, handlers, specs. Read at session start."),
              lambda p, a: C.tool_index(p)),
    "controls_find": (_s("Find controls whose type, page or properties match all the words, e.g. 'table', "
                         "'date picker'.", words=_str("words to match"),
                         ),
                      lambda p, a: C.tool_controls(a["words"], False, p)),
    "control_describe": (_s("Properties (types, choices, defaults) and events of one control type.",
                            type=_str("control type, e.g. Button")),
                         lambda p, a: C.tool_control(a["type"], p)),
    "form_show": (_s("A form's controls compactly: name, type, bounds, set properties, events.",
                     form=_str("form name (e.g. MainForm) or file")),
                  lambda p, a: C.tool_form_show(a["form"], p)),
    "form_edit": (_s("Change a form with ops, checked against the palette before anything is written. Ops: "
                     "{op:add,type,name,bounds:[x,y,w,h],props,events,parent?,after?}, {op:set,name,props?,bounds?,"
                     "events?,unset?}, {op:rename,name,to}, {op:remove,name}, {op:form,caption?,size?,events?,presentation?"
                     " (Window|Page|Sheet|Dialog),window? (border_style, minimize, maximize, min_width…)}.",
                     form=_str("form name or file"),
                     ops={"type": "array", "items": {"type": "object"}, "description": "edit ops, applied in order"}),
                  lambda p, a: C.tool_form_edit(a["form"], a["ops"], p)),
    "form_write": (_s("Replace a whole form (the form_show JSON shape: name, caption, size, children, components, "
                      "events). Checked before writing; prefer form_edit for changes.",
                      form=_str("form name or file"), doc={"type": "object", "description": "the whole form"}),
                   lambda p, a: C.tool_form_write(a["form"], a["doc"], p)),
    "form_new": (_s("Create a form (CamelCase name) and its spec skeleton.", name=_str("e.g. CustomerForm"),
                    caption=_str("window caption", optional=True)),
                 lambda p, a: C.tool_form_new(a["name"], a.get("caption"), p)),
    "form_render": (_s("Render a form to PNG and return the image, to check the layout.", form=_str("form name or file")),
                    lambda p, a: C.tool_form_render(a["form"], p)),
    "spec_lint": (_s("Check specs: unknown control names or events, sections without acceptance lines.",
                     form=_str("one form (default: all)", optional=True)),
                  lambda p, a: C.tool_spec_lint(a.get("form"), p)),
    "check": (_s("blood check the project (type-check, no build); short errors."), lambda p, a: C.tool_check(p)),
    "test": (_s("blood test the project; short summary."), lambda p, a: C.tool_test(p)),
    "journal_add": (_s("Append an entry to .agent/journal.md (what changed, why, what is next).",
                       text=_str("the entry")),
                    lambda p, a: C.tool_journal_add(a["text"], a.get("who", "mcp"), p)),
    "journal_show": (_s("The newest journal entries.", last={"type": "integer", "description": "how many", "optional": True}),
                     lambda p, a: C.tool_journal_show(int(a.get("last") or 8), p)),
    # the debug session open in Bloodwork (debug/agent_bridge.py): read freely, change only when the user agrees
    "debug_state": (_s("The IDE's debugger: idle, running, or paused (where, why, the top frames). Start here."),
                    lambda p, a: C.tool_debug("state", {}, p)),
    "debug_stack": (_s("The paused thread's call stack (#0 is where it stopped).",
                       limit={"type": "integer", "description": "frames (default 30)", "optional": True}),
                    lambda p, a: C.tool_debug("stack", a, p)),
    "debug_locals": (_s("A paused frame's locals and arguments with values (Blood's debug info has line tables only: "
                        "often empty).",
                        frame={"type": "integer", "description": "frame number from debug_stack (default 0)",
                               "optional": True}),
                     lambda p, a: C.tool_debug("locals", a, p)),
    "debug_evaluate": (_s("Evaluate an expression in a paused frame (gdb syntax).",
                          expression=_str("the expression"),
                          frame={"type": "integer", "description": "frame number (default 0)", "optional": True}),
                       lambda p, a: C.tool_debug("evaluate", a, p)),
    "debug_breakpoints": (_s("The breakpoints set in the IDE (file:line and condition)."),
                          lambda p, a: C.tool_debug("breakpoints", {}, p)),
    "debug_add_breakpoint": (_s("Set a breakpoint in the IDE's editor (the user sees it), optionally conditional.",
                                file=_str("source file path"),
                                line={"type": "integer", "description": "1-based line"},
                                condition=_str("gdb condition, e.g. count > 100", optional=True)),
                             lambda p, a: C.tool_debug("add_breakpoint", a, p)),
    "debug_add_watch": (_s("Add an expression to the IDE's Watch list.", expression=_str("the expression")),
                        lambda p, a: C.tool_debug("add_watch", a, p)),
    "debug_continue": (_s("Continue the paused app; answers at the next stop (or says it is still running)."),
                       lambda p, a: C.tool_debug("continue", {}, p)),
    "debug_step": (_s("Step the paused app: over (next line), into (a call), out (to the caller).",
                      kind={"type": "string", "enum": ["over", "into", "out"], "description": "default over",
                            "optional": True}),
                   lambda p, a: C.tool_debug({"into": "step_into", "out": "step_out"}.get(a.get("kind", ""),
                                                                                        "step_over"), {}, p)),
}

#: tools that change the user's debug session: an agent asks before each (they are left out of the allowed list)
ASK_FIRST = {"debug_add_breakpoint", "debug_add_watch", "debug_continue", "debug_step"}


def allowed_tools() -> list[str]:
    """`mcp__bloodwork__<tool>` for every tool an agent may call without asking."""
    return [f"mcp__{SERVER}__{n}" for n in TOOLS if n not in ASK_FIRST]


def tools_list() -> list[dict]:
    return [{"name": n, **spec} for n, (spec, _fn) in TOOLS.items()]


def call(project_dir: str | None, name: str, args: dict) -> dict:
    if name not in TOOLS:
        return {"content": [{"type": "text", "text": f"no tool '{name}'"}], "isError": True}
    try:
        proj = C.project(project_dir)
        text = TOOLS[name][1](proj, args or {})
    except C.ToolError as e:
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    except KeyError as e:
        return {"content": [{"type": "text", "text": f"missing argument {e}"}], "isError": True}
    if name in ("form_render", "report_render") and text.endswith(".png"):
        png = Path(text)
        return {"content": [{"type": "text", "text": f"rendered to {png}"},
                            {"type": "image", "mimeType": "image/png",
                             "data": base64.b64encode(png.read_bytes()).decode()}]}
    failed = name in ("check", "test") and ": FAILED" in text.split("\n", 1)[0]
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def handle(msg: dict, project_dir: str | None) -> dict | None:
    """One JSON-RPC message -> the response (None for notifications)."""
    method, mid = msg.get("method"), msg.get("id")
    if mid is None:
        return None
    if method == "initialize":
        want = (msg.get("params") or {}).get("protocolVersion") or PROTOCOL
        result = {"protocolVersion": want, "capabilities": {"tools": {}},
                  "serverInfo": {"name": SERVER, "version": "0.1"},
                  "instructions": "Bloodwork project tools. Start with `index`; change forms only with form_edit; "
                                  "finish each task with check, journal_add and a git commit."}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": tools_list()}
    elif method == "tools/call":
        p = msg.get("params") or {}
        result = call(project_dir, p.get("name", ""), p.get("arguments") or {})
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"no method {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def serve(project_dir: str | None = None, inp=None, out=None) -> int:
    inp, out = inp or sys.stdin, out or sys.stdout
    for line in inp:
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except ValueError:
            reply = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        else:
            try:
                reply = handle(msg, project_dir)
            except Exception as e:  # noqa: BLE001 - one bad call must not end the session
                reply = {"jsonrpc": "2.0", "id": msg.get("id"), "error": {"code": -32603, "message": str(e)}}
        if reply is not None:
            out.write(json.dumps(reply) + "\n")
            out.flush()
    return 0
