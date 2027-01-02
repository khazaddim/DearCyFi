## 1. Confirm integration contracts

- [x] 1.1 After proposal approval, reconcile package exports, registration, datum-click dispatcher, pending OpenSpec dependencies and the current snapshot envelope; confirm the demo submodule landing path.
- [x] 1.2 Define the normalized fixture record types and APIs from the design, including aligned array/row-ID validation, immutable generations, convention and outcome descriptors, frozen timing profiles, optional displayed sizes, selected reference endpoints and supplied density/quantile summaries.

## 2. Implement reusable rendering and chart integration

- [x] 2.1 Implement quote composition, discrete/step gap semantics, collapse projection, atomic replacement and legend/fit/hover lifecycle, including inward brackets, filled arithmetic and larger hollow displayed-size-weighted midpoint diamonds, density-aware glyph weight and missing/zero-size behavior.
- [x] 2.2 Reuse scalar rendering and interactions for unit-aware analytics, bounded connections and diagnostics; add native-time selected-pair links, circle/square roles, independent dotted guides, supplied violin/quantile overlays with shared normalization, and independent interval-based analytics width. Project secondary anchors transactionally and prevent fixed-cadence streaming from coalescing either new type.
- [x] 2.3 Add supplemental candle-layer registration/removal, quote datum payload and dispatch integration, and record-aware tooltip formatters. Use `PlotEconometricSeries` as the native show/legend/rebuild reference and reuse `_DrawnHoverCondition` and existing datum dispatch; include private annotation resources in that lifecycle without shadowing native visibility/identity.
- [x] 2.4 Enforce the opt-in elapsed-time policy without changing ordinary chart controls. Update library documentation for APIs, units, visual defaults, spacing and transparency semantics, lookup, and compatibility.
- [x] 2.5 Reuse one native annotation builder for quote/endpoint/quantile labels: private non-fitting `DrawInPlot`, outer zoom `DrawingClip`, point-bounds `DrawingClip(clip_rendering=False)`, then `DrawingScale` with both scaling overrides and negative pixel text/stroke sizes. Cache source-time/unit text and measured widths; synchronize private-layer axes, visibility and lifecycle on discrete changes. Prohibit label-related Python zoom/pan/resize callbacks or per-frame polling/rebuilds. Expose independent quote label gap and documented role RGBA/size settings.
- [x] 2.6 Add the optional Greek-valued candle overlay to `PlotAnalyticsSeries`: validate aligned interval/Greek OHLC and optional midpoint/basis inputs, preserve endpoint roles and signed conventions, draw the quote-style midpoint diamond and label, reuse native zoom detail, and keep visibility/style independent of quantiles/violins and the primary estimate. Organize named mode inputs/styles and retain existing switches.

## 3. Build the demo workspace

- [x] 3.1 Add the isolated sibling tab in the existing demo submodule; wire each real series into deterministic local fixtures as it becomes available.
- [x] 3.2 Link elapsed-time navigation and cursor, add independent metric scales, source controls and frozen profile/variant diagnostics. Expose all mockup visual knobs plus RGB/alpha controls, fixture defaults and explicit Reset view; preserve navigation/pin/generation on presentation changes and hide links to hidden sources.
- [x] 3.3 Bind current-generation datum hits to exact record IDs; implement persistent pin, linked input highlighting, Clear, Reveal, and stale work handling.
- [x] 3.4 Deliver all fixture scenarios, seed/reset and deterministic event playback, including the V2 visual fixture with Delta/IV/Vega, equal/unequal/missing/zero displayed sizes, earlier/later/same-time and non-nearest reference pairs, skewed supplied uncertainty and estimate/median differences; ensure tab exit, repeated Play/Pause, and contract changes do not affect the existing tabs. Add the README walkthrough for visual semantics, all controls and close-up inspection.
- [x] 3.5 Add a labeled synthetic Greek candle sensitivity fixture and controls; show a midpoint-based put delta with a distinguishable diamond and square, endpoint-role labels, missing components and an inverted Greek-at-underlying-high/low ordering without implying uncertainty or a pricing model. Group Greek candles, violins and quantiles in labeled control sections and keep them independently selectable.
- [x] 3.6 Apply the revised timing requirement: remove the existing Native/Matched selector, `_change_basis` callback and uniform 12-second remapping; preserve original observation coordinates, source times, host-supplied profiles/results and unknown broker valuation times. Update affected status text, README walkthrough and existing assertions; verify quote/reference/estimate callers after the cutover without implementing the separate association overlay here.

