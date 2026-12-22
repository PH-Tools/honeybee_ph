# Planning Status

Master index of active planning work in honeybee-ph. Update the table when a unit of work is added, changes status, or is folded back into `context/`.

_Last updated: 2026-12-20_

## Active / current work

| Item | Kind | Status | Issue | Pointer |
|------|------|--------|-------|---------|
| Shared collections and Model registries v2 | Refactor (three repositories) | **In progress** · Phases 00 to 10 implemented on the integration branches, nothing on `main`. Next is 11, the integrated candidate. One coordinated release. | [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) · [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) · [PHX #266](https://github.com/PH-Tools/PHX/issues/266) | [Start here](refactor/unified-model-registry-v2/README.md) · [Tracker](refactor/unified-model-registry-v2/STATUS.md) · [Issue trail](refactor/unified-model-registry-v2/ISSUES.md) |
| Hot water piping calculation method | Feature (cross-repo, **primary**; companions [PHX#188](https://github.com/PH-Tools/PHX/issues/188), [honeybee_grasshopper_ph#106](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/106)) | **Complete** ([#138](https://github.com/PH-Tools/honeybee_ph/pull/138), released as 1.33.69). The owed Codex review of the post-cap fix `e05e8e7` ran 2026-12-05: string codes such as `"+0"` bypassed the enum range check and fractional strings rounded to whole numbers; both fixed on `fix/hw-piping-method-int-parsing` — new `honeybee_phhvac/hot_water_piping_method.py`: `PhHwPipingMethodIndividualPipes` (1), `PhHwPipingMethodSimplifiedCalculator` (2), `PhHwPipingMethodCalculator` (`basis` `unit` 3 / `floor` 4), `PhHwPipingMethodBuilder.from_dict` / `from_calc_method`. `PhHotWaterSystem.piping_method` (default `None`; HBJSON key `piping_method` omitted when `None`). Enum fields written by value: `pipe_material` `"2-COPPER_L"`, `fixture_effectiveness` `"1-STANDARD_FLOW"`/`"2-LOW_FLOW"`/`"3-USER_DEFINED"`, `units_or_floors` `"1-PH_CASE"`/`"2-USER_DEFINED"` | [#135](https://github.com/PH-Tools/honeybee_ph/issues/135) | issue only |
| Clothes-dryer type 7 (METr heat pump) | Feature (cross-repo; packet owned by PHX) | **Complete** (packet archived 2026-10-24) ([#136](https://github.com/PH-Tools/honeybee_ph/pull/136), 2026-10-24; releases as 1.33.68) — stage 3: `"7-HEAT PUMP DRYER"` appended to `PhClothesDryerType.allowed`, existing six unchanged; tests: type-7 round-trip, `"5-ELECTRIC EXHAUST AIR DRYER"` still loads as 5 | [PHX#160](https://github.com/PH-Tools/PHX/issues/160) | `PHX/planning/archive/dryer-type-metr.md` |
| Decouple "Dwelling" from `Room.zone` | Refactor (cross-repo, **primary**) | **Released** in v1.33.30 — downstream install/PHX status remains in companion docs | [#112](https://github.com/PH-Tools/honeybee_ph/issues/112) | [`refactor/dwelling-zone-decoupling.md`](refactor/dwelling-zone-decoupling.md) → [decision 0002](../context/decisions/0002-dwelling-identity-not-room-zone.md) |
| Mechanical cooling flag (`Verification!N30`) | Feature (cross-repo, **primary**; filed from PHX) | **Requested** — not started here; see the Cross-repo section below | [#110](https://github.com/PH-Tools/honeybee_ph/issues/110) | `PHX/planning/bug-fix/phpp-writer-input-gaps/06-verification-mechanical-cooling.md` |
| Foundation shape for PHPP 10.x `Ground` | Feature (cross-repo, **primary**; filed from PHX) | **Scoped** — gap table and required fields in the PHX packet; blocks PHX [#104](https://github.com/PH-Tools/PHX/issues/104) and OpenPH foundations | [#111](https://github.com/PH-Tools/honeybee_ph/issues/111) | `PHX/planning/features/foundation-phpp10-shape/PRD.md` §4, §6 |

## Recommended execution order

Two cross-repo items were filed from PHX/OpenPH on 2026-08-15 with honeybee-ph as
**primary** (see *Cross-repo work*): the `SetPoints.mechanical_cooling` flag is a
one-field change and can go first; the PHPP-10 foundation-shape fields are the larger
one and gate PHX's `Ground` writer and OpenPH's foundation objects.

## Completed / archived work

| Item | Kind | Status | Pointer |
|------|------|--------|---------|
| `PhEquipment` defaulted `quantity` to 0 | Bug fix (data model; companion [PHX#153](https://github.com/PH-Tools/PHX/issues/153)) | **Complete** — [#129](https://github.com/PH-Tools/honeybee_ph/issues/129). Bare constructors now give `quantity = 1`; the three custom classes' `annual_energy_kWh()` returns `energy_demand * quantity` (`energy_demand` is per unit). `from_dict` unchanged, so legacy HBJSON keeps its stored 0; PHX#153 normalizes that on read. 1,105 tests pass at 81% coverage; PHX's 1,468 pass against the change | issue only |
| Retire `ElectricEquipmentPhProperties.equipment_collection` | Deprecation (cross-repo, **primary**) | **Complete** — closed [#79](https://github.com/PH-Tools/honeybee_ph/issues/79) 2026-09-12. Step 1 (load-time migration) released in v1.33.65 ([#124](https://github.com/PH-Tools/honeybee_ph/pull/124)); PHX dropped its reads in 1.56.108 ([PHX#124](https://github.com/PH-Tools/PHX/issues/124)); step 3 (attribute removed) released in v1.33.66 ([#126](https://github.com/PH-Tools/honeybee_ph/pull/126)). Rhino check passed: the legacy fixture loaded through HB Load Objects with all 12 devices on Process loads and no `equipment_collection` on export. GH component deletion ([honeybee_grasshopper_ph#84](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/84)) ships with the next GH release | [decision 0009](../context/decisions/0009-legacy-equipment-collection-migrates-on-load.md) |
| ISO 6946 mean-of-limits U-value for opaque constructions | Feature (filed from PH-Navigator SketchUp) | **Complete** — archived 2026-09-10. #116 as filed could not be built: a single layer's two ISO 6946 limits are the same number, so the calculation shipped on the construction instead. Merged in [#117](https://github.com/PH-Tools/honeybee_ph/pull/117) | [`archive/iso-6946-mean-of-limits/`](archive/iso-6946-mean-of-limits/STATUS.md) |
| Multiple ventilation systems per room | Refactor (investigated, declined) | **Archived 2026-08-27** — decided NOT to implement; closed as not-planned in [#113](https://github.com/PH-Tools/honeybee_ph/issues/113) | [`archive/multiple-ventilation-systems.md`](archive/multiple-ventilation-systems.md) → [decision 0001](../context/decisions/0001-no-multiple-ventilation-systems-per-room.md) |
| `phius_default()` handed out a shared mutable singleton | Bug fix (data model) | **Complete** — `PhEquipment.duplicate()` added, identifier-preserving on purpose; the default factories now return copies of a cached prototype. 1,050 tests pass at 81% coverage, and PHX's 1,076 pass against the change. The room-count invariant (N = 1, 2, 10) is now asserted in both repos — it was held up by nothing before | [`archive/phius-default-shared-singleton/`](archive/phius-default-shared-singleton/README.md) → [decision 0008](../context/decisions/0008-ph-equipment-duplicate-preserves-identifier.md) |
| `PhEquipment.__init__` gave every type the same `reference_quantity` | Bug fix (data model) | **Complete** — all 17 subclasses now declare `DEFAULT_REFERENCE_QUANTITY`; 1,028 tests pass at 80% coverage and the value is verified end-to-end into the WUFI `<ReferenceQuantity>` node. Elevators moved 2 → 5, the one change that reaches existing models | [`archive/ph-equipment-reference-quantity-defaults/`](archive/ph-equipment-reference-quantity-defaults/README.md) → [decision 0007](../context/decisions/0007-reference-quantity-is-equipment-type-data.md) |
| Phius MF custom MEL/Lighting export `reference_quantity = 2` | Bug fix (cross-repo; fix landed in `honeybee_grasshopper_ph`) | **Complete** — merged in [honeybee_grasshopper_ph#69](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/69); all six MF builders now construct from the PHIUS defaults dict. Follow-ups (canvas export check, GH release, and the open WUFI `ReferenceQuantity = 2` import question) tracked downstream — see the packet §10 | [`archive/phius-mf-custom-load-reference-quantity/`](archive/phius-mf-custom-load-reference-quantity/README.md) |
| Default dwelling identity across HBJSON round-trips | Bug fix | **Complete** — count-based assignment restored; 1,020 tests pass at 80% coverage; release pending | [`archive/dwelling-default-roundtrip/`](archive/dwelling-default-roundtrip/README.md) |
| Explicit `PhVentilationSystem` factories | Feature (cross-repo, **primary**) | **Complete** — honeybee-ph v1.33.42 and PHX v1.56.79 released; published four-package matrix verified | [`archive/default-ventilation-system-factory/`](archive/default-ventilation-system-factory/README.md) → [decision 0006](../context/decisions/0006-explicit-ventilation-system-states.md) |
| EPW-derived preliminary monthly climate + provenance/readiness | Feature (cross-repo readiness, **primary**) | **Complete** — honeybee-ph v1.33.40 and PHX v1.56.76 released; both published artifacts pass EPW/readiness smoke checks | [`archive/epw-derived-preliminary-climate/`](archive/epw-derived-preliminary-climate/README.md) → [decision 0004](../context/decisions/0004-no-bundled-licensed-climate-data.md) |
| `Space.from_room()` default-space factory (upstream from GH) | Feature (cross-repo, **primary**) | **Complete** — factory released v1.33.36; GH wrapper released v1.28.1 with generated pin; meter, foot, multi-floor, host, and round-trip canvas checks pass | [`archive/space-from-room-factory/`](archive/space-from-room-factory/README.md) |
| Independent `Site`/`Climate` defaults and duplication | Feature / defect repair | **Complete** — archived; 98 focused + 891 full tests pass; release target `v1.33.35` via merge CI | [`archive/independent-site-defaults/`](archive/independent-site-defaults/README.md) |
| Aperture-level Psi-Install (Install Types) | Refactor (cross-repo, **primary**) | **Complete** — merged (PR #87) + released v1.33.33; archived; decision [0003](../context/decisions/0003-psi-install-is-aperture-instance-data.md) | [`archive/aperture-psi-install/`](archive/aperture-psi-install/aperture-psi-install-plan.md) |
| Bundled PHI/Phius climate dataset library | Feature | **Superseded** — licensed datasets will not be redistributed; replaced by user-supplied EPW conversion; decision [0004](../context/decisions/0004-no-bundled-licensed-climate-data.md) | [`archive/climate-dataset-library/`](archive/climate-dataset-library/README.md) |

## Cross-repo work

**Filed 2026-08-15 from PHX (honeybee-ph primary; not yet started here):** — on
completion of each, the PHX packet writes a hand-off doc into the OpenPH feature folder
(`openph-workspace/planning/features/ground-degree-hours-alignment/upstream/`); the
honeybee-ph half should hand PHX the released version and the exact attribute/JSON names.

| Item | Change here | Pointer |
|------|-------------|---------|
| Mechanical cooling flag (`Verification!N30`) | `bldg_segment.py::SetPoints.mechanical_cooling: bool = False` (+ `to_dict`/`from_dict`/`duplicate`/`__eq__`), GH input on the setpoints component, `honeybee-ph-schema` field. PHX then writes `Verification!N30`; OpenPH reads it instead of a hardcoded `True` | `PHX/planning/bug-fix/phpp-writer-input-gaps/06-verification-mechanical-cooling.md` |
| Foundation shape for PHPP 10.x `Ground` | `foundations.py`: `interior_wall_to_heated_area_m2` / `_u_value` (slab, unheated basement, crawl space — or hoisted to `PhFoundation`), `PhVentedCrawlspace.wind_shield_factor = 0.05`; fix crawlspace perimeter default (2.5 → 0.0); decide slab perimeter-insulation defaults (recommend "none"); optional naming cleanups. Schema + GH inputs follow | `PHX/planning/features/foundation-phpp10-shape/PRD.md` §4, §6 |


`aperture-psi-install` spans four repos. This repo is the **primary** — it owns the new
`PhApertureInstallType` object, the per-edge aperture slots, and the resolver; it ships first.
Resolves issue #51 here and bug #59 in `honeybee_grasshopper_ph`.

| Repo | Doc | Role |
|------|-----|------|
| `honeybee_ph` | [`archive/aperture-psi-install/`](archive/aperture-psi-install/aperture-psi-install-plan.md) | Primary — data model + resolver + tests — **complete, archived** |
| `PHX` | `planning/archive/aperture-psi-install/` | PHPP per-row write; WUFI/METr variant synthesis — **complete, archived** |
| `honeybee_grasshopper_ph` | `planning/refactor/aperture-psi-install.md` | Components; deletes the bug-#59 mechanism |
| `ph-navigator-v2` | `planning/features_v1.1/aperture-psi-install/upstream-alignment.md` | Phase-07 GH-client mapping |

`dwelling-zone-decoupling` spans three repos. This repo is the **primary** — it owns the
shared `honeybee_energy_ph/dwellings.py` helper and ships first; the others are blocked on it.

| Repo | Doc | Role |
|------|-----|------|
| `honeybee_ph` | [`refactor/dwelling-zone-decoupling.md`](refactor/dwelling-zone-decoupling.md) | Primary — shared helper + tests |
| `honeybee_grasshopper_ph` | `planning/dwelling-zone-decoupling.md` | Root cause — the two `Room.zone` references |
| `PHX` | `planning/refactor/dwelling-zone-decoupling.md` | Downstream consumer — clearance + dedup |

`space-from-room-factory` spans two repos. This repo is the **primary** — it gains the
SDK-level default-space factory (pure ladybug-geometry) and ships first; the GH repo then
re-points its component at it and retires the Rhino-side duplicate.

| Repo | Doc | Role |
|------|-----|------|
| `honeybee_ph` | [`archive/space-from-room-factory/`](archive/space-from-room-factory/PRD.md) | Primary — **complete, archived; released v1.33.36** |
| `honeybee_grasshopper_ph` | `planning/archive/space-from-room-factory/` | Wrapper **complete, archived; released v1.28.1** with generated `honeybee-ph>=1.33.36` pin |

`epw-derived-preliminary-climate` is owned here and complete, with downstream
readiness coordination. This repo owns EPW conversion, provenance,
availability, and HBJSON; PHX rejects unavailable peak-load data precisely
rather than manufacturing zeros. OpenPH requires no direct change because its
canonical path consumes the already-validated PHX variant.

| Repo | Doc | Role |
|------|-----|------|
| `honeybee_ph` | [`archive/epw-derived-preliminary-climate/`](archive/epw-derived-preliminary-climate/README.md) | Primary — **complete, archived; released v1.33.40** |
| `PHX` | PR #81 | **Complete; released v1.56.76** with `honeybee-ph>=1.33.40` and pre-copy readiness rejection |
| `openph-workspace` | audit only | No direct honeybee-ph climate ingestion; canonical PHX boundary is sufficient |

`default-ventilation-system-factory` shares one state contract with PHX and
OpenPH. The target-derived state matrix is Phase 01; no repo may independently
invent a `None`, ID `0`, or duct fallback.

| Repo | Doc | Role |
|------|-----|------|
| `honeybee_ph` | [`archive/default-ventilation-system-factory/`](archive/default-ventilation-system-factory/README.md) | **Complete, archived; released v1.33.42** |
| `PHX` | `planning/archive/ventilation-assignment-semantics/` | **Complete, archived; released v1.56.79; requires honeybee-ph>=1.33.42** |
| `openph-workspace` | `planning/archive/dated/2026-08-14/ventilation-input-semantics/` | **Complete, archived; released OpenPH v0.5.1** |

## Update rule

When an item reaches `Complete`, fold its outcome into the relevant `context/` doc and, if it settled a design choice, add a `context/decisions/` record — then drop or archive the planning folder.
