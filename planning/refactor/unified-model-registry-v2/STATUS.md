# Three-repository execution tracker

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

**First action at kickoff.** Create the umbrella and the new phase 00 issue. Follow the [GitHub issue checklist and template](ISSUES.md) before beginning each phase. Link the parent, predecessor, related problem reports, plan and any companion issues in both directions. The phase issue column must contain a real URL before its row can start.

**Umbrella issue** · [#199](https://github.com/PH-Tools/honeybee_ph/issues/199). **Phase 00 is implemented on the integration branches** ([#200](https://github.com/PH-Tools/honeybee_ph/issues/200)). **Phase 01, Thermal Bridges, is implemented on the integration branches** ([#202](https://github.com/PH-Tools/honeybee_ph/issues/202)); its native Rhino replay passed. **Phase 02, Building Segments and Certification, is implemented on the integration branches** ([#204](https://github.com/PH-Tools/honeybee_ph/issues/204)); its native Rhino replay passed. **Phase 03, Foundations, is implemented on the integration branches** ([#208](https://github.com/PH-Tools/honeybee_ph/issues/208)); its native Rhino replay passed. **Phase 04, Ventilation Systems, is implemented on the integration branches** ([#211](https://github.com/PH-Tools/honeybee_ph/issues/211)); its native Rhino replay passed. **Phase 05, Hot Water Systems, is implemented on the integration branches** ([#213](https://github.com/PH-Tools/honeybee_ph/issues/213)); its native Rhino replay passed. **Phase 06, PV and renewables, is implemented on the integration branches** ([#215](https://github.com/PH-Tools/honeybee_ph/issues/215)); its native Rhino replay passed. **Phase 07, Supportive Devices, is implemented on the integration branches** ([#217](https://github.com/PH-Tools/honeybee_ph/issues/217)); its native Rhino replay passed. **Next work is 08, Exhaust Ventilators.** The Thermal Bridge experiment is accepted as the pattern to develop. Its three branch tips are preserved in [local Git bundles](REFERENCE.md). Nothing from this work has merged to `main`, and no version bump or release has started. The table tracks production work independently of the pilot.

| Order | Scope | Phase issue | State | Honeybee-PH | Grasshopper | PHX | Evidence required to advance |
|---|---|---|---|---|---|---|---|
| Pilot | [Thermal Bridge reference](PROTOTYPE.md) | Prior experiment | Complete | `97606ca` | `a74a518` | `eaadec3` | [Native tests](NATIVE-REPLAY.md#physical-copies-with-native-hb-move) and [limits](REFERENCE.md) |
| 00 | [Reproduce and prepare](PLAN.md#00-prepare-three-isolated-checkouts) | [#200](https://github.com/PH-Tools/honeybee_ph/issues/200) | Implemented on branch | `4b75ebc` · 1572 passed, 3 xfailed, 83% | `dfc4301` · 175 passed, 1 xfailed | `cdb21ea` · 1903 passed, 11 skipped, 2 xfailed | [Phase 00 record](PLAN.md#phase-00-record) |
| 01 | [Thermal Bridges](phases/01-thermal-bridges.md) | [#202](https://github.com/PH-Tools/honeybee_ph/issues/202) | Implemented on branch | `33c807a` · 1625 passed, 3 xfailed, 83% | `da23f44` · 183 passed | `2ec5265` · 1912 passed, 11 skipped, 2 xfailed | [Phase 01 record](phases/01-thermal-bridges.md#phase-01-record); native replay passed ([GH #121](https://github.com/PH-Tools/honeybee_grasshopper_ph/pull/121)) |
| 02 | [Building Segments and Certification](phases/02-building-segments.md) | [#204](https://github.com/PH-Tools/honeybee_ph/issues/204) | Implemented on branch | `f8b6517` · 1692 passed, 3 xfailed, 83% | `3045d17` · 191 passed | `9956fd6` · 1930 passed, 11 skipped, 2 xfailed | [Phase 02 record](phases/02-building-segments.md#phase-02-record); native replay passed |
| 03 | [Foundations](phases/03-foundations.md) | [#208](https://github.com/PH-Tools/honeybee_ph/issues/208) | Implemented on branch | `2f3e635` · 1745 passed, 3 xfailed, 84% | `a47c94f` · 234 passed | `6c68cda` · 1955 passed, 11 skipped, 2 xfailed | [Phase 03 record](phases/03-foundations.md#phase-03-record); native replay passed |
| 04 | [Ventilation Systems](phases/04-ventilation.md) | [#211](https://github.com/PH-Tools/honeybee_ph/issues/211) | Implemented on branch | `5f0de2f` · 1809 passed, 2 xfailed, 84% | `9e18bc5` · 244 passed | `3f5280e` · 1969 passed, 11 skipped, 2 xfailed | [Phase 04 record](phases/04-ventilation.md#phase-04-record); native replay passed |
| 05 | [Hot Water Systems](phases/05-hot-water.md) | [#213](https://github.com/PH-Tools/honeybee_ph/issues/213) | Implemented on branch | `2e24a61` · 1879 passed, 85% | `9fd6419` · 266 passed | `fd95933` · 2004 passed, 11 skipped, 1 xfailed | [Phase 05 record](phases/05-hot-water.md#phase-05-record); native replay passed |
| 06 | [PV and renewables](phases/06-renewables.md) | [#215](https://github.com/PH-Tools/honeybee_ph/issues/215) | Implemented on branch | `7de1df1` · 1933 passed, 86% | `cb49a77` · 276 passed | `0ce3f89` · 2018 passed, 11 skipped, 1 xfailed (PHX #266) | [Phase 06 record](phases/06-renewables.md#phase-06-record); native replay passed |
| 07 | [Supportive Devices](phases/07-supportive-devices.md) | [#217](https://github.com/PH-Tools/honeybee_ph/issues/217) | Implemented on branch | `3242954` · 1980 passed, 86% | `256eb7f` · 289 passed | `3ab1027` · 2032 passed, 11 skipped, 5 xfailed (PHX #266, #267, #259) | [Phase 07 record](phases/07-supportive-devices.md#phase-07-record); native replay passed |
| 08 | [Exhaust Ventilators](phases/08-exhaust.md) | To file | Scoped | — | — | — | Per-unit versus total flow |
| 09 | [Heating Systems](phases/09-heating.md) | To file | Scoped | — | — | — | Coverage and mechanical key collisions |
| 10 | [Heat Pump Systems and cooling](phases/10-heat-pumps.md) | To file | Scoped | — | — | — | Heating and cooling uses, COP and modes |
| 11 | [Integrated candidate](PLAN.md#11-complete-model-acceptance) | To file | Scoped | — | — | — | Combined fixtures, old canvases, clean installs, validation and target files |
| 12 | [Coordinated release](RELEASE.md) | To file | Scoped | — | — | — | Three reviewed heads, release rehearsal, migration guide and rollback evidence |

### Working agreements

Agreed with Ed May at kickoff, 2026-12-20.

- **Branch.** `refactor/shared-collections-v2` in all three repositories, cut from `origin/main`. Each lives in its own worktree in a directory outside the repositories, so local deploy tooling never copies candidate code into a production Rhino installation.
- **Phase PRs.** One PR per phase per repository, from a short phase branch into `refactor/shared-collections-v2`. Review, then merge into the integration branch only. `main` receives nothing from this work before phase 12.
- **Planning updates.** This packet stays on `main` and is updated there as phases advance. Planning-only pushes do not trigger a release.
- **CI.** Pushes and PRs to the integration branch run each repository's CI against the same branch of its siblings, installed from GitHub, never PyPI. Merge a phase's PRs in dependency order: Honeybee-PH, then PHX, then Grasshopper.
- **Known v1 failures.** Each is a test that raises `KnownV1Failure` only on its exact v1 signature, marked `xfail(strict=True, raises=KnownV1Failure)` with the owning phase. When the phase fixes it, strict xfail fails the run, and the phase removes the marker.

### Handoff rule

For each phase replace `To file` with the new issue link. Record the next issue on its predecessor when it opens. Mark only one production row `In progress`. Replace each dash with the reviewed commit and test result, or an explanation and test proving that the layer already works unchanged. Link the evidence record from the last column. Use `In review` pending review, `Blocked` for an unmet dependency, and `Implemented on branch` for a verified phase. Carry the preceding phase tests forward. **No row authorizes merging a feature branch.** Record the three final PRs, merged commits, package versions, installer artifact and clean verification separately at release.

| Working set | Honeybee-PH | Grasshopper | PHX |
|---|---|---|---|
| Integration base and branch | `af8e650` → `refactor/shared-collections-v2` | `5b35bb9` → `refactor/shared-collections-v2` | `3d22a10` → `refactor/shared-collections-v2` |
| Final PR and reviewed commit | Pending | Pending | Pending |
| Released artifact and check | Pending | Pending | Pending |

## Decision ledger

| Decision | Direction after the pilot | Still to verify |
|---|---|---|
| D1 · Membership | Every modeled HB Room belongs to a Building Segment. Keep current per-Room default initialization and explicit groups. Bldg Segment may stay late in the graph. | No accidental grouping of unrelated defaults, documents or certification cases. Segments (2026-12-21): defaults stay separate, one read-only segment per group, repeated HB Room IDs refused in PHX and Bldg Segment. |
| D2 · Identity | Share protected values. Ordinary branches retain IDs. A nonblank Honeybee prefix creates new Thermal Bridge occurrences and a new Ventilation System installation (pending Ed's ruling). | Decide owned versus shared children per entity. Ventilation (2026-12-21): a copy moved without a prefix still conflicts when recombined (refused, by design); ducts are owned by their system; a system with ducts on two certified segments is refused in PHX, a ductless one serves each Variant by its own Spaces (pending Ed's ruling). Foundations (2026-12-21): a prefix never mints a Foundation (it may be a label; a Foundation holds no geometry); a second ground interface needs its own Foundation; one Foundation on two certified segments is refused in PHX. Ventilation (2026-12-21): ducts are owned by their system; a system with ducts on two certified segments is refused in PHX, a ductless one serves each Variant by its own Spaces (pending Ed's ruling). Hot Water (2026-12-21): children owned by their system; a pipe belongs to one system; a tank or heater may be shared plant; v1 copies listing the same pipes load as one (pending Ed's ruling). PV (2026-12-21): many arrays per HB Room, each one installation; equal arrays with their own identifiers stay two; a prefix mints a new array; one array on two certified segments is refused in PHX (pending Ed's ruling). Supportive Devices (2026-12-21): as PV, one installation of its quantity of units; one device on two certified segments is refused in PHX, since its full load would count twice (pending Ed's ruling). |
| D3 · Storage | **Decided 2026-12-21:** v2 writes only the v2 format (Model definitions, typed links, `registry_version: 2`) and reads v1. No compatibility projection. A Thermal Bridge membership list is shared across HB Rooms; its identifier derives from its runs. | Final schema per entity and dual-reader tests. Reader upgrades in HBPH+, PH-Composer, PH-Navigator and honeybee-ph-schema, plus a runtime version gate, become release conditions. |
| D4 · Validation | Corrupt data fails early. PHX checks accounting before conversion. A suspicious prefix merits review. | [Validation callbacks](VALIDATION.md) remain a proposal. Decide how explicit PH checks present advisories. |
| D5 · API | Deprecate legacy access with actionable warnings, examples and tests. Support old saved component calls. | Inventory callers and ensure the installed path cannot silently read empty legacy data. Thermal Bridges (2026-12-21): the removed `BldgSegment` API raises `SegmentThermalBridgesRemovedError` naming the replacement, instead of warning, so no reader silently sees zero. IronPython's `hasattr` still returns False. Segments (2026-12-21): any in-place write to an HB Room's segment raises `ReadOnlyError` naming `duplicate()` and reassignment. |
| D6 · Sequence | Repair identity, key collisions and unsafe grouping in their owning phases. Test the whole set before any product merge. | Reconcile any fixes already shipped on main. Confirm [2.0 release policy](RELEASE.md) and control the publication window. |

## Issue map

See the [phase-by-phase problem reports](ISSUES.md#problem-reports-and-regression-precedents) for the reason to reproduce each case. Keep these references distinct from the new phase issues.

- [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) covers the post-gather Thermal Bridge conflict. [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) covers seven HVAC categories, including shared identity after load. Those issues describe narrower acceptance criteria than this refactor. Track [#73](https://github.com/PH-Tools/honeybee_ph/issues/73) as historical segment evidence.
- [PHX #266](https://github.com/PH-Tools/PHX/issues/266) covers PV identity. [PHX #267](https://github.com/PH-Tools/PHX/issues/267), [PHX #259](https://github.com/PH-Tools/PHX/issues/259) cover key collisions and destructive merging (Ed's separate work; strict xfail baselines since phase 07). Recheck open work before changing each path. Pair every PR with its actual issue scope. Do not close any issue on prototype evidence.
- [PH-Composer #776](https://github.com/ph-composer/ph-composer-skp/issues/776) and [#318](https://github.com/ph-composer/ph-composer-skp/issues/318) are downstream checks. Keep client data out of the public record. Record relevant companion issues alongside the parent.

## Found outside this stage

Keep explicit PV capacity inputs, changes to implicit grouping, extensions to unsupported Heat Pump types, new accounting allocation rules and wide changes to merge defaults out of routine migration. Record evidence and decide scope before expanding a phase. A target limitation that would silently lose data still blocks that export. The production trace, complete Data Dam replay and external installers need independent verification.
