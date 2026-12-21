---
title: Exhaust ventilators
---

# One exhaust ventilator, many HB Rooms

An Exhaust Ventilator is a local extract device: a clothes dryer
(`ExhaustVentDryer`), a range hood (`ExhaustVentKitchenHood`) or a fan with its
own flow and runtime (`ExhaustVentUserDefined`). It is not part of the
fresh-air Ventilation System. Each one is one installation of `quantity`
identical units; `exhaust_flow_rate_m3s` and `annual_runtime_minutes` describe
one unit. An HB Room may be served by several devices, and one device may serve
many HB Rooms: every one of them holds the same read-only object.

`add_exhaust_vent_device(device)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make a
device read-only once to share one object across many HB Rooms:

```python
shared = hood.as_read_only()
for room in rooms:
    room.properties.ph_hvac.add_exhaust_vent_device(shared)
```

`room.properties.ph_hvac.exhaust_vent_devices` is a read-only set (a
`frozenset`). Code that called `.exhaust_vent_devices.add(device)` now gets a
`ReadOnlyError`: call `add_exhaust_vent_device(device)` instead. Adding an
equal device again changes nothing; a different device under an identifier the
HB Room already holds is refused. `remove_exhaust_vent_device(device)` (or its
identifier) stops it serving that HB Room only. `room.duplicate()`,
`model.duplicate()` and `copy.deepcopy()` keep the sharing. Any in-place edit of
a held device raises `ReadOnlyError`. To change it, edit a copy and put it in
the old one's place on every HB Room it serves:

```python
edited = held.duplicate()
edited.exhaust_flow_rate_m3s = 0.08
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.remove_exhaust_vent_device(held)
    room.properties.ph_hvac.add_exhaust_vent_device(edited)
```

**Identity.** `model.properties.ph_hvac.exhaust_vent_devices` lists each
distinct device once. Two different devices (type, flow, runtime or quantity)
under one identifier are refused before either is chosen, naming both HB Rooms
and the fields that differ. Two equal devices with their own identifiers are
two installations.

**Copies.** A Honeybee prefix (`room.add_prefix`) makes a new device: its
identifier derives from the prefix, the same for every HB Room copied
together, so a copied building gets its own hoods and dryers. A blank prefix,
or a copy without one, keeps the device. Devices hold no geometry, so
transforms and units conversion leave them as they are.

**HBJSON.** A Model writes each device once, in full, in
`ph_hvac.exhaust_vent_devices` (`registry_version: 2`), and each HB Room lists
the devices serving it by `exhaust_vent_device_ids` (`[]` for none). A
standalone HB Room embeds its devices. The reader loads v1 files, where every
HB Room embeds full copies: equal copies become one shared device and different
copies under one identifier are refused.

**PHX.** Each simulated Zone of a certified Building Segment's Variant gets the
distinct devices serving the segment's HB Rooms. WUFI-Passive and METr have no
quantity on an exhaust record. A user-defined record therefore writes the total
flow of all its units at the runtime of one; a hood or dryer record writes the
flow of one unit, since the target takes their exhaust from its usage pattern.
A quantity of 0 writes no record. A device serving HB Rooms in two certified
segments is refused before anything is built, since each Variant would model
the whole installation; HB Rooms outside certification may share it.
