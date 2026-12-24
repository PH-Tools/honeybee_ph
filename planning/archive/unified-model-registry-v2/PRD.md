# Proposed contract for Model registries and Building Segment assignments

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Ed May, BLDGTYP, with Gemini and Codex
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related)

**Target contract.** Keep the existing Grasshopper interface. Share definitions at the Model boundary. Preserve three different facts for each resource — what it is, where it was attached and which PH Case or PH Spaces use it. Treat changes to implicit Building Segments, PV units and target aggregation defaults as separate decisions. The [pilot](PROTOTYPE.md) demonstrates Thermal Bridges. The other categories are planned.

## 1. Why change the design

Grasshopper manipulates HB Rooms long before a Honeybee Model exists. The same system can arrive as one object, independent copies with the same ID or a single attachment on a bypassed list branch. PHX must recover the physical quantity and service relationships after certification partitioning and HB Room merging. A Model-wide unique list alone loses that information.

The [baseline experiments](EVIDENCE.md) change the scope of the original proposal.

- Seven shared HVAC categories on 100 synthetic HB Rooms fell from 316,411 to 52,842 bytes in a reference-based JSON projection. The same strategy for 1,000 Thermal Bridges grew from 345,911 to 4,209,421 bytes. Store each distinct membership once and link each assigned HB Room to it.
- Copying a shared Hot Water System turned four tap points into eight in PHX. A heater and Ventilation System with the same text ID collided downstream. Repair identity and destination keys before relying on collection.
- A current reader accepted proposed reference fields and returned zero of all nine resource types. A reader rollout must precede interchange. A version field cannot change installed readers.
- An HB Room carrying a run can be removed **after** Bldg Segment today without losing the run. A purely Room-owned replacement would regress that behavior. Conversely, editing just one segment copy after grouping can prevent saving the entire Model.

The [review](REVIEW.md) records source paths, alternatives and issue findings. [Grasshopper acceptance](GRASSHOPPER.md) sets the compatibility requirements. [PLAN.md](PLAN.md) sequences end-to-end entity changes across three feature branches.

## 2. A derived view of the existing graph

**Authoring.** Keep `Room.properties.ph`, `Room.properties.ph_hvac` and their resolved objects usable without a Model. The GH input graph belongs to the upstream component. A worker edits only the returned objects. No process-wide cache, global mutable default, required validation component or new wire. Keep `honeybee_ph` independent of `honeybee_phhvac`.

**Collection.** At save, validation or conversion, walk the actual HB Rooms. Build one temporary index per extension with definitions by category and ID, assignments by HB Room ID, original order and segment membership. Include source paths for diagnostics. Collect the actual Room assignments, including overlapping sets. Rebuild from current input on each operation. Do not persist a second mutable index on the Model or retain a previous Grasshopper solve. Both HBJSON and live PHX must use the same interpretation.

**Public access.** Offer computed Model properties named for the lists below, plus an ordered `rooms_by_bldg_segment()` view and a query for effective runs of a complete group. Expose the segment, ordered source HB Rooms and original assignments before merge. Use the host's first-seen order for cases. A list of definitions cannot substitute for this query. An isolated HB Room can report only local attachments and segment data it actually has.

**Ownership.** A carrier is an HB Room on which an object travels. A service link identifies a served HB Room or PH Space. An accounting scope determines which Variant or simulated Zone receives a quantity. One carrier can represent central plant. Ten carriers of one array still mean one array. Two equal-spec arrays with different IDs mean two arrays.

## 3. Ten collections, with different assignment rules

In the proposed abridged format the first three lists belong to `Model.properties.ph`, the remaining seven to `Model.properties.ph_hvac`. Each list contains the existing concrete definitions. The reference column is on the corresponding HB Room extension. The additional `thermal_bridge_collections` membership table is part of `Model.properties.ph`. Cardinality is per owner.

