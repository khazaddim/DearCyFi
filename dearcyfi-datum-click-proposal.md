# Proposal: Click a plotted datum in DearCyFi

**Target:** DearCyFi (`DCG-Mod`). This is an upstream API proposal, not an
implementation. Integrate it into the Howell review app in a separate change.

## Motivation

An application should be able to open the record behind a chart point or
candle. Today `PlotEconometricSeries` and `PlotCandleStick` already draw
`DrawInvisibleButton` hit regions for their hover tooltips, but those regions
are private, rebuilt on render, and carry tooltip-specific data. Consumers
shouldn't have to attach handlers to private drawing children, parse tooltip
text, or infer the selected datum from the mouse's X coordinate. Timestamps can
repeat, and time collapse can change where a datum is drawn.

The motivating workflow is a separate diagnostic chart in the Howell review
app: clicking a Full or Flash point should open the **exact persisted
extraction** that supplied it, ideally with the contributing weekly cell
selected. A trading UI could use the same event to open an OHLCV detail panel
when the user clicks a candle. The app decides what to do; DearCyFi only
identifies the hit and emits data.

## Proposed API

Add one optional chart-level callback, consistent with `on_chart_restored`:

```python
chart = DearCyFi(context, on_datum_click=handle_datum_click)
```

`on_datum_click` accepts one immutable `DatumClickEvent` and returns `None`.
DearCyFi ignores the return value. Expose it as a runtime property so an app
can replace the handler or disable it with `None`. With no handler, input and
hover behavior stay as they are today.

| Event field | Meaning |
| --- | --- |
| `series_id: str` | The ID used with `register_time_series` (for example `"full"` or `"flash"`); built-in candles use the existing `"candles"` registration. This is not the legend label. |
| `index: int` | Zero-based index in this series' current input arrays, **before** filtering, clipping, or time projection. A positional key, not a persistent ID across data replacements. |
| `source_timestamp: float` | Original timestamp supplied by the series (`source_dates`, which defaults to `dates`), as POSIX seconds. |
| `plot_x: float` | The datum's X coordinate in the rendered chart at the click, possibly projected by time collapse. This is not the cursor X coordinate. |
| `datum: PointDatum \| CandleDatum` | A typed payload with raw numeric values, independent of display formatting. |

Use frozen dataclasses for the event and the two payloads:

- `PointDatum(value: float)`
- `CandleDatum(open: float, high: float, low: float, close: float, volume: float | None)`.
  Volume is the input value, not the normalized chart bar height. `None`
  means absent or non-finite; zero remains zero.

Document `(series_id, index)` as the way to look up app-owned data in mappings
built alongside the plotted arrays. Apps should resolve the mapping during
the callback and rebuild it when they replace or reorder a series. Do not
serialize callbacks or app records in chart documents. An in-place chart
restore retains the chart's handler, but a consumer must rebuild mappings for
the restored series (for example in `on_chart_restored`).

## Hit and dispatch rules

- Emit one event for a completed primary-button click on a supported,
  visible, registered datum. For points, use the existing screen-space hit
  region around a finite observation, not a line segment. For candles, use
  the existing body/wick hit region, not a volume bar. Hit testing should
  respect the series' axes, visibility, and clipping.
- Tooltip and click settings are independent. If tooltips are disabled, the
  callback still works. If eligible targets overlap, use the existing
  DearCyGui hover precedence (topmost hit in draw order) and emit at most one
  event per gesture. Exactly coincident points are not separately pickable
  without a future disambiguation UI.
- No event for hover alone, gaps or missing points, hidden or clipped
  targets, empty chart space, right-click, release outside the original
  target, or a drag/pan/selection gesture. Preserve chart navigation, drawing
  tools, and context menus. A gesture consumed by an interactive tool does
  not also activate a datum.
- Snapshot the payload that was hit, and deliver it on DearCyGui's callback
  queue outside rendering and internal chart locks. Do not re-read mutable
  arrays by index in the queued callback. Drop a pending hit if its target
  or registration is no longer current at delivery (for example after data
  replacement, series removal, or chart restore). Document that the app is
  responsible for any further dispatch to its own UI context.

## Implementation outline

1. Reuse the hit-region generation in `PlotEconometricSeries.render()` and
   `PlotCandleStick.render()`. Keep the existing tooltip handler and formatting
   paths intact. Bind each target to its input index and typed data; create
   point hit regions when either hover tooltips or a click hook needs them.
2. Resolve a target's owning series through the DearCyFi registry, including
   the candle adapter. Use one internal dispatcher for gesture arbitration,
   event construction, and queued delivery. Use DearCyGui's drawing-item input
   APIs and test their gesture behavior on the supported build: the current
   hover-only regions use `button=0` and are not themselves a click contract.
3. Keep handler wiring in sync with registration, replacement, hide/show,
   rebuilds, and unsupported or removed series. Other plot types can opt in
   later by supplying a hit target and typed payload to the same dispatcher;
   this proposal does not add picking to arbitrary DearCyGui plots.
4. Document the callback and add a demo with a point/candle details panel.
   Keep persistent selection, custom gestures, and app-specific drill-down
   logic out of this change.

## Howell follow-up

1. Extend the point builder to retain `attempt_id`, `row_id`, and
   `column_ordinal` with the `source_id` it already returns. Keep these records
   in the same order as the plotted arrays for each registered series. Do not
   use the chart's current date-keyed tooltip lookup for navigation: different
   manifest sources can share a filename-derived publication date, and an
   observation date is not a publication date.
2. In the chart callback, resolve the event to its exact point record and hand
   that record off to the main review window's UI loop. The app owns the
   cross-window action. Reuse the review app's unsaved-draft guard and source,
   attempt, and cell selection paths. Open the recorded attempt even if the
   manifest now points to a newer one or the same source is already displayed
   with a different attempt. Select and highlight the matching weekly cell
   where available.
3. If navigation is blocked, the original source or report is missing, or the
   cell cannot be located, show a clear status. Do not silently substitute a
   same-date source, a newer report, or a nearby cell. If only the cell is
   missing, opening the exact table with a warning is acceptable. The click
   never runs OCR, marks a row reviewed, or changes approval.

## Acceptance criteria

- A point click with tooltips off returns the correct `series_id`, input
  `index`, original timestamp, rendered X, and numeric value even after a
  missing input row. Same-date points that are separately hittable yield
  distinct indices; overlapping targets yield one event.
- A candle click after time collapse returns its original timestamp, projected
  X, and exact OHLC plus raw optional volume. An empty-space click, right
  click, and drag from the candle produce no event and retain existing
  behavior.
- Hiding, replacing, unregistering, or restoring a series does not leave
  clickable old targets or deliver stale queued events. Tooltips, axis
  fitting, and plot gestures continue to work with no callback installed.
- In the downstream app, clicking a point opens its exact persisted report
  and highlights the corresponding cell. Test two sources with the same
  publication date, a newer attempt created after plotting, and a blocked
  navigation with an unsaved draft. None of these clicks triggers OCR or
  changes review decisions.