## 4. Integrate chart persistence

- [x] 4.1 Add explicit validators and capture/restore handlers for quote, analytics and supplemental candles, including sizes, paired-reference and uncertainty inputs plus allowlisted visual settings; derive weighted midpoints on restore and keep primary candles, drawing history, private lineage boundaries and visibility semantics unchanged.
- [x] 4.2 Rebind fixture provenance only after validating exact identity and data/order following successful restore; cover unresolved references and invalid/collapsed-document rollback.
- [x] 4.3 Extend analytics snapshot capture/restore with canonical Greek candle inputs and allowlisted visibility/styles; reject invalid aligned data atomically and exclude private source/calculation IDs.

## 5. Verify and deliver

- [x] 5.1 Add focused automated coverage for fixture, series, chart, and coordinator behavior using the acceptance groups below and V2 visual acceptance, preserving existing regression suites. Instrument label callbacks/formatting/rebuilds separately from unrelated chart callbacks; verify zero label work and stable item identities during native navigation.
- [x] 5.2 Run the actual demo with the supported custom DearCyGui build; verify legend/fit/hover, gesture arbitration, linked panes and pinned highlights, deterministic playback, tab isolation and snapshot behavior. Compare overview and close-up rendering against V2 and exercise every visual/color/alpha control. Verify one public legend entry per logical series, private annotation visibility without orphan/frame leaks, independently hidden reference sources, component-control preservation, hidden updates and removal/restore cleanup. Record dense-workload measurements against the design target.
- [x] 5.3 Run strict OpenSpec validation, publish the tested demo revision with its parent gitlink, and check off only verified implementation work.

Closure acceptance (2027-01-02): the owner exercised the application and accepted
this change for closure; further feature changes require a separate request.
Final focused verification: `tests/test_quote_analytics_series.py` and
`tests/test_chart_persistence.py` passed, 54 tests, in `.venv-dcg`. This supplements
the existing rendered verification below; it does not claim a new exhaustive
control-by-control native run. The demo worktree is clean at
`e2834af47e3b4d081bb6c2f41097b195f04a257b`, matching the parent gitlink; no new
demo revision is needed for this documentation-only closure. Strict validation
and spec-promoting archive are the final delivery checks.

Verification notes (5.2): Windows, Intel Core i5-1035G1 @ 1.00 GHz, DearCyGui
`0.1.8+multicontroller.1`; the actual demo rendered Greek candles and native
legend/annotation hiding, reset/step and tab isolation. The dense native probe
used 10,000 observations in each of two quote panes and 10,000 in each of two
analytics traces (IV/Delta): initial publication 746.3 ms; 200-observation
viewport p50 32.1 ms, p95 37.7 ms (provisional target 50 ms). These are local
measurements, not a universal frame-time guarantee.

### Acceptance coverage for the source handoff

