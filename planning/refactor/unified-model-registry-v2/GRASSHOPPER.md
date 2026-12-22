# Grasshopper compatibility and replay specification

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related)

**Design target — reopen and recompute an existing definition without touching a wire.** Retain the HB Room pipeline from creation through HB Model. Resolve shared definitions when the complete group is available. This page describes worker contracts and a synthetic test to build after approval. The [baseline experiments](EVIDENCE.md) establish current behavior. A private production trace is indexed locally in the ignored evidence manifest. No client model or outputs are required to reproduce the tests below.

## 1. Where the boundary belongs

```text
HB Rooms + PH Spaces + loads
  → branch-specific service assignment
  → list or tree edits, including selected HB Rooms and bypasses
  → Bldg Segment (gather incoming runs + establish membership)
  → more edits on any retained members
  → HB Model → project settings → optional transform
       ├─ live Model → PHX
       └─ HBJSON → fresh reader → PHX
                              → certified Variants → target writers
```

This is one valid order. Preserve the before/after alternatives below. There is no Model when most components run. A GH worker has only the objects on its input branch. It can preserve an assignment or declare an addition. It cannot safely edit every sibling, validate all eventual cases or update an upstream object that might also feed another option.

**Three compatibility surfaces**

1. **Canvas.** Preserve component GUID, input and output order, parameter names and nicknames, type hints, optional states, defaults, item/list/tree access and path matching. Preserve list cardinality, null positions, branch paths, output types and runtime messages. Do not auto-flatten, graft, sort, trim empty branches or insert a new validator. Compare with the actual baseline for each valid input.
2. **Embedded scripts.** Existing canvases may keep old wrappers even after installing new User Objects. Preserve module paths, symbols, constructor argument order, keyword names, return tuple shapes and `run()` behavior. Test script calls with older Bldg Segment summer-bypass arguments, missing newer certification options, legacy SHW constructors, old project-data signatures and old PV inputs. A new optional argument cannot displace an existing positional argument. Update installed workers first. Replacing a `.ghuser` alone does not update embedded code.
3. **Python objects on wires.** Preserve Room-level access to resolved values, iteration, child fields and geometry. Migrate legacy writes and segment dictionary readers under the [deprecation policy](RELEASE.md). Scripts may inspect data before Model creation, after a split, or after reload. A registry key alone on a wire would break them. Keep input and bypass graphs unchanged even when mutable nested fields are edited. Verify the property host against the actual returned object at every worker.

## 2. Object paths and worker responsibilities

