# 06 · PV and renewables

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 06 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 06 GitHub issue, link the umbrella, phase 05 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [PHX #266](https://github.com/PH-Tools/PHX/issues/266) identifies the source ID lost when building a PV device. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) covers destructive collection merging. In addition to the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) wire change, assert repeat ingestion and failure recovery directly in PHX.

**Goal.** One array assigned repeatedly stays one physical array. Equal-spec arrays with separate IDs remain independently reportable. A carrier identifies where a definition enters the graph. It does not determine generation credit.

## Follow the array

PV inputs and methods → Create PV → Add Renewable to a subset or all Rooms → `ph_hvac.renewable_devices` → Model registry → PHX renewable collection → WUFI and METr records.

- **Honeybee-PH.** Trace `honeybee_phhvac/renewable_devices.py` and the HVAC property loaders. Preserve `PhPhotovoltaicDevice` subtype, durable ID, size, annual generation, utilization, method selections and absent options. Detect conflicting 1,000 and 3,000 kWh/yr definitions under one ID before last-write-wins can hide a branch. Protect other devices and DHW on copy.
- **Grasshopper.** Check `hvac/create_pv_system.py` and `add_renewable_system.py`. Assert the returned properties point at the returned Room. Keep newly assigned and bypassed Rooms separate. Preserve old positional inputs and sparse producers. The old `array_size` validation uses `UnitM2`. Retain the legacy numeric path, flag the ambiguity and never silently infer kW from area. A new explicit capacity input is separate work.
- **PHX.** Inspect `create_hvac.build_phx_photovoltaic_device`, `create_variant.add_renewable_devices_from_hb_room` and `model/hvac/collection.py`. Preserve source ID before insertion. Remove accidental re-creation on a second import. Keep arrays separate on normal import. Verify any explicit merge computes a complete replacement before changing state. Preserve per-array method, source and reporting detail. Test the supported external producer and its single-carrier adapter.

## Prove it

- One 1,000 kWh/yr array on 1, 2 or 10 HB Rooms gives one target record each time. Ingest twice into the same Variant. Add a second 600 kWh/yr array on B alone and expect two records and 1,600 kWh/yr. Remove its last carrier and expect 1,000. Test equal names with distinct IDs and repeat with opposite input order.
- Confirm PV applied before and after Bldg Segment leaves sparse links intact. Copy a branch with DHW and verify four taps stay four. Duplicate a building with a shared rooftop array and explicitly distinguish retained credit from a second installed array.
- One array in two certified assessments cannot receive two full credits. Include a non-certified neighbor. Check actual WUFI and METr outputs per array, including method choices, before checking totals. Compare a known typed kW fixture independently of legacy area-labelled GH input.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Supportive Devices](07-supportive-devices.md).
