# 07 · Supportive Devices

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#217](https://github.com/PH-Tools/honeybee_ph/issues/217) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 07 GitHub issue, link the umbrella, phase 06 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 06.** Supportive Devices are the second many-per-HB-Room category. Reuse the phase 06 pattern: `_SharedSystemCategory(many=True, from_dict=...)` with a list link (`supportive_device_ids`, `[]` for none) through `_v2_room_keys`; a `{identifier: device}` store with a read-only set view like `renewable_devices.HeldRenewableDevices`, all-or-nothing replacement (`_set_renewable_devices`), re-keying after `copy.deepcopy`, strict links on direct Room loads, and `remove_*` accepting only a device or text. Ed keeps [PHX #267](https://github.com/PH-Tools/PHX/issues/267) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) for separate work (as #266 in phase 06): leave `merge_all_devices` and the grouping overwrite alone unless he says phase 07 owns them, and keep any baseline that depends on them a strict xfail naming the issue. Test helpers: `tests/test_honeybee_phhvac/test_properties/_v1_hbjson.as_v1` (extend it for each migrated category) and PHX tests that fake v1 must pop every migrated Model list.

**Why this phase matters.** [PHX #267](https://github.com/PH-Tools/PHX/issues/267) documents overwriting one type with another after grouping. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) shows that a failed reduction can erase the input. [PHX #258](https://github.com/PH-Tools/PHX/issues/258) records the separate issue of identity during mechanical device addition. Require preservation on both success and failure.

**Goal.** Separate duplicate references to a device from intentional aggregation of several devices. Preserve the load, operating hours and heat-gain profile of each physical unit.

## Follow the device

Create Supportive Device → Add Supportive Devices or Add Mech Systems → `ph_hvac.supportive_devices` → PHX original Room inputs → Supportive Device collection → optional grouping and gains.

- **Honeybee-PH.** Trace `honeybee_phhvac/supportive_device.py` and both HVAC properties. Protect subtype, quantity, power, hours, use and gains. Preserve explicit zero, defaults and nested profiles. Check conflicting definitions before set insertion. Keep distinct equipment with identical specifications and one device referenced on multiple branches.
- **Grasshopper.** Cover `hvac/create_supportive_device.py`, `add_supportive_devices.py` and `add_systems.py` under the same worker directory. Exercise both add paths with identical inputs, a subset, held upstream data, an empty branch and a bypass. Migrate direct mutation and list readers. Preserve any historical merge option and its default.
- **PHX.** Inspect `create_variant.add_supportive_devices_from_hb_room`, `create_hvac.py` and `PhxSupportiveDeviceCollection` in `model/hvac/collection.py`. First identify unique physical inputs. Define legal groupings by subtype, use and compatible gain profiles. Record parent IDs on composite outputs. Validate final dictionary keys even when categories differed upstream. Build and validate a temporary result before replacement.

## Prove it

1. Reproduce #267 with a pump and OTHER sharing a device ID under different collection keys. Reverse order. Reject the conflict before loss or preserve both through an explicit destination mapping. Prove two different IDs of one type survive unmerged. Never let a default grouping change hide an identity bug.
2. Reproduce #259 by forcing combination to fail after a valid first group. Assert original membership, field values and quantities remain unchanged. Re-run successfully, then import a second time. Carry the same failure test into renewable and exhaust reductions where applicable.
3. As a unit check, two 10 W units operating 1,000 h/yr contribute 20 kWh/yr with no other modifiers. Repeating their assignment across five HB Rooms leaves 20. Distinct annual schedules with equal energy may still have different monthly or internal gains. Inspect power, hours, quantity, use and profiles with default, explicit merge and unmerged conversion. Reject unsupported reductions.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Exhaust Ventilators](08-exhaust.md).

## Phase 07 record

