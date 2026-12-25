"""The same form + the same handler code, for Android: real Android views through Bloodcell's Java mounter
(Bloodcell/platforms/android). `generate(form, doc, out_dir)` writes a Blood package (e.g. build/android/blood):

  <stem>.gen.blood  the form as screen operations, its state struct (JSON), presses -> your handlers, `app_step`
  bridge.blood      the JNI entry (`Java_dev_bloodcell_Native_step`) and the operations helper
  jni.blood         Blood's pkg/jni (MIT), local (a fetched package may not hold std.Unsafe)
  your .blood files (not *.gen.blood, not files using `ui.`: the desktop window), unchanged

The screen is Bloodcell's operations (src/forms/form.blood); the Java Mounter makes real Android views.
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

from .bloodgen import pascal, project_namespace

from .paths import bloodcell_home

CELL_ANDROID = bloodcell_home() / "platforms/android"
KIND = {"Button": "button", "Label": "text", "Panel": "box", "Switch": "switch", "ProgressBar": "progress"}

BRIDGE = """namespace NS

// The JNI entry the Java side calls: `static native byte[] step(byte[] input)` in dev.bloodcell.Native.

@export("Java_dev_bloodcell_Native_step")
pub fn jni_step(env_raw: u64, cls_raw: u64, input_raw: u64) -> u64 {
    provide { std.Unsafe } {
        provide { jni.JniCall } {
            let env = jni.JniEnv.from_raw(env_raw)
            let arr = jni.JByteArray.from_raw(input_raw)
            let answer = try {
                let n = jni.get_array_length(env, arr)?
                let buf = Vec.new<u8>()
                for _ in 0..n.to_u64() { buf.push(0u8) }
                jni.get_byte_array_region(env, arr, 0, mut buf)?
                let out = std.bytes.of_str(app_step(std.text.from_utf8(buf) ?? ""))
                let res = jni.new_byte_array(env, out.len().to_i32())?
                jni.set_byte_array_region(env, res, 0, out)?
                res.raw()
            } catch { _ => 0u64 }
            answer
        }
    }
}

"""

STEP = """/// One step for the Java side. In: "STATE\\nEVENT\\nENV" (STATE "" = new; EVENT "open" | "press ID" | "edit ID TEXT";
/// ENV "W H|regular widths|bold widths|line": the screen in dp and the phone font's character widths, from Java).
/// Out: "STATE\\nOPS\\u{1}FRAMES": the screen's operations and, laid out by Bloodcell's core with the phone's
/// font, every element's box ("id x y w h" a line) for the Mounter to place the views at.
pub fn app_step(input: str) -> str {
    let lines = input.split("\\n")
    let state = if lines.len() > 0 { lines[0].clone() } else { "" }
    let event = if lines.len() > 1 { lines[1].clone() } else { "open" }
    let env = if lines.len() > 2 { lines[2].clone() } else { "" }
    let f = if state == "" { NEWFORM } else { std.json.decode<T>(state) ?? T {} }
    if event.starts_with("press ") { f.press(std.num.parse_u64(event[6..event.len()].trim()) ?? 0) }
    if event.starts_with("edit ") {
        let rest = event[5..event.len()].clone()
        let sp = rest.find(" ") ?? rest.len()
        // a text area's lines come joined with \\u{2} (the step's own lines are split on \\n)
        let text = if sp < rest.len() { rest[sp + 1..rest.len()].clone().replace("\\u{2}", "\\n") } else { "" }
        f.edit(std.num.parse_u64(rest[0..sp]) ?? 0, text)
    }
    let ops = f.ops()
    "${std.json.encode(f)}\\n${ops}\\u{1}${frames_of(ops, env)}"
}

fn num(s: str, none: f32) -> f32 { (std.num.parse_f64(s.trim()) ?? none.to_f64()).to_f32() }

fn widths(csv: str) -> Vec<f32> {
    let out = Vec.new<f32>()
    for x in csv.split(",") { if x.trim() != "" { out.push(num(x, 0.55)) } }
    out
}

