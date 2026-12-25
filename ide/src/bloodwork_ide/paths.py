"""Where Bloodwork finds things: its own checkout, the Bloodcell toolkit and the projects folder.

Nothing here is tied to one machine. Each place can be set with an environment variable; otherwise it is
found next to the Bloodwork checkout (the layout ``install.sh`` and the docs describe)::

    <parent>/
        bloodwork/        this repository (ide/, projects/, site/, install.sh)
        bloodcell/        the Bloodcell toolkit (package ``cell``)
        workspace.blood   optional: a Blood workspace with both, so projects build against Bloodcell by path

* ``BLOODCELL_HOME``      the Bloodcell checkout (else ``<parent>/bloodcell``, or a folder of the older name)
* ``BLOODWORK_PROJECTS``  where New Project puts projects (else ``<checkout>/projects``)
"""

from __future__ import annotations

import os
from pathlib import Path

#: Folder names the Bloodcell checkout may have next to Bloodwork (the first that exists wins).
BLOODCELL_DIR_NAMES = ("bloodcell", "Bloodcell")


def ide_root() -> Path:
    """The Bloodwork checkout: the folder with ``ide/``, ``projects/`` and ``install.sh``."""
    return Path(__file__).resolve().parents[3]


def bloodcell_home() -> Path:
    """The Bloodcell toolkit checkout ($BLOODCELL_HOME, else a sibling folder of the Bloodwork checkout)."""
    env = os.environ.get("BLOODCELL_HOME")
    if env:
        return Path(env).expanduser()
    parent = ide_root().parent
    for name in BLOODCELL_DIR_NAMES:
        if (parent / name / "package.blood").is_file():
            return parent / name
    return parent / BLOODCELL_DIR_NAMES[0]


def projects_dir() -> Path:
    """Where New Project creates projects ($BLOODWORK_PROJECTS, else the checkout's ``projects/``)."""
    env = os.environ.get("BLOODWORK_PROJECTS")
    return Path(env).expanduser() if env else ide_root() / "projects"


def sample_roots() -> list[Path]:
    """Folders whose Blood packages New Project offers as samples: Bloodcell's real apps first, then Bloodwork's
    projects and Bloodcell's examples."""
    return [bloodcell_home() / "apps", ide_root() / "projects", bloodcell_home() / "examples"]


#: The per-project folder for IDE output and settings (generated builds, run settings, the debug socket).
STATE_DIR = ".bloodwork"
def state_dir(root) -> Path:
    return Path(root) / STATE_DIR


def is_blood_package(root) -> bool:
    return (Path(root) / "package.blood").is_file()


def settings_file(root) -> Path:
    """The file Project Options writes: ``.bloodwork/settings.toml`` (IDE-only settings: run arguments, targets,
    Android id, designer preview frames; nothing there is needed to build)."""
    return Path(root) / STATE_DIR / "settings.toml"


def read_settings_text(root) -> str:
    """The project's settings as TOML text ("" when there are none yet)."""
    try:
        return settings_file(root).read_text(encoding="utf-8")
    except OSError:
        return ""


def write_settings_text(root, text: str) -> Path:
    f = settings_file(root)
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f
