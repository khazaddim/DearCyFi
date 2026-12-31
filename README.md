# DearCyFi
DearCyFi is a specialized financial charting widget for use in the DearCyGui GUI library.

## Demo

The primary demo app is maintained in a separate repository:

- https://github.com/khazaddim/DearCyFi_Demo
- Included in this repo as a submodule at `examples/DearCyFi_Demo`

If you cloned this repo without submodules, initialize it with:

```bash
git submodule update --init --recursive
```

To run the standalone date-context repro with the custom DearCyGui environment
(`.venv-dcg`), use the PowerShell launcher from the repository root:

```powershell
.\run_date_context_repro.ps1
.\run_date_context_repro.ps1 --headless --repair compare
.\run_date_context_repro.ps1 --headless --iso8601
.\run_date_context_repro.ps1 --help
```

The launcher forwards repro arguments and uses `.venv-dcg` without requiring
activation. Omit `--headless` to open the interactive viewport. The **Lock axes
(pan/zoom)** checkbox locks or unlocks both chart axes; it starts checked.
`--iso8601` enables year-first labels: `2025-07-09` for full dates and `07-09`
for month/day-only ticks, without leading dashes.

## Install

Editable install for development:

```bash
python -m pip install -e .
```

Standard install from source tree:

```bash
python -m pip install .
```

This development branch requires the custom DearCyGui branch that exposes
`dcg.PlotColorBars`. Candle volume and horizontal liquidity overlays fail with
a clear runtime error when that API is unavailable.

## Color Bar Rendering

`PlotCandleStick` renders volume with bottom-anchored `PlotColorBars`. Volume
magnitudes are clipped to non-negative values and normalized so the largest
visible input occupies 20% of the plot height. Up candles use the bull color,
down candles use the bear color, and `volume_kwargs={"colors": ...}` can
override that mapping. The bars use normalized value space and do not affect
axis fitting, so their screen-relative height remains stable during Y-axis
pan and zoom.

`DearCyFi.load_horizontal_bars(...)` uses native right-edge anchoring and
accepts `value_space="data"` or `value_space="normalized"`. Exact apparent
horizontal sizing across every zoom level remains approximate until
volume-weighted price sampling is implemented.

The legacy `dearcyfi.DCG_Bar_Utils.PlotHorizontalBars` helper remains
importable for compatibility but is deprecated. New code should instantiate
`dcg.PlotColorBars(horizontal=True, anchor="axis_max")`.

## Quick Import Check

```python
import dearcygui as dcg

from dearcyfi import DearCyFi, PlotEconometricSeries
```

## Econometric Series

Create low-frequency scalar data directly inside a `DearCyFi` plot:

```python
with chart:
	liquidity = PlotEconometricSeries(
		context,
		dates=weekly_timestamps,
		values=weekly_values,
		label="Weekly Liquidity",
		markers=True,
		y_axis=dcg.Axis.Y3,
	)
```

The series is one legend-enabled `dcg.DrawInPlot` containing drawing
primitives: `DrawPolyline` runs for the line, optional `DrawCircle` markers,
and optional `DrawInvisibleButton` tooltip hit regions. Hiding the series from
the legend hides the line, markers, and tooltips together, and a hidden series
does not affect axis fitting. NaN values or timestamps break the line; they are
never interpolated. Basic observation tooltips show the label, original source
date, and value. `source_dates` remain unchanged when `set_plot_dates(...)`
applies transformed chart coordinates; `restore_source_dates()` returns the
line, markers, and tooltip hit regions to real time.

Styling options (sizes are screen pixels and stay constant while zooming):

| Option | Default |
| --- | --- |
| `line_color` | `(255, 196, 0, 255)` |
| `line_thickness` | `1.5` |
| `marker_color` | same as `line_color` |
| `marker_radius` | `3.0` |

Migration: the former native `line`/`markers` attributes and the
`line_kwargs`/`marker_kwargs` options were removed. Passing either kwargs option
raises a `ValueError`; use the styling options above. Other `DrawInPlot`
options such as `show` or `ignore_fit` are accepted; `axes` is rejected in
favour of `y_axis`.