/// The screen laid out: the form at its own size (a designer form's root says its width and height), else the screen.
fn frames_of(ops: str, env: str) -> str {
    let t = cell.Tree {}
    t.apply_ops(ops)
    let parts = env.split("|")
    let wh = if parts.len() > 0 { parts[0].split(" ") } else { Vec.new<str>() }
    let sw = if wh.len() > 1 { num(wh[0], 360.0) } else { 360.0 }
    let sh = if wh.len() > 1 { num(wh[1], 640.0) } else { 640.0 }
    let m = cell.Metrics {}
    if parts.len() > 3 {
        let reg = widths(parts[1])
        let bold = widths(parts[2])
        if reg.len() == 95 && bold.len() == 95 { m = cell.Metrics { adv: reg, adv_bold: bold, line: num(parts[3], 1.3) } }
    }
    if t.root == 0 || t.root >= t.elems.len() { return "" }
    let rl = t.elems[t.root].look
    let w = match rl.w { .Pt(n) => n, _ => sw }
    let h = match rl.h { .Pt(n) => n, _ => sh }
    let lay = t.layout(w, h, m)
    let out = ""
    for id in 0..t.elems.len() {
        if !t.elems[id].alive || t.elems[id].tag == "#text" { continue }
        let fr = lay.frames[id]
        out.push("${t.id_of(id)} ${fr.x} ${fr.y} ${fr.w} ${fr.h}\\n")
        if t.elems[id].tag == "scroll" {
            let c = lay.content[id]
            out.push("S ${t.id_of(id)} ${c.x} ${c.y} ${c.w} ${c.h}\\n")
        }
    }
    out
}
"""


def generate(form_path, doc: dict, out_dir) -> dict:
    """The Android package for a form project: the form's portable file (<stem>.gen.blood, written by bloodgen),
    Bloodcell's components (src/forms/form.blood), your .blood files without `ui.`, the JNI bridge."""
    from . import bloodcli, bloodgen
    form_path, out = Path(form_path), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.blood"):
        if old.is_file():
            old.unlink()
    bloodgen.generate(form_path, doc)
    stem = form_path.name.rsplit(".", 1)[0]
    ns = project_namespace(form_path)
    T = pascal(doc.get("name") or stem)
    gen_text = (form_path.parent / "gen" / f"{stem}.gen.blood").read_text(encoding="utf-8")
    # the state goes through Java as JSON: a big form's struct has no derive on the desktop (bloodgen.JSON_FIELDS_MAX)
    gen_text = re.sub(rf"^pub struct {T} \{{", f"@derive(std.Json) pub struct {T} {{", gen_text, flags=re.M)
    (out / f"{stem}.gen.blood").write_text(gen_text, encoding="utf-8")
    shutil.copy(CELL_ANDROID.parent.parent / "src/forms/form.blood", out / "cell_form.blood")
    shutil.copy(CELL_ANDROID.parent.parent / "src/forms/more.blood", out / "cell_more.blood")
    shutil.copy(CELL_ANDROID.parent.parent / "src/forms/more2.blood", out / "cell_more2.blood")
    shutil.copy(CELL_ANDROID.parent.parent / "src/forms/more3.blood", out / "cell_more3.blood")
    shutil.copy(CELL_ANDROID.parent.parent / "src/forms/more4.blood", out / "cell_more4.blood")
    # Bloodcell's core (pure Blood, no drawing toolkit): tree, styles, layout, diff, icons
    for name in ("types", "tree", "style", "flex", "diff", "icon", "classes"):
        shutil.copy(CELL_ANDROID.parent.parent / f"src/core/{name}.blood", out / f"cell_core_{name}.blood")
    shutil.copy(CELL_ANDROID / "blood" / "jni.blood", out / "jni.blood")
    (out / "bridge.blood").write_text(BRIDGE.replace("namespace NS", f"namespace {ns}") + "\n"
                                      + STEP.replace("NEWFORM", f"{bloodgen.snake(doc.get('name') or stem)}_new()")
                                      .replace("T {}", f"{T} {{}}").replace("decode<T>", f"decode<{T}>"), encoding="utf-8")
    copied = []
    for f in sorted(form_path.parent.glob("*.blood")):
        if f.name.endswith(".gen.blood") or f.name == "package.blood" or not f.is_file():
            continue
        if re.search(r"\bui\.", f.read_text(encoding="utf-8")):
            continue          # desktop-only code (the window: main.blood)
        shutil.copy(f, out / f.name)
        copied.append(f.name)
    (out / "package.blood").write_text(
        f'Package {{\n    name: "{ns}_android"\n    version: "0.1.0"\n    src: "."\n'
        f'    deps: [Dep {{ name: "svg", source: .Blood }}]\n'
        f'    ffi: Ffi {{\n        symbols: ["Java_dev_bloodcell_Native_step", "@indirect"]\n    }}\n}}\n', encoding="utf-8")
    return {"dir": str(out), "copied": copied, "root": f"{ns}.jni_step", "title": doc.get("caption", T)}


# ---------------------------------------------------------------------------------------------- apps written as code

