# 0010 — `ModelPhProperties.apply_properties_from_dict` Requires an Aligned Host and Preflights Before Mutation

**Date:** 2026-12-31
**Status:** DECIDED
**Decider:** Ed May
**Issue:** [#299](https://github.com/PH-Tools/honeybee_ph/issues/299)

## Context

`ModelPhProperties.apply_properties_from_dict(data)` is Honeybee's extension hook for applying
`.ph` properties during `Model.from_dict(data)`, and it is also a public method that callers
and tests invoke directly on an existing `Model`.

Previously, it extracted flat property lists via `extensionutil.model_extension_dicts()` and
applied them positionally with `zip()` while mutating `self.team`, `self.host.rooms`
(including `migrate_legacy_equipment_collections`), Faces, Apertures, Doors, and Shades in
sequence:

1. **Reordered or mismatched geometry silently applied properties to the wrong host.** Swapping
   two wall dicts in `data` copied the first wall's `id_num` and `opaque_shading_factor` onto
   the second wall.
2. **Invalid input left partial mutations on the live Model.** An invalid value on a later Face
   or Room raised after `self.team`, earlier Rooms, legacy equipment migration, and earlier
   Faces had already been modified.
3. **Sibling Honeybee extensions share the ordering precondition.** `Model.from_dict(data)`
   builds geometry in dictionary order and invokes `energy`, `ph`, `ph_hvac`, and `radiance`
   extension hooks in order; all of them assume `data` matches the host Model's geometry tree
   and order.

## Decision

1. **Enforce strict hierarchical alignment before any mutation.**
   `ModelPhProperties.apply_properties_from_dict(data)` walks `self.host` and `data` in
   lockstep across every container (`rooms`, each Room's outdoor/indoor shades and `faces`,
   each Face's outdoor/indoor shades, `apertures` and their shades, `doors` and their shades,
   plus `orphaned_faces`, `orphaned_apertures`, `orphaned_doors`, and `orphaned_shades`;
   `shade_meshes` are excluded because `ShadeMesh` has no `.ph` properties). Every record must
   carry the expected Honeybee `type` and a non-empty text `identifier` matching its host
   object at that position, with matching counts. Direct in-place calls also require
   Model-wide unique identifiers per host kind (`Room`, `Face`, `Aperture`, `Door`, `Shade`)
   so same-ID objects cannot silently exchange properties across containers; fresh
   `Model.from_dict(data)` loads (tracked via a thread-local wrapper on `Model.from_dict`)
   continue to load legacy files with duplicate geometry identifiers in positional order.
   Every alignment error raises `ValueError` naming the mismatched host and directing callers
   to `Model.from_dict(data)`.
2. **Preflight-validate and stage all updates before committing.**
   Model-level definitions (`load_properties_from_dict`, Building Segments, Thermal Bridges,
   Foundations) and all sub-object `.ph` payloads (Rooms, Faces, Apertures, Doors, Shades) are
   parsed and validated off the live host before `self.team`, `migrate_legacy_equipment_collections`,
   or any sub-object property is written. Blank (`None`) Face and Shade dicts use a zero-allocation
   fast path and reset in place on commit. Existing `.properties.ph` instances are updated in
   place so held references observe the new values; `RoomPhProperties.apply_properties_from_dict`
   also validates before mutating and replaces `_spaces` cleanly instead of appending duplicates.
3. **Use `Model.from_dict(data)` whenever geometry or object order differs.**
   Remapping reordered records for `.ph` alone would diverge from `energy`, `radiance`, and
   `ph_hvac` and hide geometry/topology drift between `data` and the live `Model`.

## Rationale

- Prevents silent cross-host corruption and partial-failure state leaks without inventing a
  divergent remapping contract that other Honeybee extensions do not support.
- Single-pass lockstep traversal replaces separate `extensionutil` + `host.faces/apertures/doors/shades`
  walks, keeping overhead low (~20 ms on a 500-room / 3,000-face / 1,000-aperture / 500-shade model).
- Preserves normal `Model.from_dict` loading, v1/v2 compatibility, legacy blank-property resets,
  and shared read-only Building Segment, Thermal Bridge, and Foundation links.

## What would reopen this

- A genuine need to patch `.ph` properties from an external dictionary whose geometry order
  differs from a live `Model` without rebuilding the `Model` via `Model.from_dict(data)`
  (which would merit a separate explicit patch API rather than relaxing Honeybee's
  deserialization hook).
