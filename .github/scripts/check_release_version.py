#!/usr/bin/env python3
"""Stop a release whose version number is too low for the Honeybee-PH file format it carries.

    python3 check_release_version.py <new version> <python file> <constant name>

PyPI never takes a version back. A missing 'bump:major' label would publish file format 2 as a 1.x
version, which every 1.x installation then accepts. The release job runs this before it pushes or publishes
anything. The same file is kept in Honeybee-PH, PHX and honeybee_grasshopper_ph. Standard library only.
"""

import re
import sys
from pathlib import Path


def problem(version: str, source: str, constant: str) -> str:
    """Return why this version cannot be released, or ''."""
    found = re.search(rf"^{constant} = (\d+)$", source, re.MULTILINE)
    if not found:
        return f"No line '{constant} = <number>' was found, so the file format is unknown."
    if int(version.split(".")[0]) < int(found.group(1)):
        return f"Version {version} cannot carry file format {found.group(1)}: the release needs the 'major' level."
    return ""


if __name__ == "__main__":
    new_version, path, name = sys.argv[1:]
    reason = problem(new_version, Path(path).read_text(encoding="utf-8"), name)
    if reason:
        sys.exit(
            f"::error::{reason} Nothing was pushed or published. Label the merged PR 'bump:major' (or choose "
            "'major' in the Grasshopper release), then start a new run."
        )
    print(f"{new_version} may be released")
