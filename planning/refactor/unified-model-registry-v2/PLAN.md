# Execution plan for the implementing agent

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

Use the [tracker](STATUS.md) to select the first unfinished row. Carry one entity all the way through the three repositories before changing the next. The aim of each row is a demonstrable result in a real consumer. Keep branch heads synchronized and reviewable. Save the merge decision for the complete candidate.

## 00 Prepare three isolated checkouts

**Phase 00 issue** · [#200](https://github.com/PH-Tools/honeybee_ph/issues/200), child of the umbrella [#199](https://github.com/PH-Tools/honeybee_ph/issues/199).

Read [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) for the failing subset operation, [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) for the seven shared HVAC categories, and [PHX #266](https://github.com/PH-Tools/PHX/issues/266) for an identity error that survives a successful read. Freeze examples of all three before changing dependencies.

1. Read each repository's local instructions, the glossary and the [prototype handoff](REFERENCE.md). Check its issues, main, outstanding PRs, active release runs and relevant installed versions. Document differences from the reviewed revisions. Preserve any other work in progress.
2. Reproduce the small v1 failure and the matching pilot success in separate processes. Record the three base SHAs and three reference SHAs. Keep a frozen v1 reader, representative v1 files, known failing cases and unmodified saved definitions. Never let the candidate silently replace the baseline environment.
3. Create **one new long-lived feature branch and worktree in each repo** from updated main. Branch `refactor/shared-collections-v2` in each. For example, from the parent of three clean repositories, with `V2_ROOT` set to a fresh directory outside them:

```sh
for repo in honeybee_ph honeybee_grasshopper_ph PHX; do
  git -C "$repo" fetch origin || exit 1
  git -C "$repo" worktree add -b refactor/shared-collections-v2 "$V2_ROOT/$repo" origin/main || exit 1
done
```

   Check existing worktrees first. Resume recorded branches on later sessions. Do not merge the prototype wholesale. Port tested changes deliberately, reviewing intervening code on main. Use an independent worktree or commit series for review within a phase if helpful. The cumulative three-branch set remains the release candidate.
4. Use isolated project runtimes and Python 3.10 for Ladybug. Resolve all three sibling checkouts together, including the PHX subprocess. Verify package origins with `__file__` and wheel metadata. Repeat in clean wheel installs outside the checkouts. GH uses IronPython 2.7 and installed User Objects may embed older Python. Never deploy worktree files into the production installation to make tests pass.
5. Capture the [six-Room replay](GRASSHOPPER.md#3-synthetic-replay-with-explicit-expected-results), a no-component Python Model, one sparse assignment, two certified segments plus an excluded neighbor, and a large synthetic case. Keep production exemplars and any licensed data private. Agree on cold solve, partial solve, save/load, peak memory, raw and compressed file budgets before comparison. Record measurements and allowed variance.
6. Prove that CI can test matched candidate wheels **before** the first production PR. The existing consumer checks can select main or PyPI independently. Preserve old-reader tests as a separate explicit combination. Prepare the [release interlock](RELEASE.md) before any product merge.

### Phase 00 record

Date 2026-12-21 · Implemented on branch · [#200](https://github.com/PH-Tools/honeybee_ph/issues/200) (closed) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · next [#202](https://github.com/PH-Tools/honeybee_ph/issues/202).

| Repo | Base | Integration head | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `af8e650` | `4b75ebc` | [#201](https://github.com/PH-Tools/honeybee_ph/pull/201) | 1572 passed, 3 xfailed, 83% coverage |
| PHX | `3d22a10` | `cdb21ea` | [PHX #277](https://github.com/PH-Tools/PHX/pull/277) | 1903 passed, 11 skipped, 1 deselected, 2 xfailed |
| Grasshopper | `5b35bb9` | `dfc4301` | [GH #119](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/119) | 175 passed, 1 xfailed |

- **Runtime.** Python 3.10.18. honeybee-core 1.64.68 in the Honeybee-PH lock, 1.64.93 for PHX and Grasshopper. Each worktree's environment resolves the sibling worktrees; origins checked with `__file__`. Grasshopper reads package data through `python_package_path`, so its environment links the sibling packages into site-packages rather than using an editable install.
- **Pilot.** The three bundle heads restored detached. Focused tests pass 40 + 6 + 10 = 56 of 56.
- **Frozen v1 failures.** Six tests: [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) segment conflict (01); shared Ventilation System written per HB Room (04); shared Hot Water System written per HB Room (05); HB Room duplicate mints a new Hot Water System ID and aliases its heater (05); `Model.duplicate()` turns 4 taps into 8 (05); PV loses its source ID, so a repeated import gives two devices and 2,000 kWh ([PHX #266](https://github.com/PH-Tools/PHX/issues/266), 06). The #118 test passes against the pilot.
- **Scale baseline.** `scripts/shared_collections_benchmark.py` in Honeybee-PH, with tracemalloc on, so compare runs on one machine only.

| Case | `to_dict` | `from_dict` | duplicate | move 10 m | HBJSON raw / gzip | Peak traced |
|---|---|---|---|---|---|---|
| 315 HB Rooms × 113 shared runs | 0.25 s | 0.57 s | 1.70 s | 2.71 s | 1.48 MB / 52 kB | 61 MB |
| 100 HB Rooms × 7 shared HVAC | 0.07 s | 0.19 s | 0.25 s | 0.21 s | 0.90 MB / 26 kB | 13 MB |

- **Review.** Codex `gpt-6.3-astra`, verified by Claude Sonnet: 2 P2 and 3 P3 across the three PRs, all fixed. The Grasshopper release workflow is now limited to `main`.
- **Deferred.** The six-Room fixture's expected results are v2 outcomes, so it grows entity by entity from phase 01. Native Rhino checks start with the phase 01 replay. No budget for allowed variance yet; phase 01 compares against the numbers above.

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

**Phase 11 issue** · [#225](https://github.com/PH-Tools/honeybee_ph/issues/225), child of [#199](https://github.com/PH-Tools/honeybee_ph/issues/199), after [#223](https://github.com/PH-Tools/honeybee_ph/issues/223).

**Carried from phase 10.** Heads: Honeybee-PH `388c5c0`, PHX `68177f7`, Grasshopper `445e098`.

- PHX #266, #267 and #259 were Ed's separate work and strict xfail baselines (8 tests) through phase 11, with #224. **Decided 2026-12-22:** they are fixed in v2, with #299 ([PHX #308](https://github.com/PH-Tools/PHX/pull/308)).
- Rulings still pending from Ed, all built as recommended: which shared items may serve two certified segments (refused when they carry distribution or would count twice: ducts, hot water piping, PV, supportive and exhaust devices; allowed for ductless ventilation, hot water plant, heaters and heat pumps); a Honeybee prefix makes a new installation; v1 hot water copies merge only when they share a pipe.
- `test_every_hvac_category.py` holds the #75 acceptance for the seven categories. Extend it with Thermal Bridges, Building Segments and Foundations for the combined fixture.
- The replay scripts each place one category into the Thermal Bridges fixture. No replay yet runs all of them in one definition, or opens Ed's own old canvases.

Replay [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118), the complete [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) acceptance criteria and the repeated-import and destructive-merge examples in [PHX #266](https://github.com/PH-Tools/PHX/issues/266), [PHX #267](https://github.com/PH-Tools/PHX/issues/267) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) through the matched candidate. A fixed ticket is a regression case, not proof of this build.

Run all entities together after a clean install. Reproduce the original project-data tap change, mixed ventilation copy, PV identity loss and collection collisions against frozen input. Prove the corrected results in WUFI XML, METr JSON and applicable PHPP replay or other target. Include missing extensions and the bare Honeybee path. Confirm quantities, fRsi, system and child IDs, source-to-target references, allocations and warnings, including unchanged loads and occupancy. Check v1 templates and saved definitions without replacements or rewiring. Measure the large case again. Rehearse failure and recovery.

Only a reviewed candidate across all three heads can enter [phase 12](RELEASE.md). A change to any head after approval requires review of the delta and affected cross-repo evidence before the coordinated release.

### File format record

Date 2026-12-22 · Implemented on branch · [#227](https://github.com/PH-Tools/honeybee_ph/issues/227) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#225](https://github.com/PH-Tools/honeybee_ph/issues/225).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `8836554` | `ddc07a4` | [#228](https://github.com/PH-Tools/honeybee_ph/pull/228) | 2168 passed |
| PHX | `01b6ad9` | `764aa2a` | [PHX #307](https://github.com/PH-Tools/PHX/pull/307) | 2214 passed, 11 skipped, 8 xfailed (tests only) |
| Grasshopper | `6cd30a7` | `8843778` | [GH #139](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/139) | 372 passed (developer scripts only) |

Ed's decisions, 2026-12-22. They replace the names used in the phase 01 to 11 records, which stay as written.

- **`building_segments`** replaces `bldg_segments` in the Model's `ph` properties of a v2 file. Released v1 requires the old key, so it stops. The v1 reader still reads it. Python names and Grasshopper components do not change.
- **`format_version`** replaces `registry_version` in `ph` and `ph_hvac`: one constant and one check, in `honeybee_ph_utils/format_version.py`. It goes up only when released readers can no longer read a new file correctly. Every later format must keep the key where it is.
- **A later format is refused before any extension reads the file.** Honeybee applies `energy` before `ph`, so a changed layout could fail there first. The message says the file is not damaged and gives the update steps for Rhino and for Python.
- **Rejected:** a placeholder heater or marker text under an old key, because it would stay in every file.
- **Removed:** the reader for files saved while only some categories had moved. No release wrote them and no committed fixture has them. All committed HBJSON fixtures are v1 files, so none was regenerated.
- **The leftover v1 stubs** `BldgSegment.thermal_bridges` and `add_new_thermal_bridge` stay as errors naming the replacement through 2.x and are removed in 3.0. The read-only errors and the v1 file reader stay.

**Evidence.** Released honeybee-ph 1.33.105 with PHX 1.61.37, in its own environment: loading a v2 HB Model stops with `Failed to apply ph properties to the Model: 'bldg_segments'`, for the ten-category model and for a plain one-room model. The WUFI, METr and PPP converters exit 1 and write nothing. The PHPP converter loads the file through the same function and was not run. A format 3 file stops the v2 converters with the update message. Format checks also pass under IronPython 2.7, and the ten-category and Thermal Bridge replays pass in Rhino.

**Found, not changed:** an HB Room saved on its own carries no version. Released v1 loads one saved by v2 without its Thermal Bridges and without a message; its other systems load. An HB Model exported with `ph_hvac` but not `ph` (`included_prop`, Python only) also lacks the key v1 requires, so v1 loads it with no systems. See [RELEASE.md](RELEASE.md#decisions-and-approvals-phase-12-needs), item 11.

### Phase 11 record

Date 2026-12-21 · Implemented on branch · [#225](https://github.com/PH-Tools/honeybee_ph/issues/225) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#223](https://github.com/PH-Tools/honeybee_ph/issues/223).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `388c5c0` | `8836554` | [#226](https://github.com/PH-Tools/honeybee_ph/pull/226) | 2153 passed (tests and benchmark only) |
| PHX | `68177f7` | `01b6ad9` | [PHX #303](https://github.com/PH-Tools/PHX/pull/303) | 2214 passed, 11 skipped, 8 xfailed |
| Grasshopper | `445e098` | `6cd30a7` | [GH #138](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/138) | 372 passed (developer script only) |

**One defect found, fixed on the branch.** WUFI XML and METr JSON wrote a Thermal Bridge's length without its quantity unless PHX had merged it with another ([PHX #302](https://github.com/PH-Tools/PHX/issues/302), also in released versions). Phase 01 stopped merging bridges that differ in fRsi, so on this branch two such bridges fell from 12 m to 6 m. Both writers now use length × quantity. **An existing model with a quantity other than 1 can export more ψL to WUFI or METr than before.**

**Evidence**

- *All ten kinds together.* PHX `tests/test_from_HBJSON/test_every_category.py`: the [six-HB-Room example](GRASSHOPPER.md#3-synthetic-replay-with-explicit-expected-results), nine routes (live, v2 file, a file written by released 1.33.105, duplicated, moved, reordered), grouped and ungrouped. Same devices, coverages, PV, service, ducts, pipes, taps, Foundation, ψL, fRsi, occupants and MEL in WUFI and METr. A second import adds nothing (PV aside, PHX #266). Honeybee-PH `test_every_hvac_category.py` covers the file, v1 reading and missing extensions.
- *Clean install.* Wheels built from the integration heads in a fresh environment, against released 1.33.105 / 1.61.37 with the same Honeybee versions. 17 public v1 files through WUFI XML (two settings), METr JSON, PPP and the PHPP replay: every value equal. Only running ID numbers and the export time differ. The private slab-on-grade PHPP replay passes. Bare PHX without Honeybee-PH converts v1 and v2 files alike.
- *Original failures.* Tap count (4, not 8), mixed ventilation copy and repeated import hold in the combined model. PV identity and the two collection defects were strict xfails in this phase (PHX #266, #267, #259), and pass since [PHX #308](https://github.com/PH-Tools/PHX/pull/308).
- *Saved definitions,* solved off canvas on the installed v1 and then on the worktree packages, nothing replaced or rewired, exports compared. The 2025 WUFI tutorial (120 script components, 11 in clusters) and the PHX test definition (145) give the same messages and values. The one difference is the cooling coverage typed in the PHX definition, which v1 ignored (phase 10). A 2023 tutorial fails on both, in the same 8 components, since older releases changed those.
- *Native.* `scripts/replay_every_category.py`: ten categories in one definition, Thermal Bridges added after Bldg Segment (GH #118), HB Move, partial solves, and the file converted by PHX in its own interpreter. The replays of phases 01 to 10 pass again, except the separate Thermal Bridge prefix replay, which was not rerun (no Honeybee-PH or Grasshopper package code changed).
- *Large case,* same machine, released v1 → candidate:

| Case | `to_dict` | `from_dict` | duplicate | move 10 m | HBJSON raw | Peak traced |
|---|---|---|---|---|---|---|
| 315 HB Rooms × 113 runs | 0.24 → 0.26 s | 0.57 → 0.46 s | 1.69 → 0.08 s | 2.66 → 1.95 s | 1.48 → 1.51 MB | 61 → 63 MB |
| 100 HB Rooms × 7 HVAC | 0.07 → 0.12 s | 0.19 → 0.14 s | 0.24 → 0.06 s | 0.19 → 0.11 s | 0.90 → 0.51 MB | 13 → 14 MB |

  PHX converts the 315-HB-Room file in 6.4 s (6.3 s released).
- *Failure and recovery.* See the [measured matrix](RELEASE.md#measured-in-phase-11).
- *Review.* Codex `gpt-6.3-astra` with a Claude verifier: no P0, P1 or P2 in the changes; 8 P3 on test strength, all fixed. One older PPP defect filed ([PHX #304](https://github.com/PH-Tools/PHX/issues/304)).

**Not covered.** No WUFI-Passive, METr or live Excel run. No PHPP tutorial definition, installer or Windows run. One Rhino version (8, macOS).

