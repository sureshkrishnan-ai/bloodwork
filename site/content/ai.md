# AI assistant

Bloodwork can run a coding agent beside your project: the **Agent** pane starts an agent's command-line program in
a real terminal in the project folder, with a task box and a panel that follows its plan, its journal, the files it
changed and its commits. Bloodwork never installs or configures an agent; it offers the ones on your `PATH`.

## Open it

The Agent pane is hidden by default. Open it from the command palette (Ctrl+Shift+P, type `Agent`, pick
**Window › Panes: Agent**). It docks under the designer.

<figure class="shot"><img width="1354" height="196" src="assets/shots/agent-pane.webp" alt="The Agent pane" loading="lazy"><figcaption>The Agent pane: <b>+</b> starts an agent in a terminal tab, <b>Files</b> and <b>Plan</b> follow its work, <b>Agents ↗</b> lists the agents found.</figcaption></figure>

| Agent | Command |
|---|---|
| Claude Code | `claude` (with the project's MCP server) |
| Codex CLI | `codex` |
| Gemini CLI | `gemini` |
| OpenCode | `opencode` |
| Aider | `aider` |
| Aider · local model | `aider` against a local model server (free, offline) |
| Shell | your shell |

By default an agent uses its own login. Nothing is sent anywhere by Bloodwork itself.

## What the agent is told

Bloodwork's rules for Blood handlers are short: the designer owns the UI, so the agent writes only handler bodies
(`fn NAME(mut frmMain: MainForm)`, controls are fields of the form) and plain Blood helpers, and puts code in
` ```blood ` blocks.

**AI Agent Files (AGENTS.md, index, MCP)** in the command palette writes the files agents read at the start of a
session:

| File | Holds |
|---|---|
| `AGENTS.md` | what a Bloodwork project is (`.form` files, `gen/*.gen.blood`, handlers in `<form>.blood`), the rules, the routine at the end of a task (`blood check`, `blood test`, the journal) and the tool reference; your own notes below the generated part are kept |
| `CLAUDE.md`, `GEMINI.md` | `@AGENTS.md`, so Claude Code and Gemini CLI read the same guide |
| `.claude/skills/bloodwork/SKILL.md` | how to write handler code for Blood forms, and where to look up Blood and Bloodcell |
| `.agent/index.md`, `.agent/journal.md` | forms, controls and handlers (regenerated on save); what was done and what is next |
| `.mcp.json`, `.gemini/settings.json`, `opencode.json` | the `bloodwork` MCP server |

The same tools work in a terminal: `bloodwork index`, `bloodwork controls --find date`, `bloodwork form show MainForm`,
`bloodwork form edit MainForm < ops.json`, `bloodwork check` (`blood check`), `bloodwork test`, `bloodwork journal add "…"`.
A hook blocks hand edits of `.form` and `gen/*.gen.blood` files, so an agent changes forms through the tools.

## Tips

- Ask for one handler at a time, and name the controls it should read and change (`frmMain.lbl_total`).
- Keep forms in the designer: an agent should not edit `.form` files or anything in `gen/`.
- Build (Ctrl+F9) after each change; the Output pane has the compiler's messages to paste back.
