#!/usr/bin/env python3
"""Print 'true' if a tag has a GitHub Release, 'false' if it does not.

    GH_TOKEN=... GITHUB_REPOSITORY=owner/repo python3 has_github_release.py <tag>

The release job uploads to PyPI before it creates the GitHub Release. If that
last step fails, a re-run or a manual run uses this to find a published version
whose GitHub Release is still missing. Any answer other than 200 or 404 stops
the run, so a GitHub outage is never read as "no release". Standard library only.
"""

import os
import sys
import urllib.error
import urllib.request


def has_github_release(tag: str, repository: str, token: str | None = None) -> bool:
    """Return True if the tag has a GitHub Release. Raises on any other error than 404."""
    request = urllib.request.Request(
        f"https://api.github.com/repos/{repository}/releases/tags/{tag}",
        headers={"Accept": "application/vnd.github+json"},
    )
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    try:
        with urllib.request.urlopen(request, timeout=30):
            return True
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return False
        raise


if __name__ == "__main__":
    tag = sys.argv[1]
    try:
        found = has_github_release(tag, os.environ["GITHUB_REPOSITORY"], os.environ.get("GH_TOKEN"))
        print("true" if found else "false")
    except (OSError, KeyError) as problem:
        sys.exit(
            f"::error::GitHub did not say whether {tag} has a release ({problem}). Nothing was pushed or "
            "published. Start the run again when https://www.githubstatus.com shows GitHub is up."
        )
