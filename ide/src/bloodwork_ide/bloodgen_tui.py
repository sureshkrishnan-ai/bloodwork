"""Blood code from a terminal (``"kind": "Tui"``) ``.form``: Bloodcell TUI (``Bloodcell/tui``, package ``bloodcell_tui``, namespace ``celltui``).

``main_form.form`` -> ``gen/main_form.gen.blood`` (rewritten on every save) and ``main_form.blood`` (your code:
created once; handler stubs are added for new events):

* ``struct MainForm { ui: celltui.Form, data: MainFormData }``: the controls live in ``ui``; handlers read and
  change them by name (``frmMain.ui.text("edtName")``, ``frmMain.ui.set_text("lblStatus", "Saved")``).
* ``main_form_new()`` adds every control (positions in character cells) and calls OnCreate.
* ``MainForm.dispatch`` calls your handler for each event the form fired.
* ``main_form_run()`` is the terminal loop: raw mode, alternate screen, mouse, timers, resize; it returns when
  the form closes (``frmMain.close()``, Ctrl+Q, Ctrl+C). ``main_form_dump(w, h, keys)`` draws the form as text
  after feeding it keys (tests, ``--dump``).

Handlers have the form first; events with a text (OnItem, OnKey, OnOpen, OnClose, OnSort) get it as ``arg``.
A handler may read files and the clock (``needs { std.sys.Fs }``, ``std.sys.Clock``): the loop provides them.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

from . import bloodtui as T
from .bloodgen import GEN_HEADER, blood_str, form_var, pascal, project_namespace, snake

from .paths import bloodcell_home

TUI_HOME = bloodcell_home() / "tui"

# property -> (Control field, conversion). Conversions: s str, i i64, u u64, b bool, lines Vec<str> (one a line),
# bar Vec<str> (split at |), floats Vec<f64>, F_X a flag bit, !F_X a flag bit when false.
FIELDS = {
    "TuiLabel": {"caption": ("text", "s"), "alignment": ("style", "s"), "bold": ("flags", "F_BOLD"), "color": ("color", "s")},
    "TuiButton": {"caption": ("text", "s"), "default": ("flags", "F_DEFAULT"), "cancel": ("flags", "F_CANCEL"),
                  "enabled": ("enabled", "b"), "color": ("color", "s")},
    "TuiEdit": {"text": ("text", "s"), "placeholder": ("text2", "s"), "password": ("flags", "F_PASSWORD"),
                "max_length": ("max", "i"), "enabled": ("enabled", "b")},
    "TuiMemo": {"text": ("text", "s"), "title": ("text2", "s"), "read_only": ("flags", "F_READONLY"),
                "word_wrap": ("flags", "F_WRAP"), "border": ("style", "s")},
    "TuiMaskedEdit": {"mask": ("text2", "s"), "text": ("text", "s")},
    "TuiNumberEdit": {"decimals": ("value", "i")},
    "TuiDateEdit": {"date": ("text", "s")},
    "TuiCheckBox": {"caption": ("text", "s"), "checked": ("checked", "b"), "enabled": ("enabled", "b")},
    "TuiSwitch": {"caption": ("text", "s"), "checked": ("checked", "b"), "enabled": ("enabled", "b")},
    "TuiRadioGroup": {"title": ("text", "s"), "items": ("items", "lines"), "item_index": ("index", "i"), "border": ("style", "s")},
    "TuiComboBox": {"items": ("items", "lines"), "item_index": ("index", "i"), "placeholder": ("text2", "s")},
    "TuiListBox": {"title": ("text", "s"), "items": ("items", "lines"), "item_index": ("index", "i"), "border": ("style", "s")},
    "TuiTable": {"title": ("text", "s"), "columns": ("columns", "bar"), "rows": ("items", "lines"), "row_index": ("index", "i"),
                 "border": ("style", "s")},
    "TuiDataGrid": {"title": ("text", "s"), "columns": ("columns", "bar"), "rows": ("items", "lines"),
                    "row_index": ("index", "i"), "sort_column": ("value", "i"), "sort_descending": ("flags", "F_DESC"),
                    "signed_columns": ("text2", "s"), "border": ("style", "s")},
    "TuiTree": {"title": ("text", "s"), "items": ("items", "lines"), "item_index": ("index", "i"), "border": ("style", "s")},
    "TuiTabs": {"active_page": ("index", "i"), "style": ("style", "s")},
    "TuiTabSheet": {"caption": ("text", "s")},
    "TuiPanel": {"title": ("text", "s"), "border": ("style", "s")},
    "TuiScrollBox": {"title": ("text", "s"), "border": ("style", "s")},
    "TuiSplitPane": {"ratio": ("value", "i")},
    "TuiCollapsible": {"title": ("text", "s"), "open": ("checked", "b")},
    "TuiMenuBar": {"menus": ("text", "menu"), "right_text": ("text2", "s")},
    "TuiPopupMenu": {"items": ("text", "s"), "target": ("text2", "s")},
    "TuiStatusBar": {"panels": ("text", "s")},
    "TuiKeyHelp": {"keys": ("text", "s")},
    "TuiShortcuts": {"keys": ("text", "s"), "enabled": ("enabled", "b")},
    "TuiGauge": {"position": ("value", "i"), "max": ("max", "i"), "label": ("text", "s"), "title": ("text2", "s"),
                 "color": ("color", "s")},
    "TuiLineGauge": {"position": ("value", "i"), "max": ("max", "i"), "title": ("text2", "s"), "color": ("color", "s")},
    "TuiSparkline": {"values": ("values", "floats"), "title": ("text", "s"), "color": ("color", "s")},
    "TuiBarChart": {"values": ("items", "lines"), "title": ("text2", "s"), "bar_width": ("value", "i"), "bar_gap": ("step", "i"),
                    "horizontal": ("flags", "F_HORIZONTAL"), "max": ("max", "i"), "color": ("color", "s")},
    "TuiChart": {"series": ("items", "lines"), "title": ("text2", "s"), "graph_type": ("style", "s")},
    "TuiPieChart": {"values": ("items", "lines"), "title": ("text2", "s"), "donut": ("flags", "F_DONUT"),
                    "legend": ("flags", "!F_NO_LEGEND")},
    "TuiCanvas": {"shapes": ("items", "lines"), "title": ("text2", "s")},
    "TuiCalendar": {"date": ("text", "s"), "title": ("text2", "s"), "show_surrounding": ("checked", "b")},
    "TuiSpinner": {"caption": ("text", "s"), "spinning": ("checked", "b"), "style": ("style", "s"),
                   "interval_ms": ("interval", "u"), "color": ("color", "s")},
    "TuiSlider": {"position": ("value", "i"), "min": ("min", "i"), "max": ("max", "i"), "step": ("step", "i"),
                  "show_value": ("checked", "b"), "color": ("color", "s")},
    "TuiScrollbar": {"position": ("value", "i"), "content_length": ("max", "i"), "viewport": ("step", "i")},
    "TuiLog": {"title": ("text", "s"), "lines": ("items", "lines"), "max_lines": ("max", "i"), "show_time": ("flags", "F_TIME")},
    "TuiMessageList": {"title": ("text", "s"), "items": ("items", "lines"), "item_index": ("index", "i"),
                       "dim_read": ("flags", "F_DIM_READ"), "border": ("style", "s")},
    "TuiMarkdown": {"text": ("text", "s"), "title": ("text2", "s")},
    "TuiBigText": {"caption": ("text", "s"), "size": ("style", "s"), "color": ("color", "s")},
    "TuiQrCode": {"text": ("text", "s")},
    "TuiImage": {"path": ("text", "s")},
    "TuiLink": {"caption": ("text", "s"), "url": ("text2", "s")},
    "TuiStatusDot": {"caption": ("text", "s"), "state": ("style", "s")},
    "TuiAlarmBanner": {"text": ("text", "s"), "severity": ("style", "s"), "acknowledged": ("checked", "b")},
    "TuiToast": {"duration_ms": ("interval", "u")},
    "TuiConfirmDialog": {"title": ("text2", "s"), "text": ("text", "s")},
    "TuiInputDialog": {"title": ("style", "s"), "prompt": ("text2", "s"), "text": ("text", "s"), "password": ("flags", "F_PASSWORD")},
    "TuiFilePicker": {"directory": ("text", "s"), "mask": ("text2", "mask"), "show_hidden": ("flags", "F_HIDDEN_FILES"),
                      "title": ("filter", "s"), "border": ("style", "s")},
    "TuiCommandPalette": {"title": ("text", "s"), "commands": ("items", "lines"), "trigger": ("text2", "s"), "enabled": ("enabled", "b")},
    "TuiTerminal": {"command": ("text", "s"), "title": ("text2", "s"), "lines": ("items", "lines")},
    "TuiTimer": {"interval_ms": ("interval", "u"), "enabled": ("checked", "b")},
}
ANCHOR_BITS = {"Left": 1, "Top": 2, "Right": 4, "Bottom": 8}


def kind_of(type_name: str) -> str:
    return type_name[3:] if type_name.startswith("Tui") else type_name


def _vec_str(items) -> str:
    return "[" + ", ".join(blood_str(s) for s in items) + "]"


def _num(v) -> str:
    x = float(v or 0)
    return repr(x) if x != int(x) else f"{int(x)}.0"


def control_literal(n: dict, parent_var: str | None, project_dir: Path | None) -> str:
    """``celltui.Control { ... }`` for one designer node."""
    ty = n.get("type", "")
    x, y, w, h = T.cells(n)
    fields = {"name": blood_str(n["name"]), "kind": f".{kind_of(ty)}"}
    if parent_var:
        fields["parent"] = parent_var
    fields.update(x=str(x), y=str(y), w=str(w), h=str(h))
    anchors = sum(ANCHOR_BITS.get(a, 0) for a in (n.get("anchors") or ["Left", "Top"]))
    if anchors != 3:
        fields["anchors"] = str(anchors)
    if T.prop(n, "visible") is False:
        fields["visible"] = "false"
    flags = []
    for pname, (field, conv) in FIELDS.get(ty, {}).items():
        v = T.prop(n, pname)
        if conv.startswith("F_"):
            if v:
                flags.append(f"celltui.{conv}")
        elif conv.startswith("!F_"):
            if v is False:
                flags.append(f"celltui.{conv[1:]}")
        elif conv == "s":
            fields[field] = blood_str("" if v is None else v)
        elif conv == "menu":
            fields[field] = blood_str(" ".join(str(v or "").split("\n")))
        elif conv == "mask":
            fields[field] = blood_str(str(v or "").replace("*", "") if str(v or "").strip() != "*" else "")
        elif conv == "i":
            fields[field] = str(int(v or 0))
        elif conv == "u":
            fields[field] = str(max(0, int(v or 0)))
        elif conv == "b":
            fields[field] = "true" if v else "false"
        elif conv == "lines":
            fields[field] = _vec_str(T.lines(v))
        elif conv == "bar":
            fields[field] = _vec_str([p.strip() for p in str(v or "").split("|") if p.strip()])
        elif conv == "floats":
            fields[field] = "[" + ", ".join(_num(f) for f in T.numbers(v)) + "]"
    if ty == "TuiSplitPane" and T.prop(n, "orientation") == "Horizontal":
        flags.append("celltui.F_HORIZONTAL")
    if ty == "TuiScrollbar" and T.prop(n, "orientation") == "Horizontal":
        flags.append("celltui.F_HORIZONTAL")
    if ty == "TuiNumberEdit":
        fields["values"] = "[" + ", ".join(_num(T.prop(n, k)) for k in ("value", "min", "max", "step")) + "]"
    if ty == "TuiConfirmDialog":
        fields["items"] = _vec_str([str(T.prop(n, "ok_caption") or "OK"), str(T.prop(n, "cancel_caption") or "Cancel")])
    if ty == "TuiTree":
        fields["marks"] = "[" + ", ".join(["true" if T.prop(n, "expanded") is not False else "false"] * len(T.lines(T.prop(n, "items")))) + "]"
    if ty == "TuiImage" and T.prop(n, "path"):
        p = Path(str(T.prop(n, "path")))
        if not p.is_absolute() and project_dir:
            p = project_dir / p
        try:
            px = T.image_pixels(p, w, h)
        except Exception:  # noqa: BLE001
            px = None
        if px:
            pw, ph, data = px
            fields["pixels"] = blood_str(f"{pw} {ph} " + "".join(c[1:] for c in data))
    if flags:
        fields["flags"] = " | ".join(flags)
    return "celltui.Control { " + ", ".join(f"{k}: {v}" for k, v in fields.items()) + " }"


def handler_name(n: dict, ev: str) -> str:
    return (n.get("events") or {}).get(ev) or ""


def generate(form_path, doc: dict) -> dict:
    form_path = Path(form_path)
    stem = form_path.name.rsplit(".", 1)[0]
    gen_dir = form_path.parent / "gen"
    gen_dir.mkdir(exist_ok=True)
    gen_path = gen_dir / f"{stem}.gen.blood"
    for old in (gen_dir / f"{stem}.host.gen.blood",):
        if old.is_file():
            old.unlink()
    unit_path = form_path.with_name(f"{stem}.blood")
    ns = project_namespace(form_path)
    TT = pascal(doc.get("name") or stem)
    fn = snake(doc.get("name") or stem)
    up = fn.upper()
    fw, fh = (int(v) for v in doc.get("size", [800, 480]))
    cols, rows = max(1, fw // T.CW), max(1, fh // T.CH)
    var = form_var(TT)
    project_dir = form_path.parent

    out = [GEN_HEADER.format(form=form_path.name, unit=unit_path.name)
           + "// A terminal form: Bloodcell TUI (its tui package), terminal widgets from batatui (MIT).\n",
           f"namespace {ns}\n",
           f"pub const {up}_CAPTION: str = {blood_str(doc.get('caption') or TT)}",
           f"pub const {up}_COLS: u64 = {cols}",
           f"pub const {up}_ROWS: u64 = {rows}\n",
           f"/// {TT}: its controls (in `ui`, by name) and your data (`{TT}Data` in {unit_path.name}).",
           f"pub struct {TT} {{",
           "    pub ui: celltui.Form",
           f"    pub data: {TT}Data = {TT}Data {{}}",
           "}",
           f"/// Closes {TT}: its run loop ends once the current event is handled.",
           f"pub fn {TT}.close(mut f: {TT}) {{ f.ui.closed = true }}\n",
           f"/// A new {TT}: every control, then OnCreate.",
           f"pub fn {fn}_new() -> {TT} needs {{ std.sys.Fs, std.sys.Clock }} {{",
           f"    let ui = celltui.Form.new({up}_CAPTION, {up}_COLS, {up}_ROWS)"]
    theme = (doc.get("props") or {}).get("theme")
    if theme == "light":
        out.append("    ui.set_theme(\"light\")")
    handlers: list[tuple[str, str, str]] = []
    idx = {}
    k = 0

    def add(n, parent):
        nonlocal k
        v = f"c{k}"
        k += 1
        idx[n["name"]] = v
        lit = control_literal(n, idx.get(parent["name"]) if parent else None, project_dir)
        out.append(f"    let {v} = ui.add({lit})")
        for ev, h in (n.get("events") or {}).items():
            if h:
                handlers.append((h, n["name"], ev))
    for n, parent in T.walk(doc.get("children")):
        add(n, parent)
    for c in doc.get("components") or []:
        add(c, None)
    if k:
        out.append("    " + "; ".join(f"let _ = c{i}" for i in range(k)))
    bound = sorted({f"{c}.{e}" for _h, c, e in handlers})
    out.append("    ui.bound = .Some([" + ", ".join(blood_str(b) for b in bound) + "])")
    out.append(f"    let {var} = {TT} {{ ui }}")
    fev = doc.get("events") or {}
    if fev.get("on_create"):
        out.append(f"    {fev['on_create']}(mut {var})")
        handlers.append((fev["on_create"], "", "on_create"))
    if fev.get("on_key"):
        handlers.append((fev["on_key"], "", "on_key"))
    out += [f"    {var}", "}\n",
            f"/// Calls the handler bound to an event {TT} fired.",
            f"pub fn {TT}.dispatch(mut {var}: {TT}, e: celltui.Fired) needs {{ std.sys.Fs, std.sys.Clock }} {{",
            "    match \"${e.name}.${e.event}\" {"]
    seen = set()
    for h, cname, ev in handlers:
        if ev == "on_create" or (cname, ev) in seen:
            continue
        seen.add((cname, ev))
        call = f"{h}(mut {var}, e.arg)" if ev in T.ARG_EVENTS else f"{h}(mut {var})"
        out.append(f"        {blood_str(f'{cname}.{ev}')} => {call}")
    out += ["        _ => {}", "    }", "}\n",
            f"/// Runs every event the form fired since the last call; true if there were any.",
            f"pub fn {TT}.drain(mut {var}: {TT}) -> bool needs {{ std.sys.Fs, std.sys.Clock }} {{",
            f"    if {var}.ui.fired.is_empty() {{ return false }}",
            "    let k: u64 = 0",
            f"    while k < {var}.ui.fired.len() {{",
            f"        let e = {var}.ui.fired[k].clone()",
            f"        {var}.dispatch(e)",
            "        k += 1",
            "    }",
            f"    {var}.ui.fired.clear()",
            "    true",
            "}\n",
            f"/// Shows {TT} in the terminal until it closes (Ctrl+Q / Ctrl+C also end it). The terminal is put back as it",
            "/// was on every way out.",
            f"pub fn {fn}_run() needs {{ std.sys.Tty, std.sys.Stdio, std.os.Libc, std.sys.Clock, std.sys.Fs }} fails {{ std.sys.IoError }} {{",
            f"    let f = {fn}_new()",
            "    let fd = std.os.from_raw(0)",
            "    defer { let _ = std.os.into_raw(move fd) }",
            "    let saved = std.sys.Tty.raw_mode(fd)?",
            "    defer { std.sys.Tty.restore(fd,saved) ?? () }",
            "    std.sys.Stdio.write_out(celltui.ENTER)?",
            "    defer { std.sys.Stdio.write_out(celltui.LEAVE) ?? () }",
            "    let t = batatui.Terminal {}",
            "    let redraw = true",
            "    let screen = batatui.Rect {}",
            "    loop {",
            "        let size = std.sys.Tty.winsize(fd)?",
            "        let next = batatui.rect(0,0,size.cols.to_u64(),size.rows.to_u64())",
            "        if next != screen { screen = next; redraw = true }",
            "        if f.ui.tick(celltui.local_now()) { redraw = true }",
            "        if f.drain() { redraw = true }",
            "        f.ui.refresh_files()",
            "        if f.ui.closed { return }",
            "        if redraw {",
            "            let fr = t.frame(screen)",
            "            f.ui.render(mut fr.buffer)",
            "            fr.cursor = f.ui.cursor",
            "            std.sys.Stdio.write_out(t.flush(move fr))?",
            "            redraw = false",
            "        }",
            "        for ev in celltui.read_events(f.ui.wait_ms())? {",
            "            if ev is .Key(\"\\x03\") || ev is .Key(\"\\x04\") { return }",
            "            if f.ui.handle(ev) { redraw = true }",
            "        }",
            "    }",
            "}\n",
            f"/// {TT} drawn as text at `w` x `h` after the keys (names, comma separated: \"Tab,Down,Enter,a\") are",
            "/// handled; the clock stands still at `now` (wall-clock ns, 0: 1970).",
            f"pub fn {fn}_dump(w: u64, h: u64, keys: str, now: u64) -> str needs {{ std.sys.Fs, std.sys.Clock }} {{",
            f"    let f = {fn}_new()",
            "    let _ = f.ui.tick(now)",
            "    let _ = f.ui.snapshot(w, h)",
            "    for k in keys.split(\",\") {",
            "        let name = k.trim()",
            "        if name.is_empty() { continue }",
            "        f.ui.key(if name == \"Comma\" { \",\" } else { name.clone() })",
            "        let _ = f.drain()",
            "        let _ = f.ui.snapshot(w, h)",
            "    }",
            "    let _ = f.drain()",
            "    f.ui.snapshot(w, h)",
            "}"]
    gen_path.write_text("\n".join(out) + "\n", encoding="utf-8")
    stubs = sync_unit(unit_path, ns, TT, handlers)
    return {"gen": str(gen_path), "unit": str(unit_path), **stubs}


def sync_unit(unit_path: Path, ns: str, TT: str, handlers: list[tuple[str, str, str]]) -> dict:
    """Your file: created once; a stub for each bound handler it lacks."""
    var = form_var(TT)
    if not unit_path.exists():
        unit_path.write_text(
            f"namespace {ns}\n\n"
            f"/// Your own data for {TT}: add fields here; the form keeps it in `{var}.data`.\n"
            f"pub struct {TT}Data {{\n}}\n", encoding="utf-8")
    src = unit_path.read_text(encoding="utf-8")
    added = []
    for h, cname, ev in handlers:
        if re.search(rf"\bfn\s+{re.escape(h)}\s*\(", src):
            continue
        sig = f"fn {h}(mut {var}: {TT}, arg: str)" if ev in T.ARG_EVENTS else f"fn {h}(mut {var}: {TT})"
        what = f"{cname}.{ev}" if cname else f"{TT}.{ev}"
        src = src.rstrip("\n") + f"\n\n/// {what}\n{sig} {{\n}}\n"
        added.append(h)
    unit_path.write_text(re.sub(r"\n{3,}", "\n\n", src), encoding="utf-8")
    return {"stubs_added": added, "stubs_removed": []}


# ---------------------------------------------------------------------------- projects
def tui_dep(project_dir) -> str:
    rel = os.path.relpath(TUI_HOME.resolve(), Path(project_dir).resolve())
    rel_b = os.path.relpath((TUI_HOME.parent / "third_party" / "batatui").resolve(), Path(project_dir).resolve())
    return (f'Dep {{ name: "bloodcell_tui", source: .Path {{ path: "{rel}" }}, allow_ffi: true }}\n'
            f'        Dep {{ name: "batatui", source: .Path {{ path: "{rel_b}" }}, allow_ffi: true }}')


MAIN = """namespace {name}

