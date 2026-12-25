"""Writes the Tool Palette pages of the Bloodwork docs from Bloodwork's own palette (bloodcli.PALETTE):
content/palette-<page>.md, one section per control (picture, properties, events, run-time notes).

    .venv/bin/python site/tools/gen_palette.py        (from the checkout's root)

Pictures: assets/controls/<Type>.webp are the designer's own drawings of each control at its default size
(bloodcli.render / bloodtui.render); notes: tools/designer-notes/<Type>.md (run-time fields and handler examples).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITE = HERE.parent
sys.path.insert(0, str(SITE.parent / "ide" / "src"))
from bloodwork_ide import bloodcli, bloodgen  # noqa: E402

# the Bloodcell component page of each palette type (../bloodcell/<page>.html)
BLOODCELL = {
    "Label": "c-label", "Button": "c-button", "Toggle": "c-toggle", "Panel": "c-panel", "Divider": "c-divider",
    "Badge": "c-badge", "Image": "c-picture", "Link": "c-link", "Avatar": "c-avatar", "Chip": "c-chip",
    "Timer": "api-shortcuts-timers", "MainMenu": "c-menu-bar", "PopupMenu": "c-context-menu",
    "ListBox": "c-list", "Tabs": "c-tabs", "Menu": "c-menu", "Breadcrumb": "c-breadcrumb", "Accordion": "c-accordion",
    "Toolbar": "c-toolbar", "NavBar": "c-nav-bar", "Combobox": "c-combobox", "ListView": "c-list-view",
    "DragList": "c-drag-list", "VirtualList": "c-virtual-list",
    "Input": "c-text-box", "NumberInput": "c-number", "CheckBox": "c-check", "Radio": "c-radio", "Switch": "c-switch",
    "Slider": "c-slider", "Segmented": "c-segmented", "Select": "c-select", "TextArea": "c-text-area",
    "Password": "c-password", "SearchBox": "c-search", "Rating": "c-rating", "ToggleGroup": "c-toggle-group",
    "ColorPicker": "c-color-picker", "OtpInput": "c-otp", "EmojiPicker": "c-emoji-picker", "CheckBox3": "c-check3",
    "RangeSlider": "c-range-slider", "TagInput": "c-tag-input", "ShortcutInput": "c-shortcut-input",
    "CodeEditor": "c-code-editor", "RichEditor": "c-rich-editor",
    "Calendar": "c-calendar", "DatePicker": "c-date-picker", "TimeField": "c-time-field", "DateRange": "c-date-range",
    "Table": "c-table", "TreeView": "c-tree", "BarChart": "c-bar-chart", "Pagination": "c-pagination",
    "LineChart": "c-line-chart", "DonutChart": "c-donut-chart", "Stat": "c-stat", "Timeline": "c-timeline",
    "DiffView": "c-diff-view", "Markdown": "c-markdown", "DataTable": "c-data-table", "TreeTable": "c-tree-table",
    "AreaChart": "c-charts-more", "ScatterChart": "c-charts-more", "PieChart": "c-charts-more",
    "MultiBarChart": "c-charts-more", "Sparkline": "c-charts-more", "Canvas": "c-canvas", "Terminal": "c-terminal",
    "ProgressBar": "c-progress", "Alert": "c-alert", "Steps": "c-steps", "Spinner": "c-spinner", "Toast": "c-toast",
    "Tooltip": "c-tooltip", "Dialog": "c-dialog", "Popover": "c-popover", "Sheet": "c-sheet",
    "CommandPalette": "c-command-palette", "EmptyState": "c-empty-state", "Skeleton": "c-skeleton", "Kbd": "c-kbd",
    "AvatarGroup": "c-avatar-group", "BusyBar": "c-busy-bar", "StatusBadge": "c-status-badge",
    "HoverCard": "c-hover-card", "Carousel": "c-carousel", "WebView": "c-web-view", "Video": "c-video",
    "SplitView": "c-split", "Card": "c-card", "Hero": "c-content-card", "Splitter": "c-resizable", "Dock": "c-dock",
    "TitleBar": "c-title-bar", "MenuBar": "c-menu-bar", "ContextMenu": "c-context-menu",
    "SplitButton": "c-split-button",
}

INTRO = {
    "Basic": "Text, buttons, boxes and pictures, and the three non-visual components: Timer, MainMenu and PopupMenu.",
    "Lists": "Lists of rows, tabs, menus and navigation bars.",
    "Inputs": "Everything the user types or picks: text, numbers, choices, colours, codes, tags, shortcuts and code.",
    "Dates": "A month calendar, date and time fields and a date range.",
    "Data": "Tables, trees, charts, statistics, text views, a drawing surface and a terminal.",
    "Feedback": "Progress, messages, dialogs and the other overlays that float over the form.",
    "Media": "Pictures one at a time, web pages and video.",
    "Layout": "Pages, split views, cards, a hero banner, a splitter and a dock.",
    "Menus": "A window title bar, a menu bar, a context menu and a split button.",
    "TUI": "The controls of a terminal (TUI) form: Bloodcell TUI on batatui, drawn on a character grid. Only a "
           "terminal form shows this page; it shows no other page.",
}


def fix(s: str) -> str:
    return (s or "")


def angle(s: str) -> str:
    """<name> outside `code` would be eaten as an HTML tag: escape it there, keep it inside code."""
    parts = s.split("`")
    return "`".join(p if i % 2 else p.replace("<", "&lt;").replace(">", "&gt;") for i, p in enumerate(parts))


def esc(s: str) -> str:
    return angle(fix(s)).replace("|", "\\|").replace("\n", " ")


def default_text(p: dict) -> str:
    v = p.get("default")
    if v is None or v == "":
        return "—"
    if isinstance(v, bool):
        return "✓" if v else "✗"
    if isinstance(v, float) and v.is_integer() and p["type"] != "float":
        v = int(v)
    s = str(v)
    if "\n" in s:
        parts = s.split("\n")
        s = " ⏎ ".join(parts[:3]) + (" …" if len(parts) > 3 else "")
    if len(s) > 48:
        s = s[:46] + "…"
    s = s.replace("|", "\\|").replace("`", "'")
    return f"`{s}`"


def editor_of(p: dict) -> str:
    shape = (p.get("shape") or {}).get("shape")
    if shape:
        return {"list": "… list editor", "text": "… text editor", "table": "… table editor",
                "tree": "… tree editor", "datetime": "… calendar", "path": "… file picker"}.get(shape, "…")
    return {"string": "text", "text": "text (lines)", "int": "whole number", "float": "number", "bool": "check box",
            "color": "colour", "enum": "choice"}.get(p["type"], p["type"])


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9 -]", "", s.lower()).strip().replace(" ", "-")


def page_file(name: str) -> str:
    return "palette-" + name.lower()


def section(c: dict, page: str, notes_dir: Path, sizes: dict) -> str:
    t = c["type"]
    plain = c.get("plain") or t
    out = [f"## {plain}", ""]
    # drawn at 2x by tools/render_controls.py (lossless .webp or .png, whichever is smaller); shown at 1x
    img = f"assets/controls/{t}.png" if (SITE / "assets/controls" / f"{t}.png").exists() else f"assets/controls/{t}.webp"
    w, h = sizes.get(t, (0, 0))
    dw, dh = w // 2, h // 2
    w0, h0 = c.get("default_size") or ["?", "?"]
    rows = [("Palette name", plain), ("Type in the .form file", f"`{t}`")]
    if c.get("name_prefix"):
        rows.append(("Name prefix", f"`{c['name_prefix']}` (`{c['name_prefix']}1`, `{c['name_prefix']}2`…)"))
    if c.get("visual", True):
        rows.append(("Size when placed", f"{w0} × {h0}" + (" (character-grid pixels: 10 × 20 a cell)" if page == "TUI" else "")))
    else:
        rows.append(("Kind", "non-visual: it sits in the components strip under the form"))
    if c.get("default_event"):
        rows.append(("Default event", f"`{c['default_event']}` (double-click the control)"))
    if t in BLOODCELL:
        rows.append(("Bloodcell page", f"[{plain}](../bloodcell/{BLOODCELL[t]}.html)"))
    out.append('<div class="ctl"><div class="meta">')
    out.append("")
    out.append(angle(fix(c.get("doc", ""))))
    out.append("")
    out.append("| | |")
    out.append("|---|---|")
    out += [f"| {a} | {b} |" for a, b in rows]
    out.append("")
    if c.get("visual", True) and w:
        out.append(f'</div><div class="pic"><img src="{img}" alt="{plain} as the designer draws it" '
                   f'width="{dw}" height="{dh}" loading="lazy"></div></div>')
    else:
        out.append("</div></div>")
    out.append("")
    props = c.get("properties") or []
    if props:
        out += ["| Property | Group | Editor | Default | Is |", "|---|---|---|---|---|"]
        for p in props:
            doc = esc(p.get("doc", ""))
            if p.get("choices"):
                doc += " — " + ", ".join(f"`{x}`" for x in p["choices"][:8]) + (" …" if len(p["choices"]) > 8 else "")
            out.append(f"| `{p['name']}` | {p.get('category', '')} | {editor_of(p)} | {default_text(p)} | {doc} |")
        out.append("")
    evs = c.get("events") or []
    if evs:
        out += ["| Event | Handler | When |", "|---|---|---|"]
        for e in evs:
            sig = e.get("signature", "").replace("{handler}", f"{c.get('name_prefix') or 'x'}1_{e['name'].removeprefix('on_')}")
            out.append(f"| `{e['name']}`{' (default)' if e.get('default') else ''} | `{sig}` | {esc(e.get('doc', ''))} |")
        out.append("")
    flds = fields(c)
    if flds:
        out += ["| Field of the form | Type | Starts as |", "|---|---|---|"]
        for f, ty, dv in flds:
            dv = dv.replace("|", "\\|").replace("\n", " ")
            if len(dv) > 40:
                dv = dv[:38] + "…\""
            out.append(f"| `frmMain.{f}` | `{ty}` | `{dv}` |")
        out.append("")
    nf = notes_dir / f"{t}.md"
    if nf.exists():
        out += ["**At run time**", "", nf.read_text(encoding="utf-8").strip(), ""]
    return "\n".join(out)


def fields(c: dict) -> list:
    """The generated form struct's fields for one control placed with its defaults (TUI forms keep theirs in ui)."""
    if c["type"].startswith("Tui"):
        return []
    name = (c.get("name_prefix") or c["type"].lower()) + "1"
    try:
        return bloodgen.fields_of({"type": c["type"], "name": name, "props": {}, "children": []})
    except Exception:  # noqa: BLE001
        return []


