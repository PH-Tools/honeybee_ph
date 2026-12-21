# 04 · Ventilation Systems

DATE: 2026-12-20
STATUS: Implemented on branch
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


## Phase 04 record

Date 2026-12-21 · Implemented on branch · [#211](https://github.com/PH-Tools/honeybee_ph/issues/211) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#208](https://github.com/PH-Tools/honeybee_ph/issues/208).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `2f3e635` | `5f0de2f` | [#212](https://github.com/PH-Tools/honeybee_ph/pull/212) | 1809 passed, 2 xfailed, 84% |
| PHX | `6c68cda` | `3f5280e`, docs [#286](https://github.com/PH-Tools/PHX/pull/286) | [PHX #285](https://github.com/PH-Tools/PHX/pull/285) | 1969 passed, 11 skipped, 2 xfailed |
| Grasshopper | `a47c94f` | `9e18bc5` | [GH #125](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/125) | 244 passed |

**Design (as shipped)**

- **One read-only system shared by the HB Rooms it serves.** HVAC objects are `Freezable`; ladybug geometry is held as an immutable value in `read_only.py`. `set_ventilation_system` stores `as_read_only()` (the caller's object stays editable), refuses a non-system and a non-text or blank raw identifier; `None` clears. `duplicate()` is an editable copy with the same identifier. Room/Model duplicates share; `copy.deepcopy` re-protects in place. PH Spaces reach the service through their host.
- **Identity.** `distinct_ventilation_systems` backs `model.properties.ph_hvac.ventilation_systems` (first-use order) and refuses a conflict naming both HB Rooms and the differing fields. `id_num` is exporter-assigned and excluded (`durable_dict`).
- **Ducts are owned by their system.** Two systems may each hold a copy of one source duct (one Create Vent Duct reused, or a v1 `balanced_hrv` reuse): each installation has that duct, and PHX keys ducts by (ventilation unit, identifier). Within one system, two different ducts under one identifier are refused; an equal repeat (older files) loads and is built once.
- **Transforms and prefix.** Transforms replace the system with a moved read-only copy; each duct moves once; equal copies relink at save (not one object after HB Move, as for Thermal Bridges). A nonblank Honeybee prefix makes a new installation: system, Ventilator, ducts and duct segments get identifiers derived from the prefix (`honeybee_ph_utils.identifiers.derived_id`, the Thermal Bridge namespace). A copy moved without a prefix and recombined is refused.
- **HBJSON.** `ph_hvac` gets `registry_version: 2` and `ventilation_systems`; abridged HB Rooms link by `ventilation_system_id` (`null` for none). Strict v2 reader refuses missing, non-text, dangling, repeated and unused links, non-list or non-dict payloads, embedded systems on abridged HB Rooms and per-system duct conflicts. v1 embedded copies load as one shared system (compared after loading, `id_num` ignored). Links whose Model extension is missing or null are refused by the other Honeybee-PH extension's loader. Only Ventilation moved; the other six categories are still embedded (phase 05 baseline xfail intact). Standalone HB Rooms embed; a detached abridged dict is refused.
- **PHX.** Spaces resolve their device through `ventilator_id_nums` (per Variant, by system identifier); PHX no longer writes `id_num` onto the source. Each distinct system is built once per Variant. `cleanup.merge_rooms` merges copies of the source Spaces (it used to overwrite their energy properties, leaving the original Model unloadable after a live conversion). Before anything is built: definitions checked, `check_mechanical_device_keys` per certified Variant (ventilation, heating, heat pumps, DHW tanks and heaters share one device namespace), `check_ventilation_accounting` (a system with ducts on HB Rooms of two certified segments is refused; without ducts it serves each Variant by its own Spaces). `add_new_mech_device` refuses a second device under one key.
- **Grasshopper.** Ventilator, Create Ventilation Duct and Create Ventilation System derive identifiers from the solve key (segments and a default Ventilator/ducts too). Create Ventilation System takes `_IGH` as an optional last argument (saved canvases still run with random IDs), owns copies of its children and never renames the caller's Ventilator; its `.ghuser` was regenerated from src (code only). Add Mech Systems shares one read-only system, hosts HVAC on the returned HB Room, keeps a `None` branch's system while adding conditioning, and refuses a system without a Ventilator (naming it, its identifier and the HB Rooms) before copying anything.

**Evidence**

- v1 reproduced on the phase 03 heads: three full copies written for one shared system; live PHX conversion set the source `id_num` 0 → 1; the original then failed to reload (also because `merge_rooms` replaced the source Spaces' energy properties); one system across two certified segments put its full ducts in both Variants.
- Frozen v1 failure (phase 04) passes; marker removed. Six-Room fixture live and from file: ERV-1 (no ducts) on A, B and the space-less C; ERV-2 (two ducts each way) on D, E; F unassigned; PH Space service through hosts, WUFI `IdentNrVentilationUnit` and METr `idVUnit`; two systems selecting one Ventilator keep their own ducts; convert twice, source HVAC unchanged and reloadable; a refused conversion leaves the source unchanged.
- IronPython 2.7.12 (.NET host): every refusal, deepcopy, conflict and `id_num`, move plus Feet/Meters round trip, Model round trip, standalone HB Room, prefix with non-ASCII text, four GH workers; derived and UUID5 identifiers equal CPython.
- Native Rhino 8: new `scripts/replay_ventilation.py` places the three user objects: one read-only system on 4 HB Rooms through HB Model, HB Move (ducts moved once) and HBJSON; identifiers stable across 3 recomputes; a Data Dam stale copy conflicts and the prior file stays untouched. Phase 01 to 03 replays still pass.
- Review: Codex `gpt-6.3-astra`, verified by Claude Sonnet. Four rounds on HB, three on PHX, two on GH; final rounds clean. Round 2 changed the duct rule from "one duct on two systems is refused" to "ducts are owned per system" (it had rejected readable v1 files and dropped WUFI ducts assigned to two units).
- Downstream: PH-Composer `mechanical_sections.py` (`set_ventilation_system`) works unchanged; its tests reading `rooms[*].ph_hvac.ventilation_system` from a Model dict need the v2 reader.

**Migration (D5).** In-place edits of a held system, its Ventilator or ducts raise `ReadOnlyError` naming `duplicate()`. Conversions that silently overwrote a device or duct under a shared key now refuse.

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (1) the central-plant rule above; (2) a prefix mints a new installation. A ductless central system copies its Ventilator `quantity` into each Variant.
- Accepted: `user_data` `True` vs `1` compare equal; definition lists in first-use order (PRD sorted-write rule still to reconcile, as for Foundations); when an HB Model dict carries no Honeybee-PH Model extension at all, Honeybee runs none of our loaders, so dangling links cannot be detected; a held copy across a reordered GH tree is a second system, as in phase 03.
- GH #43 (Room merge loses ventilation): honeybee-core `join_adjacent_rooms` takes every extension from the largest Room; needs a PH-aware join, not changed here.
- Filed (pre-existing): [GH #126](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/126) Create Ventilation System invents 1 m ducts (so every GH-built system has ducts and the central-plant rule always refuses it across certified segments); [GH #127](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/127) Ventilator default efficiency mismatch; [GH #128](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/128) exhaust duct accepted on the supply input. PHX still writes construction `id_num` back onto the source (not ventilation).
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.ventilation_systems` / `ventilation_system_id`) remain release conditions.
