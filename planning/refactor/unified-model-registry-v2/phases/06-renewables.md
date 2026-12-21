# 06 · PV and renewables

DATE: 2026-12-20
STATUS: In progress
AUTHOR: Codex with Ed May
ISSUE: [#215](https://github.com/PH-Tools/honeybee_ph/issues/215) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 06 GitHub issue, link the umbrella, phase 05 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 05.** Renewable devices are the first set-valued HVAC category (`RoomPhHvacProperties._renewable_devices`, many per HB Room), unlike the one-per-HB-Room Ventilation and Hot Water Systems. The shared reader in `honeybee_phhvac/properties/model.py` (`_SharedSystemCategory`, `load_room_systems_from_dict`, `_v1_systems` / `_v2_systems`) assumes one link per HB Room; a device list needs a list link (`renewable_device_ids`) and its own v1/v2 path, reusing the same strictness (missing, non-text, dangling, repeated, unused). `_shared_systems.distinct_systems` (identity check plus a per-object child check) and `durable_dict` excluding exporter `id_num` are reusable as is. A category migrated after registry 2 was first written sets `migrated_late=True` so integration-branch registry-2 files that still embed it read. Hot water rules worth reusing: `hot_water_piping.insert_keyed` (another object under a stored key is refused at once, so nothing is silently replaced), copies own their children, GH creators derive identifiers from `IGH.component_solve_key()` (plus place in the solve) and give a defaulted display name a stable value (the `ghio_validators.HBName` default is random). The phase 06 v1 baseline (`test_shared_pv_array_keeps_source_identity_and_repeated_import_is_idempotent`) cites PHX #266, which Ed has kept for a separate session: confirm with him whether phase 06 owns it before changing that path. Review found that Add Renewable keeps the upstream HB Room as its copy's HVAC host (`hvac` properties attached with the old host, fixed for Add Mech Systems and Apply SHW in phases 04 and 05). Pending Ed's rulings (central plant across certified segments, prefix makes a new installation, v1 copy merge by shared pipes) may have PV analogues.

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
