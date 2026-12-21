---
title: Hot water systems
---

# One Hot Water System, many HB Rooms

A Hot Water System (`PhHotWaterSystem`) is one installation: its tanks, heaters,
distribution piping (Trunks, Branches and Fixture pipes) and recirculation
piping. An HB Room has at most one. Every HB Room the system serves holds the
same read-only object, so its tap points, tanks and pipes are counted once
however many HB Rooms it serves.

`set_hot_water_system(system)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make a
system read-only once to share one object across many HB Rooms:

```python
shared = system.as_read_only()
for room in rooms:
    room.properties.ph_hvac.set_hot_water_system(shared)
```

`room.duplicate()`, `model.duplicate()` and `copy.deepcopy()` keep the sharing.
Any in-place edit of a held system, a tank, a heater, a pipe, its user data or
its piping method raises `ReadOnlyError`. To change it, edit a copy and assign
it to every HB Room it serves:

```python
edited = room.properties.ph_hvac.hot_water_system.duplicate()
edited.tank_1.storage_capacity = 250
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.set_hot_water_system(edited)
```

`duplicate()` keeps every identifier and shares nothing with the source.
`set_hot_water_system(None)` removes the system from that HB Room only.

**Tap points.** `number_tap_points` is the explicit count when one is set,
including 0, and otherwise the number of Fixture pipes. Set it to `None` to
count the Fixture pipes again. A Model's total is the sum over its distinct
systems: one four-tap system on three HB Rooms is four taps; a second
installation with equal settings adds its own four.

**Identity.** `model.properties.ph_hvac.hot_water_systems` lists each distinct
system once. Two different systems under one identifier are refused before
either is chosen, naming both HB Rooms and the fields that differ. `id_num` is
a number an exporter assigns and is not part of identity. A system owns its
tanks, heaters and pipes: within one system, two different children under one
identifier are refused (adding one is refused at once, rather than silently
replacing the first), and a Trunk listing one Branch twice (or a Branch one
Fixture pipe twice) is refused, since the file keys those lists by identifier
and would keep only one. One Fixture pipe given to two Branches is that one
pipe in each. A Branch or Fixture pipe added on its own gets a Trunk (and
Branch) with identifiers derived from its own, so the same input always gives
the same system.

**Transforms and copies.** Moving, rotating, reflecting or scaling a Model
moves each pipe once; units conversion scales pipe geometry but never
diameters or insulation thickness. A Honeybee prefix (`room.add_prefix`) makes
a new installation: the system, its tanks, heaters, pipes and pipe segments
get identifiers derived from the prefix, the same for every HB Room copied
together. A blank prefix keeps the installation.

**HBJSON.** A Model writes each system once, in full, in
`ph_hvac.hot_water_systems` (`registry_version: 2`), and each HB Room links to
it by `hot_water_system_id` (`null` for none). A standalone HB Room embeds its
system. Both system type names, `PhHvacHotWaterSystemPh` and
`PhHvacHotWaterSystemAbridged`, still read. The reader loads v1 files, where
every HB Room embeds a full copy: equal copies become one shared system and
different copies under one identifier are refused. v1 gave every copied HB Room
a copy of its system under a new identifier with the same pipes. A pipe belongs
to one system, so v1 systems equal in everything but their identifier that list
the same Trunk or recirculation pipe load as one installation. Systems without
pipes stay separate: a plant and tap count copied to each dwelling may be one
installation each.

**PHX.** Each certified Building Segment's Variant gets the distinct systems
serving its HB Rooms, including HB Rooms without PH Spaces, and sums their tap
points. Tanks, heaters, Trunks and recirculation pipes keep their source
identifiers; one identifier is one device or pipe in the Variant, and two
different ones under one identifier are refused before anything is built. A
tank or heater may serve two systems (shared plant: one device); a Trunk or
recirculation pipe belongs to one system, since its fixture pipes are that
system's taps.
Recirculation temperature, hours and the piping method are one setting per
Variant, so PHX names the systems when they disagree. A system with piping or
tap points serving two certified segments is refused, since both Variants
would count it; a system with only tanks and heaters may serve both.