Date 2026-12-21 · Implemented on branch · [#217](https://github.com/PH-Tools/honeybee_ph/issues/217) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#215](https://github.com/PH-Tools/honeybee_ph/issues/215).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `7de1df1` | `3242954` | [#218](https://github.com/PH-Tools/honeybee_ph/pull/218) | 1980 passed, 86% |
| PHX | `0ce3f89` | `3ab1027` | [PHX #290](https://github.com/PH-Tools/PHX/pull/290) | 2032 passed, 11 skipped, 5 xfailed |
| Grasshopper | `cb49a77` | `256eb7f` | [GH #131](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/131) | 289 passed |

**Design (as shipped)**

- **One set of rules for every many-per-HB-Room device.** The PV rules from phase 06 moved to `honeybee_phhvac/_shared_systems.py`: `SharedDevice` (base class: `KIND`, `NOUN`, read-only copy, comparison, prefix), `HeldDevices` (the read-only set an HB Room returns) and `DeviceStore` (add, remove, `holding`, re-keying after `copy.deepcopy`). PV and Supportive Devices both use them. A new category is a `KIND`/`NOUN` pair, a `HeldDevices` subclass, a `distinct_*` function and a `_SharedSystemCategory` entry.
- **Honeybee-PH.** Each `PhSupportiveDevice` is one installation of `quantity` units, shared read-only. `supportive_devices` is a read-only set; new `remove_supportive_device`. Two different devices under one identifier are refused in either order, on one HB Room or two. Equal devices with their own identifiers stay two. A nonblank prefix makes a new installation, a blank one does not. A Room dict load or prefix that fails changes no device of either kind; a Room dict with both links and embedded devices is refused.
- **HBJSON.** Model `ph_hvac.supportive_devices`; each abridged HB Room `supportive_device_ids` (`[]` for none). v1 and earlier registry 2 files read embedded devices; copies that differ only in omitted legacy defaults agree.
- **PHX.** `create_hvac.check_supportive_accounting` refuses one device on two certified Building Segments before anything is built (each Variant would count its full electricity use); a non-certified neighbour may share it. It shares a helper with `check_renewable_accounting`. `merge_all_devices` is unchanged: PHX already keys these devices by source identifier, so a second import adds nothing.
- **Grasshopper.** Create Supportive Device derives its identifier from the solve key, keeps an explicit quantity of 0 (it became 1) and reads a blank `_inside` as True (it stored null). Add Mech Supportive Devices and Add Mech Systems share one read-only device and give the same result; the first no longer returns properties hosted by the upstream HB Room. No `.ghuser` change.

**Evidence**

- Two 10 W units at 1,000 h/yr are 20 kWh/yr on 1 or 5 HB Rooms, live, copied, deep copied and reloaded, in Honeybee-PH and PHX. Six devices of equal energy but different hours, season, location or type stay six, merged (default) or not, in either order, with a second import adding nothing. WUFI and METr quantity, power, hours and location checked per device, zeros included.
- #267 and #259 recorded as `xfail(strict=True)` baselines naming the issue (`test_shared_collections_baseline.py`), #259 for Supportive and Renewable collections. An HB Model cannot reach #267: the conflict is refused first (tested in both orders).
- IronPython 2.7.12 (.NET host): every HB path and the three GH workers, plus phases 04 to 06 again; derived and UUID5 identifiers equal CPython.
- Native Rhino 8: `scripts/replay_supportive_devices.py`: both Add components, then each alone; one device on 4 HB Rooms through HB Model, HB Move and HBJSON; identifier stable across 3 recomputes; a stale Data Dam copy conflicts and the prior file is untouched. Phases 01 to 06 replays still pass.
- Review: Codex `gpt-6.3-astra` with a Claude verifier. No P0 to P2 in any repo; P3 findings fixed or answered.

**Migration (D5).** `ph_hvac.supportive_devices` is read-only: `.add()` raises naming `add_supportive_device`/`remove_supportive_device`; held devices refuse in-place edits naming `duplicate()`. Applying a Room dict replaces its devices (it used to add).

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule): allowed, with a warning) one device serving two certified segments is refused, by the PV reasoning (its full load would count twice); a prefix makes a new installation.
- PHX #266, #267 and #259 stay open (Ed's separate work). When they land, remove the matching xfails while reconciling.
- New [PHX #291](https://github.com/PH-Tools/PHX/issues/291) (older than this refactor): a live PH Space whose host is in another certified segment brings that HB Room's HVAC into both Variants, past every accounting check.
- Accepted: an HB Room that already holds an equal device keeps its own object, so HB Rooms can hold two equal objects until saved (counted once). A v1 file saved with a null `in_conditioned_space` still loads as null.
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.supportive_devices` / `supportive_device_ids`; PH-Composer reads Supportive Devices) are release conditions.
