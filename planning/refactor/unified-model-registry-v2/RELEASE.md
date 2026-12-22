# Migration and coordinated 2.0 release

DATE: 2026-12-20
STATUS: Complete
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

**Phase 12 issue** · [#230](https://github.com/PH-Tools/honeybee_ph/issues/230), child of [#199](https://github.com/PH-Tools/honeybee_ph/issues/199), after [#227](https://github.com/PH-Tools/honeybee_ph/issues/227) and [#225](https://github.com/PH-Tools/honeybee_ph/issues/225). Preparation started 2026-12-22. **Released on 2026-12-22** after the [manual checks](#manual-checks) and Ed's go: [record](#released-2026-12-22).

Use [HB #73](https://github.com/PH-Tools/honeybee_ph/issues/73) and [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) to explain why a valid-looking file can be incomplete. Verify [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) against saved scripts and [PHX #266](https://github.com/PH-Tools/PHX/issues/266) against the actual released converter before closing the rollout.

**Recommend 2.0.0 across all three products.** [Semantic Versioning](https://semver.org/#spec-item-8) bases a major increment on incompatible public API changes. A new feature count is irrelevant. A compatible internal rewrite or deprecation on its own would not require a major release. Make the following compatibility boundaries explicit in each changelog.

| Product | Breaking contract to document | What should still work |
|---|---|---|
| Honeybee-PH | Mutation through a shared dictionary or a child returned by a getter can no longer be assumed to work. A segment alone cannot enumerate new Room assignments. Prefixing can create a physical occurrence. | v1 HBJSON reads, documented standalone behavior, retained call signatures and guided migration of old access. |
| PHX | The supported Honeybee-PH runtime moves to 2.x. Identity conflicts and ambiguous credit that once produced a partial result can now fail conversion. | Users may feed v1 HBJSON directly to the v2 stack. Keep bare Honeybee imports and unaffected non-Honeybee workflows. |
| honeybee_grasshopper_ph | The supported installer, worker and Python object contracts change together. Scripts accessing old mutable values on wires need migration. | Existing standard definitions reopen with the same components, matching behavior and wires. |

If a product ultimately supports its full v1 contract, synchronized numbering is a distribution decision for that product. Review the compatibility matrix before approving the major labels. The **package major**, **HBJSON format marker**, **saved component script version** and **prototype marker** are separate. No automatic major change for unrelated dependencies.

## Deprecation contract for every entity

Inventory every changed import, property, setter, collection mutation, constructor, return value, dictionary field and helper. Record old expression, current result, replacement, behavior difference, warning type, first version, planned retirement and tests in the phase. Record unchanged paths explicitly. Use the existing HVAC migration wording as precedent. `honeybee_energy_ph/hvac/_base.py` now raises an exception. For a supported transition use the pilot's caller-directed `FutureWarning`, with the correct stack level and a test for the caller location.

- Give a concrete working replacement. Explain whether it returns a local assignment, group union or Model view. A legacy getter returning only old data must say so. Migrate internal and PHX readers first. Prevent an empty fallback from becoming a successful export.
- Keep old positional signatures needed by embedded scripts and safe forwarding adapters throughout 2.x where feasible. Cover direct set or dictionary writes, including existing `.add(...)` calls that bypass setters. Never let an apparent write to a detached copy succeed silently. If the intent cannot be expressed safely, issue a migration diagnostic and refuse the operation before data loss. Do not suppress all warnings at module scope.
- Show one useful GH runtime message per affected component or solve if the host filters Python warnings. Carry the same remedy into CLI and converter errors. Valid v1 file import should not flood users with warnings for internal adapter calls.
- Document retirement separately, preferably at a later major after a migration window. No blanket removals in this refactor. The [Thermal Bridge example](REFERENCE.md#script-migration) illustrates why individual call sites need a scope decision.

### Migration ledger to complete in each phase

| Retiring call or field | Replacement and scope | Warning or refusal | First release / retirement | Regression evidence |
|---|---|---|---|---|
| `BldgSegment.thermal_bridges` read | `ThermalBridgeCollection.for_rooms(rooms)` for a selected group | `SegmentThermalBridgesRemovedError` names the replacement (the pilot warned) | Raises since 2.0 / removed in 3.0 (Ed, 2026-12-22) | Verify warning location, one retained carrier and a later subset addition |
| `BldgSegment.add_new_thermal_bridge(tb)` | Assign `ph.thermal_bridges.with_added([tb])` to a duplicate | `SegmentThermalBridgesRemovedError` names the replacement; it leaves the input unchanged | Raises since 2.0 / removed in 3.0 (Ed, 2026-12-22) | Cover direct scripts and saved worker calls |
| `room.properties.ph.ph_bldg_segment.<field> = value` (any depth) | `seg = ph.ph_bldg_segment.duplicate()`, edit, assign `seg` to every HB Room of the group (`seg.as_read_only()` once to share one object) | `ReadOnlyError` (an `AttributeError`) naming the replacement; never a silent write | Phase 02, proposed 2.0 / permanent | `test_bldg_segment_sharing.py`, PHX and GH fixtures migrated |
| `ph.ph_foundations.append(f)` or any in-place edit of a held Foundation | `ph.add_foundation(f)`, `ph.remove_foundation(id)`, `ph.ph_foundations = [...]`; edit `f = foundation.duplicate()` and swap it in on each carrying HB Room | `ReadOnlyError` naming the replacement (v1 `append` silently did nothing) | Phase 03, proposed 2.0 / permanent | `test_foundation_sharing.py`, GH worker tests |
| `add_foundation(f)` replacing a different Foundation under a held identifier | `remove_foundation(id)` first | `ValueError` naming both and the differing fields | Phase 03, proposed 2.0 / permanent | `test_add_and_remove` |
| `.exhaust_vent_devices.add(...)` | Migrate the actual worker and provide a supported per-Room addition path | Design a safe adapter or actionable refusal before changing the returned set | Phase 08 / undecided | Direct mutation must never appear successful while dropping a device |

## Interchange matrix

| Producer | Consumer | Required result |
|---|---|---|
| Archived v1 Model or standalone HB Room | Supported v2 reader and PHX | Preserve valid topology, assignments and numeric results. Diagnose contradictions with source paths. Never require users to resave in v1 first. |
| Bare Honeybee or sparse historical extensions | v2 | Preserve the supported bare path, tolerate valid omission, reject a present broken reference. |
| v2 live graph | Matching v2 PHX | Resolve original HB Room links before merge, repeat without mutation. |
| v2 compact file | Matching fresh v2 process | One definition per typed ID and correct memberships after two JSON cycles. Verify file and live targets agree. |
| v2 compatibility projection (not built: D3 decided v2 writes only v2) | Frozen v1 reader | Materialize genuine inline data and legacy segment dictionaries. Verify target results and document any loss of editing semantics. Refuse a requested lossless downgrade that cannot be represented. |
| Reference-only output | Old or unknown reader | Stop before handoff or use a verified representable compatibility export. A v1 reader may report success with zero resources. |
| Mixed runtime packages | Worker, installer or converter | Check supported versions and required capabilities at entry, report detected and required versions and the upgrade path. Fail before writing or returning a stale output. |

**Measured in phase 01:** a released v1 reader loads a v2 file with Thermal Bridges and reports zero runs, without an error. The runtime version gate is therefore a release condition for every consumer. Use compact output in controlled tests first. For a verified v2 pipeline, target the [PRD](PRD.md#5-proposed-wire-format-and-compatibility) abridged contract. Keep compatibility output for unknown recipients where representable. Decide the public default for generic `Model.to_dict()` and HB Dump Objects before release. Neither knows an independent file recipient. Use an explicit whole-Model policy for selecting the projection. Honeybee calls extension and HB Room serializers separately. Demonstrate that they agree without a global mode, including selective exports, duplicate Models and two documents in one interpreter. A version marker only helps a reader that understands it.

### Measured in phase 11

Command-line converters, the ten-category model, each pair in its own environment (2026-12-21).

| Honeybee-PH | PHX | File | Result |
|---|---|---|---|
| v2 | v2 | v1 or v2 | Complete and equal |
| v1 | v1 | v2 | Phase 11: exit 0 with zero devices, bridges and Foundations, no warning. **Since 2026-12-22: stops with an error; nothing written** ([#227](https://github.com/PH-Tools/honeybee_ph/issues/227)) |
| v2 | v1 | any, even a plain one-zone model | Stops with an error; nothing written |
| v1 | v2 | any | Stops at import; nothing written |
| none | v2 | v1 or v2 | Bare conversion works |

- A v2 file with a lost link, a missing definition, a missing or a newer `format_version` is refused with a remedy, and earlier exports stay as they were.
- Reinstalling the released pair over the candidate leaves no v2 module behind, and v1 files convert as before. Files already saved in v2 then need a v2 reader.
- So mixed packages already fail loudly, though the messages do not say "update PHX". The silent case was a v2 file opened by a released v1 stack. The v2 file format now closes it: see the [file format record](PLAN.md#file-format-record). The v1 message is only `'bldg_segments'`, so the migration guide must explain it.

### Decisions and approvals phase 12 needs

**Decided by Ed, 2026-12-22**

| Subject | Decision |
|---|---|
| Version | 2.0.0 for Honeybee-PH, PHX and the Grasshopper components |
| File format | v2 files use `building_segments` and `format_version`, so released v1 stops ([record](PLAN.md#file-format-record)) |
| Leftover v1 stubs | Raise an error through 2.x, removed in 3.0 |
| PHX #259, #266, #267, #224, #299 | Fixed in 2.0 ([PHX #308](https://github.com/PH-Tools/PHX/pull/308)). Close them when it ships |
| Items over several certified segments | Allowed for every category, counted in full in each ([rule](STATUS.md#sharing-rule)) |
| Honeybee prefix | Makes new equipment, Foundations excepted |
| v1 hot water copies | Joined only when they share a pipe |
| Downstream tools | HBPH+ and honeybee-ph-schema on release day. PH-Navigator, PH-Composer and CarbonCheck follow |

**Still needed from Ed:** the go-ahead, after the [manual checks](#manual-checks), and a window with no other merges to the three `main` branches. He has not commented on the one PHX warning about shared items.

**Documented, not changed:** two files released v1 still opens incompletely without a message, HB Rooms saved on their own (Thermal Bridges missing) and an HB Model exported from Python with `ph_hvac` but not `ph` (all systems missing). Both are in the migration guide.

**Changes users will see,** for the migration guide: Thermal Bridge quantities now reach WUFI and METr (PHX #302). A cooling coverage typed in Create Space Conditioning System is applied. WUFI files with 200 kW or more of cooling no longer gain a dehumidification setting (PHX #235). A warning appears when heaters and heat pumps together cover more than 100% of a load. In-place edits of shared objects raise `ReadOnlyError`. An item on HB Rooms of two certified Building Segments counts in full in both cases, as in v1, and PHX now names such items in one warning. When cases share a dwelling and only one states its number of people, the others now keep the occupants derived from their HB People loads (v1 exported them with none). **Building Segments no longer shade each other by default.** PHX 1.61.31 (2026-12-20) to the last 1.x added every other segment, certified or not, to each case as shading. A model with several segments that relied on it now exports without it, so its solar gains rise. To keep it, set `_shade_between_segments` in Write WUFI XML Settings, or `shade_between_segments=True` in Python (PHX #312). The HB Model's orphaned shades are unchanged. Several cooling heat pumps, and merged range hoods or dryers, export different numbers (next table).

### Exported numbers that change with PHX #308 and #316

Measured on the integration branch before and after [PHX #308](https://github.com/PH-Tools/PHX/pull/308) (2026-12-22). The hood and dryer rows also include [PHX #316](https://github.com/PH-Tools/PHX/pull/316). The old numbers are the released behavior too. A model with one cooling heat pump, and at most one hood and one dryer object, is unchanged.

| Model | Before | After, the same in WUFI and METr | Issue |
|---|---|---|---|
| Recirculation 5 kW at COP 3, 500 m³/h, and 8 kW at COP 4, 800 m³/h, each covering 50% of cooling | WUFI 6.5 kW, COP 3.5, 650 m³/h. METr 8 kW, COP 4, 800 m³/h | 13 kW, COP 3.43, 1,300 m³/h | [#299](https://github.com/PH-Tools/PHX/issues/299) |
| Recirculation 5 kW at COP 3, and a panel at COP 5, 50% each | WUFI 7.5 kW, COP 3.5, panel COP 4.5. METr 5 kW, COP 3, panel COP 5 | 5 kW, COP 3, panel COP 5 | #299 |
| Four heat pumps of 100 kW, 25% each | WUFI three systems of 66.7 kW, 200 kW in all. METr 100 kW | WUFI three systems of 133.3 kW, 400 kW in all. METr 400 kW | #299 |
| Two range hoods, 100 and 200 m³/h, **default settings** | Two lines, 100 and 200 m³/h | One line of 150 m³/h | [#224](https://github.com/PH-Tools/PHX/issues/224) |
| Three range hoods of 100 m³/h, **default settings** | Three lines of 100 m³/h | One line of 100 m³/h | #224 |
| Two range hoods, 100 and 200 m³/h, exhaust merging on | One line of 300 m³/h | One line of 150 m³/h | [#224](https://github.com/PH-Tools/PHX/issues/224) |
| Three range hoods of 100 m³/h, exhaust merging on | One line of 300 m³/h | One line of 100 m³/h | #224 |

- **Cooling rule.** Per cooling mode, over the heat pumps that use it: capacity and airflow add up, the coil temperature is the lowest, and the COP is the one that uses the same electricity as the separate units, 1 / Σ(share / COP). A unit's share is its cooling coverage over the total, so enter real coverages: units all left at 100% count equally, whatever their size (PHX already warns above 100%).
- **Hood and dryer rule (Ed, 2026-12-22: follow Phius).** WUFI and METr always get at most one range hood line and one dryer line, at the average flow of one unit, weighted by quantity (Phius 2024 §1.4.4.10, Phius 2021 §6.7.4). Each line already stands for the building's whole annual cooking or dryer use, so a second line counted it again. **Models with several hood or dryer objects will show less exhaust than before.**
- **The exhaust merge option** now only decides whether user-defined devices share one line. Phius sums their flow by kind (bathroom, trash) with an explicit run time, so one line or several give the same exhaust volume. The help text of the Grasshopper component Write WUFI XML Settings still describes the old meaning; update it with the next User Object export.
- **WUFI files of 200 kW or more of recirculation cooling** are still split into systems under 200 kW, now sized per system. Supply-air cooling is not split ([#310](https://github.com/PH-Tools/PHX/issues/310), older).
- **Importing a WUFI file** with several cooling heat pumps in one system now divides the system's capacity and airflow between them. Before, each got the whole amount.
- **For scripts.** A repeated import no longer doubles PV ([#266](https://github.com/PH-Tools/PHX/issues/266)). `merge_all_devices` raises a `ValueError` when two device types share an identifier ([#267](https://github.com/PH-Tools/PHX/issues/267)), and a merge that fails leaves the collection as it was ([#259](https://github.com/PH-Tools/PHX/issues/259)). Adding two sets of cooling parameters with `+` sums capacity instead of averaging it.

## Release preparation, phase 12

2026-12-22 · [HB #231](https://github.com/PH-Tools/honeybee_ph/pull/231), [PHX #313](https://github.com/PH-Tools/PHX/pull/313), [GH #141](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/141) into the integration branches.

**Found while preparing**

- **Honeybee-PH would have been released as 1.33.106.** Its workflow read `bump:major` only from a merge commit, and `pr_merge.py` squashes. The label did not exist either. The workflow now uses PHX's rule, both labels exist, and all three workflows stop before publishing v2 code under a 1.x number.
- **Its release run would have failed.** The downstream test on `main` installed the 1.x Grasshopper components and PHX. It now uses the matching sibling branches while they exist.
- **The installer never upgraded an installed Honeybee-PH on Windows.** It ran pip through the Windows shell, which read the `>` in `honeybee-ph>=1.33.105` as a redirect. Reproduced and fixed with IronPython 2.7.12 on a Windows runner.
- **An installer file saved before 2.0 leaves a mixed set:** v1 libraries, which already satisfy its versions, and v2 components from `main`. It reports success. Every v2 component now stops with a message naming the new installer.

**Version limits.** PHX asks for `honeybee-ph>=2.0.0,<3`, and `requirements.txt` in the Grasshopper repository for both packages in the same range. The installer panel keeps `>=` without an upper limit: it always takes the components from `main`, so the newest libraries are the matching ones. PHX, the components and Honeybee-PH also check each other's installed code and say what to update.

**Continuous integration.** `.github/scripts/candidate_wheels.py` builds unpublished siblings as `2.0.0+candidate.g<commit>`. PHX and Grasshopper use only PyPI on `main`, so neither can be released ahead of what it needs.

**For users.** [Migration guide](https://github.com/PH-Tools/honeybee_ph/blob/refactor/shared-collections-v2/docs/migrating-to-2.md), `constraints-v1.txt` in Honeybee-PH, and `hbph_installer_v1.ghx`, which goes back to v1.46.0.

### Released, 2026-12-22

| Step | Pull request, reviewed head | Merged | Released | Checked |
|---|---|---|---|---|
| 1 · PHX 1.61.38 | [PHX #318](https://github.com/PH-Tools/PHX/pull/318), `fe36ea8` | `b3c34ce` | PyPI 1.61.38 | Clean install takes honeybee-ph 1.33.105 (`<2`) and converts a file |
| 3 · Honeybee-PH | [HB #236](https://github.com/PH-Tools/honeybee_ph/pull/236), `331ce4f` | `95474c8` | PyPI 2.0.0 | Clean install loads a v1 and a v2 file |
| 4 · PHX | [PHX #319](https://github.com/PH-Tools/PHX/pull/319), `acd34f4` | `67e247a` | PyPI 2.0.0 | Clean install takes honeybee-ph 2.0.0 and converts both files to WUFI, METr and PPP |
| 5, 6 · Grasshopper | [GH #144](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/144), `de6e03e` | On `main` | [v2.0.0](https://github.com/PH-Tools/honeybee_grasshopper_ph/releases/tag/v2.0.0) | Resolved 2.0.0 for both packages |
| 5, 6 · HBPH+ | [PR 14](https://github.com/PH-Tools/honeybee_grasshopper_ph_plus/pull/14), `c0b9759` | On `main` | [v2.0.0](https://github.com/PH-Tools/honeybee_grasshopper_ph_plus/releases/tag/v2.0.0) | 39 tests passed |
| 7 · Schema | [PR 1](https://github.com/PH-Tools/honeybee-ph-schema/pull/1), `fac52f5` | On `master` | Not versioned | 44 tests passed. A file written by the released 2.0.0 validates |

- **Released installers,** whole script outside Rhino on macOS: v1 to 2.0.0, back to v1 with `hbph_installer_v1.ghx`, and up again. Not run inside Rhino or on Windows after the release. The version tested on Windows differs only in version numbers.
- **One PHX lint run failed** because one runner still saw the old PyPI index, a minute after Honeybee-PH was published. It passed on a rerun.
- **The schema repository was not notified.** `notify-schema-repo.yml` runs when a release is published, but GitHub does not start workflows for releases made by another workflow's own token. Step 7 was wrong to rely on it. Nothing was missed: that run only rebuilds the schemas.
- **Still open:** [GH #103](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/103) (the installer checks versions, so a failed pip still passes when a new enough version was already there) and [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (done except its 100% test coverage criterion).

### Candidate, 2026-12-22

| Repository | `refactor/shared-collections-v2` | Checks |
|---|---|---|
| Honeybee-PH | `c96e581` (code as `c9f9a88`, documentation since) | 2175 passed |
| PHX | `6388fc5` | 2277 passed, 11 skipped, no known failures |
| honeybee_grasshopper_ph | `de6e03e` | 389 passed |
| HBPH+ ([PR 14](https://github.com/PH-Tools/honeybee_grasshopper_ph_plus/pull/14)) | `c0b9759` | Its own replay |
| honeybee-ph-schema ([PR 1](https://github.com/PH-Tools/honeybee-ph-schema/pull/1)) | `fac52f5` | 44 passed. A v1 and a v2 file from this candidate validate |

A change to any of them needs the affected checks again.

- **Installers,** whole script under IronPython 2.7, real pip and GitHub downloads, Rhino stubbed, on macOS and Windows: upgrade from v1, an old saved installer (mixed set, refused with the message) and back to v1. On macOS also a failed upgrade and a failed return, which leave the components alone. Both `.ghx` files open in Rhino 8.
- **Publishing order,** in clones with the real version bumps and packages: every stage gives a pair that exports or a pair that stops with an update message.
- **Exports,** released v1 against the candidate, every public HBJSON fixture through WUFI, METr and PPP: equal except the changes in the migration guide. Fixtures with ungrouped HB Rooms lose segment shading; with `shade_between_segments` on they are equal.
- **IronPython on macOS reports no exit status for pip.** The installers therefore check the installed version. A version that relied on the exit status stopped every Mac installation, and only the rehearsal showed it.

### Release runbook

Do not start without Ed's go. Record the merged commit and the published version at each step.

**Decided by Ed, 2026-12-22:** the open PHX pull requests from outside contributors wait until after 2.0.

Before step 1, settle the open PHX pull requests to `main` ([#305](https://github.com/PH-Tools/PHX/pull/305), [#306](https://github.com/PH-Tools/PHX/pull/306), [#314](https://github.com/PH-Tools/PHX/pull/314), [#315](https://github.com/PH-Tools/PHX/pull/315)). Each merge publishes a 1.61 patch, and they change code that v2 also changed. Bring what is still needed into the integration branch, or merge them after 2.0. If one ships first, step 1 takes the next number and `constraints-v1.txt` and `hbph_installer_v1.ghx` take its version.

1. **PHX 1.61.38,** on its own, a few minutes before the rest: `honeybee-ph>=1.33.102,<2` on `main`. Then pip never pairs the old PHX with Honeybee-PH 2 in a new environment, during the gap or later. Recommended. Without it a new `pip install PHX` between steps 3 and 4 gets a pair that stops with an update message. It cannot help an environment that already has an older PHX.
2. **Final PRs,** `refactor/shared-collections-v2` to `main` in the three repositories, after merging the current `main` into each. Label Honeybee-PH and PHX `bump:major`. All checks green on the reviewed heads.
3. **Honeybee-PH.** Merge. Wait for PyPI to show 2.0.0. Install it in a new environment and load a v1 and a v2 file.
4. **PHX.** On its PR run `uv lock`, now that 2.0.0 can be resolved, and push. Its checks then run against PyPI, because the Honeybee-PH branch is gone. Merge. Check the published wheel's requirement and convert both files.
5. **Grasshopper and HBPH+.** Merge both within minutes of each other: the installer takes both from `main`. From here old installers fetch v2 components.
6. **Dispatch the Grasshopper release** with level `major`. Check that it resolved 2.0.0 for both packages, then download the released installer and run it. Dispatch the HBPH+ release, also `major`, since it now needs 2.0.
7. **honeybee-ph-schema.** The Honeybee-PH release already notifies it. Merge its PR and check the run.
8. **Close out.** Close the fixed issues against their acceptance, remove `candidate_wheels.py` and the integration branch from the workflows, and update the context documents.

**If a step fails**

| Failure | State for users | Do |
|---|---|---|
| Honeybee-PH checks fail on `main` | Nothing published | Fix on a PR and merge, or revert the merge |
| Honeybee-PH published, PHX blocked | New installs of PHX get 1.61.38 with Honeybee-PH 1. An upgraded Honeybee-PH stops on export and says to update PHX | Fix PHX forward. If it takes more than a day, yank Honeybee-PH 2.0.0: pip then ignores it unless pinned |
| PHX published, Grasshopper blocked | Python users complete. The v1 installer brings v2 libraries with v1 components to anyone who installs fresh | Merge Grasshopper and HBPH+ first, fix the release workflow after |
| A defect in 2.0.0 | As found | Release 2.0.1. Users can go back with `hbph_installer_v1.ghx` or `constraints-v1.txt` |

Yanking is reversible and does not free the version number. Files already saved by v2 need v2.

### Manual checks

**Results, 2026-12-22.** Ed approved the release on 2026-12-22, PHX 1.61.38 first.

| Check | Result |
|---|---|
| 1 · METr | Passed on a real project: the v2 export matches the v1 export. The one difference added to the migration guide is a Foundation left without a name, `None` in v1 and `_unnamed_foundation_` plus an ID in v2 ([#235](https://github.com/PH-Tools/honeybee_ph/pull/235)) |
| 2 · WUFI-Passive | Not run. Ed accepts the METr result in its place: the WUFI file takes several hours to open |
| 3 · PHPP | Passed. Only the planned change to the tap count |
| 4 · Rhino on the Mac | Candidate installer worked in the normal Rhino. A definition last saved with v1.44.2 recomputed with no new messages. Ed then ran the return to v1, and v1 works |
| 5 · Windows | Not run |

What only Ed, or someone at the program, can confirm. The test kit is a local folder with the candidate packages, an installer for them and the installer back to v1. Work on a copy of a project. While the candidate is installed, do not edit the v1 checkouts: the deploy hook would copy v1 files over it. Finish by going back to v1, or the real 2.0.0 will count as already installed.

1. **METr:** open the candidate's export of a real project and compare it with the v1 export. Being done in its own thread, in the browser.
2. **WUFI-Passive:** open the same project's XML. No import errors, and the same case count, zones, systems, Thermal Bridges and results as the v1 export, except for the [listed changes](#exported-numbers-that-change-with-phx-308-and-316).
3. **PHPP:** write the project to an open workbook. Compare Areas, Ground, Ventilation, DHW and PV with a v1 export.
4. **Rhino on the Mac:** run the candidate installer in the normal Rhino, restart, open one real definition, recompute. No red components, no rewiring. Then run `hbph_installer_v1.ghx`, restart, and confirm v1 works again.
5. **Windows:** the same as 4 in a real Rhino, if a machine is available. The installer's code has been run on Windows, outside Rhino.

## Publication interlock

At the reviewed baselines Honeybee-PH and PHX publish automatically on shippable main merges. Both CI workflows support `bump:major` on the relevant PR. The GH release workflow is manually dispatched with `bump_level=major` and fetches the latest published versions before updating the component version and installer. PHX currently accepts `honeybee-ph>=1.33.102`. GH accepts `honeybee-ph>=1.33.77` and `PHX[all]>=1.61.14`. Existing unconstrained v1 consumers may resolve new packages unexpectedly. Changing future pins cannot repair historical distributions.

1. **Before any merge**, build and test matched candidate wheels, installer inputs, exporter subprocess and GH artifact in isolation. Test supported ranges such as `>=2,<3` on the v2 consumers and exact tested artifacts for the installer. Exercise incompatible pairs in clean processes. Provide a known-good v1 constraints file for recovery. Include the PHX bare-install and Honeybee-PH downstream wheel checks. Preserve real tests of historical consumers.
2. **Resolve the CI dependency cycle.** A PHX PR requiring unpublished Honeybee-PH 2 cannot rely on a default PyPI install. A Honeybee-PH PR tested solely against GH main may select incompatible 1.x dependencies. Use pinned candidate artifacts or reviewed sibling revisions in integration jobs. Keep the distinction between candidate and released artifacts visible. Rehearse a release hold or equivalent controlled staging if automatic publication could expose a broken pair. Stop the release if it cannot be made safe.
3. **Review as one set.** Prepare three linked PRs. Record exact reviewed heads, tests, schema and downstream reader readiness. Freeze unrelated release traffic. Obtain the coordinated go-ahead only after all ten rows and the combined candidate pass. No per-entity merges to main.
4. **Publish in dependency order.** Check the live workflow definitions and major labels before the first merge. Use the repository's guarded reviewed-head merge procedure. Publish Honeybee-PH, verify the actual wheel and metadata, then PHX against that wheel. Merge the ready GH branch and dispatch its major release only after verifying its resolved versions equal the approved set. Verify generated pins, installer, User Objects and subprocess. These actions are sequential across repositories. If any dependency changes, pause and retest. Never hand-edit generated version fields.
5. **Verify and recover.** In a new host open an old canvas and run a v1 file through installed v2 PHX. Compare a known v2 export in a second process. Record versions, hashes and actual results. If a step fails, halt new writes and further publication, retain dual readers for stranded files, restore the previous compatible set in a clean environment and retain originals. Do not assume reverting a commit withdraws a published wheel. Fix forward with reviewed releases where necessary.

After the install and rollback drills, update canonical context and migration docs in each repository. Close issues only against their own acceptance criteria. Archive the planning packet when the coordinated work is complete.