/// `{name}` opens the form in the terminal; `{name} --dump [WxH] [keys]` prints it as text after the keys
/// (names, comma separated) instead.
pub fn main() -> u8 {{
    provide {{ std.sys.Host, std.os.Libc }} {{
        let a = std.os.args()
        if a.len() > 0 && a[0] == "--dump" {{
            let size: Vec<str> = if a.len() > 1 {{ a[1].split("x") }} else {{ ["100", "30"] }}
            let w = std.num.parse_u64(size[0]) ?? 100
            let h = std.num.parse_u64(if size.len() > 1 {{ size[1].clone() }} else {{ "30" }}) ?? 30
            let keys = if a.len() > 2 {{ a[2].clone() }} else {{ "" }}
            std.sys.Stdio.write_out({fn}_dump(w, h, keys, celltui.local_now())) ?? ()
            0
        }} else {{
            let ok = try {{ {fn}_run()?; true }} catch {{ std.sys.IoError {{ .. }} => false }}
            if !ok {{ std.sys.Stdio.eprintln("terminal I/O failed") }}
            if ok {{ 0 }} else {{ 1 }}
        }}
    }}
}}
"""


def new_project(directory, caption: str | None = None) -> dict:
    """A Blood terminal app: package.blood (depends on celltui + batatui), main.blood, main_form.form (Tui)."""
    d = Path(directory)
    d.mkdir(parents=True, exist_ok=True)
    name = snake(d.name)
    (d / "package.blood").write_text(
        f'/// A terminal app made with Bloodwork (Bloodcell TUI; terminal widgets from batatui, MIT).\n'
        f'Package {{\n    name: "{name}"\n    version: "0.1.0"\n    entry: "{name}.main"\n'
        f'    deps: [\n        {tui_dep(d)}\n    ]\n    ffi: Ffi {{}}\n}}\n', encoding="utf-8")
    (d / "main.blood").write_text(MAIN.format(name=name, fn="main_form"), encoding="utf-8")
    form = {"name": "MainForm", "caption": caption or d.name, "kind": "Tui", "size": [800, 480], "children": [],
            "components": [], "events": {}}
    form["children"] = [
        {"type": "TuiLabel", "name": "lblHello", "bounds": [20, 20, 300, 20], "anchors": ["Left", "Top"],
         "props": {"caption": "Hello from the terminal!", "bold": True}, "events": {}},
        {"type": "TuiButton", "name": "btnQuit", "bounds": [20, 60, 100, 20], "anchors": ["Left", "Top"],
         "props": {"caption": "Quit", "default": True}, "events": {"on_click": "btnQuit_click"}},
        {"type": "TuiStatusBar", "name": "status", "bounds": [0, 460, 800, 20], "anchors": ["Left", "Right", "Bottom"],
         "props": {"panels": "Ready|Tab: next control|Ctrl+Q: quit"}, "events": {}},
    ]
    (d / "main_form.form").write_text(json.dumps(form, indent=2) + "\n", encoding="utf-8")
    generate(d / "main_form.form", form)
    unit = d / "main_form.blood"
    unit.write_text(unit.read_text(encoding="utf-8").replace(
        "fn btnQuit_click(mut frmMain: MainForm) {\n}", "fn btnQuit_click(mut frmMain: MainForm) {\n    frmMain.close()\n}"),
        encoding="utf-8")
    return {"dir": str(d), "form": str(d / "main_form.form")}


def new_form(project, name: str = "", caption: str | None = None) -> dict:
    d = Path(project)
    name = name or "Form2"
    path = d / f"{snake(name)}.form"
    if path.exists():
        raise FileExistsError(f"{path.name} already exists")
    form = {"name": pascal(name), "caption": caption or name, "kind": "Tui", "size": [800, 480], "children": [],
            "components": []}
    path.write_text(json.dumps(form, indent=2) + "\n", encoding="utf-8")
    generate(path, form)
    return {"name": form["name"], "form": str(path), "file": str(path)}


def is_tui_project(root) -> bool:
    try:
        return '"bloodcell_tui"' in (Path(root) / "package.blood").read_text(encoding="utf-8")
    except OSError:
        return False
