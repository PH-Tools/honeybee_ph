#!/usr/bin/env python3
"""Build wheels of PH-Tools packages that are not on PyPI yet, for CI to test against.

    python3 candidate_wheels.py <output folder> <repository or checkout folder>...

Honeybee-PH, PHX and the Grasshopper components sometimes change together, and a package that needs the
next major version of another cannot be installed from PyPI until that one is published. For each
repository name this builds the branch named like this pull request (HEAD_REF), else the integration
branch, else nothing: pip then uses PyPI. A checkout folder is built as it is.

A candidate is never mistaken for a release: its version ends in '+candidate.<commit>'. Its major version
is raised to CANDIDATE_MAJOR, because the release job writes the real version only after the merge.

In a GitHub Actions run every later pip call finds the wheels (PIP_FIND_LINKS) and must use them
(PIP_CONSTRAINT), even when PyPI has a newer release. The same file is kept in all three repositories.
Standard library only.
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

INTEGRATION_BRANCH = "refactor/shared-collections-v2"
CANDIDATE_MAJOR = 2


def candidate_version(released: str, commit: str) -> str:
    """'1.33.105' -> '2.0.0+candidate.<commit>'; a version already at the candidate major is kept."""
    base = released if int(released.split(".")[0]) >= CANDIDATE_MAJOR else f"{CANDIDATE_MAJOR}.0.0"
    return f"{base}+candidate.g{commit}"


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout.strip()


def _branch(url: str) -> str:
    """The branch to build, or '' when the repository has neither."""
    for name in (os.environ.get("HEAD_REF", ""), INTEGRATION_BRANCH):
        if name and _git("ls-remote", url, f"refs/heads/{name}"):
            return name
    return ""


def _build(checkout: Path, output: Path) -> None:
    project = checkout / "pyproject.toml"
    original = project.read_text(encoding="utf-8")
    found = re.search(r'^version = "([^"]+)"', original, re.MULTILINE)
    if not found:
        sys.exit(f"candidate_wheels: {project} has no 'version = \"...\"' line to stamp.")
    version = candidate_version(found.group(1), _git("-C", str(checkout), "rev-parse", "--short=9", "HEAD"))
    try:
        project.write_text(original[: found.start(1)] + version + original[found.end(1) :], encoding="utf-8")
        subprocess.run(
            [sys.executable, "-m", "pip", "wheel", "--no-deps", "--wheel-dir", str(output), str(checkout)], check=True
        )
    finally:
        project.write_text(original, encoding="utf-8")


def main(output: Path, sources: list[str]) -> None:
    output.mkdir(parents=True, exist_ok=True)
    for source in sources:
        if Path(source).is_dir():
            _build(Path(source).resolve(), output)  # -- pip reads a bare 'honeybee_ph' as the PyPI package
            continue
        url = f"https://github.com/PH-Tools/{source}"
        branch = _branch(url)
        if not branch:
            print(f"candidate_wheels: {source} has no candidate branch, so pip installs it from PyPI")
            continue
        print(f"candidate_wheels: {source} from branch {branch}")
        with tempfile.TemporaryDirectory() as folder:
            _git("clone", "--quiet", "--depth", "1", "--branch", branch, url, folder)
            _build(Path(folder), output)
    wheels = sorted(output.glob("*.whl"))
    if not wheels:
        return
    constraints = output / "constraints.txt"
    constraints.write_text("".join("{}=={}\n".format(*w.name.split("-")[:2]) for w in wheels), encoding="utf-8")
    print(constraints.read_text(encoding="utf-8"))
    if "GITHUB_ENV" in os.environ:
        with open(os.environ["GITHUB_ENV"], "a", encoding="utf-8") as env:
            env.write(f"PIP_FIND_LINKS={output}\nPIP_CONSTRAINT={constraints}\n")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve(), sys.argv[2:])
