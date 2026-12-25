"""Product information and third-party licence notices (shown in Help > About Bloodwork)."""

from __future__ import annotations

import json
from pathlib import Path

PRODUCT = "Bloodwork"
VERSION = "0.1.0"
COPYRIGHT = "© 2026 the Bloodwork authors"
WEBSITE = ""   # the project page, once published

#: PyQt5's licence as used by the IDE. Which one applies (GPL v3 or a commercial licence from
#: Riverbank) is the product owner's decision; the text states the options neutrally.
PYQT_LICENSE_NOTICE = ("The IDE uses PyQt5 (Riverbank Computing Limited), available under the GNU GPL v3 "
                       "or a commercial license from Riverbank.")
QT_LICENSE_NOTICE = ("The Qt 5 libraries used by the IDE are licensed under the GNU Lesser General Public "
                     "License v3 (LGPL-3.0); they are dynamically linked and can be replaced by the user. "
                     "Bloodwork applications do not use Qt: they are built on Bloodcell.")

ASSETS = Path(__file__).with_name("assets")
LICENSES_TXT = ASSETS / "THIRD_PARTY_LICENSES.txt"
LICENSES_JSON = ASSETS / "third_party.json"


def components() -> list[dict]:
    try:
        return json.loads(LICENSES_JSON.read_text(encoding="utf-8"))
    except Exception:
        return []


def full_text() -> str:
    try:
        return LICENSES_TXT.read_text(encoding="utf-8")
    except Exception:
        return "Third-party licence file not found. Run tools/collect_licenses.py."
