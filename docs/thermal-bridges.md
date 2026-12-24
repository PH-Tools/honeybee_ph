---
title: Thermal Bridges
---

# Thermal Bridges on HB Rooms

Each HB Room carries its Thermal Bridges as a `ThermalBridgeCollection` at
`room.properties.ph.thermal_bridges`. A collection never changes, so many HB
Rooms can share one safely. Adding or removing runs returns a new collection
and leaves every other HB Room as it was. Building Segments no longer hold
Thermal Bridges.

## Assign runs

```python
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import LineSegment3D, Point3D

from honeybee_energy_ph.construction.thermal_bridge import PhThermalBridge
from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection

edge = PhThermalBridge("edge", LineSegment3D.from_end_points(Point3D(), Point3D(3, 0, 0)))
edge.psi_value = 0.05

rooms = [Room.from_box("A"), Room.from_box("B", origin=Point3D(5, 0, 0))]
shared = ThermalBridgeCollection([edge])
for room in rooms:
    room.properties.ph.thermal_bridges = shared

# -- Add a run to one HB Room only. Room A keeps {edge}.
ph = rooms[1].properties.ph
ph.thermal_bridges = ph.thermal_bridges.with_added([PhThermalBridge("sill", edge.geometry)])

model = Model("Example", rooms)
print(len(model.properties.ph.thermal_bridges))  # -- 2 distinct runs
```

| Need | Use |
|---|---|
| One HB Room's runs | `room.properties.ph.thermal_bridges` |
| Every distinct run on a group of HB Rooms | `ThermalBridgeCollection.for_rooms(rooms)` |
| Every distinct run in a Model | `model.properties.ph.thermal_bridges` |
| Add runs | `ph.thermal_bridges = ph.thermal_bridges.with_added(runs)` |
| Remove runs | `ph.thermal_bridges = ph.thermal_bridges.without(identifiers)` |
| Edit a run | `run.duplicate()`, edit, then add the copy in place of the original |

The runs inside a collection are read-only snapshots. Changing the run you
passed in afterwards does not change the collection.

## Identity

- A run's identifier names one physical Thermal Bridge. Two different runs
  with one identifier conflict, and saving or converting the Model fails.
- A collection's identifier is derived from the identifiers of its runs, so
  the same runs always give the same collection identifier.
- Move, rotate, reflect, scale and unit conversion keep identifiers.
- HB Rooms that share a collection and are moved, rotated, reflected, scaled
  or prefixed together still share one collection afterwards, and each run is
  transformed once rather than once per HB Room. A collection remembers its
  last transform and its last prefix to do this; the memory is never saved.
- `room.add_prefix(prefix)` (used by the HB Move component) makes a new
  physical copy: each run gets an identifier derived from the prefix and its
  current identifier. HB Rooms copied with the same prefix keep sharing their
  runs. A blank prefix keeps the identifiers. Use a different prefix for each
  physical placement.

## HBJSON

A Model writes `format_version: 2` in its `ph` properties, each run once in
`thermal_bridges`, the distinct membership lists in
`thermal_bridge_collections`, and `thermal_bridge_collection_id` on each HB
Room. A standalone HB Room writes its collection inline as
`thermal_bridge_collection`.

Files written before version 2 stored runs on the Building Segment. On load,
every HB Room in that segment gets all of the segment's runs as one shared
collection.

## Removed Building Segment API

`BldgSegment.thermal_bridges` and `BldgSegment.add_new_thermal_bridge` raise
`SegmentThermalBridgesRemovedError`, which names the replacements above. Under
IronPython 2.7, `hasattr(segment, "thermal_bridges")` returns `False` instead of
raising, so do not use `hasattr` to look for Thermal Bridges.
