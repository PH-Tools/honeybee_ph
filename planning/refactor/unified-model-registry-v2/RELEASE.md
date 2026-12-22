# Migration and coordinated 2.0 release

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

**Phase 12 issue** · To file. Before starting release execution, [create and link a new issue](ISSUES.md) for phase 12. Include the umbrella, phase 11, all three final PRs and the source reports. Record the reciprocal links here and in the tracker.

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

Ed decides these. The recommendation is what is built, where something is built.

1. **Go-ahead** to merge the three branches to `main` and publish. Merging Honeybee-PH or PHX to `main` publishes to PyPI at once.
2. **Version numbers.** 2.0.0 for all three (recommended), using the `bump:major` label and the Grasshopper workflow's `major` level.
3. **PHX #266, #267, #259 and #224: decided 2026-12-22.** Ed: fix them in v2, with #299, and release them together. Done on the branch in [PHX #308](https://github.com/PH-Tools/PHX/pull/308). Close the five issues when 2.0 is released.
4. **Items over two certified segments: decided by Ed 2026-12-22 and built.** Allowed for every category; see the [sharing rule](STATUS.md#sharing-rule). Still open: Ed has not commented on the one warning PHX gives.
5. **A nonblank Honeybee prefix makes a new installation** (Foundations excepted).
6. **v1 hot water copies** are joined only when they share a pipe.
7. **v2 files opened in v1:** decided 2026-12-22 and built. v2 files write `building_segments`, so released v1 stops ([file format record](PLAN.md#file-format-record)).
8. **Downstream readers:** PH-Navigator, PH-Composer, HBPH+, CarbonCheck and honeybee-ph-schema need a v2 reader (`building_segments`, `format_version`) before users feed them v2 files. Decide which must be ready on release day.
9. **PHX #299: decided 2026-12-22,** fixed on the branch with item 3. The numbers it changes are in [the table below](#exported-numbers-that-change-with-phx-308).
10. **Release window** with other traffic to the three `main` branches frozen, and one Rhino session for the installer and a real project canvas.
11. **Two files released v1 still opens incompletely, without a message:** HB Rooms saved on their own (Thermal Bridges missing) and an HB Model exported from Python with `ph_hvac` but not `ph` (all systems missing). Recommended: document both, since a complete HB Model is the way to share work.

**Changes users will see,** for the migration guide: Thermal Bridge quantities now reach WUFI and METr (PHX #302). A cooling coverage typed in Create Space Conditioning System is applied. WUFI files with 200 kW or more of cooling no longer gain a dehumidification setting (PHX #235). A warning appears when heaters and heat pumps together cover more than 100% of a load. In-place edits of shared objects raise `ReadOnlyError`. An item on HB Rooms of two certified Building Segments counts in full in both cases, as in v1, and PHX now names such items in one warning. When cases share a dwelling and only one states its number of people, the others now keep the occupants derived from their HB People loads (v1 exported them with none). Several cooling heat pumps, and merged range hoods or dryers, export different numbers (next table).

### Exported numbers that change with PHX #308

Measured on the integration branch before and after [PHX #308](https://github.com/PH-Tools/PHX/pull/308) (2026-12-22). The old numbers are the released behavior too. A model with one cooling heat pump, or with exhaust merging off, is unchanged.

| Model | Before | After, the same in WUFI and METr | Issue |
|---|---|---|---|
| Recirculation 5 kW at COP 3, 500 m³/h, and 8 kW at COP 4, 800 m³/h, each covering 50% of cooling | WUFI 6.5 kW, COP 3.5, 650 m³/h. METr 8 kW, COP 4, 800 m³/h | 13 kW, COP 3.43, 1,300 m³/h | [#299](https://github.com/PH-Tools/PHX/issues/299) |
| Recirculation 5 kW at COP 3, and a panel at COP 5, 50% each | WUFI 7.5 kW, COP 3.5, panel COP 4.5. METr 5 kW, COP 3, panel COP 5 | 5 kW, COP 3, panel COP 5 | #299 |
| Four heat pumps of 100 kW, 25% each | WUFI three systems of 66.7 kW, 200 kW in all. METr 100 kW | WUFI three systems of 133.3 kW, 400 kW in all. METr 400 kW | #299 |
| Two range hoods, 100 and 200 m³/h, exhaust merging on | One line of 300 m³/h | One line of 150 m³/h | [#224](https://github.com/PH-Tools/PHX/issues/224) |
| Three range hoods of 100 m³/h, exhaust merging on | One line of 300 m³/h | One line of 100 m³/h | #224 |

- **Cooling rule.** Per cooling mode, over the heat pumps that use it: capacity and airflow add up, the coil temperature is the lowest, and the COP is the one that uses the same electricity as the separate units, 1 / Σ(share / COP). A unit's share is its cooling coverage over the total, so enter real coverages: units all left at 100% count equally, whatever their size (PHX already warns above 100%).
- **Hood and dryer rule.** One line per type at the average flow of one unit, weighted by quantity (Phius 2024 §1.4.4.10, Phius 2021 §6.7.4). User-defined exhaust still writes the total flow.
- **WUFI files of 200 kW or more of recirculation cooling** are still split into systems under 200 kW, now sized per system. Supply-air cooling is not split ([#310](https://github.com/PH-Tools/PHX/issues/310), older).
- **Still open, Ed to decide:** with exhaust merging off, the default, several hood or dryer objects still write one line each, while Phius asks for one line per type.
- **Importing a WUFI file** with several cooling heat pumps in one system now divides the system's capacity and airflow between them. Before, each got the whole amount.
- **For scripts.** A repeated import no longer doubles PV ([#266](https://github.com/PH-Tools/PHX/issues/266)). `merge_all_devices` raises a `ValueError` when two device types share an identifier ([#267](https://github.com/PH-Tools/PHX/issues/267)), and a merge that fails leaves the collection as it was ([#259](https://github.com/PH-Tools/PHX/issues/259)). Adding two sets of cooling parameters with `+` sums capacity instead of averaging it.

## Publication interlock

At the reviewed baselines Honeybee-PH and PHX publish automatically on shippable main merges. Both CI workflows support `bump:major` on the relevant PR. The GH release workflow is manually dispatched with `bump_level=major` and fetches the latest published versions before updating the component version and installer. PHX currently accepts `honeybee-ph>=1.33.102`. GH accepts `honeybee-ph>=1.33.77` and `PHX[all]>=1.61.14`. Existing unconstrained v1 consumers may resolve new packages unexpectedly. Changing future pins cannot repair historical distributions.

1. **Before any merge**, build and test matched candidate wheels, installer inputs, exporter subprocess and GH artifact in isolation. Test supported ranges such as `>=2,<3` on the v2 consumers and exact tested artifacts for the installer. Exercise incompatible pairs in clean processes. Provide a known-good v1 constraints file for recovery. Include the PHX bare-install and Honeybee-PH downstream wheel checks. Preserve real tests of historical consumers.
2. **Resolve the CI dependency cycle.** A PHX PR requiring unpublished Honeybee-PH 2 cannot rely on a default PyPI install. A Honeybee-PH PR tested solely against GH main may select incompatible 1.x dependencies. Use pinned candidate artifacts or reviewed sibling revisions in integration jobs. Keep the distinction between candidate and released artifacts visible. Rehearse a release hold or equivalent controlled staging if automatic publication could expose a broken pair. Stop the release if it cannot be made safe.
3. **Review as one set.** Prepare three linked PRs. Record exact reviewed heads, tests, schema and downstream reader readiness. Freeze unrelated release traffic. Obtain the coordinated go-ahead only after all ten rows and the combined candidate pass. No per-entity merges to main.
4. **Publish in dependency order.** Check the live workflow definitions and major labels before the first merge. Use the repository's guarded reviewed-head merge procedure. Publish Honeybee-PH, verify the actual wheel and metadata, then PHX against that wheel. Merge the ready GH branch and dispatch its major release only after verifying its resolved versions equal the approved set. Verify generated pins, installer, User Objects and subprocess. These actions are sequential across repositories. If any dependency changes, pause and retest. Never hand-edit generated version fields.
5. **Verify and recover.** In a new host open an old canvas and run a v1 file through installed v2 PHX. Compare a known v2 export in a second process. Record versions, hashes and actual results. If a step fails, halt new writes and further publication, retain dual readers for stranded files, restore the previous compatible set in a clean environment and retain originals. Do not assume reverting a commit withdraws a published wheel. Fix forward with reviewed releases where necessary.

After the install and rollback drills, update canonical context and migration docs in each repository. Close issues only against their own acceptance criteria. Archive the planning packet when the coordinated work is complete.
