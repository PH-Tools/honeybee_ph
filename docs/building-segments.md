---
title: Building Segments
---

# Building Segments on HB Rooms

Every HB Room belongs to one Building Segment at `room.properties.ph.ph_bldg_segment`.
The segment's identifier names the group: all HB Rooms with the same identifier are one
Building Segment, which becomes one PHPP file, one WUFI-Passive Case or one PHX Variant.
Its Site, climate, certification settings, conversion factors, set points and summer
ventilation describe that whole group.

An HB Room holds its Building Segment **read-only**, and HB Rooms in the same group share
one object. Copying, moving or prefixing an HB Room keeps the segment. No change on one
Grasshopper branch can reach another branch that carries the same segment.

## Group HB Rooms

```python
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import Point3D

from honeybee_ph.bldg_segment import BldgSegment

segment = BldgSegment()
segment.display_name = "Block A"
segment.num_dwelling_units = 12
segment = segment.as_read_only()  # -- One read-only object for the whole group

rooms = [Room.from_box("A"), Room.from_box("B", origin=Point3D(5, 0, 0))]
for room in rooms:
    room.properties.ph.ph_bldg_segment = segment

model = Model("Example", rooms)
print(len(model.properties.ph.bldg_segments))  # -- 1
```

Assigning an editable segment stores a read-only copy, so later edits to the editable
object never reach the HB Room. Call `as_read_only()` once and assign the result when many
HB Rooms should share one object. An HB Room never assigned a segment has its own default
one, so HB Rooms that were never grouped stay separate Building Segments.

## Change a segment

Editing the segment in place raises `ReadOnlyError`, at any depth:

```python
room.properties.ph.ph_bldg_segment.num_dwelling_units = 4                 # -- ReadOnlyError
room.properties.ph.ph_bldg_segment.site.climate.display_name = "Other"    # -- ReadOnlyError
```

Edit a copy and assign it to every HB Room of the group. The copy keeps the identifier, so
the HB Rooms stay one Building Segment:

```python
edited = rooms[0].properties.ph.ph_bldg_segment.duplicate()
edited.num_dwelling_units = 4
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph.ph_bldg_segment = edited
```

A separate assessment, such as a second building certified on its own, needs a new
`BldgSegment()` with its own identifier. Prefixing HB Rooms never creates one.

| Need | Use |
|---|---|
| The segment of one HB Room | `room.properties.ph.ph_bldg_segment` |
| An editable copy with the same identifier | `segment.duplicate()` |
| A read-only segment to share | `segment.as_read_only()` |
| The Model's distinct segments, in HB Room order | `model.properties.ph.bldg_segments` |
| Each segment with its HB Rooms | `model.properties.ph.rooms_by_bldg_segment()` |
| Any list of HB Rooms grouped by segment | `bldg_segment.group_hb_rooms_by_bldg_segment(rooms)` |

## Conflicting copies

Two different segments with one identifier (for example a held Grasshopper output and
its edited recompute, or one HB Room's group edited alone) are refused wherever the HB
Rooms meet: the Model's `bldg_segments`, saving the HB Model and PHX conversion. Nothing
picks one of them. Segments compare by their content; the identifiers of nested objects
(Site, factors, set points, ...) are ignored, because older files omit them and every load
creates new ones.

## HBJSON

The HB Model writes each Building Segment once, in `building_segments`, and each abridged HB
Room links to it with `ph_bldg_segment_id`. Loading shares one read-only segment among the
linked HB Rooms. A link to a segment the file does not define is refused: the program that
wrote the file lost it. In a file with `format_version: 2` every HB Room must link to a
segment, every segment must be used, and no segment may be written twice. An older file may
repeat an equal segment, and an HB Room without a link keeps its own default segment. A
standalone HB Room embeds its segment in `ph_bldg_segment`.