Candles and econometric series accept `Y1`, `Y2`, or `Y3` while retaining
`X1` as the shared time axis. Candles default to `Y1` through
`DearCyFi.set_data(..., candle_y_axis=dcg.Axis.Y1)`, and econometric series
default to `y_axis=dcg.Axis.Y1`. The selected axis applies to each complete
composite, including candle volume, econometric markers, and tooltip hit
regions.

The host application owns axis presentation. Enable, label, and fit a secondary
axis explicitly, for example:

```python
chart.Y3.enabled = True
chart.Y3.label = "Weekly Liquidity"
chart.Y3.fit()
```

Y2 and Y3 remain available for application data such as econometrics and
Greeks, even when label-overlap or date-context diagnostics are enabled. These
optional X-axis flags share Y1 without changing its price scale or fitting;
they stay as compact, distinct bottom traces while Y1 pans, zooms, inverts or
changes scale. They are passive, do not appear in legends or chart snapshots,
and do not reserve or modify Y2/Y3. See the
[diagnostic-axis change](openspec/changes/refactor-chart-diagnostic-overlays/proposal.md).
Hover over `Diagnostics` entries in the chart's right-click menu for descriptions
of date-context labels, yellow date-context pulses, and green/red label-overlap
traces.

## Quote and Analytics Series

`PlotQuoteSeries` draws inward bid/ask brackets, a filled arithmetic midpoint
diamond and an optional larger hollow displayed-size-weighted diamond. The
weighted formula is `(ask * bid_size + bid * ask_size) / (bid_size + ask_size)`;
one zero size is valid, while missing, negative, non-finite or zero-total sizes
omit only the weighted diamond. A quote datum reports original bid/ask and
eligible midpoint, not displayed sizes. Use `mode="step"` with a finite positive
`max_hold_seconds` to carry visible state; it never establishes freshness.

`PlotAnalyticsSeries` draws one scalar metric with immutable
`AnalyticsConvention(metric, units, normalization=None, position=None, sign=None,
basis=None)` and `AnalyticsTrace(origin, source=None, model=None,
configuration=None, minuend=None, reference=None)`. IV, delta, gamma, theta,
vega and rho use the same renderer; signs and units are not converted. Optional
reference dates/values are paired by input row, never by nearest time. Provide
compatible conventions to enable solid links. Optional `profiles` are aligned
rows of `(value, density)` points over declared plotted support; `quantiles`
are aligned `(Q05, Q25, Q50, Q75, Q95)` rows. The host supplies uncertainty;
the renderer normalizes density to unit probability and uses a shared peak
across the series. Missing profiles/quantiles stay absent.

The optional `greek_candles` input is a row-aligned sequence of `None` or
`GreekCandle(interval_start, interval_end, open=None, high=None, low=None,
close=None, midpoint=None, underlying_open=None, underlying_high=None,
underlying_low=None, underlying_close=None, underlying_midpoint=None,
midpoint_basis=None, source=None, calculation=None)`. It shows host-supplied
Greek values evaluated at underlying candle inputs, not a price candle or a
pricing model. `show_greek_candles=False` is independent of `show_violins` and
`show_quantiles`. The preferred estimate remains a square; the optional Greek
midpoint is a separate filled diamond (default radius 6 px), behind the square
when coincident. The candle wick joins Greek-at-underlying-high and
Greek-at-underlying-low, including inverted signed put delta; the body joins
Greek-at-open and Greek-at-close and uses a doji for equal values. Bodies are
hollow; their outlines and wicks default to the same gold as the violin and
quantile strokes. Up, down and doji outlines can still be styled independently.
Missing components remain absent; a missing midpoint is never inferred from
Greek OHLC or copied from the primary estimate. Endpoint labels include units,
optional underlying prices and the declared source interval; midpoint labels
include the supplied basis. Candle width defaults to 0.5 of the supplied
interval (or the analytics glyph interval for a zero-length interval); override
it with `greek_candle_width_seconds` in native time coordinates. The independent
`greek_candle_*` color/size settings include body/up/down, wick, midpoint,
endpoint/annotation roles and stroke thickness. Snapshots retain these public
inputs and display settings, but not private source/calculation IDs.

