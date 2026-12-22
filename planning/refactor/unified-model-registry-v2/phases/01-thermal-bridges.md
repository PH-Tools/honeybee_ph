# 01 · Thermal Bridges

DATE: 2026-12-21
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#202](https://github.com/PH-Tools/honeybee_ph/issues/202)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 01 GitHub issue, link the umbrella, phase 00 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) documents how adding a run to just one branch produces two different segment dictionaries with the same ID. [HB #73](https://github.com/PH-Tools/honeybee_ph/issues/73) is the historical abridged segment loss. Protect the fix for that loss while separating run membership from configuration.

**Goal.** Reproduce the [pilot](../REFERENCE.md) on current integration bases and harden it for users. This is the first production adaptation. The experiment alone does not meet the rollout gates.

## Follow the run

Geometry → Create Thermal Bridges → Add to selected HB Rooms → optional Bldg Segment gather → subsequent local additions → HB Model, project data, Move → PHX simulated Zone → group or preserve individual records.

- **Honeybee-PH.** Port `ThermalBridgeCollection` and the two property hooks. Test a UUID from Create against a string from reload. A protected run covers quantity, ψ, fRsi, subtype/group, interior pipe, user data and line or polyline. A changed membership gets a new ID. A transform preserves IDs. Define explicit removal and a same-ID edit that fails if combined with an incompatible branch. Keep pilot and v1 reading independent of the final schema marker.
- **Grasshopper.** Preserve both the single carrier workaround and the all-Room workflow. In `tb_create.py` associate one source revision with all iterations in a solve. In `tb_add.py` snapshot additions once and duplicate only output Rooms. In `building_segment.py` validate overlap, union inputs and share the result. Keep both the older 18-input and current 20-input script contracts. Exercise the real GH tree, held Data Dam, mixed versions, reordered branches, filtered lists and replacement versus additional copies.
- **PHX.** In `create_project.py` and `create_building.py` resolve original segment members before choosing a merged Room. Reject duplicate carriers, conflicting geometry or two certified owners. Verify classification, quantity-weighted length and ψL independently of reporting row count. Two different fRsi values must survive or trigger an explicit target limitation. Avoid grouping incompatible rows solely because ψ matches.

## Prove it