| Handoff cases | Verify |
| --- | --- |
| F01-F07 | Composition and source overlays; raw quality states; exact hold boundary; empty/isolated fit; legend hide/redraw; duplicate times; failed updates preserve prior targets and maps. |
| F08-F13 | Signs, IV above 100 percent and convention mismatches; named matched differences without fabricated zeroes; Y1/Y2/Y3 and independent linked pane scales; visibility does not change results. |
| F14-F15 (revised T1) | Preserved original coordinates, missing source times and independent receipts, explicitly unknown broker valuation times, DST/early-close bounds; no Native/Matched selector or artificial timestamp remapping. |
| F16-F19 | Cutoff ties and reconnection; invalid/delayed revisions; zero, independent and joint offsets; empty and retrospective-only host-supplied paths. |
| F20-F26 | Custom hover and clicks with markers/tooltips off; overlaps/drag/drawing-tool arbitration; stale events after reordering or restore; exact lineage vs. nearest input; unknown broker assumptions; stable pin and explicit reveal/clear; contract/deletion lifecycle. |
| F27-F30 | Canonical chart round trip and atomic rejection of bad/unknown kinds; resolved vs. unmatched artifact bindings; delayed-load rejection; dense detail and hidden fit without analytical data loss. |
| F31-F35 | Run the actual offline tab with labeled fixtures; deterministic reset/seed and playback including equal-time events; existing-tab isolation; use real controls to pin and reveal exact inputs. |

### Mockup V2 visual acceptance

| Area | Verify after implementation |
| --- | --- |
| Quote glyphs and sizes | Inward brackets at raw prices; filled midpoint and larger hollow weighted outline remain distinct at equal sizes; exact opposite-side weighting for equal/unequal/one-zero sizes; missing/invalid/zero-total sizes omit only weighted output. |
| Native pairs and guides | Earlier/later/same-time and out-of-span references retain coordinates and fit; deliberately non-nearest selected links remain exact; incompatible/missing pairs are not fabricated; dotted chronological guides respect gaps and differ from solid links. |
| Uncertainty | Supplied skewed profiles, Q01-Q99 plotted support, distinct estimate/median, thin 90% and thick 50% spines, five ticks and contrasting median; shared density scale, profile-only/quantile-only/missing cases and atomic invalid replacement. |
| Width and navigation | Independently exercise weights 0.10/0.45; quote/point caps versus time-scaled violin/tick widths; isolated/equal-time nominal interval; no movement of anchors/Y values or implicit X/Y reset. |
| Numerical detail | Overview/close-up rendered visibility; exact quote/endpoint/quantile text with source units/times; gap 0/30/6 px with fixed leader length; opposite-side coincident midpoint labels and earlier/later/same-time reference placement; boundary clipping, hidden legend, no fit/hit leakage and unchanged cached labels across pan/zoom. |
| Native annotation navigation | Render below/at/above the zoom threshold, offscreen anchor culling with `clip_rendering=False`, X/Y pan/zoom, linked X changes and viewport resize; native clip-before-pixel-scale ordering, fixed-pixel text/leader sizing, stable label items/content and zero label callback/format/rebuild counters. Fit includes only data; private annotation layer follows axes and discrete legend/show/component changes, preserves hidden state on update and is deleted on removal/restore without stale labels or registrations. |
| Complete legend behavior | Verify rendered parity with `PlotEconometricSeries` for inherited `show` and native legend hiding, including showing one while the other remains hidden and stale-hover tooltip closure. At overview/close-up with details/tooltips on/off, one public entry hides every owned visual and private label layer, closes tooltip, suppresses hits and removes fit with no orphan/frame leak. Showing respects component/native detail gates; reference hiding suppresses exposing links/labels only. Rename/style/data/projection retain hidden state; removal/restore cleans layers/bindings and restored items start visible. |
| Color and lifecycle | Independently edit role RGB/alpha including fill/outline/median/labels and zero alpha; no data, matching, normalization, generation or pin changes; hidden sources leak no links; metric switch preserves X/price Y and explicit Reset view restores only navigation. |
| Snapshot | Canonical sizes/reference/profile/quantile inputs and visual settings round trip without private IDs, model or provider; derived weighted prices; atomic rejection of bad visual inputs; existing visible-on-reopen behavior. |

External provider schema, model accuracy, and empirical acceptance are explicitly
not covered by the synthetic fixture or by this change.
