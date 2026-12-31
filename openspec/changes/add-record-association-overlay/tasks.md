## 1. Confirm implementation prerequisites after approval

- [ ] 1.1 Obtain approval for the overlay proposal. Treat removal of Native/Matched functionality from `add-quote-analytics-series` as decided, not an open design choice. Keep notebook integration deferred while retaining chart-owned APIs that the notebook-launched viewer can reuse later.
- [ ] 1.2 Verify a supported DearCyFi/custom DearCyGui environment with runtime `DrawPlotLink`, explicit endpoint axis pairs and native independent-axis projection; establish native hidden-source gating and non-fitting overlay ownership. Record any upstream limitation before proceeding rather than narrowing acceptance.
- [ ] 1.3 Map all participating public series data mutations, chart registration/replacement/streaming and restore paths; distinguish data revision from projection-only updates. Coordinate the required Native/Matched selector/remapping removal in the quote proposal; notebook adoption of the association machinery remains deferred.

## 2. Implement chart-owned exact associations

- [ ] 2.1 Add immutable group/member/edge descriptors and the keyword-oriented chart binding, definition replacement, activation, clear, candidate-query and status APIs; validate IDs, row counts, datasets/generations and edges atomically. Missing/empty edges remain highlight-only.
- [ ] 2.2 Add exact ordered record-ID bindings with registered-object and data-revision tokens. Invalidate on all supported public data mutations and partial failed mutations that changed data, registration replacement/removal and chart restoration; require explicit rebind, including same-length/equal-time/equal-value replacements.
- [ ] 2.3 Add focused renderer/adapter anchor hooks for quote bid/ask/eligible midpoint, primary/supplemental candle close and actual body outline, analytics estimate, Greek candle close/glyph and supplied Greek midpoint. Cover component modes, missing inputs, native legend/show and enabled-axis state without private-child scraping or duplicated geometry formulas.
- [ ] 2.4 Define the opt-in resolver/publication contract for other registered series and exercise a scalar econometric consumer. Unsupported lifecycle/roles report explicit statuses; never substitute a nearby record.
- [ ] 2.5 Build the lazy chart-owned non-fitting, non-legend and passive overlay with one native plain undirected `DrawPlotLink` per declared active edge and member-axis-bound highlights. Suppress only unavailable members and incident edges, with host diagnostics.
- [ ] 2.6 Integrate discrete projection/axis-assignment/mode/visibility refresh and final-state transaction notification. Transform-only pan/zoom/resize and independent axis gestures require zero Python connector repositioning or rebuilds; source dates and record identity survive collapse and real-time restore.
- [ ] 2.7 Gate activation on native capability without import-time dependency, fit changes, hit targets, drawing-history entries or snapshot fields. Dispose drawings/listeners safely on clear, replacement, restoration and chart deletion.

## 3. Deliver the portable desktop association view

- [ ] 3.1 Add an opt-in desktop view using one chart with option premium on Y1, SPY on Y2 and selected Greek/IV on Y3. Keep existing chart defaults, linked quote panes and notebook-launch application unchanged; explain unavailable capability on older builds.
- [ ] 3.2 Supply deterministic synthetic tastytrade-shaped full datasets and preselected quote/candle and revision groups, nearby unused records, equal-time revisions, changed-then-identical-payload repeats, missing early records and Greek candle/midpoint members. Preserve real coordinates and distinguish input from comparison meaning.
- [ ] 3.3 Add direct group-ID selection, single active-group Clear and existing datum-click resolution. Offer all candidate groups for multiple membership and exact-ID inspector access to coincident records rather than guessing or offsetting glyphs.
- [ ] 3.4 Add a separate real-gap, collapse-enabled fixture for association navigation checks without enabling collapse in the existing elapsed-time-only workspace. Document the host-owned study-shaped policy and unknown broker valuation times, without treating it as a core matching rule or provider finality.

## 4. Focused automated and rendered acceptance

- [ ] 4.1 Test exact ID resolution, duplicate ID/length/edge validation and atomic failure, absent/empty edges, empty groups/clear, multiple membership, unsupported roles and partial renderability; verify only declared exact members/edges appear.
- [ ] 4.2 Test direct public updates/setters as well as chart publication, append/update, reorder, same-length/time/value replacement, dataset/generation mismatch, removal, explicit rebind, snapshot restore and failed mutation/restore paths. No old ID may address a new row; unaffected members and edges survive isolated invalidation.
- [ ] 4.3 Test source/current plot coordinate separation, real-gap collapse/restore and rollback, axis assignment and renderer-body geometry, quote eligibility, missing midpoint and partial/signed Greek candle roles, native legend/show and mode/axis toggles.
- [ ] 4.4 Drive the actual DearCyFi association view in the supported native runtime: independently pan/zoom Y2 and Y3, pan/zoom X and resize, then collapse/restore the gap. Observe endpoints attached in the first frame with changed transforms and instrument zero overlay connector-reposition/rebuild callbacks during transform-only navigation.
- [ ] 4.5 Verify exact quote/candle/revision/repeat and missing-early selection, ambiguous click choices and coincident ID selection in the rendered view. Verify source hiding and Greek mode/midpoint absence suppress only affected edges, and fit, datum clicks, tooltip/drawing-tool arbitration and source times are unchanged.
- [ ] 4.6 Run focused ordinary chart and datum-click checks on a real older build without `DrawPlotLink`, plus explicit opt-in activation failure; confirm capability absence does not prevent import/construction or silently create a fallback connector.
- [ ] 4.7 Verify save/open excludes groups, bindings, active selection and overlay drawings without a snapshot schema or drawing-history change; run focused tests of modified lifecycle callers and existing chart/click/axis/collapse contracts.

## 5. Document and deliver

- [ ] 5.1 Document public group/anchor/lifecycle APIs, optional runtime capability and the portable demo walkthrough using user terms; distinguish selected-together associations from simultaneity, calculation lineage and unknown broker valuation time.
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

All implementation tasks remain pending. Proposal validation alone does not
complete runtime, visual or compatibility acceptance.