Paths below are relative to `honeybee_ph_rhino/gh_compo_io/` in `honeybee_grasshopper_ph`. See the [source-linked object map](REVIEW.md#3-object-by-object-map) for downstream readers.

| Existing path | Worker contract behind the existing façade | Check through PHX |
|---|---|---|
| Site and Certification → Bldg Segment → HB Rooms | `building_segment.py` must still gather runs, apply one configuration to the selected group, and keep the original list shape. Preserve certification selection, defaults and legacy positional options. Group by segment ID. | One Variant per certified segment. Keep non-certified geometry for adjacency and shading. Compare Site, factors, setpoints, occupancy, case count and libraries. |
| Geometry → Create Thermal Bridges → Add Thermal Bridges, on either side of Bldg Segment | `tb_create.py` and `tb_add.py` must normalize keys and preserve run IDs. Add returns an extended assignment for selected Rooms. Gather the union at Bldg Segment and retain sparse later additions. Warn on legacy dictionary access. | Check one membership per run, effective length, ψL, quantities and fRsi with grouping both ways. No all-member run-reference lists. |
| Floor/edge calculations and Foundation Type → Create Foundation → Add Foundations | `foundations_create.py` and `foundations_add.py` keep geometric inputs separate from attachment. Preserve subtype and actual source interfaces even if one HB Room carries a Foundation computed from many. | One contribution per distinct interface. Compare computed areas, edge lengths and insulation. Reject target-incompatible multiplicity. |
| PH Space tags → matching script or GH tree → selected Ventilator + exterior ducts → Ventilation System → Add Mech Systems | `hvac/add_systems.py` receives one system item for a list of HB Rooms. Keep matching upstream. A positional `None` leaves assignment unchanged and still passes conditioning. Preserve a system without ducts. A supplied system missing its required Ventilator must be diagnosed, never silently drop the HB Rooms. | Resolve each served PH Space via its host and the **system** ID. Preserve a distinct child Ventilator identity, duct geometry and numeric links per Variant. Unassigned PH Spaces remain unassigned. |
| Heating, Heat Pumps + Cooling Params → conditioning list → Add Mech Systems | Preserve list matching across all branches, including null ventilation. Dispatch by concrete class. Preserve annual and monthly inputs, separate cooling modes, performance data and coverage. | Count each physical system once in scope. Compare the heating and cooling uses independently. Never infer installed capacity from the number of links. |
| Fixtures → Branches/Trunks, optional loops, heaters and tanks → Create SHW System → Apply SHW | `shw/create_system.py` and `shw/apply_shw.py` must preserve the whole graph, including empty Branch lists, multipliers, demand recirculation, actual loop geometry, method absence and Energy SHW. Support both sparse and repeated links. | Check taps per distinct parent, heaters, tanks, lengths and distribution. A report enumerating HB Rooms with DHW should see the original carriers only. |
| Create Supportive Devices → Add Supportive Devices or Add Mech Systems | `hvac/add_supportive_devices.py` and `hvac/add_systems.py` preserve independent lists and same-type devices. Recombining bypasses must not copy devices to untouched HB Rooms. | Compare per-device and aggregate quantity, power × hours, heat gains and use. Test existing default and unmerged paths. |
| Dryer, hood or user-defined exhaust → Add Exhaust | `hvac/add_exhaust_vent.py` must check the direct set insertion path. Preserve subtype, runtime, quantity and origin independently of the Ventilation System. | Only simulated Zones receive exhaust. Skip zero quantity. Keep per-unit dryer/hood flow distinct from total user-defined flow. |
| Create PV → Add Renewable, on either side of Bldg Segment | `hvac/create_pv_system.py` and `hvac/add_renewable_system.py` keep old arguments valid. Preserve selected links and one definition per array. Keep old method defaults, including unset choices. | Compare array count, kWh, known kW, utilization and choices one array at a time. One shared array in two certified cases counts in full in both, with a warning. |

**PV units need a separate decision.** The existing worker validates `array_size` with `UnitM2`. A number under an area label has no reliable conversion to installed kW without more information. Preserve the historical numeric input and behavior for legacy calls, flag the ambiguity, and do not certify the size as verified kW. A future explicit capacity input or versioned component can coexist with the old one. Changing an embedded façade or requiring a new pin is outside this refactor.

**Final copies and exports.** Test `building_set_project_data.py`, HB Move and HB Dump Objects even though they do not author equipment. A duplicate can change identities, a transform can multiply geometry changes, and a dump can erase links before a writer runs. WUFI and METr components pass a path to another interpreter. The reader there must support the format. Fail with an actionable component error and no stale success path. Do not require users to connect a new check component.

## 3. Synthetic replay with explicit expected results

Use this independent six-HB-Room example for native and headless regression. The letters stand for stable test IDs. Capture generated IDs at creation within each solve. Across fresh solves compare relationships by fixture role where a creator legitimately mints new IDs.

1. Make HB Rooms A–F. Give A two PH Spaces, B one, C one, D none, E one and F two. Assign representative loads. Feed three branches `{0}: [A,B]`, `{1}: [C,D]` and `{2}: [E,F]` and matching system items `[V1, None, V2]`. V1 and V2 use the same Ventilator selection with independent ducts. Match one conditioning list containing direct heat H, annual HP1 and rated monthly HP2 to all branches.
2. Flatten once. Split off A, add two Supportive Devices and reconnect the bypass first. The result is `[B,C,D,E,F,A]`. Next edit B with a dryer and reconnect the bypass first. Edit C with a four-tap DHW system and reconnect it last. The result is `[D,E,F,A,B,C]`. In a second pass use grafted branches with explicit path matching. Compare the actual paths at each merge before flattening.
3. On D add one Foundation F1. On E add a 3 m run R1 with quantity 1. Establish segment S across the complete list. On F alone add a second 3 m run R2 with quantity 3. Both have ψ = 0.10 W/(m·K), with fRsi 0.75 and 0.56. Rejoin. Add array P1 at 1,000 kWh/yr to all and P2 at 600 kWh/yr only to B. Use independently specified capacities in the typed fixture. Test area-labelled inputs separately.
4. Build the Model. Apply team data, then translate +10 m along x. Compare the untouched input to the output. Run both PHX routes on independent copies. Write and reload twice. Repeat import into the same Variant.

| Checkpoint | Expected result |
|---|---|
| Add Mech Systems | Paths and HB Rooms retained. Three PH Spaces on V1, three on V2, one unassigned. C and D keep all conditioning. Six links each to H, HP1 and HP2. Three physical conditioning systems. |
| Last merge | Original six identities, A alone carries the two Supportive Devices, B the dryer, C the DHW system, D the Foundation. No reshuffling by a collector. |
| Segment and Model | One segment, two unique runs and one Foundation. R1 is established at grouping. R2 arrives through F. Two membership lists, {R1} and {R1,R2}, with two physical definitions in compact output. |
| Project data and move | Four taps, same system and child identities, same service map. A vertex originally at (3, 0, 0) becomes (13, 0, 0) on the translated output. Check every occurrence and all bypass inputs. |
| PHX and output files | One certified Variant, 12 m effective length, 1.2 W/K and both fRsi values retained wherever supported. Seven renewable links, two arrays, 1,600 kWh/yr. No change on repeated import. Preserve per-device operating data. |

### Variations that can falsify the proposal

- Move R2 before grouping or add it to every member. Repeat R1. Filter out E after grouping and retain R1. Drop F and lose only R2, both before and after a v2 save and reload. Gather all six again before filtering and retain both runs. Verify the original live graph did not change on save.
- Put both arrays on one carrier, all carriers or different carriers, with constant physical input. Removing the last P2 link must change the result. Add it to a second certified segment and expect full credit in both, with a warning ([sharing rule](STATUS.md#sharing-rule)). Repeat with one non-certified neighbor.
- Also attach DHW to D and keep four taps. Create a truly separate identical system and expect eight. Remove C's link and keep D's. Give two distinct systems the same name. Test duplicate IDs with conflicting child or parent content.
- Compare `None` on a previously assigned branch with an explicit removal operation. Repeat with an empty list, held input, disabled component and expired upstream list. Changing a selection must remove stale contributions on recompute. No global cache may keep the previous graph alive.
- Reverse which side of a merge receives the bypass. Compare by HB Room ID and tree path. Partially transform one of two references and demand a conflict at reunion. Repeat with intentionally separate instances. Recompute a second document in the same process to detect leaked state.

## 4. Native release gate

Freeze the existing graph and old embedded scripts in a disposable copy. Compare a baseline installation with a candidate in a fresh Rhino 8 process. Record actual imported paths and versions for the IronPython workers, Honeybee extensions and CPython exporter. Test an upgraded install and a clean install with freshly placed User Objects. Reopen without replacement, recompute twice and inspect active and normally disabled report paths on test copies. Compare wire topology, data paths, assignments, quantities, geometry, runtime warnings and both actual output files. Obtain any needed single-seat host time before running native tests. A read-only inspection of a solved document cannot establish candidate compatibility.

**Stop condition.** A required node replacement, wire change, list reorder, silent loss of credit, changed case count or unaccounted numerical difference blocks rollout. Correctness fixes require a recorded before/after and explicit acceptance.
