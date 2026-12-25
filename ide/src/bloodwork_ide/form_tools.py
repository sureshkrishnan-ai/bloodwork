"""Form tools for agents: find controls, show a form compactly,
check a form against the palette, and apply small edits.

``bloodcli.form_write`` writes whatever it is given; this module is the gate in front of it for
agents: unknown types, unknown properties, wrong value types, duplicate or invalid names and unknown
events are refused with a message the agent can act on. Text output stays short on purpose (it goes
into a model's context).
"""

from __future__ import annotations

import copy
import re

from .design_model import Palette, plain_type, registry_type, valid_ident

KIND_OF = {"Tui": "tui"}
# TUI forms' own events (bw_tui::FORM_EVENTS beyond the GUI form's): a background job reported.
TUI_FORM_EVENTS = ("on_job",)


# =========================================================================== palette lookups
def find_controls(pal: Palette, words: str, kind: str = "forms", limit: int = 25, classic: bool = False) -> list[str]:
    """One line per matching control: type, page, default size, default event. Every word must match
    the type, page or a property name; current controls come before classic ones."""
    terms = [w.lower() for w in words.split() if w]
    hits = []
    for c in pal.for_kind(kind):
        if c.get("classic") and not classic:
            continue
        hay = " ".join([c["type"], c.get("page") or "", *(p["name"] for p in c.get("properties", []))]).lower()
        if all(t in hay for t in terms):
            in_name = sum(t in c["type"].lower() for t in terms)
            hits.append((-in_name, c["type"].startswith("Flat"), c["type"], c))
    hits.sort(key=lambda h: h[:3])
    out = []
    for *_k, c in hits[:limit]:
        w, h = c.get("default_size") or (0, 0)
        tag = "" if c.get("visual", True) else " (component)"
        ev = f" · default event {c['default_event']}" if c.get("default_event") else ""
        page = f"page {c['page']}, " if c.get("page") else ""
        out.append(f"{plain_type(c['type'])}{tag} — {page}{w}×{h}{ev}")
    if len(hits) > limit:
        out.append(f"… {len(hits) - limit} more; add a word to narrow it")
    return out


def describe_control(pal: Palette, type_name: str) -> str:
    type_name = registry_type(type_name)
    c = pal.meta(type_name)
    if not c:
        near = [t for t in pal.controls if type_name.lower() in t.lower()][:8]
        raise ValueError(f"no control '{type_name}'" + (f"; did you mean {', '.join(near)}?" if near else ""))
    lines = [f"{plain_type(c['type'])} — " + (f"page {c['page']}, " if c.get("page") else "") + "default size "
             f"{tuple(c.get('default_size') or ())}, {'container' if c.get('container') else 'not a container'}"
             f"{'' if c.get('visual', True) else ', component (goes in components)'}"]
    lines.append("properties:")
    for p in c.get("properties", []):
        if p.get("common"):
            continue
        extra = f" ∈ {{{', '.join(map(str, p['choices']))}}}" if p.get("choices") else ""
        default = f" = {p['default']!r}" if p.get("default") not in (None, "", [], {}) else ""
        doc = f"  — {p['doc']}" if p.get("doc") else ""
        lines.append(f"  {p['name']}: {p.get('type')}{extra}{default}{doc}")
    lines.append("events:")
    for e in c.get("events", []):
        if not e.get("common"):
            lines.append(f"  {e['name']}{' (default)' if e.get('default') else ''}  — {e.get('doc', '')}".rstrip(" —"))
    common = [p["name"] for p in c.get("properties", []) if p.get("common")]
    if common:
        lines.append(f"common properties: {', '.join(common)}")
    return "\n".join(lines)


# =========================================================================== show
def _walk(nodes, depth=0, parent=None):
    for n in nodes or []:
        yield n, depth, parent
        yield from _walk(n.get("children"), depth + 1, n)


def show_form(doc: dict) -> str:
    """The form in a few lines per control: name, type, bounds, set properties, events."""
    w, h = doc.get("size", [0, 0])
    lines = [f"form {doc.get('name')} \"{doc.get('caption', '')}\" {w}×{h}"]
    if doc.get("events"):
        lines.append("  events: " + ", ".join(f"{k}→{v}" for k, v in doc["events"].items()))
    for n, depth, _p in _walk(doc.get("children")):
        b = n.get("bounds") or [0, 0, 0, 0]
        props = ", ".join(f"{k}={_short(v)}" for k, v in (n.get("props") or {}).items())
        evs = ", ".join(f"{k}→{v}" for k, v in (n.get("events") or {}).items())
        lines.append("  " * (depth + 1) + f"{n['name']}: {plain_type(n['type'])} @{b[0]},{b[1]} {b[2]}×{b[3]}"
                     + (f" [{props}]" if props else "") + (f" {{{evs}}}" if evs else ""))
    for c, depth, _p in _walk(doc.get("components")):
        props = ", ".join(f"{k}={_short(v)}" for k, v in (c.get("props") or {}).items())
        lines.append("  " * (depth + 1) + f"{c['name']}: {plain_type(c['type'])} (component)" + (f" [{props}]" if props else ""))
    return "\n".join(lines)


