#!/usr/bin/env python3
"""Print 'true' if a version is complete on PyPI (wheel and source archive), 'false' if it is not.

    python3 is_on_pypi.py <package> <version>

The release job pushes the version tag before it uploads. If the upload then fails, a re-run or a manual run
uses this to find a tagged version that never reached PyPI. Any answer other than 200 or 404 stops the run, so a
PyPI outage is never read as "not published". The same file is kept in Honeybee-PH and PHX. Standard library only.
"""

import json
import sys
import urllib.error
import urllib.request

REQUIRED = {"bdist_wheel", "sdist"}


def is_on_pypi(package: str, version: str) -> bool:
    """Return True if PyPI has both files of this version. Raises on any other error than 404."""
    try:
        with urllib.request.urlopen(f"https://pypi.org/pypi/{package}/{version}/json", timeout=30) as reply:
            files = json.load(reply)["urls"]
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise
    return REQUIRED <= {file["packagetype"] for file in files}


if __name__ == "__main__":
    name, number = sys.argv[1:]
    try:
        print("true" if is_on_pypi(name, number) else "false")
    except (OSError, ValueError, KeyError) as problem:
        sys.exit(
            f"::error::PyPI did not say whether {name} {number} is published ({problem}). Nothing was pushed or "
            "published. Start the run again when https://status.python.org shows PyPI is up."
        )