APP_STEP = """/// One step for the Java side, for an app written with cell.Ui (see BRIDGE's STEP for the format). The state
/// line holds the app's state and what the Ui remembers between screens (open drop-downs, a calendar's month...).
@derive(std.Json) struct AndroidRun {
    state: T = T {}
    open: Vec<str> = Vec.new<str>()
    memo: Vec<str> = Vec.new<str>()
}

fn memo_of(r: AndroidRun) -> Map<str, str> {
    let m = Map.new<str, str>()
    for kv in r.memo {
        let t = kv.find("\\t") ?? kv.len()
        if t < kv.len() { m.insert(kv[0..t].clone(), kv[t + 1..kv.len()].clone()) }
    }
    m
}

fn memo_list(m: Map<str, str>) -> Vec<str> {
    let out = Vec.new<str>()
    for k in m.keys_view() {
        let v = m.lookup(k) ?? ""
        out.push("${k}\\t${v}")
    }
    out
}

fn screen_of(r: AndroidRun, w: f32, h: f32, dark: bool) -> cell.Ui {
    // light or dark as the phone is set (the activity's uiMode: the env's fifth part); the app's view can change it
    let u = cell.Ui { w, h, open: r.open.clone(), memo: memo_of(r), theme: if dark { cell.Theme.dark() } else { cell.Theme.light() } }
    u.begin()
    cell.App.view(r.state, mut u)
    u.finish()
    u
}

pub fn app_step(input: str) -> str {
    let lines = input.split("\\n")
    let state = if lines.len() > 0 { lines[0].clone() } else { "" }
    let event = if lines.len() > 1 { lines[1].clone() } else { "open" }
    let env = if lines.len() > 2 { lines[2].clone() } else { "" }
    let wh = env.split("|")[0].split(" ")
    let sw = if wh.len() > 1 { num(wh[0], 360.0) } else { 360.0 }
    let sh = if wh.len() > 1 { num(wh[1], 640.0) } else { 640.0 }
    let env_parts = env.split("|")
    let dark = env_parts.len() > 4 && env_parts[4].trim() == "dark"
    // the local time (seconds since 1970) when the Java side sends it: Event.clock at "open", and every tick
    let now = if env_parts.len() > 5 { std.num.parse_i64(env_parts[5].trim()) ?? 0 } else { 0 }
    let r = if state == "" { AndroidRun {} } else { std.json.decode<AndroidRun>(state) ?? AndroidRun {} }
    // the screen as it was when the user pressed: it says what the press means
    let before = screen_of(r, sw, sh, dark)
    let e = cell.Event {}
    if event.starts_with("press ") { e = before.event_of_press(std.num.parse_u64(event[6..event.len()].trim()) ?? 0) }
    if event.starts_with("edit ") {
        let rest = event[5..event.len()].clone()
        let sp = rest.find(" ") ?? rest.len()
        let text = if sp < rest.len() { rest[sp + 1..rest.len()].clone().replace("\\u{2}", "\\n") } else { "" }
        e = before.event_of_edit(std.num.parse_u64(rest[0..sp]) ?? 0, text)
    }
    // the host's own events: its timer (Ui.every), a watched file (Ui.watch), a key (the Back key = Escape)
    if event == "tick" { e = cell.Event { kind: "tick", text: if now > 0 { "${now}" } else { "" } } }
    if event.starts_with("file ") {
        let rest = event[5..event.len()].clone()
        let sp = rest.find(" ") ?? rest.len()
        let text = if sp < rest.len() { rest[sp + 1..rest.len()].clone().replace("\\u{2}", "\\n") } else { "" }
        e = cell.Event { kind: "file", key: rest[0..sp].clone(), text }
    }
    if event.starts_with("key ") {
        let name = before.shortcuts.lookup(event[4..event.len()].trim()) ?? ""
        if name != "" { e = cell.Event { kind: "press", key: name } }
    }
    r.open = before.open.clone()
    r.memo = memo_list(before.memo)
    if event == "open" && now > 0 { cell.App.on(mut r.state, cell.Event { kind: "clock", text: "${now}" }) }
    if e.kind != "" { cell.App.on(mut r.state, e) }
    let after = screen_of(r, sw, sh, dark)
    let ops = after.ops.ops()
    "${std.json.encode(r)}\\n${ops}${host_lines(after)}\\u{1}${frames_of(ops, env)}"
}

fn host_esc(s: str) -> str { s.replace("\\\\", "\\\\\\\\").replace("\\t", "\\\\t").replace("\\n", "\\\\n").replace("\\r", "\\\\r") }

/// What the screen asks of the host, as "H" lines after its operations (a host that does not know them skips
/// them): its timer (Ui.every), the files it keeps, deletes and reads (Ui.save / forget / watch), the Back key
/// when it has an Escape shortcut, and Ui.memo's "cell.haptic" ("STAMP MS": vibrate once per new stamp) and
/// "cell.keep_awake" ("1": keep the screen on).
fn host_lines(u: cell.Ui) -> str {
    let out = ""
    if u.tick_ms > 0 { out.push("\\nH\\ttick\\t${u.tick_ms}") }
    for p in u.saves.keys_view() { out.push("\\nH\\tsave\\t${host_esc(p)}\\t${host_esc(u.saves.lookup(p) ?? "")}") }
    for p in u.gone { out.push("\\nH\\tgone\\t${host_esc(p)}") }
    for k in u.watches.keys_view() { out.push("\\nH\\twatch\\t${host_esc(k)}\\t${host_esc(u.watches.lookup(k) ?? "")}") }
    if u.shortcuts.contains("escape") { out.push("\\nH\\tback\\t1") }
    let hp = u.memo.lookup("cell.haptic") ?? ""
    if hp != "" { out.push("\\nH\\thaptic\\t${host_esc(hp)}") }
    let aw = u.memo.lookup("cell.keep_awake") ?? ""
    if aw != "" { out.push("\\nH\\tawake\\t${host_esc(aw)}") }
    out
}
"""

