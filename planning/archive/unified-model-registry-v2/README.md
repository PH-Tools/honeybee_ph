# Shared collections and Model registries v2

DATE: 2026-12-20
STATUS: Complete
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

**Start with the [tracker](STATUS.md).** File a [new linked issue](ISSUES.md) for each phase before any work on that phase. An existing bug report supplies background and cannot substitute for the new issue. This packet coordinates Honeybee-PH, honeybee_grasshopper_ph and PHX. Work on **one entity at a time** from creation through the actual Grasshopper components, interchange and target output. Keep all three feature branches open until the entire set is ready. The successful Thermal Bridge prototype is a reference implementation. Released as 2.0.0 on 2026-12-22; the working instructions below are history.

## Read in this order

1. [Tracker and handoff](STATUS.md) identifies the current phase, decisions and outstanding risks. The numbered phases there are the work queue.
2. [Architecture and alternatives](ARCHITECTURE.md) explains why an HB Room can carry shared data before the Model exists and where the analogy breaks down. [Behavior contract](PRD.md) defines the ten assignment shapes and wire rules.
3. [Execution plan](PLAN.md) covers worktrees, the three-repository change cycle, evidence and final acceptance. Follow the linked phase brief for the entity under review.
4. [Prototype code map and script migration](REFERENCE.md) records the three deleted prototype revisions, what each contained and the replacements for old calls. Read [pilot mechanics](PROTOTYPE.md), [physical copies](COPYING.md) and [native results](NATIVE-REPLAY.md) before generalizing the pattern.
5. [Grasshopper contract](GRASSHOPPER.md) supplies the six-Room integration fixture. [Validation](VALIDATION.md) separates structural failures from a likely authoring mistake. [Migration and release](RELEASE.md) defines deprecations, v1 input, installer and rollback requirements.

[Original review](REVIEW.md) and [baseline experiments](EVIDENCE.md) preserve the source map and failures that motivated this work. In particular, the earlier segment-owned run lists, pending-addition flags and independent release order are historical alternatives. The local ignored evidence manifest indexes a production workflow trace. Use synthetic data for public tests and documentation.

The plan sets a common direction. The source code, installed artifacts and release workflows at the start of each phase determine the actual integration points. Reconcile discrepancies in the tracker before carrying an assumption into another entity.
