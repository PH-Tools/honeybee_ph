---
title: Heat pump systems
---

# One heat pump system, many HB Rooms

A Heat Pump System heats, cools or both. Its performance is given either as one
annual value (`PhHeatPumpAnnual`) or as two rated points
(`PhHeatPumpRatedMonthly`). `PhHeatPumpCombined` is not supported yet: creating
or reading one raises `NotImplementedError`.

Each heat pump is one installation. `percent_coverage` is the fraction (0.0 to
1.0) of the building's heating load it covers, and
`cooling_params.percent_coverage` the fraction of its cooling load. Neither is a
share of each HB Room's load, so a heat pump at 0.6 on six HB Rooms still covers
60%. An HB Room may be served by several heat pumps, and one heat pump may serve
many HB Rooms: every one of them holds the same read-only object.

`add_heat_pump_system(system)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make a
system read-only once to share one object across many HB Rooms:

```python
shared = heat_pump.as_read_only()
for room in rooms:
    room.properties.ph_hvac.add_heat_pump_system(shared)
```

`room.properties.ph_hvac.heat_pump_systems` is a read-only set (a `frozenset`).
Code that called `.heat_pump_systems.add(system)` now gets a `ReadOnlyError`:
call `add_heat_pump_system(system)` instead. Adding an equal system again
changes nothing; a different system under an identifier the HB Room already
holds is refused. `remove_heat_pump_system(system)` (or its identifier) stops it
serving that HB Room only. `room.duplicate()`, `model.duplicate()` and
`copy.deepcopy()` keep the sharing. Any in-place edit of a held system, or of
its Cooling Params, raises `ReadOnlyError`. To change it, edit a copy and put it
in the old one's place on every HB Room it serves:

```python
edited = held.duplicate()
edited.cooling_params.recirculation.capacity = 6.0
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.remove_heat_pump_system(held)
    room.properties.ph_hvac.add_heat_pump_system(edited)
```

**Cooling Params.** `cooling_params` holds one set of settings for each cooling
mode: `ventilation`, `recirculation`, `dehumidification` and `panel`. A mode
counts only when its `used` is True. The sets are settings of their heat pump,
not equipment, so two heat pumps never share one: `duplicate()` copies them.

**Identity.** `model.properties.ph_hvac.heat_pump_systems` lists each distinct
system once. Two different systems under one identifier are refused before
either is chosen, naming both HB Rooms and the fields that differ; a changed
cooling setting is a difference. The identifiers of the Cooling Params are not
compared, since each set gets a new one whenever it is remade. Two equal systems
with their own identifiers are two installations, and each keeps its own
coverage.

**Copies.** A Honeybee prefix (`room.add_prefix`) makes a new system: its
identifier derives from the prefix, the same for every HB Room copied together,
so a copied building gets its own heat pump. A blank prefix, or a copy without
one, keeps the system. Systems hold no geometry, so transforms and units
conversion leave them as they are.

**HBJSON.** A Model writes each system once, in full, in
`ph_hvac.heat_pump_systems` (`registry_version: 2`), and each HB Room lists the
systems serving it by `heat_pump_system_ids` (`[]` for none). A standalone HB
Room embeds its systems. The reader loads v1 files, where every HB Room embeds
full copies: equal copies become one shared system and different copies under
one identifier are refused.

**PHX.** Each certified Building Segment's Variant gets the distinct systems
serving its HB Rooms, including HB Rooms without PH Spaces, each with its own
heating and cooling coverage. A system that shares an identifier with a
Ventilation System, a Heating System or a hot water tank or heater in the same
Variant is refused before anything is built. A central heat pump may serve HB
Rooms in two certified segments: coverage is a fraction, so each Variant applies
it to its own loads and no energy is counted twice.
