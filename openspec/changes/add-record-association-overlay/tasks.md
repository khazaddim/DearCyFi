## 1. Confirm implementation prerequisites after approval

- [x] 1.1 Obtain approval for the overlay proposal. Project owner approved on 2026-12-31. Treat removal of Native/Matched functionality from `add-quote-analytics-series` as decided, not an open design choice. Keep notebook integration deferred while retaining chart-owned APIs that the notebook-launched viewer can reuse later.
- [x] 1.2 Verify a supported DearCyFi/custom DearCyGui environment with runtime `DrawPlotLink`, explicit endpoint axis pairs and native independent-axis projection; establish native hidden-source gating and non-fitting overlay ownership. Verified 2026-12-31 in `.venv-dcg` (Python 3.14, `0.1.8+multicontroller.2`); see the design's prerequisite notes.
- [x] 1.3 Map all participating public series data mutations, chart registration/replacement/streaming and restore paths; distinguish data revision from projection-only updates. The quote proposal's Native/Matched selector/remapping removal is complete; the mutation map is recorded in the design. Notebook adoption remains deferred.
- [ ] 1.4 Create and review a standalone DearCyGui visual mockup for the association meta-series before implementing its renderer. Use offline synthetic data and overview/close-up states to explore multiple groups, whole-series legend visibility, quote/candle/analytics anchors, valuation markers, exact-ID emphasis, and missing/hidden/stale members. Explore a vertical tick for each group as part of its association design, including representation of a supplied valuation time without a Y value; make it an elongated vertical segment spanning a range of Y values rather than a single-value mark, and provide an interactive tick-length control so reviewers can try short and long extents; settle its default extent, placement, axis ownership and styling in the mockup. Do not anchor it to the plot bottom or introduce pan/zoom repositioning callbacks or a new DearCyGui capability for that purpose. Show link/highlight/marker/label styling and behavior under independent Y axes and a real gap; document the visual choices and runnable command. Keep it separate from the production renderer and demo; use the quote/analytics and Howell review-app mockups as workflow precedents, not dependencies.

- [ ] 1.5 Keep the standalone mockup focused on tooltip/inspector presentation review. Use representative static examples for early/late revisions and identical-payload repeats to review interval multiplicity, record-ID labels, receipt/revision metadata and separate record/group choices. Do not implement functional hover detection, datum-click integration, exact-ID binding/resolution or hidden/stale candidate rejection in the mockup. Implement those behaviors in the production desktop association demo under 2.1-2.4 and 3.3, and verify them under 4.1-4.3 and 4.5; do not offset records or change the existing datum-click payload.

## 2. Implement chart-owned exact associations

- [ ] 2.1 Add a registered data-bearing meta-series and immutable group/member/edge descriptors; accept lists of dictionaries with validation, own valuation markers/numeric data/descriptive unit labels, and whole-series legend/show behavior. Validate numeric and metadata structure, not unit meaning; use resolved X/Y coordinates and assigned axes without unit conversion, normalization or a unit allowlist. Add chart binding, publication, optional inspection, clear, candidate-query and status APIs; missing/empty edges remain highlight-only.
- [ ] 2.2 Add exact ordered record-ID bindings with registered-object and data-revision tokens. Invalidate on public data mutations, partial failed mutations, registration replacement/removal and chart restoration; require explicit rebind unless public bindings were opted into persistence and restored source identity/order validates.
- [ ] 2.3 Add focused renderer/adapter anchors for quote sides/midpoint, candle close/outline, analytics estimate/explicit actual/reference, Q05/Q25/Q50/Q75/Q95 and Greek candle open/high/low/close/midpoint/outline. Cover modes, missing values, legend/show and axes without scraping or duplicated geometry; do not infer a reference is actual or generate links.
- [ ] 2.4 Define the opt-in resolver/publication contract for other registered series and exercise a scalar econometric consumer. Unsupported lifecycle/roles report explicit statuses; never substitute a nearby record.
- [ ] 2.5 Build each meta-series' logical legend item and lazy drawing layer with one native plain undirected `DrawPlotLink` per declared visible edge and member-axis-bound highlights. Use the reviewed visual mockup as the styling reference; relationship edges remain passive/non-fitting and own markers may opt into fit/inspection. Suppress only unavailable members/incident edges with diagnostics.
- [ ] 2.6 Integrate discrete projection/axis/mode/visibility refresh and final-state transaction notification. Transform-only navigation requires zero Python connector work; source dates/identity survive collapse/restore, and own valuation markers use the existing chart collapse map, never a second collapse.
- [ ] 2.7 Gate native link activation without import-time dependency or ordinary chart regression; keep relationship edges passive and outside drawing history. Dispose drawings/listeners safely on clear, replacement, restoration and chart deletion.
- [ ] 2.8 Add the explicit `record-association-meta-series` snapshot kind and allowlisted fields; persist ordered data, own marker/numeric inputs, whole-series visibility and opted-in public bindings, not active inspection/private host records. Revalidate source order/identity and report unresolved bindings without dropping definitions; preserve ordinary series visible-on-reopen behavior.

## 3. Deliver the portable desktop association view

