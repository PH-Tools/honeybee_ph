# 10 · Heat Pump Systems and cooling

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 10 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 10 GitHub issue, link the umbrella, phase 09 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [PHX #207](https://github.com/PH-Tools/PHX/issues/207) covers missing Heat Pump assignments. [PHX #106](https://github.com/PH-Tools/PHX/issues/106) and [PHX #235](https://github.com/PH-Tools/PHX/issues/235) illustrate how splitting a large cooling system can break identity or change dehumidification. Check a supported split at the actual WUFI boundary alongside the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) serialization tests.

**Goal.** One Heat Pump System may supply heating and cooling. The system, its performance data, enabled Cooling Params and uses must survive as a coherent graph. Complete the seven-category HVAC read and write path here.

## Follow heating and cooling separately

Cooling Params and system inputs → conditioning builder → Add Mech Systems → `ph_hvac.heat_pump_systems` → PHX Heat Pump collection, performance and usage → target heating and cooling records.

- **Honeybee-PH.** Inspect `honeybee_phhvac/heat_pumps.py`, builder dispatch, annual and rated monthly forms. Protect performance points, reference temperatures, COP, ordered data, separate coverage fields and Ventilation, Recirculation, Dehumidification and Panel cooling parameters. Preserve missing, disabled and explicit zero where meaningful. Verify every supported mode with two parent systems sharing an input builder. Inventory unsupported combined construction and keep an explicit failure until separately supported.
- **Grasshopper.** Replay `hvac/create_cooling_params.py`, `create_space_conditioning_sys.py` and `add_systems.py`. Preserve subtype options, optional inputs, branch matching and nested parameters. Test a heating-only path, each available cooling mode, combined supported modes, disabled cooling and a branch editing one performance point. Keep other HVAC assignments and original inputs unchanged. Include old property readers and constructor calls.
- **PHX.** Inspect `create_variant.add_heat_pump_systems_from_hb_rooms`, `create_hvac.py` and `model/hvac/{heat_pumps,cooling_params,collection}.py`. Resolve the parent once. Bind each applicable usage without creating another installation. Check destination key collisions with earlier equipment and ensure unsupported data cannot masquerade as a supported subtype.

## Prove it

- Run the six-Room mixed list with one heater, annual HP1 and rated monthly HP2. Expect six links per system, three physical systems, distinct usage per supported service and retained numeric references. Verify output parameters, performance order and heating and cooling coverage independently, including explicit zero.
- Repeat a name with different system IDs. Change one cooling parameter under the same ID and rejoin. Detect the conflict before set insertion. Exercise a scenario edit, a physical copy and multi-case plant rules.
- Satisfy #75 across all seven HVAC categories together. Each shared parent is serialized once in compact Model output. Standalone Rooms remain complete. Repeated IDs restore canonical protected values, absent extension records retain their positions, and a three-Room ventilation and DHW test preserves shared instances. Check full service and quantity parity on both PHX routes before advancing.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [combined acceptance](../PLAN.md#11-complete-model-acceptance).
