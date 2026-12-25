"""Bloodwork's language server for Blood: `blood lsp` (diagnostics, hover, go to definition) with completion added.

Blood's own server has no completion yet, so this proxy sits between the editor and it: every message passes
through, except `textDocument/completion`, which it answers from what it can read:

  frmMain.   the form's fields (gen/<form>.gen.blood: controls, <name>_visible, data, ...) and its methods
  ui.        every cell.Ui call (Bloodcell/src/app/ui*.blood) with its parameters
  e.         cell.Event's fields and tests (pressed, changed, chosen, ticked, ...)
  cell.       Bloodcell's public functions and types
  std.       std's namespaces and functions (the Blood checkout's std/)
  s. / x.    the fields of the struct the name was declared with (`mut s: Counter`, `let x = Point {...}`)
  otherwise  keywords, snippets and the names in the file and the project

  python3 blood_lsp_proxy.py <blood> [nice]     (Bloodwork starts it; blood_lang.lsp_config)
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

try:
    from .paths import bloodcell_home
except ImportError:          # run as a script: the editor's language-server command (blood_lang.lsp_config)
    from paths import bloodcell_home

CELL = bloodcell_home()
#: Blood's sources (its std library, for signatures): $BLOOD_SRC, else next to the installed toolchain.
BLOOD_SRC = Path(os.environ.get("BLOOD_SRC") or Path.home() / ".blood" / "src")

KEYWORDS = ["fn", "pub", "let", "mut", "move", "if", "else", "for", "in", "while", "loop", "break", "continue",
            "return", "match", "struct", "enum", "trait", "impl", "namespace", "const", "true", "false", "needs",
            "provide", "try", "catch", "fail", "fails", "defer", "test", "assert", "is", "priv", "shareable",
            "extern", "service", "Self", "Vec", "Map", "Option", "str", "bool", "u8", "u32", "u64", "i32", "i64",
            "f32", "f64"]
SNIPPETS = {
    "fn": "fn ${1:name}(${2}) {\n\t$0\n}",
    "if": "if ${1:cond} {\n\t$0\n}",
    "for": "for ${1:x} in ${2:items} {\n\t$0\n}",
    "match": "match ${1:value} {\n\t${2:.Some(x)} => ${3:x}\n\t_ => $0\n}",
    "struct": "pub struct ${1:Name} {\n\t${2:field}: ${3:i64} = ${4:0}\n}",
    "impl App": "impl cell.App for ${1:App} {\n\tfn view(s: Self, mut ui: cell.Ui) {\n\t\t$0\n\t}\n\tfn on(mut s: Self, e: cell.Event) {\n\t}\n}",
}
# completion item kinds (LSP)
K_METHOD, K_FUNCTION, K_FIELD, K_VAR, K_STRUCT, K_KEYWORD, K_SNIPPET, K_MODULE = 2, 3, 5, 6, 22, 14, 15, 9


# ---------------------------------------------------------------------------------------------- reading Blood
_FN = re.compile(r"^\s*pub fn ([A-Za-z_][\w.]*)\s*(<[^>]*>)?\s*\(([^)]*)\)\s*(->\s*[^{=]+?)?\s*(needs|fails|\{|=|$)", re.M)
_STRUCT = re.compile(r"^\s*(?:@derive\([^)]*\)\s*)?(?:pub )?struct (\w+)(?:<[^>]*>)?\s*\{(.*?)^\}", re.M | re.S)
_FIELD = re.compile(r"^\s*(?:priv\s+)?(\w+)\s*:\s*([^=\n]+?)\s*(?:=.*)?$", re.M)


def read(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8")
    except OSError:
        return ""


def doc_before(text: str, pos: int) -> str:
    """The /// comment lines just above position pos."""
    lines = text[:pos].splitlines()
    out = []
    for ln in reversed(lines[:-1] if lines and not lines[-1].strip() else lines):
        s = ln.strip()
        if s.startswith("///"):
            out.append(s[3:].strip())
        elif s.startswith("@"):
            continue
        else:
            break
    return "\n".join(reversed(out))


class Index:
    """What completion knows: refreshed from the files when they change (cheap: mtime checks)."""

    def __init__(self):
        self.root: Path | None = None
        self._cache: dict[Path, tuple[float, list]] = {}

    def files(self, folder: Path, pattern="*.blood", recursive=True):
        if not folder.is_dir():
            return []
        it = folder.rglob(pattern) if recursive else folder.glob(pattern)
        return [p for p in it if "/." not in str(p.relative_to(folder)) and not p.name.endswith("_tests.blood")]

    def fns(self, files) -> list[dict]:
        """Every `pub fn A.b(...)` in files: {"owner": "A", "name": "b", "params": ..., "ret": ..., "doc": ...}."""
        out = []
        for f in files:
            try:
                mt = f.stat().st_mtime
            except OSError:
                continue
            hit = self._cache.get(f)
            if hit and hit[0] == mt:
                out += hit[1]
                continue
            text = read(f)
            items = []
            for m in _FN.finditer(text):
                full, params, ret = m.group(1), m.group(3).strip(), (m.group(4) or "").replace("->", "").strip()
                owner, _, name = full.rpartition(".")
                items.append({"owner": owner, "name": name, "params": params, "ret": ret,
                              "doc": doc_before(text, m.start())})
            self._cache[f] = (mt, items)
            out += items
        return out

    def structs(self, files) -> dict[str, list[tuple[str, str]]]:
        out = {}
        for f in files:
            for m in _STRUCT.finditer(read(f)):
                fields = [(fm.group(1), fm.group(2).strip()) for fm in _FIELD.finditer(m.group(2))
                          if not fm.group(0).strip().startswith("//")]
                out[m.group(1)] = fields
        return out

    # --- the sets completion draws on
    def cell_files(self):
        return self.files(CELL / "src")

    def project_files(self):
        return self.files(self.root) if self.root else []


