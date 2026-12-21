# 03 · Foundations

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 03 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 03 GitHub issue, link the umbrella, phase 02 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #182](https://github.com/PH-Tools/honeybee_ph/issues/182) and [HB #186](https://github.com/PH-Tools/honeybee_ph/issues/186) document Foundation metadata aliasing on duplicate and deserialization respectively. [GH #82](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/82) illustrates a related loss of explicit zero at creation. Check zero against absence before blaming the reader.

**Goal.** A Foundation represents a ground interface. It may derive from several floor surfaces while traveling on a single HB Room. Preserve the supplying links independently of the geometry inputs.

## Follow the interface

Floor and edge inputs → Foundation subtype builder → Add Foundations → `Room.properties.ph` → Model definitions and references → PHX building data → ground-contact records.

- **Honeybee-PH.** Trace `honeybee_ph/foundations.py`, `PhFoundationFactory`, `ph_foundations` and `add_foundation` in `properties/room.py`. Validate the key before dictionary insertion. Preserve factory tags, subtype-specific footprint, exposed perimeter, insulation, edges and numeric zero. Treat missing legacy `ph_foundations` as the historical empty case. Restore links without broadcasting them. Define which inputs are geometry, absolute lengths, derived quantities or thermal properties before moving or scaling.
- **Grasshopper.** Inspect `foundations_create.py` and `foundations_add.py`. Retain floor selection, geometric computation, subtype options and list matching. Verify a bypass does not gain a Foundation. Carry TB membership and segment configuration unchanged. Migrate direct list edits to supported assignment operations with warnings where behavior changes.
- **PHX.** Test the Foundation builder and `create_variant.add_PhxPhBuildingData_from_hb_room` using every retained source Room. Preserve one record per unique interface in the applicable building. Check downstream record keys and geometry. Inspect `PHX/PHPP/phpp_app.py` for the multiple-Foundation refusal and the actual WUFI/METr adapters before adopting limits. An unused warning string does not enforce a limit.

## Prove it

1. Apply one slab to A only, then reference it from A+B. Both give one contribution. Removing the final carrier removes it. Two physically separate identical slabs stay two upstream of a target restriction. Conflicting areas under one ID fail in either input order.
2. Run the supported subtype matrix including basement and slab configurations. Compare area, perimeter, insulation and actual target values after unit conversion, duplication and both serialization paths. Translation preserves area and perimeter. For scale, document which values should be recomputed from geometry.
3. Copy an entire ground interface versus an upper floor referencing it. Decide when to mint a physical interface ID. Do not silently create another slab for a label-only prefix. Verify two certified claims fail without an explicit disposition.
4. Exercise one and multiple interfaces at the final adapters. If a target cannot represent them, report the affected Variant and interface IDs before writing. Preserve existing files and quantities.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Ventilation Systems](04-ventilation.md).
