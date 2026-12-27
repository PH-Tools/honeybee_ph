"""The release job: what makes a run release, the deploy key reaches the push alone, and version commits skip CI."""

import os
import shutil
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


def _sync(tmp_path, commits, event="push", run_for=-1, tag="v1.0.0", diff_fails=False):
    """Run the sync step after 'commits' (each a list of files) landed on a tagged main.

    'run_for' picks the commit that started the run: 0 is the tagged one. Returns True if the run may release.
    """
    origin, runner, bin_dir = tmp_path / "origin", tmp_path / "runner", tmp_path / "bin"
    user = ["-c", "user.name=a", "-c", "user.email=a@example.com", "-c", "commit.gpgsign=false"]

    def commit(files):
        for name in files:
            (origin / name).parent.mkdir(parents=True, exist_ok=True)
            (origin / name).write_text(name + str(len(shas)))
        subprocess.run(["git", "add", "-A"], cwd=origin, check=True)
        subprocess.run(["git", *user, "commit", "-q", "-m", "a change"], cwd=origin, check=True)
        shas.append(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=origin, text=True).strip())

    shas = []
    subprocess.run(["git", "init", "-q", "-b", "main", str(origin)], check=True)
    commit(["honeybee_ph/model.py"])
    if tag:
        subprocess.run(["git", "tag", tag], cwd=origin, check=True)
    subprocess.run(["git", "clone", "-q", str(origin), str(runner)], check=True)
    for files in commits:
        commit(files)
    # -- A manual run asks PyPI for the latest tag. This stub answers that it is there.
    bin_dir.mkdir()
    (bin_dir / "python").write_text("#!/bin/sh\necho true\n")
    (bin_dir / "python").chmod(0o755)
    if diff_fails:
        (bin_dir / "git").write_text(f'#!/bin/sh\n[ "$1" = diff ] && exit 128\nexec "{shutil.which("git")}" "$@"\n')
        (bin_dir / "git").chmod(0o755)
    outputs = tmp_path / "outputs"
    env = dict(
        os.environ,
        PATH="{}:{}".format(bin_dir, os.environ["PATH"]),
        GITHUB_SHA=shas[run_for],
        GITHUB_EVENT_NAME=event,
        GITHUB_RUN_ATTEMPT="1",
        GITHUB_OUTPUT=str(outputs),
    )
    subprocess.run(["bash", "-e", "-c", _script("Sync to current main")], cwd=runner, env=env, check=True)
    return "nothing_to_release=true" not in outputs.read_text().splitlines()


@pytest.mark.parametrize(
    "commits, releases",
    [
        (
            [["honeybee_ph/new.py"], ["docs/guide.md", "tests/test_new.py"]],
            True,
        ),  # -- the code merge's own release failed
        (
            [
                ["planning/a.txt", "context/a.txt"],
                ["docs/a.png", ".github/a.yml", "tests/a.py", "honeybee_ph/README.md"],
            ],
            False,
        ),
        ([["honeybee_ph/docs/new.py"]], True),
    ],
)
def test_a_push_releases_what_changed_since_the_latest_tag(tmp_path, commits, releases):
    assert _sync(tmp_path, commits) == releases


@pytest.mark.parametrize("event", ["push", "workflow_dispatch"])
@pytest.mark.parametrize(
    "commits, run_for, releases",
    [
        ([["docs/guide.md"], ["honeybee_ph/new.py"]], 0, False),
        ([["docs/guide.md"], ["honeybee_ph/new.py"]], 1, False),
        # -- Unreleased code, a docs push, then newer code: the newest run releases all of it.
        ([["honeybee_ph/a.py"], ["docs/guide.md"], ["honeybee_ph/b.py"]], 2, False),
        ([["honeybee_ph/a.py"], ["docs/guide.md"], ["honeybee_ph/b.py"]], 3, True),
        # -- Two code pushes.
        ([["honeybee_ph/a.py"], ["honeybee_ph/b.py"]], 1, False),
        ([["honeybee_ph/a.py"], ["honeybee_ph/b.py"]], 2, True),
        ([["honeybee_ph/a.py"], ["docs/guide.md"]], 1, True),  # -- docs are not in the package: nothing to wait for
    ],
)
def test_a_run_leaves_code_it_did_not_test_to_that_code_s_own_run(tmp_path, event, commits, run_for, releases):
    assert _sync(tmp_path, commits, event=event, run_for=run_for) == releases


def test_a_run_releases_nothing_if_it_cannot_compare_with_newer_commits(tmp_path):
    assert not _sync(tmp_path, [["honeybee_ph/a.py"], ["docs/guide.md"]], run_for=1, diff_fails=True)


def test_every_waiting_release_run_is_kept():
    """A run that leaves newer code to its own run needs that run to still be there."""
    lines = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8").splitlines()
    start = lines.index("    concurrency:", lines.index("  bump-and-release:")) + 1
    assert "      queue: max" in lines[start : lines.index("    permissions:", start)]


@pytest.mark.parametrize("doubt", [{"tag": ""}, {"diff_fails": True}])
def test_a_push_releases_when_the_comparison_is_not_possible(tmp_path, doubt):
    assert _sync(tmp_path, [["docs/guide.md"]], **doubt)


@pytest.mark.parametrize("run_for, releases", [(0, False), (1, True)])
def test_a_manual_run_releases_any_commit_newer_than_the_tag(tmp_path, run_for, releases):
    assert _sync(tmp_path, [["docs/guide.md"]], event="workflow_dispatch", run_for=run_for) == releases
