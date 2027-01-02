# Change: Add chart-owned record association meta-series

## Why

Researchers need to see which asynchronous quotes, candle revisions and analytic
outputs were selected together, even when they have different sampling rates,
original timestamps and Y scales. Moving observations to a common timestamp
obscures those differences and does not establish the broker's valuation time.
Existing demo-owned rings are not a reusable exact-record association contract.
Researchers also need to retain many associations together, attach their own
timing or numerical data, and hide/show that collection without hiding its
underlying sources.

## What Changes

- Add optional chart-registered association meta-series for host-defined lists of
  dictionaries. Each meta-series has a stable ID, label, style and visibility;
  each association has a stable ID, named `(series_id, record_id, anchor_role)`
  members and optional declared edges. Many associations can be displayed
  together. Omitted edges mean highlight only; membership means "selected
  together," not simultaneous or causal.
- Let an association carry its own optional valuation-time marker and numerical
  data, with explicit meaning and units where applicable. The host supplies these
  values; the chart does not infer valuation, matching or a common timestamp.
  The meta-series can show/hide all its associations at once through its own
  legend entry or `show` state, independently of its source series.
- Bind record IDs to exact registered-series rows, with invalidation/rebinding
  across replacement, reorder, direct public series updates and chart restoration.
  Do not infer identity from array length, timestamp, value or pixel proximity.
- Resolve quote bid/ask/eligible midpoint, primary and supplemental candle close
  and outline, and analytics anchors: estimate, host-declared actual, reference,
  Q05/Q25/Q50/Q75/Q95, and Greek candle open/high/low/close/midpoint. The
  renderer supplies exact coordinates; the host decides whether and how to link
  any of them. Offer an opt-in resolver for other registered series.
- Draw one native `dcg.DrawPlotLink` per active declared edge, using separate
  endpoint axis pairs and current plotted X coordinates. Highlights use ordinary
  axis-bound drawings. Relationship edges do not affect fit or intercept hits;
  explicit meta-series markers may opt into fit and inspection.
- Report unavailable, hidden and stale members without revealing sources, moving
  glyphs, substituting nearby records or suppressing unrelated edges.
- Create and review a standalone visual mockup before implementing the
  meta-series renderer. Use offline synthetic data and overview/close-up states
  to settle styling, whole-series visibility and own valuation markers without
  making the mockup a runtime or provider dependency.
- Add a portable, opt-in desktop demo view with one plot: option premium on Y1,
  SPY price on Y2 and a selected Greek or IV on Y3. It shows one active group,
  as an optional inspection emphasis, without hiding other groups in the
  meta-series; full surrounding data, exact-ID selection, ambiguous choices and
  quote/candle, revision, refresh-repeat and missing-early examples.
- Add a snapshot kind for meta-series data and visibility, including canonical
  own markers/numbers and public record references. Preserve exact public
  bindings when supplied for persistence; otherwise retain definitions and
  require explicit rebind. Active inspection, callbacks and private host stores
  remain transient. Ordinary chart series keep their existing snapshot policy.
- Gate overlay activation on `DrawPlotLink`; ordinary charts and datum clicks
  remain usable on older DearCyGui builds. Verify the handoff wheel/runtime only
  during approved implementation, without globally raising the base dependency.

- Retain independently optional native distance-adaptive bending and outward-group
  routing, manual signed bends, bias and straight links. Use the owner-accepted
  customizable expansion-only buffered timing bands/guides without fitting or
  input capture; native connector projection remains callback-free.
- Add hollow/filled body choice to every DearCyFi candle renderer, including
  ordinary price/option candles and analytics Greek candles, independently of
  association activation. Preserve existing defaults and carry the choice through
  creation/style APIs, chart factories and supported snapshot round trips.

## Scope and Non-Goals

The project owner approved this proposal on 2026-12-31 (task 1.1). No dependency
installation, source changes, database access or demo gitlink update is part of
authoring it.

The overlay is a data-bearing meta-series, not a source series, graph-layout
engine, matching engine or pricing engine. It accepts associations already
selected by the host. No cross-plot connectors, time-alignment modes, resampling,
Y normalization, broker SDKs, mandatory private captures, notebook-launch
integration or persisted active-inspection selection are included. First-demo
edges are undirected native links without warning crosses, with both straight and
customizable curved presentation available.

## Relationship to Existing Work