| Definition list | Reference and count | Meaning and invariant |
|---|---|---|
| `bldg_segments` | `ph_bldg_segment_id` · 1 in a normal current PH Room | Membership and configuration. Preserve explicit IDs, Site, PHI and Phius Certification, `is_certified`, factors, setpoints, levels, dwelling count, summer ventilation, exposure, materials and mechanical room conditions. |
| `thermal_bridges` | `thermal_bridge_collection_id` · 0..1 | Each `thermal_bridge_collections` record lists 1..N `thermal_bridge_ids`. Deduplicate physical runs across memberships. Preserve run geometry, group, ψ, fRsi, interior-pipe flag and quantity. Never expand to a list on every HB Room. |
| `foundations` | `ph_foundation_ids` · 0..N | Preserve the originating interface and HB Room links. Unique interfaces contribute to the segment once. Retain subtype, footprint, perimeter, insulation and edge inputs. |
| `ventilation_systems` | `ventilation_system_id` · 0..1 | Service for the host's PH Spaces. A Ventilation System has its own identity distinct from a selected Ventilator and Duct Elements. Preserve unassigned, zero-duct and zero-PH-Space cases. |
| `heating_systems` | `heating_system_ids` · 0..N | Preserve actual links, energy carrier, efficiencies and percent coverage once per system in scope. |
| `heat_pump_systems` | `heat_pump_system_ids` · 0..N | Preserve annual and rated monthly systems, performance points, heating and cooling coverage and each Cooling Params mode. Do not silently substitute unsupported subtypes. |
| `hot_water_systems` | `hot_water_system_id` · 0..1 | System identity governs taps. Preserve independent tank, heater, Trunk, Branch, fixture, recirculation, multiplier and piping-method state. Keep Honeybee-Energy SHW behavior separate. |
| `exhaust_vent_devices` | `exhaust_vent_device_ids` · 0..N | Preserve local attachment, target Zone eligibility, subtype, quantity, flow and use. Independent of fresh-air system assignment. |
| `supportive_devices` | `supportive_device_ids` · 0..N | Preserve assignment, subtype, quantity, power, hours and heat gains for each distinct device. |
| `renewable_devices` | `renewable_device_ids` · 0..N | Preserve exactly the supplied carriers. Derive one claim per array within a segment. Preserve annual production, size, utilization and the three method choices including absence. |

Keep Project Team data on the Model. Keep PH Spaces and heat capacity fields on the HB Room. Continue existing extension handling of ID Numbers. Do not invent new mandatory fields on legacy records.

### Lifecycle of segment data and sparse assignments

