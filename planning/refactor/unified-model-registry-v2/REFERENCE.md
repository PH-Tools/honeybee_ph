# Thermal Bridge prototype handoff

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118)

The prototype is preserved across the three local `codex/thermal-bridge-collections` branches. Read it at these exact commits. Keep it separate from production integration. Prototype branch names are local references, with no assumption that origin has them.

| Repository | Required base | Prototype head |
|---|---|---|
| honeybee_ph | `1bdf748e1c5c84269d6bd90096f60b5d5a6744d0` | `97606cadf11d992bbd3d177202abcf118dfef4cf` |
| honeybee_grasshopper_ph | `5d6282a2dcdb1299387e5cf6572414dabe19656c` | `a74a5186a3b61d2a3ca95a5966ba23d07641f539` |
| PHX | `3d22a1073dfd793f47e6ca059e97f12a09015d89` | `eaadec3ccb97073d959d0e6c00253e1142d3f585` |

## Recover and run

Use `git worktree list` in each repository. The sibling worktrees under `tb-collections/` already have the repository names above. A local `prototype-snapshot/` next to them contains incremental `<repo>.bundle` files including the test code and GH samples. They require the base history above. The local planning checkout also contains a verified copy in `_private/prototype-snapshot/` beside `_private/MANIFEST.md`. This ignored directory does not follow a Git checkout. No personal paths or binary samples are embedded in the public planning packet.

If using another machine, transfer the snapshot separately. In a full repository containing the listed base, set `BUNDLE` to its absolute bundle path. Verify with `git bundle verify "$BUNDLE"` and inspect `git bundle list-heads "$BUNDLE"`. Use `git fetch "$BUNDLE" refs/heads/codex/thermal-bridge-collections` and compare `git rev-parse FETCH_HEAD` to the recorded head. Create a fresh detached worktree from the matching SHA under a common pilot directory. Do not update main or overwrite an active worktree with a prototype branch. Without the local branches or bundles, the public packet supplies the design and evidence only.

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

| Repository | Location on the prototype branch | What to inspect |
|---|---|---|
| Honeybee-PH | `honeybee_ph/thermal_bridge_collection.py` | `_SharedBridge` protects snapshots. `with_added`, `union` and `for_rooms` handle overlaps. `_Transformable` reuses results. `prefixed` derives deterministic run and membership identities. |
| Honeybee-PH | `honeybee_ph/properties/room.py`, `model.py` and `honeybee_ph/bldg_segment.py` | Duplicate and transform hooks, abridged versus standalone output, legacy promotion, dictionary warnings, Model projections, conflict detection and rehydration. |
| Grasshopper | `honeybee_ph_rhino/gh_compo_io/tb_create.py`, `tb_add.py`, `building_segment.py` and `honeybee_ph_rhino/gh_io.py` | Revision lifetime, unchanged branch sharing, gathering and user-visible messages. Inspect the native replay scripts and tests alongside these changes. |
| PHX | `PHX/from_HBJSON/create_project.py` and `create_building.py` | Collect from original HB Rooms, preserve the legacy path, check duplicate Room IDs and prohibit duplicate certified claims before zone merging. |

## Script migration

| Existing call | Prototype replacement | Meaning |
|---|---|---|
| Read `segment.thermal_bridges` | `room.properties.ph.thermal_bridges` | Assignment on one HB Room. Old getter warns and sees legacy data only. |
| Treat one Room as the building | `ThermalBridgeCollection.for_rooms(rooms)` | Union over the provided group, including old data. Select the intended segment first. |
| Inspect the whole Model | `model.properties.ph.thermal_bridges` | Physical runs across the Model. Separate accounting is still required. |
| `segment.add_new_thermal_bridge(run)` | `ph.thermal_bridges = ph.thermal_bridges.with_added([run])` | Update a duplicated output Room. Keep its upstream branch unchanged. |
| Write the old dictionary | `ph.thermal_bridges = ThermalBridgeCollection(values)` | Supply run objects, e.g. `old_dict.values()`. This replaces one assignment. |
| Prefix a v1 building | On a working duplicate call `model.properties.ph.promote_legacy_thermal_bridges()` once before splitting | Promote all segment assignments before moving and prefixing the copy. Discard a failed duplicate if HB Core already changed its name. |

The branch's `docs/thermal-bridges.md` includes Python examples. [Pilot](PROTOTYPE.md), [prefix behavior](COPYING.md) and [native replay](NATIVE-REPLAY.md) are reproduced here for readers without local worktrees.

## Evidence limits

A recovery test used fresh single-branch clones plus the bundles, verified the exact heads and ran the commands above. All 56 focused tests passed (40 Honeybee-PH, 6 GH and 10 PHX). The recorded full prototype suites yielded 1,612 Honeybee-PH tests at 83% coverage, 181 GH worker tests and 1,913 PHX passes with 11 skips and one deselection. These are historical results for the identified set. The successful native prefix run and legacy Thermal Bridge tests do not qualify the full building, the combined tree harness, a shipping installer or an untested target. New integration heads must supply their own results.
