---
title: PV arrays
---

# One PV array, many HB Rooms

A Renewable Energy Device (`PhPhotovoltaicDevice`, a PV array) is one
installation. An HB Room may be served by several arrays, and one array may
serve many HB Rooms. Every HB Room an array serves holds the same read-only
object, so its annual generation is counted once however many HB Rooms carry
it. Which HB Room carries an array says where it enters the model; it does not
divide or multiply the credit.

`add_renewable_device(array)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make an
array read-only once to share one object across many HB Rooms:

```python
shared = array.as_read_only()
for room in rooms:
    room.properties.ph_hvac.add_renewable_device(shared)
```

`room.properties.ph_hvac.renewable_devices` is a read-only set (a
`frozenset`). Adding an equal array again changes nothing; a different array
under an identifier the HB Room already holds is refused.
`remove_renewable_device(array)` (or its identifier) stops it serving that HB
Room only. `room.duplicate()`, `model.duplicate()` and `copy.deepcopy()` keep
the sharing. Any in-place edit of a held array, including its user data,
raises `ReadOnlyError`. To change it, edit a copy and put it in the old one's
place on every HB Room it serves:

```python
edited = held.duplicate()
edited.photovoltaic_renewable_energy = 1200
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.remove_renewable_device(held)
    room.properties.ph_hvac.add_renewable_device(edited)
```

**Identity.** `model.properties.ph_hvac.renewable_devices` lists each distinct
array once. Two different arrays under one identifier are refused before
either is chosen, naming both HB Rooms and the fields that differ. Two equal
arrays with their own identifiers are two arrays: each is reported and
credited. `array_size` is the array's capacity as given; the location and
utilization choices (`location_type`, `onsite_utilization_type`,
`offsite_utilization_type`) keep `None` to leave the choice to the exporter.

**Copies.** A Honeybee prefix (`room.add_prefix`) makes a new array: its
identifier derives from the prefix, the same for every HB Room copied
together, so a copied building gets its own array and its own credit. A blank
prefix, or a copy without one, keeps the array: the same credit, not a second
array. Arrays hold no geometry, so transforms and units conversion leave them
as they are.

**HBJSON.** A Model writes each array once, in full, in
`ph_hvac.renewable_devices` (`registry_version: 2`), and each HB Room lists
the arrays serving it by `renewable_device_ids` (`[]` for none). A standalone
HB Room embeds its arrays. The reader loads v1 files, where every HB Room
embeds full copies: equal copies become one shared array and different copies
under one identifier are refused.

**PHX.** Each certified Building Segment's Variant gets the distinct arrays
serving its HB Rooms, including HB Rooms without PH Spaces, each with its own
size, generation and method choices in WUFI-Passive and METr. An array serving
HB Rooms in two certified segments is refused before anything is built, since
each Variant would credit its full generation; HB Rooms outside certification
may share it.