Both series accept `y_axis` (`Y1` default, `Y2`, `Y3`), `show`, `no_legend`,
`markers`, `tooltip`, `tooltip_formatter(index, source_timestamp, datum)`,
`show_details`, `detail_zoom_threshold` (70 px/source second), and
`detail_font_size` (24 px). Details are native, non-fitting, zoom-gated
annotations; navigation does not rebuild them. Quote `quote_label_gap` is 6 px
(0–30 in the fixture); leader length is 8 px and text spacing is 3 px.
`glyph_weight=0.25` is independent for each series. Quote brackets and point
markers shrink when crowded and never exceed their pixel cap; violin/quantile
widths are source-time coordinate widths and grow with X zoom. The minimum
positive native timestamp spacing determines the interval; an explicit
`glyph_interval_seconds` overrides it and isolated/equal-time data use 1 second.
All role colors expose independent RGBA; alpha zero is presentation only.
Use `configure_display(**options)` for presentation changes and `update_all`
for atomic replacement of aligned render inputs.

Use `chart.register_time_series("id", series)` for projection and datum hits.
`chart.set_candle_layer("id", dates=..., opens=..., highs=..., lows=...,
closes=..., volume=None, label=..., y_axis=..., in_gap="next")` creates an
independent candle source; `remove_candle_layer("id")` removes it. The primary
`"candles"` ID remains reserved. Set `allow_time_collapse=False` on an
inspection pane to reject collapse and collapsed snapshots without changing
ordinary charts. New snapshots use explicit `quote`, `analytics` and
`candle-layer` kinds; older readers reject them explicitly.

## Datum Click Callbacks

Install a chart callback to inspect the exact input row behind a candle or a
registered `PlotEconometricSeries` observation:

```python
from dearcyfi import CandleDatum, DatumClickEvent, DearCyFi, PointDatum

records_by_series = {"weekly-liquidity": weekly_records}

def on_datum_click(event: DatumClickEvent) -> None:
    record = records_by_series[event.series_id][event.index]
    show_details(record, event.datum)

chart = DearCyFi(context, on_datum_click=on_datum_click)
chart.register_time_series("weekly-liquidity", liquidity)
chart.on_datum_click = None       # disable
chart.on_datum_click = on_datum_click
```

`DatumClickEvent`, `PointDatum`, and `CandleDatum` are frozen dataclasses.
The event contains `series_id` (registration ID; built-in candles use
`"candles"`), `index` (zero-based input row, not the candle index label),
`source_timestamp` (original POSIX seconds), `plot_x` (rendered datum X,
not pointer X), and `datum`. `PointDatum` has raw `value`; `CandleDatum` has
raw `open`, `high`, `low`, `close`, and `volume`. Absent or non-finite volume
is `None`; explicitly supplied `0.0` remains zero. This does not change the
zero-filled volume bars or streaming defaults. On restore, saved data is the
new input: a stored zero cannot reveal whether it was originally defaulted.
`QuoteDatum` has raw `bid`, `ask` and eligible `midpoint`; absent values are
`None` and a zero bid is preserved.

Clicks work with tooltips and markers off. Only a primary press and release
on the same visible datum without dragging reports an event; a line segment
away from an observation, volume bar, unregistered series, or interactive
tool gesture does not. The topmost overlapping target wins. Delivery runs on
the DearCyGui context's callback queue, outside rendering and chart locks;
pending hits are discarded when their targets, registration, or callback
change, or a successful chart restore publishes new targets. The live
callback survives restore and is not stored in chart documents.

Hosts own `records_by_series` and must align it with the original input
arrays, including missing rows and duplicate timestamps. The index is not
durable across replacement or reordering; update the mapping on the same
mutation boundary as the series and rebuild it after restore (for example via
`on_chart_restored`). Resolve the record in the callback, not later in
another UI context. If navigation must cross into another UI context, dispatch
that resolved record rather than a row index to be looked up later.

## Candle Indicators

SMA indicators can be calculated directly or managed by a `DearCyFi` chart:

```python
from dearcyfi import SMA

result = SMA(period=20, field="close").calculate({
	"dates": candle_dates,
	"opens": opens,
	"highs": highs,
	"lows": lows,
	"closes": closes,
})
sma_values = result["sma"]

instance = chart.create_indicator(
	type="SMA",
	period=20,
	field="close",
	y_axis=dcg.Axis.Y1,
	line_color=(255, 196, 0, 255),
)
```

