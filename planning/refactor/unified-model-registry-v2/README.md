# Unified Model registries and Building Segment assignments

DATE: 2026-12-20
STATUS: Requested
AUTHOR: Ed May, BLDGTYP, with Gemini and Codex
ISSUE: none (design review pending approval, related to [#75](https://github.com/PH-Tools/honeybee_ph/issues/75))

**Keep the Grasshopper workflow. Stage the data changes.** The proposal preserves existing component façades, scripts, order, list splits, tree matching and direct property reads. Shared definitions belong at the Model boundary. A resource's attachment, service area and contribution to a PH Case have different meanings.

No implementation has started. The version in the folder name describes a candidate interchange format. It does not commit the ecosystem to a coordinated major release.

## What changed in review

| Original proposal | Revised recommendation |
|---|---|
| Move every additive object to HB Room reference lists. | Keep the actual service and carrier links. Store Thermal Bridge membership once per Building Segment. Reconcile subset additions at the full-group boundary. |
| Introduce a locked shared default and remove the existing run dictionary. | Preserve existing grouping, explicit IDs, legacy dictionary writes and reads. Evaluate retirement separately. |
| Rely on stable identity after registry collection. | Repair copies, worker hosts and PHX key collisions first. Validate before overwrites and keep live conversion free of source changes. |
| Release the new writer and update consumers afterward. | Keep v1 output available. Ship readers first and prove compatibility in the actual exporter process. |
| Change PV units during the refactor. | Retain the old call and flag ambiguity. Make any new capacity input an independent change. |

## Read order

1. [Grasshopper compatibility](GRASSHOPPER.md) maps the component paths and defines a synthetic replay with expected assignments, heat loss, taps and production.
2. [PRD](PRD.md) sets the proposed ownership, copying, serialization, validation and PHX contracts for all ten collections.
3. [Review](REVIEW.md) records the critique of the original draft, linked issues and source evidence. [Experiments](EVIDENCE.md) gives the baseline, limits and reproduction probes.
4. [Plan](PLAN.md) sets the order, affected files, reader matrix, native checks and rollback drill.
5. [Status](STATUS.md) lists pending decisions and follow-ups. The revised PRD and plan supersede the original draft discussed in the review.

The public examples are synthetic. The separate production workflow trace is recorded in the local, ignored `_private/MANIFEST.md`. It contains the component-by-component observations and limits of the read-only inspection.