# frames_of and num from STEP (everything after app_step's end)
_FRAMES = STEP[STEP.index("fn num(s: str"):]


def _strip_main(text: str) -> str:
    """The file without its `pub fn main` (the desktop window); braces counted."""
    m = re.search(r"pub fn main\s*\(\)[^{]*\{", text)
    if not m:
        return text
    depth, i = 1, m.end()
    while i < len(text) and depth:
        depth += {"{": 1, "}": -1}.get(text[i], 0)
        i += 1
    return text[:m.start()] + text[i:]


def generate_app(pkg_dir, app_type: str, out_dir) -> dict:
    """The Android package for an app written with cell.Ui: its .blood files (without `main`), Bloodcell's core,
    components and Ui, and a JNI bridge that runs `app_type`'s view and on for each step. `app_type` gets
    @derive(std.Json) if it lacks it (its state goes to Java between steps)."""
    pkg, out = Path(pkg_dir), Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for old in out.glob("*.blood"):
        if old.is_file():
            old.unlink()
    src = CELL_ANDROID.parent.parent / "src"
    shutil.copy(src / "forms/form.blood", out / "cell_form.blood")
    shutil.copy(src / "forms/more.blood", out / "cell_more.blood")
    shutil.copy(src / "app/ui.blood", out / "cell_app_ui.blood")
    shutil.copy(src / "app/ui_more.blood", out / "cell_app_ui_more.blood")
    shutil.copy(src / "forms/more2.blood", out / "cell_more2.blood")
    shutil.copy(src / "app/ui_more2.blood", out / "cell_app_ui_more2.blood")
    shutil.copy(src / "forms/more3.blood", out / "cell_more3.blood")
    shutil.copy(src / "app/ui_more3.blood", out / "cell_app_ui_more3.blood")
    shutil.copy(src / "forms/more4.blood", out / "cell_more4.blood")
    shutil.copy(src / "app/ui_more4.blood", out / "cell_app_ui_more4.blood")
    # Ui's effects and motion (cell.Ui calls them); the rest of src/effects draws on the desktop (Blood's ui)
    for name in ("ui_effects", "ui_motion", "motion"):
        shutil.copy(src / f"effects/{name}.blood", out / f"cell_effects_{name}.blood")
    for name in ("types", "tree", "style", "flex", "diff", "icon", "classes"):
        shutil.copy(src / f"core/{name}.blood", out / f"cell_core_{name}.blood")
    shutil.copy(CELL_ANDROID / "blood" / "jni.blood", out / "jni.blood")
    ns = None
    for f in sorted(pkg.rglob("*.blood")):
        if f.name == "package.blood" or any(part.startswith(".") for part in f.relative_to(pkg).parts):
            continue
        text = f.read_text(encoding="utf-8")
        ns = ns or (re.search(r"^namespace\s+(\S+)", text, re.M) or [None, None])[1]
        text = _strip_main(text)
        if re.search(rf"pub struct {app_type}\b", text) and not re.search(rf"@derive\([^)]*std\.Json[^)]*\)\s*pub struct {app_type}\b", text):
            text = re.sub(rf"pub struct {app_type}\b", f"@derive(std.Json) pub struct {app_type}", text, count=1)
        (out / f"app_{f.stem}.blood").write_text(text, encoding="utf-8")
    ns = ns or "app"
    (out / "bridge.blood").write_text(BRIDGE.replace("namespace NS", f"namespace {ns}") + "\n"
                                      + APP_STEP.replace("T {}", f"{app_type} {{}}").replace("state: T ", f"state: {app_type} ")
                                      + "\n" + _FRAMES, encoding="utf-8")
    (out / "package.blood").write_text(
        f'Package {{\n    name: "{ns}_android"\n    version: "0.1.0"\n    src: "."\n'
        f'    deps: [Dep {{ name: "svg", source: .Blood }}]\n'
        f'    ffi: Ffi {{\n        symbols: ["Java_dev_bloodcell_Native_step", "@indirect"]\n    }}\n}}\n', encoding="utf-8")
    return {"dir": str(out), "root": f"{ns}.jni_step"}
