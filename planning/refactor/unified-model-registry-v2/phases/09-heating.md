# 09 · Heating Systems

DATE: 2026-12-20
STATUS: In progress
AUTHOR: Codex with Ed May
ISSUE: [#221](https://github.com/PH-Tools/honeybee_ph/issues/221) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 09 GitHub issue, link the umbrella, phase 08 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 08.** Heating is the fourth many-per-HB-Room category; checked against the code at `0f19526` / `99769ea` / `5b16eee`.

- *Honeybee-PH.* Make `PhHeatingSystem` a `SharedDevice` (`KIND = "Heating System"`, `NOUN = "heating_system"`, so the link is `heating_system_ids`); add a `HeldDevices` subclass, `distinct_heating_systems` and a `DeviceStore` attribute named in `_DEVICE_STORES`. Remove the old heating lines in `clear_systems`, `to_dict`, `from_dict` (add the link to its refused list), `apply_properties_from_dict` and `duplicate`. Add a `_SharedSystemCategory(migrated_late=True, many=True, from_dict=PhHeatingSystemBuilder.from_dict)`, the Model getter, `to_dict` entry and loader call, and drop the heating loop in `_build_mechanical_devices_from_dict`. Add the link to `check_links_have_their_model_extension`. The concrete `duplicate()` methods copy `user_data` shallowly: use `deepcopy`. `PhHeatingWoodBoiler.from_dict` never reads `power_standard_run`, so a saved boiler loses it and a reloaded copy would conflict with its own recompute: fix it with a test.
- *PHX.* `create_variant.add_heating_systems_from_hb_rooms` writes `hbph_sys.id_num` on the source, which a read-only system refuses: remove the write (nothing should read it; check). `check_mechanical_device_keys` already refuses a heater that shares an identifier with a Ventilation, Heat Pump or Hot Water device, so prove-it item 2 is mostly a test. Decide the certified-segment rule: heating carries a coverage fraction, not an absolute load, so the closest precedent is hot water plant (tanks and heaters may serve both), not PV. Record it as pending Ed.
- *Grasshopper.* `create_space_conditioning_sys.py` builds heaters and heat pumps, so a solve-key identifier covers phase 10 too. It ignores typed zeros (`if user_input:`) and stores a null name as "None". `add_systems.py` must make each conditioning system read-only once; keep heat pumps on their present path until phase 10.
- *Tests to extend.* `_v1_hbjson.as_v1`; the key set in `test_ventilation_sharing.py`; the detached-link test in `test_renewable_sharing.py`; PHX `test_hot_water_sharing.py` (v1 fake) and `test_hvac_identifier_order.py` (getter patch).

**Why this phase matters.** [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) requires shared system references. [PHX #207](https://github.com/PH-Tools/PHX/issues/207) documents omitted heating when PH Spaces are absent. [PHX #258](https://github.com/PH-Tools/PHX/issues/258) gives a precedent for losing identity when devices combine. Also reproduce the [cross-category key collision](../EVIDENCE.md#focused-experiments) separately.

**Goal.** Represent each physical heater once in scope while retaining every served Room. Repeated assignment of a shared system must not multiply its coverage.

## Follow the heater

Space conditioning builder → conditioning list on Add Mech Systems → `ph_hvac.heating_systems` → unique heating definitions with service links → PHX mechanical collection and usage.

- **Honeybee-PH.** Inventory supported concrete builders in `honeybee_phhvac/heating.py` and fuel values in `fuels.py`. Capture serialized type, ID, energy carrier, efficiencies, coverage and nested settings. Preserve independent IDs for same-spec devices. Document system-owned versus shared plant children and how a copied service link differs from a second heater. Maintain ordinary duplicate identity and protect settings.
- **Grasshopper.** Exercise `hvac/create_space_conditioning_sys.py` and `hvac/add_systems.py` with more than one heater, a Heat Pump and a Supportive Device. Preserve type dispatch, original list access and path matching. With `None` ventilation the full conditioning list must still be applied. Verify helper reads through PH Spaces and old add calls after reload.
- **PHX.** Inspect `create_variant.add_heating_systems_from_hb_rooms`, `create_hvac.py`, `model/hvac/heating.py` and `collection.py`. Validate against the combined mechanical key space, including Ventilation and Heat Pumps. Retain the source ID for one-to-one translation. Where the destination cannot distinguish valid typed IDs, define a stable reversible mapping or report both sources before insertion.

## Prove it

1. One heater at 60% and a second at 40%, referenced across six Rooms, should yield two heating uses with their original coverage values. Reverse order, remove one link, reapply the same heater and run the file route. A true different ID stays distinct. Report unresolved scope or invalid coverage instead of dividing by Room count.
2. Reproduce a direct electric heater sharing an identifier with a Ventilation System. The v1 case lost the ventilation record. Check that the v2 file has both records with correct references or fails explicitly with the two keys. Repeat live, from file and after the second import.
3. Check a central heater serving multiple certified groups. Preserve authorized allocation or reject unresolved full credit. Compare fuel, efficiency and usage at the target. Confirm a heater that is also referenced in DHW does not acquire a second installation solely because it serves another use.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Heat Pump Systems and cooling](10-heat-pumps.md).
