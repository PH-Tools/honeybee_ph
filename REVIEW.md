# Review instructions

Repository-wide calibration for pull-request reviews (`codex_pr_review.py`, `/code-review`).

## Severity calibration

- **P0 / P1 (Important, fix before merge):**
  - Client or project names, project numbers, street addresses, owners, personal home or Dropbox paths,
    personal email addresses, or results that describe a real project, in any tracked file: code, tests,
    fixtures (including the name, address and contact fields inside HBJSON, WUFI XML or METr JSON), docs or
    planning. Also in the PR title, body or commit messages. Licensed PHI, Phius or PHPP material in a
    tracked file. Cite `file:line` only; never quote the name, path or address in the review.
  - IronPython 2.7 incompatibility in shipping code, or an HBJSON serialization change that breaks loading
    older files (`CLAUDE.md`, hard rules 1 and 2).
- **P2:** A functional defect with a workaround, or a missing test for a stated behavior.
- **P3 (Nit):** Readability or consistency polish.
- **Pre-existing:** A defect already on `main`; mark it and do not block the merge.

## Do not report

- What CI already enforces: black, isort, `uv lock --check`, and `.github/scripts/check_public_files.py`
  (home paths, Dropbox paths, unlisted email addresses).
- Generated or vendored files: `uv.lock`, `docs/api_docs/`.

## Always check

- Every new or changed fixture, example and planning note for the private material listed under P0 / P1.
  The automated check cannot recognise a name; this review is where names are caught.
