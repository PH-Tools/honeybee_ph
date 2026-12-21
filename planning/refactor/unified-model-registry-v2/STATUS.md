# Status of the Model registry proposal

DATE: 2026-12-20
STATUS: Requested
AUTHOR: Ed May, BLDGTYP, with Gemini and Codex
ISSUE: none (design review pending approval, related to [#75](https://github.com/PH-Tools/honeybee_ph/issues/75))

**Requested · awaiting design review.** The [proposal](PRD.md) and [rollout](PLAN.md) have been revised. The [original review](REVIEW.md), [baseline experiments](EVIDENCE.md) and [Grasshopper replay specification](GRASSHOPPER.md) are included. No implementation, release, new tracking issue or workflow change. No candidate has been tested.

## Decisions awaiting approval

- [ ] **D1** Keep v1 segment initialization and explicit IDs. Defer regrouping.
- [ ] **D2** Preserve logical identity through ordinary copies and isolate mutable data. Explicitly create new physical instances.
- [ ] **D3** Use typed ID references with one run list per segment. Preserve service links and sparse attachments.
- [ ] **D4** Reject corrupt structure at save. Diagnose unresolved claims and block them at both PHX boundaries.
- [ ] **D5** Retain the writable segment run API. Prove the subset fix independently of the file format.
- [ ] **D6** Correct PHX identity and atomic collection updates in 1.x independently.

**Before implementation** agree that old canvases must reopen without replacements or rewiring. Decide whether to start with baseline capture and independent corrections alone. After authorization, file a sanitized primary intake issue, scope the first change and prepare isolated worktrees. Approval of a pilot does not authorize new default writes.

**Before any format change** settle the standalone pending-run representation, destination key policy, how cross-case plant shares are supplied, performance budgets, supported reader versions and fallback when the recipient is unknown. Require fresh-process evidence and a native replay. See [the decision rationale](PRD.md#8-decisions-for-review).

## Related work at review

| Issue | Relationship |
|---|---|
| [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) | Open. Seven HVAC categories, referenced definitions, shared identity and standalone compatibility. Keep separate from default grouping. |
| [Grasshopper #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) | Open. Subset additions after grouping. Reproduce before and after, with a real retained bypass. |
| [PHX #266](https://github.com/PH-Tools/PHX/issues/266) | Open. PV identity and repeated ingestion. |
| [PHX #267](https://github.com/PH-Tools/PHX/issues/267) and [#259](https://github.com/PH-Tools/PHX/issues/259) | Open. Collection key collisions and failure atomicity. |
| [PH-Composer #776](https://github.com/ph-composer/ph-composer-skp/issues/776) | Open. Preserve multiple arrays, source provenance, reporting and single-count output. The transitional adapter can remain. |
| [PH-Composer #318](https://github.com/ph-composer/ph-composer-skp/issues/318) | Deferred. Normalized comparisons remain necessary. |

No issue closes on design approval. [The review](REVIEW.md#1-what-should-change) also records relevant prior fixes and precedents.

## Found outside this stage

- Legacy PV area validation and explicit kW entry require a separate unit and façade decision.
- PHX component grouping can retain total ψL while dropping a distinct fRsi. Check output limits separately.
- Verify target-specific Foundation limits and warnings. The current cleanup message alone is insufficient.
- Audit name-based grouping in downstream reports and extraction. Verify two identically named systems with distinct identities.
- Inspect invalid Ventilation System handling in `hvac/add_systems.py`. A supplied object without a Ventilator reaches `continue` before the HB Room is appended. This differs from a valid empty input.
