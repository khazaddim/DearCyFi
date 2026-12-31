# Change: Add a chart-owned record association overlay

## Why

Researchers need to see which asynchronous quotes, candle revisions and analytic
outputs were selected together, even when they have different sampling rates,
original timestamps and Y scales. Moving observations to a common timestamp
obscures those differences and does not establish the broker's valuation time.
Existing demo-owned rings are not a reusable exact-record association contract.

## What Changes

- Add an optional chart-owned drawing overlay for host-defined association groups.
  Members reference `(series_id, record_id, anchor_role)` under a published dataset
  identity/generation. Explicit edges name members; omitted edges mean highlight
  only. Membership means "selected together," not simultaneous or causal.
- Bind record IDs to exact registered-series rows, with invalidation/rebinding
  across replacement, reorder, direct public series updates and chart restoration.
  Do not infer identity from array length, timestamp, value or pixel proximity.
- Resolve quote bid/ask/eligible midpoint, primary and supplemental candle close
  and outline, analytics estimate, Greek candle glyph and separately supplied
  Greek-at-midpoint marker from the owning renderer. Offer an opt-in resolver
  contract for other registered series.
- Draw one native `dcg.DrawPlotLink` per active declared edge, using separate
  endpoint axis pairs and current plotted X coordinates. Highlights use ordinary
  axis-bound drawings. The overlay affects neither fit, hit-testing nor legends.
- Report unavailable, hidden and stale members without revealing sources, moving
  glyphs, substituting nearby records or suppressing unrelated edges.
- Add a portable, opt-in desktop demo view with one plot: option premium on Y1,
  SPY price on Y2 and a selected Greek or IV on Y3. It shows one active group,
  full surrounding data, exact-ID selection, ambiguous-membership choices and
  quote/candle, revision, refresh-repeat and missing-early examples.
- Gate overlay activation on `DrawPlotLink`; ordinary charts and datum clicks
  remain usable on older DearCyGui builds. Verify the handoff wheel/runtime only
  during approved implementation, without globally raising the base dependency.

## Scope and Non-Goals

This is a proposal, not implementation approval. No dependency installation,
source changes, database access or demo gitlink update is part of authoring it.

The overlay is not a data series, graph-layout engine, matching engine or pricing
engine. It accepts associations already selected by the host. No cross-plot
connectors, time-alignment modes, resampling, Y normalization, broker SDKs,
mandatory private captures, notebook-launch integration, chart snapshot schema
changes or persisted association selection are included. First-demo edges are
plain, undirected lines without warning crosses.

## Relationship to Existing Work

- `add-quote-analytics-series` supplies the quote/analytics renderers, supplemental
  candle layers and desktop workspace. Its pending proposal is revised alongside
  this change: replace Native/Matched views with preservation of original times
  and honest timing metadata, and schedule removal of the existing selector and
  artificial 12-second remapping. Host-supplied comparison profiles, declared
  result differences and the elapsed-time-only workspace policy remain intact.
  Associations do not redefine their matching or calculation rules.
- `add-notebook-chart-launch-demo` explicitly deferred generic core links. Notebook
  integration remains deferred in this change, not prohibited: the notebook-launched
  viewer is an intended later consumer of the same chart-owned association APIs.
  Do not couple the reusable machinery to the desktop fixture or alter the notebook
  application format here.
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
- Intended package changes after approval: `src/dearcyfi/core.py`, a focused
  association module, package exports, and small lifecycle/anchor hooks in
  `quote_series.py`, `analytics_series.py`, `_quote_common.py`,
  `DCG_Candle_Utils.py` and the opt-in scalar resolver path.
- Intended demo changes: desktop fixture/view/inspector and README in the separate
  `examples/DearCyFi_Demo` repository; implementation includes its tested revision
  and the parent gitlink. Existing notebook-launch code is not a target.
- No breaking default chart or snapshot behavior. New overlay APIs are opt-in;
  the decided Native/Matched control removal is an explicit desktop-demo change
  tracked in the amended quote/analytics proposal.
- Validate both pending proposals with strict, non-interactive OpenSpec validation.
  Later acceptance requires real native rendering, independent Y-axis gestures,
  collapse/restore, lifecycle failures and old-build compatibility checks.

## Sources and Authority

Source: [record association handoff](../../../dearcyfi-record-association-overlay-handoff.md).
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
