# Thermal Bridge prototype handoff

DATE: 2026-12-20
STATUS: Complete
AUTHOR: Codex with Ed May
ISSUE: [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118)

The three prototype branches and linked worktrees were removed after the experiment. The prototype was never merged into main. Version 2.0.0 replaced it, and the local backup of its commits was deleted on 2026-12-24, so the commit IDs below are a record only and cannot be checked out.

| Repository | Required base | Prototype head |
|---|---|---|
| honeybee_ph | `1bdf748e1c5c84269d6bd90096f60b5d5a6744d0` | `97606cadf11d992bbd3d177202abcf118dfef4cf` |
| honeybee_grasshopper_ph | `5d6282a2dcdb1299387e5cf6572414dabe19656c` | `a74a5186a3b61d2a3ca95a5966ba23d07641f539` |
| PHX | `3d22a1073dfd793f47e6ca059e97f12a09015d89` | `eaadec3ccb97073d959d0e6c00253e1142d3f585` |

## Read the implementation in this order

| Repository | Location in the prototype | What to inspect |
|---|---|---|
| Honeybee-PH | `honeybee_ph/thermal_bridge_collection.py` | `_SharedBridge` protects snapshots. `with_added`, `union` and `for_rooms` handle overlaps. `_Transformable` reuses results. `prefixed` derives deterministic run and membership identities. |
| Honeybee-PH | `honeybee_ph/properties/room.py`, `model.py` and `honeybee_ph/bldg_segment.py` | Duplicate and transform hooks, abridged versus standalone output, legacy promotion, dictionary warnings, Model projections, conflict detection and rehydration. |
| Grasshopper | `honeybee_ph_rhino/gh_compo_io/tb_create.py`, `tb_add.py`, `building_segment.py` and `honeybee_ph_rhino/gh_io.py` | Revision lifetime, unchanged branch sharing, gathering and user-visible messages. Inspect the native replay scripts and tests alongside these changes. |
| PHX | `PHX/from_HBJSON/create_project.py` and `create_building.py` | Collect from original HB Rooms, preserve the legacy path, check duplicate Room IDs and prohibit duplicate certified claims before zone merging. |

## Script migration

Phase 01 shipped these replacements. The old segment calls raise `SegmentThermalBridgesRemovedError` naming them (under IronPython 2.7, `hasattr` still returns False).

| Existing call | Replacement | Meaning |
|---|---|---|
| Read `segment.thermal_bridges` | `room.properties.ph.thermal_bridges` | Assignment on one HB Room. |
| Treat one Room as the building | `ThermalBridgeCollection.for_rooms(rooms)` | Union over the provided group, including old data. Select the intended segment first. |
| Inspect the whole Model | `model.properties.ph.thermal_bridges` | Physical runs across the Model. Separate accounting is still required. |
| `segment.add_new_thermal_bridge(run)` | `ph.thermal_bridges = ph.thermal_bridges.with_added([run])` | Update a duplicated output Room. Keep its upstream branch unchanged. |
| Write the old dictionary | `ph.thermal_bridges = ThermalBridgeCollection(values)` | Supply run objects, e.g. `old_dict.values()`. This replaces one assignment. |
| Remove runs | `ph.thermal_bridges = ph.thermal_bridges.without(identifiers)` | Explicit removal from one assignment. |
| Prefix a v1 building | Load it, then duplicate, move and prefix | v1 segment runs migrate to HB Room collections on load. The pilot's `promote_legacy_thermal_bridges()` was not shipped. |

Honeybee-PH's `docs/thermal-bridges.md` includes Python examples. [Pilot](PROTOTYPE.md), [prefix behavior](COPYING.md) and [native replay](NATIVE-REPLAY.md) are reproduced here for readers without local worktrees.

## Evidence limits

A recovery test used fresh single-branch clones plus the bundles, verified the exact heads and ran the commands above. All 56 focused tests passed (40 Honeybee-PH, 6 GH and 10 PHX). The recorded full prototype suites yielded 1,612 Honeybee-PH tests at 83% coverage, 181 GH worker tests and 1,913 PHX passes with 11 skips and one deselection. These are historical results for the identified set. The successful native prefix run and legacy Thermal Bridge tests do not qualify the full building, the combined tree harness, a shipping installer or an untested target. New integration heads must supply their own results.
