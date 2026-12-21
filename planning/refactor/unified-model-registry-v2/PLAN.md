# Proposed implementation sequence and verification

DATE: 2026-12-20
STATUS: Requested
AUTHOR: Ed May, BLDGTYP, with Gemini and Codex
ISSUE: none (design review pending approval, related to [#75](https://github.com/PH-Tools/honeybee_ph/issues/75))

**Hold implementation.** This is a sequence for approval. Each stage should leave a usable v1 pipeline. Stop after the smaller changes if they resolve the operational failures and the remaining format benefit does not justify deployment risk. [PRD](PRD.md) defines behavior. [STATUS](STATUS.md) records choices. [Review](REVIEW.md) links the current code.

## 0. Freeze the baseline before touching a dependency

After approval, create the intake issue and record each companion's scope. Use a separate worktree and `codex/` branch per changing repository, with isolated dependencies and no edits to shared checkouts, installed Ladybug Tools or production canvases. Record source commits, Python versions, paths of actually imported modules, package pins, GH embedded scripts and installed User Objects. Keep each product change independently reviewable. Schedule native replay on a disposable installation and model copy.

Build a repeatable baseline from the [experiments](EVIDENCE.md), the [six-HB-Room replay](GRASSHOPPER.md#3-synthetic-replay-with-explicit-expected-results), legacy standalone HB Rooms, v1 Model files, bare Honeybee objects, an older saved canvas, a large private model and at least one contrasting workflow. Include a script-driven model with no Bldg Segment component and a multi-case example. Keep real assets and outputs private. Capture before editing dependencies.

Compare three views at every checkpoint.

- **Authored graph** — ordered tree paths and HB Room IDs, per-Room segment, service, device and PH Space links, parent and child identities, local pending and established runs, effective configuration, geometry and metadata. Preserve explicit absence. Compare copied objects and upstream inputs.
- **Converted graph** — certification membership, neighbors, Variants, simulated Zones, device and numeric references, original HB Room map, calculated usage, grouping options, provenance and warnings. Compare normalized relations across fresh solves and exact IDs across copies within a solve.
- **Outputs** — actual HBJSON text after two round trips, target file records, PHPP write addresses and values, warnings and refusal behavior. Record intentional corrections separately. Freeze wall time, peak memory, compact and compressed size, cold solve, recompute and save/load cost on the same machine.

**Exit** — a failing reproduction for each proposed correction, captured normal behavior for unaffected paths, and agreed performance budgets. An existing green suite cannot prove the new contracts.

## 1. Correct current behavior independently of the format

| Change set | Principal source locations | Required result on current inputs |
|---|---|---|
| PHX #266 | `PHX/from_HBJSON/create_hvac.py`, `create_variant.py`, `PHX/model/hvac/collection.py` | Preserve PV identity through construction and repeated ingestion. No PV aggregation on normal import. Keep public signatures. One array on 1, 2 or 10 HB Rooms stays one. Two arrays with different choices stay two. |
| PHX #267 and #259 | Supportive and exhaust collection reductions and callers in those same files | Compute all outputs first. Detect incompatible grouping, key collisions and failures before replacing state. Keep original input intact on any failure. Preserve current merge defaults and resistance to repeated import. |
| PHX service identity and side effects | `PHX/conversion.py`, `from_HBJSON/read_HBJSON_file.py`, `create_rooms.py`, `create_variant.py`, `create_hvac.py`, mechanical and distribution collections | Validate projected keys before insertion. Separate system and child identities, track numeric IDs per Variant, leave source objects unchanged. Two sessions and a subsequent save must agree for metric and nonmetric Models. |
| Honeybee-PH copy and insertion | `honeybee_phhvac/hot_water_system.py`, `hot_water_devices.py`, `properties/room.py` in both extensions, HVAC base and child builders | A four-tap system copied onto two HB Rooms still has four taps. Independent plant yields eight. Editing a copied child cannot change the source. Check Foundation, Thermal Bridge, HVAC set and child insertions before overwrite. |
| GH output hosts | `honeybee_ph_rhino/gh_compo_io/` workers listed in [the component map](GRASSHOPPER.md#2-object-paths-and-worker-responsibilities) | Duplicate once where safe, edit the destination's own property set and isolate supplied mutable objects. Check host, child IDs, null handling and branch cardinality before and after project data and Move. |

Land corrections one at a time with v1 tests. For each one distinguish the demonstrated loss from related risks. A change to a historically wrong total requires an explicit before/after, migration note and sign-off. A fresh copier cannot infer which historical IDs belonged together.

## 2. Prove the two smallest useful changes

### 2A. Fix the subset problem without requiring v2 interchange

In `tb_add.py` track locally declared additions. In `building_segment.py` keep validated harvesting. In `honeybee_ph/properties/room.py` preserve the IDs of additions through standalone serialization, copy and transforms. One candidate stores the effective local dictionary on an isolated segment plus a separate set of pending IDs on the HB Room. Derive established membership by subtraction. An already-established same-ID addition is a no-op. Validate that pending IDs still exist and that run payloads agree. Treat conflicting direct dictionary edits as errors. Do not retain a second copy of each run.

In `honeybee_ph/properties/model.py` and `bldg_segment.py` collect a complete group before comparing segment definitions. Compare configuration and established runs independently of declared additions. Materialize a single canonical **v1** segment dictionary in writer output. Keep bare segment and standalone readers. Reuse the same group view in PHX before the first HB Room is selected for merging. Test HBPH+ and custom readers at local and complete-group boundaries. An old script reading just the first HB Room cannot discover a later addition on another branch. Provide the group accessor and migrate such reports.

**Exit** — the GH #118 reproducer and before/after, bypass, filtering, conflicting edit and partial-move tests pass in native GH and through both PHX paths. No v2 reader prerequisite for the reconciled v1 Model. Reject a standalone downgrade if pending semantics would be lost. If this approach cannot distinguish edits safely, keep rejection for ambiguous changes and revise the ownership design before proceeding.

### 2B. Pilot #75 with writes still gated

Use `honeybee_phhvac/properties/model.py` and `room.py` for Ventilation Systems, DHW and PV first. Together they test service, nested plant and a claim with many possible carriers. Prototype typed collection, legacy inline parsing, reference resolution, normalized comparisons, validation and post-load sharing. Use a small common utility in `honeybee_ph_utils` only for mechanics genuinely shared across extensions. Keep domain decisions in their own packages. No dependency from `honeybee_ph` to `honeybee_phhvac`.

Exercise proposed output only through an isolated test adapter. Honeybee calls Model and HB Room serializers separately. Demonstrate one coherent choice of format across these calls, selective exports and direct serializer use. Avoid mutable global switches in Rhino. A safe candidate for opt-in v2 is a dedicated whole-Model exporter projecting a validated snapshot, with ordinary `Model.to_dict()` continuing to write v1 during transition. Measure the cost of building an intermediate v1 dictionary if used.

**Exit** — demonstrate a meaningful payload or runtime benefit with equivalent assignments. Decide explicitly whether the additional wire change is justified. #118 may stop at 2A. #75 requires all seven categories before closure.

## 3. Complete readers, adapters and schemas before enabling writers

| Area | Files or consumers | Required work |
|---|---|---|
| Core | Both extensions' `properties/model.py` and `properties/room.py`, `honeybee_ph/bldg_segment.py`, `foundations.py`, `honeybee_energy_ph/construction/thermal_bridge.py` | Complete all seven HVAC lists and evaluate the Foundation and run projections independently. Preserve legacy constructors, copy paths and writable segment API. Support mixed legacy input and standalone HB Rooms. Wire `check_generic` and `check_all` to real host dispatch. |
| Schema | `honeybee_ph_schema/ph.py` and `ph_hvac.py` | Replace permissive placeholders with versioned shapes, concrete subtype fixtures and negative cases. Generate examples from real objects. Check referential integrity in the resolver. |
| PHX | `from_HBJSON/_certification_scope.py`, `create_project.py`, `cleanup.py`, `create_building.py`, `create_variant.py` and the entry points above | Resolve before merge and unit conversion. Preserve certified sets and all source HB Rooms. Use the effective segment runs and unique interfaces. Validate common mechanical and distribution keys. Retain recovery when no PH Spaces exist. |
| Grasshopper and HBPH+ | Component workers, `write_metr_json.py`, `write_wuif_xml.py`, validation, reports including `reporting/build_thermal_bridges.py` | Keep old constructor calls, ports and data trees. Use group queries in complete reports. Propagate subprocess failures. Check both installed and embedded scripts. Rebuild changed User Objects through the normal export process only where the façade really changes. |
| PH-Composer | Package pins, `thermal_bridge_sections.py`, `foundation_sections.py`, `mechanical_sections.py`, conformance and reports | Retain source Zone and run IDs, Foundation interfaces, single-carrier PV adapter and refusal semantics. Check saved input → HBJSON → reload → METr for multiple arrays. Keep normalized comparison. |
| PH-Navigator and OpenPH | Honeybee extraction and PHX conversion consumers | Check equal display names with different IDs, one shared system, service and tap totals, and downstream results. Resolve name-based grouping before representing it as identity-safe. |

Run the actual package resolver, GH requirements updater, installer and exporter subprocess in isolation. Record compatible ranges and import paths for each process. An open-ended minimum dependency can pull incompatible versions. Changing future pins cannot repair old installations.

## 4. Interchange and recovery gates

| Writer | Reader | Acceptance |
|---|---|---|
| Frozen v1 | Frozen v1 | Establish the historical baseline, including known defects. |
| Frozen v1 | Dual reader | Preserve valid inputs, defaults, assignments, topology and readable standalone data. Diagnose impossible or ambiguous inputs without discarding either source. |
| Dual writer in legacy mode | Frozen v1 | Generate real inline HVAC and Foundation data plus segment dictionaries. Check in a fresh old process and through target output. Refuse lossy representations. |
| Explicit v2 | Dual reader | Verify all ten collections, typed links, shared identity, two cycles and export parity. Reject wrong category, null in plural lists, dangling, conflicting, malformed, orphan and unsupported definitions. |
| Explicit v2 | Old or unknown reader | Do not send reference-only files down this path. Use verified v1 export or refuse before writing. The old reader itself may report success while losing data. |

**Distribution rule.** A connected writer may choose v2 only after verifying the receiving process supports it. For files passed independently, keep v1 as the safe default and make v2 a deliberate compatible-reader choice. A marker, filename or release note cannot protect an old HBJSON reader by itself. Do not change default Honeybee serialization until there is a separate distribution decision. Never overwrite the only copy of an original.

**Rollback drill.** Disable new writes first. Keep dual readers available for files already written. Reopen both versions, produce an explicit v1 export where representable, verify with a frozen reader and restore the previous compatible package set in a clean process. If a v2 feature cannot be represented, retain the original and report the incompatible fields. Do not strip unknown keys or silently substitute defaults.

## 5. Verification and release decision

| Layer | Required measurements and failure cases |
|---|---|
| Runtime and API | CPython 3.10 suites and repository gates, IronPython 2.7 import and native solve. No Python-3-only syntax or libraries in the GH runtime. Check direct legacy mutations and readers. |
| Geometry and lifecycle | Whole and partial move, rotate, rotate XY, reflect, scale, feet ↔ metres. Compare non-origin coordinates of every occurrence and upstream graph, host references, metadata and intended sharing after load. Include Model combination and independent open documents. |
| Legacy and malformed data | Tracked v1 corpus, synthetic all-category fixtures, missing extensions, old DHW tags, subtype dispatch, equipment migration, mixed fields, conflicting aliases, empty Model, bare Honeybee, selective exports, direct segment and standalone HB Room round trips. |
| PHX | Live and file routes, metric and nonmetric, two imports, re-save unchanged source, one/many certified segments and shading neighbors. Exercise 1, 2 and 10 references. Keep dwellings and equal/unequal MEL allocations through real merge. |
| Files and targets | Inspect WUFI XML and METr JSON device and service records, PHPP Areas/Ground writes and PPP limits. Check fRsi as well as ψL with component grouping on/off. Exercise exhaust and Supportive Device merging separately. Verify PHPP's multiple-Foundation refusal and confirm the actual WUFI limit before encoding any cap. Check target applications and workbook replay where relevant. |
| Distribution and performance | Run the [native replay](GRASSHOPPER.md#4-native-release-gate) on old and clean installations. Compare cold solve, repeated edits, duplication, memory, raw/compressed payload and conversion time. Investigate regressions even if files shrink. |

Record failures, host versions and measured differences against the frozen baseline. No release until the approved compatibility matrix passes, downstream owners can read the files, and recovery has been demonstrated. Do not suppress unrelated golden differences. Retiring the legacy segment API, changing PV inputs or implicit grouping, and changing defaults for file format or aggregation each require a separate decision.
