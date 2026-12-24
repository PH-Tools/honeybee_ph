"""The release job's push step: the deploy key reaches the push alone, and version commits skip CI."""

import os
import stat
import subprocess
import textwrap
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent


def _script(step_name):
    """The shell script of one step of the release job."""
    lines = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8").splitlines()
    step = lines.index("      - name: " + step_name)
    start = lines.index("        run: |", step) + 1
    end = next((i for i in range(start, len(lines)) if not lines[i].strip()), len(lines))
    return textwrap.dedent("\n".join(lines[start:end]))


def _push(tmp_path, key, git_exit=0):
    """Run the push step with a stub git that records its arguments and what it could see."""
    bin_dir, runner_temp = tmp_path / "bin", tmp_path / "runner"
    bin_dir.mkdir()
    runner_temp.mkdir()
    record = tmp_path / "git-call"
    stub = bin_dir / "git"
    stub.write_text(textwrap.dedent("""\
            #!/bin/sh
            key="$RUNNER_TEMP/release_deploy_key"
            {{ echo "$*"; echo "$GIT_SSH_COMMAND"; cat "$key"; stat -c %a "$key" 2>/dev/null || stat -f %Lp "$key"; }} > "{record}"
            exit {code}
            """).format(record=record, code=git_exit))
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    env = dict(
        os.environ,
        PATH="{}:{}".format(bin_dir, os.environ["PATH"]),
        RUNNER_TEMP=str(runner_temp),
        RELEASE_DEPLOY_KEY=key,
        TAG="v2.0.1",
        GITHUB_SERVER_URL="https://example.com",
        GITHUB_REPOSITORY="PH-Tools/a-package",
    )
    done = subprocess.run(
        ["bash", "-e", "-c", _script("Push version commit and tag")], env=env, capture_output=True, text=True
    )
    call = record.read_text().splitlines() if record.exists() else None
    return done, call, runner_temp / "release_deploy_key"


def test_an_empty_secret_stops_before_git(tmp_path):
    done, call, key_file = _push(tmp_path, key="")
    assert done.returncode != 0 and "RELEASE_DEPLOY_KEY is empty" in done.stdout
    assert call is None and not key_file.exists()


@pytest.mark.parametrize("git_exit", [0, 1])
def test_the_key_is_used_for_the_push_alone_and_removed(tmp_path, git_exit):
    done, call, key_file = _push(tmp_path, key="-----BEGIN KEY-----\nsecret\n-----END KEY-----", git_exit=git_exit)
    assert (done.returncode == 0) == (git_exit == 0)
    args, ssh, key_text, mode = call[0], call[1], call[2:5], call[5]
    assert args == "push --atomic git@example.com:PH-Tools/a-package.git main v2.0.1"
    assert "-i {}".format(key_file) in ssh and "IdentitiesOnly=yes" in ssh
    assert key_text == ["-----BEGIN KEY-----", "secret", "-----END KEY-----"] and mode == "600"
    assert not key_file.exists()


@pytest.mark.parametrize(
    "message, passes", [("Bump version: 2.0.0 → 2.0.1 [skip ci]", True), ("Bump version: 2.0.0 → 2.0.1", False)]
)
def test_a_version_commit_without_the_marker_stops_the_release(tmp_path, message, passes):
    user = ["-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=tmp_path, check=True)
    subprocess.run(["git", *user, "commit", "-q", "--allow-empty", "-m", message], cwd=tmp_path, check=True)
    done = subprocess.run(
        ["bash", "-e", "-c", _script("Check the version commit skips CI")], cwd=tmp_path, capture_output=True, text=True
    )
    assert (done.returncode == 0) == passes
