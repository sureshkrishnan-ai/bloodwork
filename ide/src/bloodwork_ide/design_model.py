"""The designer's document: a Bloodwork ``.form`` / ``.tui`` as JSON (bloodcli.form_json).

The JSON shape::

    {"name": "MainForm", "caption": "Form1", "size": [400, 300], "kind": "Tui"?,
     "children": [{"type": "Button", "name": "btn1", "bounds": [x, y, w, h],
                   "anchors": ["Left", "Top"], "props": {"caption": "Button1"},
                   "events": {"on_click": "btn1_click"}?, "children": [...]?}],
     "components": [{"type": "Timer", "name": "timer1", "props": {}, "events"?: {}, "children"?: []}]?,
     "events": {"on_create": "form_create"}?}

Bounds are relative to the parent control (the form for top-level controls). Saving goes through
``bloodcli.form_write`` (which also regenerates the form's Blood code). Undo/redo keep whole-document
snapshots (forms are small); one drag or one Inspector edit is one step.

No Qt here: the designer canvas and the Inspector listen with :meth:`DesignSession.subscribe`.
"""

from __future__ import annotations

import copy
import json
import re
import unicodedata
from pathlib import Path

from . import bloodcli

GRID = 8
#: Created with two pages, as in Lazarus.
PAGE_CONTROLS = {"TuiTabs": "TuiTabSheet"}
#: Captions follow the type (Button1, Label1) for these.
CAPTION_TYPES: set[str] = set()
CLIPBOARD_MIME = "application/x-bloodwork-controls"


#: registry type -> the name form files and code use, and back (filled from the palette's "plain")
PLAIN_NAMES: dict[str, str] = {}
REGISTRY_NAMES: dict[str, str] = {}


def registry_type(name: str) -> str:
    """The registry's type for a plain name an agent or a user wrote (the palette's ``plain`` names)."""
    return REGISTRY_NAMES.get(name, name)


def plain_type(type_name: str) -> str:
    """What the IDE shows for a control type, as form files and code name it: TUI controls are shown without their
    family prefix (``TuiButton`` -> ``Button``)."""
    if type_name in PLAIN_NAMES:
        return PLAIN_NAMES[type_name]
    for pre in ("Tui",):
        if type_name.startswith(pre) and len(type_name) > len(pre) and type_name[len(pre)].isupper():
            return type_name[len(pre):]
    return type_name


def plain_prefix(type_name: str, prefix: str) -> str:
    """A new control's name stem (kept as the palette gives it)."""
    return prefix


def snap(v: int, grid: int = GRID) -> int:
    return int(round(v / grid)) * grid


def valid_ident(name: str) -> bool:
    """An identifier (any script: btn_保存, lbl_பெயர்): XID_Start or _ first, then XID_Continue."""
    if not name or name == "_":
        return False

    def start(c):
        return c == "_" or unicodedata.category(c) in ("Lu", "Ll", "Lt", "Lm", "Lo", "Nl")

    def cont(c):
        return start(c) or unicodedata.category(c) in ("Mn", "Mc", "Nd", "Pc")
    return start(name[0]) and all(cont(c) for c in name[1:])


RUST_KEYWORDS = set("as break const continue crate else enum extern false fn for if impl in let loop match mod "
                    "move mut pub ref return self Self static struct super trait true type unsafe use where "
                    "while async await dyn abstract become box do final macro override priv typeof unsized "
                    "virtual yield try gen".split())


class Palette:
    """The palette JSON (``bloodcli.palette``) with lookups."""

    def __init__(self, data: dict):
        self.data = data
        self.controls = {c["type"]: c for c in data.get("controls", [])}
        # what form files and code call each type (`Button` for ElyButton), both ways
        for c in data.get("controls", []):
            if c.get("plain") and c["plain"] != c["type"]:
                PLAIN_NAMES[c["type"]] = c["plain"]
                REGISTRY_NAMES[c["plain"]] = c["type"]
        self.pages = data.get("pages", [])
        self.form_events = data.get("form_events", [])
        self.tui_cell = tuple(data.get("tui_cell", [10, 20]))
        self.menu_bar_h = int(data.get("menu_bar_h", 28))

    @classmethod
    def load(cls, kind: str | None = None) -> "Palette":
        return cls(bloodcli.palette(kind))

    def meta(self, type_name: str) -> dict | None:
        return self.controls.get(type_name)

    def for_kind(self, kind: str) -> list[dict]:
        return [c for c in self.controls.values() if kind in c.get("kinds", [])]

    def pages_for(self, kind: str) -> list[dict]:
        out = []
        for p in self.pages:
            types = [t for t in p["types"] if kind in (self.controls.get(t, {}).get("kinds") or [])]
            if types:
                out.append({"name": p["name"], "types": types, "unported": p.get("unported", [])})
        return out

    def prop_meta(self, type_name: str, prop: str) -> dict | None:
        m = self.meta(type_name)
        if not m:
            return None
        return next((p for p in m["properties"] if p["name"] == prop), None)

    def page_type(self, type_name: str) -> str | None:
        """The page type a page control holds (``TuiTabs`` -> ``TuiTabSheet``): ``page_type`` in the palette
        JSON, else the built-in table."""
        return (self.meta(type_name) or {}).get("page_type") or PAGE_CONTROLS.get(type_name)

    def menu_role(self, type_name: str | None) -> str | None:
        """``bar`` (the form's menu bar: MainMenu), ``popup`` (PopupMenu) or None: ``menu`` in the palette JSON."""
        m = self.meta(type_name or "") or {}
        return m.get("menu") or None

    def menu_item_type(self, type_name: str | None) -> str:
        """The item type a menu (or a menu item's parent) holds: ``menu_item`` in the JSON."""
        m = self.meta(type_name or "") or {}
        if m.get("menu_item"):
            return m["menu_item"]
        # An item's own type is the item type of its menu.
        if any(c.get("menu_item") == type_name for c in self.controls.values()):
            return type_name
        return "MenuItem"

    def is_menu_item(self, type_name: str | None) -> bool:
        return bool(type_name) and (any(c.get("menu_item") == type_name for c in self.controls.values())
                                    or type_name == "MenuItem")

    def is_classic(self, type_name: str) -> bool:
        """A classic control: hidden on the palette unless "Show classic controls" is on."""
        return bool((self.meta(type_name) or {}).get("classic"))

    def icon_names(self, icon_set: str | None) -> list[str]:
        """Names for an icon picker: a named set from the palette JSON, or Bloodwork's built-in icons."""
        if icon_set:
            return list((self.data.get("icon_sets") or {}).get(icon_set, []))
        return list(self.data.get("icons", []))

    def is_container(self, type_name: str) -> bool:
        return bool((self.meta(type_name) or {}).get("container"))

    def is_visual(self, type_name: str) -> bool:
        return bool((self.meta(type_name) or {"visual": True}).get("visual", True))


