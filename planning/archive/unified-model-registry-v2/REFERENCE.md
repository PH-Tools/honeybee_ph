# Thermal Bridge prototype handoff

DATE: 2026-12-20
STATUS: Complete
AUTHOR: Codex with Ed May
ISSUE: [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118)

The three prototype branches and linked worktrees were removed after the experiment. The verified local bundles preserve the exact commits below, including the tests and both Grasshopper samples. The branch name `codex/thermal-bridge-collections` identifies the saved ref inside each bundle. The prototype was never merged into main.

| Repository | Required base | Prototype head |
|---|---|---|
| honeybee_ph | `1bdf748e1c5c84269d6bd90096f60b5d5a6744d0` | `97606cadf11d992bbd3d177202abcf118dfef4cf` |
| honeybee_grasshopper_ph | `5d6282a2dcdb1299387e5cf6572414dabe19656c` | `a74a5186a3b61d2a3ca95a5966ba23d07641f539` |
| PHX | `3d22a1073dfd793f47e6ca059e97f12a09015d89` | `eaadec3ccb97073d959d0e6c00253e1142d3f585` |

## Recover and run

Start in the original planning checkout. Locate `_private/prototype-snapshot/` beside `_private/MANIFEST.md` in this packet. The directory is ignored by Git. Transfer it separately if using another machine. Check the three files with `shasum -a 256 -c SHA256SUMS` in that directory. The public packet contains the design, results and commit IDs only.

For each repository use a full clone containing its required base. Set `REPO` to the repository name in the table, `SNAPSHOT` to the absolute snapshot directory, `HEAD_SHA` to the corresponding prototype head and `PILOT` to a separate empty parent directory shared by the three restored worktrees. Run from the matching repository.

```sh
(
  set -e
  BUNDLE="$SNAPSHOT/$REPO.bundle"
  git bundle verify "$BUNDLE"
  git fetch "$BUNDLE" refs/heads/codex/thermal-bridge-collections
  test "$(git rev-parse FETCH_HEAD)" = "$HEAD_SHA"
  git worktree add --detach "$PILOT/$REPO" "$HEAD_SHA"
)
```

For a source replay, set `PILOT` to the common directory and `HB_PY`, `GH_PY` and `PHX_PY` to absolute paths to the corresponding configured Python 3.10 interpreters. Check the origins printed before accepting results. Use a separate shell so this module path cannot affect a release or native install.

```sh
(
  set -e
  export PYTHONPATH="$PILOT/honeybee_ph:$PILOT/honeybee_grasshopper_ph:$PILOT/PHX"
  cd "$PILOT/honeybee_ph"
  "$HB_PY" -c 'import honeybee_ph as m; print(m.__file__)'
  "$HB_PY" -m pytest tests/test_honeybee_ph/test_thermal_bridge_collection.py
  cd "$PILOT/honeybee_grasshopper_ph"
  "$GH_PY" -c 'import honeybee_ph_rhino as m; print(m.__file__)'
  "$GH_PY" -m pytest tests/test_thermal_bridge_collections.py
  cd "$PILOT/PHX"
  "$PHX_PY" -c 'import PHX, honeybee_ph; print(PHX.__file__, honeybee_ph.__file__)'
  "$PHX_PY" -m pytest tests/test_from_HBJSON/test_thermal_bridge_collections.py
)
```

For native verification read `examples/README.md` at the GH head. Run `scripts/replay_thermal_bridge_prefixes.py` from Rhino 8 ScriptEditor in Python 3 in an isolated, empty process. It reads `examples/Thermal Bridges - Native.gh`, checks the digest and exercises the actual embedded scripts using a private IronPython engine. Merely opening the definition normally uses installed libraries. `Thermal Bridge Collections.gh` is the earlier worker harness. Do not equate those results. Never run developer diagnostics alongside a project. See the [host incident and remaining checks](NATIVE-REPLAY.md#grasshopper-data-trees).

## Read the implementation in this order

| Repository | Location in the restored prototype | What to inspect |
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