IDX = Index()


def item(label, kind, detail="", doc="", insert=None, snippet=False):
    it = {"label": label, "kind": kind}
    if detail:
        it["detail"] = detail
    if doc:
        it["documentation"] = {"kind": "markdown", "value": doc}
    if insert is not None:
        it["insertText"] = insert
        if snippet:
            it["insertTextFormat"] = 2
    return it


def call_insert(name: str, params: str) -> tuple[str, bool]:
    """name(${1:a}, ${2:b}) from "mut u: Ui, key: str, ..." (the receiver dropped)."""
    ps = [p.strip() for p in re.split(r",(?![^<]*>)", params) if p.strip()]
    if ps and re.match(r"(mut\s+)?\w+\s*:\s*(Ui|cell\.Ui|FormOps|Event|Tree|Self|\w+)\b", ps[0]) and len(ps) and \
            ps[0].split(":")[0].replace("mut", "").strip() in ("u", "o", "e", "t", "s", "f", "ui", "self"):
        ps = ps[1:]
    args = [re.sub(r"^(mut\s+|move\s+)", "", p).split(":")[0].strip() for p in ps]
    if not args:
        return f"{name}()", False
    return name + "(" + ", ".join(f"${{{i + 1}:{a}}}" for i, a in enumerate(args)) + ")", True


def methods_of(owner: str, files) -> list[dict]:
    out = []
    for f in IDX.fns(files):
        if f["owner"].split(".")[-1] == owner:
            ins, snip = call_insert(f["name"], f["params"])
            out.append(item(f["name"], K_METHOD, f"({f['params']})" + (f" -> {f['ret']}" if f["ret"] else ""),
                            f["doc"], ins, snip))
    return out


def form_items() -> list[dict]:
    """frmMain.: the generated form struct's fields and the form's methods, plus your data struct."""
    if not IDX.root:
        return []
    gen = IDX.files(IDX.root / "gen")
    structs = IDX.structs(gen + IDX.files(IDX.root, recursive=False))
    out = []
    forms = [n for n in structs if not n.endswith("Data") and any(f[0] == "closed" for f in structs[n])]
    for name in forms:
        for fname, ftype in structs[name]:
            out.append(item(fname, K_FIELD, ftype, f"{name}.{fname}"))
        out += methods_of(name, gen)
    return out


def struct_fields(type_name: str) -> list[dict]:
    files = IDX.project_files() + IDX.cell_files()
    fields = IDX.structs(files).get(type_name.split(".")[-1].split("<")[0], [])
    out = [item(f, K_FIELD, t) for f, t in fields]
    out += methods_of(type_name.split(".")[-1].split("<")[0], files)
    return out


def type_of(var: str, text: str) -> str | None:
    """The declared type of `var` in the file: a parameter `var: T`, or `let var = T {`, or `let var: T`."""
    for pat in (rf"\b(?:mut\s+|move\s+)?{re.escape(var)}\s*:\s*([\w.]+)", rf"\blet\s+{re.escape(var)}\s*=\s*([\w.]+)\s*\{{"):
        m = re.search(pat, text)
        if m:
            t = m.group(1)
            return "Self" if t == "Self" else t
    return None


def self_type(text: str) -> str | None:
    m = re.search(r"impl\s+[\w.]+\s+for\s+(\w+)", text)
    return m.group(1) if m else None