The SMA period is a positive integer count of existing candle observations.
The input field is `open`, `high`, `low`, or `close`. Output is `NaN` until
the window is complete and is `NaN` whenever any value in the window is
non-finite. Timestamp gaps do not add synthetic observations or reset the
window. Indicator instances have independent stable IDs and legend entries;
valid edits preserve legend visibility, style, Y-axis, viewport, and time
projection.
`line_color` is an independent RGBA tuple of integer channels from 0 to 255
for each indicator instance. The demo exposes a color editor when adding or
editing an SMA.

Use chart methods to change a managed indicator:

```python
chart.edit_indicator(
	instance.instance_id,
	period=30,
	field="high",
	line_color=(40, 120, 220, 255),
)
chart.remove_indicator(instance.instance_id)
```

Candle replacement, latest-candle revision, append, and generic
`append_sample("candles", ...)` / `update_last_sample("candles", ...)`
operations recalculate every managed indicator from canonical candle values.
Direct mutation of an indicator is unsupported; mutate candles instead.

## Collapse Source Selection

`DearCyFi.set_data(...)` registers its candle series as `"candles"` and selects
it by default. Additional scalar series can follow the same map:

```python
chart.register_time_series(
	"weekly-liquidity",
	liquidity,
	in_gap="next",
)
chart.collapse_source_id = "candles"
chart.collapse_time_chart()
```

Only `collapse_source_id` contributes timestamps to gap detection. A follower
inside a removed interval can use `in_gap="next"` to snap to the first source
timestamp after the gap or `in_gap="previous"` to snap to the last timestamp
before it. Use `restore_time_chart()` to restore all registrations. Removing an
active source also restores the remaining series and clears the selection.

The collapsed X-axis labels and cursor tag use the same time conversion.
Before the first source timestamp, time is unchanged. After the last source
timestamp, the display adds back the total time removed from gaps:
`real_time = endpoint_source_time + (x - endpoint_plot_x)`. This reverses
follower projection there, so a tick at a registered follower observation
displays its original time at the axis's current precision. Outside the source
range, labels use ordinary elapsed time without inferring trading sessions,
holidays, or gaps in unloaded data. A follower's tooltip reports the
observation's original timestamp even when no tick lands on it. A custom
cursor formatter receives the resolved timestamp and controls the tag text.

To see this in the demo, enable **Collapse Time** and pan or zoom past each
end of the candles. Compare the axis with a weekly liquidity marker's
tooltip, then turn off **Collapse Time** to compare against the original timeline.

## Plot Context Menu

`DearCyFi` requires a custom DearCyGui build that supports widgets attached to
the native plot context menu. Unsupported builds raise a compatibility error
when a chart is constructed.

Right-click the chart to:

- toggle `Collapse Time`;
- choose `Vectorized Collapse` for the next collapse (it is selected by
  default);
- inspect `Gaps n' Chunks`;
- see the current `Collapse source`; and
- open `Diagnostics` for date-context labels and diagnostics;
- use `Save Chart...` and `Open Chart...` for portable snapshots.

Hover over a menu entry to see a short explanation of its effect.
Changing the vectorized method while collapsed does not reproject the active
chart; it affects the next collapse only. Menu checkmarks follow direct API
calls, source changes, data replacement, restoration, and collapse failures.
Gap reports and programmatic collapse actions use the chart's `on_status`
callback.

### Drawing selection and edit history

**Work in progress:** Keyboard routing, pointer selection, group movement,
clipboard placement, and the history dialog are not yet fully implemented or
verified. Do not rely on the shortcuts below until this change is complete.

Click an interactive drawing to select it; Ctrl+click adds or removes it from
the selection. Dragging a selected drawing moves the selected group; dragging a
handle resizes only that drawing. The chart-right-click menu provides Undo,
Redo, and **Drawing History...**.

- `Ctrl+Z`: undo
- `Ctrl+Y` or `Ctrl+Shift+Z`: redo
- `Ctrl+C` / `Ctrl+X` / `Ctrl+V`: copy, cut, paste
- `Delete`: delete selected drawings

The clipboard is shared only by charts in the same DearCyGui context and is
not saved. Text fields suppress drawing shortcuts. History keeps up to 1,000
entries by default and warns above 800 entries.

## Chart Snapshots

