import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"   # never the desktop (a wayland default aborts once WAYLAND_DISPLAY is dropped)
os.environ.pop("DISPLAY", None)
os.environ.pop("WAYLAND_DISPLAY", None)
# New projects made by tests never land in the real projects folder.
import tempfile  # noqa: E402
os.environ["BLOODWORK_PROJECTS"] = tempfile.mkdtemp(prefix="bloodwork-test-projects-")

from bloodwork_ide import bloodcli  # noqa: E402
from bloodwork_ide.launcher import fontconfig_workaround  # noqa: E402

# Qt segfaults on fallback glyphs with this machine's stale per-user fontconfig cache (the IDE's
# launcher uses a private cache; so do the tests).
_FC = Path(os.environ.get("BLOODWORK_TEST_FC", "/tmp")) / f"bloodwork-tests-fc-{os.getuid()}"
_FC.mkdir(parents=True, exist_ok=True)
fontconfig_workaround(_FC)

WORKSPACE = bloodcli.ide_dir()
#: Bloodwork's sample projects (Blood packages); tests read them and work on copies.
PROJECTS = ROOT.parent / "projects"


@pytest.fixture
def project_copy(tmp_path):
    """A copy of a sample project (designing and saving only, no build)."""
    def make(name: str) -> Path:
        dst = tmp_path / name
        shutil.copytree(PROJECTS / name, dst, ignore=shutil.ignore_patterns(
            ".bloodwork", ".blood", ".agent", "package.lock"))
        return dst
    return make


@pytest.fixture(scope="session")
def palette():
    from bloodwork_ide.design_model import Palette
    return Palette.load()


@pytest.fixture(scope="session", autouse=True)
def qapp():
    """One offscreen QApplication for the whole run (the designer's render paints with Qt)."""
    from qtpy.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])
