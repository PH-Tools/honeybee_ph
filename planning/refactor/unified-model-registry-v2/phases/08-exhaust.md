# 08 · Exhaust Ventilators

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [PHX #267](https://github.com/PH-Tools/PHX/issues/267)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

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
