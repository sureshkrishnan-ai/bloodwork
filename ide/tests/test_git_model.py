"""The Git pane's git layer (bloodwork_ide.git_model) on throwaway repositories."""

from __future__ import annotations

from pathlib import Path

import pytest

from bloodwork_ide import git_model as G

pytestmark = pytest.mark.skipif(not G.available(), reason="no git")


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    G.init(path)
    G.run(path, "config", "user.name", "Test")
    G.run(path, "config", "user.email", "test@example.invalid")
    G.run(path, "config", "commit.gpgsign", "false")
    G.run(path, "symbolic-ref", "HEAD", "refs/heads/main")
    return path


@pytest.fixture
def repo(tmp_path):
    r = make_repo(tmp_path / "work")
    (r / "a.txt").write_text("one\n")
    G.stage_all(r)
    G.commit(r, "first")
    return r


def test_parse_status_v2_records():
    out = "\0".join([
        "# branch.oid 1234", "# branch.head main", "# branch.upstream origin/main", "# branch.ab +2 -1",
        "1 .M N... 100644 100644 100644 aaa aaa src/main.blood",
        "1 A. N... 000000 100644 100644 000 bbb new file.blood",
        "2 R. N... 100644 100644 100644 ccc ccc R100 b.blood", "a.blood",
        "u UU N... 100644 100644 100644 100644 d e f conflict.blood",
        "? untracked dir/x.txt", "",
    ])
    st = G.parse_status(out)
    assert (st.branch, st.upstream, st.ahead, st.behind) == ("main", "origin/main", 2, 1)
    by = {c.path: c for c in st.changes}
    assert by["src/main.blood"].unstaged == "M" and not by["src/main.blood"].staged
    assert by["new file.blood"].staged == "A"
    assert by["b.blood"].staged == "R" and by["b.blood"].orig == "a.blood"
    assert by["conflict.blood"].conflict
    assert by["untracked dir/x.txt"].untracked
    assert [c.path for c in st.staged] == ["b.blood", "new file.blood"]
    assert {c.path for c in st.unstaged} == {"conflict.blood", "src/main.blood", "untracked dir/x.txt"}


def test_detached_and_initial_heads():
    st = G.parse_status("# branch.oid (initial)\0# branch.head (detached)\0")
    assert st.head == "" and st.branch == ""


def test_repo_root_from_a_subfolder(repo):
    (repo / "sub").mkdir()
    assert G.repo_root(repo / "sub") == repo.resolve()
    assert G.repo_root(repo.parent) is None


def test_stage_unstage_diff_commit(repo):
    (repo / "a.txt").write_text("one\ntwo\n")
    (repo / "b c.txt").write_text("new\n")
    st = G.status(repo)
    assert {c.path for c in st.unstaged} == {"a.txt", "b c.txt"}
    a = next(c for c in st.changes if c.path == "a.txt")
    assert "+two" in G.diff(repo, a, staged=False)
    new = next(c for c in st.changes if c.path == "b c.txt")
    assert "+new" in G.diff(repo, new, staged=False)
    G.stage(repo, ["a.txt", "b c.txt"])
    st = G.status(repo)
    assert {c.path for c in st.staged} == {"a.txt", "b c.txt"} and not st.unstaged
    assert "+two" in G.diff(repo, next(c for c in st.changes if c.path == "a.txt"), staged=True)
    G.unstage(repo, ["b c.txt"])
    st = G.status(repo)
    assert [c.path for c in st.staged] == ["a.txt"] and [c.path for c in st.unstaged] == ["b c.txt"]
    with pytest.raises(G.GitError):
        G.commit(repo, "   ")
    short = G.commit(repo, "second\n\nwith a body")
    assert short and G.last_message(repo) == "second\n\nwith a body"
    assert [c.subject for c in G.log(repo)] == ["second", "first"]
    G.commit(repo, "second, amended", amend=True)
    assert [c.subject for c in G.log(repo)] == ["second, amended", "first"]
    assert "a.txt" in G.show(repo, "HEAD")


def test_unstage_before_the_first_commit(tmp_path):
    r = make_repo(tmp_path / "fresh")
    (r / "x").write_text("x\n")
    G.stage(r, ["x"])
    assert [c.path for c in G.status(r).staged] == ["x"]
    G.unstage(r, ["x"], has_head=False)
    st = G.status(r)
    assert not st.staged and st.unstaged[0].untracked
    assert G.log(r) == []


def test_discard_restores_and_deletes(repo):
    (repo / "a.txt").write_text("changed\n")
    (repo / "junk.txt").write_text("junk\n")
    G.discard(repo, G.status(repo).unstaged)
    assert (repo / "a.txt").read_text() == "one\n"
    assert not (repo / "junk.txt").exists()
    assert G.status(repo).changes == []


def test_branches_switch_and_create(repo):
    G.create_branch(repo, "feature/x")
    assert G.status(repo).branch == "feature/x"
    names = {b.name: b for b in G.branches(repo)}
    assert names["feature/x"].current and not names["main"].current
    G.switch(repo, "main")
    assert G.status(repo).branch == "main"
    with pytest.raises(G.GitError):
        G.create_branch(repo, "bad name..")


def test_push_pull_fetch_with_a_local_remote(tmp_path, repo):
    remote = tmp_path / "remote.git"
    G.run(tmp_path, "init", "--quiet", "--bare", str(remote))
    G.run(repo, "remote", "add", "origin", str(remote))
    assert G.remotes(repo) == ["origin"]
    G.push(repo, set_upstream="origin")
    st = G.status(repo)
    assert st.upstream == "origin/main" and st.ahead == 0
    # a second clone pushes a commit; the first fetches, sees it behind, pulls (fast-forward)
    other = tmp_path / "other"
    G.run(tmp_path, "clone", "--quiet", "--branch", "main", str(remote), str(other))
    G.run(other, "config", "user.name", "Other")
    G.run(other, "config", "user.email", "other@example.invalid")
    (other / "a.txt").write_text("one\nfrom other\n")
    G.stage_all(other)
    G.commit(other, "from other")
    G.push(other)
    G.fetch(repo)
    assert G.status(repo).behind == 1
    G.pull(repo)
    assert (repo / "a.txt").read_text() == "one\nfrom other\n"
    assert any(b.remote and b.name == "origin/main" for b in G.branches(repo))


def test_an_untracked_folder_is_one_entry(repo):
    (repo / "newdir" / "deep").mkdir(parents=True)
    (repo / "newdir" / "x.blood").write_text("x\n")
    (repo / "newdir" / "deep" / "y.blood").write_text("y\n")
    st = G.status(repo)
    assert [c.path for c in st.unstaged] == ["newdir/"]
    text = G.diff(repo, st.unstaged[0], staged=False)
    assert "2 files" in text and "newdir/deep/y.blood" in text
    G.discard(repo, st.unstaged)
    assert not (repo / "newdir").exists()
    (repo / "newdir").mkdir()
    (repo / "newdir" / "x.blood").write_text("x\n")
    G.stage(repo, ["newdir/"])
    assert [c.path for c in G.status(repo).staged] == ["newdir/x.blood"]
