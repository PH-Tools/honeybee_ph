---
title: Moving to version 2
card_title: Moving to version 2
card_description: "What changes in Honeybee-PH, PHX and the Grasshopper components 2.0, for users and script authors."
---

# Moving to version 2

Honeybee-PH, PHX and the Honeybee-PH Grasshopper components are released together as 2.0.0. Update all
of them at once. A mixed set stops with a message that says what to update, and writes no export.

- **Your version 1 files and Grasshopper definitions keep working.** You do not need to resave a file,
  replace components or rewire anything. The exception is a file that holds two different objects under
  one identifier: see [Files that no longer load](#files-that-no-longer-load).
- **Files saved by version 2 need version 2.** Anyone you send one to has to update first.
- **Some exported numbers change.** See [Exported numbers that change](#exported-numbers-that-change)
  before you compare a new export with an old one.

## Updating

**Rhino and Grasshopper.** Download the new `hbph_installer.ghx` from the
[latest release](https://github.com/PH-Tools/honeybee_grasshopper_ph/releases/latest), open it in
Grasshopper, set the toggle to True and restart Rhino.

Do not reuse an installer you saved earlier. It installs the new components but can leave the old
Honeybee-PH library in place. If that happens, every component shows this message:

```text
These Honeybee-PH components need the honeybee-ph 2.x library, but the one installed is older.
Download and run the latest hbph_installer.ghx from ...
```

**On Windows**, installers before 2.0 did not update a Honeybee-PH library that was already installed.
The new one does.

**Python.**

```bash
pip install --upgrade honeybee-ph PHX
```

## Messages you may see

| Message | Meaning | What to do |
|---|---|---|
| `Failed to apply ph properties to the Model: 'bldg_segments'` | Version 1 opened a file saved by version 2. The file is not damaged. | Update to version 2 |
| `... the installed PHX is older than 2.0 ...` | Honeybee-PH was updated and PHX was not | Update both packages |
| `This PHX needs honeybee-ph 2.x` | PHX was updated and Honeybee-PH was not | Update both packages |
| `This HB Model was saved by a newer version of Honeybee-PH, in file format 3` | A later version saved the file | Update both packages |
| `... is read-only ...` | A script changed an object that several HB Rooms share | See [For script authors](#for-script-authors) |
| `... share the identifier ...` | Two different versions of one object met in one HB Model, often from an old copy held in a Data Dam | Recompute the held branch, or give the second object its own component |

### Files that no longer load

A version 1 file can hold several copies of one object. If two copies with the same identifier differ,
for example a heater at 60% on one HB Room and at 40% on another, version 1 kept one of them without a
message. Version 2 stops and names the object, the HB Rooms by their position in the file, counted from 0,
and the fields that differ. Fix it in the
Grasshopper definition or script that made the file: use one object for all the HB Rooms it serves, or a
separate component for each installation, then save the file again.

### Two cases version 1 does not catch

Version 1 stops on a complete HB Model saved by version 2. It cannot recognize these two, and opens
them with data missing and no message:

- HB Rooms saved on their own, not as an HB Model. Their Thermal Bridges are missing.
- An HB Model written from Python with the `ph_hvac` properties but not `ph`. All its mechanical
  systems are missing.

Share a complete HB Model when the other person may still be on version 1.

## What changes in Grasshopper

- **Thermal Bridges can be added at any point,** including after HBPH - Bldg Segment, on some or all of
  the HB Rooms.
- **One component makes one object.** A Ventilation System, PV array or heater given to forty HB Rooms
  is one installation, and it stays one when you move, copy or save the HB Rooms.
- **A prefix makes new equipment.** Copy a building with a Honeybee prefix and the copy has its own
  systems, devices and Thermal Bridges. Without a prefix it still refers to the original ones, so
  move all the HB Rooms a system serves together. A copy that was moved without a prefix has the same ducts,
  pipes or Thermal Bridges in a second place, and version 2 refuses to save it beside the original.
  Foundations are the exception: a prefix never makes a new one, so give each building its own
  HBPH - Create Foundation.
- **Several certified Building Segments may use the same item.** WUFI-Passive and METr cases can be
  parts of one building or alternatives for the whole of it, and PHX cannot tell which. Each case counts
  the item in full, as in version 1. PHX now lists the shared items in one warning.
- **Different objects under one identifier stop the save or export.** Version 1 kept one of them and
  dropped the other without a message.
- **Typed zeros are kept** in Create Foundation, Create Supportive Device, Create Space Conditioning
  System and the hot water heater and tank. Version 1 read some of them as blank.
- **A Foundation without a name gets one.** Version 1 exported it as `None`. Version 2 exports
  `_unnamed_foundation_` followed by the first eight characters of its ID.
- **PHPP takes one Foundation.** An export with more than one now stops before it writes to the workbook.

## Exported numbers that change

These are the changes found by comparing version 1 and version 2 exports of the same files. Apart from
them the compared values are equal. Running ID numbers can differ.

| When | Version 1 | Version 2 | Targets |
|---|---|---|---|
| A Thermal Bridge has a quantity other than 1 | Length written without the quantity, unless PHX had merged it with another | Length × quantity | WUFI, METr |
| Thermal Bridges differ only in fRsi, with grouping on | Merged into one | Separate rows | All |
| Several heat pumps cool the same case | WUFI: average capacity and COP. METr: the last heat pump only | Capacity and airflow added. One COP that uses the same electricity as the separate units | WUFI, METr |
| A percentage is typed in `_percent_bldg_cooling_covered` on Create Space Conditioning System | Ignored, 100% exported | Exported | WUFI, METr |
| Recirculation cooling is 200 kW or more | WUFI systems gained a dehumidification setting nobody entered | Setting left as entered | WUFI |
| Several recirculation heat pumps have different minimum coil temperatures | WUFI: the average. METr: the last heat pump's | The lowest | WUFI, METr |
| Recirculation cooling of 200 kW or more covers less than 100% of the load | The WUFI systems covered 100% together | They cover what you entered | WUFI |
| A zone has several range hoods or dryers | One line each, or with exhaust merging on, one line with the flows added | One range hood line and one dryer line, each at the average flow of one unit | WUFI, METr |
| The HB Model has several Building Segments | Since PHX 1.61.31, each segment shaded the others | They do not, unless you turn on `_shade_between_segments` in Write WUFI XML Settings (`shade_between_segments` in PHX). Solar gains rise | WUFI, METr |
| A hot water system is copied to several HB Rooms | Tap points could be counted once per copy | Counted once | PHPP |
| A hot water tap count of 0 is entered | Read as blank, fixtures counted | 0. WUFI and METr have no such count and still list the drawn fixtures | PHPP |
| The average recirculation hours are not a whole number | Cut to the hour, 12.5 became 12 | Rounded, 13 | WUFI, METr |
| A heat pump has a rating temperature of 0 °C | Written as blank | 0 | METr |
| Several cases share a dwelling and only one states its number of people | The others exported no occupants | They keep the occupants from their HB People loads | WUFI, METr |
| A wood boiler uses its default fuel | Export stopped | Exports | WUFI, METr |

Examples for the cooling and exhaust rows:

| Model | Version 1 | Version 2 |
|---|---|---|
| Recirculation 5 kW at COP 3 and 8 kW at COP 4, each covering 50% of cooling | WUFI 6.5 kW at COP 3.5. METr 8 kW at COP 4 | 13 kW at COP 3.43 in both |
| Two range hoods of 100 and 200 m³/h, merging off (the default) | Two lines, 100 and 200 m³/h | One line, 150 m³/h |
| The same with merging on | One line, 300 m³/h | One line, 150 m³/h |

- **Enter real cooling coverages.** They weight the combined COP. Heat pumps all left at 100% count
  equally, whatever their size.
- **PHX warns** when heaters and heat pumps together cover more than 100% of a heating or cooling load.
  Every system starts at 100%, so two heaters left as they are give the warning.
- **Shading between Building Segments** is off because PHX cannot tell parts of one site from alternative
  versions of one building. Turn it on when the segments are neighboring buildings or parts of one.
  HB Rooms that never went through HBPH - Bldg Segment are one segment each, so they are affected too.
- **The range hood and dryer rule** follows the Phius Certification Guidebook. User-defined exhaust still
  writes the total flow.
- **Hot water systems in version 1 files.** Version 1 gave each HB Room its own copy with its own
  identifier. Copies that share a trunk or recirculation pipe and are otherwise equal load as one system.
  If copies share a pipe but differ, the export stops and names them. Systems without pipes stay separate.
- **Importing a WUFI file** with several cooling heat pumps in one system now divides the capacity and
  airflow between them. Version 1 gave each the whole amount.

## For script authors

An object held by an HB Room is now read-only, because other HB Rooms may share it. In version 1 an edit
could reach other HB Rooms or be lost without a message. Version 2 raises `ReadOnlyError`, and the message names
the replacement. The rule is the same everywhere: **edit a copy, then assign the copy.**

```python
ph = room.properties.ph
segment = ph.ph_bldg_segment.duplicate()  # editable, same identifier
segment.num_floor_levels = 4
shared = segment.as_read_only()           # one object for the whole group
for rm in rooms_in_the_group:
    rm.properties.ph.ph_bldg_segment = shared
```

| Version 1 | Version 2 |
|---|---|
| `ph.ph_bldg_segment.<field> = value` | Edit `ph.ph_bldg_segment.duplicate()` and assign it to every HB Room of the group |
| `segment.thermal_bridges` | `room.properties.ph.thermal_bridges` for one HB Room, `ThermalBridgeCollection.for_rooms(rooms)` for a group (`from honeybee_ph.thermal_bridge_collection import ThermalBridgeCollection`), `model.properties.ph.thermal_bridges` for all |
| `segment.add_new_thermal_bridge(tb)` | `ph.thermal_bridges = ph.thermal_bridges.with_added([tb])` |
| `ph.ph_foundations.append(f)` (did nothing) | `ph.add_foundation(f)`, `ph.remove_foundation(identifier)` or `ph.ph_foundations = [...]` |
| `ph_hvac.ventilation_system.<field> = value` | Edit `ph_hvac.ventilation_system.duplicate()`, then `ph_hvac.set_ventilation_system(system)` |
| `ph_hvac.hot_water_system.<field> = value` | Edit `ph_hvac.hot_water_system.duplicate()`, then `ph_hvac.set_hot_water_system(system)` |
| `ph_hvac.exhaust_vent_devices.add(d)` | `ph_hvac.add_exhaust_vent_device(d)` and `remove_exhaust_vent_device(d)` |
| `ph_hvac.supportive_devices.add(d)` | `ph_hvac.add_supportive_device(d)` and `remove_supportive_device(d)` |
| `ph_hvac.renewable_devices.add(d)` | `ph_hvac.add_renewable_device(d)` and `remove_renewable_device(d)` |
| `ph_hvac.heating_systems.add(s)` | `ph_hvac.add_heating_system(s)` and `remove_heating_system(s)` |
| `ph_hvac.heat_pump_systems.add(s)` | `ph_hvac.add_heat_pump_system(s)` and `remove_heat_pump_system(s)` |

- Assigning or adding an object stores a read-only copy. Your own object stays editable, and later edits
  to it do not reach the HB Room.
- `duplicate()` keeps the identifier. For a second installation, create a new object.
- Adding a different object under an identifier the HB Room already holds raises an error. Remove the
  old one first.
- Applying an HB Room dictionary replaces the HB Room's devices. Version 1 added to them.
- `segment.thermal_bridges` and `segment.add_new_thermal_bridge` raise an error through 2.x and are
  removed in 3.0.
- **PHX:** adding the same HB Room to a PHX Variant twice no longer doubles its PV. `merge_all_devices` raises `ValueError` when two device types share an identifier, and a merge
  that fails leaves the collection as it was. Adding two sets of cooling parameters with `+` adds their
  capacity. PHX no longer writes ID numbers onto the Honeybee-PH mechanical systems it reads.

### Reading HBJSON directly

`properties.ph` and `properties.ph_hvac` of the HB Model hold `format_version: 2`. Version 1 files have no
such key.

| Data | Version 1 | Version 2 |
|---|---|---|
| Building Segments | Model `ph.bldg_segments` | Model `ph.building_segments` |
| Thermal Bridges | In each Building Segment | Model `ph.thermal_bridges` and `ph.thermal_bridge_collections`. HB Room: `thermal_bridge_collection_id` |
| Foundations | Copied on each HB Room | Model `ph.foundations`. HB Room: `ph_foundation_ids` |
| Ventilation, hot water | Copied on each HB Room | Model `ph_hvac.ventilation_systems`, `hot_water_systems`. HB Room: `ventilation_system_id`, `hot_water_system_id` |
| Exhaust, supportive, renewable, heating, heat pumps | Copied on each HB Room | Model `ph_hvac.exhaust_vent_devices`, `supportive_devices`, `renewable_devices`, `heating_systems`, `heat_pump_systems`. HB Room: a list for each, such as `heating_system_ids` |

[honeybee-ph-schema](https://github.com/PH-Tools/honeybee-ph-schema) describes the full format.

## Going back to version 1

Keep your version 1 files until you are happy with version 2. Version 1 cannot open a file that version 2
has saved.

- **Rhino and Grasshopper:** run
  [`hbph_installer_v1.ghx`](https://github.com/PH-Tools/honeybee_grasshopper_ph/releases/latest/download/hbph_installer_v1.ghx)
  and restart Rhino. It installs the last version 1 libraries and components.
- **Python**, in a new environment:

```bash
pip install -c https://raw.githubusercontent.com/PH-Tools/honeybee_ph/main/constraints-v1.txt honeybee-ph "PHX[all]"
```
