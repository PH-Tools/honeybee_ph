# 09 · Heating Systems

DATE: 2026-12-20
STATUS: Implemented on branch
AUTHOR: Codex with Ed May
ISSUE: [#221](https://github.com/PH-Tools/honeybee_ph/issues/221) · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 09 GitHub issue, link the umbrella, phase 08 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Carried from phase 08.** Heating is the fourth many-per-HB-Room category; checked against the code at `0f19526` / `99769ea` / `5b16eee`.

- *Honeybee-PH.* Make `PhHeatingSystem` a `SharedDevice` (`KIND = "Heating System"`, `NOUN = "heating_system"`, so the link is `heating_system_ids`); add a `HeldDevices` subclass, `distinct_heating_systems` and a `DeviceStore` attribute named in `_DEVICE_STORES`. Remove the old heating lines in `clear_systems`, `to_dict`, `from_dict` (add the link to its refused list), `apply_properties_from_dict` and `duplicate`. Add a `_SharedSystemCategory(migrated_late=True, many=True, from_dict=PhHeatingSystemBuilder.from_dict)`, the Model getter, `to_dict` entry and loader call, and drop the heating loop in `_build_mechanical_devices_from_dict`. Add the link to `check_links_have_their_model_extension`. The concrete `duplicate()` methods copy `user_data` shallowly: use `deepcopy`. `PhHeatingWoodBoiler.from_dict` never reads `power_standard_run`, so a saved boiler loses it and a reloaded copy would conflict with its own recompute: fix it with a test.
- *PHX.* `create_variant.add_heating_systems_from_hb_rooms` writes `hbph_sys.id_num` on the source, which a read-only system refuses: remove the write (nothing should read it; check). `check_mechanical_device_keys` already refuses a heater that shares an identifier with a Ventilation, Heat Pump or Hot Water device, so prove-it item 2 is mostly a test. Decide the certified-segment rule: heating carries a coverage fraction, not an absolute load, so the closest precedent is hot water plant (tanks and heaters may serve both), not PV. Record it as pending Ed.
- *Grasshopper.* `create_space_conditioning_sys.py` builds heaters and heat pumps, so a solve-key identifier covers phase 10 too. It ignores typed zeros (`if user_input:`) and stores a null name as "None". `add_systems.py` must make each conditioning system read-only once; keep heat pumps on their present path until phase 10.
- *Tests to extend.* `_v1_hbjson.as_v1`; the key set in `test_ventilation_sharing.py`; the detached-link test in `test_renewable_sharing.py`; PHX `test_hot_water_sharing.py` (v1 fake) and `test_hvac_identifier_order.py` (getter patch).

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

## Phase 09 record

Date 2026-12-21 · Implemented on branch · [#221](https://github.com/PH-Tools/honeybee_ph/issues/221) · parent [#199](https://github.com/PH-Tools/honeybee_ph/issues/199) · previous [#219](https://github.com/PH-Tools/honeybee_ph/issues/219).

| Repo | Integration base | Merged | PR | Result |
|---|---|---|---|---|
| Honeybee-PH | `0f19526` | `6d5d07e` | [#222](https://github.com/PH-Tools/honeybee_ph/pull/222) | 2086 passed |
| PHX | `99769ea` | `611157a` | [PHX #294](https://github.com/PH-Tools/PHX/pull/294) | 2131 passed, 11 skipped, 8 xfailed |
| Grasshopper | `5b16eee` | `dd97871` | [GH #133](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/133) | 333 passed |

**Design (as shipped)**

- **Honeybee-PH.** `PhHeatingSystem` is a `SharedDevice`, held in the fourth `_DEVICE_STORES` entry. `heating_systems` is a read-only set; new `remove_heating_system`. One `duplicate()` (a deep copy) on the base class replaces the four per-type methods. `PhHeatingWoodBoiler.from_dict` now reads `power_standard_run`, which v1 lost on every load.
- **HBJSON.** Model `ph_hvac.heating_systems`; each abridged HB Room `heating_system_ids` (`[]` for none). v1 and earlier registry 2 files read embedded heaters. Heat Pump Systems are the one category still embedded.
- **PHX.** No ID number is written to the source (nothing read it). `create_hvac.check_heating_coverage` refuses a coverage outside 0 to 1 before anything is built (sums that round to just over 1 pass). `check_mechanical_device_keys` already refused an identifier shared with a Ventilation System, Heat Pump, or hot water tank or heater; each pair is now tested, live and from file. A boiler's fuel is read by its Honeybee-PH name, and must be one its type burns. In v1 a wood boiler with the default fuel stopped conversion.
- **Certified segments.** A central heater may serve two: coverage is a fraction, so each Variant applies it to its own heating load (the hot water plant rule, not the PV rule).
- **Grasshopper.** Create Space Conditioning System derives its identifier from the solve key, heat pumps included. The listed boiler fuel options are stored as the names PHX reads, and others are refused. A typed 0 or False is kept; a blank name takes the default. Add Mech Systems shares one read-only heater. No `.ghuser` change.

**Evidence**

- Heaters at 60% and 40% on six HB Rooms, either order, one link removed and one repeated, live and from file: two uses at 60% and 40% in WUFI XML and METr JSON; a second import adds nothing. Every type at 70% and 0% on five HB Rooms.
- A heater and a hot water heater under one identifier are refused, so one is never silently modeled as two or lost. Honeybee-PH has no single object that serves both space heating and hot water; that stays two devices.
- IronPython 2.7.12 (.NET host): every HB path and both workers, plus phases 04 to 08 again; derived identifiers equal CPython.
- Native Rhino 8: `scripts/replay_heating_systems.py`: two heaters and a heat pump, no Ventilation System, on 4 HB Rooms through HB Model, HB Move and HBJSON; identifiers stable across 4 recomputes and type changes; a stale Data Dam copy conflicts and the prior file is untouched. Phases 01 to 08 replays still pass.
- Review: Codex `gpt-6.3-astra` with a Claude verifier. No P0 or P1. Two P2 (a fuel of the wrong boiler type, a coverage sum rounding over 1) and the test gaps fixed; two nits declined with reasons.

**Migration (D5).** `ph_hvac.heating_systems.add()` raises naming `add_heating_system`; held heaters refuse in-place edits naming `duplicate()`. Applying a Room dict replaces its heaters (it used to add).

**Known limits and follow-ups**

- Pending Ed's ruling (built as recommended): (decided 2026-12-22, see the [sharing rule](../STATUS.md#sharing-rule)) one heater may serve two certified segments; a prefix makes a new installation.
- Total heating coverage over 100% is not reported: heat pumps count toward it, so phase 10 decides.
- Filed, all older than this refactor: PHX [#295](https://github.com/PH-Tools/PHX/issues/295) (hot water wood boilers export as gas), [#296](https://github.com/PH-Tools/PHX/issues/296) (wood boiler run power in WUFI), [#297](https://github.com/PH-Tools/PHX/issues/297) (district heat carrier and coverage), [#298](https://github.com/PH-Tools/PHX/issues/298) (wood boiler WUFI import, METr zeros); GH [#134](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/134) (district carrier input ignored), [#135](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/135) (dynamic inputs reuse the first branch).
- Carried: runtime version gate and downstream reader upgrades (`ph_hvac.heating_systems` / `heating_system_ids`) are release conditions.
