# 0010 — Model `apply_properties_from_dict` Requires an Aligned Host and Preflights Before Mutation

**Date:** 2026-12-31
**Status:** DECIDED
**Decider:** Ed May
**Issues:** [#299](https://github.com/PH-Tools/honeybee_ph/issues/299), [#302](https://github.com/PH-Tools/honeybee_ph/issues/302)

## Context

`ModelPhProperties.apply_properties_from_dict(data)` and
`ModelPhHvacProperties.apply_properties_from_dict(data)` are Honeybee's extension hooks for
applying `.ph` and `.ph_hvac` properties during `Model.from_dict(data)`, and both are also
public methods that callers and tests invoke directly on an existing `Model`.

Previously, both extracted flat property lists via `extensionutil.model_extension_dicts()` and
applied them positionally with `zip()` while mutating `self.team`, `self.host.rooms`
(including `migrate_legacy_equipment_collections` and shared HVAC assignments), Faces,
Apertures, Doors, and Shades in sequence:

1. **Reordered or mismatched geometry silently applied properties to the wrong host.** Swapping
   two wall dicts in `data` copied the first wall's `id_num` and `opaque_shading_factor` onto
   the second wall; swapping two Room dicts silently transferred shared `.ph_hvac` systems
   between Rooms.
2. **Invalid input left partial mutations on the live Model.** An invalid value on a later Face
   or Room raised after `self.team`, earlier Rooms, legacy equipment migration, earlier HVAC
   assignments, and earlier Faces had already been modified.
3. **Sibling Honeybee extensions share the ordering precondition.** `Model.from_dict(data)`
   builds geometry in dictionary order and invokes `energy`, `ph`, `ph_hvac`, and `radiance`
   extension hooks in order; all of them assume `data` matches the host Model's geometry tree
   and order.

## Decision

1. **Enforce strict hierarchical alignment before any mutation.**
   Both `ModelPhProperties.apply_properties_from_dict(data)` and
   `ModelPhHvacProperties.apply_properties_from_dict(data)` share the lockstep traversal helper
   (`_collect_aligned_extension_dicts`) across every container (`rooms`, each Room's
   outdoor/indoor shades and `faces`, each Face's outdoor/indoor shades, `apertures` and their
   shades, `doors` and their shades, plus `orphaned_faces`, `orphaned_apertures`,
   `orphaned_doors`, and `orphaned_shades`; `shade_meshes` are excluded because `ShadeMesh` has
   neither `.ph` nor `.ph_hvac` properties). Every record must carry the expected Honeybee `type`
   and a non-empty text `identifier` matching its host object at that position, with matching
   counts. Direct in-place calls also require Model-wide unique identifiers per host kind
   (`Room`, `Face`, `Aperture`, `Door`, `Shade`) so same-ID objects cannot silently exchange
   properties across containers; fresh `Model.from_dict(data)` loads (tracked via a thread-local
   wrapper on `Model.from_dict`) continue to load legacy files with duplicate geometry
   identifiers in positional order. Every alignment error raises `ValueError` naming the
   mismatched host and directing callers to `Model.from_dict(data)`.
2. **Preflight-validate and stage all updates before committing.**
   - In `.ph`: Model-level definitions (`load_properties_from_dict`, Building Segments, Thermal
     Bridges, Foundations) and all sub-object `.ph` payloads (Rooms, Faces, Apertures, Doors,
     Shades) are parsed and validated off the live host before `self.team`,
     `migrate_legacy_equipment_collections`, or any sub-object property is written. Blank
     (`None`) Face and Shade dicts use a zero-allocation fast path and reset in place on commit.
     Existing `.properties.ph` instances are updated in place so held references observe the new
     values; `RoomPhProperties.apply_properties_from_dict` also validates before mutating and
     replaces `_spaces` cleanly instead of appending duplicates.
   - In `.ph_hvac`: Model-level shared systems (`load_room_systems_from_dict` across all seven
     `SHARED_SYSTEM_CATEGORIES`) and all sub-object `.ph_hvac` payloads (Rooms, Faces,
     Apertures, Doors, Shades) are parsed and validated off the live host before any Room or
     sub-object is mutated or lazily initialized. Existing `.properties.ph_hvac` instances are
     updated in place (preserving shared read-only system object identity across Rooms), Rooms
     whose `ph_hvac` dict is omitted (`None`) clear stale systems in place without lazy
     allocation, and `RoomPhHvacProperties.apply_properties_from_dict` validates all inputs
     atomically before mutating `self`.
3. **Use `Model.from_dict(data)` whenever geometry or object order differs.**
   Remapping reordered records for `.ph` or `.ph_hvac` alone would diverge from `energy` and
   `radiance` and hide geometry/topology drift between `data` and the live `Model`.

## Rationale

- Prevents silent cross-host corruption and partial-failure state leaks across both `.ph` and
  `.ph_hvac` without inventing a divergent remapping contract that other Honeybee extensions do
  not support.
- Single-pass lockstep traversal replaces separate `extensionutil` + `host.faces/apertures/doors/shades`
  walks, keeping overhead low (~20 ms on a 500-room / 3,000-face / 1,000-aperture / 500-shade model).
- Preserves normal `Model.from_dict` loading, v1/v2 compatibility, legacy blank-property resets,
  and shared read-only Building Segment, Thermal Bridge, Foundation, and HVAC system links.

## What would reopen this

- A genuine need to patch `.ph` or `.ph_hvac` properties from an external dictionary whose
  geometry order differs from a live `Model` without rebuilding the `Model` via
  `Model.from_dict(data)` (which would merit a separate explicit patch API rather than relaxing
  Honeybee's deserialization hook).
