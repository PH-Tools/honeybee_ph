# 05 · Hot Water Systems

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#213](https://github.com/PH-Tools/honeybee_ph/issues/213) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#211](https://github.com/PH-Tools/honeybee_ph/issues/211)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 05 GitHub issue, link the umbrella, phase 04 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 04.** Phase 04 started the dual `ph_hvac` reader: the Model `ph_hvac` dict has `registry_version: 2` and `ventilation_systems`, and `ModelPhHvacProperties.load_room_ventilation_systems_from_dict` / `_v2_ventilation_systems` show the strict link reader to copy for `hot_water_systems` / `hot_water_system_id` (registry is per extension; v1 files have no key). HVAC objects are already `Freezable` (`_PhHVACBase`), and `read_only.py` holds ladybug geometry as an immutable value, so piping geometry can be frozen as is. Reuse `PhVentilationSystem`'s `as_read_only` / `durable_dict` (exclude exporter-assigned `id_num`) / `has_same_configuration` / `prefixed` and `distinct_ventilation_systems` shapes; derived prefix IDs use `honeybee_ph_utils.identifiers.derived_id`. Children are owned by their system (phase 04 ruling for ducts): two systems may each hold a copy of one source child; within one system, different children under one identifier are refused and equal repeats load. In PHX, DHW tanks and heaters share the mechanical device namespace that `create_hvac.check_mechanical_device_keys` checks per certified Variant, and `add_new_mech_device` now refuses a second device under a key; check `add_shw_storage_from_hb_rooms` / `add_shw_heaters_from_hb_rooms` against that guard. Run definition and accounting checks before anything is built in `create_project` (they sit at the top now), and never write `id_num` back to the source (phase 04 replaced the ventilation write-back with `ventilator_id_nums`). `cleanup.merge_rooms` now merges copies of the source Spaces. The phase 05 frozen failures assume the Model `ph_hvac` dict lacks `hot_water_systems` until this phase writes it. Native replay: `scripts/replay_ventilation.py` shows how to place a regenerated `.ghuser` and run a check with an IronPython traceback (`run_check`); a src change to a component needs its `.ghuser` regenerated (GH_UserObject load, set `Code`, `SetDataFromObject`, `SaveToFile`) in the disposable Rhino. Open rulings from phase 04 (central plant, prefix) may apply to a shared DHW plant too.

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


## Phase 05 record

