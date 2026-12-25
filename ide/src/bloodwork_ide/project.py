"""A project as the IDE sees it: a Blood package (``package.blood``; see "Blood projects" below).

Read-only here (tomllib).
"""

from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path

KINDS = {
    "forms": ("Forms application", "A desktop app designed in the form designer."),
    "console": ("Console application", "Command-line program: reads arguments, prints output."),
    "tui": ("Terminal UI application", "Full-screen terminal app designed like forms: TUI controls on a character grid."),
}


@dataclass
class BloodProject:
    root: Path
    data: dict

    @classmethod
    def load(cls, root: str | Path) -> "BloodProject":
        root = Path(root).resolve()
        return cls(root, blood_project_data(root))

    @property
    def kind(self) -> str:
        """Always "blood" (the project is a Blood package; its forms say whether they are terminal forms)."""
        return "blood"

    @property
    def package(self) -> str:
        return self.data.get("project", {}).get("name") or blood_package_name(self.root)

    @property
    def main_form(self) -> str:
        return self.data.get("project", {}).get("main_form", "MainForm")

    @property
    def renderer(self) -> str:
        return self.data.get("run", {}).get("renderer", "cpu")

    @property
    def run_args(self) -> list[str]:
        return [str(a) for a in self.data.get("run", {}).get("args", [])]

    @property
    def run_env(self) -> dict[str, str]:
        """``[run] env``: variables Run and Debug add (Project Options > Run)."""
        return {str(k): str(v) for k, v in (self.data.get("run", {}).get("env") or {}).items()}

    @property
    def run_dir(self) -> Path | None:
        """``[run] working_dir`` (relative to the project); None: the project folder."""
        d = str(self.data.get("run", {}).get("working_dir", "") or "")
        return (self.root / d).resolve() if d else None

    @property
    def targets(self):
        """Build targets (Desktop, Android, web; ``[targets]``): see targets.py."""
        from .targets import from_data
        return from_data(self.data, self.package)

    def forms(self) -> list[tuple[str, Path]]:
        """(name, absolute path), main form first."""
        items = blood_forms(self.root)
        items.sort(key=lambda kv: kv[0] != self.main_form)
        return items

    def workspace(self) -> Path:
        """The folder builds run in: a Blood project is its own."""
        return self.root


def find_project(path: str | Path | None) -> BloodProject | None:
    if not path:
        return None
    p = Path(path).resolve()
    for d in [p] + list(p.parents):
        if (d / "package.blood").is_file():
            try:
                return BloodProject.load(d)
            except (OSError, tomllib.TOMLDecodeError):
                return None
    return None


# ---------------------------------------------------------------------------------------------- Blood projects
# A Blood project is its package: the folder with ``package.blood`` (Blood's own file; nothing of the IDE in it).
# The rest is read from the files: forms are the ``*.form`` files (package folder and its src folder), the main
# form is the one the program opens (``<form>_run()``), the name is the package's. IDE-only settings (run
# arguments, environment) may sit in ``.bloodwork/settings.toml``; nothing there is needed to build.

def blood_package_name(root: Path) -> str:
    import re
    try:
        m = re.search(r'name:\s*"([^"]+)"', (root / "package.blood").read_text(encoding="utf-8"))
    except OSError:
        m = None
    return m.group(1) if m else root.name


def blood_source_dirs(root: Path) -> list[Path]:
    import re
    dirs = [root]
    try:
        m = re.search(r'src:\s*"([^"]+)"', (root / "package.blood").read_text(encoding="utf-8"))
    except OSError:
        m = None
    if m and (root / m.group(1)).is_dir() and (root / m.group(1)).resolve() != root:
        dirs.append(root / m.group(1))
    return dirs


def blood_forms(root: Path) -> list[tuple[str, Path]]:
    """(form name, path) for every ``*.form`` of the package."""
    import json
    out = []
    for d in blood_source_dirs(root):
        for f in sorted(d.glob("*.form")):
            try:
                name = json.loads(f.read_text(encoding="utf-8")).get("name") or f.stem
            except (OSError, ValueError):
                name = f.stem
            out.append((name, f))
    return out


def blood_main_form(root: Path, forms: list[tuple[str, Path]]) -> str:
    """The form the program opens first: the first ``<form>_run()`` call in a file with ``fn main``."""
    import re
    by_fn = {re.sub(r"(?<=[a-z0-9])([A-Z])", r"_\1", n).lower(): n for n, _ in forms}
    for d in blood_source_dirs(root):
        for f in sorted(d.glob("*.blood")):
            if f.name.endswith(".gen.blood") or f.name.startswith(".") or not f.is_file():
                continue
            try:
                text = f.read_text(encoding="utf-8")
            except OSError:
                continue
            if not re.search(r"\bfn\s+main\s*\(", text):
                continue
            for m in re.finditer(r"\b(\w+)_run\s*\(", text):
                if m.group(1) in by_fn:
                    return by_fn[m.group(1)]
    return forms[0][0] if forms else "MainForm"


def blood_project_data(root: Path) -> dict:
    data: dict = {}
    from .paths import read_settings_text
    try:
        data = tomllib.loads(read_settings_text(root))
    except tomllib.TOMLDecodeError:
        data = {}
    forms = blood_forms(root)
    data.setdefault("project", {}).update({"kind": "blood", "name": blood_package_name(root),
                                           "main_form": blood_main_form(root, forms)})
    data["forms"] = {n: str(p.relative_to(root)) for n, p in forms}
    return data
