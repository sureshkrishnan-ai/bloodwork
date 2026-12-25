"""Collect the licences of every distribution installed in the IDE's environment into
src/bloodwork_ide/assets/THIRD_PARTY_LICENSES.txt (+ third_party.json for Help > About Bloodwork >
Third-party licenses). Spyder's MIT notice is among them (the IDE is built on it).

    .venv/bin/python tools/collect_licenses.py
"""

import json
import re
import sys
from importlib.metadata import distributions
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bloodwork_ide.licensing import LICENSES_JSON, LICENSES_TXT, PYQT_LICENSE_NOTICE, QT_LICENSE_NOTICE  # noqa: E402

LICENSE_FILE = re.compile(r"(^|/)(LICEN[CS]E|COPYING|NOTICE|COPYRIGHT)[^/]*$", re.IGNORECASE)
SKIP = {"bloodwork-studio", "bloodwork"}   # Bloodwork itself (an editable install of any earlier name too)
OVERRIDES = {
    "pyqt5": ("GPL-3.0 or commercial (Riverbank Computing)", PYQT_LICENSE_NOTICE),
    "pyqt5-qt5": ("LGPL-3.0", QT_LICENSE_NOTICE),
    "pyqtwebengine": ("GPL-3.0 or commercial (Riverbank Computing)", PYQT_LICENSE_NOTICE),
    "pyqtwebengine-qt5": ("LGPL-3.0", QT_LICENSE_NOTICE),
}

#: Tools the IDE runs (not shipped with it, found on the machine), the toolkit its apps are built on, and art.
TOOLS = [
    ("Blood (the language and its compiler, run as `blood`)", "MIT", "https://github.com/anomalyco/blood",
     "Blood is licensed under the MIT License. Bloodwork runs the blood command you install; it does not ship it."),
    ("GNU gdb (debugger, run as a DAP server: gdb -i=dap)", "GPL-3.0-or-later", "https://www.sourceware.org/gdb/",
     "gdb is licensed under the GNU General Public License v3 or later. Bloodwork runs the gdb installed on the "
     "machine as a separate program; it does not ship or link it."),
    ("Bloodcell (the UI toolkit Bloodwork apps are built on)", "MIT", "",
     "Bloodcell is licensed under the MIT License. Its architecture is after the Apache-2.0 NSH project "
     "(https://github.com/longbridge/nsh)."),
    ("batatui (terminal widgets of Bloodcell TUI apps)", "MIT", "https://github.com/orhun/batatui",
     "batatui is licensed under the MIT License."),
    ("Lucide icons (the Component Palette's icons)", "ISC", "https://lucide.dev",
     "Lucide is licensed under the ISC License."),
]


def is_self(dist) -> bool:
    """Bloodwork's own distribution, whatever name an earlier editable install gave it."""
    name = (dist.metadata.get("Name") or "").lower()
    return name in SKIP or name.startswith("blood") and name.endswith("studio")


def license_of(dist) -> str:
    md = dist.metadata
    for key in ("License-Expression", "License"):
        v = md.get(key)
        if v and v.strip() and v.strip().upper() != "UNKNOWN" and len(v.strip()) < 120:
            return v.strip().splitlines()[0]
    cls = [c.split("::")[-1].strip() for c in md.get_all("Classifier") or [] if c.startswith("License ::")]
    return ", ".join(cls) or "see licence text"


def license_texts(dist) -> list[tuple[str, str]]:
    out = []
    for f in dist.files or []:
        s = str(f)
        if LICENSE_FILE.search(s):
            try:
                text = Path(dist.locate_file(f)).read_text(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                continue
            out.append((s, text))
    return out[:6]


def main():
    comps, parts = [], []
    for dist in sorted(distributions(), key=lambda d: d.metadata["Name"].lower()):
        name = dist.metadata["Name"]
        key = name.lower().replace("_", "-")
        if key in SKIP or is_self(dist):
            continue
        lic = license_of(dist)
        texts = license_texts(dist)
        if key in OVERRIDES:
            lic, note = OVERRIDES[key]
            texts = [("notice", note)] + ([] if key in ("pyqt5", "pyqtwebengine") else texts)
        if key == "qtawesome":
            base = Path(dist.locate_file("qtawesome/fonts"))
            for p in sorted(base.glob("*")) if base.exists() else []:
                if "licen" in p.name.lower():
                    texts.append((f"qtawesome/fonts/{p.name}", p.read_text(encoding="utf-8", errors="replace")))
            lic += " (code); icon fonts: SIL OFL 1.1 / Apache-2.0 / CC BY 4.0, see texts"
        url = dist.metadata.get("Home-page") or next(
            (u.split(",", 1)[-1].strip() for u in dist.metadata.get_all("Project-URL") or []), "")
        comps.append({"name": name, "version": dist.version, "license": lic, "url": url})
        parts.append("=" * 78 + f"\n{name} {dist.version}\nLicense: {lic}\n" + (f"URL: {url}\n" if url else ""))
        for fname, text in texts:
            parts.append(f"--- {fname} ---\n{text.strip()}\n")
    for name, lic, url, note in TOOLS:
        comps.append({"name": name, "version": "", "license": lic, "url": url})
        parts.append("=" * 78 + f"\n{name}\nLicense: {lic}\nURL: {url}\n--- notice ---\n{note}\n")
    header = ("Bloodwork third-party software\n\nBloodwork includes or uses the following components. "
              "Their copyright notices and licence texts follow.\n\n"
              f"{PYQT_LICENSE_NOTICE}\n{QT_LICENSE_NOTICE}\n\n")
    LICENSES_TXT.write_text(header + "\n".join(parts), encoding="utf-8")
    LICENSES_JSON.write_text(json.dumps(comps, indent=1), encoding="utf-8")
    print(f"{len(comps)} components -> {LICENSES_TXT} ({LICENSES_TXT.stat().st_size // 1024} KiB)")


if __name__ == "__main__":
    main()
