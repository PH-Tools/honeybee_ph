# 08 · Exhaust Ventilators

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 08 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 08 GitHub issue, link the umbrella, phase 07 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 07.** Exhaust devices are the third many-per-HB-Room category; reuse `honeybee_phhvac/_shared_systems.py`. Make `_ExhaustVentilatorBase` a `SharedDevice` (`NOUN = "exhaust_vent_device"`, so the link is `exhaust_vent_device_ids`), add a `HeldDevices` subclass and `distinct_exhaust_vent_devices`, hold it in a `DeviceStore`, add it to the paired `holding(...)` calls in `RoomPhHvacProperties.add_prefix` and `apply_properties_from_dict`, and add a `_SharedSystemCategory(migrated_late=True, many=True, from_dict=PhExhaustDeviceBuilder.from_dict)`. The three subclasses' `duplicate()` must `deepcopy` `user_data`. Then: `check_links_have_their_model_extension`, `_v1_hbjson.as_v1`, the PHX v1 fake in `test_hot_water_sharing.py` and `test_hvac_identifier_order.py`. `add_exhaust_vent.py` calls `.exhaust_vent_devices.add(...)` and returns properties hosted by the upstream HB Room: the read-only set will refuse the first, so its Honeybee-PH and Grasshopper changes must land close together. PHX: `create_hvac._check_devices_serve_one_certified_segment` is ready for an exhaust check, but settle the rule first: exhaust flow is counted per Variant, so the PV and Supportive Device reasoning (refuse) applies unless a target takes it from a usage pattern (hood and dryer). Leave `merge_all_devices` alone (PHX #267, #259 are Ed's): its exhaust merge groups by type, not identifier, so add the matching strict xfails. PHX #224 (merged hood and dryer flow) is open: confirm scope before changing it.

**Why this phase matters.** [PHX #177](https://github.com/PH-Tools/PHX/issues/177) and [PHX #172](https://github.com/PH-Tools/PHX/issues/172) describe lost quantity and incorrect Zone assignment. [PHX #224](https://github.com/PH-Tools/PHX/issues/224) raises the per-unit flow issue for grouped hoods and dryers. [PHX #267](https://github.com/PH-Tools/PHX/issues/267) covers collisions after grouping. A correct record count alone would miss several of these failures.

**Goal.** Preserve local exhaust and its actual simulated Zone eligibility. A dryer or range hood remains distinct from a fresh-air Ventilation System and from a Supportive Device.

## Follow the exhaust path

Dryer, hood or user-defined input → Add Exhaust → `ph_hvac.exhaust_vent_devices` on selected Rooms → PHX per-scope selection → optional merge → applicable target flows.

- **Honeybee-PH.** Trace `PhExhaustDeviceBuilder` and the three concrete classes in `honeybee_phhvac/ventilation.py`. Protect quantity, use, runtime, flow conventions and device ID. Keep the original Room attachment or supported source links through load. Test repeated links across Zones before choosing how to apportion an installation.
- **Grasshopper.** Inspect `hvac/create_exhaust_vent.py` and `hvac/add_exhaust_vent.py`. The latter currently calls `.exhaust_vent_devices.add(...)` directly. A new setter alone leaves that path unchanged. Migrate the actual write, provide a warning and replacement for external direct mutations, and check subtype dispatch, nulls, zeros and the PH Space helper on bypassed Rooms.
- **PHX.** Inspect `create_variant.add_exhaust_vent_devices_from_hb_rooms`, `create_hvac.py` and `PhxExhaustVentilatorCollection`. Resolve source devices before group and merge. Record the identity of a mapped dryer. Preserve the current simulated-Zone restriction and skip zero quantity. Dryer and hood flow is per unit. User-defined exhaust carries quantity in total flow. Avoid applying it twice.

## Prove it

- Start from `tests/test_from_HBJSON/test_create_variant/test_exhaust_vent_quantity.py`. For each subtype compare quantity 0, 1 and 3 with expected flow and runtime in the actual target units. Check repeated assignment of the same device versus three separately identified installations.
- Place equipment in a simulated Zone and a non-simulated or excluded context. Compare actual links and totals. A shared physical exhaust cannot be duplicated across certified cases without a disposition. Verify ventilation service remains unchanged.
- Mix a hood and dryer with matching identifiers under different destination keys to reproduce #267. With merging off, preserve distinct valid IDs. With merging on, reject incompatible flows or key collisions before replacing anything. Force failure mid-reduction, inspect unchanged collection and repeat import.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Heating Systems](09-heating.md).
