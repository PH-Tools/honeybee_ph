# 04 · Ventilation Systems

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 04 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 04 GitHub issue, link the umbrella, phase 03 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #113](https://github.com/PH-Tools/honeybee_ph/issues/113) records the decision to retain one system per HB Room. [GH #43](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/43) shows the risk of losing a ventilation assignment during a Room merge. [PHX #207](https://github.com/PH-Tools/PHX/issues/207) covers systems on Rooms with no PH Spaces. Preserve all three constraints in the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) collector.

**Goal.** Preserve the service graph. An HB Room may have zero or one Ventilation System. Its PH Spaces resolve that service through their host. The system, selected Ventilator, ducts and target numeric device reference have different meanings.

## Follow the service

Ventilator selection and exterior ducts → Create Ventilation System → Add Mech Systems on matched branches → `ph_hvac.ventilation_system` → per-Variant mechanical collection → served PH Spaces and target numeric IDs.

- **Honeybee-PH.** Start with `honeybee_phhvac/ventilation.py`, `ducting.py`, `properties/room.py` and `properties/model.py`. This phase establishes the dual HVAC reader alongside `_build_mechanical_devices_from_dict`. Only migrate this category. Keep the other six readable in their current forms until their phases. Restore one protected system for repeated IDs, preserving separate Ventilator selection and Duct Elements. Define owned geometry versus reusable catalog data, airflow and interpolation fields. Do not mutate the source when assigning numeric IDs.
- **Grasshopper.** Check `hvac/create_ventilator.py`, `create_vent_duct.py`, `create_vent_sys.py` and `add_systems.py`. Preserve tree matching and the conditioning list on a `None` ventilation branch. Omitted selection and explicit clearing require distinct tests. A supplied invalid system missing its Ventilator currently risks dropping the HB Room through `continue`. Diagnose the bad input with the branch and preserve the input. Verify older setter and PH Space helper paths.
- **PHX.** Follow `create_variant.add_ventilation_systems_from_hb_rooms`, `create_hvac.py`, `create_rooms.py` and `model/hvac/collection.py`. Use the system ID for service lookup, retain the child identity separately and generate numeric references within each Variant. Handle zero PH Spaces without mutating source ID Numbers. Preflight the shared mechanical destination namespace now, then repeat against phases 09 and 10.

## Prove it

- Run the six-Room fixture. V1 and V2 select the same Ventilator with independent exterior ducts. Expect three PH Spaces served by each and one unassigned. Test valid zero ducts, multiple ducts, one system on three Rooms including one with no PH Spaces, explicit removal, branch reversal and incompatible same-ID definitions.
- Reproduce the live conversion changing only one source ID Number from 0 to 1. After the fix, convert twice and save and reload the original. Compare all original IDs and geometry, and each target service reference.
- Reopen the full mixed legacy fixture from the copy experiment. Prefix a working copy, transform, recombine and reload in both modes. Resolve conflicting Ventilation System IDs by the documented copy rule. A second physical installation needs new owned instances. A split Room still served by central plant needs an explicit preserved link. Block ambiguous combinations rather than duplicating plant.
- Verify a 3 m duct transforms once under the same sequence as a TB. Confirm both zero and positive flows remain meaningful. Test stale legacy access warnings and exact mappings after HBJSON conversion and in target files.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Hot Water Systems](05-hot-water.md).
