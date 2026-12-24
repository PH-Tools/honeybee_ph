# 06 · PV and renewables

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#215](https://github.com/PH-Tools/honeybee_ph/issues/215) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 06 GitHub issue, link the umbrella, phase 05 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 05.** Renewable devices are the first set-valued HVAC category (`RoomPhHvacProperties._renewable_devices`, many per HB Room), unlike the one-per-HB-Room Ventilation and Hot Water Systems. The shared reader in `honeybee_phhvac/properties/model.py` (`_SharedSystemCategory`, `load_room_systems_from_dict`, `_v1_systems` / `_v2_systems`) assumes one link per HB Room; a device list needs a list link (`renewable_device_ids`) and its own v1/v2 path, reusing the same strictness (missing, non-text, dangling, repeated, unused). `_shared_systems.distinct_systems` (identity check plus a per-object child check) and `durable_dict` excluding exporter `id_num` are reusable as is. A category migrated after registry 2 was first written sets `migrated_late=True` so integration-branch registry-2 files that still embed it read. Hot water rules worth reusing: `hot_water_piping.insert_keyed` (another object under a stored key is refused at once, so nothing is silently replaced), copies own their children, GH creators derive identifiers from `IGH.component_solve_key()` (plus place in the solve) and give a defaulted display name a stable value (the `ghio_validators.HBName` default is random). The phase 06 v1 baseline (`test_shared_pv_array_keeps_source_identity_and_repeated_import_is_idempotent`) cites PHX #266, which Ed has kept for a separate session: confirm with him whether phase 06 owns it before changing that path. Review found that Add Renewable keeps the upstream HB Room as its copy's HVAC host (`hvac` properties attached with the old host, fixed for Add Mech Systems and Apply SHW in phases 04 and 05). Pending Ed's rulings (central plant across certified segments, prefix makes a new installation, v1 copy merge by shared pipes) may have PV analogues.

**Why this phase matters.** [PHX #266](https://github.com/PH-Tools/PHX/issues/266) identifies the source ID lost when building a PV device. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) covers destructive collection merging. In addition to the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) wire change, assert repeat ingestion and failure recovery directly in PHX.

**Goal.** One array assigned repeatedly stays one physical array. Equal-spec arrays with separate IDs remain independently reportable. A carrier identifies where a definition enters the graph. It does not determine generation credit.

## Follow the array

PV inputs and methods → Create PV → Add Renewable to a subset or all Rooms → `ph_hvac.renewable_devices` → Model registry → PHX renewable collection → WUFI and METr records.

- **Honeybee-PH.** Trace `honeybee_phhvac/renewable_devices.py` and the HVAC property loaders. Preserve `PhPhotovoltaicDevice` subtype, durable ID, size, annual generation, utilization, method selections and absent options. Detect conflicting 1,000 and 3,000 kWh/yr definitions under one ID before last-write-wins can hide a branch. Protect other devices and DHW on copy.
- **Grasshopper.** Check `hvac/create_pv_system.py` and `add_renewable_system.py`. Assert the returned properties point at the returned Room. Keep newly assigned and bypassed Rooms separate. Preserve old positional inputs and sparse producers. The old `array_size` validation uses `UnitM2`. Retain the legacy numeric path, flag the ambiguity and never silently infer kW from area. A new explicit capacity input is separate work.
- **PHX.** Inspect `create_hvac.build_phx_photovoltaic_device`, `create_variant.add_renewable_devices_from_hb_room` and `model/hvac/collection.py`. Preserve source ID before insertion. Remove accidental re-creation on a second import. Keep arrays separate on normal import. Verify any explicit merge computes a complete replacement before changing state. Preserve per-array method, source and reporting detail. Test the supported external producer and its single-carrier adapter.

## Prove it

- One 1,000 kWh/yr array on 1, 2 or 10 HB Rooms gives one target record each time. Ingest twice into the same Variant. Add a second 600 kWh/yr array on B alone and expect two records and 1,600 kWh/yr. Remove its last carrier and expect 1,000. Test equal names with distinct IDs and repeat with opposite input order.
- Confirm PV applied before and after Bldg Segment leaves sparse links intact. Copy a branch with DHW and verify four taps stay four. Duplicate a building with a shared rooftop array and explicitly distinguish retained credit from a second installed array.
- One array in two certified assessments cannot receive two full credits. Include a non-certified neighbor. Check actual WUFI and METr outputs per array, including method choices, before checking totals. Compare a known typed kW fixture independently of legacy area-labelled GH input.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Supportive Devices](07-supportive-devices.md).

## Phase 06 record

