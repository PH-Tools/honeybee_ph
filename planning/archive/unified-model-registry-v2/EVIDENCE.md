# Registry review evidence

DATE: 2026-12-20
STATUS: In review
AUTHOR: Codex
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related)

> Historical baseline. [Current architecture](ARCHITECTURE.md) and the [execution tracker](STATUS.md) supersede earlier ownership and rollout recommendations.

[Return to the design review](REVIEW.md)

These are baseline observations. For subsequent branch results see the [Thermal Bridge pilot](PROTOTYPE.md). References to the PRD below describe the original draft, before the review. The new-format compatibility probes replaced selected fields in a real v1 Model dictionary using the PRD's reference keys, then invoked the current reader. They test the behavior of a deployed reader, not a proposed reader.

## Scope

| Local source | Revision | Verification |
|---|---|---|
| honeybee_ph | `d950531` · 1.33.105 | 1,572 passed, 83% coverage with branch measurement enabled |
| PHX | `3d22a10` · 1.61.37 | 1,922 passed, 3 skipped, 1 deselected |
| honeybee_grasshopper_ph | `5d6282a` · 1.45.0 | 175 passed using the repository's Rhino and .NET boundary stubs |
| HBPH+, PH-Composer, PH-Navigator v2, honeybee-ph-schema | `ebe59e9`, `47079fe7`, `8fc4ce1f`, `f76028a` | Source inspection only. Composer and Navigator were on local feature branches. |

Ran repository Python 3.10 environments. Core used honeybee-core 1.64.68 and honeybee-energy 1.124.0. PHX and GH used 1.64.93 and 1.128.16. For downstream suites the local Honeybee-PH source was placed first on the dependency search path. GH also used local PHX. Test output and coverage were directed outside the checkouts. The results do not establish native Rhino, Grasshopper, SketchUp, PHPP or installer compatibility. A subsequent read-only inspection of a production Grasshopper definition is recorded separately in the private manifest. The [synthetic replay](GRASSHOPPER.md) specifies the future native tests. WUFI XML and METr JSON observations refer to generated files or in-memory writer output, with no target application run.

### Tracked HBJSON sample

Loaded all 6 tracked Honeybee-PH and 17 tracked PHX `*.hbjson` Models, comprising 70 HB Rooms. All 23 completed load → current write → JSON encode/decode → reload → write. The compared HB Room `ph` and `ph_hvac` fields matched between the two current writes. Copying changed each of the five inline Hot Water System payloads. Eight HB Rooms lacked `ph_hvac`. No differing raw definitions were found among 11 repeated groups inspected by category and identifier. The sample had no inline Heating Systems. This is a useful baseline, not proof of complete v1 coverage or comparison against every original file field.

## Focused experiments

Unless stated otherwise, the fixture used two separate 4 × 4 × 3 m HB Rooms at x = 0 and 6 m, one explicit shared Building Segment, and no PH Spaces. Each experiment started with fresh objects.

| Experiment | Observed result |
|---|---|
| GH Add Thermal Bridges → Bldg Segment | With a single 3 m run on the first input only, both output HB Rooms resolved one run. Keeping only the second still exported one run. |
| GH Bldg Segment → Add Thermal Bridges | Applying to the first HB Room and recombining with the unchanged second raised `Conflicting BldgSegment objects share identifier` on Model serialization. Applying to both wrote one run. |
| GH Thermal Bridge identity | Constructed with `uuid4()` as in `tb_create.py`. Raw identifier was a UUID, duplicated identifier a string. Direct JSON encoding of the raw ID list failed. |
| Shared Hot Water System | Four explicit tap points yielded 4 after direct HBJSON reload. Model duplication then reload yielded 8. The project-data worker reproduced 4 → 8 using the actual PHX conversion. A duplicated electric heater was the exact same Python object as its source. |
| GH Add Renewable | Each output HVAC property set had a host different from the output HB Room. A previously shared Hot Water System now had two IDs. |
| Three HB Rooms, shared 3 m Thermal Bridge, supply duct and recirculation pipe | A 10 m x translation put each endpoint at x = 13 m. Both 90° z rotations yielded (0, 3, 0), reflection at x = 0 yielded (−3, 0, 0) and scale ×2 yielded (6, 0, 0). One DHW ID, three resulting DHW instances. Whole-Model geometry transformed correctly in this probe. |
| Legacy mixed or contradictory input | Removing one HB Room's `ph_hvac` while retaining the Model extension caused a `NoneType.get` failure. Two inline same-ID PV definitions at 1,000 and 3,000 kWh/yr resolved to 3,000 on both HB Rooms. Reversing order produced 1,000 on both. A standalone v1 HB Room retained its embedded Thermal Bridge. |
| Proposed format → current reader | Moved all nine resource definitions to Model lists, replaced inline HB Room values with PRD reference keys and removed the legacy segment's run dictionary. Both HB Rooms loaded with zero runs, zero Foundations and all seven HVAC categories empty. Both PV writers returned zero arrays. The PV-only version also failed silently. |
| One 1,000 kWh/yr PV array | 1/2/10 HB Rooms in one segment, live and HBJSON, gave one PV record per target. Repeating the add function on the same Variant gave two records of 1,000 kWh each. A single shared array on two certified segments produced two records. Marking the second segment non-certified produced only one. |
| PHX collection collision | Inserted a heating pump and an OTHER Supportive Device under distinct keys, both with the same device ID. Also tested range hood and dryer. Each collection fell from 2 to 1 after `merge_all_devices()`. |
| PHX mechanical namespace | A Ventilation System on A and direct electric heat on B produced METr device types 2 and 1. Setting the heating identifier equal to the ventilation system identifier produced type 1 only. Both the live and HBJSON routes reproduced this. |
| PHX mutating a live Model | Two independent, equal copies of one Ventilation System had ID Numbers 0 and 0. The no-PH-Space recovery path updated just one to 1. A subsequent save and reload failed on conflicting ventilation definitions. |
| Thermal Bridge grouping | Two 3 m runs with quantities 1 and 3, same name, group and ψ of 0.10, and fRsi 0.75 and 0.56. Ungrouped preserved both. Grouped gave 12 m × 1 at ψ 0.10 and fRsi 0.75. Both yield 1.2 W/K. |
| MEL boundary | Used PHX's synthetic shared Process fixture with 12,000 kWh/yr divided by 1, 2 and 10 HB Rooms, through full `from_honeybee` live and after HBJSON. Unassigned v1 produced N Variants, an explicit common segment produced one. All cases totaled 12,000 kWh/yr in PHX. |

