# Change: Add Datum Click Callbacks

## Why

Host applications need to open the record behind a chart point or candle. The Howell liquidity review app, for example, needs to find the exact persisted OCR extraction and weekly table cell that supplied a Full or Flash point. Publication timestamps can repeat, and time collapse can move multiple observations to the same plotted X. Neither a timestamp lookup nor the pointer position identifies the record reliably.

## What Changes

- Add an optional chart-level `on_datum_click` callback for registered `PlotEconometricSeries` observations and built-in `PlotCandleStick` candles. Hosts can replace or disable it at runtime.
- Report the registration ID, original input row index, source timestamp, rendered X, and typed numeric payload in an immutable event. Hosts use the ID and index to look up their own records.
- Reuse existing datum hit regions without making clicks depend on tooltips. Report one event for a completed primary click on the winning eligible target; do not report drags or gestures owned by the plot or an interactive tool.
- Deliver through the DearCyGui callback queue and reject stale hits. Keep the callback on the live chart across in-place restore; do not serialize it.
- Document the host lookup pattern and add a dedicated, provider-neutral **Datum Inspector** widget to the demo. It will show information from the clicked candle or toy weekly liquidity point, including a demo-owned record looked up by registration ID and input index.

## Scope and Non-Goals

- No picking of line segments, volume bars, native plot items, or unregistered series. No new selection state, overlap picker, or configurable gestures.
- No Howell app changes, OCR logic, or application records in DearCyFi. The downstream navigation contract is described in the [design](design.md).

## Impact

- Added capability: `datum-click-callbacks`. Existing econometric rendering, time-collapse, and chart-persistence requirements are unchanged.
- Expected code areas: `src/dearcyfi/core.py`, `econometric_series.py`, `DCG_Candle_Utils.py`, package exports, chart restore wiring, tests, demo (including a dedicated `DatumInspector` widget and host wiring), and `README.md`.
- Related changes: `refactor-econometric-series-drawing` supplies the current observation hit regions; `add-incremental-series-streaming` exercises target rebuilds; `add-drawing-edit-history` defines tool selection gestures to preserve. The pending `add-econometric-series-display-shift` is not a dependency; taking X from the rendered target avoids recoupling it to source time.
- Backward compatible: omitting the callback preserves existing behavior and does not change the chart document format.

## Approval

Proposal only. Implementation starts after review and approval.
