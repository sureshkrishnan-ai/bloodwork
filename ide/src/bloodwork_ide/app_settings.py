"""Project > Options > Application, Version info and Run (Delphi's Project Options pages of the same names).

Saved into the project's ``.bloodwork/settings.toml`` (IDE-only settings: nothing there is needed to build):

    [application]          title, icon, app_id, categories, homepage, license
    [version]              build, auto_increment, company, description, copyright, trademarks, product_name,
                           comments, maintainer
    [run]                  args, working_dir, env

The version (major.minor.release) is the ``version`` of ``package.blood``. Writes go through tomlkit, so
comments and order survive.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from .paths import read_settings_text, write_settings_text

#: freedesktop main categories offered in the Application page.
CATEGORIES = ("Utility", "Office", "Development", "Education", "Game", "Graphics", "Network", "AudioVideo",
              "Science", "Settings", "System")
_APP_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*(\.[A-Za-z][A-Za-z0-9_-]*)+$")


@dataclass
class AppSettings:
    title: str = ""
    icon: str = ""
    app_id: str = ""
    categories: str = "Utility;"
    homepage: str = ""
    license: str = "MIT"
    major: int = 0
    minor: int = 1
    release: int = 0
    build: int = 0
    auto_increment: bool = False
    company: str = ""
    description: str = ""
    copyright: str = ""
    trademarks: str = ""
    product_name: str = ""
    comments: str = ""
    maintainer: str = ""
    args: list[str] = field(default_factory=list)
    working_dir: str = ""
    env: dict[str, str] = field(default_factory=dict)

    @property
    def version(self) -> str:
        return f"{self.major}.{self.minor}.{self.release}"

    @property
    def file_version(self) -> str:
        """Windows' four-part version (major.minor.release.build)."""
        return f"{self.version}.{self.build}"

    def errors(self) -> list[str]:
        out = []
        if self.app_id and not _APP_ID.match(self.app_id):
            out.append(f"Application id {self.app_id!r}: reverse domain, like dev.example.myapp.")
        for k in self.env:
            if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k):
                out.append(f"Environment variable {k!r}: letters, digits and _ only.")
        return out


def _package_version(root: Path) -> str | None:
    """The package version: ``version`` in package.blood."""
    try:
        text = (Path(root) / "package.blood").read_text(encoding="utf-8")
    except OSError:
        return None
    m = re.search(r'version:\s*"([^"]*)"', text)
    return m.group(1) if m else None


def load(root: str | Path) -> AppSettings:
    import tomllib
    root = Path(root)
    try:
        data = tomllib.loads(read_settings_text(root))
    except tomllib.TOMLDecodeError:
        data = {}
    a, v, r, d = (data.get(k) or {} for k in ("application", "version", "run", "deploy"))
    s = AppSettings()
    s.title = str(a.get("title", ""))
    s.icon = str(a.get("icon") or d.get("icon") or "")      # [deploy] icon: projects made before [application]
    s.app_id = str(a.get("app_id", ""))
    s.categories = str(a.get("categories") or d.get("categories") or s.categories)
    s.homepage = str(a.get("homepage", ""))
    s.license = str(a.get("license", s.license))
    m = re.match(r"^(\d+)\.(\d+)\.(\d+)", _package_version(root) or "")
    if m:
        s.major, s.minor, s.release = (int(x) for x in m.groups())
    s.build = int(v.get("build", 0) or 0)
    s.auto_increment = bool(v.get("auto_increment", False))
    for k in ("company", "description", "copyright", "trademarks", "product_name", "comments", "maintainer"):
        setattr(s, k, str(v.get(k) or (d.get(k) if k in ("description", "maintainer") else "") or ""))
    s.args = [str(x) for x in r.get("args", [])]
    s.working_dir = str(r.get("working_dir", ""))
    s.env = {str(k): str(x) for k, x in (r.get("env") or {}).items()}
    return s


def _set(table, key: str, value, default) -> None:
    """Writes ``key`` unless it is the default (then removes it)."""
    if value == default or value in ("", None):
        table.pop(key, None) if key in table else None
    else:
        table[key] = value


def save(root: str | Path, s: AppSettings) -> None:
    import tomlkit
    root = Path(root)
    doc = tomlkit.parse(read_settings_text(root))
    d = AppSettings()
    for name, keys in (("application", ("title", "version", "icon", "app_id", "categories", "homepage", "license")),
                       ("version", ("build", "auto_increment", "company", "description", "copyright", "trademarks",
                                    "product_name", "comments", "maintainer"))):
        t = doc.get(name)
        if t is None:
            t = tomlkit.table()
        for k in keys:
            _set(t, k, getattr(s, k), getattr(d, k))
        if len(t):
            doc[name] = t
        elif name in doc:
            del doc[name]
    if "deploy" in doc and "icon" in doc["deploy"] and s.icon:
        doc["deploy"]["icon"] = s.icon     # one icon: keep the old key in step
    run = doc.get("run")
    if run is None:
        run = tomlkit.table()
        doc["run"] = run
    run["args"] = list(s.args)
    _set(run, "working_dir", s.working_dir, "")
    if s.env:
        env = tomlkit.inline_table()
        env.update(s.env)
        run["env"] = env
    elif "env" in run:
        del run["env"]
    write_settings_text(root, tomlkit.dumps(doc))
    set_package_version(root, s.version)


def set_package_version(root: Path, version: str) -> bool:
    """``version`` in the project's package.blood."""
    pkg = Path(root) / "package.blood"
    try:
        text = pkg.read_text(encoding="utf-8")
    except OSError:
        return False
    new = re.sub(r'(version:\s*")[^"]*(")', lambda m: m.group(1) + version + m.group(2), text, count=1)
    if new == text:
        return False
    pkg.write_text(new, encoding="utf-8")
    return True


def bump_build(root: str | Path) -> int | None:
    """Build or Package with ``auto_increment``: the build number + 1 (saved). None when it is off."""
    s = load(root)
    if not s.auto_increment:
        return None
    s.build += 1
    save(root, s)
    return s.build
