# Change: Add quote and analytics series for linked options inspection

## Why

Researchers need to compare option and underlying prices with reported and
calculated IV and Greeks without treating asynchronous observations as simultaneous
or losing the records that produced a calculation. Today's scalar and candle
series, datum clicks, and snapshots are useful building blocks, but do not
provide quote composites, unit-aware comparisons, or linked provenance inspection.

## What Changes

- Add a provider-neutral `PlotQuoteSeries` for bid, ask, optional spread band,
  eligible midpoint and optional displayed-size-weighted midpoint, and a
  `PlotAnalyticsSeries` that reuses scalar rendering and interaction contracts
  for explicitly described IV and Greeks.
- Carry the visual design of `quote_analytics_mockup_v2.py` into the reusable
  series and synthetic workspace: inward bid/ask brackets, filled midpoint and
  larger hollow weighted diamonds; distinct reference circles and estimate
  squares at their own timestamps; exact selected-pair links, optional dotted
  chronological guides, and host-supplied violin/quantile uncertainty overlays.
- Add an optional Greek-valued candle overlay to `PlotAnalyticsSeries`. It
  displays host-supplied hypothetical Greeks evaluated at an underlying
  candle's open, high, low and close, with a labeled midpoint diamond using
  the quote-series pattern. This is a selectable analytics mode alongside
  violins and quantiles, which remain available independently. Zoom detail
  identifies each underlying input and Greek output; the renderer does not
  calculate Greeks from candle prices.
- Expose independent quote/analytics glyph weights, zoom-gated numerical labels
  and quote-label spacing, plus explicit role-based color and transparency
  controls for strokes, markers, fills, quantiles and annotations. Reuse the
  mockup's native non-fitting `DrawInPlot` / `DrawingClip` / `DrawingScale`
  annotation pattern: ordinary zoom, pan and resize must not invoke Python
  callbacks to gate, cull, position or rebuild labels. Presentation changes must
  not move observations, rematch records or reset navigation.
- Add independently registered candle layers alongside the existing `set_data`
  candle path, and extend chart datum clicks with a frozen `QuoteDatum`.
- Add a real-time-axis, single-contract workspace with linked X ranges and cursor,
  independent metric scales, preserved original observation coordinates and
  exact-ID pinned input inspection. This is elapsed time, not a requirement for
  live market data. Do not require Native/Matched views or remap records to an
  artificial common timestamp; remove the existing demo selector and uniform
  12-second remapping during the pending implementation cutover.
- Deliver the workspace in a **Quotes & Greeks (Synthetic)** sibling tab in the
  existing demo. Deterministic, labeled fixtures exercise comparison, playback,
  interaction, and restore without providers, credentials, or a pricing engine.
- Extend single-chart snapshots with explicit quote, analytics, and supplemental
  candle-layer kinds, including the new canonical size, paired-reference and
  uncertainty display inputs and allowlisted visual settings. Persist optional
  Greek candle overlay inputs and presentation under the analytics kind. Keep workspace
  identity, research lineage, and live bindings outside chart documents.

Existing chart and demo behavior stays the default. Older readers reject the new
snapshot kinds explicitly rather than opening a partial chart. Consumers doing
exhaustive matching on the datum payload union will need a `QuoteDatum` branch.

## Scope

The DearCyFi package owns rendering, registration, chart input, and chart persistence.
The demo submodule owns the workspace coordinator and fixture; landing this change
requires a demo commit and parent gitlink update. An external research host owns
acquisition, schema mapping, availability and matching policies, corporate-action
normalization, valuation, and empirical acceptance. It can supply immutable inputs
and precomputed comparisons through the same contract, but Tastytrade/Massive
adapters, pricing engines, a general workspace file format, multi-contract/chain
displays, depth, and strategy replay are not part of this change.

## Record Association Revision

The separate [record-association proposal](../add-record-association-overlay/proposal.md)
replaces the original handoff T1's mandated Native/Matched inspection views with
host-defined exact-record associations drawn at existing coordinates. This
pending change retains original times, missing-time diagnostics, candle bounds,
unknown broker valuation times, host-supplied profiles and declared comparison
results. Known valuation times remain host metadata, not a common timestamp
assigned by the chart. The generic overlay and its opt-in three-axis view belong
to that separate proposal; existing linked panes and same-metric selected-pair
links remain in this change. Updating this proposal does not itself remove the
currently implemented selector; the cutover is a pending task.

## Impact

- New specs: `quote-series`, `analytics-series`, `linked-market-data-inspection`.
- Extended specs: `datum-click-callbacks`, `chart-persistence`,
  `time-collapse-coordination`, `demo-data-source-widgets`.
- Affected code: package exports, chart registration and context menu,
  candle/scalar rendering and interaction helpers, snapshot codec/state, and the
  demo tab bar, inspector, fixtures, and README walkthrough.
- Based on the implemented `add-datum-click-callbacks` change. Archive that
  change before archiving this delta so the datum-click requirements have a base.
  Keep the current drawing/history document envelope and preserve existing
  candle streaming, display-shift, and collapse behavior.

Source handoff: [DearCyFi quote and Greek visualization specification](../../../dearcyfi_quote_greek_validation_spec.md).
Visual reference: [quote / analytics mockup V2](../../../quote_analytics_mockup_v2.py).
Its synthetic prices, distributions, elapsed-time examples and dark demo theme
are visual fixtures, not a pricing model, provider contract or required library
background. The delta requirements and design below make its visual behavior
part of acceptance rather than copying its standalone prototype architecture.
This proposal is for review; implementation requires approval.
