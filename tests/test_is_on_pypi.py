import importlib.util
import io
import json
import os
import shlex
import subprocess
import sys
import textwrap
import urllib.error
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location("is_on_pypi", ROOT / ".github" / "scripts" / "is_on_pypi.py")
script = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(script)
_release_spec = importlib.util.spec_from_file_location(
    "has_github_release", ROOT / ".github" / "scripts" / "has_github_release.py"
)
release_script = importlib.util.module_from_spec(_release_spec)
_release_spec.loader.exec_module(release_script)


def _answer(monkeypatch, *types, status=200):
    def urlopen(url, timeout):
        if status != 200:
            raise urllib.error.HTTPError(url, status, "", {}, None)
        return io.StringIO(json.dumps({"urls": [{"packagetype": t} for t in types]}))

    monkeypatch.setattr(script.urllib.request, "urlopen", urlopen)


def test_a_version_with_both_files_is_published(monkeypatch):
    _answer(monkeypatch, "bdist_wheel", "sdist")
    assert script.is_on_pypi("a-package", "2.0.1")


def test_a_missing_or_half_uploaded_version_is_not_published(monkeypatch):
    _answer(monkeypatch, status=404)
    assert not script.is_on_pypi("a-package", "2.0.1")
    _answer(monkeypatch, "bdist_wheel")
    assert not script.is_on_pypi("a-package", "2.0.1")


def test_a_pypi_outage_is_an_error_not_a_missing_version(monkeypatch):
    _answer(monkeypatch, status=503)
    with pytest.raises(urllib.error.HTTPError):
        script.is_on_pypi("a-package", "2.0.1")


def _release_answer(monkeypatch, status=200):
    def urlopen(request, timeout):
        assert request.full_url == "https://api.github.com/repos/owner/repo/releases/tags/v2.0.1"
        assert request.get_header("Authorization") == "Bearer token"
        if status != 200:
            raise urllib.error.HTTPError(request.full_url, status, "", {}, None)
        return io.StringIO("{}")

    monkeypatch.setattr(release_script.urllib.request, "urlopen", urlopen)


def test_a_tag_with_a_github_release_is_found(monkeypatch):
    _release_answer(monkeypatch)
    assert release_script.has_github_release("v2.0.1", "owner/repo", "token")


def test_a_tag_without_a_github_release_is_not_found(monkeypatch):
    _release_answer(monkeypatch, status=404)
    assert not release_script.has_github_release("v2.0.1", "owner/repo", "token")


def test_a_github_outage_is_an_error_not_a_missing_release(monkeypatch):
    _release_answer(monkeypatch, status=503)
    with pytest.raises(urllib.error.HTTPError):
        release_script.has_github_release("v2.0.1", "owner/repo", "token")


def _script(step_name):
    """The shell script of one step of the release job."""
    lines = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8").splitlines()
    step = lines.index("      - name: " + step_name)
    start = lines.index("        run: |", step) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].strip()), len(lines))
    return textwrap.dedent("\n".join(lines[start:end])).replace("python ", shlex.quote(sys.executable) + " ")


def _git(*args, cwd):
    user = ["-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false"]
    done = subprocess.run(["git", *user, *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


@pytest.mark.parametrize(
    "event, attempt, answer, release, expected",
    [
        ("push", 1, "false", "true", ""),  # -- PyPI may not list a version it just received
        ("push", 2, "false", "true", "v2.0.1"),
        ("workflow_dispatch", 1, "false", "true", "v2.0.1"),
        ("workflow_dispatch", 1, "true", "true", ""),
        # -- On PyPI but without a GitHub Release: the run creates it.
        ("workflow_dispatch", 1, "true", "false", "v2.0.1"),
        ("push", 2, "true", "false", "v2.0.1"),
        ("push", 1, "true", "false", ""),
        ("workflow_dispatch", 1, None, "true", "stops"),  # -- PyPI is down
        ("workflow_dispatch", 1, "true", None, "stops"),  # -- GitHub is down
        ("push", 2, "true", None, "stops"),
    ],
)
def test_only_a_manual_run_or_a_re_run_finds_an_unpublished_tag(tmp_path, event, attempt, answer, release, expected):
    origin, clone, output = tmp_path / "origin", tmp_path / "clone", tmp_path / "output"
    (origin / ".github/scripts").mkdir(parents=True)
    for name, value in (("is_on_pypi.py", answer), ("has_github_release.py", release)):
        reply = "raise SystemExit(1)" if value is None else f"print('{value}')"
        (origin / ".github/scripts" / name).write_text(reply)
    _git("init", "-q", "-b", "main", cwd=origin)
    _git("add", "-A", cwd=origin)
    _git("commit", "-q", "-m", "Bump version", cwd=origin)
    _git("tag", "v2.0.1", cwd=origin)
    _git("commit", "-q", "--allow-empty", "-m", "docs", cwd=origin)
    _git("clone", "-q", str(origin), str(clone), cwd=tmp_path)

    env = dict(os.environ, GITHUB_OUTPUT=str(output), GITHUB_EVENT_NAME=event, GITHUB_RUN_ATTEMPT=str(attempt))
    env["GITHUB_SHA"] = _git("rev-parse", "v2.0.1", cwd=clone)
    done = subprocess.run(
        ["bash", "-e", "-c", _script("Sync to current main")], cwd=clone, env=env, capture_output=True, text=True
    )

    found = [line.split("=")[1] for line in output.read_text().splitlines() if line.startswith("unpublished_tag=")]
    assert ("stops" if done.returncode else "".join(found)) == expected


@pytest.mark.parametrize("tagged_version, exit_code", [("2.0.1", 0), ("2.0.0", 1)])
def test_an_unpublished_tag_is_built_from_the_tag_and_only_if_it_holds_that_version(
    tmp_path, tagged_version, exit_code
):
    _git("init", "-q", "-b", "main", cwd=tmp_path)
    for version in (tagged_version, "2.0.2"):
        (tmp_path / "pyproject.toml").write_text(f'[project]\nversion = "{version}"\n')
        _git("add", "-A", cwd=tmp_path)
        _git("commit", "-q", "-m", version, cwd=tmp_path)
    _git("tag", "v2.0.1", "HEAD~1", cwd=tmp_path)

    env = dict(os.environ, TAG="v2.0.1")
    done = subprocess.run(["bash", "-e", "-c", _script("Check out the unpublished tag")], cwd=tmp_path, env=env)

    assert done.returncode == exit_code
    assert _git("rev-parse", "HEAD", cwd=tmp_path) == _git("rev-parse", "v2.0.1", cwd=tmp_path)
