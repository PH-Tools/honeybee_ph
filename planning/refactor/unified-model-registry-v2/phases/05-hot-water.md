# 05 · Hot Water Systems

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 05 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 05 GitHub issue, link the umbrella, phase 04 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [PHX #208](https://github.com/PH-Tools/PHX/issues/208) describes last-system-wins tap counting. [PHX #203](https://github.com/PH-Tools/PHX/issues/203) and [GH #53](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/53) concern missing systems or tanks on Rooms without PH Spaces. [HB #135](https://github.com/PH-Tools/honeybee_ph/issues/135), [GH #106](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/106) and [PHX #188](https://github.com/PH-Tools/PHX/issues/188) trace the piping method through all three layers. Verify the currently supported method and separate any requested component expansion.

**Goal.** Keep four taps on one shared Hot Water System through all copy paths. Distinct physical systems with equal settings can each contribute four. Preserve separate assignments to the Honeybee-Energy service hot water model.

## Follow the topology

Fixtures → Branches and Trunks, optional recirculation, heaters and tanks → Create SHW System → Apply SHW → one optional `ph_hvac.hot_water_system` per HB Room → PHX storage, heaters, distribution and taps.

- **Honeybee-PH.** Inspect `hot_water_system.py`, `hot_water_devices.py`, `hot_water_piping.py`, `hot_water_piping_method.py` and both HVAC property modules. Diagram parent/child IDs, explicit shared equipment, optional branches, tap counts, multipliers and method values before editing. Preserve IDs on ordinary copies. Eliminate mutable heater aliasing. Compare shared children independently of their containing parent. Keep `PhHvacHotWaterSystemAbridged` and `PhHvacHotWaterSystemPh` readable. A parent's own abridged flag must never truncate the Model definition.
- **Grasshopper.** Follow `shw/create_pipe_fixtures.py`, `create_pipe_branches.py`, `create_pipe_trunks.py`, `create_recirc_pipes.py`, `create_heater.py`, `create_tank.py`, `create_system.py` and `apply_shw.py`. Keep older constructor positions. Preserve pre-existing Energy SHW and its historical initialization when absent. Repeat after project data and Add Renewable, both known copy paths. Test scripts that enumerate assigned Rooms and deprecated mutating setters.
- **PHX.** Inspect `create_variant._hot_water_systems` and the storage, heater and piping builders. Preserve source IDs through tanks and heaters, link all distribution children to the correct system and deduplicate parents before summing taps. Compare explicit piping methods, units/floors, temperatures, hours, flows and recirculation controls. Diagnose incompatible per-system settings when a target offers only one setting.

## Prove it

1. Supply a single four-tap system to A, then A+B, then three Rooms. Direct read, ordinary duplicate, project-data worker, PV application, move, live import and HBJSON import all yield four. After reload the three references must be the same protected object. A distinct four-tap installation yields eight. Remove just one link and keep service on the other.
2. Test an electric heater and storage tank independently. Revise one branch's child and user metadata. Upstream objects remain unchanged. Distinguish a shared plant link from a physical copy of the entire distribution system. Compare each 3 m pipe and recirculation geometry through transforms and units.
3. Cover absent method, individual pipes, simplified and calculator modes, legacy payloads, empty Branch lists and demand recirculation. Preserve zero, missing and explicit quantities. Compare taps, lengths, heaters, tank totals, topology and target settings after repeated ingestion.
4. Re-run the exact three-Room combined ventilation and DHW regression from #75. One definition per parent and category, identical resolved references, complete standalone data. Record any gap against issue-specific coverage requirements.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [PV and renewables](06-renewables.md).
