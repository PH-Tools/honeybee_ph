---
title: Foundations
---

# Foundations on HB Rooms

A Foundation is one ground interface: a heated or unheated basement, a slab on grade or a
vented crawlspace. Attach it to the HB Rooms it belongs to with
`room.properties.ph.add_foundation(...)`. A Foundation attached to several HB Rooms is
still one ground interface, and PHX counts it once.

An HB Room holds its Foundations **read-only**, and HB Rooms carrying the same Foundation
share one object. Copying, moving, rotating, scaling, prefixing or converting the units of
an HB Room keeps its Foundations. No change on one Grasshopper branch can reach another
branch that carries the same Foundation.

## Attach a Foundation

```python
from honeybee.model import Model
from honeybee.room import Room
from ladybug_geometry.geometry3d import Point3D

from honeybee_ph.foundations import PhSlabOnGrade

slab = PhSlabOnGrade()
slab.display_name = "Main slab"
slab.floor_slab_area_m2 = 120.0
slab.floor_slab_exposed_perimeter_m = 44.0
slab.floor_slab_u_value = 0.12
slab = slab.as_read_only()  # -- One read-only object for every HB Room on it

ground_floor = [Room.from_box("A"), Room.from_box("B", origin=Point3D(5, 0, 0))]
for room in ground_floor:
    room.properties.ph.add_foundation(slab)

model = Model("Example", ground_floor + [Room.from_box("C", origin=Point3D(0, 0, 3))])
print(len(model.properties.ph.foundations))  # -- 1
```

Attaching an editable Foundation stores a read-only copy, so later edits to the editable
object never reach the HB Room. Attach a Foundation to the HB Rooms that sit on it, or to
just one of them: the result is the same single ground interface. Removing it from its last
HB Room removes it from the Model.

## Change a Foundation

Editing a Foundation in place raises `ReadOnlyError`, and so does changing the list
`ph.ph_foundations` returns. Edit a copy and swap it in on every HB Room that carries it.
The copy keeps the identifier, so it is the same ground interface:

```python
edited = ground_floor[0].properties.ph.ph_foundations[0].duplicate()
edited.floor_slab_area_m2 = 125.0
edited = edited.as_read_only()
for room in ground_floor:
    room.properties.ph.remove_foundation(edited.identifier)
    room.properties.ph.add_foundation(edited)
```

A separate ground interface, such as the slab of a second building, needs a new Foundation
with its own identifier. Prefixing HB Rooms never creates one: a prefix may only be a label.

| Need | Use |
|---|---|
| The Foundations of one HB Room | `room.properties.ph.ph_foundations` |
| Attach or detach one | `ph.add_foundation(f)`, `ph.remove_foundation(identifier)` |
| Replace them all | `ph.ph_foundations = [...]` |
| An editable copy with the same identifier | `foundation.duplicate()` |
| A read-only Foundation to share | `foundation.as_read_only()` |
| The Model's distinct Foundations, in HB Room order | `model.properties.ph.foundations` |
| The distinct Foundations of any HB Rooms | `foundations.foundations_for_rooms(rooms)` |

## Values

Areas, lengths and U-values are absolute SI values (`_m2`, `_m`, W/m²K). No transform
changes them, units conversion included. After a deliberate geometric scale, recompute them
from the new geometry. An explicit `0.0` is a value, never "not set".

## Conflicting copies

Two different Foundations with one identifier (for example a held Grasshopper output and
its edited recompute) are refused wherever the HB Rooms meet: attaching both to one HB
Room, the Model's `foundations`, saving the HB Model and PHX conversion. Nothing picks one
of them. Foundations compare by type, identifier, name, values and user data.

## HBJSON

The HB Model writes each Foundation once, in `foundations`, and each abridged HB Room lists
its links in `ph_foundation_ids`. Loading shares one read-only Foundation among the linked
HB Rooms, and only those. In a file with `registry_version: 2` every HB Room must list its
links (`[]` for none), every link must resolve, every Foundation must be used and none may
be written twice. An older file embeds a full copy on each HB Room in `ph_foundations`;
equal copies load as one Foundation, different copies under one identifier are refused, and
an HB Room without the key has no Foundations. A standalone HB Room embeds its Foundations
in `ph_foundations`.
