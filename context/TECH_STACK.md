---
DATE: 2026-07-15
STATUS: CANONICAL
---

# honeybee-ph — Tech Stack

## Runtime targets

- **IronPython 2.7** — the Rhino/Grasshopper runtime. Shipping code *must* load and run here. This constrains the language features you may use (see `CODING_STANDARDS.md`).
- **CPython ≥ 3.10** — the pip/PyPI and test/CI environment. `requires-python = ">=3.10"`.

Code is written to the intersection of both.

## Dependencies

Runtime (`pyproject.toml [project] dependencies`):

- `honeybee-core` — base Honeybee objects this package extends.
- `honeybee-energy` — energy objects `honeybee_energy_ph` / `honeybee_phhvac` extend.
- `PH-units` — unit parsing and IP↔SI conversion.

Dev extras (`[project.optional-dependencies] dev`): `black`, `coverage`, `pytest`, `pytest-cov`, plus the Grasshopper/Rhino type stubs (`Grasshopper-stubs`, `Rhino-stubs`, `GH-IO-stubs`, `GH-Util-stubs`).

## Packaging

- Build backend: **setuptools** (`setuptools>=68`, `wheel`).
- Packages discovered via `[tool.setuptools.packages.find]` (the five `honeybee_*` packages; `tests`, `docs`, `diagrams` excluded).
- `honeybee_ph_standards` ships its JSON via `[tool.setuptools.package-data]`.
- Published to PyPI as **`honeybee-ph`**.

## Testing

- **pytest + coverage** — `python3 -m coverage run` executes the configured
  full suite and `python3 -m coverage report` enforces the coverage floor.
- Coverage via `coverage` / `pytest-cov`; **`fail_under = 75`** is the
  repository-wide floor. New behavior still requires focused contract tests.
- CI runs both coverage commands; plain `python3 -m pytest` is useful for
  focused local checks but does not enforce the aggregate floor.
- `filterwarnings = ["error", ...]` — warnings are errors in the test suite.
- HTML coverage report → `_coverage_html/` (gitignored).
- Tests live under `tests/`, mirroring the package layout (`test_honeybee_ph/`, `test_honeybee_phhvac/`, etc.).

## Formatting & style

- **Black**, `line-length = 120`.

## Versioning & release

- Managed by **`bump-my-version`** (`[tool.bumpversion]`). Current version lives in `pyproject.toml` → `[project] version`.
- A push to `main` auto-releases a patch if anything shippable changed since the latest release tag, whichever push brought it (`bump:minor`/`bump:major` PR labels raise the level). Changes in `planning/`, `context/`, `docs/`, `tests/`, `.github/`, or markdown do not count (gated in `ci.yml`). A push that lands during a release makes that release's version push fail; the run of the later push then releases both changes, even if that push holds only docs.
- **A release that failed at the PyPI upload:** its tag is already pushed. Re-run the failed job, or run the CI workflow by hand on `main`. The job finds that the latest tag is missing from PyPI (`.github/scripts/is_on_pypi.py`), builds that tag and uploads it, without a new version. Anything merged after the tag needs one more run.
- **A release that reached PyPI but has no GitHub Release:** recover it the same way. The job finds the gap (`.github/scripts/has_github_release.py`) and creates the GitHub Release for that tag. Both checks look at the latest tag only: once a newer version is tagged, create the older GitHub Release by hand (`gh release create <tag> --verify-tag --generate-notes`). If PyPI or GitHub does not answer, the run stops before it changes anything.
- **Release runs wait in a queue** (`queue: max` on the job's `concurrency`), one at a time. GitHub's default keeps only one waiting run and cancels the others.
- **A run releases only code that it tested.** If newer shippable code is on `main` when a run reaches the release job, that run makes no new version, and the run of the newer commit releases both changes. This holds for a manual run too. A manual run or a re-run can still finish the latest tag, as described above. If the checks of the newer commit fail, nothing is released until a later push fixes them. If the newer commit has no run (`[skip ci]` in its message), run the CI workflow by hand on `main`.
- A version bump also rewrites the version pill in `docs/index.md` (see the `[[tool.bumpversion.files]]` entries) — that is why `docs/index.md` carries the version string.
- Tags: `v{version}`. Bump commits carry `[skip ci]` (`message` under `[tool.bumpversion]`); the release job checks the marker before it pushes.
- **`main` requires CI and allows auto-merge.** The ruleset *main: CI must pass* requires the `Tests`, `Lint` and `Downstream GH Smoke Tests` checks, so a PR can arm auto-merge and GitHub merges it once they pass. Repository admins (direct planning pushes) and the deploy key *Release bump (CI)* bypass it. The release job pushes the version commit and tag with that key (secret `RELEASE_DEPLOY_KEY`), because GitHub Actions' own token cannot bypass a repository ruleset. The key is written to disk only inside *Push version commit and tag*; checkout keeps no credentials, so the dependencies and build in the same job never see it. An empty secret, a removed or read-only key, or a missing bypass all fail the release at that step, before the PyPI upload: fix the key or the ruleset, then run the CI workflow by hand on `main`.

## CI

- `.github/workflows/ci.yml` — pytest + coverage, lint (`black`, `isort`, public-files check, `uv lock --check`), downstream `honeybee_grasshopper_ph` smoke tests, and PyPI release.
- `.github/workflows/notify-hub.yml` — notifies the ph-docs hub when docs change (triggers a docs-site rebuild).
- `.github/workflows/notify-schema-repo.yml` — notifies the schema repo.

## Docs

- `docs/` is a **spoke** in the ph-docs Astro hub (docs.passivehousetools.com). API reference is generated from source docstrings at build time; `docs/nav.yml` defines the sidebar. See `docs/.instructions.md`. Do not restructure `docs/` locally.
