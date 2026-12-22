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


def _sync_step():
    """The script of the release job's 'Sync to current main' step."""
    lines = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8").splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "id: sync") + 2
    end = next(i for i in range(start, len(lines)) if not lines[i].strip())
    return textwrap.dedent("\n".join(lines[start:end])).replace("python ", shlex.quote(sys.executable) + " ")


@pytest.mark.parametrize(
    "event, attempt, answer, expected",
    [
        ("push", 1, "false", ""),  # -- PyPI may not list a version it just received
        ("push", 2, "false", "v2.0.1"),
        ("workflow_dispatch", 1, "false", "v2.0.1"),
        ("workflow_dispatch", 1, "true", ""),
        ("workflow_dispatch", 1, None, "stops"),  # -- PyPI is down
    ],
)
def test_only_a_manual_run_or_a_re_run_finds_an_unpublished_tag(tmp_path, event, attempt, answer, expected):
    def git(*args, cwd):
        user = ["-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false"]
        done = subprocess.run(["git", *user, *args], cwd=cwd, check=True, capture_output=True, text=True)
        return done.stdout.strip()

    origin, clone, output = tmp_path / "origin", tmp_path / "clone", tmp_path / "output"
    (origin / ".github/scripts").mkdir(parents=True)
    reply = "raise SystemExit(1)" if answer is None else f"print('{answer}')"
    (origin / ".github/scripts/is_on_pypi.py").write_text(reply)
    git("init", "-q", "-b", "main", cwd=origin)
    git("add", "-A", cwd=origin)
    git("commit", "-q", "-m", "Bump version", cwd=origin)
    git("tag", "v2.0.1", cwd=origin)
    git("commit", "-q", "--allow-empty", "-m", "docs", cwd=origin)
    git("clone", "-q", str(origin), str(clone), cwd=tmp_path)

    env = dict(os.environ, GITHUB_OUTPUT=str(output), GITHUB_EVENT_NAME=event, GITHUB_RUN_ATTEMPT=str(attempt))
    env["GITHUB_SHA"] = git("rev-parse", "v2.0.1", cwd=clone)
    done = subprocess.run(["bash", "-e", "-c", _sync_step()], cwd=clone, env=env, capture_output=True, text=True)

    found = [line.split("=")[1] for line in output.read_text().splitlines() if line.startswith("unpublished_tag=")]
    assert ("stops" if done.returncode else "".join(found)) == expected