def completions(text: str, line: int, col: int) -> list[dict]:
    lines = text.splitlines()
    cur = lines[line][:col] if line < len(lines) else ""
    m = re.search(r"([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*)\.(\w*)$", cur)
    if m:
        chain = m.group(1)
        last = chain.split(".")[-1]
        if chain == "cell":
            out = [item(f["name"], K_FUNCTION, f"({f['params']})", f["doc"], *call_insert(f["name"], f["params"]))
                   for f in IDX.fns(IDX.cell_files()) if f["owner"] in ("", "cell")]
            out += [item(s, K_STRUCT, "struct") for s in IDX.structs(IDX.cell_files())]
            out += [item("App", K_STRUCT, "trait: view + on")]
            return out
        if chain.startswith("std"):
            prefix = chain + "."
            seen, out = set(), []
            for f in IDX.fns(IDX.files(BLOOD_SRC / "std")):
                full = (f["owner"] + "." if f["owner"] else "") + f["name"]
                if full.startswith(prefix):
                    rest = full[len(prefix):]
                    head = rest.split(".")[0]
                    if head in seen:
                        continue
                    seen.add(head)
                    if "." in rest:
                        out.append(item(head, K_MODULE, "namespace"))
                    else:
                        out.append(item(head, K_FUNCTION, f"({f['params']})", f["doc"], *call_insert(head, f["params"])))
            return out
        if last.startswith("frm") or type_of(last, text) in ("MainForm",) or (type_of(last, text) or "").endswith("Form"):
            return form_items()
        t = type_of(last, text)
        if t == "Self":
            t = self_type(text)
        if t in ("cell.Ui", "Ui") or last == "ui":
            return methods_of("Ui", IDX.cell_files())
        if t in ("cell.Event", "Event") or last == "e":
            return struct_fields("Event")
        if t:
            return struct_fields(t)
        return []
    # no dot: keywords, snippets, names in the file and the project's functions
    out = [item(k, K_KEYWORD) for k in KEYWORDS]
    out += [item(k, K_SNIPPET, "snippet", insert=v, snippet=True) for k, v in SNIPPETS.items()]
    words = set(re.findall(r"\b[A-Za-z_]\w{2,}\b", text)) - set(KEYWORDS)
    out += [item(w, K_VAR) for w in sorted(words)]
    for f in IDX.fns(IDX.project_files()):
        if not f["owner"]:
            out.append(item(f["name"], K_FUNCTION, f"({f['params']})", f["doc"], *call_insert(f["name"], f["params"])))
    out.append(item("frmMain", K_VAR, "the form (in handlers)"))
    out.append(item("cell", K_MODULE, "Bloodcell"))
    out.append(item("std", K_MODULE, "Blood's standard library"))
    return out


# ---------------------------------------------------------------------------------------------- the proxy
def read_msg(stream):
    headers = {}
    while True:
        line = stream.readline()
        if not line:
            return None
        line = line.decode("ascii", "replace").strip()
        if not line:
            break
        k, _, v = line.partition(":")
        headers[k.strip().lower()] = v.strip()
    n = int(headers.get("content-length", "0"))
    body = stream.read(n) if n else b""
    return json.loads(body.decode("utf-8")) if body else None


def write_msg(stream, msg, lock):
    data = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    with lock:
        stream.write(f"Content-Length: {len(data)}\r\n\r\n".encode("ascii") + data)
        stream.flush()


def main() -> None:
    blood = sys.argv[1] if len(sys.argv) > 1 else "blood"
    cmd = ([sys.argv[2], "-n", "10"] if len(sys.argv) > 2 else []) + [blood, "lsp"]
    child = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    out, lock = sys.stdout.buffer, threading.Lock()
    docs: dict[str, str] = {}
    init_ids = set()

    def from_server():
        while True:
            msg = read_msg(child.stdout)
            if msg is None:
                break
            if msg.get("id") in init_ids and "result" in msg:
                caps = msg["result"].setdefault("capabilities", {})
                caps["completionProvider"] = {"triggerCharacters": ["."], "resolveProvider": False}
                caps["textDocumentSync"] = 1      # full text on every change: the proxy keeps each document
            write_msg(out, msg, lock)
        os._exit(0)
    threading.Thread(target=from_server, daemon=True).start()

    while True:
        msg = read_msg(sys.stdin.buffer)
        if msg is None:
            break
        method = msg.get("method")
        if method == "initialize":
            init_ids.add(msg.get("id"))
            p = msg.get("params") or {}
            uri = p.get("rootUri") or ""
            if uri.startswith("file://"):
                IDX.root = Path(uri[7:])
            elif p.get("rootPath"):
                IDX.root = Path(p["rootPath"])
        elif method == "textDocument/didOpen":
            d = msg["params"]["textDocument"]
            docs[d["uri"]] = d.get("text", "")
            _root_from(d["uri"])
        elif method == "textDocument/didChange":
            ch = msg["params"].get("contentChanges") or []
            if ch and "range" not in ch[-1]:
                docs[msg["params"]["textDocument"]["uri"]] = ch[-1].get("text", "")
        elif method == "textDocument/completion":
            p = msg["params"]
            uri = p["textDocument"]["uri"]
            text = docs.get(uri) or (read(Path(uri[7:])) if uri.startswith("file://") else "")
            try:
                items = completions(text, p["position"]["line"], p["position"]["character"])
            except Exception as exc:  # noqa: BLE001 - completion must never take the server down
                print("bloodwork lsp: completion:", exc, file=sys.stderr)
                items = []
            write_msg(out, {"jsonrpc": "2.0", "id": msg["id"], "result": {"isIncomplete": False, "items": items}}, lock)
            continue
        write_msg(child.stdin, msg, threading.Lock())
    child.terminate()


def _root_from(uri: str) -> None:
    """The project: the nearest folder with package.blood above an opened file."""
    if not uri.startswith("file://"):
        return
    for d in Path(uri[7:]).parents:
        if (d / "package.blood").is_file():
            IDX.root = d
            return


if __name__ == "__main__":
    main()
