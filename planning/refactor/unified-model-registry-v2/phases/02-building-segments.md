# 02 · Building Segments and Certification

DATE: 2026-12-20
STATUS: Scoped
AUTHOR: Codex with Ed May
ISSUE: To file before phase 02 starts · [required procedure](../ISSUES.md)

[Tracker](../STATUS.md) · [Common gates and evidence record](../PLAN.md#repeat-for-each-numbered-entity) · [API migration](../RELEASE.md#deprecation-contract-for-every-entity)

**Before starting.** File a new phase 02 GitHub issue, link the umbrella, phase 01 and the source issues below, then record its URL above and in the [tracker](../STATUS.md). Add the reciprocal links before starting technical work.

**Why this phase matters.** [HB #177](https://github.com/PH-Tools/honeybee_ph/issues/177) describes duplicated segments with identical IDs. [HB #184](https://github.com/PH-Tools/honeybee_ph/issues/184) and [HB #161](https://github.com/PH-Tools/honeybee_ph/issues/161) record nested aliasing of factors, metadata and certification enums. [PHX #269](https://github.com/PH-Tools/PHX/issues/269) gives the downstream certification partition. Keep these regression cases distinct from deliberate creation of a new assessment.

**Goal.** Protect shared Building Segment configuration while retaining real certification membership. One HB Room has one segment. Two unrelated default segments with equal values remain distinct.

**Carried from phase 01.** PHX's certification map is last-write-wins by HB Room ID, so an uncertified HB Room reusing a certified HB Room's ID can drop that segment before the Thermal Bridge ownership check ([review on PHX #278](https://github.com/PH-Tools/PHX/pull/278)). Reject ambiguous HB Room IDs before building the map. The phase 01 native replay also showed repeated HB Room IDs (a Bldg Segment fed the same Rooms twice, or two copies of one Room) reaching HBJSON without an error; decide where to refuse them. Also carry the Grasshopper Add Thermal Bridges help-text update if phase 01 has not done it.

## Follow the group

Site, climate, PHI and Phius options → Bldg Segment → selected HB Room copies → Model segment definitions → certification scope → Variants, shading and settings.

- **Honeybee-PH.** Inspect `honeybee_ph/bldg_segment.py`, `site.py` and `properties/{room,model}.py`. Reconcile the v1 segment table and `ph_bldg_segment_id` before changing storage. Compare equal IDs by durable content, independently of TB membership. Isolate nested Site/climate, setpoints, peak data, conversion factors, certification settings and user data. Retain dwelling and level counts, summer ventilation, exposure, material flags and mechanical room temperature. Ordinary duplication retains group identity. An explicit new assessment needs its own ID. Prefixing Rooms alone cannot mean “certify separately.”
- **Grasshopper.** Inspect `building_segment.py`, `climate_site.py`, `cert/Phi.py`, `cert/Phius.py` and `building_set_project_data.py`. Preserve old summer bypass argument positions and defaults. Allow group assignment late in the definition. Apply edits to a returned group with one shared configuration. A Room on a sibling branch retains its prior configuration. Keep the thermal gather from phase 01 and avoid spreading other attachments.
- **PHX.** Trace `_certification_scope.py` through `create_project.py` and `create_variant.py`. Derive group order from source order. Preserve non-certified neighbors for shading and adjacency, exclude their loads and credit where required. Compare actual certification fields, site and factors per Variant. Keep current behavior when no certified group exists.

## Prove it

- Four independently initialized Rooms retain four explicit memberships. Group them and expect one. Two groups with identical labels but distinct IDs produce two certified Variants. Mark one non-certified and expect a single Variant plus neighbor geometry.
- Branch one group into different climates, mutate nested data in one output, transform and save twice. Inputs and bypasses must be unchanged. Reunite conflicting copies under one ID and reject before selecting a winner.
- Load old embedded segments, missing optional factors, absent flags and explicit `False`. Reject a referenced definition lost by an old writer. Preserve v1 semantics for missing data. Compare dwelling count, occupancy and a shared 12,000 kWh/yr Process allocation across one, two and ten HB Rooms.
- Inventory direct assignments to `ph_bldg_segment` and nested settings. Give warning-backed replacement examples for any changed edit path. Prove that configurations can be revised without reconstructing the GH graph.

Update the [tracker](../STATUS.md) with all three revisions, actual results and open questions. Keep the changes on the integration branches. Next after review — [Foundations](03-foundations.md).
