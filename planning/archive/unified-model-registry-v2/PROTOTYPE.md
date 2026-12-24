# Thermal Bridge collection pilot

DATE: 2026-12-20
STATUS: Complete
AUTHOR: Codex
ISSUE: [Grasshopper #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) is the subset reproduction. No closure or release.

**Production status (2026-12-21).** [Phase 01](phases/01-thermal-bridges.md#phase-01-record) implemented this pattern with simplifications Ed approved: v2 writes only v2, v1 migrates on load (no `promote_legacy_thermal_bridges`), no weak transform cache, no live source revisions and no compatibility projection. Read this page as the pilot's record.

Use the [snapshot recovery instructions](REFERENCE.md#recover-and-run) to recreate the three temporary prototype worktrees. The [production rollout](STATUS.md) is scoped separately. This experiment informs the current [PRD](PRD.md) — explicit collection membership per HB Room, keeping common definitions and lists at Model level. It leaves default segment identity and HVAC untouched.

## What is shared

- `Room.properties.ph.thermal_bridges` holds a ThermalBridgeCollection. It snapshots mutable inputs, canonicalizes UUIDs to strings, protects run attributes and copies out user metadata and classification. The Ladybug geometry is treated as immutable. Use an editable run duplicate to create a revised collection on a separate branch.
- The GH Add Thermal Bridges worker creates one collection per call. Existing collections acquire additions without copying unchanged runs. Bldg Segment takes a validated union and assigns that reference to every output HB Room. A later subset addition has a separate membership list. If its only carrier is discarded before another gather, that addition disappears. Existing segment dictionaries follow the legacy path.
- A collection ID describes membership. A changed membership gets a fresh ID. Transforming geometry retains collection and run IDs. Canonical identity is scoped to one Model. Incompatible versions in one Model fail at save. Distinct scenario Models may have different placements.
- HB Room duplicates preserve the protected references. Honeybee calls Room transform hooks before Model hooks, so a Model callback is too late to prevent repeated work. Each immutable source keeps one weak reference to its last transformed result, keyed by operation and arguments. Shared runs in overlapping collections also reuse results. A pair of operations including prefixing can retain one intermediate collection while the final value is alive, so a per-Room loop can reuse both steps. There is no process cache. Interleaved transforms, expired results or concurrent calls can cause recomputation. The cache improves sequential solves and gives no global exactly-once guarantee.

The [partial recomputation experiment](NATIVE-REPLAY.md#partial-recomputation-and-held-rooms) found a stale branch can add an old and a revised run together. The [tree replay](NATIVE-REPLAY.md#grasshopper-data-trees) showed a list index cannot identify a source. One Create execution now covers the entire output tree. The adapter identifies sources and the collection checks for mixed revisions. This check is independent of physical run IDs and disappears on file export.

## Copying a building

[Option B](COPYING.md) uses the existing Honeybee prefix hook. Each HB Room independently derives the same physical copy IDs from a common prefix and the current run and membership IDs. Duplicate and unprefixed transforms retain identity. A prefixed subset copies everything assigned to that subset, including all runs already gathered at Bldg Segment. Promote v1 segment runs on the working Model before creating physical copies. The [native prefix replay](NATIVE-REPLAY.md#physical-copies-with-native-hb-move) includes split paths, replacements and repeated prefixes.

## Interchange and limits

`Model.to_dict()` requests full extension metadata from the Model and passes `abridged=True` to each HB Room. Honeybee does not collect custom objects automatically. Each assigned HB Room writes `thermal_bridge_collection_id`. The Model writes `thermal_bridge_collections` with run IDs. The reader reconstructs runs, resolves each collection once, then assigns the resolved instances. Standalone `Room.to_dict(False)` now writes a membership list and stores complete definitions once in the nested segment. Both generations can read the runs. See the [native replay](NATIVE-REPLAY.md) for the detached abridged failure and the mixed PHX version failure.

| Model output | Physical run definitions | Observed old-reader behavior |
|---|---|---|
| Default compatibility output | In the existing Model-level segment dictionaries. Shared across members of each segment. | Both runs survived a fresh process using the original Honeybee-PH and PHX. |
| `model.properties.ph.use_thermal_bridge_registry = True` | Once in `Model.properties.ph.thermal_bridges` across all collections. | Old reader loaded the file and returned zero runs. Use only with matched readers. |

A version field identifies the prototype schema. An existing reader cannot be made to enforce that field from the writer alone. Keep compatibility output as default. Before grouping, it can duplicate a run for every separate legacy segment. After grouping the old writer already stored one set. The compact format can be slightly larger for a single grouped case because of explicit membership. The clearest benefit is reduced geometry work in memory.

The new assignment does not populate the old live segment dictionary. The deprecated getter, setter and add method emit a caller-directed `FutureWarning`. Existing scripts that only look there miss new runs. See [migration examples](REFERENCE.md#script-migration). Use the Room collection for a local read and `ThermalBridgeCollection.for_rooms(rooms)` for the effective union including legacy data. The PHX worktree uses the original Rooms before merge and rejects a new run claimed by two certified Variants. Deploying only one worktree would be unsafe. Legacy runs still follow the existing copy path. The broader [Grasshopper replay](GRASSHOPPER.md), installer matrix, arbitrary edits to legacy collections and production workflows remain unverified.

## How to repeat

Start with `examples/Thermal Bridges - Native.gh` and `scripts/replay_thermal_bridges.py` in the Grasshopper worktree. The [native replay](NATIVE-REPLAY.md) checks both input patterns using unchanged components.

For the original worker harness, open `examples/Thermal Bridge Collections.gh` in place. Its README describes the isolated engine, controls and expected panels. Two test branches use different Sites and setpoints. Fresh GH document loads in Rhino 8 exercised one to sixty HB Rooms, one to forty runs, both assignment modes, and negative, zero and positive X translations through HB Move. The original positions stayed fixed. The maximum case produced 12.0 W/K in each panel.

The CPython tests exercise independent and overlapping collections, conflict checks, filter behavior, geometry, units and actual conversion. Run each suite with the sibling worktrees first on the module path.

| Repository | Focused test |
|---|---|
| honeybee_ph | `tests/test_honeybee_ph/test_thermal_bridge_collection.py` |
| honeybee_grasshopper_ph | `tests/test_thermal_bridge_collections.py` |
| PHX | `tests/test_from_HBJSON/test_thermal_bridge_collections.py` |

A four-Room move with two common runs and one additional run exercised three transformations. Tests also cover both rotations, reflection, scaling, a standalone move and collection access after unit conversion. Two overlapping source collections with two physical runs survived live and file-based PHX conversion with grouping disabled. Effective length was 12 m, heat loss 1.2 W/K and both fRsi values survived. This does not test the separate target grouping issue described in [the review](REVIEW.md).