def _short(v, n: int = 60) -> str:
    s = v if isinstance(v, str) else repr(v) if not isinstance(v, (list, dict)) else __import__("json").dumps(v)
    s = s.replace("\n", "⏎")
    return (s[:n] + "…") if len(s) > n else s


# =========================================================================== check
def _value_ok(p: dict, v) -> str | None:
    t = p.get("type")
    if t == "bool" and not isinstance(v, bool):
        return "true or false"
    if t == "int" and (isinstance(v, bool) or not isinstance(v, int)):
        return "a whole number"
    if t == "float" and (isinstance(v, bool) or not isinstance(v, (int, float))):
        return "a number"
    if t == "enum" and p.get("choices") and v not in p["choices"]:
        return "one of " + ", ".join(map(str, p["choices"]))
    if t in ("text", "color") and not isinstance(v, str):
        return "text"
    return None


def check_form(doc: dict, pal: Palette, only: set[str] | None = None, kind: str | None = None) -> list[str]:
    """Problems that would make the form wrong; ``only``: check just these control names (an edit); ``kind``: the
    project's, else the form's own."""
    kind = kind or KIND_OF.get(doc.get("kind"), "forms")
    problems = []
    if not valid_ident(str(doc.get("name", ""))):
        problems.append(f"form name '{doc.get('name')}' is not a valid identifier")
    form_events = {e["name"] for e in pal.form_events}
    if kind == "tui":
        form_events |= set(TUI_FORM_EVENTS)
    for ev, handler in (doc.get("events") or {}).items():
        if ev not in form_events:
            problems.append(f"form has no event '{ev}' (it has: {', '.join(sorted(form_events))})")
        if not valid_ident(str(handler)):
            problems.append(f"form event {ev}: handler '{handler}' is not a valid identifier")
    seen: dict[str, int] = {}
    nodes = [(n, False) for n, _d, _p in _walk(doc.get("children"))] + \
            [(c, True) for c, _d, _p in _walk(doc.get("components"))]
    for n, _ in nodes:
        seen[n.get("name", "")] = seen.get(n.get("name", ""), 0) + 1
    for n, is_comp in nodes:
        name, type_ = n.get("name", ""), n.get("type", "")
        if seen.get(name, 0) > 1 and (only is None or name in only):
            problems.append(f"'{name}': the name is used {seen[name]} times")
            seen[name] = 0       # once
        if only is not None and name not in only:
            continue
        where = f"'{name}' ({type_})"
        if not valid_ident(name):
            problems.append(f"{where}: the name is not a valid identifier (letters, digits, _)")
        meta = pal.meta(type_)
        if meta is None:
            near = [t for t in pal.controls if type_.lower()[3:] and type_.lower()[3:] in t.lower()][:6]
            problems.append(f"{where}: no such control" + (f"; did you mean {', '.join(near)}?" if near else
                                                          "; find one with: bloodwork controls --find <words>"))
            continue
        if kind not in meta.get("kinds", ["forms"]):
            problems.append(f"{where}: not available on {kind} forms")
        if is_comp and meta.get("visual", True):
            problems.append(f"{where}: a visual control goes in children, not components")
        props = {p["name"]: p for p in meta.get("properties", [])}
        for k, v in (n.get("props") or {}).items():
            if k not in props:
                problems.append(f"{where}: no property '{k}' (see: bloodwork control {type_})")
            elif (why := _value_ok(props[k], v)):
                problems.append(f"{where}: {k} must be {why}, not {v!r}")
        events = {e["name"] for e in meta.get("events", [])}
        for ev, handler in (n.get("events") or {}).items():
            if ev not in events:
                problems.append(f"{where}: no event '{ev}' (it has: {', '.join(sorted(events)) or 'none'})")
            if not valid_ident(str(handler)):
                problems.append(f"{where}: handler '{handler}' is not a valid identifier")
        if not is_comp:
            b = n.get("bounds")
            if not (isinstance(b, list) and len(b) == 4 and all(isinstance(x, int) for x in b)):
                problems.append(f"{where}: bounds must be [x, y, width, height] in whole pixels")
            elif b[2] < 0 or b[3] < 0:
                problems.append(f"{where}: width and height cannot be negative")
        holds = meta.get("container") or meta.get("menu") or meta.get("page_type") or pal.is_menu_item(type_)
        if n.get("children") and not holds:
            problems.append(f"{where}: is not a container, it cannot hold controls")
    return problems


