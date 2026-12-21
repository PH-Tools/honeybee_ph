# Validation boundaries and ambiguous copies

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

## What was verified

The installed HB Validate Model 1.10.0 script accepts a live Model or HBJSON path and calls `check_for_extension`. The CLI `honeybee validate model` goes through `Model.validate` to the same dispatch. The local test used honeybee-core 1.64.68. The Ladybug installation inspected separately was 1.64.55. Recheck both at implementation. Temporary in-process markers established the following routes. **The pilot does not implement the callbacks.**

| Request | Model extension method | Proposed behavior |
|---|---|---|
| Default `Generic` | `check_generic`, falling back to `check_all` | Invalid identity, conflicting membership, corrupt or dangling links and other definite model errors. |
| `All` | `check_all` | All definite checks for the extension. Document whether strict review is included. |
| Explicit `PH` | `ModelPhProperties.check_for_extension` | Provide a focused PH check. Offer deliberate strict review if approved. |
| `OpenStudio` or `EnergyPlus` | Energy extension only | PH checks are bypassed. Never depend on this component for conversion safety. |

The PH and PH-HVAC property sets are separate. Implement the appropriate checks on each. A `PH` request will not automatically traverse `ph_hvac`. For a combined review use a coordinating caller that can inspect both sets without introducing a dependency from `honeybee_ph` to `honeybee_phhvac`. Follow Honeybee-Energy's `properties/model.py` conventions for `raise_exception`, detailed lists, error codes, object IDs and empty results. Test installed as well as absent extensions.

**Warnings are a policy choice.** A nonempty text result makes the stock component say the Model is invalid. A detailed marker labeled as a warning still made CLI JSON `valid` false. Keep advisory findings in a separate Python result with severity, code, relevant IDs, counts and remedy. Surface these through existing GH or PHX reporting where useful. A strict opt-in check may explicitly fail on an unresolved review item. Never quietly turn an inferred partial copy into an invalid Generic Model. Test the actual report, including `fatal_error` and `valid`, independently of process exit status.

## What can be inferred without storing provenance

Use a transient index of collection ID → assigned HB Room IDs, built from the original HB Rooms in a Model. Validate identity and links first. Treat the following as an advisory algorithm for testing.

1. Enumerate plausible exact prefixes from Room identifiers, allowing underscores inside the prefix. For each source collection and candidate, derive the expected collection ID with the [pilot copy rule](COPYING.md). Look up that ID directly. Compare the complete corresponding set of derived run IDs. A similar display name, equal geometry or identical ψ alone proves nothing.
2. Compare actual destination HB Room IDs with the names expected from prefixing the source members under Honeybee's naming rules. Report equal sets as consistent coverage. Counts alone can hide a different set. A proper subset, disjoint replacement or mixed prefixes merits review. Report source and destination count, an example Room ID, distinct runs and quantity-weighted ψL. Never alter the assignment or discard runs.
3. Inspect each confirmed generation independently. A complete second step may follow a partial first step. Suppress repetitive per-run notices. If the source, exact prefix or membership evidence is absent, report insufficient evidence where useful. No match does not establish a safe copy.

The diagnostic used the [twelve native exports](NATIVE-REPLAY.md#physical-copies-with-native-hb-move). Whole `B` matched 4 of 4. One added Room matched 1 of 4. One replacement left 3 originals and 1 prefixed Room with **zero** matching original Room names. Split `B` and `C` matched 1 and 3 independently. The nested case showed a partial 4→1 followed by a complete 1→1. Replacing all four left no original collection to compare. Regathering, manual renaming, different source generations and independent files can erase the evidence. No validator can reliably infer intent from these cases.

The original moves sometimes caused genuine geometric overlaps. As a control, six sets of recorded assignments and identifiers were placed on separated synthetic boxes. The unmodified Generic CLI reported every case valid, including the four-Room replacement that doubled ψL. This demonstrates a gap in PH review even when geometry passes.

Example advisory for the candidate implementation:

> One prefixed Room carries a copy of all three Thermal Bridges still assigned to three other Rooms. Together they contribute 1.80 W/K. Check the prefix on HB Move. For a second building, confirm all intended Rooms were copied. For a label change, edit the display name.

## Failure boundaries for all ten phases

- **Construction and import.** Check before insertion into sets and dictionaries, migration, relinking or any merge that could discard one conflicting candidate. Preserve both source paths in diagnostics.
- **Authoring.** A stale source pair is a hard error when both incompatible revisions meet. An unassigned service may be legitimate. Explain the distinction and preserve unaffected HB Rooms.
- **Save.** Reject inconsistent identity or malformed links. A structurally coherent design with unresolved case allocation may remain editable. Test stale-file behavior explicitly.
- **PHX.** Run scope and projected-key checks even if a user skipped validation. Verify both `from_honeybee` and the fresh HBJSON route. Validate proposed target records before replacing destination collections. Prevent partial updates on error.
- **Acceptance.** Exercise Generic, All, PH and the appropriate HVAC selector, live and file input, detailed JSON and plain text, warnings visible and filtered, old wrappers and missing extensions. Include intentionally partial and intentionally complete copies. Prove the check itself leaves the source unchanged.