1. Reproduce GH #118 on v1. Add R1 to A, group A+B, add R2 only to B, rejoin with A. Expect A→{R1}, B→{R1,R2}, two unique runs. Keep A alone after reload and expect only R1. Gather again first and expect both. Repeat with a separate scenario and a partial unprefixed geometry conflict.
2. Run the [native prefix matrix](../NATIVE-REPLAY.md#physical-copies-with-native-hb-move) and [advisory cases](../VALIDATION.md). Do not silently repair the one-Room replacement. Test all transforms and both per-Room operation orders. Repeat 315 Rooms × 113 common runs, 113 transforms in the reference sequence, 226 runs after physical duplication, no retained history chain.
3. Prove seven legacy runs stay seven on load, fourteen after promotion and physical copy. Run both wire modes, full standalone, detached fragment refusal, two round trips and PHX twice. The complete mixed fixture is expected to need phase 04.
4. Test each [deprecated segment API](../REFERENCE.md#script-migration) and migrate every internal reader. Run actual older embedded wrappers, HB Dump/Load and connected PHX. Record any legacy downgrade that cannot express the original assignments.

## Design decisions and resume state (2026-12-21)

Ed May decided on 2026-12-21: **v2 writes only the v2 format and reads v1**, and **the pilot may be simplified** where every behavior test still holds. Several items above that mention compatibility output, both wire modes or promotion are superseded by the list below.

**Honeybee-PH** (`honeybee_ph/thermal_bridge_collection.py`; implemented, see the [phase 01 record](#phase-01-record))

- `ThermalBridgeCollection` is immutable. Runs are stored as read-only `_FrozenThermalBridge` snapshots; `duplicate()` returns an editable `PhThermalBridge` with the same ID.
- **The collection identifier is derived from its sorted run IDs** (UUID5, fixed namespace, hex-encoded fields so IronPython and CPython agree). Equal membership always has one ID, unions are idempotent, and a prefixed copy's collection ID follows from its run IDs. No stored or random collection IDs.
- Operations: `with_added`, `union` (returns an existing input when it already holds every run), `for_rooms`, `transformed` (keeps IDs), `prefixed` (run ID = UUID5 of prefix and current ID; blank prefix keeps IDs).
- Dropped from the pilot: the weak transform cache and `_intermediate`, `source_revisions`, the compatibility projection, `use_thermal_bridge_registry`, `thermal_bridge_registry_version`, `legacy_thermal_bridges` and `promote_legacy_thermal_bridges()`. If the benchmark shows a need, restore sharing after transforms with a Model-level relink, as `_relink_shared_bldg_segments` already does for segments.
- **v1 migrates on load.** `BldgSegment.from_dict` ignores `thermal_bridges`; the Model loader and standalone `RoomPhProperties.from_dict` read the raw segment dicts and assign each segment's runs as one collection to every HB Room in it. Two copies of one segment ID with different v1 runs raise. A `registry_version: 2` file whose segment carries runs raises.
- **`BldgSegment` no longer holds Thermal Bridges.** The `thermal_bridges` getter and setter and `add_new_thermal_bridge` raise one actionable error naming the replacements (`room.properties.ph.thermal_bridges`, `ThermalBridgeCollection.for_rooms(rooms)`, `model.properties.ph.thermal_bridges`, `ph.thermal_bridges = ph.thermal_bridges.with_added(runs)`). It does not return an empty dict, which would make old reports read zero. Not an `AttributeError` subclass, so `hasattr` cannot hide it.
- **Wire format.** Model `ph`: `registry_version: 2`, `thermal_bridge_collections: [{identifier, thermal_bridge_ids}]` and `thermal_bridges: [definitions]`, each sorted by ID. Abridged HB Room: `thermal_bridge_collection_id` (null when empty). Unabridged HB Room: `thermal_bridge_collection: {identifier, thermal_bridges: [...]}` or null. Segment dicts no longer write `thermal_bridges`. The reader rejects an unknown version, v2 keys without the marker, duplicate or dangling IDs, unreferenced definitions or collections, and an abridged collection reference on a standalone HB Room.

**Grasshopper**

- Replace the pilot's revision tracking. Create derives each run ID from the live document runtime ID, component instance GUID, solve iteration and list index (UUID5). Unchanged runs keep their IDs across solves. A Data Dam holding a stale edited run now meets a different run under the same ID and fails with the existing conflict check. A run removed upstream while a dam holds it still survives, as in v1. The pilot's revision tracking caught that case, so record this limitation for Ed.
- Add shares one collection per distinct input (`with_added`, cached per incoming collection). Bldg Segment assigns the union of its inputs to every output HB Room. Migrate `test_building_segment.py` off the segment dictionary.

**PHX.** Thermal Bridges come from `ThermalBridgeCollection.for_rooms(source HB Rooms)`. (The refusal of a run on two certified segments was removed 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule).) Conversion refuses a run claimed by two certified segments and duplicate HB Room IDs among certified Rooms with Thermal Bridges. Remove the segment-dictionary read path.

**CI fix needed before the phase 01 PRs.** The sibling-install step must prefer the same-named phase branch, e.g. `refactor/shared-collections-v2-phase-01` via `git ls-remote --exit-code`, and fall back to the integration branch. Otherwise the PHX and Grasshopper PRs test against a Honeybee-PH without phase 01.

**Verification still owed.**
- Benchmark: add a zero-run control with 315 Rooms, count Thermal Bridge transforms, build runs through Room assignment, and load a synthetic v1 file.
- IronPython 2.7: the Mono `ipy` on the machine is IronPython 3. Use Rhino 8's `IronPython.dll` through a small dotnet host, or a disposable Rhino.
- Native replay: confirm with Ed that a disposable, empty Rhino is available. Never load worktree code into his production Rhino.
- File a companion issue for HBPH+ `reporting/build_thermal_bridges.py`, which reads `ph_bldg_segment.thermal_bridges`.
- Update UBIQUITOUS_LANGUAGE, `docs/nav.yml` and a docs page.

**Carried from phase 00.** A frozen v1 reader environment, the two-certified-segments-plus-neighbor fixture and agreed performance budgets.

## Phase 01 record

Date 2026-12-21 · Implemented on branch · [#202](https://github.com/PH-Tools/honeybee_ph/issues/202) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#200](https://github.com/PH-Tools/honeybee_ph/issues/200) · fixes [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) on the integration branch.

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `4b75ebc` | `33c807a` | [#203](https://github.com/PH-Tools/honeybee_ph/pull/203) | 1625 passed, 3 xfailed, 83% |
| PHX | `cdb21ea` | `2ec5265` | [PHX #278](https://github.com/PH-Tools/PHX/pull/278) | 1912 passed, 11 skipped, 2 xfailed |
| Grasshopper | `dfc4301` | `ee575b2` | [GH #120](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/120) | 183 passed (the #118 strict xfail removed) |

**What shipped on the integration branches**

- `ThermalBridgeCollection` on `room.properties.ph.thermal_bridges`, as designed above, plus `without()` for explicit removal. Runs are normalized read-only snapshots; identifiers are cleaned to a fixed point so a run and its reloaded copy always match.
- HB Model `registry_version: 2`: `thermal_bridges` (each run once), `thermal_bridge_collections`, and `thermal_bridge_collection_id` on every HB Room with PH properties (null when empty). The stored collection identifier is a file-local link key; the loaded one is re-derived, so other writers need not reproduce UUID5. v1 segment runs migrate on load. Malformed v2 data fails with a named reason.
- `BldgSegment.thermal_bridges` and `add_new_thermal_bridge` raise `SegmentThermalBridgesRemovedError`. **D5 changes for this entity: a hard error, not a deprecation warning,** because an empty dictionary or a warning lets old reports read zero.
- PHX reads runs from every source HB Room of a certified segment, validates all runs in the Model, refuses a run claimed by two certified segments and a repeated HB Room ID among certified HB Rooms with runs, and no longer groups runs with different fRsi.
- Grasshopper Create derives run IDs from document runtime ID, component instance, iteration and index, and names unnamed runs from their ID. Add and Bldg Segment share collections. CI on a phase PR installs the same-named sibling branch (exact ref) when it exists.
- Docs: `docs/thermal-bridges.md`, glossary entry *Thermal Bridge Collection*.

**Evidence**

- IronPython 2.7.12 (Rhino 8's `IronPython.dll` in a standalone .NET 8 host, never in Ed's Rhino): touched files compile; Model round trip, prefixed copy, v1 load and frozen runs work; collection ID `6328c1aa-…` and prefixed IDs match CPython (pinned in the HB tests).
- Benchmark (`scripts/shared_collections_benchmark.py`), 315 HB Rooms × 113 runs, against phase 00: to_dict 0.26 s (0.25), from_dict 0.58 s (0.57), duplicate 0.52 s (1.70), move 10 m 2.60 s (2.71), peak to that point 71 MB (61). Thermal Bridge moves 35,595 = 315 × 113, the same as v1. Moved Model to_dict 0.71 s. Per-Room HB Move copy 5.8 s, then to_dict 0.86 s. v1 load 0.64 s. Zero-run control: move 0.56 s, peak 34 MB.
- Copies: 3 runs on two HB Rooms in one segment, plus prefixed copies B and C, give 9 runs and 2.7 W/K live and after a JSON round trip, grouped and ungrouped; converting the same live Model twice gives the same result.
- Old reader: a released v1 Honeybee-PH loads a v2 file with Thermal Bridges and reports zero runs without an error. This is why the runtime version gate (D3) is a release condition.
- Review: Codex `gpt-6.3-astra`, verified by Claude Sonnet. Round 1: 8 P2 and 7 P3 across the three PRs, all fixed except the two below. Round 2 (HB): 1 P2, fixed. No P0/P1.

**Known limits and owed work**

- **Superseded 2026-12-22** by the [sharing rule](../STATUS.md#sharing-rule): allowed, counted in full in each Variant, with a warning. PHX now refuses a run assigned to HB Rooms in two certified segments. A v1 model where Add Thermal Bridges ran on HB Rooms that never went through one Bldg Segment (each HB Room keeps its own default segment) now fails export with that message; v1 counted those runs once per Variant. The GH Add help still describes the old behavior.
- HB Dump/Load, the GH tree, the Data Dam and `IGH.component_solve_key` ran natively (above). Older embedded wrappers were not exercised beyond the fixture's saved scripts.
- No transform cache: per-Room transforms cost the same as v1. Restore sharing only if a budget demands it.
- IronPython 2.7's `hasattr(segment, "thermal_bridges")` returns False instead of raising.
- A run removed upstream while a Data Dam holds it still survives, as in v1 (the pilot's revision tracking caught it).
- A detached abridged HB Room cannot carry its collection (Honeybee skips extension loading).
- **Native replay done 2026-12-21** in a disposable Rhino 8 ([GH #121](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/121), `da23f44`): `scripts/replay_thermal_bridges.py` (Add on 1 and 4 Rooms, partial solves, Data Dam: unchanged recompute accepted and stale edit refused, GH trees) and `scripts/replay_thermal_bridge_prefixes.py` (12-case HB Move prefix matrix) pass on the saved components with the worktree packages in a private IronPython engine. Repeated HB Room IDs still reach HBJSON without an error, as in v1; phase 02 owns that.
- Still owed: the Grasshopper Add component help text (segment wording), changed through the GH component workflow.
- PHX's `honeybee-ph>=1.33.102` floor must move with the coordinated release (phase 12).
- Filed: [HBPH+ #13](https://github.com/PH-Tools/honeybee_grasshopper_ph_plus/issues/13) (Thermal Bridge report), [PHX #279](https://github.com/PH-Tools/PHX/issues/279) (conversion mutates source Spaces). A duplicate HB Room ID across certified and uncertified segments can bypass ownership checks; it moves to phase 02.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Building Segments and Certification](02-building-segments.md).