Date 2026-12-21 · Implemented on branch · [#213](https://github.com/PH-Tools/honeybee_ph/issues/213) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#211](https://github.com/PH-Tools/honeybee_ph/issues/211).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `5f0de2f` | `2e24a61` | [#214](https://github.com/PH-Tools/honeybee_ph/pull/214) | 1879 passed, 85% |
| PHX | `81bf278` | `fd95933` | [PHX #287](https://github.com/PH-Tools/PHX/pull/287) | 2004 passed, 11 skipped, 1 xfailed |
| Grasshopper | `9e18bc5` | `9fd6419` | [GH #129](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/129) | 266 passed |

**Design (as shipped)**

- **One read-only system shared by the HB Rooms it serves.** `PhHotWaterSystem` and the piping method are `Freezable`. `set_hot_water_system` checks the system (identifier and children) and stores `as_read_only()`; `None` clears. `duplicate()` keeps every identifier and shares no child (heater `duplicate()` returned itself; pipe `user_data` was shared). Room/Model duplicates share; `copy.deepcopy` re-protects in place.
- **Identity.** Ventilation and Hot Water share one identity helper (`honeybee_phhvac/_shared_systems.py`). `distinct_hot_water_systems` backs `model.properties.ph_hvac.hot_water_systems`; conflicts name both HB Rooms and fields. `durable_dict` drops `id_num` and the derived recirculation averages. Every system object's children are checked, not only the first of an identifier.
- **Children are owned by their system.** Within one system two different tanks, heaters, pipes or segments under one identifier are refused, and so is a Trunk, Branch, recirculation pipe or segment listed twice (the file keys those lists by identifier and would keep one). Adding another object under a stored pipe or segment key is refused at once (`hot_water_piping.insert_keyed`); an equal heater copy is accepted. One fixture pipe given to two Branches is that pipe in each. A Branch or fixture added bare gets a Trunk (and Branch) with identifiers derived from its own.
- **Tap points.** `number_tap_points`: `None` counts fixture pipes; 0 and other whole numbers are explicit; anything else is refused.
- **Recirculation averages** are exact (`fsum` over every segment, so pipe order never matters); hours round half up, the same in IronPython and CPython (they truncated).
- **Transforms and prefix** as for Ventilation: each HB Room moves its own equal copy (relinked at save); a nonblank prefix derives new identifiers for system, tanks, heaters, pipes and segments.
- **HBJSON.** `ph_hvac.hot_water_systems` (full, whatever `abridged`) and `hot_water_system_id`. One strict reader (`_SharedSystemCategory`, `load_room_systems_from_dict`) now serves both categories. Both type names still read. v1: equal copies load as one; **v1 copies equal in all but their identifier that list the same Trunk or recirculation pipe load as one installation** (v1 minted a system identifier per HB Room copy and kept pipe identifiers; a pipe belongs to one system). Systems without pipes stay separate (a plant and tap count copied per dwelling). Registry 2 files written before this phase (no `hot_water_systems`) still read embedded systems; Ventilation keeps its strict reader.
- **PHX.** Distinct systems per Variant, taps summed. Before anything is built: the Model's systems, `create_shw_devices.check_hot_water_children` per certified Variant (one identifier is one tank, heater, Trunk or recirculation pipe; a tank or heater shared by two systems is one device; a pipe listed by two systems is refused), and `check_hot_water_accounting` (a system with piping, tap points or an explicit Individual Pipes length, or any one pipe, serving two certified segments is refused; plant-only may serve both). Recirculation temperature and hours agree within 1e-6 and are written as given; disagreements name each system (as the piping method did). Tanks keep the source identifier. PHX never writes to the source.
- **Grasshopper.** Tank, Heater, the four pipe components and Create SHW System derive identifiers from the solve key (pipes and segments by place, segments in geometry order since IronPython dicts are unordered). Create SHW Tank takes `IGH` optional and last; its and Create SHW System's `.ghuser` regenerated. Create SHW System owns copies of its children and names itself `SHW_System` when unnamed (the validator's default was random); Trunks own copies of their Branches and fixtures, and bare fixtures get their own Branch. Apply SHW shares one read-only system and keeps existing Energy SHW. Heater and Tank keep given zeros.

**Evidence**

- Frozen v1 failures (HB written-once, HB duplicate identity, PHX `Model.duplicate` 4 → 8 taps) pass; markers removed. A real Grasshopper v1 test file (2 HB Rooms, 2 system identifiers, one Trunk) now converts to 1 tap point (was 2).
- Four taps through direct, `Room.duplicate`, `Model.duplicate`, the Add Renewable copy path, HBJSON, move and units, for A, A+B and three HB Rooms; a distinct equal installation adds four; removing one link keeps the other; a tank on a space-less HB Room reaches the Variant (GH #53 path); the combined three-Room Ventilation + Hot Water regression from #75 keeps one definition per category and identical references.
- IronPython 2.7.12 (.NET host): every HB path and the GH workers; derived and UUID5 identifiers equal CPython.
- Native Rhino 8: new `scripts/replay_hot_water.py` (Create SHW Tank → Create SHW System → Apply SHW in the fixture): one shared 4-tap system on 4 HB Rooms through HB Model, HB Move and HBJSON; identifiers stable across 3 recomputes; a Data Dam stale copy conflicts and the prior file is untouched. Phase 01 to 04 replays still pass.
- Review: Codex `gpt-6.3-astra` with a verifier, five rounds per repository; GH approved in round 5. Rounds changed the design twice: the v1 legacy merge now needs a shared pipe (a blanket "equal except identifier" merge would have collapsed per-dwelling systems), and a pipe belongs to one system (PHX refuses it on two).

**Migration (D5).** In-place edits of a held system or its children raise `ReadOnlyError` naming `duplicate()`. `a + b` gets its own identifier. An explicit 0 tap count is now 0 (it meant "count fixtures"). Adding a pipe under a stored identifier raises instead of replacing.

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended, same defaults as phase 04): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule): allowed, with a warning) (1) a system with piping or taps across two certified segments is refused, plant-only allowed; (2) a prefix mints a new installation; (3) new here: the v1 legacy merge rule above.
- Accepted: `user_data` `True` vs `1` compare equal (as phase 04); recirculation hours at an exact x.5 boundary can round differently for different geometry units; each HB Room's transform holds its own equal copy until save; saved Create SHW Tank wrappers without `IGH` mint a new identifier each solve (replace the component).
- Filed: [PHX #288](https://github.com/PH-Tools/PHX/issues/288) blank tank/heater identifiers merge. Commented on [GH #124](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/124) (Create SHW Heater reads the first item's values each iteration). GH #106 (piping method input on Create SHW System) left out as component expansion.
- For phase 06: Add Renewable keeps the upstream HB Room as the HVAC host after its copy (seen in review).
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.hot_water_systems` / `hot_water_system_id`) are release conditions.
