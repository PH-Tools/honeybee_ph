# GitHub issue trail for every phase

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) (related HVAC scope)

**Open a new GitHub issue before starting each numbered phase, including 00, 11 and 12.** The [tracker](STATUS.md) and GitHub must both point to that issue before anyone starts the phase's baseline, coding, testing or release work. This instruction is for execution. The completed design experiment is evidence for phase 01.

## Start a phase

1. At kickoff create one **umbrella issue** in `PH-Tools/honeybee_ph` for the whole shared collections refactor. Link this [planning packet](https://github.com/PH-Tools/honeybee_ph/tree/main/planning/refactor/unified-model-registry-v2), the [tracker](https://github.com/PH-Tools/honeybee_ph/blob/main/planning/refactor/unified-model-registry-v2/STATUS.md), the three repositories and a checklist for 00–12. Use one parent for the entire effort. Record its URL in the tracker. This is separate from the phase 00 issue.
2. At the start of the selected row create a **fresh phase issue** in `PH-Tools/honeybee_ph`. Use the template below. Link it as a child of the umbrella where supported. Always include a normal Markdown link both ways. Existing bugs, closed tickets, the umbrella and PRs cannot substitute for a phase issue. On resuming an already-started phase, verify and reuse its recorded phase issue.
3. Link the immediately preceding phase with its evidence and any other prerequisite issues. Update the preceding issue with a link forward to the new phase. Phase 00 starts the chain. Maintain this chain even if priorities change. If an issue is split or replaced, cross-link old and new and retain the reason.
4. Follow the originating reports in the map below. Read the body, comments, linked fixes and current code. Cite relevant issues directly in the new phase issue and describe the behavior to reproduce. Use full URLs or `PH-Tools/PHX#266`-style references across repositories. GitHub cross-references provide the trail back from historical reports. Do not reopen them just to record links. Link any companion issues in the other repositories both ways. Create a companion when a repository needs its own assignment or independently tracked work. Keep one coordinating phase issue across all three.
5. Record the URL in the [tracker](STATUS.md), the phase brief's `ISSUE` field and the umbrella checklist. Preserve the original problem links as background. For 00 and 11 use the corresponding section of `PLAN.md`, and for 12 use `RELEASE.md`. Verify the links resolve. If access prevents filing or linking, mark the row `Blocked` with the missing step. Do not start that phase.

## Phase issue template

```text
[Shared collections v2] NN — <entity or milestone>

Parent / previous phase / other prerequisites / companion issues
<full links, plus forward link when next phase opens>

Why this phase matters
<observed failure, source issues and a minimal public reproduction>

Scope and acceptance
- [ ] Honeybee-PH behavior, old API migration and serialization
- [ ] Saved Grasshopper component behavior and native replay
- [ ] PHX live and file conversion, quantities and target evidence
- [ ] Previous phases still pass, review recorded, documentation current

Plan / evidence / PRs
<permanent link to phase brief, tracker row, three reviewed commits,
test results and limitations, PRs when available>
```

Adapt acceptance to setup or release work. Use synthetic evidence only. Record unsupported paths and why any checklist item is inapplicable. Keep detailed specifications in this packet. The issue should let a future maintainer navigate from symptom to test, commit, review and shipped version.

## Problem reports and regression precedents

States were checked on 2026-12-20. Recheck at kickoff. Open reports describe symptoms to investigate. Closed reports capture decisions and historical failures to protect against. These links do not expand scope or assert that every issue remains reproducible.

- **00 · Baseline.** Read [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) (open) for the failing subset operation, [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) for the seven shared HVAC categories, and [PHX #266](https://github.com/PH-Tools/PHX/issues/266) (open) for an identity error that survives a successful read. Freeze examples of all three before changing dependencies.
- **01 · Thermal Bridges.** [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) (open) documents how adding a run to just one branch produces two different segment dictionaries with the same ID. [HB #73](https://github.com/PH-Tools/honeybee_ph/issues/73) (closed) is the historical abridged segment loss. Protect the fix for that loss while separating run membership from configuration.
- **02 · Building Segments and Certification.** [HB #177](https://github.com/PH-Tools/honeybee_ph/issues/177) (closed) describes duplicated segments with identical IDs. [HB #184](https://github.com/PH-Tools/honeybee_ph/issues/184) (closed) and [HB #161](https://github.com/PH-Tools/honeybee_ph/issues/161) (closed) record nested aliasing of factors, metadata and certification enums. [PHX #269](https://github.com/PH-Tools/PHX/issues/269) (closed) gives the downstream certification partition. Keep these regression cases distinct from deliberate creation of a new assessment.
- **03 · Foundations.** [HB #182](https://github.com/PH-Tools/honeybee_ph/issues/182) (closed) and [HB #186](https://github.com/PH-Tools/honeybee_ph/issues/186) (closed) document Foundation metadata aliasing on duplicate and deserialization respectively. [GH #82](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/82) (open) illustrates a related loss of explicit zero at creation. Check zero against absence before blaming the reader.
- **04 · Ventilation Systems.** [HB #113](https://github.com/PH-Tools/honeybee_ph/issues/113) (closed) records the decision to retain one system per HB Room. [GH #43](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/43) (open) shows the risk of losing a ventilation assignment during a Room merge. [PHX #207](https://github.com/PH-Tools/PHX/issues/207) (closed) covers systems on Rooms with no PH Spaces. Preserve all three constraints in the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) collector.
- **05 · Hot Water Systems.** [PHX #208](https://github.com/PH-Tools/PHX/issues/208) (closed) describes last-system-wins tap counting. [PHX #203](https://github.com/PH-Tools/PHX/issues/203) (closed) and [GH #53](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/53) (open) concern missing systems or tanks on Rooms without PH Spaces. [HB #135](https://github.com/PH-Tools/honeybee_ph/issues/135) (closed), [GH #106](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/106) (open) and [PHX #188](https://github.com/PH-Tools/PHX/issues/188) (closed) trace the piping method through all three layers. Verify the currently supported method and separate any requested component expansion.
- **06 · PV and renewables.** [PHX #266](https://github.com/PH-Tools/PHX/issues/266) (open) identifies the source ID lost when building a PV device. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) (open) covers destructive collection merging. In addition to the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) wire change, assert repeat ingestion and failure recovery directly in PHX.
- **07 · Supportive Devices.** [PHX #267](https://github.com/PH-Tools/PHX/issues/267) (open) documents overwriting one type with another after grouping. [PHX #259](https://github.com/PH-Tools/PHX/issues/259) (open) shows that a failed reduction can erase the input. [PHX #258](https://github.com/PH-Tools/PHX/issues/258) (closed) records the separate issue of identity during mechanical device addition. Require preservation on both success and failure.
- **08 · Exhaust Ventilators.** [PHX #177](https://github.com/PH-Tools/PHX/issues/177) (closed) and [PHX #172](https://github.com/PH-Tools/PHX/issues/172) (closed) describe lost quantity and incorrect Zone assignment. [PHX #224](https://github.com/PH-Tools/PHX/issues/224) (open) raises the per-unit flow issue for grouped hoods and dryers. [PHX #267](https://github.com/PH-Tools/PHX/issues/267) (open) covers collisions after grouping. A correct record count alone would miss several of these failures.
- **09 · Heating Systems.** [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) requires shared system references. [PHX #207](https://github.com/PH-Tools/PHX/issues/207) (closed) documents omitted heating when PH Spaces are absent. [PHX #258](https://github.com/PH-Tools/PHX/issues/258) (closed) gives a precedent for losing identity when devices combine. Also reproduce the [cross-category key collision](EVIDENCE.md#focused-experiments) separately.
- **10 · Heat Pump Systems and cooling.** [PHX #207](https://github.com/PH-Tools/PHX/issues/207) (closed) covers missing Heat Pump assignments. [PHX #106](https://github.com/PH-Tools/PHX/issues/106) (closed) and [PHX #235](https://github.com/PH-Tools/PHX/issues/235) (open) illustrate how splitting a large cooling system can break identity or change dehumidification. Check a supported split at the actual WUFI boundary alongside the [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) serialization tests.
- **11 · Integration.** Replay [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) (open), the complete [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) acceptance criteria and the repeated-import and destructive-merge examples in [PHX #266](https://github.com/PH-Tools/PHX/issues/266) (open), [PHX #267](https://github.com/PH-Tools/PHX/issues/267) (open) and [PHX #259](https://github.com/PH-Tools/PHX/issues/259) (open) through the matched candidate. A fixed ticket is a regression case, not proof of this build.
- **12 · Release.** Use [HB #73](https://github.com/PH-Tools/honeybee_ph/issues/73) (closed) and [HB #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (open) to explain why a valid-looking file can be incomplete. Verify [GH #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) (open) against saved scripts and [PHX #266](https://github.com/PH-Tools/PHX/issues/266) (open) against the actual released converter before closing the rollout.

## Finish and close

Post a short evidence update to the phase issue at handoff. Include the three commit IDs, test outcomes, blockers, fixes deferred and the next phase. Check the umbrella's implementation milestone only when the three-repository gate passes. Keep `Implemented on branch` distinct from released work. Use non-closing references in draft and intermediate PRs. Do not let the first repository merge close a cross-repo issue prematurely. Reconcile all three final PRs, closing references and actual acceptance evidence at release. Close each phase only after its acceptance criteria hold. Close the umbrella last, after the installed stack and rollback checks pass. Never close a background issue solely because it is linked.
