# 08 · Exhaust Ventilators

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#219](https://github.com/PH-Tools/honeybee_ph/issues/219) · [required procedure](../ISSUES.md)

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

## Phase 08 record

Date 2026-12-21 · Implemented on branch · [#219](https://github.com/PH-Tools/honeybee_ph/issues/219) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#217](https://github.com/PH-Tools/honeybee_ph/issues/217).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `3242954` | `0f19526` | [#220](https://github.com/PH-Tools/honeybee_ph/pull/220) | 2033 passed |
| PHX | `3ab1027` | `99769ea` | [PHX #292](https://github.com/PH-Tools/PHX/pull/292) | 2083 passed, 11 skipped, 8 xfailed |
| Grasshopper | `256eb7f` | `5b16eee` | [GH #132](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/132) | 300 passed |

**Design (as shipped)**

- **Honeybee-PH.** Each dryer, kitchen hood or user-defined fan is one installation of `quantity` units, shared read-only, by the phase 07 rules (`SharedDevice`, `HeldDevices`, `DeviceStore`). `exhaust_vent_devices` is a read-only set; new `remove_exhaust_vent_device`. `RoomPhHvacProperties` now drives every device store from one tuple, `_DEVICE_STORES`: a prefix, HB Room load, clear or duplicate loops over it, and `_new_device_stores` checks every kind before `_set_device_stores` replaces any. A further category adds its attribute name there. The three identical `duplicate()` methods became one on the base class. A concrete type's `from_dict` refuses the dict of another type.
- **HBJSON.** Model `ph_hvac.exhaust_vent_devices`; each abridged HB Room `exhaust_vent_device_ids` (`[]` for none). v1 and earlier registry 2 files read embedded devices.
- **PHX.** `create_hvac.check_exhaust_vent_accounting` refuses one device on two certified Building Segments before anything is built. The rule is the same for all three types: user-defined flow would be exhausted twice, and a hood or dryer, whose exhaust comes from the target's usage pattern, is still equipment in one building. `installed_exhaust_vent_devices` leaves out quantity 0 for both this check and the export. The PHX device keeps its Honeybee-PH identifier (it had a random one).
- **Grasshopper.** Create Exhaust Ventilator derives its identifier from the solve key; a blank name takes the type's default (it stored the text "None"). Add Exhaust Ventilator uses `add_exhaust_vent_device`, shares one read-only device and returns properties hosted by the returned HB Room. No `.ghuser` change.

**Evidence**

- Each type at quantity 0, 1 and 3, on 1 and 5 HB Rooms, live and from file: flow and runtime checked in WUFI XML and METr JSON (user-defined writes total flow, hood and dryer the flow of one unit). Three devices with their own identifiers stay three. A second unmerged import adds nothing. Each PH Space keeps its ventilator.
- #267 (hood and dryer, both orders) and #259 recorded for exhaust as `xfail(strict=True)`. An HB Model cannot reach #267: the conflict is refused first.
- IronPython 2.7.12 (.NET host): every HB path and both workers, plus phases 04 to 07 again; derived identifiers equal CPython.
- Native Rhino 8: `scripts/replay_exhaust_vents.py`: every type on 4 HB Rooms through HB Model, HB Move and HBJSON; identifier stable across 4 recomputes; a stale Data Dam copy conflicts and the prior file is untouched. Phases 01 to 07 replays still pass.
- Review: Codex `gpt-6.3-astra` with a Claude verifier. No P0 or P1. One P2 (quantity 0 on two certified segments was refused) and four smaller findings, all fixed.

**Migration (D5).** `ph_hvac.exhaust_vent_devices.add()` raises naming `add_exhaust_vent_device`; held devices refuse in-place edits naming `duplicate()`. Applying a Room dict replaces its devices (it used to add).

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule): allowed, with a warning) one device of any type serving two certified segments is refused; a prefix makes a new installation.
- [PHX #224](https://github.com/PH-Tools/PHX/issues/224), #267 and #259 stay open (Ed's separate work). With merging on, importing the same HB Rooms into a Variant a second time can count merged devices again, because the merge stores one record under the first device's identifier. Conversion imports once.
- New [PHX #293](https://github.com/PH-Tools/PHX/issues/293) (older than this refactor): merging devices that have a runtime but no flow stops conversion with `ZeroDivisionError`. The exhaust baseline for #259 uses it as its failing merge.
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.exhaust_vent_devices` / `exhaust_vent_device_ids`; PH-Composer handles exhaust devices) are release conditions.
