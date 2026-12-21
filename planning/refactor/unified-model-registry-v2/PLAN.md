# Execution plan for the implementing agent

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

Use the [tracker](STATUS.md) to select the first unfinished row. Carry one entity all the way through the three repositories before changing the next. The aim of each row is a demonstrable result in a real consumer. Keep branch heads synchronized and reviewable. Save the merge decision for the complete candidate.

## 00 Prepare three isolated checkouts

**Phase 00 issue** · To file. Create the umbrella and a separate new phase 00 issue using the [issue checklist](ISSUES.md). Record the URLs here and in the tracker before setup.

Read [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) for the failing subset operation, [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) for the seven shared HVAC categories, and [PHX #266](https://github.com/PH-Tools/PHX/issues/266) for an identity error that survives a successful read. Freeze examples of all three before changing dependencies.

1. Read each repository's local instructions, the glossary and the [prototype handoff](REFERENCE.md). Check its issues, main, outstanding PRs, active release runs and relevant installed versions. Document differences from the reviewed revisions. Preserve any other work in progress.
2. Reproduce the small v1 failure and the matching pilot success in separate processes. Record the three base SHAs and three reference SHAs. Keep a frozen v1 reader, representative v1 files, known failing cases and unmodified saved definitions. Never let the candidate silently replace the baseline environment.
3. Create **one new long-lived feature branch and worktree in each repo** from updated main. Suggested branch `codex/shared-collections-v2` in each. For example, from the parent of three clean repositories, with `V2_ROOT` set to a fresh directory outside them:

```sh
for repo in honeybee_ph honeybee_grasshopper_ph PHX; do
  git -C "$repo" fetch origin || exit 1
  git -C "$repo" worktree add -b codex/shared-collections-v2 "$V2_ROOT/$repo" origin/main || exit 1
done
```

   Check existing worktrees first. Resume recorded branches on later sessions. Do not merge the prototype wholesale. Port tested changes deliberately, reviewing intervening code on main. Use an independent worktree or commit series for review within a phase if helpful. The cumulative three-branch set remains the release candidate.
4. Use isolated project runtimes and Python 3.10 for Ladybug. Resolve all three sibling checkouts together, including the PHX subprocess. Verify package origins with `__file__` and wheel metadata. Repeat in clean wheel installs outside the checkouts. GH uses IronPython 2.7 and installed User Objects may embed older Python. Never deploy worktree files into the production installation to make tests pass.
5. Capture the [six-Room replay](GRASSHOPPER.md#3-synthetic-replay-with-explicit-expected-results), a no-component Python Model, one sparse assignment, two certified segments plus an excluded neighbor, and a large synthetic case. Keep production exemplars and any licensed data private. Agree on cold solve, partial solve, save/load, peak memory, raw and compressed file budgets before comparison. Record measurements and allowed variance.
6. Prove that CI can test matched candidate wheels **before** the first production PR. The existing consumer checks can select main or PyPI independently. Preserve old-reader tests as a separate explicit combination. Prepare the [release interlock](RELEASE.md) before any product merge.

## Repeat for each numbered entity

**Issue gate.** Before step 1 open a new [phase issue](ISSUES.md). Link it to the umbrella, predecessor, relevant reports and any companion issues. Add reciprocal links and update the tracker and phase brief. Resume the same ticket for the rest of that phase.

| Step | Work required in the active phase | Evidence to preserve |
|---|---|---|
| 1. Reproduce | Follow Create, Add, service and edits through a real saved definition, HB Model, live conversion, file conversion and one applicable target. Find all readers of the old API, including scripts and reports. | Failing fixture, source links, real before totals, current issue state and historical behavior to keep. |
| 2. Define | Specify physical key, child ownership, link cardinality, ordering, absence, attribution, copy semantics, transforms, conflict and warning rules. Compare against the [architecture](ARCHITECTURE.md). | Small truth table and assigned reviewer for any accounting change. |
| 3. Honeybee-PH | Introduce the protected value or collection, immutable editing operations, host-safe duplication and typed resolution. Implement v1 reads, standalone round trips, candidate writes, validation and deprecation tests together. | Golden dictionaries and actual JSON round trips, wrong-kind and conflict failures, parent and child identity tests. |
| 4. Grasshopper | Adapt all existing workers for this entity including less obvious setters and older positional scripts. Keep component ports, GUIDs, access modes, output order and graph order. | Native older canvas and current components, split and bypass, recomputation, null and tree matching, warnings observed, upstream unchanged. |
| 5. PHX | Resolve the original HB Room links before merge. Preserve certification partition and service. Validate final keys before updating. Test grouped and ungrouped outputs. | Both conversion routes, second import into the same destination, source unchanged, exported records or cell writes and refusal cases. |
| 6. Integrate | Run all three gates and all completed phases. Repeat from fresh packages. Review the coordinated diffs as a set. Update sample, migration map, deprecations, docs and tracker. | Three commit IDs plus results. Review any difference in calculated quantities before the next entity. |

Inside each phase test old reader, new reader and converter combinations deliberately. Red tests for a later, unported category belong in the tracker with their exact scope. Do not disable an earlier test or mark a phase verified on a failed boundary. If a shared fix is necessary, make the smallest change with a regression in the consuming phase. Record unrelated discoveries separately.

**Sequence reasoning.** Thermal Bridges establish the reference. Building Segments establish the certification boundary, then Foundations challenge sparse attachments. Ventilation exercises a service link and the known mixed-copy blocker. DHW stresses topology and fixes the copy path that also fails when applying PV. Renewables then test attribution. Supportive Devices and Exhaust Ventilators test two different grouping rules. Heating and Heat Pumps share the conditioning worker and final mechanical key space, so keep their cases adjacent but separate. See the [ten briefs](STATUS.md).

## Test gates at every checkpoint

- Honeybee-PH runs `.venv/bin/python -m coverage run` and `.venv/bin/python -m coverage report`. Observe the current repository threshold and any stricter issue-specific criteria. GH and PHX each run `.venv/bin/python -m pytest tests/`. Also run each repository's formatter, lint, typing, public-file and packaging gates as applicable. Record skips, deselections and unavailable hosts.
- For each entity compare zero, one, two and ten references, two equal-spec items under different IDs, conflicting definitions under one ID, order reversal, filters, both kinds of copy, and reloading twice. For geometry check a non-origin point after move, both rotations, reflection, scale and units conversion. Check actual quantities, not just object counts.
- Preserve both standalone and Model paths. Test claims on two certified segments, missing or unassigned hosts, and a neighbor outside scope. Compare v1 and v2 at authored assignment, converted graph and final file boundaries. Test connected exporter errors and refuse stale outputs.
- Run native checks in a disposable Rhino process with one empty unsaved document in metres and no project canvases. A second document in the same process is insufficient. Observe [native safety and limitations](NATIVE-REPLAY.md). Budget the real host and any required spreadsheet session before claiming a pass.

## Evidence record for each phase

Copy this outline into the phase brief as work proceeds. Link raw public fixtures and sanitized outputs or a private manifest entry.

```text
Date / phase / state / phase issue / parent / previous and next / related issues
HB, GH, PHX base and candidate commits / PRs
Interpreter, package origins, installed scripts and versions
Inputs and frozen baseline / expected intentional change
API and warning migration / serializer modes / schema revision
Live and file-based PHX results / final target evidence
Native graph and performance results / earlier phases replayed
Commands and results / known limitations / next owner and step
```

## Consumer checks before enabling reference-only files

The implementation belongs in the three tracked repositories. Include the following compatibility checks in the affected phase and rerun at integration. If another project needs a change, record the owner, required reader version and a fixture. Do not expand the three-repository change silently.

| Boundary | Evidence before enabling output |
|---|---|
| Schema and Python consumers | Coordinate `honeybee_ph_schema/ph.py` and `ph_hvac.py` with the versioned shapes. Validate examples generated by real serializers and malformed files. Verify the resolver catches cross-record errors beyond shape checks. |
| GH reports, HBPH+ and export workers | Audit complete-group reports including `reporting/build_thermal_bridges.py`. Exercise `write_metr_json.py`, `write_wuif_xml.py`, `write_PHPP.py` and `write_ppp.py` where applicable. Check the interpreter actually used, propagation of errors and absence of a stale success path. Preserve old script symbols and component GUIDs. Generate changed User Objects only through the supported GH workflow. Do not edit scraped `src/` files. |
| PH-Composer | Exercise its segment, Foundation, mechanical and array adapters. Preserve source Zone and run IDs, normalized comparisons, standalone exports and sparse renewable links. Check a saved input through HBJSON, reload and METr. |
| PH-Navigator, OpenPH and external scripts | Verify extraction and display for two equal names with different IDs, one central system and repeated links. Confirm tap and device totals. Never use name equality as proof of shared identity. |

## 11 Complete Model acceptance

**Phase 11 issue** · To file. [Create a new issue](ISSUES.md) before integrated testing. Link the parent, phase 10, all ten implementation results and related reports. Record the reciprocal URLs here and in the tracker.

Replay [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118), the complete [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) acceptance criteria and the repeated-import and destructive-merge examples in [PHX #266](https://github.com/PH-Tools/PHX/issues/266), [PHX #267](https://github.com/PH-Tools/PHX/issues/267) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) through the matched candidate. A fixed ticket is a regression case, not proof of this build.

Run all entities together after a clean install. Reproduce the original project-data tap change, mixed ventilation copy, PV identity loss and collection collisions against frozen input. Prove the corrected results in WUFI XML, METr JSON and applicable PHPP replay or other target. Include missing extensions and the bare Honeybee path. Confirm quantities, fRsi, system and child IDs, source-to-target references, allocations and warnings, including unchanged loads and occupancy. Check v1 templates and saved definitions without replacements or rewiring. Measure the large case again. Rehearse failure and recovery.

Only a reviewed candidate across all three heads can enter [phase 12](RELEASE.md). A change to any head after approval requires review of the delta and affected cross-repo evidence before the coordinated release.