1. **Before Bldg Segment**, a new run travels with the edited HB Room. Preserve local access. The worker receiving one branch cannot alter siblings or recover an input discarded upstream.
2. **At Bldg Segment**, validate and gather the unique runs. Assign one shared protected collection to all outgoing HB Rooms. Segment configuration has its own independent ID. Keeping any member preserves the gathered runs.
3. **After Bldg Segment**, adding to a subset creates new membership on just those outputs. Reuse unchanged runs and the original membership on bypass branches. Equal additions are idempotent. Dropping the last carrier removes an addition. Gather again only when that is the intended operation.
4. **On save or conversion**, derive the scoped union and retain the actual links. Neither saving nor v2 reloading broadcasts a local addition. A v1-only dictionary cannot represent that distinction. Test filtering after reload and report any downgrade limitation.
5. **For Foundations, DHW, devices and PV**, keep the supplied links through split, rejoin and reload. Count physical resources from the complete retained group. Do not spread a sparse attachment to every HB Room. Removing its last carrier removes that input. A segment-native producer may keep its current single PV carrier until an explicit segment attachment API can preserve that meaning independently. No automatic conversion to all-Room assignments.
6. **When changing scope**, distinguish detaching a link from deleting a physical item. Reassigning only some members with established runs, or retaining one array in multiple certified groups, counts in full in each certified group, with a warning ([sharing rule](STATUS.md#sharing-rule), 2026-12-22). A whole group can move together. A worker with no view of the missing branch cannot infer intent. If separate exports have no common input, cross-file detection is outside this contract.

### Default grouping stays separate

The domain requires membership. Preserve per-HB-Room initialization, explicit IDs and historical fallbacks. Ten implicit segments can yield ten Variants today. Silent regrouping changes certification, shading and results. Resolve a missing historical field through the documented legacy path or report a broken link. Never infer membership from a display name, geometry or the first segment found.

## 4. Identity, copies and transforms

- Canonical definition key = (extension, category, nonempty string identifier). Normalize UUID objects to their ordinary string form before indexing and JSON encoding. Preserve arbitrary valid historical strings. Detect mismatches between dictionary key and payload. No renaming by cleaning, case folding, display name or order.
- Check incoming candidates **before** set insertion, key assignment, grouping, conversion or relinking can hide a conflict. Compare durable fields after concrete migration and unit normalization, including subtype, geometry, selected children and metadata. Document any exclusions per type, particularly exporter-assigned ID Numbers. Equal definitions resolve together. Different definitions under one key fail with both source paths and differing fields. Preserve two IDs with identical values. Never mutate a hashed identifier in place.
- Copying the same item through a worker, `duplicate()`, project data or unit conversion preserves its ID and owned child IDs. Isolate mutable children and metadata from the source. The destination property set's host is the returned HB Room. Inside a loaded Model, equivalent references resolve to one canonical instance. On a branch use isolated copies before editing. Intentional creation of another physical item needs a fresh ID and new IDs for separately owned children. Preserve deliberately shared plant links.
- Whole-Model move, rotate, rotate XY, reflect, scale and unit conversion must transform each resulting coordinate once. Allow independent moved copies and relink equal results in the destination after validation. Cover runs, ducts, piping, fixtures and PH Spaces. A partial move yielding conflicting geometry for one ID must report the conflict when reunited. Never pick the first transformed copy, mutate a bypass branch or promise that every transient object is shared.

## 5. Proposed wire format and compatibility

**Entry points.** `Model.to_dict()` invokes Model extension serializers without an abridged argument and serializes HB Rooms abridged. It takes no `abridged` switch. Use JSON text between that call and `Model.from_dict()`. Test standalone `Room.to_dict(False)` → `Room.from_dict()` and direct extension methods separately. A detached abridged HB Room needs a supplied resolver.

**Format, settled 2026-12-22** ([#227](https://github.com/PH-Tools/honeybee_ph/issues/227)). The pilot uses `thermal_bridge_registry_version: 1` with two storage modes. That number describes prototype metadata, independently of package versions and the proposed final format. Keep pilot fixtures readable through an explicit migration or retain a tested conversion path. Use integer `format_version: 2` on each participating Model extension. Absence of `format_version` denotes legacy output. During migration accept mixed fields only under known rules below. Reject unknown versions and unmarked new reference fields in a strict reader. Test that omission of an extension via `included_prop` leaves no dangling references. A selected HVAC-only interchange lacks PH segmentation evidence and cannot establish case accounting. Retain the existing bare-Honeybee import path.

**Projection illustrating only new fields and existing tags**, omitting geometry, complete definitions, unrelated properties and empty Model lists. This is not a loadable fixture. Generate normative examples with the candidate serializers and schema.

```json
{
  "properties": {
    "ph": {
      "type": "ModelPhProperties", "format_version": 2,
      "building_segments": [{"identifier": "S"}],
      "thermal_bridge_collections": [{"identifier": "T", "thermal_bridge_ids": ["R"]}],
      "thermal_bridges": [{"identifier": "R"}],
      "foundations": [{"identifier": "F"}]
    },
    "ph_hvac": {
      "type": "ModelPhHvacProperties", "format_version": 2,
      "ventilation_systems": [{"identifier": "V"}],
      "renewable_devices": [{"identifier": "P"}]
    }
  },
  "rooms": [{
    "identifier": "A",
    "properties": {
      "ph": {
        "type": "RoomPhPropertiesAbridged",
        "ph_bldg_segment_id": "S", "thermal_bridge_collection_id": "T",
        "ph_foundation_ids": ["F"]
      },
      "ph_hvac": {
        "type": "RoomPhHvacPropertiesAbridged",
        "ventilation_system_id": "V", "hot_water_system_id": null,
        "heating_system_ids": [], "heat_pump_system_ids": [],
        "exhaust_vent_device_ids": [], "supportive_device_ids": [],
        "renewable_device_ids": ["P"]
      }
    }
  }]
}
```

Canonical writes include all lists for an included extension, `[]` for empty collections and `null` for empty optional singletons. Definition lists keep first-use order over the HB Rooms. Thermal Bridges are an unordered collection, so their definitions, their collections and all unordered references are sorted by string ID (reconciled 2026-12-21, Thermal Bridges stated 2026-12-22: this sentence asked for sorted definitions too, but first-use order is just as repeatable and does not reshuffle a file when a component mints a new identifier). Keep meaningful child order, HB Room order, case order and GH data paths. Do not promise byte-stable complete HBJSON. Preserve actual concrete serializer fields such as `_group_type` and `foundation_type_value`. Keep both historical DHW tags (`PhHvacHotWaterSystemAbridged` and `PhHvacHotWaterSystemPh`) readable and emit full topology for Model definitions.

**Load in two passes.**

1. Inspect Model and HB Room payloads before any overwrite. Build typed candidates from registries, inline HVAC objects, `ph_foundations`, legacy `bldg_segments[*].thermal_bridges` and embedded `ph_bldg_segment`. Handle absent or null extensions per HB Room without shifting its index. Preserve existing equipment migration and Face, Aperture and Door passes. Validate equal legacy repeats. Reject duplicate entries within a canonical list, corrupt keys, unknown subtypes or incompatible definitions.
2. Resolve each link against its category. Where a new key is absent, migrate its legacy field if supplied. Explicit `[]` or `null` never resurrects legacy data. Require both forms to agree if both exist. Reject malformed, duplicate, wrong-kind and dangling references. Reject unreferenced v2 definitions until a separate library contract exists. Never invent a lost #73 definition. Restore protected shared runs, collection membership and original HB Room links. Treat an old segment dictionary as a segment-wide assignment only when there is no more precise membership data. In compatibility files, resolve the indicated runs first and exclude them from the residual legacy set. Report both sides of ambiguous historical conflicts for repair without overwriting the original.

**Standalone and legacy.** Keep unabridged HB Rooms self-contained with embedded segment, local membership, inline Foundations and full HVAC topology. Preserve standalone v1 segment parsing and warn on deprecated access. An isolated abridged Room is a fragment. The parent Model resolves it. Refuse standalone reference-only exports in controlled tools. Test both HB Dump Objects settings. The prototype's compatibility projection gives old readers the union in each relevant segment. An old reader cannot preserve which Room had an extra run. Keep original v2 files and refuse an exact downgrade when it would lose information.

## 6. Validation and PHX conversion

| Boundary | Required response |
|---|---|
| Construction, load, collection, save | Corrupt identity, conflicting configuration, invalid links and irreconcilable membership fail before destructive updates. Promote the diagnostic through wrapped Honeybee errors. |
| Model validation | Implement [all three extension callbacks](VALIDATION.md). Test standard and detailed results and HB Validate Model. Include category, ID, HB Rooms, segment, field and remedy. A structurally valid work in progress with unresolved accounting may save. |
| Both PHX entry points | Validate the source before lossy copying, unit conversion or merge, then check target keys and accounting in the resolved scope. Block unresolved claims even if a user skips validation. No partial result or stale success path. |
| Target adapters | Check supported subtypes, units, group compatibility and actual target limits. Reject unsupported loss or require an explicit documented mapping. |

Use `CertificationScope` to retain all groups for geometry and neighbors and create Variants only for certified groups. A non-certified neighbor cannot get a second credit. Report suspect cross-links even there. An item may span certified cases, and each counts it in full with a warning ([sharing rule](STATUS.md#sharing-rule), 2026-12-22). Do not divide evenly or allocate by carrier count. Keep original HB Rooms and `_source_hb_rooms`, including those without PH Spaces.

1. **Resolve unique inputs per applicable scope.** Deduplicate by typed source identity without arithmetic. Validate each destination's actual dictionary keys, including the common mechanical namespace, child tanks, heaters, Duct Elements, Trunks and recirculation. Preserve one-to-one IDs. For composites record the system and selected device IDs separately. For one-to-many mappings retain parent and child IDs. Build a per-Variant lookup for numeric IDs and bind every served PH Space to its Ventilation System. Keep the source graph unchanged.
2. **Apply target rules.** Preserve existing merge options and defaults until reviewed independently. PV arrays remain separate. Do not average utilization factors. For Supportive Devices and Exhaust Ventilators, distinguish repeat references from combining distinct devices. Define compatible subtype, operating conditions, gains, power, quantity, flow and runtime. Recompute from unique inputs, validate all resulting keys, then replace atomically. A failed reduction must leave the original collection intact. Importing twice must give the same result.
3. **Check final outputs.** Component grouping is independent of device merging. Preserve fRsi differences even when ψL agrees. Check actual target records, selected PHPP cells and truncation risks. A successful conversion is insufficient evidence of equivalent results.

## 7. Adjacent contracts and limits

Keep [Dwelling identity](../../../context/decisions/0002-dwelling-identity-not-room-zone.md), People, Process, lighting and [PhEquipment allocation](../../../context/decisions/0008-ph-equipment-duplicate-preserves-identifier.md) unchanged. Verify through real certification partition and merge. Per-HB-Room allocations remain additive. Do not reuse physical device deduplication for loads. Preserve the two extension boundaries and IronPython 2.7 compatibility. No new assembly component, automatic PV sizing conversion, cross-document identity service, new unsupported equipment subtype or public release follows from this proposal.

## 8. Acceptance

For fixed physical inputs, assignment and certification scope, copy history, reference multiplicity and list order preserve quantities and service. Removing the last assignment or adding another physical occurrence must remain observable. The [decision ledger](STATUS.md) tracks unresolved release conditions. Apply the [migration and release contract](RELEASE.md) to each phase.
