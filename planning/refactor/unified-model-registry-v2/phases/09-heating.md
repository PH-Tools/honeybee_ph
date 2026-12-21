# 09 · Heating Systems

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 09 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 09 GitHub issue, link the umbrella, phase 08 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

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
