# 03 · Foundations

DATE: 2026-12-21
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#208](https://github.com/PH-Tools/honeybee_ph/issues/208)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 03 GitHub issue, link the umbrella, phase 02 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #182](https://github.com/PH-Tools/honeybee_ph/issues/182) and [HB #186](https://github.com/PH-Tools/honeybee_ph/issues/186) document Foundation metadata aliasing on duplicate and deserialization respectively. [GH #82](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/82) illustrates a related loss of explicit zero at creation. Check zero against absence before blaming the reader.

**Goal.** A Foundation represents a ground interface. It may derive from several floor surfaces while traveling on a single HB Room. Preserve the supplying links independently of the geometry inputs.

## Follow the interface

Floor and edge inputs → Foundation subtype builder → Add Foundations → `Room.properties.ph` → Model definitions and references → PHX building data → ground-contact records.

- **Honeybee-PH.** Trace `honeybee_ph/foundations.py`, `PhFoundationFactory`, `ph_foundations` and `add_foundation` in `properties/room.py`. Validate the key before dictionary insertion. Preserve factory tags, subtype-specific footprint, exposed perimeter, insulation, edges and numeric zero. Treat missing legacy `ph_foundations` as the historical empty case. Restore links without broadcasting them. Define which inputs are geometry, absolute lengths, derived quantities or thermal properties before moving or scaling.
- **Grasshopper.** Inspect `foundations_create.py` and `foundations_add.py`. Retain floor selection, geometric computation, subtype options and list matching. Verify a bypass does not gain a Foundation. Carry TB membership and segment configuration unchanged. Migrate direct list edits to supported assignment operations with warnings where behavior changes.
- **PHX.** Test the Foundation builder and `create_variant.add_PhxPhBuildingData_from_hb_room` using every retained source Room. Preserve one record per unique interface in the applicable building. Check downstream record keys and geometry. Inspect `PHX/PHPP/phpp_app.py` for the multiple-Foundation refusal and the actual WUFI/METr adapters before adopting limits. An unused warning string does not enforce a limit.

## Prove it

1. Apply one slab to A only, then reference it from A+B. Both give one contribution. Removing the final carrier removes it. Two physically separate identical slabs stay two upstream of a target restriction. Conflicting areas under one ID fail in either input order.
2. Run the supported subtype matrix including basement and slab configurations. Compare area, perimeter, insulation and actual target values after unit conversion, duplication and both serialization paths. Translation preserves area and perimeter. For scale, document which values should be recomputed from geometry.
3. Copy an entire ground interface versus an upper floor referencing it. Decide when to mint a physical interface ID. Do not silently create another slab for a label-only prefix. Verify two certified claims fail without an explicit disposition.
4. Exercise one and multiple interfaces at the final adapters. If a target cannot represent them, report the affected Variant and interface IDs before writing. Preserve existing files and quantities.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Ventilation Systems](04-ventilation.md).

## Phase 03 record

