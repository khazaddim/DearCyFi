# Change: Add quote and analytics series for linked options inspection

## Why

Researchers need to compare option and underlying prices with reported and
calculated IV and Greeks without treating asynchronous observations as simultaneous
or losing the records that produced a calculation. Today's scalar and candle
series, datum clicks, and snapshots are useful building blocks, but do not
provide quote composites, unit-aware comparisons, or linked provenance inspection.

## What Changes

- Add a provider-neutral `PlotQuoteSeries` for bid, ask, optional spread band,
  and eligible midpoint, and a `PlotAnalyticsSeries` that reuses scalar rendering
  for explicitly described IV and Greeks.
- Add independently registered candle layers alongside the existing `set_data`
  candle path, and extend chart datum clicks with a frozen `QuoteDatum`.
- Add a real-time-axis, single-contract workspace with linked X ranges and cursor,
  independent metric scales, explicit native/matched views, and exact-ID pinned
  input inspection. This is elapsed time, not a requirement for live market data.
- Deliver the workspace in a **Quotes & Greeks (Synthetic)** sibling tab in the
  existing demo. Deterministic, labeled fixtures exercise comparison, playback,
  interaction, and restore without providers, credentials, or a pricing engine.
- Extend single-chart snapshots with explicit quote, analytics, and supplemental
  candle-layer kinds. Keep workspace identity, research lineage, and live bindings
  outside chart documents.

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
This proposal is for review; implementation requires approval.
