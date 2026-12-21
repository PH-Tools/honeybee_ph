# 07 · Supportive Devices

DATE: 2026-12-20
STATUS: In progress
AUTHOR: Codex with Ed May
ISSUE: [#217](https://github.com/PH-Tools/honeybee_ph/issues/217) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 07 GitHub issue, link the umbrella, phase 06 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 06.** Supportive Devices are the second many-per-HB-Room category. Reuse the phase 06 pattern: `_SharedSystemCategory(many=True, from_dict=...)` with a list link (`supportive_device_ids`, `[]` for none) through `_v2_room_keys`; a `{identifier: device}` store with a read-only set view like `renewable_devices.HeldRenewableDevices`, all-or-nothing replacement (`_set_renewable_devices`), re-keying after `copy.deepcopy`, strict links on direct Room loads, and `remove_*` accepting only a device or text. Ed keeps [PHX #267](https://github.com/PH-Tools/PHX/issues/267) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) for separate work (as #266 in phase 06): leave `merge_all_devices` and the grouping overwrite alone unless he says phase 07 owns them, and keep any baseline that depends on them a strict xfail naming the issue. Test helpers: `tests/test_honeybee_phhvac/test_properties/_v1_hbjson.as_v1` (extend it for each migrated category) and PHX tests that fake v1 must pop every migrated Model list.

**Why this phase matters.** [PHX #267](https://github.com/PH-Tools/PHX/issues/267) documents overwriting one type with another after grouping. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) shows that a failed reduction can erase the input. [PHX #258](https://github.com/PH-Tools/PHX/issues/258) records the separate issue of identity during mechanical device addition. Require preservation on both success and failure.

**Goal.** Separate duplicate references to a device from intentional aggregation of several devices. Preserve the load, operating hours and heat-gain profile of each physical unit.

## Follow the device

Create Supportive Device → Add Supportive Devices or Add Mech Systems → `ph_hvac.supportive_devices` → PHX original Room inputs → Supportive Device collection → optional grouping and gains.

- **Honeybee-PH.** Trace `honeybee_phhvac/supportive_device.py` and both HVAC properties. Protect subtype, quantity, power, hours, use and gains. Preserve explicit zero, defaults and nested profiles. Check conflicting definitions before set insertion. Keep distinct equipment with identical specifications and one device referenced on multiple branches.
- **Grasshopper.** Cover `hvac/create_supportive_device.py`, `add_supportive_devices.py` and `add_systems.py` under the same worker directory. Exercise both add paths with identical inputs, a subset, held upstream data, an empty branch and a bypass. Migrate direct mutation and list readers. Preserve any historical merge option and its default.
- **PHX.** Inspect `create_variant.add_supportive_devices_from_hb_room`, `create_hvac.py` and `PhxSupportiveDeviceCollection` in `model/hvac/collection.py`. First identify unique physical inputs. Define legal groupings by subtype, use and compatible gain profiles. Record parent IDs on composite outputs. Validate final dictionary keys even when categories differed upstream. Build and validate a temporary result before replacement.

## Prove it

1. Reproduce #267 with a pump and OTHER sharing a device ID under different collection keys. Reverse order. Reject the conflict before loss or preserve both through an explicit destination mapping. Prove two different IDs of one type survive unmerged. Never let a default grouping change hide an identity bug.
2. Reproduce #259 by forcing combination to fail after a valid first group. Assert original membership, field values and quantities remain unchanged. Re-run successfully, then import a second time. Carry the same failure test into renewable and exhaust reductions where applicable.
3. As a unit check, two 10 W units operating 1,000 h/yr contribute 20 kWh/yr with no other modifiers. Repeating their assignment across five HB Rooms leaves 20. Distinct annual schedules with equal energy may still have different monthly or internal gains. Inspect power, hours, quantity, use and profiles with default, explicit merge and unmerged conversion. Reject unsupported reductions.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Exhaust Ventilators](08-exhaust.md).