# =========================================================================== edit
def _find(nodes, name):
    for n, _d, parent in _walk(nodes):
        if n.get("name") == name:
            return n, parent
    return None, None


def apply_edits(doc: dict, ops: list[dict], pal: Palette) -> tuple[dict, set[str]]:
    """Applies edit ops to a copy of the form; returns (new doc, names touched). Ops:

    ``{"op": "add", "type": T, "name": N, "bounds": [x,y,w,h], "props": {}, "events": {}, "parent": P,
    "after": M}`` (bounds default to the type's size at 0,0; components need no bounds),
    ``{"op": "set", "name": N, "props": {}, "bounds": [...], "events": {}, "unset": [prop, ...]}``,
    ``{"op": "rename", "name": N, "to": M}``, ``{"op": "remove", "name": N}``,
    ``{"op": "form", "caption": .., "size": [w,h], "events": {}, "presentation": "Window|Page|Sheet|Dialog",
    "window": {"border_style": .., "min_width": ..}}``.
    """
    doc = copy.deepcopy(doc)
    touched: set[str] = set()
    for i, op in enumerate(ops, 1):
        kind = op.get("op")
        name = op.get("name", "")
        if kind == "form":
            for k in ("caption", "size"):
                if k in op:
                    doc[k] = op[k]
            if "presentation" in op:
                if op["presentation"] not in ("Window", "Page", "Sheet", "Dialog"):
                    raise ValueError(f"op {i}: presentation is Window, Page, Sheet or Dialog")
                if op["presentation"] == "Window":
                    doc.pop("presentation", None)
                else:
                    doc["presentation"] = op["presentation"]
            if op.get("window"):
                doc["window"] = {**(doc.get("window") or {}), **op["window"]}
            doc.setdefault("events", {}).update(op.get("events") or {})
            continue
        if kind == "add":
            t = registry_type(op.get("type", ""))   # agents write plain names (Button)
            meta = pal.meta(t)
            if meta is None:
                raise ValueError(f"op {i}: no control '{op.get('type')}'; find one with: bloodwork controls --find <words>")
            node = {"type": t, "name": name, "props": dict(op.get("props") or {})}
            if op.get("events"):
                node["events"] = dict(op["events"])
            visual = meta.get("visual", True)
            if visual:
                w, h = meta.get("default_size") or (120, 32)
                node["bounds"] = list(op.get("bounds") or [0, 0, w, h])
                node["anchors"] = list(op.get("anchors") or ["Left", "Top"])
            key = "children" if visual else "components"
            siblings = doc.setdefault(key, [])
            if op.get("parent"):
                parent, _ = _find(doc.get(key), op["parent"])
                if parent is None:
                    raise ValueError(f"op {i}: no control '{op['parent']}' to put '{name}' in")
                siblings = parent.setdefault("children", [])
            at = len(siblings)
            if op.get("after"):
                at = next((j + 1 for j, s in enumerate(siblings) if s.get("name") == op["after"]), at)
            siblings.insert(at, node)
            touched.add(name)
            continue
        node, parent = _find(doc.get("children"), name)
        container = (parent or doc).get("children") if node else None
        if node is None:
            node, parent = _find(doc.get("components"), name)
            # A nested component (a menu item in a menu) is in its parent's children.
            container = (parent.get("children") if parent else doc.get("components")) if node else None
        if node is None:
            raise ValueError(f"op {i}: no control '{name}' on the form")
        if kind == "set":
            node.setdefault("props", {}).update(op.get("props") or {})
            for k in op.get("unset") or []:
                node["props"].pop(k, None)
            if "bounds" in op:
                node["bounds"] = list(op["bounds"])
            if "anchors" in op:
                node["anchors"] = list(op["anchors"])
            if op.get("events"):
                node.setdefault("events", {}).update(op["events"])
            touched.add(name)
        elif kind == "rename":
            node["name"] = op["to"]
            touched.add(op["to"])
        elif kind == "remove":
            container.remove(node)
        else:
            raise ValueError(f"op {i}: unknown op '{kind}' (add, set, rename, remove, form)")
    return doc, touched


def suggest_name(pal: Palette, doc: dict, type_name: str) -> str:
    prefix = (pal.meta(type_name) or {}).get("name_prefix") or re.sub(r"\W", "", type_name.lower())
    names = {n.get("name") for n, _d, _p in _walk(doc.get("children"))} | \
            {c.get("name") for c, _d, _p in _walk(doc.get("components"))}
    i = 1
    while f"{prefix}{i}" in names:
        i += 1
    return f"{prefix}{i}"