Date 2026-12-21 · Implemented on branch · [#215](https://github.com/PH-Tools/honeybee_ph/issues/215) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#213](https://github.com/PH-Tools/honeybee_ph/issues/213).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `2e24a61` | `7de1df1` | [#216](https://github.com/PH-Tools/honeybee_ph/pull/216) | 1933 passed, 86% |
| PHX | `fd95933` | `0ce3f89` | [PHX #289](https://github.com/PH-Tools/PHX/pull/289) | 2018 passed, 11 skipped, 1 xfailed |
| Grasshopper | `9fd6419` | `cb49a77` | [GH #130](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/130) | 276 passed |

**Design (as shipped)**

- **The first many-per-HB-Room category.** Each PV array is one read-only device shared by the HB Rooms it serves. `RoomPhHvacProperties` keeps `{identifier: device}`; `add_renewable_device` snapshots an editable input (`as_read_only`), keeps an equal re-add, refuses a different device under a held identifier; new `remove_renewable_device` (a device or its text identifier only). `renewable_devices` returns `HeldRenewableDevices`, a frozenset whose `add`/`remove`/... raise `ReadOnlyError` naming the two methods. Prefix and Room dict loads replace all-or-nothing (`_set_renewable_devices`). After `copy.deepcopy` the getter re-protects in place and re-keys by current identifier, refusing a renamed copy that collides with a different held array.
- **Identity.** `distinct_renewable_devices` reuses `_shared_systems.distinct_systems` (no children). `model.properties.ph_hvac.renewable_devices` refuses two different arrays under one identifier in either order. Equal arrays with their own identifiers stay two (no v1 merge rule). A nonblank prefix derives a new identifier (`derived_id("renewable_device", prefix, id)`); a blank prefix or a plain copy keeps the array: retained credit, not a second array.
- **HBJSON.** Model `ph_hvac.renewable_devices`; each abridged HB Room `renewable_device_ids` (`[]` for none). `_SharedSystemCategory` gained `many` and `from_dict` (subtype builder) and `_v2_room_keys`, so one strict reader serves one-per-Room and list links (phases 07 to 10 can reuse it). v2 refuses a missing, non-list, non-text, repeated, dangling or unused link and an inline list on an abridged HB Room. v1 and earlier registry 2 files read embedded arrays (`migrated_late`), equal copies on one HB Room once. `check_links_have_their_model_extension` covers `renewable_device_ids`.
- **PHX.** `create_hvac.check_renewable_accounting` refuses one array on HB Rooms of two certified Building Segments before anything is built (each Variant would credit it in full); a non-certified neighbour may share it. The Model's arrays are checked up front. **Not changed:** `build_phx_photovoltaic_device` still drops the source identifier and `merge_all_devices` still clears first. Ed keeps [PHX #266](https://github.com/PH-Tools/PHX/issues/266) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) for separate work, so the repeated-import baseline stays `xfail(strict=True)` naming #266. Reconcile those fixes into the PHX integration branch when they land.
- **Grasshopper.** Create PV System derives its identifier from the solve key (no `.ghuser` change: the saved component already passes IGH). `_array_size` keeps the legacy numeric path: a bare number gets a remark that it is read as capacity (kW), a value with units a warning (it is converted as an area). Add Renewable freezes each input once and adds it to the duplicated HB Room's own `ph_hvac` (fixes the stale host carried from phase 05).

**Evidence**

- One array on 1, 2 and 10 HB Rooms is one record; 1,000 + 600 kWh/yr gives two records and 1,600, removing the last carrier gives 1,000; equal arrays with their own identifiers stay two in either order; PV before or after Bldg Segment keeps sparse links (HB, GH and PHX); duplicated building keeps one array, prefixed copy adds a second; four DHW taps kept alongside a shared array; per-array size, generation, utilization and METr/WUFI location and method choices; refusals proven before a PhxProject is built.
- IronPython 2.7.12 (.NET host): every HB path and both GH workers; derived and UUID5 identifiers equal CPython.
- Native Rhino 8: `scripts/replay_renewables.py` (Create PV System → Add Renewable in the fixture): one shared array on 4 HB Rooms through HB Model, HB Move and HBJSON; identifier stable across 3 recomputes; a Data Dam stale copy conflicts and the prior file is untouched. Phases 01 to 05 replays still pass.
- Review: Codex `gpt-6.3-astra` with a Claude verifier. PHX and GH approved in round 2; HB round 3 found no P0/P1 and its last P2 was fixed. Rounds hardened the held set, all-or-nothing loads, link checks on direct Room loads, re-keying of renamed deep copies, and test strength.

**Migration (D5).** `ph_hvac.renewable_devices` is read-only: `.add()` raises naming `add_renewable_device`/`remove_renewable_device`; held arrays refuse in-place edits naming `duplicate()`. Applying a Room dict now replaces its arrays (it used to add).

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule): allowed, with a warning) one array serving two certified segments is refused (the phase 04/05 "no distribution, so allowed" default does not carry over: it would credit the array twice); a prefix mints a new array (as phases 04 and 05).
- PHX #266 and #259 stay open (Ed's separate work); the PHX reference notes that adding a Room's arrays to a Variant twice adds them again.
- Accepted: GH identifiers follow component and iteration, so filtering a tree beside a held Data Dam branch can give a live array a held array's identifier (as every creator since phase 01); extending an assignment gives a new snapshot object (serialization keeps one array); a malformed standalone device dict is swallowed by Honeybee's extension loader (pre-existing); a Space copied into another certified HB Room keeping its old host can bypass PHX's check (pre-existing).
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.renewable_devices` / `renewable_device_ids`) are release conditions.