Date 2026-12-21 · Implemented on branch · [#208](https://github.com/PH-Tools/honeybee_ph/issues/208) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#204](https://github.com/PH-Tools/honeybee_ph/issues/204).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `f8b6517` | `3927bd2`, `2f3e635` | [#209](https://github.com/PH-Tools/honeybee_ph/pull/209), [#210](https://github.com/PH-Tools/honeybee_ph/pull/210) | 1745 passed, 3 xfailed, 84% |
| PHX | `9956fd6` | `940bf92`, docs `6c68cda` | [PHX #281](https://github.com/PH-Tools/PHX/pull/281), [#284](https://github.com/PH-Tools/PHX/pull/284) | 1955 passed, 11 skipped, 2 xfailed |
| Grasshopper | `3045d17` | `a47c94f` | [GH #123](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/123) | 234 passed |

**Design (as shipped)**

- **A Foundation is one ground interface, held read-only and shared.** `room.properties.ph.ph_foundations` is a read-only list of read-only `PhFoundation`s (the phase 02 `read_only.py` machinery). HB Rooms that carry one share the object; `Room.duplicate()`, every transform, units conversion and `add_prefix` keep it. An HB Room deep-copied with `copy.deepcopy` restores the protection before sharing. The attachment is sparse: a Foundation on A only, or on A and B, is the same single interface, and removing it from its last HB Room removes it from the Model. No membership collection and no broadcast at Bldg Segment.
- **Edit path.** `add_foundation(f)` stores `f.as_read_only()` (a deep copy if editable; the caller's object is never frozen), refuses a non-Foundation or a blank identifier before insertion, keeps an equal repeat once and refuses a different Foundation under an identifier the HB Room holds. `remove_foundation(identifier)` and the `ph_foundations` setter replace. `duplicate()` gives an editable copy with the same identifier.
- **Identity and conflicts.** `foundations.distinct_foundations` / `foundations_for_rooms` (first-use order) back `model.properties.ph.foundations`. Two different Foundations under one identifier are refused before either is chosen, at the HB Room, the Model view, save and PHX, naming both HB Rooms and the differing fields. Equality is type plus the whole dict, user data included.
- **Prefix (decision).** A Honeybee prefix never mints a Foundation identifier: a prefix can be a label only, and a Foundation holds no geometry to tell a physical copy from a rename. A second ground interface needs its own Foundation (GH: its own Create Foundation). Thermal Bridges, which carry geometry, still mint on prefix. Copying a whole building with its Foundation into a second certified segment is refused by PHX (below), so the undercount case is the same-segment copy, as for any shared value.
- **Values.** Areas, lengths and U-values are absolute SI values: no transform changes them, because Honeybee's units conversion scales HB Rooms. After a deliberate geometric scale they are recomputed from geometry by whoever built them (GH Create Foundation). An explicit `0.0` is a value.
- **HBJSON.** v2 writes each Foundation once in the Model's `foundations` and links abridged HB Rooms by `ph_foundation_ids` (a list; `[]` for none). Strict v2 reader: missing, non-list, unknown or repeated link, embedded `ph_foundations` on an abridged HB Room, repeated or anonymous definition and unused definition are refused. v1 embedded copies load as one shared Foundation per identifier, compared after loading (so copies missing later-added fields agree); different copies are refused; a missing `ph_foundations` is no Foundations. Standalone HB Rooms embed. `RoomPhProperties.apply_properties_from_dict` still loads embedded v1 Foundations for older direct callers.
- **PHX.** The merged HB Room takes every distinct Foundation of its source HB Rooms (one record per interface per Variant, first-use order). Conversion checks every HB Room's Foundations, certified or not, and refuses one Foundation carried by HB Rooms in two certified Building Segments (it would be counted twice; a non-certified neighbor claims nothing). `PhxFoundation.identifier` carries the source identifier (not compared, not written). `merge_rooms` now gives the merged HB Room's PH properties the merged HB Room as host.
- **Targets.** WUFI XML and METr write every interface (checked: two `FoundationInterface`s, two `lFoundPH` entries). PHPP writes one Foundation to `Ground` section 1: `check_project_ground` runs before any write in the canonical sequence and refuses more than one Foundation in the project, naming each Variant and Foundation identifier (a second Variant's Foundation used to overwrite section 1 silently). The "WUFI 3 Foundations" warning was an unused string; no WUFI limit is adopted without evidence.
- **Grasshopper.** Create Foundation keeps a typed 0 ([GH #82](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/82)), accepts the documented "3-Slab on Grade" labels, and derives its identifier from the component's solve key (stable across recomputes; a held stale copy meets its edited recompute as a conflict). Add Foundations makes each input read-only once and attaches it to copies of the HB Rooms; inputs, bypasses and the upstream object stay unchanged and editable. Its help text no longer claims a "3 Foundation types" limit (user object regenerated in a disposable Rhino, docstring only).

**Evidence**

- v1 failures reproduced on the phase 02 heads: an edit through one HB Room reached its sibling (Add Foundations put one mutable object on every output); two different definitions under one identifier were written with no error; a blank identifier was accepted; PHX `merge_foundations` kept whichever HB Room it read last (100 m² one way, 50 m² the other).
- Truth table in tests: A only, A+B and reversed order give one record; removing the last carrier removes it; two equal slabs with their own identifiers give two; conflicts refused in either order, including on a non-certified HB Room; two certified claims refused; every field of every subtype, all-zero and authored non-default values survive duplicate, move, rotate, reflect, scale, prefix, Feet-and-back units conversion, standalone and Model HBJSON (twice) and PHX conversion live and from file.
- IronPython 2.7.12 (Rhino 8 `IronPython.dll`, .NET host): every refusal incl. slice assignment, sharing through every transform and units conversion, zero values, non-ASCII identifier, Model round trip to an identical dict, both GH workers; the GH identifier UUID5 matches CPython. (IronPython's own `json.dumps` cannot encode a non-ASCII string in that host; the check uses `deepcopy` for the round trip.)
- Native, disposable Rhino 8: new `scripts/replay_foundations.py` places the worktree's Create and Add Foundations user objects into the Thermal Bridges fixture: typed slab U-value 0, 0.12, 0 each give one read-only Foundation on 4 HB Rooms through HB Model, HB Move and HBJSON with one identifier across recomputes; a held stale Foundation conflicts with its recompute and the prior file stays untouched. `replay_thermal_bridges.py` and `replay_thermal_bridge_prefixes.py` (12 of 12) still pass. Passing a CPython list of IronPython objects into the private engine crashed Rhino twice; the replay now passes a .NET `List[Object]`.
- Downstream inventory: PH-Composer `foundation_sections.py` (`add_foundation` with editable records, `ph_foundations` read by identifier) works unchanged. No other caller of the Foundation API in the PH-Tools checkouts.
- Review: Codex `gpt-6.3-astra`, verified by Claude Sonnet. Round 1: HB 3 P2 and 3 P3, PHX 2 P3 plus 3 pre-existing, GH 4 P3 plus 3 pre-existing. No P0/P1. All fixed except the pre-existing items filed below and two accepted limits. Round 2: PHX and GH clean; HB 2 P2 (deep copy of a Model split a shared Foundation; the v1 room reader replaced held Foundations), fixed; round 3 clean. One pre-existing HB P2 (an editable duplicate shared nested user data) fixed too, and a capped round-2 P3 (a non-text definition identifier resolved as text) fixed in #210.

**Migration (D5).** `ph.ph_foundations.append(f)` and any in-place edit of a held Foundation raise `ReadOnlyError` naming `add_foundation` / `duplicate()` (in v1 `append` silently did nothing). `add_foundation` of a different Foundation under a held identifier raises instead of replacing.

**Known limits and follow-ups**

- Accepted: `user_data` `{"flag": True}` and `{"flag": 1}` compare equal (Python equality), as for Building Segments. Re-adding an equal Foundation keeps the HB Room's existing object, so sharing is by value, not always by object; HBJSON writes one definition either way.
- Accepted: Create Foundation's `_type` uses the repo-wide selector parser (`input_to_int`, the first digit run), as `get_component_inputs` already did, so `"Rev 2 - Slab"` selects type 2. Every selector in the repo parses this way.
- Definition lists are written in first-use order, as Building Segments are, not sorted by identifier as the PRD's canonical-write rule says; the order decides the WUFI index, the METr `lFoundPH` order and PHPP's single Foundation. Reconcile the PRD (or the writers) before release.
- `scripts/shared_collections_benchmark.py` was not rerun: it holds no Foundations, and `Room.duplicate()` now shares them instead of copying.
- Accepted: a reordered GH tree changes Create Foundation's solve key, so a held stale copy from another iteration is a second Foundation, as v1's random identifiers always were.
- Filed (pre-existing): [PHX #282](https://github.com/PH-Tools/PHX/issues/282) WUFI drops an unheated basement's `BasementVentilationACH`; [PHX #283](https://github.com/PH-Tools/PHX/issues/283) PHPP Ground: one Foundation can absorb another Variant's ground area, value checks run mid-write; [GH #124](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/124) dynamic-input components read only the first item of the first branch.
- GH #82 also names `create_space_conditioning_sys.py` (same truthiness pattern): owned by phase 09.
- **Superseded 2026-12-22** by the [sharing rule](../STATUS.md#sharing-rule): allowed, counted in full in each Variant, with a warning. Two certified Building Segments that reuse one Create Foundation output now fail in PHX; each building needs its own Create Foundation. Flagged to Ed.
- Carried: the runtime version gate (D3) and downstream reader upgrades (HBPH+, PH-Composer, PH-Navigator, honeybee-ph-schema: v2 `foundations` / `ph_foundation_ids`) remain release conditions. A released v1 reader loads a v2 file with zero Foundations, silently (`.get("ph_foundations", [])`).