### One-to-one builder probes

| Source tested | PHX identifier matched input |
|---|---|
| Direct electric heat, annual Heat Pump System, Supportive Device, electric water heater, slab-on-grade Foundation | Yes |
| Dryer, PV, storage tank | No |
| Ventilation System | Matched its child Ventilator. Collection lookup used the system ID. |

### Payload sizing

Measured UTF-8 byte counts of compact, key-sorted JSON fragments, with UUID strings. The Thermal Bridge fixture used 1,000 independent 3 m line segments. The HVAC fixture reused one direct electric heater, annual Heat Pump System, balanced Ventilation System without exterior ducts, empty Hot Water System, dryer, Supportive Device and PV array. These fragments exclude geometry of the HB Rooms and unrelated Model properties.

| Fragment | v1 | PRD reference lists on 100 HB Rooms | One ID list on the segment |
|---|---:|---:|---:|
| Thermal Bridges | 345,911 B | 4,209,421 B | 345,946 B |
| HVAC | 316,411 B | 52,842 B | N/A |

The 100,000 run references alone cost roughly 3.9 MB. Larger DHW and ventilation definitions improve the case for sharing their definitions. The size comparison cannot predict Rhino solve time.

## Reproduction notes

The baseline commands used the project interpreters, without installing or updating packages. The following short probes can be run from the Honeybee-PH root with the sibling PHX interpreter and the current directory plus `../PHX` on `PYTHONPATH`. They use synthetic data in memory.

### Parent identity and tap count

```python
from honeybee.model import Model
from honeybee.room import Room
from honeybee_ph.bldg_segment import BldgSegment
from honeybee_phhvac.hot_water_system import PhHotWaterSystem
from ladybug_geometry.geometry3d import Point3D
from PHX.conversion import from_honeybee

a = Room.from_box("A", 4, 4, 3)
b = Room.from_box("B", 4, 4, 3, origin=Point3D(6, 0, 0))
a.properties.ph.ph_bldg_segment = b.properties.ph.ph_bldg_segment = BldgSegment()
hw = PhHotWaterSystem()
hw.number_tap_points = 4
for room in (a, b):
    room.properties.ph_hvac.set_hot_water_system(hw)
model = Model("test", [a, b])
for source in (model, model.duplicate()):
    loaded = Model.from_dict(source.to_dict())
    systems = {r.properties.ph_hvac.hot_water_system.identifier for r in loaded.rooms}
    variant = from_honeybee(loaded).variants[0]
    print(len(systems), variant.default_mech_collection._distribution_num_hw_tap_points)
# Current output (1, 4), then (2, 8)
```

### Version skew

This independent probe changes only the PV fields, leaving all other payloads intact.

```python
from honeybee.model import Model
from honeybee.room import Room
from honeybee_phhvac.renewable_devices import PhPhotovoltaicDevice
from PHX.conversion import from_honeybee

room = Room.from_box("A", 4, 4, 3)
array = PhPhotovoltaicDevice()
array.photovoltaic_renewable_energy = 1000
room.properties.ph_hvac.add_renewable_device(array)
data = Model("test", [room]).to_dict()
hvac = data["rooms"][0]["properties"]["ph_hvac"]
data["properties"]["ph_hvac"]["renewable_devices"] = hvac.pop("renewable_devices")
hvac["renewable_device_ids"] = [array.identifier]
loaded = Model.from_dict(data)
print(len(loaded.rooms[0].properties.ph_hvac.renewable_devices))
print(len(from_honeybee(loaded).variants[0].default_mech_collection.renewable_devices.devices))
# Current output 0, 0. A compatible reader must return 1, 1.
```
