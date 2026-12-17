"""Tests for .github/scripts/check_public_files.py, the CI check that tracked files hold no private detail.

The private strings are assembled at run time so this file does not itself trip the check.
"""

import importlib.util
import pathlib
import shutil
import subprocess
import sys

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = REPO / ".github" / "scripts" / "check_public_files.py"

_spec = importlib.util.spec_from_file_location("check_public_files", SCRIPT)
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)

USERS = "/" + "Users" + "/"
HOME = "/" + "home" + "/"
DROPBOX = "Drop" + "box"
AT = "@"
BAD = "see " + USERS + "jdoe/model.hbjson\n"


def _kinds(text):
    return [kind for _, _, kind, _ in check.scan_text("f.md", text)]


@pytest.mark.parametrize(
    "text",
    [
        "see " + USERS + "jdoe/projects/model.hbjson",
        "installed in " + HOME + "jdoe/.local/lib",
        "C:" + "\\" + "Users" + "\\" + "jdoe" + "\\" + "Documents",
    ],
)
def test_a_home_folder_with_a_user_name_fails(text):
    assert _kinds(text) == ["home path"]


def test_placeholder_home_folders_pass():
    assert _kinds(USERS + "<you>/repo and " + HOME + "user/repo and " + HOME + "runner/work") == []


@pytest.mark.parametrize("child", ["clients/model.xml", ".hidden/a", "-folder/a", ""])
def test_a_dropbox_path_fails(child):
    assert _kinds("open ~/" + DROPBOX + "/" + child) == ["Dropbox path"]


def test_an_unlisted_email_address_fails_and_listed_ones_pass():
    assert _kinds("ask jane.doe" + AT + "firm.com") == ["email address"]
    assert _kinds("a" + AT + "notexample.com") == ["email address"]
    assert _kinds("phtools" + AT + "bldgtyp.com, 1+bot" + AT + "users.noreply.github.com, a" + AT + "example.com") == []


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _run_staged(repo):
    return subprocess.run([sys.executable, str(SCRIPT), "--staged"], cwd=repo, capture_output=True, text=True)


@pytest.fixture
def repo(tmp_path):
    if shutil.which("git") is None:
        pytest.skip("git is not installed")
    _git(tmp_path, "init", "-q")
    return tmp_path


def test_staged_mode_checks_the_staged_version_not_the_working_copy(repo):
    note = repo / "note.md"
    note.write_text(BAD)
    _git(repo, "add", "note.md")
    note.write_text("clean\n")
    assert _run_staged(repo).returncode == 1

    note.write_text("clean\n")
    _git(repo, "add", "note.md")
    note.write_text(BAD)
    assert _run_staged(repo).returncode == 0


def test_staged_mode_passes_a_staged_deletion(repo):
    (repo / "note.md").write_text("clean\n")
    _git(repo, "add", "note.md")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t" + AT + "example.com", "commit", "-q", "-m", "x")
    _git(repo, "rm", "-q", "note.md")
    assert _run_staged(repo).returncode == 0


def test_a_symlink_is_checked_as_the_path_it_stores(repo):
    (repo / "link").symlink_to(USERS + "jdoe/missing")
    _git(repo, "add", "link")
    assert subprocess.run([sys.executable, str(SCRIPT)], cwd=repo, capture_output=True).returncode == 1


def test_the_tracked_tree_is_clean():
    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=REPO, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
