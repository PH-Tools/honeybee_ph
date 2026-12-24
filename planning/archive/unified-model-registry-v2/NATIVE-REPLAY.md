# Thermal Bridges in native Grasshopper components

DATE: 2026-12-20
STATUS: Prototype tested locally in Rhino 8 and Grasshopper 1
AUTHOR: Codex
ISSUE: [Grasshopper #118](https://github.com/PH-Tools/honeybee_grasshopper_ph/issues/118)

**Keep the existing component order for the pilot. Block mixed-version exports.** The saved components worked with the collection API behind them. An old PHX converter can still produce a Zone with no runs when the new reader has restored them correctly.

## Existing definition

A detached replay used a saved tutorial definition. Its three Create Thermal Bridges components feed a Merge, then Add Thermal Bridges to Rooms. The replay retained the original parameter panels, Merge, connections within this block, and saved Bldg Segment → HB Model connection. Create and Add matched installed scripts. The older Bldg Segment has 18 inputs and the installed one has 20. Both called the new worker successfully.

Four synthetic HB Rooms replaced the upstream envelope branch. Three 3 m polylines replaced the Rhino layer queries. Add fed the saved Bldg Segment directly, bypassing intermediate equipment and schedule components. The test appended stock HB Move and file I/O. This checks a saved subgraph, with its actual scripts and ports. It does not cover an entire production definition, layer events, automatic installer updates or arbitrary data trees.

All three negative psi-values survived the original unit conversion. The Model retained one shared collection across four HB Rooms. All three starts moved from X = 0 to X = 10 m, with the source unchanged. Both Model dump settings produced three runs in PHX and a total of −0.65941 W/K on the synthetic geometry. The three runs remained distinct with PHX grouping on or off for this case.

## Reproducible example

In the Grasshopper worktree, open `examples/Thermal Bridges - Native.gh` for the current installation. For a developer comparison use `scripts/replay_thermal_bridges.py` in Rhino 8 ScriptEditor with Python 3. Use a **test-only Rhino process**, one empty unsaved document in metres, Grasshopper loaded and no definitions open. A second Rhino document or MCP slot can share the same process with a project. The developer script uses a detached document, a temporary output directory and an isolated IronPython engine. It recompiles the saved code in private scopes on the detached GhPython instances. It depends on private GhPython fields and checks the example digest. Recheck it after Rhino updates. Normal use of the example needs no such mechanism.

The example has four HB Rooms and three 3 m runs at 0.10 W/(m·K). All ten saved HB and HBPH scripts matched installed components when reopened. There are no worker wrappers on this canvas. The test first solves with installed packages, then checks the prototype package origins, script outputs, HBJSON reload and actual transformation count.

| Input to Add | Runs after gathering | Distinct collections on four Rooms | Run move calls | Reloaded total |
|---|---:|---:|---:|---:|
| All four Rooms | 3 | 1 | 3 | 0.90 W/K |
| List Item 0, rejoined with the three culled Rooms | 3 | 1 | 3 | 0.90 W/K |

Both solves change only the detached wiring. The native replay also checks both Model storage modes, unabridged standalone Rooms and the legacy warning. The once-per-run result applies to this sequential move. It does not guarantee the same work count after interleaved operations or cache expiry.

## Physical copies with native HB Move

**A prefix can change ψL even when the HB Room count stays constant.** Replacing one gathered HB Room with its prefixed copy left the other three carrying the original runs. The moved Room brought all three runs back as new physical occurrences. Replacing all four Rooms with the same prefix on two separate paths preserved the original total.

The dedicated `scripts/replay_thermal_bridge_prefixes.py` replay used Rhino 8 and GH1 in a new empty process. It loaded the unchanged `Thermal Bridges - Native.gh` sample and read a second HB Move 1.10.0 from the same saved component with fresh instance IDs. Native panels supplied prefixes. List Item and Cull Index split the Room list. Both Moves ran their original code. The prototype packages came from the sibling worktrees via private IronPython scopes. Only the detached wiring changed. All live Honeybee values were inspected inside IronPython.

Each source set had three distinct runs totaling 9 m and 0.90 W/K. Each Move translated by +10 m along X. The first four tests exported only the last Move output, with the source and both Move outputs compared live. The remaining cases exported the reassembled HB Model. Each X value below represents one set of three runs.

| Case | HB Rooms | X positions (m) | Physical runs | ψL (W/K) |
|---|---:|---|---:|---:|
| Two Moves without prefixes, original IDs retained | 4 | 20 | 3 | 0.90 |
| `B` then `B` in series, three distinct generations including source | 4 | 20 | 3 | 0.90 |
| Two parallel `B` branches from the same Model, identical IDs | 4 | 10 | 3 | 0.90 |
| Parallel `B` and `C`, distinct IDs at coincident geometry | 4 | 10 | 3 | 0.90 |
| Keep original four plus one gathered Room copied twice in series | 6 | 0, 10, 20 | 9 | 2.70 |
| Keep original four plus one gathered Room copied once | 5 | 0, 10 | 6 | 1.80 |
| Replace one gathered Room and keep the other three | 4 | 0, 10 | 6 | 1.80 |
| Keep original four plus split 1 + 3 copies with `B` on both paths | 8 | 0, 10 | 6 | 1.80 |
| Replace all four with split 1 + 3 copies using `B` | 4 | 10 | 3 | 0.90 |
| Keep original four plus split 1 + 3 copies using `B` and `C` | 8 | 0, 10, 10 | 9 | 2.70 |
| Before Bldg Segment, add copies of the three unassigned Rooms | 7 | 0 | 3 | 0.90 |
| Before Bldg Segment, add a copy of the Room carrying the runs | 5 | 0, 10 | 6 | 1.80 |

All twelve cases passed twice on the final runner. HB Dump Objects and HB Load Objects preserved Room membership, run IDs, geometry starts, length, ψ, quantity, classification and fRsi. Independent PHX conversion of all twelve native files preserved the run IDs with grouping off. With grouping on, each file produced three reporting rows and retained the same quantity-weighted length and ψL. These were synthetic identity and accounting checks. Some copies intentionally coincided.

**Negative control.** Both parallel Moves received the same HB Room with `B`. On reassembly, HB Dump Objects rejected the duplicate HB Room assignment. There was no new HBJSON and HB Load Objects returned no Model. HB Move alone cannot know whether two branches will be combined. The test clears the temporary output before each solve. It does not establish whether a previously exported file would be removed.

The prefix replay uses the shared startup guard. Its results apply to the small saved example and the prototype worktrees. They do not establish installer compatibility, other building systems or the separate consolidated Data Dam replay.

## Partial recomputation and held Rooms

The native script now calls `NewSolution(False)` after expiring a single input. It retains the original and moved Models and checks their values on each subsequent solve. The one-Room split and the direct four-Room connection both passed.

| Edited input | Result |
|---|---|
| Segment name | New Model, same source collection, zero new Thermal Bridge moves while the previous moved result remained alive |
| Move vector from 10 m to 20 m and back | Upstream Model reused, three run moves at 20 m, original geometry unchanged |
| One of three Create panels from 0.10 to 0.20 W/(m·K) and back | Two original IDs remained. Three runs after reload, 1.20 W/K and then 0.90 W/K. |

A separate synthetic stress run expanded the first Create input to 111 parallel 3 m curves, keeping the two other Create inputs at one each and the HB Room count at four. Changing the first list's common ψ from 0.10 to 0.20 W/(m·K) regenerated all 111 IDs in that list. The other two IDs survived. The new Model kept one shared collection. HB Move performed 113 run transforms and the reloaded file contained 113 runs at 67.20 W/K. Combining one previous Room with three current Rooms triggered the revision check. This was a separate experiment, outside the default replay script.

**Reproduced failure.** After Add assigned all four HB Rooms, a native Data Dam held the first. The other three went directly to Bldg Segment. Editing one ψ-value reran one Create component. Its worker generates new run UUIDs on every execution. The old and current versions both reached the union with different IDs. The resulting file reloaded with four runs and 1.50 W/K instead of three and 1.20 W/K. Returning ψ to its original value still gave four runs until the dam released.

**Initial check.** The first pilot put a source revision on each Thermal Bridge. It identified each list by document, component and iteration. It blocked the simple held-Room case, but failed when the order of branches changed. The next experiment replaces this approach.

## Grasshopper data trees

The native probes passed real tree data through a saved Create, Add, Bldg Segment, HB Model, HB Move, HB Dump Objects and HB Load Objects. Four synthetic HB Rooms and parallel 3 m edges at ψ = 0.10 W/(m·K) made both duplication and geometry errors measurable. Bldg Segment gathered a flattened Room list.

| Input pattern | Observed result |
|---|---|
| Four grafted edges and four grafted Rooms | Four Rooms and four runs through reload |
| Four edge branches flattened at Add, four flat Rooms | Four Rooms and four runs through reload |
| Simplify and match four branches | Four Rooms and four runs through reload |
| Single list of four edges repeated across four grafted Rooms | Four Rooms and four runs after gathering |
| Two edge branches with four grafted Rooms | Four Rooms and two distinct runs after gathering. Unequal branch counts can be intentional. |
| Four edge branches with one flat list of four Rooms | Sixteen Room entries with four unique IDs reached the original file. The revised Bldg Segment rejected the repeated Rooms. |
| Five edge branches with four grafted Rooms | Five Room entries with four unique IDs reached the original file. The revised Bldg Segment rejected this case too. |

**Reordering exposed a silent error.** A native Data Dam held the first assigned Room. Three others continued to update. Reversing which edges occupied paths 1 through 4 shifted the original first edge into a different iteration. Under the previous check, the reloaded Y coordinates were `[0, 0, 1, 2]` m. The correct set was `[0, 1, 2, 3]` m. Both results gave four runs and 1.20 W/K. Counts and heat loss alone cannot prove correct assignment.

**Revised boundary.** The Grasshopper adapter creates a revision on the first iteration in the component's local scope. All later iterations in that execution share it. The source key uses the live document and component instance. Branch paths and iteration numbers stay out of identity. The revised component rejected the stale merge. Releasing the dam restored four Rooms and four runs.

Between Create and Add, the adapter uses a module-local weak lookup from the original Python run to two strings. It holds no model or document. Add copies distinct source/revision pairs onto the collection as immutable, temporary metadata. Honeybee-PH only checks that two versions of a source cannot coexist. It carries those pairs through collection unions and transforms. Individual Thermal Bridges carry no revision. Neither the lookup nor the pairs enter HBJSON. Grasshopper workers supply the Data Dam and tree-matching advice. Model serialization also rejects repeated IDs among Rooms carrying collections.

**Scope and limits.** The weak lookup follows raw objects by identity. Replacing them with custom duplicates before Add, reloading the worker module, rebuilding a collection from bare values or passing through HBJSON loses that context. An entirely stale branch or an emptied source can leave no pair to compare. Test repeats of the same component in clusters and partial tree matching separately. A flattened common list is the simplest route to one shared assignment at Add. Several Add invocations can create distinct snapshots before Bldg Segment gathers them.

**Host safety.** A supplemental diagnostic passing branch items between Python runtimes coincided with a Rhino 8 process crash after the above native comparisons. The exact cause is unknown. The replay now checks for other open documents and avoids that diagnostic. The prefix replay passed the startup guard in an empty test process. The separate consolidated Data Dam and tree replay still needs verification in isolation.

## File boundaries

| Object passed to HB Dump Objects | `abridged_` | Observed after HB Load Objects |
|---|---|---|
| HB Model | False | Three runs, moved coordinates, four HB Rooms |
| HB Model | True | Same result |
| Four individual HB Rooms | False | Three runs per Room, with complete definitions in each independent object |
| Four individual HB Rooms | True | Four HB Rooms returned, zero runs |

HB Dump Objects tries `to_dict(abridged=...)` and falls back to `to_dict()` for a Model. Honeybee Core writes the Model's Rooms abridged in either case. The PH extension writes and resolves the collection table. The opt-in compact registry is a separate choice.

An isolated abridged Room carries only an ID. Core's `Room.from_dict` skips extension loading for `RoomPropertiesAbridged`. The extension therefore has no callback in which to reject a detached fragment. HB Dump Objects gives a generic warning for individual Rooms. It still writes the fragment. Recommend an explicit guard in the exporter for this combination. No upstream component was edited.

## Reader and converter combinations

| Writer | Honeybee-PH reader | PHX converter | Result |
|---|---|---|---|
| Default Model | Original | Original | Three of three runs in the saved tutorial replay |
| Default Model | Prototype | Prototype | Three of three runs in both examples |
| Default Model | Prototype | Original | Native example had three live runs. A warning appeared and the exported Zone had **zero**. |
| Standalone unabridged | Original | N/A | Three of three runs in each HB Room |
| Compact Model | Original | Original | Zero of two runs in the earlier overlapping-membership test |

The v2 target is a coordinated Honeybee-PH, Grasshopper and PHX installation. Check the loaded package capabilities at runtime and stop with an upgrade instruction on incompatible combinations. The version gate is planned. The Grasshopper installer can manage the package set. The converter may run in a different process.

Keep v1 HBJSON readable with that v2 stack. The new PHX regression loads the existing pre-collection `Multi_Room_Complete.hbjson` fixture, reads seven runs from its segment and checks run IDs, ψ, quantity, fRsi and the total 1.32159 W/K with grouping both enabled and disabled. No v1 runtime or user migration step is needed for that file.

Ship updated readers and converters together before enabling collection writes. Check the PHX capability in the process doing the conversion and reject incompatible combinations before generating output. A warning is useful for interactive migration but insufficient for unattended exports. Compatibility projection preserves the v1 segment union. Old readers cannot recover which subset received a later addition.

## Remaining failure cases

- Cull the only carrier before gathering and its additions disappear. Prefer sending every intended Room through Add. A later subset addition belongs only to its carriers until the next gather.
- An original and a moved version of one physical run in the same Model conflict. Separate scenarios may retain the same IDs. A copied building intended to coexist needs fresh physical IDs.
- Invalid membership, duplicate runs, missing definitions, ambiguous legacy collisions and unsupported schema versions must fail. The tests exercise malformed files. A removed reference on one Room can still look like an intentional omission when other Rooms retain that collection.
- Test nested clusters, separately loaded Room files, multiple certified segments, custom components that mutate the old dictionary and matched installed exporters before release. Separate Room files have no shared loader to restore identity across files.
- Follow the [phase tracker](STATUS.md) for work beyond Thermal Bridges. The [pilot](PROTOTYPE.md) describes the bounded cache and PHX limitations. [Migration examples](REFERENCE.md#script-migration) cover the Python API.
