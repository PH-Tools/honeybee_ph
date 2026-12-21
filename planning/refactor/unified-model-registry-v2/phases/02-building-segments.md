# 02 · Building Segments and Certification

DATE: 2026-12-21
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#204](https://github.com/PH-Tools/honeybee_ph/issues/204)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 02 GitHub issue, link the umbrella, phase 01 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #177](https://github.com/PH-Tools/honeybee_ph/issues/177) describes duplicated segments with identical IDs. [HB #184](https://github.com/PH-Tools/honeybee_ph/issues/184) and [HB #161](https://github.com/PH-Tools/honeybee_ph/issues/161) record nested aliasing of factors, metadata and certification enums. [PHX #269](https://github.com/PH-Tools/PHX/issues/269) gives the downstream certification partition. Keep these regression cases distinct from deliberate creation of a new assessment.

**Goal.** Protect shared Building Segment configuration while retaining real certification membership. One HB Room has one segment. Two unrelated default segments with equal values remain distinct.

**Carried from phase 01.** PHX's certification map is last-write-wins by HB Room ID, so an uncertified HB Room reusing a certified HB Room's ID can drop that segment before the Thermal Bridge ownership check ([review on PHX #278](https://github.com/PH-Tools/PHX/pull/278)). Reject ambiguous HB Room IDs before building the map. The phase 01 native replay also showed repeated HB Room IDs (a Bldg Segment fed the same Rooms twice, or two copies of one Room) reaching HBJSON without an error; decide where to refuse them. Also carry the Grasshopper Add Thermal Bridges help-text update if phase 01 has not done it.

## Follow the group

Site, climate, PHI and Phius options → Bldg Segment → selected HB Room copies → Model segment definitions → certification scope → Variants, shading and settings.

- **Honeybee-PH.** Inspect `honeybee_ph/bldg_segment.py`, `site.py` and `properties/{room,model}.py`. Reconcile the v1 segment table and `ph_bldg_segment_id` before changing storage. Compare equal IDs by durable content, independently of TB membership. Isolate nested Site/climate, setpoints, peak data, conversion factors, certification settings and user data. Retain dwelling and level counts, summer ventilation, exposure, material flags and mechanical room temperature. Ordinary duplication retains group identity. An explicit new assessment needs its own ID. Prefixing Rooms alone cannot mean “certify separately.”
- **Grasshopper.** Inspect `building_segment.py`, `climate_site.py`, `cert/Phi.py`, `cert/Phius.py` and `building_set_project_data.py`. Preserve old summer bypass argument positions and defaults. Allow group assignment late in the definition. Apply edits to a returned group with one shared configuration. A Room on a sibling branch retains its prior configuration. Keep the thermal gather from phase 01 and avoid spreading other attachments.
- **PHX.** Trace `_certification_scope.py` through `create_project.py` and `create_variant.py`. Derive group order from source order. Preserve non-certified neighbors for shading and adjacency, exclude their loads and credit where required. Compare actual certification fields, site and factors per Variant. Keep current behavior when no certified group exists.

## Prove it

- Four independently initialized Rooms retain four explicit memberships. Group them and expect one. Two groups with identical labels but distinct IDs produce two certified Variants. Mark one non-certified and expect a single Variant plus neighbor geometry.
- Branch one group into different climates, mutate nested data in one output, transform and save twice. Inputs and bypasses must be unchanged. Reunite conflicting copies under one ID and reject before selecting a winner.
- Load old embedded segments, missing optional factors, absent flags and explicit `False`. Reject a referenced definition lost by an old writer. Preserve v1 semantics for missing data. Compare dwelling count, occupancy and a shared 12,000 kWh/yr Process allocation across one, two and ten HB Rooms.
- Inventory direct assignments to `ph_bldg_segment` and nested settings. Give warning-backed replacement examples for any changed edit path. Prove that configurations can be revised without reconstructing the GH graph.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Foundations](03-foundations.md).

## Phase 02 record

Date 2026-12-21 · Implemented on branch · [#204](https://github.com/PH-Tools/honeybee_ph/issues/204) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#202](https://github.com/PH-Tools/honeybee_ph/issues/202).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `33c807a` | `f8b6517` | [#205](https://github.com/PH-Tools/honeybee_ph/pull/205) | 1692 passed, 3 xfailed, 83% |
| PHX | `2ec5265` | `9956fd6` | [PHX #280](https://github.com/PH-Tools/PHX/pull/280) | 1930 passed, 11 skipped, 2 xfailed |
| Grasshopper | `da23f44` | `3045d17` | [GH #122](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/122) | 191 passed |

**Design (as shipped)**

- **A Building Segment on an HB Room is a read-only value shared by its group.** `room.properties.ph.ph_bldg_segment` holds a read-only `BldgSegment`; every HB Room of a group holds the same object. `Room.duplicate()`, transforms and `add_prefix` keep it (the segment has no geometry), so `_relink_shared_bldg_segments` and the Model transform hooks are gone. The default segment is made on first use, so HB Rooms never grouped keep their own (D1 unchanged: four untouched HB Rooms are four segments).
- **Protection is deep.** `honeybee_ph_utils/read_only.py`: a `Freezable` mixin on `_Base`, `CustomEnum` and `_PHPPSettingsBase`, a `make_read_only` walk that refuses objects it cannot protect, and `ReadOnlyList`/`ReadOnlyDict`. The read-only state lives in a weak registry keyed by `id()`, off the objects, so `vars()`-based copies, `copy`, `deepcopy` and pickling all produce editable, plain values. Every refusal names the edit path.
- **Edit path.** `seg = ph.ph_bldg_segment.duplicate()` (editable, same identifier, shares nothing), change it, then assign it to every HB Room of the group. Assigning an editable segment stores `as_read_only()`, a deep read-only copy, so the caller's object is never frozen or reachable. A separate assessment needs a new `BldgSegment()`; prefixing never creates one.
- **Identity and conflicts.** `group_hb_rooms_by_bldg_segment(rooms)` (first-use order) backs `model.properties.ph.bldg_segments` and `rooms_by_bldg_segment()`. Two different segments under one identifier raise before either is chosen, at the Model view, at save and in PHX. Equality (`has_same_configuration`) is durable content: identifiers of nested Honeybee-PH objects are ignored (older files omit them and each load mints new UUIDs), and so is a nested display name that only repeats a generated UUID; `user_data` and climate `assumptions` compare exactly. `is_certified = None` means certified everywhere.
- **HBJSON.** Shape unchanged: each segment once in `bldg_segments`, `ph_bldg_segment_id` on abridged HB Rooms, embedded on standalone ones. A link to an undefined segment is refused in v1 and v2 (was a bare `KeyError`). In `registry_version: 2` every HB Room must link (including one with no PH properties), every segment must be used, none may repeat. v1 may repeat an equal segment, and a v1 HB Room without a link keeps its own default. A standalone HB Room without a segment keeps its own default instead of `None`.
- **Repeated HB Room identifiers (decision).** Refused where they decide accounting: PHX `CertificationScope` refuses them before building the certification map (the last-write-wins hole from phase 01), and GH Bldg Segment refuses an HB Room input twice. HBJSON writing stays permissive: Honeybee owns HB Room identity and its validator reports duplicates. The native prefix matrix still writes "two copies of one HB Room"; PHX refuses that file.
- **PHX.** Variants follow the order HB Rooms first use their segments. The Thermal Bridge accounting check no longer needs its own repeated-Room test.
- **Grasshopper.** Bldg Segment builds the segment once, read-only, shared by all output HB Rooms, with identifier UUID5(namespace, component solve key + hex-encoded sorted HB Room names): stable across recomputes (HB Room components regenerate identifiers but keep names), distinct per component and iteration. A Data Dam holding a stale edited group now meets its recompute as a conflict instead of a second Variant. Upstream Site, certification and summer-ventilation inputs are copied, never frozen. Ports, GUID and the old positional and numeric summer-bypass calls are unchanged. The Add Thermal Bridges help text (owed from phase 01) is updated; its user object was regenerated in the disposable Rhino from the worktree file, never from the installed user objects.

**Evidence**

- v1 failures reproduced on the phase 01 heads: PHX converted two different copies of one segment silently using the first HB Room's copy (Model save already refused); an uncertified HB Room reusing a certified HB Room's identifier replaced it in the map; reloading a legacy segment without nested identifiers twice gave unequal copies. All three are regression tests now.
- Truth table in tests: 4 default HB Rooms → 4 segments, grouped → 1; equal labels, distinct IDs → 2 Variants; one non-certified → 1 Variant plus neighbor shading; branch into two climates, edit one, transform, save and load twice → inputs and the other branch unchanged; conflicting copies refused in either order (including different climate stations); dwelling count, occupancy, a per-Room Process split and the shared Phius MF 12,000 kWh/yr equipment allocation identical across 1, 2 and 10 HB Rooms, live and reloaded; per-Variant certification program, latitude and factors kept.
- IronPython 2.7.12 (Rhino 8 `IronPython.dll`, .NET host): every refusal path including slice assignment, editable duplicates and copies, shared segment through duplicate/move/prefix, Model round trip to an identical dict; GH identifier hashing matches CPython for non-ASCII names.
- Native, disposable Rhino 8: `replay_thermal_bridges.py` now also asserts one read-only segment shared through HB Model, HB Move and HB Load Objects, in-place edits refused, and the two repeated-Room tree cases refused by Bldg Segment with the file unchanged; all PASS. `replay_thermal_bridge_prefixes.py` 12 of 12 PASS.
- Benchmark vs phase 01 (315 HB Rooms × 113 runs, tracemalloc on; the benchmark now shares one read-only segment as Bldg Segment does): duplicate 0.56 → 0.07 s, move 2.40 → 2.23 s, from_dict 0.60 → 0.48 s, v1 load 0.66 → 0.43 s, peak 119 → 115 MB; without runs, move 0.62 → 0.18 s. Assigning an editable segment costs one deep copy (about 0.5 ms) per assignment; share with `as_read_only()` once.
- Downstream inventory: no in-place segment writers in HBPH+, REVIVE (both repos), hb-room-builder, CarbonCheck or PH_Baseliner. HBPH+ still reads `ph_bldg_segment.thermal_bridges` ([HBPH+ #13](https://github.com/PH-Tools/honeybee_grasshopper_ph_plus/issues/13)).
- Review: Codex `gpt-6.3-astra`, verified by Claude Sonnet. HB: round 1 6 P2 and 4 P3, round 2 1 P2; PHX: 2 P3 and 1 pre-existing P2 (fixed at the root in HB); GH: round 1 1 P2 and 1 P3 plus 2 pre-existing (fixed), round 2 1 P2. No P0/P1. All fixed except the follow-ups below.

**Migration (D5).** Any in-place write to a segment held by an HB Room, at any depth, raises `ReadOnlyError` (an `AttributeError`) naming the replacement. A refusal, not a warning: a write to a copy must never look successful. `RoomPhProperties.apply_properties_from_dict` keeps its optional `bldg_segments` argument for older callers.

**Known limits and follow-ups**

- A reordered GH tree with held output can still give two groups one identifier when their HB Room names are identical and their configurations equal; they then merge. Names make this unlikely; the pilot's revision tracking was not restored.
- A held stale group whose HB Rooms were renamed meets its recompute as two segments, as v1 always did.
- Filed: [#206](https://github.com/PH-Tools/honeybee_ph/issues/206) (an embedded `ph_bldg_segment` on abridged HB Rooms is ignored; pre-existing), [#207](https://github.com/PH-Tools/honeybee_ph/issues/207) (indexed edits of monthly climate `values` succeed silently; class-level lists mutable; pre-existing).
- PHX non-residential Process rows come only from HB Rooms with PH Spaces; spaceless HB Rooms export none, for any HB Room count. Observed while writing the phase tests; not traced or checked against main.
- Carried: the runtime version gate (D3) and downstream reader upgrades remain release conditions.
