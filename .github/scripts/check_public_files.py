"""Fail when a tracked file holds a personal home path, a Dropbox path or an unlisted email address.

Every tracked file in this repository is public. This check catches the three kinds of private
detail a machine can recognise without a list of names: a home folder ('/Users/<name>',
'/home/<name>', 'C:\\Users\\<name>'), a path into a personal Dropbox, and an email address
that is not on the allow list below. It cannot recognise a client or project name; that is the
reviewer's job (REVIEW.md) and, on the maintainer's machine, a local warning hook.

    python .github/scripts/check_public_files.py            # every tracked file (CI)
    python .github/scripts/check_public_files.py --staged   # the staged version of staged files

Binary files are skipped. Standard library only, Python 3.9 or newer, so the git hook can run it
on any python3.
"""

import argparse
import re
import subprocess
import sys
from typing import Iterator, List, Optional, Sequence, Tuple

# -- A home folder followed by a user name. Placeholders such as '/Users/<you>' or
# -- '/home/user' are not names, and '/home/runner' is the CI machine.
HOME_PATH = re.compile(
    r"(?i)(?:/Users/|/home/|[a-z]:(?:\\\\|\\|/)+Users(?:\\\\|\\|/)+)"
    r"(?!(?:example|username|user|you|runner|me|name|shared)(?![\w.-]))[a-z0-9_][\w.-]*"
)
# -- A path into a Dropbox folder, from any machine ('~/Dropbox/...', '\\Mac\Home\Dropbox\...').
DROPBOX_PATH = re.compile(r"(?i)\bDropbox(?:\\\\|\\|/)+[\w{(]")
EMAIL = re.compile(r"(?<![\w.%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")

# -- Addresses that may appear: the project's own contact, bots, and documentation examples.
ALLOWED_EMAILS = {"phtools@bldgtyp.com", "noreply@anthropic.com"}
ALLOWED_EMAIL_DOMAINS = ("users.noreply.github.com", "example.com", "example.org", "example.net")

Finding = Tuple[str, int, str, str]


def _email_allowed(address: str) -> bool:
    address = address.lower()
    return address in ALLOWED_EMAILS or address.endswith(ALLOWED_EMAIL_DOMAINS)


def scan_text(path: str, text: str) -> List[Finding]:
    """Return (path, line, kind, match) for each private detail in one file's text."""
    findings: List[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        for match in HOME_PATH.finditer(line):
            findings.append((path, number, "home path", match.group(0)))
        for match in DROPBOX_PATH.finditer(line):
            findings.append((path, number, "Dropbox path", match.group(0)))
        for match in EMAIL.finditer(line):
            if not _email_allowed(match.group(0)):
                findings.append((path, number, "email address", match.group(0)))
    return findings


def _git(*args: str) -> bytes:
    return subprocess.run(["git", *args], capture_output=True, check=True).stdout


def _files(staged: bool) -> Iterator[Tuple[str, bytes]]:
    if staged:
        names = _git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMR").split(b"\0")
    else:
        names = _git("ls-files", "-z").split(b"\0")
    for raw in names:
        if not raw:
            continue
        name = raw.decode("utf-8", "replace")
        try:
            data = _git("show", ":" + name) if staged else open(raw, "rb").read()
        except (OSError, subprocess.CalledProcessError):
            continue  # -- a deleted or unreadable path holds nothing to publish
        yield name, data


def scan(staged: bool) -> List[Finding]:
    findings: List[Finding] = []
    for name, data in _files(staged):
        findings.extend(scan_text(name, name))  # -- the path itself is public too
        if b"\0" in data[:8000]:
            continue
        findings.extend(scan_text(name, data.decode("utf-8", "replace")))
    return findings


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--staged", action="store_true", help="check the staged version of staged files")
    args = parser.parse_args(argv)
    findings = scan(args.staged)
    for path, number, kind, text in findings:
        print(f"{path}:{number}: {kind}: {text}")
    if findings:
        print(
            f"check_public_files: {len(findings)} private detail(s) found. Every tracked file is public:"
            " write '~' or '<repo>' for a home folder, describe a Dropbox file instead of linking it, and keep"
            " personal addresses out (CONTRIBUTING.md, 'Public repository')."
        )
        return 1
    print("check_public_files: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
