# How shared values travel from an HB Room to a PH Case

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: [Honeybee-PH #75](https://github.com/PH-Tools/honeybee_ph/issues/75) (related HVAC scope)

## Start with four separate questions

1. **Identity.** Which physical run, array or system is this? What belongs exclusively to it?
2. **Assignment.** Which HB Rooms received this value? Which PH Spaces actually use it?
3. **Accounting.** Which certified Variant or simulated Zone may count its output, loss or load?
4. **Interchange.** Where is its definition written and how does a reader restore the links?

A group of callers can agree about one question and disagree about another. Ten references can describe one array. An array attached to a single HB Room can serve the building. One Ventilation System can serve ten PH Spaces. Two systems can select the same Ventilator type. Reducing these cases to “one item per ID” before preserving service and scope destroys information.

## Why the decision changed

| Alternative considered | What it gets right | Where it fails or stops |
|---|---|---|
| Fix only abridged HBJSON | Hoisting shared HVAC objects reduces file size and restores references after load. | Branch mutation, inconsistent duplication, stale revisions and double counting in live PHX can all occur before the writer runs. |
| One shared mutable default Building Segment, with lock and unlock | A deliberate edit to one physical group should appear consistently to its consumers. | A process-wide default shares state across definitions. Unlocking one alias also exposes the others. A shallow lock leaves mutable children accessible. A whole Model rarely exists at the point of authoring. |
| Require Bldg Segment first, or use a missing segment until first write | Gives the author an explicit place to attach common data. | Forces rewiring, creates a spurious domain state and misses existing bypasses. Automatically manufacturing groups at first use makes graph order decide membership. |
| One special carrier HB Room or an independent global collection | Reduces repeated definitions. | A special carrier loses building data when filtered. A global collection has the same isolation problem as the singleton segment. Explicit sparse attachments still matter when they express a real physical relationship. |
| Segment-owned dictionary plus pending IDs on each Room | Preserves v1 data and can reconcile known additions. | A direct edit cannot reliably distinguish deletion from absence. Reload requires tracking which additions were pending. A segment by itself cannot inspect all branches. See the [original review](REVIEW.md). |
| Whole-building copy command with a mapping | Sees all inputs and can assign fresh IDs once. | Adds a new collection step across GH paths. Random per-Room IDs overcount overlap. Deterministic copy IDs give the same correspondence independently when the sources match. |
| Immutable, structurally shared assignments on HB Rooms and derived Model registries | Supports independent authoring, cheap unchanged copies, a late Model and one canonical definition per physical item. | Requires isolation down to mutable children, clear rules for filtering and an explicit decision about what a prefix copies. This is the selected pattern. |

A locked Honeybee object may still be suitable as an implementation detail after testing its nested state. The requirement is that no supported operation through one branch can silently change another.

## Follow one collection through a definition

```text
Create runs a, b ── Add to A ──┐
Untouched B, C ────────────────┴─ Bldg Segment ── A, B, C share S = {a,b}
                                    ├─ keep A, B ────────────── S
                                    └─ add c to C ───────────── T = {a,b,c}
HB Model ── Room links A→S, B→S, C→T
         ├─ membership lists S and T, definitions a, b, c
         └─ PHX groups original Rooms by segment → count a, b, c once
```

- Before the gather, dropping A drops its only contribution. At the gather the worker validates definitions and shares the union on all outgoing copies. No earlier input changes.
- After the gather, T shares protected a and b with S. C has a new membership ID. Removing C now removes only c. A normal v2 save and reload preserves that distinction. Explicitly gather again to spread c. A legacy-only projection may lose this distinction.
- Fork the same input to two climate components. Duplicate the HB Rooms and isolate their Site and segment configuration. Reuse S until a branch edits it. Two separate Models can carry the same physical ID with different scenario data. Combining conflicting definitions into one Model fails with both sources.
- A whole Model is useful for validation and serialization. Until then, each Room is self-sufficient. The in-memory registry is derived from reachable assignments at the boundary. It must not keep deleted items alive or resurrect them on save.

## Rules to reproduce, with room for differences

**Construction and editing.** Normalize source IDs before comparing. Snapshot mutable builders once. Keep dictionary storage private, expose read-only iteration and explicit replacement, addition and removal. A shallow dictionary wrapper does not protect nested lists, geometry buffers, user data, enums, schedules or shared child devices. Test direct mutation and mutation of returned objects. An editable duplicate preserves the current ID until the caller creates an independent physical occurrence. Reassign the result only to intended outputs. Maintain the actual HB Room as the host and rebind its PH Spaces where required.

**What to share.** Share one protected configuration for a singleton. Use a collection for a plural assignment. When many Rooms receive the same large set, reference a shared membership once. Direct references are simpler for one system per Room. Preserve the actual relation if a worker supplies data to only one Room. Only Thermal Bridges currently have demonstrated gather-and-broadcast semantics. A Building Segment represents membership and certification. Its ID partitions the calculation and never acts as a catch-all resource namespace.

**Moves and branches.** (Phase 01 shipped Thermal Bridges without a transform cache: each HB Room transforms its runs, the same 315 × 113 cost as v1. Add a cache only if a budget requires it.) Honeybee calls HB Room transform hooks before Model hooks. A later cleanup cannot recover work already repeated by 315 Rooms. Return a new value for transformed geometry. Reuse a result for the same immutable source, operation and arguments. Cache shared children too when collections overlap. Keep caches local, bounded and out of HBJSON and persistent copies. The pilot holds one weak result and can keep one intermediate alive for a Move/prefix pair. Eviction may repeat work. It must never affect IDs, values or the number of geometric transformations applied to a coordinate. A partial unprefixed move retaining two geometries under one ID is a conflict.

**Physical copies.** For Thermal Bridges use the [tested prefix contract](COPYING.md). Apply the exact prefix to current identity with separate run and collection namespaces. Keep quantities constant. A second physical item increases the number of occurrences. A renamed display label never creates a new occurrence. Reusing a prefix on parallel paths and nesting that prefix are distinct operations. Preserve the pilot's deterministic encoding across runtimes. Recompute of a Create component may create new source IDs. Never promise correspondence across fresh solves. For other entities specify the root, owned children, external references and shared plant explicitly before enabling their copy hook. Never automatically rekey certification merely because geometry moved.

**Live revisions.** Two branches can contain different generations from one Create component while both sets have perfectly valid new IDs. The GH adapter tracks source and revision for an entire component execution, across tree iterations. A weak lookup bridges raw outputs to Add. The domain collection can reject mixed generic source revisions. Keep runtime document IDs, component instances, Data Dam handling and path logic in Grasshopper. No process-wide mutable resource store. No source attribute on the physical object. No session metadata in HBJSON. A completely stale group, custom duplicate or reloaded file may lack the evidence to diagnose this.

**Accounting.** Resolve all distinct physical items and source links before PHX merges HB Rooms. Resolve scope separately, then group only compatible target records. Two certified cases cannot each claim an entire common array. A central plant can legitimately serve two cases, but a defined allocation or an explicit refusal is required if the target would double count. The number of HB Room links supplies no allocation factor.

## Before adapting the pattern

Write a small truth table for the active entity with zero, one, repeated, overlapping and conflicting inputs. Identify the assignment cardinality, identity of children, order-sensitive fields, units, geometry transformations, effect of removing the last carrier, and the PHX destination keys. Identify the first operation that can irreversibly lose information. Put the regression there and at the output. Prefer separate type-specific behavior until a second implemented entity demonstrates genuinely shared mechanics.
