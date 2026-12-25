"""Form specs (``<form>.spec.md``): parse, lint, skeleton.

A spec is plain markdown. ``## <control> <event>`` (or ``## form <event>``, ``## fn <name>``,
``## table <name>``) names what a section specifies; bullets are the behaviour; ``### Acceptance``
lines are the checks. Everything else is free text for the model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

KINDS = ("form", "fn", "table")


@dataclass
class Section:
    title: str              # the heading text
    line: int               # 1-based line of the heading
    target: str = ""        # control name, "form", "fn" or "table"
    event: str = ""         # event, helper or table name
    body: list[str] = field(default_factory=list)
    acceptance: list[str] = field(default_factory=list)


def spec_path(form: Path) -> Path:
    return form.with_name(form.name.rsplit(".", 1)[0] + ".spec.md")


def plan_path(form: Path) -> Path:
    return form.with_name(form.name.rsplit(".", 1)[0] + ".plan.md")


def parse(text: str) -> list[Section]:
    out: list[Section] = []
    in_acc = False
    for i, ln in enumerate(text.splitlines(), 1):
        m = re.match(r"^##\s+(?!#)(.+?)\s*$", ln)
        if m:
            words = m.group(1).split()
            s = Section(m.group(1), i)
            if len(words) == 2:
                s.target, s.event = words
            out.append(s)
            in_acc = False
            continue
        if not out:
            continue
        if re.match(r"^###\s+acceptance\b", ln, flags=re.I):
            in_acc = True
            continue
        if re.match(r"^###\s", ln):
            in_acc = False
        item = re.match(r"^\s*[-*]\s+(.*)", ln)
        if in_acc and item:
            out[-1].acceptance.append(item.group(1).strip())
        elif ln.strip():
            out[-1].body.append(ln)
    return out


PLACEHOLDERS = ("- What happens.", "- Given …, doing … shows ….")


def is_skeleton(text: str) -> bool:
    """True while the spec still has the skeleton's placeholder lines (nobody has written it yet)."""
    return any(ph in text for ph in PLACEHOLDERS)


def lint(text: str, controls: set[str], events: dict[str, set[str]] | None = None) -> list[str]:
    """Problems as ``line N: message``: unknown control names, unknown events, sections with no
    acceptance lines. ``events`` maps a control (and "form") to its event names, when known."""
    problems = []
    for s in parse(text):
        if not s.target:
            problems.append(f"line {s.line}: heading '{s.title}' is not '<control> <event>', 'form <event>', "
                            "'fn <name>' or 'table <name>'")
            continue
        if s.target not in KINDS and s.target not in controls:
            problems.append(f"line {s.line}: '{s.target}' is not a control on this form")
        elif events and s.target in events and s.event not in events[s.target]:
            problems.append(f"line {s.line}: '{s.target}' has no event '{s.event}' "
                            f"(it has: {', '.join(sorted(events[s.target])) or 'none'})")
        if any(ln.strip() in PLACEHOLDERS for ln in s.body) or any("- " + a in PLACEHOLDERS for a in s.acceptance):
            problems.append(f"line {s.line}: '{s.title}' is still the skeleton's placeholder; write what it does")
        elif s.target != "table" and not s.acceptance:
            problems.append(f"line {s.line}: '{s.title}' has no ### Acceptance lines")
    return problems


def skeleton(form_name: str, bound: list[tuple[str, str]]) -> str:
    """A new spec: one section per bound (control or "form", event)."""
    parts = [f"# {form_name}: spec\n",
             "What this form is for, in one or two sentences. Shared rules live in specs/app.md and\n"
             "specs/data.md; name the parts this form uses (\"see data.md: customers\").\n"]
    for target, event in bound or [("form", "on_create")]:
        parts.append(f"## {target or 'form'} {event}\n- What happens.\n### Acceptance\n- Given …, doing … shows ….\n")
    return "\n".join(parts)


def plan_status(form: Path) -> dict[str, int]:
    """Counts of ☐ ◐ ☑ ✗ in ``<form>.plan.md`` (empty when there is no plan)."""
    try:
        text = plan_path(form).read_text(encoding="utf-8")
    except OSError:
        return {}
    return {k: text.count(k) for k in "☐◐☑✗" if text.count(k)}
