"""The Git pane (bloodwork_ide.git_pane) on a throwaway repository, git run inline (`sync=True`)."""

from __future__ import annotations

import pytest
from qtpy.QtCore import Qt

from bloodwork_ide import git_model as G

from test_git_model import make_repo

pytestmark = [pytest.mark.gui, pytest.mark.skipif(not G.available(), reason="no git")]


@pytest.fixture
def qapp():
    from qtpy.QtWidgets import QApplication
    return QApplication.instance() or QApplication([])


@pytest.fixture
def pane(qapp, tmp_path):
    from bloodwork_ide.git_pane import GitPane
    r = make_repo(tmp_path / "proj")
    (r / "main.blood").write_text("fn main() {}\n")
    G.stage_all(r)
    G.commit(r, "first")
    p = GitPane(sync=True)
    p.timer.stop()
    p.asked = []
    p.answer = True

    def confirm(title, text):
        p.asked.append(title)
        return p.answer
    p.confirm = confirm
    p.set_project(r)
    yield p
    p.stop()
    p.deleteLater()


def rows(p):
    """{group: [paths]} as the tree shows them."""
    out = {}
    for i in range(p.tree.topLevelItemCount()):
        top = p.tree.topLevelItem(i)
        g, _ = top.data(0, Qt.UserRole)
        out[g] = [top.child(k).data(0, Qt.UserRole)[1] for k in range(top.childCount())]
    return out


def select(p, group, path):
    p.tree.clearSelection()
    for i in range(p.tree.topLevelItemCount()):
        top = p.tree.topLevelItem(i)
        for k in range(top.childCount()):
            it = top.child(k)
            if it.data(0, Qt.UserRole) == (group, path):
                it.setSelected(True)
                p.tree.setCurrentItem(it)
                return it
    raise AssertionError(f"{group} {path} not shown: {rows(p)}")


def test_no_project_and_no_repository(qapp, tmp_path):
    from bloodwork_ide.git_pane import GitPane
    p = GitPane(sync=True)
    p.timer.stop()
    assert "Open a project" in p.note.text()
    (tmp_path / "plain").mkdir()
    p.set_project(tmp_path / "plain")
    assert "not in a git repository" in p.note.text()
    assert not p.init_btn.isHidden()
    p.confirm = lambda *a: True
    p.do_init()
    assert p.repo is not None and p.init_btn.isHidden()
    p.stop()


def test_changes_diff_stage_commit_history(pane):
    r = pane.repo
    assert pane.branch_btn.text() == "⎇ main"
    (r / "main.blood").write_text('fn main() { std.sys.Stdio.println("hi") }\n')
    (r / "new.blood").write_text("pub fn f() {}\n")
    pane.refresh()
    assert rows(pane) == {"staged": [], "unstaged": ["main.blood", "new.blood"]}
    select(pane, "unstaged", "main.blood")
    assert "+fn main() { std.sys.Stdio.println" in pane.diff.toPlainText()
    # double click stages; the staged diff shows the same change
    pane._double_clicked(select(pane, "unstaged", "main.blood"), 0)
    assert rows(pane) == {"staged": ["main.blood"], "unstaged": ["new.blood"]}
    select(pane, "staged", "main.blood")
    assert "println" in pane.diff.toPlainText()
    # an empty message does not commit
    pane.do_commit()
    assert "message" in pane.note.text() and len(G.log(r)) == 1
    pane.message.setPlainText("Say hi")
    pane.do_commit()
    assert [c.subject for c in G.log(r)] == ["Say hi", "first"]
    assert pane.message.toPlainText() == "" and rows(pane) == {"staged": [], "unstaged": ["new.blood"]}
    # nothing staged: commit asks to stage all
    pane.message.setPlainText("Add f")
    pane.do_commit()
    assert pane.asked[-1] == "Commit" and [c.subject for c in G.log(r)][0] == "Add f"
    # history tab
    pane.tabs.setCurrentIndex(1)
    assert pane.history.topLevelItemCount() == 3
    pane.history.setCurrentItem(pane.history.topLevelItem(0))
    assert "new.blood" in pane.diff.toPlainText()


def test_unstage_and_discard_ask_first(pane):
    r = pane.repo
    (r / "main.blood").write_text("changed\n")
    (r / "junk.txt").write_text("junk\n")
    pane.refresh()
    select(pane, "unstaged", "junk.txt")
    pane.answer = False
    pane.discard()
    assert (r / "junk.txt").exists() and pane.asked == ["Discard changes"]
    pane.answer = True
    pane.discard()
    assert not (r / "junk.txt").exists()
    pane.stage([pane._change("main.blood")])
    assert rows(pane)["staged"] == ["main.blood"]
    select(pane, "staged", "main.blood")
    pane.unstage()
    assert rows(pane) == {"staged": [], "unstaged": ["main.blood"]}


def test_amend_fills_the_last_message(pane):
    pane.amend.setChecked(True)
    assert pane.message.toPlainText() == "first"
    pane.message.setPlainText("first, reworded")
    pane.do_commit()
    assert [c.subject for c in G.log(pane.repo)] == ["first, reworded"]
    assert not pane.amend.isChecked()


def test_branches_and_publish_push_pull(pane, tmp_path):
    r = pane.repo
    pane.new_branch("feature")
    assert pane.state.branch == "feature" and pane.branch_btn.text() == "⎇ feature"
    pane.switch_branch("main")
    assert pane.state.branch == "main"
    # no remote: push says so and asks nothing
    pane.asked.clear()
    pane.do_push()
    assert "no remote" in pane.note.text() and pane.asked == []
    remote = tmp_path / "remote.git"
    G.run(tmp_path, "init", "--quiet", "--bare", str(remote))
    G.run(r, "remote", "add", "origin", str(remote))
    pane.refresh()
    assert pane.sync_label.text() == "not published"
    pane.answer = False
    pane.do_push()
    assert pane.asked[-1] == "Publish branch" and not pane.state.upstream
    pane.answer = True
    pane.do_push()
    assert pane.state.upstream == "origin/main" and pane.sync_label.text() == ""
    # a new commit: ahead 1, push asks, then pushes
    (r / "main.blood").write_text("two\n")
    G.stage_all(r)
    G.commit(r, "two")
    pane.refresh()
    assert pane.sync_label.text() == "↑1"
    pane.do_push()
    assert pane.asked[-1] == "Push" and pane.state.ahead == 0
    # up to date: pull asks, fast-forwards (nothing new)
    pane.do_pull()
    assert pane.asked[-1] == "Pull"
    pane.do_fetch()
    assert pane.state.behind == 0
