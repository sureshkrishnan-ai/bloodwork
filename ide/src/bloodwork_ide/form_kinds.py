"""Form presentations and device sizing. No Qt here.

A form is shown as a **Window** (its own window; every form written before F1), a **Page** (inside
the window, in its PageHost, with a back stack), a **Sheet** (a bottom sheet over the page) or a
**Dialog** (a centred modal). ``presentation`` in the ``.form`` says which.

In a mobile project (Android target) the forms are sized for the project's device
(``[targets.device]``, Project Options): the main form is the screen less the status and navigation
bars, pages fill the main form's PageHost (else the screen), sheets are as wide as the screen.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass
from pathlib import Path

PRESENTATIONS: dict[str, tuple[str, str]] = {
    "Window": ("Window", "Its own window (on a phone: the screen). show_form::<F>(cx)"),
    "Page": ("Page", "In the window's PageHost; replaces the page, Back returns. F::show(cx)"),
    "Sheet": ("Bottom sheet", "Slides up over the page; Back, Esc or a tap outside closes it. F::show_with(cx, …)"),
    "Dialog": ("Dialog", "A modal box in the middle, titled with its caption. F::show_with(cx, …)"),
}

PAGE_HOST = "PageHost"


def presentation_of(doc: dict) -> str:
    p = doc.get("presentation") or "Window"
    return p if p in PRESENTATIONS else "Window"


def presentation_in_file(path: str | Path) -> str:
    """A form file's presentation without parsing it all (the Forms list)."""
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return "Window"
    m = re.search(r"^\s{4}presentation:\s*(\w+)", text, re.M)
    return m.group(1) if m and m.group(1) in PRESENTATIONS else "Window"


def find_page_host(nodes: list) -> dict | None:
    for n in nodes:
        if n.get("type") == PAGE_HOST:
            return n
        hit = find_page_host(n.get("children", []))
        if hit is not None:
            return hit
    return None


def page_area(main_doc: dict | None, fallback: tuple[int, int]) -> tuple[int, int]:
    """The size a page gets: the main form's PageHost, else ``fallback`` (the screen)."""
    if main_doc is not None:
        h = find_page_host(main_doc.get("children", []))
        if h is not None:
            return int(h["bounds"][2]), int(h["bounds"][3])
    return fallback


def relayout(nodes: list, dw: int, dh: int) -> None:
    from .design_model import DesignSession
    DesignSession.relayout(nodes, dw, dh)


def fitted(doc: dict, size: tuple[int, int]) -> dict:
    """A copy of ``doc`` resized to ``size`` with its anchored controls moved (what fit_to does)."""
    d = copy.deepcopy(doc)
    ow, oh = d.get("size", [400, 300])
    d["size"] = [int(size[0]), int(size[1])]
    relayout(d.get("children", []), int(size[0]) - ow, int(size[1]) - oh)
    return d


def new_form_size(presentation: str, device, main_doc: dict | None) -> tuple[int, int]:
    """The size of a new form: for a mobile project (``device`` a targets.Device) sized for the phone,
    else desktop defaults (pages as big as the main form's PageHost or the main form)."""
    if device is not None:
        cw, ch = device.content_size()
        return {
            "Window": (cw, ch),
            "Page": page_area(main_doc, (cw, ch)),
            "Sheet": (cw, min(320, ch)),
            "Dialog": (min(320, cw - 32), 200),
        }[presentation]
    main = tuple(main_doc.get("size", [400, 300])) if main_doc else (400, 300)
    return {
        "Window": (400, 300),
        "Page": page_area(main_doc, (int(main[0]), int(main[1]))),
        "Sheet": (int(main[0]), 280),
        "Dialog": (360, 200),
    }[presentation]


@dataclass
class Fit:
    name: str
    path: Path
    presentation: str
    old: tuple[int, int]
    new: tuple[int, int]

    def line(self) -> str:
        what = {"Window": "screen", "Page": "page", "Sheet": "sheet", "Dialog": "dialog"}[self.presentation]
        return f"{self.name} ({what}): {self.old[0]} × {self.old[1]} → {self.new[0]} × {self.new[1]}"


def plan_fit(forms: list[tuple[str, Path, dict]], main_form: str, device) -> list[Fit]:
    """What changing the device does to each form (``forms``: name, path, document): the main form
    takes the screen less the bars, pages the main form's PageHost (after that resize) or the screen,
    sheets the screen's width (height kept, at most the screen), dialogs at most the screen's width
    less 32. Other window forms are left alone. Only forms whose size changes are listed."""
    cw, ch = device.content_size()
    out: list[Fit] = []
    main = next((d for n, _, d in forms if n == main_form), None)
    main_after = fitted(main, (cw, ch)) if main is not None and presentation_of(main) == "Window" else main
    area = page_area(main_after, (cw, ch))
    for name, path, doc in forms:
        if doc.get("kind") == "Tui":
            continue
        p = presentation_of(doc)
        ow, oh = (int(v) for v in doc.get("size", [400, 300]))
        if p == "Window":
            new = (cw, ch) if name == main_form else None
        elif p == "Page":
            new = area
        elif p == "Sheet":
            new = (cw, min(oh, ch))
        else:
            new = (min(ow, cw - 32), min(oh, ch - 32))
        if new is not None and tuple(new) != (ow, oh):
            out.append(Fit(name, Path(path), p, (ow, oh), (int(new[0]), int(new[1]))))
    # the main form first: the pages' size follows its PageHost
    out.sort(key=lambda f: f.name != main_form)
    return out


def create_form(root: Path, name: str, presentation: str = "Window", size: tuple[int, int] | None = None,
                caption: str | None = None) -> dict:
    """``bloodcli.new_form`` (the .form and its units), then the presentation and size through ``form_write``
    (which regenerates the .gen.blood with show / close)."""
    from . import bloodcli
    r = bloodcli.new_form(root, name, caption)
    if presentation != "Window" or size is not None:
        doc = bloodcli.form_json(r["file"])
        if presentation != "Window":
            doc["presentation"] = presentation
        if size is not None:
            doc["size"] = [int(size[0]), int(size[1])]
        bloodcli.form_write(r["file"], doc)
    r["presentation"] = presentation
    return r
