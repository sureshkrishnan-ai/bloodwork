"""Agent memory files, the `bloodwork` tools and the MCP server, on a copy of the calculator sample."""

import io
import json
import shutil

import pytest

from bloodwork_ide import agent_cli as C
from bloodwork_ide import agent_files as AF
from bloodwork_ide import agent_mcp as M
from bloodwork_ide import form_tools as F
from bloodwork_ide import spec
from bloodwork_ide.project import BloodProject


@pytest.fixture
def crm(project_copy, tmp_path, monkeypatch):
    """The calculator sample, without agent files (the name is the old fixture's)."""
    monkeypatch.setenv("SPYDER_CONFDIR", str(tmp_path / "conf"))
    root = project_copy("calculator")
    for f in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".mcp.json", "opencode.json", "main_form.spec.md"):
        (root / f).unlink(missing_ok=True)
    for d in (".agent", ".claude", ".gemini", "specs"):
        shutil.rmtree(root / d, ignore_errors=True)
    return BloodProject.load(root)


def test_spec_parse_and_lint():
    text = ("# Customers\n\n## btn_save on_click\n- Validate.\n### Acceptance\n- Saving Ada adds a row.\n\n"
            "## btn_gone on_click\n- x\n\n## Notes about things\n\n## table customers\n- id, name\n")
    secs = spec.parse(text)
    assert [(s.target, s.event) for s in secs][:2] == [("btn_save", "on_click"), ("btn_gone", "on_click")]
    assert secs[0].acceptance == ["Saving Ada adds a row."]
    problems = spec.lint(text, {"btn_save"}, {"btn_save": {"on_click"}})
    assert any("'btn_gone' is not a control" in p for p in problems)
    assert any("'btn_gone on_click' has no ### Acceptance" in p for p in problems)
    assert any("'Notes about things' is not" in p for p in problems)
    assert not any("customers" in p for p in problems)       # tables need no acceptance lines


@pytest.mark.needs_cli
def test_check_form_refuses_what_codegen_would_get_wrong(palette):
    doc = {"name": "F", "caption": "", "size": [400, 300], "events": {"on_nothing": "x"}, "children": [
        {"type": "Input", "name": "a", "bounds": [0, 0, 100, 30], "props": {"placeholder": 3, "zzz": "1"},
         "events": {"on_toggle": "a click"}},
        {"type": "Bogus", "name": "a", "bounds": [0, 40, 100, 30], "props": {}},
        {"type": "Button", "name": "9b", "bounds": [0, 80, 100, 30], "props": {}}]}
    p = "\n".join(F.check_form(doc, palette))
    for want in ("form has no event 'on_nothing'", "'a': the name is used 2 times",
                 "no property 'zzz'", "no event 'on_toggle'", "handler 'a click' is not", "'a' (Bogus): no such control",
                 "'9b' (Button): the name is not a valid identifier"):
        assert want in p, want
    assert "Rust" not in p and "Rus" + "ty".lower() not in p