Right-click a DearCyFi chart and choose **Save Chart...** or **Open Chart...**
to select a local file in the native OS file picker, filtered to JSON snapshots.
Save adds `.json` when the path has no suffix and asks before overwriting
an existing file. Open asks before replacing that chart. Cancel
before publication to leave the chart and file unchanged. Errors leave the dialog
open with **Choose File...** to select another path or retry. Once publication has begun, Cancel
waits for completion instead; the dialog then closes and reports the result.
File work runs off-thread, with completion dispatched through the context queue
(including the demo's asyncio queue).

**Version 1 limitation: hidden series reopen visible.** Save includes the data
for hidden series but does not remember which ones were hidden, whether by a
legend click or by application code. You can hide them again after opening.
Axis enablement and legend configuration are still restored.

```python
snapshot = chart.capture_chart_state()       # detached, JSON-compatible dictionary
chart.save_chart("my-chart.json")             # refuses an existing path
chart.save_chart("my-chart.json", overwrite=True)

other_chart.open_chart("my-chart.json")       # replaces managed contents in place
other_chart.restore_chart_state(snapshot)     # equivalent, without a file
line = other_chart.get_time_series("my-series-id")  # get the replacement instance
```

Invoke the programmatic methods on the same mutation boundary as your chart
updates (for example, the DearCyGui callback queue or the application's event
loop). The programmatic path APIs use the exact supplied path and do not prompt.
You can set `chart.on_chart_restored` to a callback that receives the chart after
a successful replacement, so your application can rebind controls and stop
stale producers. Validation raises `ChartPersistenceError` (a `ValueError`);
file access and overwrite errors raise `OSError` subclasses.

Version 2 snapshots include undo/redo history and the current history position.
Valid version 1 files open once with an empty history and save as version 2.
If saved history is malformed or inconsistent, the drawings still open at their
saved geometry with history discarded; DearCyFi warns and writes a JSON
diagnostic report to the history diagnostics directory.

A version 1 file is a strict UTF-8 JSON object with `format: "dearcyfi-chart"`,
`version: 1`, `chart`, and ordered `series`, `indicators`, and `drawings` arrays.
It is limited to **64 MiB**, including JSON syntax and whitespace. Each item has
a stable `id` and `kind`; see the
[field reference](openspec/changes/archive/2026-11-29-add-chart-persistence/design.md#version-1-field-reference)
for the exact keys. The supported kinds are:

| Kind | Stored data and presentation |
| --- | --- |
| `candles` | Source OHLCV, explicit JSON-scalar index (or generated index), optional time counts, candle colors/weight/tooltip, and separate volume bar display |
| `econometric` | Registered scalar observations in source order, `next`/`previous` gap policy, line and marker styles, tooltip toggle |
| `horizontal-bars` | One chart-owned overlay with lengths, price levels, fill and outline colors, weight, anchor and data/normalized mode |
| `sma` | Candle input, period, OHLC field, and line display; values and warm-up gaps are recomputed |
| `range-box` | Source-time bounds and Y values, axis, colors, hit size, minimum size and anchor-tooltip options; handles are recreated |

Source dates and drawing anchor times are Unix seconds in UTC; version 1 source
series dates use the supported ImPlot time range (1970 through the start of
3000). Candle dates are strictly increasing. A missing econometric value or
volume sample is `null`, not `NaN`; missing OHLC values are not supported. The
chart section includes X1/Y1/Y2/Y3 settings and initialized limits, legend and
anchor-tooltip settings, and date options. It retains the collapse source,
preferred method, active gap definitions, and the rendered X1 limits, even when
a limit is inside a retained gap.

Open replaces the managed contents rather than merging; an empty snapshot
clears them. Unregistered host-owned plot children, other plots, provider
controls, callbacks, themes, custom formatters, and live connections are not
serialized; callbacks and custom decorations for replaced items can be attached
again by the host. Transient diagnostics are cleared on Open.
Unknown fields, kinds, or versions are rejected rather than
partially loaded. New explicitly supported kinds can use the same envelope;
incompatible schema changes need a new version or an explicit migration.

Snapshots contain **the actual source data**, not a reference to a provider.
They are local, unencrypted files. Before sharing one, check that its market
data, labels, and annotations can be disclosed or redistributed.

## Incremental Streaming

Streaming is synchronous and provider-neutral. Bulk-load a series first; each
mutable registration infers its median positive interval from at least two
finite, strictly increasing source timestamps on its first check or mutation.
That cadence remains fixed until `set_data(...)` replaces candle history or
the mutable registration is replaced. Timestamps are Unix seconds as floating
point values; candle timestamps identify interval starts.

The chart exposes generic operations for candle and scalar econometric
registrations:

```python
matches, latest_start = chart.check_last_sample("candles", event.timestamp)
if matches:
    chart.update_last_sample("candles", close=event.close, volume=event.volume)
else:
    chart.append_sample(
        "candles",
        timestamp=event.timestamp,
        open=event.open,
        high=event.high,
        low=event.low,
        close=event.close,
        volume=event.volume,
    )
```

For scalar series, use the same operations with the `"value"` field. Candle
convenience methods are `check_last_candle(timestamp)`,
`append_candle(timestamp=..., open=..., high=..., low=..., close=...,
volume=0.0)`, and `update_last_candle(...)`. The check returns
`(matches_latest_interval, stored_latest_source_timestamp)`; an empty series
returns `(False, None)`. The latest interval is half-open. Its boundary
tolerance in seconds is
`max(min(0.001, interval * 1e-6), 8 * max(ulp(start), ulp(query), ulp(end)))`.
Precision too coarse to distinguish adjacent intervals raises an error.

Append is not an implicit upsert: arrivals less than one cached interval after
the latest source timestamp are rejected. Equal-cadence appends preserve the
real timestamp without removing more time. Longer intervals are accepted as
gaps; while collapsed, only the excess over the cached cadence is removed for
an append to the selected collapse source. While uncollapsed, all accepted
timestamps remain at real coordinates. Latest updates replace only supplied
values. Candle volume is replacement data, and the complete resulting candle
must satisfy finite OHLCV, nonnegative volume, and
`low <= open/close <= high`.
When no candle index was supplied to `set_data`, appended candles extend the
default zero-based index. With a custom index, the appended label is its source
timestamp in seconds rather than a guessed successor for an arbitrary label.

Projection-only registrations remain valid collapse followers but do not
support streaming mutation. A check miss does not guarantee that append will
pass interval and payload validation.

Async providers should normalize events and serialize each check/mutation pair
on the chart-owning thread. There must be no `await` between the check and its
mutation:

```python
def apply_event(chart, event):
    exists, latest_timestamp = chart.check_last_candle(event.timestamp)
    if exists:
        chart.update_last_candle(**event.ohlcv)
    else:
        chart.append_candle(timestamp=event.timestamp, **event.ohlcv)

# Await provider I/O outside this callback, then enqueue apply_event as one
# serialized chart update and report its validation errors to the application.
```

This API does not provide initial bulk collection, broker adapters, historical
correction, calendar-aware cadence policies, tick aggregation, or rendering
optimizations. See the [demo streaming walkthrough](examples/DearCyFi_Demo/README.md)
for a synthetic visual example.

## Interactive Range Boxes

`DearCyFi` now exposes a chart-managed range-box tool whose X anchors stay in
canonical source time even when the visible chart is collapsed:

```python
from dearcyfi import RangeBoxGeometry

chart.set_data(...)

box = chart.add_box(
	geometry=RangeBoxGeometry(
		left_time=source_left_ts,
		bottom=price_low,
		right_time=source_right_ts,
		top=price_high,
	),
	on_geometry_committed=lambda tool, geometry: print(tool.tool_id, geometry),
)
```

Omitting geometry uses a default box derived from the current chart view or
loaded candle extents. `chart.tools` returns all managed interactive tools, and
`chart.boxes` returns just the active range boxes in chart order.

Each `RangeBoxTool` exposes immutable `source_geometry`, projected
`plot_geometry`, semantic `anchor_roles`, and canonical anchor lookup through
`get_anchor(role)`. Programmatic `set_geometry(...)` uses the same validation
and committed-callback path as interactive updates.

Hovering a corner anchor shows a simple tooltip with the tool ID, anchor role,
source-formatted date/time, and current price. These tooltips stay tied to real
timestamps after collapse and update live while an anchor moves.

This initial tool foundation intentionally stops at hover tooltips and range
selection. Fibonacci levels, persistent labels, and candle-derived aggregation
logic remain deferred follow-up work.