class DesignSession:
    """One open form: document, selection, undo/redo, save."""

    def __init__(self, doc: dict, path: str | Path | None = None, palette: Palette | None = None):
        self.doc = doc
        self.path = Path(path) if path else None
        self.palette = palette
        self.selection: list[str] = []
        self._undo: list[tuple[str, str]] = []
        self._redo: list[tuple[str, str]] = []
        self._saved = self._snapshot()
        self._live: str | None = None
        self._listeners: list = []
        #: Placed rectangles from the last preview render: name -> {"rect", "visible", "container", "fills"}.
        self.placed: dict[str, dict] = {}
        self.placed_order: list[str] = []
        # E5: dataset component -> the columns it has right now (from the last render: a connected
        # SqlQuery's real columns, also for ``select *``), for the Inspector's ``field`` pickers.
        self.live_columns: dict[str, list[str]] = {}
        #: Overlays (sheets, dialogs, drawers) the designer draws open while their ``open`` stays as
        #: saved ("shown when the app starts"): IDE session state only, never written to the form.
        self.design_shown: set[str] = set()

    # ------------------------------------------------------------------ io
    @classmethod
    def open(cls, path: str | Path, palette: Palette | None = None) -> "DesignSession":
        return cls(bloodcli.form_json(path), path, palette)

    def reload_from_disk(self) -> None:
        """Re-reads the form file (another program wrote it). Undo history is kept as one step back
        to the version before the reload."""
        if self.path is None:
            return
        doc = bloodcli.form_json(self.path)
        if json.dumps(doc, sort_keys=True, ensure_ascii=False) == self._snapshot():
            return                                 # our own save, or no real change
        before = self._snapshot()
        self.doc = doc
        self._commit("Reload from disk", before)
        self._saved = self._snapshot()
        self._prune_selection()
        self._emit("doc")

    def unknown_types(self) -> list[str]:
        """Types in this form that the palette does not know: a palette older
        than the form. Its codegen would name them ``bw_controls::`` (G8)."""
        if self.palette is None or self.kind == "tui":
            return []
        types = {n.get("type", "") for n, _ in self.walk()} | {c.get("type", "") for c, _ in self.walk_components()}
        return sorted(t for t in types if t and self.palette.meta(t) is None)

    def save(self, generate: bool = True) -> dict:
        if self.path is None:
            raise ValueError("this form has no file yet")
        unknown = self.unknown_types() if generate else []
        if unknown:
            raise RuntimeError(
                f"This version of Bloodwork does not know {', '.join(unknown)}: the form was made with a newer one. "
                "Nothing was saved; update Bloodwork, or remove those controls, and save again.")
        report = bloodcli.form_write(self.path, self.doc, generate=generate)
        self._saved = self._snapshot()
        self._emit("saved")
        return report

    @property
    def kind(self) -> str:
        if self.doc.get("kind") == "Tui":
            return "tui"
        return "forms"

    @property
    def dirty(self) -> bool:
        return self._snapshot() != self._saved

    @property
    def files(self) -> dict[str, Path]:
        """``x.form`` -> ``gen/x.gen.blood`` and ``x.blood``."""
        if self.path is None:
            return {}
        stem = self.path.name.rsplit(".", 1)[0]
        return {"form": self.path, "gen_rs": self.path.parent / "gen" / f"{stem}.gen.blood",
                "rs": self.path.with_name(f"{stem}.blood")}

    def project_dir(self) -> Path | None:
        if self.path is None:
            return None
        for d in self.path.resolve().parents:
            if (d / "package.blood").is_file():
                return d
        return None

    # ------------------------------------------------------------------ observers
    def subscribe(self, fn) -> None:
        """``fn(what)``: "doc" (document changed), "selection", "saved"."""
        self._listeners.append(fn)

    def _emit(self, what: str) -> None:
        for fn in list(self._listeners):
            fn(what)

    # ------------------------------------------------------------------ undo
    def _snapshot(self) -> str:
        return json.dumps(self.doc, sort_keys=True, ensure_ascii=False)

    def _commit(self, label: str, before: str) -> None:
        if self._snapshot() == before:
            return
        self._undo.append((label, before))
        del self._undo[:-200]
        self._redo.clear()
        self._prune_selection()
        self._emit("doc")

    def transaction(self, label: str):
        session = self

        class _Tx:
            def __enter__(self_):
                self_.before = session._snapshot()
                return session

            def __exit__(self_, et, ev, tb):
                if et is not None:
                    session.doc = json.loads(self_.before)
                    return False
                session._commit(label, self_.before)
                return False
        return _Tx()

    def begin_live(self, label: str) -> None:
        """Start a drag: mouse moves change the doc without undo steps; :meth:`end_live` makes one."""
        self._live = self._snapshot()
        self._live_label = label

    def end_live(self) -> bool:
        if self._live is None:
            return False
        before, self._live = self._live, None
        changed = self._snapshot() != before
        if changed:
            self._commit(self._live_label, before)
        return changed

    def can_undo(self) -> bool:
        return bool(self._undo)

    def can_redo(self) -> bool:
        return bool(self._redo)

    def undo(self) -> None:
        if not self._undo:
            return
        label, before = self._undo.pop()
        self._redo.append((label, self._snapshot()))
        self.doc = json.loads(before)
        self._prune_selection()
        self._emit("doc")

    def redo(self) -> None:
        if not self._redo:
            return
        label, after = self._redo.pop()
        self._undo.append((label, self._snapshot()))
        self.doc = json.loads(after)
        self._prune_selection()
        self._emit("doc")

    # ------------------------------------------------------------------ tree
    def walk(self, nodes: list | None = None, parent: dict | None = None):
        """(node, parent node or None) for every control, parents first."""
        for n in self.doc.get("children", []) if nodes is None else nodes:
            yield n, parent
            yield from self.walk(n.get("children", []), n)

    def walk_components(self, nodes: list | None = None, parent: dict | None = None):
        for c in self.doc.get("components", []) if nodes is None else nodes:
            yield c, parent
            yield from self.walk_components(c.get("children", []), c)

    def find(self, name: str) -> dict | None:
        for n, _ in self.walk():
            if n["name"] == name:
                return n
        for c, _ in self.walk_components():
            if c["name"] == name:
                return c
        return None

    def is_component(self, name: str) -> bool:
        return any(c["name"] == name for c, _ in self.walk_components())

    def parent_of(self, name: str) -> dict | None:
        for n, p in self.walk():
            if n["name"] == name:
                return p
        for c, p in self.walk_components():
            if c["name"] == name:
                return p
        return None

    def siblings_of(self, name: str) -> list:
        if self.is_component(name):
            p = self.parent_of(name)
            return self.doc.setdefault("components", []) if p is None else p.setdefault("children", [])
        p = self.parent_of(name)
        return self.doc.setdefault("children", []) if p is None else p.setdefault("children", [])

    def is_within(self, inner: str, outer: str) -> bool:
        cur = inner
        while cur is not None:
            if cur == outer:
                return True
            p = self.parent_of(cur)
            cur = p["name"] if p else None
        return False

    def names(self) -> set[str]:
        return {n["name"] for n, _ in self.walk()} | {c["name"] for c, _ in self.walk_components()}

    def unique_name(self, base: str, taken: set | None = None) -> str:
        """``btn1`` -> the first of btn1, btn2... not in use (bw_model::FormDoc::unique_name)."""
        used = self.names() | (taken or set())
        if base not in used:
            return base
        stem = base.rstrip("0123456789")
        i = 1
        while f"{stem}{i}" in used:
            i += 1
        return f"{stem}{i}"

    def type_of(self, name: str) -> str | None:
        n = self.find(name)
        return n.get("type") if n else None

    # ------------------------------------------------------------------ geometry
    def abs_rect(self, name: str) -> list[int] | None:
        """Form coordinates. A child the last render placed itself (arranged, filling its page)
        keeps that rectangle; a freely placed one follows its current bounds (live while dragging)."""
        p = self.placed.get(name)
        if p is not None and not p.get("free", True):
            return list(p["rect"])
        n = self.find(name)
        if not n or "bounds" not in n:
            return list(p["rect"]) if p else None
        x, y, w, h = n["bounds"]
        par = self.parent_of(name)
        if par is not None:
            o = self.client_origin(par["name"])
            if o is not None:
                return [o[0] + x, o[1] + y, w, h]
        return [x, y, w, h]

    def client_origin(self, name: str) -> list[int] | None:
        """Form coordinates of where a container's freely placed children count from: its
        rectangle's corner plus its ``client_inset`` (left, top) from the last render (a group
        box's caption, a card's header)."""
        r = self.abs_rect(name)
        if r is None:
            return None
        ins = (self.placed.get(name) or {}).get("inset") or [0, 0, 0, 0]
        return [r[0] + int(ins[0]), r[1] + int(ins[1])]

    def is_closed(self, name: str) -> bool:
        """The preview reports the control closed (an overlay as the app starts): listed in the tray."""
        return bool((self.placed.get(name) or {}).get("closed"))

    def control_at(self, x: int, y: int) -> str | None:
        """The topmost visible control under (x, y) in form coordinates."""
        for name in reversed(self.placed_order):
            p = self.placed[name]
            rx, ry, rw, rh = p["rect"]
            if p["visible"] and rx <= x < rx + rw and ry <= y < ry + rh:
                return name
        return None

    def container_at(self, x: int, y: int, exclude: set | None = None) -> str | None:
        """The innermost visible container that takes children under (x, y); None = the form."""
        exclude = exclude or set()
        for name in reversed(self.placed_order):
            p = self.placed[name]
            rx, ry, rw, rh = p["rect"]
            if not (p["visible"] and p["container"] and not p["fills"]):
                continue
            if not (rx <= x < rx + rw and ry <= y < ry + rh):
                continue
            if any(self.is_within(name, e) for e in exclude):
                continue
            return name
        return None

    def set_live_columns(self, datasets: dict | None) -> None:
        """The ``datasets`` of a render reply (E5): what each dataset component's columns are now."""
        self.live_columns = {str(k): [str(c) for c in v] for k, v in (datasets or {}).items() if isinstance(v, list)}

    def dataset_columns(self, name: str) -> list[str]:
        """The columns of dataset ``name``: what the form says (a MemDataSet's fields, a select
        list), then what the last render found (a connected query, ``select *`` included)."""
        from .prop_editors import component_fields
        out = component_fields(self.find, self.get_prop, name)
        return out + [c for c in self.live_columns.get(name, []) if c not in out]

    def set_placed(self, placed: list[dict]) -> None:
        """Rectangles from a render; marks which children sit where their bounds say (``free``)."""
        self.placed = {p["name"]: dict(p) for p in placed}
        self.placed_order = [p["name"] for p in placed]
        for name, p in self.placed.items():
            n = self.find(name)
            par = self.parent_of(name)
            if n is None or "bounds" not in n:
                p["free"] = False
                continue
            ox, oy = (0, 0)
            if par is not None and par["name"] in self.placed:
                pp = self.placed[par["name"]]
                ins = pp.get("inset") or [0, 0, 0, 0]
                ox, oy = pp["rect"][0] + int(ins[0]), pp["rect"][1] + int(ins[1])
            x, y, w, h = n["bounds"]
            p["free"] = list(p["rect"]) == [ox + x, oy + y, w, h]

    # ------------------------------------------------------------------ edits
    def select(self, names: list[str], add: bool = False, toggle: bool = False) -> None:
        if toggle:
            sel = list(self.selection)
            for n in names:
                if n in sel:
                    sel.remove(n)
                else:
                    sel.append(n)
            self.selection = sel
        elif add:
            self.selection = self.selection + [n for n in names if n not in self.selection]
        else:
            self.selection = list(names)
        self._emit("selection")
        self._auto_show()

    # ------------------------------------------------------------------ overlays shown while designing
    #: Overlay types named by hand; the others say "Shown over the form" on their ``open``.
    OVERLAY_TYPES: set[str] = set()

    def is_overlay(self, name: str) -> bool:
        """A sheet, dialog or drawer: a control whose bool ``open`` says whether it shows over the form."""
        t = self.type_of(name)
        if not t or self.palette is None:
            return False
        m = self.palette.prop_meta(t, "open")
        if not m or m.get("type") != "bool":
            return False
        return t in self.OVERLAY_TYPES or (m.get("doc") or "").startswith("Shown over the form")

    def overlay_of(self, name: str) -> str | None:
        """The overlay ``name`` sits in (itself when it is one), innermost first."""
        cur = name
        while cur:
            if self.is_overlay(cur):
                return cur
            par = self.parent_of(cur)
            cur = par["name"] if par else None
        return None

    def opens_at_start(self, name: str) -> bool:
        """What the form file says: drawn open in the designer without the session toggle."""
        n = self.find(name) or {}
        props = n.get("props", {})
        if props.get("open", (self.prop_meta(name, "open") or {}).get("default", False)):
            return True
        dm = self.prop_meta(name, "design_open")
        return bool(dm) and bool(props.get("design_open", dm.get("default", False)))

    def is_shown_in_designer(self, name: str) -> bool:
        return name in self.design_shown or self.opens_at_start(name)

    def set_shown_in_designer(self, name: str, on: bool) -> None:
        """Design-only "Show in designer": the preview draws the overlay open; the form is untouched."""
        was = name in self.design_shown
        if on:
            self.design_shown.add(name)
        else:
            self.design_shown.discard(name)
        if was != on:
            self._emit("design")

    def render_doc(self) -> dict:
        """The document the designer renders: the form, with the overlays shown in the designer open."""
        self.design_shown &= self.names()
        if not self.design_shown:
            return self.doc
        doc = json.loads(json.dumps(self.doc))

        def walk(nodes):
            for n in nodes:
                if n.get("name") in self.design_shown:
                    props = dict(n.get("props", {}))
                    props["open"] = True
                    if self.prop_meta(n["name"], "design_open"):
                        props["design_open"] = True
                    n["props"] = dict(sorted(props.items()))
                walk(n.get("children", []))
        walk(doc.get("children", []))
        walk(doc.get("components", []))
        return doc

    def _auto_show(self) -> None:
        """Selecting a control inside a closed overlay (from the tray or the picker) shows that overlay."""
        changed = False
        for n in self.selection:
            par = self.parent_of(n)
            ov = self.overlay_of(par["name"]) if par else None
            while ov:
                if not self.is_shown_in_designer(ov):
                    self.design_shown.add(ov)
                    changed = True
                gp = self.parent_of(ov)
                ov = self.overlay_of(gp["name"]) if gp else None
        if changed:
            self._emit("design")

    def _prune_selection(self) -> None:
        names = self.names()
        self.selection = [s for s in self.selection if s in names]

    def default_props(self, type_name: str, name: str) -> dict:
        props: dict = {}
        if type_name in CAPTION_TYPES:
            number = re.sub(r"^\D*", "", name)
            props["caption"] = f"{type_name}{number}"
        return props

    def add_control(self, type_name: str, x: int, y: int, parent: str | None = None,
                    w: int | None = None, h: int | None = None, snap_to_grid: bool = True) -> str:
        """Places a palette control; (x, y) are form coordinates. Non-visual components go to the tray."""
        meta = (self.palette.meta(type_name) if self.palette else None) or {}
        prefix = plain_prefix(type_name, meta.get("name_prefix") or type_name.lower())
        name = self.unique_name(f"{prefix}1")
        with self.transaction(f"add {name}"):
            if meta and not meta.get("visual", True):
                comp = {"type": type_name, "name": name, "props": self.default_props(type_name, name)}
                role = self.palette.menu_role(type_name) if self.palette else None
                item = self.palette.menu_item_type(type_name) if self.palette else "MenuItem"
                if role == "bar":
                    comp["children"] = self.starter_menu(item)
                elif role == "popup":
                    comp["children"] = self.starter_popup(item)
                self.doc.setdefault("components", []).append(comp)
            else:
                dw, dh = meta.get("default_size") or [75, 25]
                w, h = w or dw, h or dh
                if self.kind == "tui":
                    cw, ch = self.palette.tui_cell if self.palette else (10, 20)
                    px, py = (x // cw) * cw, (y // ch) * ch
                else:
                    px, py = (snap(x), snap(y)) if snap_to_grid else (x, y)
                if parent is not None:
                    pr = self.client_origin(parent) or [0, 0]
                    px, py = px - pr[0], py - pr[1]
                node = {"type": type_name, "name": name, "bounds": [int(px), int(py), int(w), int(h)],
                        "anchors": ["Left", "Top"], "props": self.default_props(type_name, name)}
                sheet = self.palette.page_type(type_name) if self.palette else PAGE_CONTROLS.get(type_name)
                if sheet:
                    node["children"] = []
                    taken: set = {name}
                    for i in (1, 2):
                        sname = self.unique_name("tab1", taken)
                        taken.add(sname)
                        node["children"].append({"type": sheet, "name": sname, "bounds": [0, 0, 100, 100],
                                                 "anchors": ["Left", "Top"], "props": {"caption": f"Page {i}"}})
                lst = self.doc.setdefault("children", []) if parent is None else \
                    self.find(parent).setdefault("children", [])
                lst.append(node)
        self.selection = [name]
        self._emit("selection")
        return name

    def add_child(self, parent: str, type_name: str, props: dict | None = None) -> str:
        """A tab sheet into a page control, a menu item into a menu."""
        meta = (self.palette.meta(type_name) if self.palette else None) or {}
        name = self.unique_name(f"{meta.get('name_prefix') or 'item'}1")
        pnode = self.find(parent)
        with self.transaction(f"add {name}"):
            if self.is_component(parent):
                pnode.setdefault("children", []).append({"type": type_name, "name": name, "props": props or {}})
            else:
                pnode.setdefault("children", []).append({"type": type_name, "name": name, "bounds": [0, 0, 100, 100],
                                                         "anchors": ["Left", "Top"], "props": props or {}})
        return name

    def starter_menu(self, item_type: str = "MenuItem") -> list:
        taken: set = set()

        def nm(base):
            n = self.unique_name(base, taken)
            taken.add(n)
            return n

        def item(name, caption, shortcut=""):
            props = {"caption": caption}
            if shortcut:
                props["shortcut"] = shortcut
            return {"type": item_type, "name": name, "props": props}
        file = item(nm("mnu_file"), "&File")
        file["children"] = [item(nm("mnu_new"), "&New", "Ctrl+N"), item(nm("mnu_open"), "&Open…", "Ctrl+O"),
                            item(nm("mnu_save"), "&Save", "Ctrl+S"), item(nm("mnu_sep"), "-"),
                            item(nm("mnu_exit"), "E&xit")]
        help_ = item(nm("mnu_help"), "&Help")
        help_["children"] = [item(nm("mnu_about"), "&About")]
        return [file, help_]

    def starter_popup(self, item_type: str = "MenuItem") -> list:
        a = self.unique_name("mnu_item1")
        b = self.unique_name("mnu_item1", {a})
        return [{"type": item_type, "name": a, "props": {"caption": "Item 1"}},
                {"type": item_type, "name": b, "props": {"caption": "Item 2"}}]

    def delete(self, names: list[str] | None = None) -> list[str]:
        names = list(self.selection if names is None else names)
        top = [n for n in names if not any(o != n and self.is_within(n, o) for o in names)]
        removed = []
        with self.transaction("delete " + ", ".join(top)):
            for n in top:
                lst = self.siblings_of(n)
                for i, node in enumerate(lst):
                    if node["name"] == n:
                        del lst[i]
                        removed.append(n)
                        break
        self.selection = []
        self._emit("selection")
        return removed

    def set_bounds(self, name: str, bounds: list[int], live: bool = False) -> None:
        n = self.find(name)
        if n is None or "bounds" not in n:
            return
        b = [int(bounds[0]), int(bounds[1]), max(8, int(bounds[2])), max(8, int(bounds[3]))]
        if live:
            n["bounds"] = b
            self._emit("doc")
            return
        with self.transaction(f"bounds {name}"):
            n["bounds"] = b

    def move_by(self, names: list[str], dx: int, dy: int) -> None:
        with self.transaction("move"):
            for n in names:
                node = self.find(n)
                if node and "bounds" in node and not self.is_page(n):
                    node["bounds"][0] += dx
                    node["bounds"][1] += dy

    def is_page(self, name: str) -> bool:
        """A page of a page control (TuiTabSheet in TuiTabs): its page control
        arranges it, so it is selected but never moved, resized or taken out of it."""
        par = self.parent_of(name)
        if par is None:
            return False
        sheet = self.palette.page_type(par.get("type")) if self.palette else PAGE_CONTROLS.get(par.get("type"))
        return sheet is not None and self.type_of(name) == sheet

    def reparent(self, name: str, new_parent: str | None) -> bool:
        """Moves a control into another container (or onto the form), keeping its form position."""
        node = self.find(name)
        if node is None or self.is_component(name) or self.is_page(name):
            return False
        old_parent = self.parent_of(name)
        if (old_parent["name"] if old_parent else None) == new_parent:
            return False
        if new_parent is not None and self.is_within(new_parent, name):
            return False
        ar = self.abs_rect(name) or node["bounds"]
        with self.transaction(f"move {name}"):
            self.siblings_of(name).remove(node)
            if new_parent is None:
                self.doc.setdefault("children", []).append(node)
                node["bounds"][0], node["bounds"][1] = ar[0], ar[1]
            else:
                pr = self.client_origin(new_parent) or [0, 0]
                self.find(new_parent).setdefault("children", []).append(node)
                node["bounds"][0], node["bounds"][1] = ar[0] - pr[0], ar[1] - pr[1]
        return True

    def bring_to_front(self, name: str, front: bool = True) -> None:
        """Z-order is child order. The tab order (``tab_order``, else child order) is pinned first, in
        the same undo step, so moving a control to the front or back never changes where Tab goes."""
        lst = self.siblings_of(name)
        node = self.find(name)
        with self.transaction("order"):
            if not self.is_component(name):
                self._pin_tab_order(lst)
            lst.remove(node)
            if front:
                lst.append(node)
            else:
                lst.insert(0, node)

    # ------------------------------------------------------------------ tab order
    # Like Lazarus ``TabOrder``: an order per container (the form is one). A control's ``tab_order``
    # property (0, 1, 2...) places it among its siblings; -1 or no property = its place in the child
    # list. The generated code applies the same rule.
    TAB_PROP = "tab_order"

    def tab_candidates(self, siblings: list) -> list[dict]:
        """The siblings that take part in the tab order: visual controls (not components)."""
        pal = self.palette
        return [n for n in siblings if "bounds" in n and (pal is None or pal.is_visual(n.get("type", "")))]

    def _tab_key(self, node: dict, index: int) -> tuple:
        v = node.get("props", {}).get(self.TAB_PROP, -1)
        try:
            v = int(v)
        except (TypeError, ValueError):
            v = -1
        return (v if v >= 0 else index, index)

    def tab_order(self, parent: str | None = None) -> list[str]:
        """Names of ``parent``'s (None: the form's) controls in tab order."""
        if parent is None:
            lst = self.doc.get("children", [])
        else:
            p = self.find(parent)
            lst = p.get("children", []) if p else []
        nodes = self.tab_candidates(lst)
        keyed = sorted(((self._tab_key(n, i), n["name"]) for i, n in enumerate(lst) if n in nodes))
        return [name for _, name in keyed]

    def tab_parents(self) -> list[str | None]:
        """The form (None) and every control that has tab-order children, in tree order."""
        out: list[str | None] = [None]
        for n, _ in self.walk():
            if self.tab_candidates(n.get("children", [])):
                out.append(n["name"])
        return out

    def tab_index_of(self, name: str) -> int:
        """0-based position of ``name`` among its siblings' tab order (-1 if not in it)."""
        p = self.parent_of(name)
        order = self.tab_order(p["name"] if p else None)
        return order.index(name) if name in order else -1

    def _write_tab_order(self, names: list[str]) -> None:
        for i, nm in enumerate(names):
            n = self.find(nm)
            if n is None:
                continue
            props = n.setdefault("props", {})
            props[self.TAB_PROP] = i
            n["props"] = dict(sorted(props.items()))

    def _pin_tab_order(self, siblings: list) -> None:
        """Writes explicit ``tab_order`` values for ``siblings`` matching the current order (no-op when
        nothing would change). Call inside a transaction."""
        nodes = self.tab_candidates(siblings)
        if not nodes:
            return
        keyed = sorted((self._tab_key(n, i), n["name"]) for i, n in enumerate(siblings) if n in nodes)
        self._write_tab_order([nm for _, nm in keyed])

    def set_tab_order(self, parent: str | None, names: list[str], label: str = "tab order") -> None:
        """Sets the full tab order of ``parent``'s controls in one undo step. Names left out keep their
        relative order after the given ones."""
        current = self.tab_order(parent)
        names = [n for n in names if n in current]
        names += [n for n in current if n not in names]
        with self.transaction(label):
            self._write_tab_order(names)

    def set_tab_orders(self, orders: dict, label: str = "tab order") -> None:
        """``{parent or None: [names...]}`` for several containers in one undo step (the dialog)."""
        with self.transaction(label):
            for parent, names in orders.items():
                current = self.tab_order(parent)
                names = [n for n in names if n in current]
                self._write_tab_order(names + [n for n in current if n not in names])

    def tab_click(self, name: str, clicked: dict) -> None:
        """Edit Tab Order mode: ``name`` was clicked. ``clicked`` maps parent -> names clicked so far in
        this session (updated here). The clicked controls take the first places of their container, in
        click order; the rest follow in their current order. One undo step per click."""
        p = self.parent_of(name)
        key = p["name"] if p else None
        seq = clicked.setdefault(key, [])
        if name in seq:
            seq.remove(name)
        seq.append(name)
        self.set_tab_order(key, list(seq), label=f"tab order {name}")

    def set_anchors(self, name: str, anchors: list[str]) -> None:
        n = self.find(name)
        if n is None:
            return
        with self.transaction(f"anchors {name}"):
            n["anchors"] = [a for a in ("Left", "Top", "Right", "Bottom") if a in anchors]

    def resize_form(self, w: int, h: int, live: bool = False) -> None:
        if live:
            self.doc["size"] = [int(w), int(h)]
            self._emit("doc")
            return
        with self.transaction("form size"):
            self.doc["size"] = [max(64, int(w)), max(48, int(h))]

    @staticmethod
    def relayout(nodes: list, dw: int, dh: int) -> None:
        """Moves / stretches ``nodes`` for a parent that grew by (dw, dh), as the running form lays them
        out (``FormHost::place_in``): Left+Right stretches, Right alone follows the right edge, anything
        else keeps its place; the same for Top / Bottom. Children of a resized control follow it."""
        if not dw and not dh:
            return
        for n in nodes:
            x, y, w, h = n.get("bounds", [0, 0, 0, 0])
            a = n.get("anchors", ["Left", "Top"])
            nw, nh = w, h
            if "Right" in a:
                if "Left" in a:
                    nw = max(8, w + dw)
                else:
                    x += dw
            if "Bottom" in a:
                if "Top" in a:
                    nh = max(8, h + dh)
                else:
                    y += dh
            n["bounds"] = [int(x), int(y), int(nw), int(nh)]
            if n.get("children") and (nw != w or nh != h):
                DesignSession.relayout(n["children"], nw - w, nh - h)

    def fit_to(self, w: int, h: int, label: str = "fit to device") -> bool:
        """Resizes the form to (w, h) and moves its anchored controls with it: one undo step.
        False if it already has that size."""
        ow, oh = self.doc.get("size", [400, 300])
        w, h = max(64, int(w)), max(48, int(h))
        if (ow, oh) == (w, h):
            return False
        with self.transaction(label):
            self.doc["size"] = [w, h]
            self.relayout(self.doc.get("children", []), w - ow, h - oh)
        return True

    # ------------------------------------------------------------------ presentation
    PRESENTATIONS = ("Window", "Page", "Sheet", "Dialog")

    @property
    def presentation(self) -> str:
        """How the form shows: Window (its own window; every form written before F1), Page, Sheet or
        Dialog (inside the current window). ``presentation`` in the .form; Window is not written."""
        p = self.doc.get("presentation") or "Window"
        return p if p in self.PRESENTATIONS else "Window"

    def set_presentation(self, p: str) -> None:
        if p not in self.PRESENTATIONS:
            raise ValueError(f"{p!r} is not one of {', '.join(self.PRESENTATIONS)}")
        if p == self.presentation:
            return
        with self.transaction("presentation"):
            if p == "Window":
                self.doc.pop("presentation", None)
            else:
                self.doc["presentation"] = p

    #: A Window form's window properties (Delphi's BorderStyle, BorderIcons, WindowState, Position,
    #: FormStyle, Constraints, Icon) and their defaults; ``window: (…)`` in the .form, defaults not written.
    WINDOW_DEFAULTS = {"border_style": "Sizeable", "minimize": True, "maximize": True, "close": True,
                       "window_state": "Normal", "position": "ScreenCenter", "left": 0, "top": 0,
                       "stay_on_top": False, "movable": True, "min_width": 0, "min_height": 0,
                       "max_width": 0, "max_height": 0, "icon": "", "scale_controls": False}
    BORDER_STYLES = ("Sizeable", "Single", "Dialog", "ToolWindow", "None")
    WINDOW_STATES = ("Normal", "Maximized", "Minimized", "Fullscreen")
    POSITIONS = ("ScreenCenter", "Designed", "Default")

    def window_prop(self, key: str):
        return (self.doc.get("window") or {}).get(key, self.WINDOW_DEFAULTS[key])

    def set_window_prop(self, key: str, value) -> None:
        if key not in self.WINDOW_DEFAULTS:
            raise ValueError(f"{key!r} is not a window property")
        if value == self.window_prop(key):
            return
        with self.transaction(f"window {key}"):
            w = dict(self.doc.get("window") or {})
            if value == self.WINDOW_DEFAULTS[key]:
                w.pop(key, None)
            else:
                w[key] = value
            if w:
                self.doc["window"] = w
            else:
                self.doc.pop("window", None)

    @property
    def rtl(self) -> bool:
        """Right to left (Qt parity stage 5): the running form mirrors its layout and anchors and
        aligns text right. ``rtl: true`` in the .form; false is not written."""
        return bool(self.doc.get("rtl"))

    def set_rtl(self, on: bool) -> None:
        if bool(on) == self.rtl:
            return
        with self.transaction("rtl"):
            if on:
                self.doc["rtl"] = True
            else:
                self.doc.pop("rtl", None)

    def set_caption(self, caption: str) -> None:
        with self.transaction("caption"):
            self.doc["caption"] = caption

    # ------------------------------------------------------------------ properties
    def prop_meta(self, name: str, prop: str) -> dict | None:
        t = self.type_of(name)
        return self.palette.prop_meta(t, prop) if (self.palette and t) else None

    def get_prop(self, name: str, prop: str):
        """The stored value, else the control's default."""
        n = self.find(name)
        if n is None:
            return None
        if prop in n.get("props", {}):
            return n["props"][prop]
        m = self.prop_meta(name, prop)
        return m.get("default") if m else None

    def is_changed(self, name: str, prop: str) -> bool:
        n = self.find(name) or {}
        if prop not in n.get("props", {}):
            return False
        m = self.prop_meta(name, prop)
        return m is None or n["props"][prop] != m.get("default")

    @staticmethod
    def coerce(meta: dict | None, value):
        """Inspector text -> the JSON value the .form stores for this property kind."""
        if meta is None:
            return value
        t = meta.get("type")
        if t == "bool":
            return value if isinstance(value, bool) else str(value).strip().lower() in ("1", "true", "yes", "on")
        if t == "int":
            return int(float(value))
        if t == "float":
            return float(value)
        if t == "enum":
            v = str(value)
            if meta.get("choices") and v not in meta["choices"]:
                raise ValueError(f"{v!r} is not one of {', '.join(meta['choices'])}")
            return v
        if t == "color":
            v = str(value).strip()
            if not re.fullmatch(r"#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})", v):
                raise ValueError(f"{v!r} is not a colour (#RRGGBB or #RRGGBBAA)")
            return v.upper()
        return str(value)

    def set_prop(self, name: str, prop: str, value, reset: bool = False) -> None:
        """``reset`` (or a value equal to... nothing: defaults are kept explicit)
        removes the property from the file so the control's default applies."""
        n = self.find(name)
        if n is None:
            return
        meta = self.prop_meta(name, prop)
        if meta is None and self.palette is not None and self.palette.meta(n.get("type", "")) is not None:
            raise ValueError(f"{n['type']} has no property `{prop}`")
        if not reset:
            value = self.coerce(meta, value)
        with self.transaction(f"edit {name}.{prop}"):
            props = n.setdefault("props", {})
            if reset:
                props.pop(prop, None)
            else:
                props[prop] = value
            # keep the map sorted like the BTreeMap the file is written from
            n["props"] = dict(sorted(props.items()))

    def rename(self, old: str, new: str) -> None:
        new = new.strip()
        if new == old:
            return
        if not valid_ident(new) or new in RUST_KEYWORDS:
            raise ValueError(f"`{new}` is not a valid identifier (letters, digits, _)")
        if new in self.names():
            raise ValueError(f"`{new}` is already used on this form")
        n = self.find(old)
        if n is None:
            raise ValueError(f"no control `{old}`")
        with self.transaction(f"rename {old}"):
            n["name"] = new
        self.selection = [new if s == old else s for s in self.selection]
        if old in self.design_shown:
            self.design_shown = (self.design_shown - {old}) | {new}
        self._emit("selection")

    # ------------------------------------------------------------------ events
    def events_of(self, name: str) -> dict:
        if name == "":
            return self.doc.get("events", {})
        n = self.find(name) or {}
        return n.get("events", {})

    def event_list(self, name: str) -> list[dict]:
        if name == "":
            return self.palette.form_events if self.palette else []
        t = self.type_of(name)
        m = self.palette.meta(t) if (self.palette and t) else None
        return m["events"] if m else []

    def default_event(self, name: str) -> str | None:
        if name == "":
            # The form's own first event when it has no on_create (a hardware design: on_start).
            names = [e["name"] for e in (self.palette.form_events if self.palette else [])]
            return "on_create" if not names or "on_create" in names else names[0]
        t = self.type_of(name)
        m = self.palette.meta(t) if (self.palette and t) else None
        return m.get("default_event") if m else None

    @staticmethod
    def default_handler(name: str, event: str) -> str:
        owner = name or "form"
        return f"{owner}_{event.removeprefix('on_')}"

    def bind(self, name: str, event: str, handler: str | None) -> None:
        target = self.doc if name == "" else self.find(name)
        if target is None:
            return
        with self.transaction(f"bind {name}.{event}"):
            ev = target.setdefault("events", {})
            if handler:
                ev[event] = handler
            else:
                ev.pop(event, None)
            target["events"] = dict(sorted(ev.items()))
            if not target["events"]:
                del target["events"]

    def ensure_handler(self, name: str, event: str) -> str:
        """The handler bound to the event, binding the default name first (double-click on a control)."""
        h = self.events_of(name).get(event)
        if h:
            return h
        h = self.default_handler(name, event)
        self.bind(name, event, h)
        return h

    # ------------------------------------------------------------------ clipboard
    def copy_text(self, names: list[str] | None = None) -> str:
        names = list(self.selection if names is None else names)
        top = [n for n in names if not any(o != n and self.is_within(n, o) for o in names)]
        nodes = []
        for n in top:
            node = copy.deepcopy(self.find(n))
            if node is None:
                continue
            ar = self.abs_rect(n)
            if ar and "bounds" in node:
                node["bounds"][0], node["bounds"][1] = ar[0], ar[1]
            nodes.append({"component": self.is_component(n), "node": node})
        return json.dumps({"bw_controls": nodes}, ensure_ascii=False)

    def paste_text(self, text: str, offset: int = 16, parent: str | None = None) -> list[str]:
        try:
            items = json.loads(text)["bw_controls"]
        except Exception:  # noqa: BLE001
            return []
        names: list[str] = []
        taken: set = set()

        def rename_all(node):
            node["name"] = self.unique_name(node["name"], taken)
            taken.add(node["name"])
            node.pop("events", None)        # pasted copies start without handlers, as in Lazarus
            for c in node.get("children", []):
                rename_all(c)

        with self.transaction("paste"):
            for it in items:
                node = copy.deepcopy(it["node"])
                rename_all(node)
                if it.get("component"):
                    self.doc.setdefault("components", []).append(node)
                else:
                    node["bounds"][0] += offset
                    node["bounds"][1] += offset
                    if parent is not None:
                        pr = self.client_origin(parent) or [0, 0]
                        node["bounds"][0] -= pr[0]
                        node["bounds"][1] -= pr[1]
                        self.find(parent).setdefault("children", []).append(node)
                    else:
                        self.doc.setdefault("children", []).append(node)
                names.append(node["name"])
        self.selection = names
        self._emit("selection")
        return names
