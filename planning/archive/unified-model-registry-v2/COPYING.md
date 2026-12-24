# D2 · A design alternative or a second physical building?

DATE: 2026-12-20
STATUS: Option B implemented for Thermal Bridges in local prototype worktrees
AUTHOR: Codex
ISSUE: [Grasshopper #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118) covers overlapping assignments. This experiment concerns only Thermal Bridges.

**Production status (2026-12-21).** [Phase 01](phases/01-thermal-bridges.md#phase-01-record) implemented this pattern with simplifications Ed approved: v2 writes only v2, v1 migrates on load (no `promote_legacy_thermal_bridges`), no weak transform cache, no live source revisions and no compatibility projection. Read this page as the pilot's record.

**Use one nonblank prefix per physical placement.** A second HB Model for a design scenario can use the same Thermal Bridge IDs. For two buildings on one site, prefix the copy. The stock HB Move 1.10.0 script calls `duplicate()`, `move(vector)` and then `add_prefix(prefix)` when connected. The last call reaches each HB Room's PH extension. No Model, tree traversal, extra component or interpreter-wide mapping is needed to issue consistent IDs.

## Option B in the prototype

| Operation | Result for Thermal Bridges |
|---|---|
| Duplicate, edit display names, move without a prefix, rotate or convert units | Retain run IDs. Keep design alternatives in separate Models. |
| Add a run on a branch | New membership. Existing runs retain their IDs. |
| Prefix separate Rooms with `B` | Copy each Room's current assignment. Equal inputs produce the same IDs even on different paths. |
| Prefix the same source independently with `B` again | Same placement. Use `C` for a third building. |
| Prefix the output of `B` with `B` again | Another placement. The HB Room becomes `B_B_R0`. A single literal `B_B` can yield the same HB Room name but different Thermal Bridge IDs. |
| Pass an empty or whitespace-only prefix | Preserve Thermal Bridge IDs. Honeybee may still change the HB Room name. Leave the input disconnected for scenarios. |

`ThermalBridgeCollection.prefixed` computes UUID5 from a fixed namespace, a kind (run or collection), exact prefix text and the current ID. UTF-8 hex fields avoid ambiguous separators and work with both UUID libraries. A run key excludes the Room, segment, membership, coordinates and tree path. For {a,b} and {a,b,c}, both prefixed assignments contain the same a′ and b′. The one-result weak cache can save work on adjacent calls. Eviction or independent HBJSON loads can cost extra allocations without changing identity. New Create solves that issue new input UUIDs also produce new copy IDs.

Only the IDs change during prefixing. Quantity, display name, geometry, ψ, fRsi, classification, metadata and live source revisions carry forward. Prefixing does not create a new Building Segment or change certification. Use separate segments explicitly for separate assessments. A naming-only use of `add_prefix` on existing assignments now has physical consequences. Prefer editing display names for labels.

## What a subset means

**A prefix copies all runs currently assigned to each selected HB Room.** The Room cannot infer geometric ownership. The Grasshopper worker test starts with two shared runs on A and B, and one run on C.

| Branch rejoined with the original | Distinct runs after Bldg Segment |
|---|---:|
| Copy A and B before gathering, on independent paths with the same prefix | 5 |
| Gather A, B, C first. Copy just A with a new prefix | 6 |
| Gather those six, then copy one output with another prefix and rejoin | 12 |

Prefer copying floors before gathering building-wide runs. Add the building-wide runs once downstream. For another whole building, branch from the original building each time. Applying a prefix in place to some Rooms and then the rest is deterministic too. With three original runs and two shared on the first selected Room, the intermediate union contains five. Once all Rooms have the prefix, only the three copied runs remain.

A repeated prefix on two copies of the same Rooms can collide. HBJSON assignment checks and live PHX conversion reject duplicate HB Room IDs. Different placements of the same run ID with conflicting geometry also fail. If the Room IDs differ and the same run IDs and values coincide, the data describes ordinary sharing. No local check can infer that two buildings were intended. Choose distinct prefixes up front.

## Prototype evidence

- **Full copy.** The synthetic 315-Room case shared 113 runs. In standalone IronPython 2.7 using the Rhino distribution, the HB Move call sequence transformed exactly 113 runs before prefixing. Both HBJSON modes reloaded 630 Rooms, 226 runs and two shared collections. The CPython reverse order also gave 113 moves. This scale test ran outside Rhino.
- **Interleaved work.** Moving and immediately prefixing one Room at a time originally repeated 113 moves on each of 12 Rooms, or 1,356 moves. The prefixed collection now keeps one intermediate result alive so the next Room can reuse it. The same loop took 113 moves across 315 Rooms in both runtimes, with one live copied collection. The focused tests cover both operation orders, two consecutive prefixes, overlapping membership and garbage collection. Longer chains and alternating inputs may still recompute.
- **Runtime parity.** The first JSON-based ID encoding failed on a non-ASCII prefix under IronPython. The current encoding matched CPython 3.10 for `B` and `Étage_二`. The runtimes also agreed on nested prefixes, subsets, overlap, legacy promotion and both HBJSON modes.
- **Conversion.** The two-Room overlap case below passed with the implemented prefix alone. In one Variant the result was 6 runs and 1.80 W/K. Independent certified segments yielded 3 runs and 0.90 W/K apiece. The PHX regression with a quantity-two run gave 15 m and 1.50 W/K for a partial copy, 18 m and 1.80 W/K for the full copy, before and after grouping. Reusing the prefix on coincident copies initially returned half the intended total in live PHX. The converter now checks HB Room IDs before merging when certified Rooms carry collections.
- **Legacy.** Read v1 as before. Run `model.properties.ph.promote_legacy_thermal_bridges()` once on a working Model before branching. It replaces segment dictionaries with shared Room assignments and preserves existing Room additions. Direct prefixing with unpromoted runs raises an actionable error. Isolating the seven fixture runs gave 14 physical runs and 2.643175 W/K after copying. Combining the complete fixture still fails reload on conflicting ventilation IDs in both modes. This pilot covers Thermal Bridges alone.

See the [focused suites](PROTOTYPE.md) and [migration guide](REFERENCE.md#script-migration). The [native HB Move replay](NATIVE-REPLAY.md#physical-copies-with-native-hb-move) verified twelve placements and one rejected duplicate. Replacing just one of four gathered Rooms doubled ψL while the Room count stayed constant.

## Historical evidence before Option B

Headless CPython using Honeybee-PH `427eecc`, Grasshopper `28735cd` and PHX `bc698e8`. Inspected the saved HB Move 1.10.0 script and exercised its Python call sequence. No Rhino session was launched. The tests used synthetic inputs and the existing PHX legacy fixture. No package or façade behavior changed.

The small model had two HB Rooms in one certified segment with overlapping assignments as above. Each physical run was 3 m at 0.10 W/(m·K), quantity one, with a different display name for each run. The second placement was 20 m along X. The diagnostic remap was external to the packages.

| Test | Observation |
|---|---|
| Separate Models, same run IDs | Both gave 3 runs, 9 m, 0.90 W/K. Changing one continuing run to 0.20 raised only the alternative to 1.20 W/K. |
| Moved and prefixed, then combined without remapping | HBJSON rejected conflicting collections. Live PHX rejected conflicting run geometry. |
| Prefixed and coincident, same IDs | Both paths returned 3 runs, 0.90 W/K. A physical copy would be undercounted. This was an identity test only. |
| Change collection IDs alone | Both paths rejected conflicting run geometry. |
| Change physical IDs alone | Live PHX counted 6 runs. HBJSON rejected reused collection IDs with different membership. |
| Remap separately per Room | Both paths counted 8 runs, 24 m, 2.40 W/K. Two shared runs were counted twice in the copy. |
| One mapping per building, same certification | 6 runs, 18 m, 1.80 W/K in one Variant. |
| One mapping per building, separate certifications | Two Variants, each with 3 runs, 9 m, 0.90 W/K. |

The successful cases passed live PHX conversion and file-based conversion through both compatibility and compact HBJSON. PHX grouping condensed the six runs in one Variant to three reporting rows and preserved 18 m and 1.80 W/K. Check physical counts before grouping. Check total quantity-weighted length and ψL afterward. The grouped key omits fRsi, so the totals cannot prove preservation of distinct temperature factors.

A larger synthetic test used 315 HB Rooms sharing 113 runs. The prefix and physical remap occurred before moving the copy. The move performed 113 run transforms. Both HBJSON modes reloaded 630 distinct HB Room IDs and 226 runs in two shared collections, 113 at each X position. The large test stopped at HBJSON reload.

### Legacy edge case

The existing `Multi_Room_Complete.hbjson` loaded seven runs. Simply combining a moved, prefixed duplicate with the original produced a segment conflict at save. Direct PHX conversion returned only seven runs. The same failure reproduced with just the seven legacy Thermal Bridges on synthetic Rooms. Promoting the assignments and remapping the second set produced 14 runs, 264.317526 m and 2.643175 W/K in both HBJSON modes and through PHX. Grouping gave seven reporting rows with the same totals.

When tested on the complete legacy fixture, remapping only Thermal Bridges left a separate ventilation identity conflict on reload. The Thermal Bridge experiment does not establish that the complete building can be instanced safely. Keep the public whole-building operation pending. Reading a v1 Model and creating an additional physical building from it are separate capabilities.