- `add-quote-analytics-series` supplies the quote/analytics renderers, supplemental
  candle layers and desktop workspace. It has removed the Native/Matched
  selector and artificial 12-second remapping in favor of original times and
  honest timing metadata. Host-supplied comparison profiles, declared
  result differences and the elapsed-time-only workspace policy remain intact.
  Associations do not redefine their matching or calculation rules. Existing
  same-metric estimate/reference pair links are optional presentation, not a
  dependency or an automatic source of meta-series edges. Hosts may disable
  them when using explicit cross-series associations; no migration or
  automatic link generation is required.
- `add-notebook-chart-launch-demo` explicitly deferred generic core links. Notebook
  integration remains deferred in this change, not prohibited: the notebook-launched
  viewer is an intended later consumer of the same chart-owned association APIs.
  Do not couple the reusable machinery to the desktop fixture or alter the notebook
  application format here.
  A future notebook host can prepare source data, stable series IDs, ordered record
  IDs and associations together. The viewer registers, binds and publishes them
  without a registration-retrieval round trip. These are design notes only; no
  notebook transport, request schema or interactive update protocol is implemented
  by this change.
- `add-datum-click-callbacks` supplies the positional click payload; resolve it
  against current-generation row bindings without adding broker IDs to series or
  changing the payload. Existing `series-axis-assignment` and
  `time-collapse-coordination` contracts remain authoritative.
- The overlay demo is an opt-in additional desktop view, not a replacement layout
  for ordinary charts or the existing linked quote/analytics panes. Its real-gap
  collapse acceptance uses a separate collapse-enabled fixture/chart; it does not
  enable collapse in the existing elapsed-time-only inspection workspace.

## Impact

- New capability: `record-association-overlay`.
- Added requirements: `demo-data-source-widgets` for the optional association view.
- Added/modified requirements: `chart-persistence` for the explicit meta-series
  kind and its opt-in visibility exception; ordinary series behavior is unchanged.
- Intended package changes after approval: `src/dearcyfi/core.py`, a focused
  association module, package exports, and small lifecycle/anchor hooks in
  `quote_series.py`, `analytics_series.py`, `_quote_common.py`,
  `DCG_Candle_Utils.py`, the opt-in scalar resolver path and snapshot codec/state.
- Intended demo changes: desktop fixture/view/inspector and README in the separate
  `examples/DearCyFi_Demo` repository; implementation includes its tested revision
  and the parent gitlink. Existing notebook-launch code is not a target.
- Ordinary charts and existing snapshot kinds keep their default behavior;
  candle-rendering kinds gain an optional persisted hollow/filled body choice.
  Older readers reject the new kind explicitly; meta-series visibility is a
  deliberate opt-in exception to ordinary series visibility on reopen.
  New overlay APIs are opt-in;
  the decided Native/Matched control removal is an explicit desktop-demo change
  tracked in the amended quote/analytics proposal.
- Validate both pending proposals with strict, non-interactive OpenSpec validation.
  Later acceptance requires real native rendering, independent Y-axis gestures,
  collapse/restore, lifecycle failures and old-build compatibility checks.

## Sources and Authority

Source: [record association handoff](../../../dearcyfi-record-association-overlay-handoff.md).
Its original drawing-only/transient scope is superseded here for data-bearing
meta-series, whole-series visibility and snapshot persistence.
Visual workflow precedent: [quote / analytics mockup V2](../../../quote_analytics_mockup_v2.py).
The sibling Macro_Ideas Howell review-app mockups are another workflow reference,
not a dependency or a pattern for data loading.
Native API example: `C:\Chris\DearCyGui-upstream\plot_link_demo.py`, reviewed as
reference material only. It demonstrates endpoint-specific axes and native
projection; it is not evidence that the DearCyFi environment has the new build.
The handoff identifies `dearcygui 0.1.8+multicontroller.2` and a Windows
CPython 3.11 wheel; runtime compatibility remains an implementation acceptance
item. Local capture/study paths are optional research references, never portable
fixture dependencies.

The original [quote/Greek handoff](../../../dearcyfi_quote_greek_validation_spec.md)
T1 requirement is superseded here only for its mandated Native/Matched inspection
views. Original timestamps, interval bounds, missing-time diagnostics and unknown
broker calculation times remain required. Links expose selected records without
claiming a common valuation time.
