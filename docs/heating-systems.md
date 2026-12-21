---
title: Heating systems
---

# One heating system, many HB Rooms

A Heating System is a heat generator that is not a heat pump: direct electric
(`PhHeatingDirectElectric`), a gas or oil boiler (`PhHeatingFossilBoiler`), a
wood boiler (`PhHeatingWoodBoiler`) or district heat (`PhHeatingDistrict`).
Each one is one installation. `percent_coverage` is the fraction (0.0 to 1.0)
of the building's heating load it covers, not a share of each HB Room's load,
so a heater at 0.6 on six HB Rooms still covers 60%. An HB Room may be served
by several systems, and one system may serve many HB Rooms: every one of them
holds the same read-only object.

`add_heating_system(system)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make a
system read-only once to share one object across many HB Rooms:

```python
shared = boiler.as_read_only()
for room in rooms:
    room.properties.ph_hvac.add_heating_system(shared)
```

`room.properties.ph_hvac.heating_systems` is a read-only set (a `frozenset`).
Code that called `.heating_systems.add(system)` now gets a `ReadOnlyError`:
call `add_heating_system(system)` instead. Adding an equal system again changes
nothing; a different system under an identifier the HB Room already holds is
refused. `remove_heating_system(system)` (or its identifier) stops it serving
that HB Room only. `room.duplicate()`, `model.duplicate()` and
`copy.deepcopy()` keep the sharing. Any in-place edit of a held system raises
`ReadOnlyError`. To change it, edit a copy and put it in the old one's place on
every HB Room it serves:

```python
edited = held.duplicate()
edited.percent_coverage = 0.4
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.remove_heating_system(held)
    room.properties.ph_hvac.add_heating_system(edited)
```

**Identity.** `model.properties.ph_hvac.heating_systems` lists each distinct
system once. Two different systems (type, fuel, efficiency or coverage) under
one identifier are refused before either is chosen, naming both HB Rooms and
the fields that differ. Two equal systems with their own identifiers are two
installations, and each keeps its own coverage.

**Copies.** A Honeybee prefix (`room.add_prefix`) makes a new system: its
identifier derives from the prefix, the same for every HB Room copied
together, so a copied building gets its own boiler. A blank prefix, or a copy
without one, keeps the system. Systems hold no geometry, so transforms and
units conversion leave them as they are.

**HBJSON.** A Model writes each system once, in full, in
`ph_hvac.heating_systems` (`registry_version: 2`), and each HB Room lists the
systems serving it by `heating_system_ids` (`[]` for none). A standalone HB
Room embeds its systems. The reader loads v1 files, where every HB Room embeds
full copies: equal copies become one shared system and different copies under
one identifier are refused. [Heat Pump Systems](heat-pump-systems.md) are stored
the same way in their own list.

**PHX.** Each certified Building Segment's Variant gets the distinct systems
serving its HB Rooms, including HB Rooms without PH Spaces, each with its own
coverage. A system that shares an identifier with a Ventilation System, a Heat
Pump System or a hot water tank or heater in the same Variant is refused before
anything is built. A central heater may serve HB Rooms in two certified
segments: coverage is a fraction, so each Variant applies it to its own
heating load and no energy is counted twice.
