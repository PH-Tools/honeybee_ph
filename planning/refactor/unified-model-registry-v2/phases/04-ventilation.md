# 04 · Ventilation Systems

DATE: 2026-12-20
STATUS: In progress
AUTHOR: Codex with Ed May
ISSUE: [#211](https://github.com/PH-Tools/honeybee_ph/issues/211) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#208](https://github.com/PH-Tools/honeybee_ph/issues/208)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 04 GitHub issue, link the umbrella, phase 03 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #113](https://github.com/PH-Tools/honeybee_ph/issues/113) records the decision to retain one system per HB Room. [GH #43](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/43) shows the risk of losing a ventilation assignment during a Room merge. [PHX #207](https://github.com/PH-Tools/PHX/issues/207) covers systems on Rooms with no PH Spaces. Preserve all three constraints in the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) collector.

**Carried from phase 03.** Reuse the shared-value pattern as shipped for Building Segments and Foundations: a read-only value (`honeybee_ph_utils/read_only.py`) held by every HB Room it serves, `as_read_only()` on assignment so the caller's object is never frozen, `duplicate()` for an editable copy with the same identifier, a distinct-by-identifier view on the Model that refuses a conflict before choosing (naming both HB Rooms and the differing fields), v2 HBJSON with each definition once at the Model and typed, strictly validated links on abridged HB Rooms, and v1 copies compared after loading. After `copy.deepcopy` restore protection in place, so HB Rooms copied together keep one object. Grasshopper creators derive identifiers from `IGH.component_solve_key()`. [GH #124](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/124): dynamic-input components (`gh_io.get_component_input_values`) see only the first item of the first branch; check whether the ventilation creators use it before relying on per-iteration values. Native replay: `scripts/replay_foundations.py` shows how to place a worktree user object into the fixture; pass IronPython values back into the private engine as a .NET `List[Object]`, never a Python list (that crashed Rhino). PHX gained `check_foundation_accounting` next to `check_thermal_bridge_accounting`; a system serving HB Rooms in two certified segments is the same question here (a central plant can serve both, so it needs a defined allocation or a refusal, not the Foundation rule).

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
