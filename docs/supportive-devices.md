---
title: Supportive devices
---

# One supportive device, many HB Rooms

A Supportive Device (`PhSupportiveDevice`: a pump, a fan or another auxiliary
electrical load) is one installation of `quantity` identical units. Its yearly
use is `quantity` × `norm_energy_demand_W` × `annual_period_operation_khrs`
(kWh). An HB Room may be served by several devices, and one device may serve
many HB Rooms: every one of them holds the same read-only object, so two 10 W
pumps running 1,000 h/yr use 20 kWh/yr however many HB Rooms carry them.

`add_supportive_device(device)` stores a read-only snapshot, so the caller's
object stays editable and later edits to it never reach the HB Rooms. Make a
device read-only once to share one object across many HB Rooms:

```python
shared = pump.as_read_only()
for room in rooms:
    room.properties.ph_hvac.add_supportive_device(shared)
```

`room.properties.ph_hvac.supportive_devices` is a read-only set (a
`frozenset`). Adding an equal device again changes nothing; a different device
under an identifier the HB Room already holds is refused.
`remove_supportive_device(device)` (or its identifier) stops it serving that
HB Room only. `room.duplicate()`, `model.duplicate()` and `copy.deepcopy()`
keep the sharing. Any in-place edit of a held device raises `ReadOnlyError`.
To change it, edit a copy and put it in the old one's place on every HB Room
it serves:

```python
edited = held.duplicate()
edited.norm_energy_demand_W = 12
edited = edited.as_read_only()
for room in rooms:
    room.properties.ph_hvac.remove_supportive_device(held)
    room.properties.ph_hvac.add_supportive_device(edited)
```

Setting `device_type` also sets `ihg_usage_profile` (the season its heat gain
counts in) to that type's default, so set an explicit profile after the type.

**Identity.** `model.properties.ph_hvac.supportive_devices` lists each distinct
device once. Two different devices under one identifier are refused before
either is chosen, naming both HB Rooms and the fields that differ. Two equal
devices with their own identifiers are two installations.

**Copies.** A Honeybee prefix (`room.add_prefix`) makes a new device: its
identifier derives from the prefix, the same for every HB Room copied
together, so a copied building gets its own pumps and their load. A blank
prefix, or a copy without one, keeps the device. Devices hold no geometry, so
transforms and units conversion leave them as they are.

**HBJSON.** A Model writes each device once, in full, in
`ph_hvac.supportive_devices` (`registry_version: 2`), and each HB Room lists
the devices serving it by `supportive_device_ids` (`[]` for none). A
standalone HB Room embeds its devices. The reader loads v1 files, where every
HB Room embeds full copies: equal copies become one shared device (a copy that
omits a legacy default equals one that states it) and different copies under
one identifier are refused.

**PHX.** Each certified Building Segment's Variant gets the distinct devices
serving its HB Rooms, including HB Rooms without PH Spaces, each with its own
quantity, power, hours and heat-gain profile. A device serving HB Rooms in two
certified segments is refused before anything is built, since each Variant
would count its full load; HB Rooms outside certification may share it.