@pytest.mark.needs_cli
def test_cli_tools_on_a_project(crm):
    changed = AF.write_all(crm.root)
    for f in ("AGENTS.md", "CLAUDE.md", "GEMINI.md", ".claude/skills/bloodwork/SKILL.md", ".mcp.json",
              ".gemini/settings.json", "opencode.json", ".agent/index.md", ".agent/journal.md", "main_form.spec.md"):
        assert f in changed and (crm.root / f).is_file(), f
    assert (crm.root / ".claude/skills/bloodwork").is_dir()
    AF.write_all(crm.root)
    assert AF.write_all(crm.root) == []                                  # idempotent
    agents = crm.root / "AGENTS.md"
    text = agents.read_text()
    assert "bloodwork:generated" in text and "gen/<form>.gen.blood" in text and "blood check" in text
    for word in ("Rus" + "ty", "cargo", ".gen.rs", "GP" + "UI", "Blood" + "Shell"):
        assert word not in text, word
    skill = (crm.root / ".claude/skills/bloodwork/SKILL.md").read_text()
    assert "fn btn_save_click(mut frmMain: MainForm)" in skill and "Bloodcell" in skill
    agents.write_text(text + "- Use British spelling.\n")
    AF.write_all(crm.root)
    assert "British spelling" in agents.read_text()                      # the user's part survives
    idx = (crm.root / ".agent/index.md").read_text()
    assert "btn_7:Button" in idx and "btn_7.on_click→btn_7_click" in idx and "handlers in main_form.blood" in idx
    assert "spec: main_form.spec.md (skeleton, not written yet)" in idx
    assert "is still the skeleton's placeholder" in C.tool_spec_lint("MainForm", crm)
    (crm.root / "main_form.spec.md").write_text(
        "## btn_7 on_click\n- Types a 7.\n### Acceptance\n- Pressing 7 shows 7.\n")

    assert C.tool_controls("date picker", proj=crm).startswith("DatePicker")
    assert "caption: string" in C.tool_control("Button", crm)
    with pytest.raises(C.ToolError, match="no property 'bogus'"):
        C.tool_form_edit("MainForm", [{"op": "add", "type": "Input", "name": "txt_memo",
                                       "bounds": [12, 100, 200, 32], "props": {"bogus": 1}}], crm)
    before = (crm.root / "main_form.form").read_text()
    out = C.tool_form_edit("MainForm", json.dumps([
        {"op": "add", "type": "Input", "name": "txt_memo", "bounds": [12, 100, 200, 32],
         "props": {"placeholder": "Memo"}, "events": {"on_change": "txt_memo_change"}},
        {"op": "set", "name": "lbl_display", "props": {"caption": "1"}}]), crm)
    assert out.startswith("wrote main_form.form")
    assert (crm.root / "main_form.form").read_text() != before
    assert "fn txt_memo_change(" in (crm.root / "main_form.blood").read_text()
    shown = C.tool_form_show("MainForm", crm)
    assert "txt_memo: TextBox @12,100 200×32 [placeholder=Memo] {on_change→txt_memo_change}" in shown
    assert "txt_memo:Input" in (crm.root / ".agent/index.md").read_text()
    assert C.tool_spec_lint("MainForm", crm) == "main_form.spec.md: ok"


def test_journal_rolls_old_entries(tmp_path):
    for i in range(AF.JOURNAL_KEEP + 5):
        AF.journal_add(tmp_path, f"entry {i}")
    text = AF.journal_path(tmp_path).read_text()
    assert text.count("\n## ") == AF.JOURNAL_KEEP and "entry 4\n" not in text and f"entry {AF.JOURNAL_KEEP + 4}" in text
    archived = "".join(p.read_text() for p in (tmp_path / ".agent/sessions").glob("*.md"))
    assert "entry 0" in archived and "entry 4" in archived


@pytest.mark.needs_cli
def test_mcp_server_speaks_json_rpc(crm):
    msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "form_show", "arguments": {"form": "MainForm"}}},
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "form_edit", "arguments": {"form": "MainForm", "ops": [{"op": "remove", "name": "nope"}]}}},
            {"jsonrpc": "2.0", "id": 5, "method": "nope"}]
    out = io.StringIO()
    M.serve(str(crm.root), io.StringIO("\n".join(json.dumps(m) for m in msgs) + "\nnot json\n"), out)
    replies = [json.loads(ln) for ln in out.getvalue().splitlines()]
    assert [r["id"] for r in replies] == [1, 2, 3, 4, 5, None]
    assert replies[0]["result"]["protocolVersion"] == "2025-06-18"
    names = [t["name"] for t in replies[1]["result"]["tools"]]
    assert {"index", "controls_find", "form_edit", "check", "journal_add"} <= set(names)
    assert all(t["inputSchema"]["type"] == "object" for t in replies[1]["result"]["tools"])
    assert replies[2]["result"]["content"][0]["text"].startswith("form MainForm")
    assert replies[3]["result"]["isError"] and "no control 'nope'" in replies[3]["result"]["content"][0]["text"]
    assert replies[4]["error"]["code"] == -32601 and replies[5]["error"]["code"] == -32700


