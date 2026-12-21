# 01 · Thermal Bridges

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 01 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 01 GitHub issue, link the umbrella, phase 00 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) documents how adding a run to just one branch produces two different segment dictionaries with the same ID. [HB #73](https://github.com/PH-Tools/honeybee_ph/issues/73) is the historical abridged segment loss. Protect the fix for that loss while separating run membership from configuration.

**Goal.** Reproduce the [pilot](../REFERENCE.md) on current integration bases and harden it for users. This is the first production adaptation. The experiment alone does not meet the rollout gates.

## Follow the run

Geometry → Create Thermal Bridges → Add to selected HB Rooms → optional Bldg Segment gather → subsequent local additions → HB Model, project data, Move → PHX simulated Zone → group or preserve individual records.

- **Honeybee-PH.** Port `ThermalBridgeCollection` and the two property hooks. Test a UUID from Create against a string from reload. A protected run covers quantity, ψ, fRsi, subtype/group, interior pipe, user data and line or polyline. A changed membership gets a new ID. A transform preserves IDs. Define explicit removal and a same-ID edit that fails if combined with an incompatible branch. Keep pilot and v1 reading independent of the final schema marker.
- **Grasshopper.** Preserve both the single carrier workaround and the all-Room workflow. In `tb_create.py` associate one source revision with all iterations in a solve. In `tb_add.py` snapshot additions once and duplicate only output Rooms. In `building_segment.py` validate overlap, union inputs and share the result. Keep both the older 18-input and current 20-input script contracts. Exercise the real GH tree, held Data Dam, mixed versions, reordered branches, filtered lists and replacement versus additional copies.
- **PHX.** In `create_project.py` and `create_building.py` resolve original segment members before choosing a merged Room. Reject duplicate carriers, conflicting geometry or two certified owners. Verify classification, quantity-weighted length and ψL independently of reporting row count. Two different fRsi values must survive or trigger an explicit target limitation. Avoid grouping incompatible rows solely because ψ matches.

## Prove it

1. Reproduce GH #118 on v1. Add R1 to A, group A+B, add R2 only to B, rejoin with A. Expect A→{R1}, B→{R1,R2}, two unique runs. Keep A alone after reload and expect only R1. Gather again first and expect both. Repeat with a separate scenario and a partial unprefixed geometry conflict.
2. Run the [native prefix matrix](../NATIVE-REPLAY.md#physical-copies-with-native-hb-move) and [advisory cases](../VALIDATION.md). Do not silently repair the one-Room replacement. Test all transforms and both per-Room operation orders. Repeat 315 Rooms × 113 common runs, 113 transforms in the reference sequence, 226 runs after physical duplication, no retained history chain.
3. Prove seven legacy runs stay seven on load, fourteen after promotion and physical copy. Run both wire modes, full standalone, detached fragment refusal, two round trips and PHX twice. The complete mixed fixture is expected to need phase 04.
4. Test each [deprecated segment API](../REFERENCE.md#script-migration) and migrate every internal reader. Run actual older embedded wrappers, HB Dump/Load and connected PHX. Record any legacy downgrade that cannot express the original assignments.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Building Segments and Certification](02-building-segments.md).
