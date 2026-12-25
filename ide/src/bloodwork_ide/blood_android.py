"""Android for Blood projects (package.blood): Bloodcell's own APK build, no Gradle.

A designer project (main_form.form) goes through bloodgen_android.generate; an app written with cell.Ui through
generate_app (its `impl cell.App for <Type>`). Then Bloodcell's tools/android/build-apk.sh makes the debug-signed
APK, with the project's assets/ folder in it. `prepare` returns the wrapper the runner's install / start / log
steps use, and the shell script that builds it."""
from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

from .paths import bloodcell_home, state_dir

CELL = bloodcell_home()


def is_blood(root) -> bool:
    return (Path(root) / "package.blood").is_file()


def _name(root: Path) -> str:
    m = re.search(r'name:\s*"([^"]+)"', (root / "package.blood").read_text(encoding="utf-8"))
    return m.group(1) if m else root.name


def _app_type(root: Path) -> str | None:
    for f in root.rglob("*.blood"):
        if any(p.startswith(".") for p in f.relative_to(root).parts):
            continue
        m = re.search(r"impl\s+cell\.App\s+for\s+(\w+)", f.read_text(encoding="utf-8"))
        if m:
            return m.group(1)
    return None


def prepare(root, abi: str = "arm64-v8a") -> tuple[SimpleNamespace, str]:
    """``abi``: "arm64-v8a" (phones) or "x86_64" (the emulator on a PC)."""
    from . import bloodcli, bloodgen_android
    root = Path(root)
    name = _name(root)
    from . import targets as T
    opts = T.load(root).android       # Project Options > Targets > Android (defaults from the package name)
    pkg_id = opts.package_id
    out = state_dir(root) / "android"
    blood_dir, apk_dir = out / "blood", out / ("apk" if abi == "arm64-v8a" else f"apk-{abi}")
    form = root / "main_form.form"
    if form.is_file():
        info = bloodgen_android.generate(form, bloodcli.form_json(form), blood_dir)
    else:
        t = _app_type(root)
        if t is None:
            raise RuntimeError("no form and no `impl cell.App for …` in this package: nothing to put on Android")
        info = bloodgen_android.generate_app(root, t, blood_dir)
    label = opts.app_name
    script = (f'set -e\ncd "{blood_dir}"\n"{bloodcli.blood_path()}" pkg lock\n'
              f'CELL_APP_DIR="{blood_dir}" CELL_APP_ROOT="{info["root"]}" CELL_APP_ID="{pkg_id}" CELL_APP_LABEL="{label}" '
              f'CELL_ABI="{abi}" CELL_OUT="{apk_dir}" CELL_ASSETS="{root / "assets"}" sh "{CELL / "tools/android/build-apk.sh"}"\n')
    wr = SimpleNamespace(dir=root, project_root=root, apk=apk_dir / "bloodcell.apk", apk_name=f"{name}.apk",
                         activity=f"{pkg_id}/dev.bloodcell.MainActivity",
                         abi=abi, options=SimpleNamespace(package_id=pkg_id, app_name=label, log_tag="cell", min_sdk=28))
    return wr, script
