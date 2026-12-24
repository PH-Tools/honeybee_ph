# 10 · Heat Pump Systems and cooling

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#223](https://github.com/PH-Tools/honeybee_ph/issues/223) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 10 GitHub issue, link the umbrella, phase 09 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 09.** Heat pumps are the last category still embedded on each HB Room; checked against the code at `6d5d07e` / `611157a` / `dd97871`.

- *Honeybee-PH.* Follow phase 09 (`SharedDevice`, `HeldDevices` subclass, `distinct_heat_pump_systems`, a `DeviceStore` named in `_DEVICE_STORES`, a `_SharedSystemCategory` with `migrated_late` and `many`, the Model getter, `to_dict` entry and loader call, the two link lists). With it the last loop in `_build_mechanical_devices_from_dict` goes. What differs: `SharedDevice` assumes no child objects, and a heat pump holds `PhHeatPumpCoolingParams`. That class is not `Freezable` (and is an old-style class in Python 2), so `make_read_only` refuses it today. Its four parameter sets are `_PhHVACBase` objects with a random identifier and a display name defaulting to it, so an unchanged recompute would conflict: leave those out of `durable_dict` (Building Segments do this for nested objects). Both `duplicate()` methods share `user_data` by reference.
- *PHX.* `add_heat_pump_systems_from_hb_rooms` still writes `hbph_sys.id_num` on the source: remove it. `_transfer_cooling_attributes` copies every shared public attribute, so check what a read-only source passes on (`user_data`, `identifier`). `check_mechanical_device_keys` already covers heat pumps. Extend `check_heating_coverage` to heating and cooling coverage, and decide whether a total over 100% across heaters and heat pumps is reported: every system defaults to 1.0, so a refusal would stop many existing models. Certified-segment rule: a fraction, like heaters.
- *Grasshopper.* Identifiers are already stable. `_percent_bldg_cooling_covered` is shown and never read, so cooling coverage is always 1.0. `set_cooling_params` copies `vars()` of the input object, so two heat pumps from one Cooling Params component share its `user_data` and identifiers. A typed COP of 0 is now stored (v1 ignored it): decide whether to refuse it. `add_systems.py` needs `as_read_only()` for heat pumps.
- *Tests to extend.* `_v1_hbjson.as_v1`; the key set in `test_ventilation_sharing.py`; `test_heat_pumps_stay_embedded_beside_a_shared_heater_until_their_own_phase` in `test_heating_sharing.py` (replace); PHX `test_hot_water_sharing.py` (v1 fake) and `test_hvac_identifier_order.py` (the last `setattr` case). `scripts/replay_heating_systems.py` already places a heat pump.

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

## Phase 10 record

Date 2026-12-21 · Implemented on branch · [#223](https://github.com/PH-Tools/honeybee_ph/issues/223) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#221](https://github.com/PH-Tools/honeybee_ph/issues/221).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `6d5d07e` | `388c5c0` | [#224](https://github.com/PH-Tools/honeybee_ph/pull/224) | 2148 passed |
| PHX | `611157a` | `68177f7` | [PHX #300](https://github.com/PH-Tools/PHX/pull/300) | 2180 passed, 11 skipped, 8 xfailed |
| Grasshopper | `dd97871` | `445e098` | [GH #136](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/136) | 372 passed |

**Design (as shipped)**

- **Honeybee-PH.** `PhHeatPumpSystem` is a `SharedDevice`, held in the fifth `_DEVICE_STORES` entry; new `remove_heat_pump_system`. `PhHeatPumpCoolingParams` is `Freezable`, so a held heat pump refuses edits down to one cooling mode. Identity leaves out the modes' random identifiers through `honeybee_ph_utils.identifiers.without_nested_identifiers`, moved there from Building Segments, which use it too. One deep `duplicate()` per base class; the old copies shared `user_data`. Combined heat pumps still raise `NotImplementedError`, now also saying so when read from a file.
- **HBJSON.** Model `ph_hvac.heat_pump_systems`; each abridged HB Room `heat_pump_system_ids` (`[]` for none). All seven categories have moved, so the Model loader is one loop over `SHARED_SYSTEM_CATEGORIES`. `_build_mechanical_devices_from_dict` and the per-category `load_room_*` wrappers are gone (nothing else called them).
- **PHX.** No ID number is written to the source. `check_heating_coverage` became `check_conditioning_coverage`: heat pump heating coverage, and cooling coverage when a mode is used, must also be from 0 to 1. A total over 100% across heaters and heat pumps is a warning, not a refusal, since every system defaults to 100%.
- **200 kW cooling split ([PHX #235](https://github.com/PH-Tools/PHX/issues/235)).** New systems dehumidify only if the originals do, with their COP and heat-loss setting. The split keeps a cooling coverage under 100% and the single-speed and variable-airflow settings, and leaves alone a heat pump with no recirculation cooling.
- **METr.** A 0 °C rating temperature was written as `NaN`.
- **Certified segments.** A central heat pump may serve two, as a heater may.
- **Grasshopper.** `_percent_bldg_cooling_covered` is applied when a cooling mode is connected (it was shown and never read). Each heat pump copies its Cooling Params; params of another mode in an input are refused. A COP of 0 or less is refused. Create Cooling Params keeps a typed False for variable airflow, and an unnamed one gets a stable name. Its own `percent_coverage` input was never used and now says so. A coverage of 100 means 100%. No `.ghuser` change.

**Evidence**

- A heater, an annual and a monthly heat pump on six HB Rooms, either order, live and from file: three devices with their own heating and cooling coverage in WUFI XML and METr JSON; a second import adds nothing. Every cooling mode's values, all four together included. The split at the WUFI XML.
- #75 acceptance across the seven categories in one Model (`test_every_hvac_category.py`): one definition each, one shared object after a v2 and a v1 reload, complete standalone HB Rooms, an HB Room without the extension, one prefix.
- IronPython 2.7.12 (.NET host): phases 03 to 10; derived identifiers equal CPython.
- Native Rhino 8: `scripts/replay_heat_pumps.py`, one Cooling Params component feeding two heat pumps on 4 HB Rooms through HB Model, HB Move and HBJSON; a held copy equals its unchanged recompute and conflicts with an edited one. Phases 01 to 09 replays still pass.
- Review: Codex `gpt-6.3-astra` with a Claude verifier. No P0 or P1. Two P2 fixed (the split averaged dehumidification COPs over values it had already changed; a test that relied on float rounding), P3s fixed or answered.

**Migration (D5).** `ph_hvac.heat_pump_systems.add()` raises naming `add_heat_pump_system`; held heat pumps and their Cooling Params refuse in-place edits naming `duplicate()`. A saved canvas with a value typed in `_percent_bldg_cooling_covered` now exports it. WUFI files of models with 200 kW or more of cooling lose a dehumidification setting nobody entered.

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule)) one heat pump may serve two certified segments; a prefix makes a new installation.
- Filed, all older than this refactor: PHX [#299](https://github.com/PH-Tools/PHX/issues/299) (several heat pumps that cool: WUFI averages their capacities, METr keeps the last), [#301](https://github.com/PH-Tools/PHX/issues/301) (WUFI import mixes up two COPs); GH [#137](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/137) (COP and its inverse can disagree; a third monthly point is dropped).
- An unchanged recompute rewrites the file with new Cooling Params identifiers. The heat pump itself is the same.
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.heat_pump_systems` / `heat_pump_system_ids`) are release conditions.
