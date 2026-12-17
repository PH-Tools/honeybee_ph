"""Tests for .github/scripts/check_public_files.py, the CI check that tracked files hold no private detail.

The private strings are assembled at run time so this file does not itself trip the check.
"""

import importlib.util
import pathlib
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
AT = "@"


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


def test_a_dropbox_path_fails():
    assert _kinds("open ~/" + "Drop" + "box/clients/model.xml") == ["Dropbox path"]


def test_an_unlisted_email_address_fails_and_listed_ones_pass():
    assert _kinds("ask jane.doe" + AT + "firm.com") == ["email address"]
    assert _kinds("phtools" + AT + "bldgtyp.com, 1+bot" + AT + "users.noreply.github.com, a" + AT + "example.com") == []


def test_the_tracked_tree_is_clean():
    result = subprocess.run([sys.executable, str(SCRIPT)], cwd=REPO, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout
