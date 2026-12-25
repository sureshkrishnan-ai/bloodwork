"""Build output parsing: compiler messages with clickable ``file:line:col`` locations, and run helpers.

Pure functions (no Qt) so they are unit-tested. ``parse_diagnostics`` reads compiler output of the form
``error[E0425]: message`` followed by ``  --> src/main_form.blood:12:5``.
"""


from __future__ import annotations

import os
import re
import shutil
from pathlib import Path

HEAD = re.compile(r"^(error|warning)(\[[A-Z]\d+\])?: (.*)$")
ARROW = re.compile(r"^\s*-->\s+(.+?):(\d+):(\d+)\s*$")
LOCATION = re.compile(r"((?:[A-Za-z]:)?[\w./\\~+-]+\.blood):(\d+):(\d+)")


def parse_diagnostics(text: str, base: str | Path) -> list[dict]:
    """[{level, code, message, file, line, col}] in output order (paths made absolute against ``base``)."""
    out: list[dict] = []
    cur = None
    for line in text.splitlines():
        m = HEAD.match(line)
        if m:
            msg = m.group(3)
            if m.group(1) == "warning" and re.match(r"`[^`]+` \(bin|lib\) generated \d+ warning", msg):
                cur = None
                continue
            if msg.startswith(("aborting due to", "could not compile", "build failed")):
                cur = None
                continue
            cur = {"level": m.group(1), "code": (m.group(2) or "").strip("[]"), "message": msg,
                   "file": None, "line": None, "col": None}
            out.append(cur)
            continue
        m = ARROW.match(line)
        if m and cur is not None and cur["file"] is None:
            f = Path(m.group(1))
            if not f.is_absolute():
                f = Path(base) / f
            cur["file"], cur["line"], cur["col"] = str(f), int(m.group(2)), int(m.group(3))
    return out


def free_gb(path: str | Path) -> float | None:
    try:
        p = Path(path)
        while not p.exists() and p != p.parent:
            p = p.parent
        return shutil.disk_usage(p).free / (1024 ** 3)
    except OSError:
        return None


LOW_DISK_GB = 15.0


def lavapipe_icd() -> str | None:
    for p in ("/usr/share/vulkan/icd.d/lvp_icd.json", "/usr/share/vulkan/icd.d/lvp_icd.x86_64.json"):
        if os.path.exists(p):
            return p
    return None


def renderer_env(renderer: str, env: dict) -> dict:
    """``[run] renderer``: cpu = lavapipe (works everywhere), gpu = every Vulkan driver."""
    env = dict(env)
    icd = lavapipe_icd()
    if renderer == "cpu" and icd:
        env["VK_ICD_FILENAMES"] = icd
    else:
        env.pop("VK_ICD_FILENAMES", None)
    return env
