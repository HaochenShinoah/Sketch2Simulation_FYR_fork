"""The tag branch of the chain's freeze page (amendment 70, 70.6, item 2; point 8, step 1, of
``briefs/FIRST_ATTEMPT_RISKS.md``).

Every other test of the chain hands it a stand-in page (``Hooks.freeze_md``), so
``freeze_page`` returns before it asks git for the tag. Here a made-up git repository in
``tmp_path`` stands in for the checkout (``run_case.REPO``), with a made-up page at
``docs/optimization/sprint/FREEZE.md`` and the tag ``test-freeze``, and no hooks, so the real
``git`` answers. No file of a test is read, no HYSYS starts and no model is called.
"""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.optim import c_r_helpers as helpers
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401 - the guard, autouse

run_case = helpers.load_run_case()

pytestmark = pytest.mark.skipif(
    shutil.which("git") is None, reason="git is not on PATH"
)

PAGE = Path("docs") / "optimization" / "sprint" / "FREEZE.md"
TAG = "test-freeze"
FROM_TAG = f"its copy at the tag {TAG}"
FROM_TREE = f"this checkout's page (the tag {TAG} does not exist)"


def git(repo: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    """A git command in a made-up repository, with no hook of the machine's own setup."""
    hooks = repo.parent / "no_hooks"
    hooks.mkdir(exist_ok=True)
    return subprocess.run(
        ["git", "-c", f"core.hooksPath={hooks}", "-C", str(repo), *args],
        capture_output=True,
        text=True,
        check=check,
        timeout=60,
    )


def made_up_repo(folder: Path) -> Path:
    folder.mkdir(parents=True)
    git(folder, "init", "-q")
    for key, value in (
        ("user.email", "c-r@example.invalid"),
        ("user.name", "C-R stand-in"),
        ("core.autocrlf", "false"),
        ("commit.gpgsign", "false"),
        ("tag.gpgsign", "false"),
    ):
        git(folder, "config", key, value)
    return folder


def write_page(repo: Path, text: str) -> str:
    path = repo / PAGE
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return text


def commit_all(repo: Path, message: str) -> str:
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--allow-empty", "-m", message)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def page_with(sections: dict[str, list[str]], marker: str) -> str:
    """A made-up page in the form of ``helpers.write_freeze_md``, with a marker in its title."""
    parts = [f"# Made-up freeze page ({marker})", ""]
    for heading, hashes in sections.items():
        parts += [
            f"## {heading}",
            "",
            *(f"| made-up file | {digest} |" for digest in hashes),
            "",
        ]
    parts += ["## Development cases", "", "none", ""]
    return "\n".join(parts)


def args_for(case: dict[str, Path]) -> argparse.Namespace:
    return argparse.Namespace(
        kind="test",
        case="madeup",
        image=case["image"],
        workbook=case["workbook"],
        answers=case["answers"],
        source_sheet=case["source"],
        reactions=None,
        variables=None,
        web_block_case=None,
        fake=True,
    )


@pytest.fixture
def checkout(tmp_path, monkeypatch):
    repo = made_up_repo(tmp_path / "checkout")
    monkeypatch.setattr(run_case, "REPO", repo)
    return repo


def test_the_page_comes_from_the_tag_when_the_tag_exists(checkout):
    tagged = write_page(
        checkout, page_with({"Test case madeup": ["0" * 64]}, "at the tag")
    )
    commit_all(checkout, "the made-up page")
    git(checkout, "tag", TAG)
    write_page(
        checkout,
        page_with({"Test case madeup": ["1" * 64]}, "a later edit, not committed"),
    )

    text, where_from = run_case.freeze_page(None)

    assert where_from == FROM_TAG
    assert text == tagged.strip()


def test_without_the_tag_the_page_comes_from_the_working_tree_and_says_so(checkout):
    write_page(checkout, page_with({"Test case madeup": ["0" * 64]}, "at the tag"))
    commit_all(checkout, "the made-up page")
    git(checkout, "tag", TAG)
    edited = write_page(
        checkout,
        page_with({"Test case madeup": ["1" * 64]}, "a later edit, not committed"),
    )
    git(checkout, "tag", "-d", TAG)

    text, where_from = run_case.freeze_page(None)

    assert where_from == FROM_TREE
    assert text == edited


def test_a_tag_on_a_commit_without_the_page_reads_none_and_the_check_fails(
    checkout, tmp_path
):
    (checkout / "README.md").write_text("made-up\n", encoding="utf-8")
    commit_all(checkout, "a commit without the page")
    git(checkout, "tag", TAG)
    case = helpers.make_case(tmp_path / "case")
    write_page(
        checkout,
        page_with(helpers.freeze_sections_of(case), "in the working tree only"),
    )

    text, where_from = run_case.freeze_page(None)
    ok, lines = run_case.freeze_check(args_for(case), None)

    assert (text, where_from) == (None, FROM_TAG)
    assert not ok
    assert f"FREEZE.md read: {FROM_TAG}" in lines
    assert (
        "FREEZE.md cannot be read or has no heading 'Development cases': FAILED"
        in lines
    )
    assert lines[-1] == "result: FAILED"


def test_the_check_finds_the_hashes_only_on_the_page_that_it_read(checkout, tmp_path):
    case = helpers.make_case(tmp_path / "case")
    write_page(checkout, page_with(helpers.freeze_sections_of(case), "at the tag"))
    head = commit_all(checkout, "the made-up page with the case's hashes")
    git(checkout, "tag", TAG)
    write_page(
        checkout,
        page_with({"Test case madeup": ["1" * 64]}, "a later edit, not committed"),
    )

    ok, lines = run_case.freeze_check(args_for(case), None)

    assert ok, lines
    assert f"commit: {head}" in lines
    assert f"FREEZE.md read: {FROM_TAG}" in lines
    assert sum("found in the section of the case" in line for line in lines) == 2
    assert lines[-1] == "result: pass"

    git(checkout, "tag", "-d", TAG)
    ok, lines = run_case.freeze_check(args_for(case), None)

    assert not ok
    assert f"FREEZE.md read: {FROM_TREE}" in lines
    assert any(
        line.startswith("image: sha256 ") and "NOT FOUND" in line for line in lines
    )
    assert lines[-1] == "result: FAILED"


def test_a_moved_tag_needs_the_forced_fetch_of_its_own_ref(tmp_path, monkeypatch):
    """Point 8, step 1, the fourth case: a tag moved on the remote with force is not moved
    by a plain ``git fetch --tags`` (git 2.20 and later), and the chain then reads the old
    page; the fetch of ``+refs/tags/test-freeze:refs/tags/test-freeze`` moves it."""
    origin = made_up_repo(tmp_path / "origin_work")
    write_page(origin, page_with({"Test case madeup": ["0" * 64]}, "first tag"))
    commit_all(origin, "the page at the first tag")
    git(origin, "tag", TAG)
    bare = tmp_path / "origin.git"
    git(origin, "clone", "-q", "--bare", str(origin), str(bare))
    clone = tmp_path / "clone"
    git(origin, "clone", "-q", str(bare), str(clone))
    git(clone, "config", "core.autocrlf", "false")
    monkeypatch.setattr(run_case, "REPO", clone)
    assert run_case.freeze_page(None)[0].startswith("# Made-up freeze page (first tag)")

    moved = write_page(origin, page_with({"Test case madeup": ["2" * 64]}, "moved tag"))
    commit_all(origin, "the page at the moved tag")
    git(origin, "tag", "-f", TAG)
    git(origin, "push", "-q", "--force", str(bare), f"+refs/tags/{TAG}:refs/tags/{TAG}")

    plain = git(clone, "fetch", "--tags", "origin", check=False)
    assert "would clobber existing tag" in plain.stderr or "rejected" in plain.stderr
    assert run_case.freeze_page(None)[0].startswith("# Made-up freeze page (first tag)")

    git(clone, "fetch", "origin", f"+refs/tags/{TAG}:refs/tags/{TAG}")
    text, where_from = run_case.freeze_page(None)
    assert where_from == FROM_TAG
    assert text == moved.strip()