- [ ] 3.1 Add an opt-in desktop view using one chart with option premium on Y1, SPY on Y2 and selected Greek/IV on Y3. Keep existing chart defaults, linked quote panes and notebook-launch application unchanged; explain unavailable capability on older builds.
- [ ] 3.2 Supply deterministic synthetic tastytrade-shaped full datasets and preselected quote/candle and revision groups, nearby unused records, equal-time revisions, changed-then-identical-payload repeats, missing early records and Greek candle/midpoint members. Include separate host valuation markers/numeric data and preserve real coordinates.
- [ ] 3.3 Add whole-meta-series legend/show controls, direct group-ID selection, optional inspection emphasis/Clear and existing datum-click resolution. Display all published groups by default; offer candidate groups for multiple membership and exact-ID access to coincident records without offsets. Add overlap-aware hover tooltips and click candidate inspection: disclose same-interval revision counts, distinguish the hit record from other candidates, preserve identical-payload repeats, and show exact IDs, values and receipt/revision metadata before explicit record/group choice.
- [ ] 3.4 Add a separate real-gap, collapse-enabled fixture for association navigation checks without enabling collapse in the existing elapsed-time-only workspace. Document the host-owned study-shaped policy and unknown broker valuation times, without treating it as a core matching rule or provider finality.

## 4. Focused automated and rendered acceptance

- [ ] 4.1 Test exact ID resolution, duplicate ID/length/edge validation and atomic failure, absent/empty edges, empty groups/clear, multiple groups/meta-series, whole-series hiding, own numeric/valuation inputs, unsupported roles and partial renderability; verify only declared exact members/edges appear.
- [ ] 4.2 Test direct public updates/setters as well as chart publication, append/update, reorder, same-length/time/value replacement, dataset/generation mismatch, removal, explicit rebind, snapshot restore and failed mutation/restore paths. No old ID may address a new row; unaffected members and edges survive isolated invalidation.
- [ ] 4.3 Test source/current coordinates, collapse/restore/rollback, own markers, axes and renderer geometry; quote eligibility; distinct actual/estimate/reference and Q05/Q25/Q50/Q75/Q95; missing midpoint and partial/signed Greek candle roles; legend/show and mode/axis toggles.
- [ ] 4.4 Drive the actual DearCyFi association view in the supported native runtime: independently pan/zoom Y2 and Y3, pan/zoom X and resize, then collapse/restore the gap. Observe endpoints attached in the first frame with changed transforms and instrument zero overlay connector-reposition/rebuild callbacks during transform-only navigation.
- [ ] 4.5 Verify exact quote/candle/revision/repeat and missing-early selection, ambiguous click choices and coincident ID selection in the rendered view. Exercise overlap-aware tooltips and clicks for distinct early/late values and exactly coincident repeats; verify multiplicity, exact-ID choice, receipt/revision metadata, same-interval versus geometric-overlap distinctions, and stale/hidden candidate rejection. Compare overview/close-up rendering to the reviewed mockup; verify whole-meta-series hiding, source hiding and Greek mode/midpoint absence; relationship edges preserve fit, datum clicks, tooltip/drawing-tool arbitration and source times.
- [ ] 4.6 Run focused ordinary chart and datum-click checks on a real older build without `DrawPlotLink`, plus explicit opt-in activation failure; confirm capability absence does not prevent import/construction or silently create a fallback connector.
- [ ] 4.7 Verify save/open preserves meta-series data and visibility, optionally saved public bindings, and excludes active inspection/private drawings. Test hidden/shown round trips, invalid kinds/fields and stale bindings, rollback and ordinary series visibility; run focused lifecycle/chart/click/axis/collapse regressions.

## 5. Document and deliver

- [ ] 5.1 Document public group/anchor/lifecycle APIs, list-of-dictionaries publication, own data/marker fields and units, whole-series visibility, snapshot binding policy, optional runtime capability and the portable demo walkthrough; distinguish selected-together from simultaneity, calculation lineage and unknown broker valuation time. Document host-owned IDs and the register/bind/publish flow, including deferred notebook preparation without a registration-retrieval round trip; do not implement notebook integration or prescribe its transport/schema.
  Include the recommended one-publication-UUID/one-series-UUID/sequential-row-ID
  convention and the future notebook preparation pseudocode from the design.
  Preserve IDs with source snapshots; distinguish independent reload from restore,
  and optional content fingerprints from observation identity. This documentation
  does not authorize notebook launcher, protocol, transport or application changes.
- [ ] 5.2 Run strict non-interactive OpenSpec validation for this change and the amended quote/analytics change; mark only implemented and verified tasks complete.
- [ ] 5.3 Publish the tested demo revision and parent gitlink with the library implementation, without modifying the upstream demo, notebook application or vendored packages.

## Acceptance trace

| Handoff check | Coverage |
| --- | --- |
| 1. Exact selected quote/candle records, nearby unused/revisions, Greek glyph and midpoint | 2.1-2.5, 3.2-3.3, 4.1, 4.3, 4.5 |
| 2. Independent Y2/Y3, X/resize, real-gap collapse/restore, unchanged fit/source times | 2.6-2.7, 3.4, 4.3-4.5 |
| 3. Hidden series, disabled Greek mode, missing midpoint, replacement/reorder | 2.2-2.6, 4.2-4.3, 4.5 |
| 4. Older-build ordinary charts/clicks and explicit missing capability | 1.2, 2.7, 3.1, 4.6 |
| 5. Quote/candle versus revision group, changed versus repeat, missing early | 3.2-3.3, 4.5 |
| 6. Data-bearing meta-series, many groups, whole visibility, own markers/numbers and snapshot round trips | 2.1, 2.5-2.8, 3.2-3.3, 4.1, 4.3, 4.5, 4.7 |
| 7. Standalone visual mockup reviewed before implementation and compared with rendered output | 1.4, 2.5, 4.5 |

All implementation tasks remain pending. Proposal validation alone does not
complete runtime, visual or compatibility acceptance.