def reference(pages, by_type) -> str:
    md = ["# All controls at a glance", "",
          "Every control of the Tool Palette in one table: its palette name, its type in the `.form` file, the "
          "prefix of its names, its size when placed, its default event and its fields. Click a name for its "
          "section with the picture and every property.", ""]
    for pg in pages:
        ctls = [by_type[t] for t in pg["types"] if t in by_type]
        md += [f"## {pg['name']}", "", "| Control | Type | Prefix | Size | Default event | Fields |",
               "|---|---|---|---|---|---|"]
        for c in ctls:
            plain = c.get("plain") or c["type"]
            w, h = c.get("default_size") or ["", ""]
            size = f"{w} × {h}" if c.get("visual", True) else "non-visual"
            fl = ", ".join(f"`{f}`" for f, _t, _d in fields(c)[:4]).replace("|", "\\|")
            if c["type"].startswith("Tui"):
                fl = "in `frmMain.ui`"
            ev = f"`{c['default_event']}`" if c.get("default_event") else ""
            md.append(f"| [{plain}]({page_file(pg['name'])}.html#{slug(plain)}) | `{c['type']}` | "
                      f"`{c.get('name_prefix') or ''}` | {size} | {ev} | {fl} |")
        md.append("")
    return "\n".join(md)


def main() -> None:
    notes_dir = HERE / "designer-notes"
    sizes = json.loads((HERE / "control-sizes.json").read_text())
    by_type = {c["type"]: c for c in bloodcli.CONTROLS}
    pages = bloodcli.PALETTE["pages"]
    total = 0
    for pg in pages:
        name = pg["name"]
        ctls = [by_type[t] for t in pg["types"] if t in by_type]
        total += len(ctls)
        md = [f"# {name}", "", INTRO.get(name, ""), ""]
        md.append(f'<figure class="shot small"><img src="assets/shots/palette-{name.lower()}.webp" '
                  f'alt="The {name} page of the Tool Palette" loading="lazy"><figcaption>The {name} page of the '
                  f'Tool Palette: {len(ctls)} controls.</figcaption></figure>')
        md.append("")
        md.append('<div class="ctl-list">')
        for c in ctls:
            plain = c.get("plain") or c["type"]
            icon = f'<img src="assets/icons/{c["type"]}.png" alt="">' if (SITE / "assets/icons" / f"{c['type']}.png").exists() else ""
            md.append(f'<a href="#{slug(plain)}">{icon}{plain}</a>')
        md.append("</div>")
        md.append("")
        if name == "TUI":
            md.append("Terminal forms are designed like window forms; see [Terminal apps](tui-apps.html). The "
                      "controls run in any terminal, also over SSH ([Bloodcell › Terminal](../bloodcell/tui.html)).")
            md.append("")
        for c in ctls:
            md.append(section(c, name, notes_dir, sizes))
        (SITE / "content" / f"{page_file(name)}.md").write_text("\n".join(md), encoding="utf-8")
        print(f"{page_file(name)}: {len(ctls)} controls")
    (SITE / "content" / "palette-reference.md").write_text(reference(pages, by_type), encoding="utf-8")
    print("total", total)


if __name__ == "__main__":
    main()
