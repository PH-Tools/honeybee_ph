# Faster Grasshopper work and smaller HBJSON on large models

- **DATE:** 2026-12-24, measured against 2.0.3
- **STATUS:** A done: the advice is on the [Quick Start page](https://passivehousetools.com/honeybee-ph/quick-start/) ([PR](https://github.com/PH-Tools/PH-Tools.github.io/pull/1)), and the example definition does not connect `indent_`. B, C and the benchmark work done (#245). D done (#246). E done (#247). Results in section 4. F done: PHX reads `ShadeMesh` since 2.1.44 (PHX #414), PH-Navigator shows it (#142), and the Quick Start page recommends it (honeybee_grasshopper_ph #149, installer v2.1.1). Only G is left; it waits for the next file format change. Decisions are in section 5.
- **AUTHOR:** Claude, for Ed May
- **ISSUE:** see the table below

| Issue | Covers |
|---|---|
| [honeybee_ph #245](https://github.com/PH-Tools/honeybee_ph/issues/245) | B and C, with the benchmark work |
| [honeybee_ph #246](https://github.com/PH-Tools/honeybee_ph/issues/246) | D |
| [honeybee_ph #247](https://github.com/PH-Tools/honeybee_ph/issues/247) | E |
| [PHX #414](https://github.com/PH-Tools/PHX/issues/414) | F, PHX reads `ShadeMesh` |
| [ph-navigator #142](https://github.com/bldgtyp/ph-navigator/issues/142) | F, the viewer reads `ShadeMesh` |
| [honeybee_grasshopper_ph #149](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/149) | A now, and the canvas part of F last |

G has no issue. It waits for the next file format change.

## 1. Summary

| # | Change | Where | Measured effect | Format change | Effort |
|---|---|---|---|---|---|
| A | Save HBJSON without indentation | Canvas setting, no code | Files on disk: multifamily 84 → 21 MB, shade-heavy 118 → 67 MB | No | Minutes |
| B | Space copies share their geometry instead of rebuilding it | `honeybee_ph/space.py` | `duplicate` 0.19 → 0.07 s | No | Small |
| C | A Thermal Bridge collection remembers its last transform and prefix | `honeybee_ph/thermal_bridge_collection.py` | Move 0.92 → 0.42 s. Room-by-room copy 2.56 → 1.13 s | No | Small |
| D | Build Space volume geometry only when it is read, and carry it unread through copies and saves | `honeybee_ph/space.py` | Load + duplicate + `to_dict` 0.92 → 0.72 s | No | Medium |
| E | Leave blank `ph` and `ph_hvac` off Shades and Faces | `properties/shade.py`, `properties/face.py` in both packages | About 7 MB off the shade-heavy file, 0.4 MB off the multifamily | No, but the file content changes | Small |
| F | Write context shading as `ShadeMesh` | PHX and PH-Navigator first, then the canvas | About 62 → 7 MB of shades at best | No, but cross-repo | Medium |
| G | Stop writing derivable Space geometry | `honeybee_ph/space.py` | Multifamily 16.4 → 8.7 MB | **Yes** | Large |

Recommended: do A today, then ship B and C together as one PR. E and D follow as separate PRs, both approved.
F runs across three repositories, PHX first. Hold G until another reason to raise the file format appears.

## 2. What was measured

Two production models, loaded with 2.0.3:

- **Multifamily:** about 300 HB Rooms, 500 Spaces and 100 Thermal Bridges shared by every HB Room.
- **Shade-heavy:** about 70,000 context Shades and no HB Rooms.

B and C were timed on 60 HB Rooms of the multifamily model, in Rhino 8's own IronPython 2.7
assemblies, one process per configuration. D was timed on the same 60 HB Rooms, after B. Every patch was applied in
memory only. `to_dict()` output for B, C and D matched the unpatched output exactly on the multifamily
model.

| IronPython, best run, 60 HB Rooms | Duplicate | Move | All 60 copied, moved and prefixed one at a time |
|---|---|---|---|
| 2.0.3 | 0.19 s | 0.92 s | 2.56 s |
| B only | 0.07 s | 0.83 s | 2.28 s |
| C only | 0.20 s | 0.42 s | 1.13 s |
| Enum table cache only | 0.17 s | 0.84 s | 2.38 s |
| All three | 0.07 s | 0.30 s | 0.88 s |

On the whole multifamily model, IronPython takes about 0.6 s to duplicate, 4.6 s to move and 5 s to load.
Most Honeybee-PH components duplicate every HB Room they receive, so 12 in a row cost about 7 s per solve.

**Limits.** The machine was busy, so read these as ratios. Timing ran outside Rhino on .NET 9. The
IronPython runs left the context Shades out; 10,000 Shades alone took 0.7 s to load, 0.9 s for
`to_dict` and 1.2 s to write. The test environment had
no Honeybee-REVIVE or Honeybee-Radiance, which add their own properties in Rhino, so real files and times
are somewhat larger. Sizes for E and G are for files without indentation or spaces, re-saved by 2.0.3.

## 3. The changes

### A. Save without indentation

The multifamily file on disk was indented by 4 spaces and the shade-heavy one by 2. *HB Dump Objects* indents only when its `indent_`
input is set. *HB Object to String* always indents by 4. Both are Ladybug Tools components. No Honeybee-PH
writer was found that indents HBJSON. Check the template definitions for a connected `indent_`.

Ladybug Tools' default separators cost a further 6%. That is an upstream change and not worth chasing.

### B. Share Space geometry between copies

`SpaceVolume`, `SpaceFloor` and `SpaceFloorSegment` rebuild every `Face3D` in `__copy__`. Honeybee's own
`Face` shares it, because Ladybug geometry does not change after it is made. The transforms also call
`duplicate()` first, then overwrite the geometry they just copied. Sharing the references fixes both.
Keep the list itself separate: `new_volume.geometry = list(self.geometry)`.

### C. Remember the last transform on a Thermal Bridge collection

HB Rooms share one collection, but each HB Room's `move()` transforms all of its runs again: rooms × runs
copies, and the moved HB Rooms no longer share a collection. The v2 plan deferred a cache until a budget
required one ([phase 01](../archive/unified-model-registry-v2/phases/01-thermal-bridges.md)). The timings
above are that evidence.

Keep one entry on the immutable collection: method, arguments (compared by value) and result. Do the same
for `prefixed()`. The result is shared again, so writing the moved Model also gets faster (0.47 → 0.21 s).
Keep the entry out of `to_dict()`, `copy.deepcopy()` and pickling.

### D. Build volume geometry on first read

`Space.from_dict` is about 40% of load time, nearly all of it building `Face3D` objects. Hold the volume's
geometry dicts and build the faces on first read.

Lazy loading alone gains nothing: the first `duplicate()` reads the geometry and pays the cost then. The held
dicts must pass through `__copy__` and `to_dict` unread.

| IronPython, best run, 60 HB Rooms, after B | Load | Duplicate | `to_dict` | Total |
|---|---|---|---|---|
| Built on load, as now | 0.66 s | 0.08 s | 0.18 s | 0.92 s |
| Lazy only | 0.45 s | 0.28 s | 0.18 s | 0.92 s |
| Lazy, carried through copies and saves | 0.47 s | 0.07 s | 0.16 s | 0.72 s |

- A transform still has to build the faces, so a canvas that moves the Model gains nothing.
- Invalid geometry will raise on first read instead of on load (accepted by Ed).

As built (#246), three details differ from the prototype:

- **The dicts are not written back untouched.** Ladybug re-normalizes a face's plane each time it loads one, so
  about 14% of synthetic faces changed in the last digit of the plane after one load and save. The save repeats
  that arithmetic, without building the face, so the file is the same as before.
- **A single face is built during a save if Ladybug would change it or might reject it**: no plane, a clockwise
  boundary, or holes on a face with more than 400 vertices. Files from Honeybee-PH rarely hold such faces, but
  other tools may write them. Invalid geometry therefore also raises on save.
- **A volume and its copies build each face once between them**, on the first read by any copy.

### E. Leave off blank Shade and Face properties

This changes what 2.x writes, which Ed approved; `format_version` stays at 2. Each Shade writes a `ph` and a `ph_hvac` dict that hold only a type and `id_num: 0`. The 2.0.3 reader loads
a Model without them on Shades and Faces, and writes the same file back (checked on the whole multifamily model). 2.0.0 and the current PHX, PH-Navigator and
schema read it too (section 4). **Do not** do this for Apertures: the released reader fails
when their `ph` dict is missing.

Honeybee-REVIVE writes the same kind of blank dict, about 6% of the shade-heavy file. That is a change in
its own repository.

### F. Context shading as `ShadeMesh`

Each context Shade costs about 900 bytes for one face. The same faces as one mesh take about a ninth of the
space. That is the best case: PHX and PH-Navigator group Shades by `display_name`, so the real result is one
mesh per name, and faces with more than four vertices need splitting. Writing the JSON text costs more than
`to_dict` in IronPython, so E and F also save time.
Honeybee-PH already round-trips a `ShadeMesh`. PHX reads only `orphaned_shades` and PH-Navigator reads only
`model.shades`: with one shading face stored as a mesh, both returned no shading and no message. So
**switching the canvas first would drop the shading**. The order is: PHX
and PH-Navigator read `shade_meshes`, both release, then the canvas changes.

### G. Derivable Space geometry

In the multifamily model every volume equals its floor extruded by the ceiling height, and every
floor equals its only segment. Not writing them, or their planes, halves the file. Released 2.x readers
would load empty volumes with no error, and the PH-Navigator viewer draws `volumes[].geometry`. That requires
a new `format_version`. It also rests on one model from one authoring route: volumes drawn by hand need not
be extrusions.

### Not recommended

- **Enum table cache.** `CustomEnum` rebuilds its uppercase lists on every assignment. It looks costly in a
  profile, but alone it gains about 7%, close to the noise, and C removes most of those calls.
- **gzip HBJSON.** It shrinks the multifamily file to about 2 MB, but every reader would need to change.

## 4. Work order

1. **Benchmark first.** `scripts/shared_collections_benchmark.py` has no Spaces and no Shades, so it cannot see
   B, D, E or F. Add Spaces (some with holes), context Shades and a chain of 12 duplicates.
2. **PR 1: B and C.** Tests: a copy edited afterwards leaves the original unchanged; HB Rooms moved together
   share one collection; a second move with a different vector is not served from the cache; Thermal Bridge
   transforms on the benchmark fall from rooms × runs to runs.
3. **E**: done in #247, by [PR #253](https://github.com/PH-Tools/honeybee_ph/pull/253).
4. **D**: done in #246, ahead of E.
5. **F**: PHX #414 and ph-navigator #142, then the canvas advice in honeybee_grasshopper_ph #149.

**Results of 1 and 2 (#245).** The benchmark's new `spaces` case is the `thermal_bridges` Model (315 HB
Rooms sharing 113 runs) with 630 Spaces and 2,000 context Shades. CPython 3.10, one machine, best of two runs:

| `spaces` case | Before | After |
|---|---|---|
| Thermal Bridge moves, Model move | 35,595 | 113 |
| Thermal Bridge moves, room-by-room copy | 35,595 | 113 |
| Duplicate | 0.44 s | 0.24 s |
| Move 10 m | 2.61 s | 0.66 s |
| Room-by-room copy (duplicate, move, prefix) | 5.86 s | 0.80 s |
| Chain of 12 duplicates | 5.57 s | 3.38 s |

`to_dict()` of the loaded, duplicated, moved, rotated, reflected, scaled, prefixed, room-by-room and
12-times-duplicated Model was byte-identical before and after (leaving out `team` and the energy
properties, whose order varies between runs). The same checks pass in Rhino 8's IronPython 2.7.12.

Compare outputs with a small tolerance or with areas already computed: a cached floor area can differ from a
recomputed one in the last digit (75.0 against 74.99999999999999), with or without these changes. A new Model
also gets a new `ProjectTeam` with random identifiers, so leave `team` out when comparing copies.

**Results of D (#246).** 540 synthetic Spaces on their own, CPU time, one process per version. IronPython is the
middle of three runs, each the best of 15. CPython is one such run. The machine was busy, so read these as ratios:

| | IronPython before | after | CPython before | after |
|---|---|---|---|---|
| Load | 0.25 s | 0.15 s | 0.19 s | 0.06 s |
| Duplicate | 0.08 s | 0.07 s | 0.02 s | 0.02 s |
| `to_dict` | 0.03 s | 0.06 s | 0.02 s | 0.07 s |
| Total | 0.36 s | 0.28 s | 0.23 s | 0.15 s |

`to_dict` of unread faces is slower than before, because it repeats Ladybug's plane and winding arithmetic. On
60 whole HB Rooms the total gain was between 0 and 8% in IronPython in the last runs, and 18% in CPython. The first
move now builds the faces, so loading and then moving costs about the same as before.

The new version wrote the same values as the old one for 420 synthetic volumes (missing planes, clockwise
boundaries, holes, meshes, survey coordinates and invalid faces included) when saved, copied, read and
transformed, in both Pythons.

**Results of E (#247).** Four test models were each saved with and without the blank dicts. Honeybee-PH 2.0.0
and 2.0.6 load both files as the same Model. PHX writes the same WUFI XML and METr JSON content from both,
PH-Navigator extracts the same viewer data, and both pass `honeybee-ph-schema`. The work also fixed the loader:
the `id_num` of a Shade or Face was written but never read back. Apertures outside an HB Room still lose their
`ph` values on load ([#255](https://github.com/PH-Tools/honeybee_ph/issues/255)).

**Timing in IronPython without Rhino.** Build a small .NET console program that references `IronPython.dll`,
`IronPython.Modules.dll`, `Microsoft.Scripting.dll` and `Microsoft.Dynamic.dll` from the Rhino 8 app bundle. Add
its `RhinoDLR_Python.rhp/Lib` folder, this repository and the `.venv` site-packages to the search path. Link
`libMono.Unix.dylib` (the build for the machine's processor) beside the program, and resolve
`System.CodeDom.dll` from the .NET SDK. Run one configuration per process, one process at a time.

## 5. Decisions

**Decided by Ed, 2026-12-24**

- E: a 2.x release may stop writing blank Shade and Face properties (#247).
- D: invalid volume geometry may raise on first read instead of on load (#246).

**Open**

- None. G waits for the next file format change.
