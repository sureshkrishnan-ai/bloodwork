"""Projects > New Project: the gallery (categories, tiles, the chosen kind's facts), its keyboard, the remembered
choice, the suggested name, and creating Blood projects from the blank kinds and from a sample."""

import re
from pathlib import Path

import pytest
from qtpy.QtCore import Qt
from qtpy.QtWidgets import QApplication

from bloodwork_ide import new_project_gallery as G
from bloodwork_ide import paths

pytestmark = pytest.mark.gui


@pytest.fixture
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("BLOODWORK_STUDIO_CONFDIR", str(tmp_path / "conf"))
    monkeypatch.setenv("BLOODWORK_PROJECTS", str(tmp_path / "projects"))
    monkeypatch.delenv("SPYDER_CONFDIR", raising=False)
    a = QApplication.instance() or QApplication([])
    yield a


def gallery(root):
    return G.NewProjectGallery(None, root)


def key(w, k):
    from qtpy.QtTest import QTest
    QTest.keyClick(w, k)


def test_the_tiles_are_blood_kinds_and_samples(app, tmp_path):
    g = gallery(tmp_path)
    ids = {t.id for t in g.tiles}
    assert {"forms", "code", "tui", "console"} <= ids
    assert all(t.make.startswith(("blood:", "bsample:")) for t in g.tiles)
    titles = " ".join(t.title + " " + t.short + " " + t.description for t in g.tiles)
    for word in ("Rus" + "ty", "Blood" + "Shell", "Firmware", "cargo", "REST service"):
        assert word not in titles, word
    assert next(t for t in g.tiles if t.id == "code").title == "Bloodcell app in code"
    samples = [t for t in g.tiles if t.make.startswith("bsample:")]
    assert samples, "the sample projects are offered"
    assert all(Path(t.make.split(":", 1)[1]).parent in paths.sample_roots() for t in samples)


def test_categories_filter_and_facts_follow_the_tile(app, tmp_path):
    g = gallery(tmp_path)
    g.cats.setCurrentRow(G.CATEGORIES.index("Console"))
    vis = [t.id for t in g.visible_tiles()]
    assert "console" in vis and "forms" not in vis
    g.cats.setCurrentRow(G.CATEGORIES.index(G.ALL))
    assert g.select_tile("forms")
    assert "Runs on:" in g.facts.text() and "Palette:" in g.facts.text() and "Example:" in g.facts.text()
    assert g.where.text() == str(tmp_path / "projects" / "my-app")


def test_a_sample_suggests_a_short_name(app, tmp_path):
    """A sample tile's suggestion is my-<folder>, never my-<the sample's full path>."""
    g = gallery(tmp_path)
    sample = next(t for t in g.tiles if t.make.startswith("bsample:"))
    assert g.select_tile(sample.id)
    folder = Path(sample.make.split(":", 1)[1]).name
    want = "my-" + re.sub(r"[^a-z0-9_-]+", "-", folder.lower()).strip("-_")
    assert g._suggest(sample) == want
    assert "/" not in g._suggest(sample)
    assert G.NAME_RE.fullmatch(g._suggest(sample))
    assert g.name.placeholderText().startswith(want)
    assert g.target() == tmp_path / "projects" / want


def test_keyboard_arrows_and_enter(app, tmp_path):
    g = gallery(tmp_path)
    g.cats.setCurrentRow(0)
    g.show()
    g.list.setCurrentRow(0)
    first = g.current_tile().id
    g.list.setFocus()
    key(g.list, Qt.Key_Right)
    assert g.current_tile().id != first
    g.name.setText("Bad Name")
    key(g.list, Qt.Key_Return)
    assert g.created is None and "lowercase" in g.error.text()


def test_the_choice_is_remembered(app, tmp_path):
    g = gallery(tmp_path)
    g.cats.setCurrentRow(G.CATEGORIES.index("Console"))
    g.select_tile("console")
    g2 = gallery(tmp_path)
    assert g2.current_tile().id == "console"
    assert g2.cats.currentRow() == G.CATEGORIES.index("Console")


@pytest.mark.parametrize("kind", ["console", "code"])
def test_create_a_blank_blood_project(app, tmp_path, kind):
    g = gallery(tmp_path)
    assert g.select_tile(kind)
    g.name.setText("hello-app")
    g._ok()
    assert g.created and Path(g.created["dir"]) == tmp_path / "projects" / "hello-app"
    root = Path(g.created["dir"])
    pkg = (root / "package.blood").read_text(encoding="utf-8")
    assert 'name: "hello_app"' in pkg and 'entry: "hello_app.main"' in pkg
    main = (root / "main.blood").read_text(encoding="utf-8")
    assert main.startswith("namespace hello_app") and "fn main" in main
    if kind == "code":
        assert 'Dep { name: "bloodcell"' in pkg and "impl cell.App for App" in main
        assert "Blood" + "Shell" not in main


def test_create_from_a_sample_renames_the_package(app, tmp_path):
    g = gallery(tmp_path)
    sample = next(t for t in g.tiles if t.make.endswith("/calculator")) if any(
        t.make.endswith("/calculator") for t in g.tiles) else next(t for t in g.tiles if t.make.startswith("bsample:"))
    assert g.select_tile(sample.id)
    g.name.setText("my-calc")
    g._ok()
    root = Path(g.created["dir"])
    assert root == tmp_path / "projects" / "my-calc"
    pkg = (root / "package.blood").read_text(encoding="utf-8")
    assert 'name: "my_calc"' in pkg
    assert not (root / ".bloodwork").exists()
    ns = {m.group(1) for f in root.rglob("*.blood") if f.name != "package.blood"
          for m in [re.search(r"^namespace\s+(\S+)", f.read_text(encoding="utf-8"), re.M)] if m}
    assert ns <= {"my_calc"}


def test_an_existing_folder_is_refused(app, tmp_path):
    (tmp_path / "projects" / "taken").mkdir(parents=True)
    g = gallery(tmp_path)
    g.select_tile("console")
    g.name.setText("taken")
    g._ok()
    assert g.created is None and "already exists" in g.error.text()
