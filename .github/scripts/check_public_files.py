"""Fail when a tracked file holds a personal home path, a Dropbox path or an unlisted email address.

Every tracked file in this repository is public. This check catches the three kinds of private
detail a machine can recognise without a list of names: a home folder ('/Users/<name>',
'/home/<name>', 'C:\\Users\\<name>'), a path into a personal Dropbox folder, and an email
address that is not on the allow list below. It cannot recognise a client or project name; that is the
reviewer's job (REVIEW.md) and, on the maintainer's machine, a local warning hook.

    python .github/scripts/check_public_files.py            # every file in the index (CI)
    python .github/scripts/check_public_files.py --staged   # only the staged files (pre-commit)

Both modes read the content git stores (the index), not the working copy, so the hook checks
exactly what will be committed and a symlink is checked as the path it stores. Binary files are
skipped. Standard library only, Python 3.9 or newer, so the git hook can run it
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
    r"(?!(?:example|username|user|you|runner|me|name|shared)(?![\w.-]))\w[\w.-]*"
)
# -- A path into a Dropbox folder from any machine: the folder name (with a team or account suffix,
# -- as in 'Dropbox (Team)' or 'Dropbox-Personal'), a separator, then anything.
DROPBOX_PATH = re.compile(r"(?i)\bDropbox(?:\s*\([^)\n]*\)|-[\w-]+)?(?:\\\\|\\|/)+(?:\S|$)")
# -- The domain may be followed by Markdown emphasis (an underscore) but not by more domain characters.
EMAIL = re.compile(
    r"(?<![A-Za-z0-9.%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(?![A-Za-z0-9-])"
)

# -- Addresses that may appear: the project's own contact, bots, and documentation examples.
ALLOWED_EMAILS = {"phtools@bldgtyp.com", "noreply@anthropic.com"}
ALLOWED_EMAIL_DOMAINS = ("users.noreply.github.com", "example.com", "example.org", "example.net")

Finding = Tuple[str, int, str, str]


def _email_allowed(address: str) -> bool:
    address = address.lower().strip("_")
    return address in ALLOWED_EMAILS or address.rsplit("@", 1)[1] in ALLOWED_EMAIL_DOMAINS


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


def _git(*args: str, stdin: Optional[bytes] = None) -> bytes:
    return subprocess.run(["git", *args], input=stdin, capture_output=True, check=True).stdout


def _index_entries(staged: bool) -> List[Tuple[str, str]]:
    """(blob id, path) for each file in the index; with `staged`, only those staged for commit."""
    entries = []
    for record in _git("ls-files", "--stage", "-z").split(b"\0"):
        if not record:
            continue
        info, path = record.split(b"\t", 1)
        mode, blob, _ = info.split()
        if mode != b"160000":  # -- a submodule has no blob here
            entries.append((blob.decode(), path.decode("utf-8", "replace")))
    if staged:
        names = set(
            _git("diff", "--cached", "--name-only", "-z", "--diff-filter=ACMRT").decode("utf-8", "replace").split("\0")
        )
        entries = [entry for entry in entries if entry[1] in names]
    return entries


def _blobs(blob_ids: Sequence[str]) -> Iterator[bytes]:
    """The content of each blob, in order, from one `git cat-file --batch` call."""
    out = _git("cat-file", "--batch", stdin="".join(b + "\n" for b in blob_ids).encode())
    position = 0
    for _ in blob_ids:
        header_end = out.index(b"\n", position)
        size = int(out[position:header_end].split()[2])
        yield out[header_end + 1 : header_end + 1 + size]
        position = header_end + 1 + size + 1


def scan(staged: bool) -> List[Finding]:
    entries = _index_entries(staged)
    findings: List[Finding] = []
    for (_, name), data in zip(entries, _blobs([blob for blob, _ in entries])):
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