def test_every_agent_gets_the_bloodwork_server(tmp_path):
    """Gemini CLI and OpenCode read it from the project (the user's own servers kept, the old `bloodwork` one dropped);
    Codex gets `-c` overrides."""
    import json as _json
    gs = tmp_path / ".gemini" / "settings.json"
    gs.parent.mkdir()
    gs.write_text(_json.dumps({"mcpServers": {"mine": {"command": "x"}, "bloodwork": {"command": "old"}}, "theme": "Dark"}))
    assert AF._merge_json(gs, AF._gemini) and not AF._merge_json(gs, AF._gemini)
    cfg = _json.loads(gs.read_text())
    assert cfg["theme"] == "Dark" and set(cfg["mcpServers"]) == {"mine", "bloodwork"}
    assert cfg["mcpServers"]["bloodwork"]["args"] == ["mcp"] and cfg["mcpServers"]["bloodwork"]["trust"]
    oc = tmp_path / "opencode.json"
    assert AF._merge_json(oc, AF._opencode)
    assert _json.loads(oc.read_text())["mcp"]["bloodwork"] == {
        "type": "local", "command": [AF.bloodwork_command(), "mcp"], "enabled": True}
    args = AF.codex_args()
    assert args[0] == "-c" and args[1] == "mcp_servers.bloodwork.command=" + _json.dumps(AF.bloodwork_command())
    assert args[3] == 'mcp_servers.bloodwork.args=["mcp"]'
    from bloodwork_ide import agent_dock as D
    claude = next(a for a in D.agents() if a.key == "claude")
    assert "--mcp-config=.mcp.json" in claude.args
    allowed = next(a for a in claude.args if a.startswith("--allowedTools=")).split("=", 1)[1].split(",")
    assert "mcp__bloodwork__index" in allowed
    assert "mcp__bloodwork__debug_state" in allowed and "mcp__bloodwork__debug_step" not in allowed   # ask first


def test_agent_defaults_load_the_memory_and_guard_designer_files(tmp_path):
    """Every project's .claude/settings.json: the bloodwork MCP server on, the tools allowed, the journal and index
    put in the context at session start, hand edits of .form / .gen.blood blocked; the user's own entries kept."""
    import json as _json
    cfg = {"enabledMcpjsonServers": ["bloodwork"], "permissions": {"allow": ["Bash(ls:*)", "mcp__bloodwork__debug_continue"]},
           "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo bye"}]}]}}
    out = AF.claude_settings(cfg)
    assert out["enabledMcpjsonServers"] == ["bloodwork"] and "mcp__bloodwork__form_edit" in out["permissions"]["allow"]
    assert "mcp__bloodwork__debug_continue" not in out["permissions"]["allow"]
    assert "Bash(ls:*)" in out["permissions"]["allow"] and out["hooks"]["Stop"] == cfg["hooks"]["Stop"]
    assert any(h["command"].endswith(" context") for e in out["hooks"]["SessionStart"] for h in e["hooks"])
    assert out["hooks"]["PreToolUse"][0]["matcher"].startswith("Edit|Write")
    assert AF.claude_settings(out) == out                     # refreshing changes nothing
    code, why = C.guard(_json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "/p/main_form.form"}}))
    assert code == 2 and "bloodwork" in why
    assert C.guard(_json.dumps({"tool_name": "Write", "tool_input": {"file_path": "/p/gen/main_form.gen.blood"}}))[0] == 2
    assert C.guard(_json.dumps({"tool_name": "Edit", "tool_input": {"file_path": "/p/main_form.blood"}})) == (0, "")
    assert C.guard("not json") == (0, "")


@pytest.mark.needs_cli
def test_context_is_the_journal_and_the_index(crm):
    AF.write_all(crm.root)
    C.tool_journal_add("Added a memory key; next: M+ and M-", "claude", crm)
    text = C.tool_context(crm)
    assert "Added a memory key; next: M+ and M-" in text and "MainForm" in text and "## # Journal" not in text
    assert "bloodwork form edit" in text and "Rus" + "ty".lower() not in text
    assert (crm.root / ".claude" / "settings.json").is_file() and (crm.root / "GEMINI.md").is_file()


def test_remove_takes_a_nested_menu_item_out_of_its_menu():
    doc = {"components": [{"type": "MenuItem", "name": "mnu_file", "children": [
        {"type": "MenuItem", "name": "mnu_open"}, {"type": "MenuItem", "name": "mnu_quit"}]}]}
    doc, _ = F.apply_edits(doc, [{"op": "remove", "name": "mnu_open"}], None)
    assert [c["name"] for c in doc["components"][0]["children"]] == ["mnu_quit"]
