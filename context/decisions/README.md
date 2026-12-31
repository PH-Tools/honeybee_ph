# Decision Records

Numbered, dated records of significant design/architecture decisions for
honeybee-ph — especially decisions **not** to do something, so future
investigations start from the prior research instead of from scratch.

Format: `NNNN-short-kebab-title.md` with Date / Status / Decider / Context /
Decision / Rationale / What-would-reopen-this. Link to any supporting
research (e.g. `planning/refactor/`).

| # | Decision | Status |
|---|---|---|
| [0001](0001-no-multiple-ventilation-systems-per-room.md) | Do NOT add multiple ventilation systems per room (WUFI-Passive supports only one ventilator per space) | Decided 2026-07-14 |
| [0002](0002-dwelling-identity-not-room-zone.md) | Dwelling identity lives on `PhDwellings`, NOT on `Room.zone` (which honeybee-energy reads as an E+ thermal-zone instruction) | Decided 2026-07-21 |
| [0003](0003-psi-install-is-aperture-instance-data.md) | Psi-install is aperture-instance data resolved from named Install Types — never a reason to duplicate a window construction | Decided 2026-08-12 |
| [0004](0004-no-bundled-licensed-climate-data.md) | Do not bundle licensed PHI/Phius climate datasets; convert user-supplied EPW data as explicitly preliminary instead | Decided 2026-08-14 |
| [0005](0005-repository-coverage-floor-is-75-percent.md) | Enforce a truthful 75% repository-wide coverage floor while retaining focused contract tests for new behavior | Decided 2026-08-14 |
| [0006](0006-explicit-ventilation-system-states.md) | Use explicit ventilation-system states and selected equipment; do not invent nominal HRV performance or ducts | Decided 2026-08-14 |
| [0007](0007-reference-quantity-is-equipment-type-data.md) | `reference_quantity` is equipment-type data: every `PhEquipment` subclass declares its own `DEFAULT_REFERENCE_QUANTITY`, never inherits one | Decided 2026-08-25 |
| [0008](0008-ph-equipment-duplicate-preserves-identifier.md) | `PhEquipment.duplicate()` preserves the identifier and the default factories return copies: the shared identity is load-bearing for the PHX export, the shared mutable state was the bug | Decided 2026-08-25 |
| [0009](0009-legacy-equipment-collection-migrates-on-load.md) | Legacy `ElectricEquipmentPhProperties.equipment_collection` migrates onto Process loads from the `ph` Model and Room load hooks; `to_dict()` stops writing it | Decided 2026-09-12 |
| [0010](0010-model-apply-properties-requires-aligned-host.md) | `ModelPhProperties` and `ModelPhHvacProperties` `apply_properties_from_dict` require an aligned host (matching hierarchy, order, and unique identifiers) and preflight-validate all updates before mutating; use `Model.from_dict(data)` when geometry or ordering differs | Decided 2026-12-31 |
