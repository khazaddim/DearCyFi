## Context

The research comparison ladder distinguishes Greeks computed at reported IV,
quote-derived results, broker-candle-derived results, cross-provider candle
prices, and historical-candle-derived results. Reported analytics are an
empirical reference, not ground truth. The UI exposes these as separate,
unsubstitutable paths, including unavailable paths; no report implies that the
broker's internal model inputs are known. A held contract need not satisfy the
research strategy's entry filters to be displayed.

The branch already has composite `PlotEconometricSeries`, `register_time_series`,
and queued `on_datum_click`; `set_data` owns the reserved `"candles"` series.
Registration recognizes some scalar series as fixed-cadence streaming targets.
Snapshots dispatch series by explicit type/kind and restore through a detached
staging chart; the current document envelope is v2 with drawing history.
The demo tab bar and provider-neutral `DatumInspector` live in the
`examples/DearCyFi_Demo` git submodule, not in the library.

## Goals and non-goals

- Deliver reusable series and a real demo consumer incrementally without waiting
  for external data or a research host.
- Preserve original observation coordinates and exact-record provenance, with
  known host calculation/comparison times as separate metadata and unknown
  broker valuation times left unknown. Do not require Native/Matched remapping.
- Show how a candle-derived Greek varies with underlying OHLC inputs without
  conflating a hypothetical calculation with a probability distribution or
  moving the preferred estimate.
- Do not add provider/lake/credential dependencies, calculate a financial model,
  infer latency, normalize corporate actions, rebuild the data lake, or certify
  market-data quality or model accuracy.

## Decisions

### Series and chart API

The proposed public API is keyword-oriented and follows the current renderer
conventions. Keep styles explicit; stroke, marker and annotation sizes are
positive screen pixels, glyph weights are dimensionless, and interval inputs
are source-time seconds. Analytics violin/quantile widths are time-coordinate
widths, not pixel sizes. Input columns are copied before publication; ordinary
columns are one-dimensional, while distribution profiles are aligned per-row
sequences of value/density pairs. Missing numeric values use `None` at the
payload/JSON boundary and NaN in render arrays.

| Surface | Proposed shape |
| --- | --- |
| `PlotQuoteSeries(context, *, dates, bids, asks, ...)` | Optional `source_dates`, `midpoint_eligible`, `bid_sizes`, `ask_sizes`, `break_before`; `mode="observations"` or `"step"` with a finite positive `max_hold_seconds`; `show_bid`, `show_ask`, `show_midpoint`, `show_weighted_midpoint`, `show_band`, `markers`, `tooltip`; explicit component colors, stroke/marker sizes, `glyph_weight`, optional `glyph_interval_seconds`, and detail-label settings below. |
| `PlotAnalyticsSeries(context, *, dates, values, convention, trace, ...)` | Optional `source_dates`, `break_before`, `max_visual_gap_seconds`, aligned `statuses`; existing scalar line/marker controls and `connect` (default off); one immutable primary `AnalyticsConvention` and `AnalyticsTrace`. Optional aligned `reference_dates`, `reference_values`, `reference_convention`, `reference_trace`, distribution profiles and quantile summaries add paired-comparison visuals without changing the primary scalar's meaning. Optional aligned `greek_candles` and `show_greek_candles=False` add a separate candle-input sensitivity overlay. Explicit `show_reference`, `show_pair_links`, `show_violins`, `show_quantiles`, `show_guides`, `glyph_weight`, optional `glyph_interval_seconds`, marker shapes, role colors and detail-label settings. |
| Both series | `label`, `y_axis=dcg.Axis.Y1`, `no_legend=False`, optional `tooltip_formatter`, and supported parent/plot-item options. `update_all` takes the required render columns and their aligned optional columns as complete replacement data, plus optional `label`; omit aligned options to reset them to their documented defaults, not to reuse unrelated rows. Style changes are separate from data replacement. `source_dates`, `plot_dates`, `set_plot_dates`, and `restore_source_dates` follow the existing registration protocol. |
| `DearCyFi.set_candle_layer(series_id, *, dates, opens, highs, lows, closes, volume=None, label, y_axis=dcg.Axis.Y1, in_gap="next")` | Create/update a registered supplemental source owned by this chart using the existing candle renderer. `remove_candle_layer(series_id)` removes it. Reject collisions with the primary/reserved ID or a non-layer series. Store optional raw volume for inspection/snapshot; no supplemental volume plot is required. |
| `DearCyFi(..., allow_time_collapse=True)` | Runtime chart policy; synthetic workspace creates every pane with `False`. Both collapse entry points, the menu, and restore honor it. Do not persist the host's policy as chart data. |

`AnalyticsConvention` is an immutable value with metric and explicit units,
normalization/scale (e.g. per share, contract, or position), position and delta sign
conventions, and metric-specific basis (e.g. IV decimal/percent, theta time basis,
vega/rho per unit or percentage point). Fields distinguish unknown from not
applicable. `AnalyticsTrace` identifies origin, source and optional model and
configuration, with explicit minuend/reference trace IDs for differences. These
descriptors come from the host, not the legend label. A difference supplies the
named path-minus-reference values; the host owns the matched IDs and verifies
compatible conventions before publishing a comparable trace.

The quote default draws observations, not continuous state; no future point is
required to inspect an isolated observation. Step support ends at the earliest of
the next event, a break/invalidating event, or the declared hold limit. A step
draws no valid spread when either side is missing, negative, crossed, or excluded
by the midpoint policy; the single valid side can still appear. A finite locked
quote or zero bid is not automatically excluded from display. No step confers IV
eligibility. Where applicable, project step endpoints through the same registered
time map as observation coordinates; do not add source-time hold seconds to a
collapsed coordinate. Preserve source timestamps, row order within equal times,
and original row indices. Exact coincident hit targets use normal topmost
precedence; the host's record list offers selection by ID when points cannot be
picked separately. Quotes and analytics use validated bulk publication, not
fixed-cadence streaming adapters or upserts.

### Mockup V2 visual contract

[quote_analytics_mockup_v2.py](../../../quote_analytics_mockup_v2.py) is the visual
reference, not production code to transplant. Its ordinary plots, lack of hit
regions, hardcoded text widths and synthetic logistic distribution are prototype
shortcuts. Preserve its native non-fitting annotation clip/scale pattern rather
than replacing it with Python view-change callbacks. Implement the visuals using
the existing composite series lifecycle, shared tooltip/click machinery and
host-owned data. Data glyphs, other decorations and hit regions are children of
the owning legend item. Annotations use a private, lifecycle-owned non-fitting
plot layer as described below, with no independent legend entry. Do not introduce
a second IV/Greek renderer or a distribution/pricing engine.

#### Quotes

Observation mode uses an inward-facing bracket centered at each raw bid and ask:
lower bid legs face up and upper ask legs face down. Bracket separation encodes
spread at one instant; short legs never encode duration. An eligible arithmetic
midpoint is a small filled diamond. Optional displayed quote sizes yield
`(ask * bid_size + bid * ask_size) / (bid_size + ask_size)`, drawn as a larger
hollow diamond behind the filled midpoint. Both prices share the quote timestamp.
The weighted value uses the same two-sided price eligibility as the midpoint,
and requires two finite nonnegative sizes with positive total; missing, invalid
or zero-total sizes suppress it without suppressing valid raw sides. One zero
size is valid. Displayed sizes are not traded volume or executed prices and are
not added to the existing `QuoteDatum` payload; record-aware inspection supplies
size metadata and the derived weighted value when available.

The mockup defaults are bracket half-width 9 px, leg length 5 px, midpoint radius
3 px and weighted radius 8 px. Keep strokes readable in screen pixels and scale
the shape proportions together when crowded. `glyph_weight=0.25` budgets a
half-width equal to the weight times the timestamp interval; quote glyphs shrink
to that budget but never grow beyond their configured pixel footprint. Resolve
the interval from the smallest strictly positive spacing between distinct native
primary timestamps, or an explicit `glyph_interval_seconds`; use a documented
1-second nominal fallback when no positive spacing exists. Equal-time rows are
not deleted to determine spacing. Width is decorative, not an inferred hold.

#### Analytics and supplied uncertainty

A paired-comparison item retains one primary scalar trace (the estimate) and its
own convention. Optional reference columns are display endpoints paired by input
row, with a separate immutable convention/trace descriptor. Use filled squares
for estimates and filled circles for references. Draw both at their own native
coordinates, even when a reference is earlier, later, simultaneous, or outside
the primary time span. Solid pair links connect only supplied eligible pairs;
they are not a nearest-time join, interpolation, residual bar or evidence of
causality. Reference values remain raw and inspectable when conventions are
incompatible, but no eligible pair link/difference is fabricated. `show_reference`
controls inline reference components. In the workspace, native references use
independently registered analytics traces for source hits; disable duplicate
inline reference markers and let the coordinator gate links on both sources'
visibility. Standalone inline references are display decorations, not primary
scalar hit targets. Pair links and uncertainty are children of the owning
estimate item; hiding it suppresses the whole composite. Paired endpoints remain
display inputs, not a new primary datum index or a source of guessed research
IDs; the workspace's exact-ID record list/pin resolves selected references.

Optional `show_guides` uses dotted chronological paths within each trace, with
screen-pixel dot/gap lengths and the existing missingness/discontinuity/gap
limits. It is distinct from solid pair links and defaults off; no guide crosses
from an estimate to its reference. The primary scalar `connect` option remains
available independently of pair links. Marker visibility, pair links, guides,
violins and quantiles are independently controllable.

Each primary row can carry an optional value/density profile with explicit
plotted support (the mockup uses Q01-Q99) and a Q05/Q25/Q50/Q75/Q95 summary in the
primary metric's units. The host supplies these; do not derive uncertainty from
candles, spread, sample count or the preferred estimate. Validate aligned rows,
ordered finite support, nonnegative finite densities with positive area, ordered
quantiles, and consistency with declared support before publication. Normalize
profiles to unit probability over their declared support and use one shared
density-to-width scale per metric/convention comparison group; do not normalize
each violin to its own peak or encode sample count. The same normalization
applies when only quantiles or only violins are drawn, and is independent of
visibility or pan/zoom.

A translucent symmetric violin is centered on the estimate timestamp. A thin
vertical Q05-Q95 spine, thick Q25-Q75 spine, and five horizontal quantile ticks
show middle 90%, middle 50% and median; the median uses a contrasting color and
the widest tick. Default tick half-width fractions are 0.45/0.65/1/0.65/0.45.
The preferred estimate remains a separate square and need not equal Q50. The
violin support is labeled as plotted probability support, not hard bounds.
Quantiles can render without a density profile, violins without a quantile
summary, and missing summaries never become zero-width fabricated uncertainty.

`glyph_weight=0.25` for analytics is independent of the quote setting. It sets
violin/tick half-width in time coordinates using the interval policy above, so
these widths grow on screen as X zoom increases; they are not capped pixel
markers. Estimate/reference point markers retain their configured pixel cap and
shrink when crowded. Changing width affects neither Y values nor pair endpoints.
All secondary reference coordinates, uncertainty centers and label anchors use
the same registered time map as the primary dates. Extend common projection
preparation to project secondary source anchors transactionally; never clamp a
reference to the primary span or add a source-time width/offset directly to a
collapsed coordinate. Native elapsed-time workspace panes keep collapse disabled.

#### Greek-valued candle overlay

This is a distinct optional overlay owned by `PlotAnalyticsSeries`, not a
second analytics renderer, a quantile replacement, or a supplemental price
candle. It answers: "How much does the Greek change when the underlying candle
open, high, low or close is substituted for the preferred underlying input?"
The host calculates and supplies each hypothetical Greek. DearCyFi SHALL NOT
price contracts, choose a candle midpoint, assume a model, infer IV, or
transform OHLC prices into Greek values.

Proposed aligned input: `greek_candles` is a row-aligned sequence of
`None` or a record containing `interval_start`, `interval_end`, `open`,
`high`, `low`, `close`; optional `midpoint`, `underlying_open`, `underlying_high`,
`underlying_low`, `underlying_close`, `underlying_midpoint`,
`midpoint_basis`, and public `source`/`calculation` descriptors. All Greek
values use the primary analytics convention and its units. The candle's
open/close are the host's Greek values evaluated at the underlying candle's
open/close; high/low are evaluated at the underlying candle's high/low.
The optional underlying fields are for explicit input inspection, not
coordinate conversion. The primary `values` remain the preferred estimate
(for example, the Greek evaluated at a candle midpoint when the host declares
that basis); it is not inferred from, or required to equal, the candle fields.
The optional `midpoint` is a host-supplied Greek value for the candle's
underlying midpoint, not an average of the Greek OHLC endpoints. It is drawn
as part of the candle mode; it is not implicitly copied from `values`, and
missing midpoint data stays absent. When a host supplies the same value as
both primary estimate and candle midpoint, both representations may coexist
at that coordinate without changing either datum.
The demo's exact input candle ID and other private record IDs stay in its
fixture/store binding, not in chart snapshots.

The overlay is a literal candle in the Greek Y-axis: a wick between the
Greek evaluated at underlying high and the Greek evaluated at underlying low;
a body between the Greek evaluated at underlying open and close. Endpoint
roles are retained even when Greek-at-underlying-high is numerically below
Greek-at-underlying-low, as can happen for signed put delta. The body is
ordered geometrically without changing its endpoint roles; a zero-height
open/close body is a doji. It is not a min/max claim about all possible
Greek values or an interpolation through the candle; the wick and body do
not imply a continuous Greek trajectory. Body color, when enabled, denotes
Greek-at-close relative to Greek-at-open, not underlying price direction.

Use an explicit candle-width setting in native time coordinates, derived
from the supplied interval (default 0.5 of the interval) when no width is
supplied; for a zero-length interval use the existing analytics glyph
interval policy without inventing a candle interval. The center is the
primary row's plotted timestamp, not necessarily the midpoint of the source
interval; preserve the declared interval for labels and inspection. Apply
the existing registered time projection to the center and width endpoints
transactionally, including when the primary timestamp and candle interval
come from different source times. The synthetic elapsed-time panes keep
collapse disabled. Missing endpoints remain absent: available body or
endpoint components may draw independently without fabricating missing
values. The preferred estimate square remains visible when enabled.
The preferred estimate keeps its existing square when enabled; the candle
midpoint uses the quote-series filled-diamond pattern, with a separate
midpoint color and a screen-pixel radius larger than the estimate square
so coincident values remain distinguishable. The diamond is drawn behind
the square when they coincide. Its label identifies `Greek at underlying
midpoint` and the supplied Greek value/unit; when `midpoint_basis` is
provided it is included in the detail/tooltip. It is not the quantile
median and is not labeled Q50. The candle mode is independently selectable
alongside `show_violins` and `show_quantiles`; enabling it does not disable
those modes, and enabling either of them does not disable the candle mode.

Use the existing native non-fitting annotation builder for zoom-gated
labels: `Greek at underlying open`, `Greek at underlying high`,
`Greek at underlying low`, `Greek at underlying close`, with each numeric
Greek value and unit, plus `Greek at underlying midpoint` when supplied.
At a suitable detail zoom, include the supplied
underlying input price when available and the source candle interval/time
zone; never call these labels probability quantiles. Add explicit RGBA
controls for body, wick, midpoint and endpoint/annotation roles, and an independent
visibility switch. The overlay shares the owning analytics legend and
datum/tooltip lifecycle; it never creates a second legend entry or a
secondary primary datum index. An optional host tooltip may expose the
source candle ID and calculation lineage without writing private IDs to
the chart snapshot. The overlay SHALL be independently toggleable from
quantiles and violins, default off, and SHALL NOT change existing defaults.

Organize the analytics API and demo controls into named display modes:
`violin`, `quantiles`, and `greek_candle`. The names are conceptual groupings,
not mutually exclusive presets: multiple modes may be enabled together.
Keep their input columns and style controls separate and expose a shared
visibility control for each mode. The existing `show_violins` and
`show_quantiles` options remain supported; `show_greek_candles` is the new
counterpart. Group the demo controls in clearly labeled **Violin**,
**Quantiles**, and **Greek candle** sections, each with its own toggle and
relevant style controls. Shared analytics settings such as glyph weight,
details and endpoint/reference controls stay outside those sections.

#### Numerical detail and styles

**Implementation reference — read before implementing annotations:**
[quote_analytics_mockup_v2.py](../../../quote_analytics_mockup_v2.py).
Use `Mockup.__init__` for the non-fitting annotation layers and outer zoom clips,
`Mockup.add_detail_label` for point-bounds culling and fixed-pixel leader/background/
text composition, and `Mockup.render_quote_details` / `Mockup.render_details` for
label anchors, offsets and caching. The mockup's `smoke` function provides rendered
overview/close-up and unchanged-label navigation checks to adapt into production
acceptance. Run the reference with `python quote_analytics_mockup_v2.py --smoke`
in the supported DearCyGui environment when implementing. Reuse its native
annotation mechanism, not its standalone window, hardcoded text measurements,
synthetic distribution generator or glyph-resize callbacks as a label updater.
The requirements here govern production ownership, units, styles and lifecycle.

Reuse one shared native annotation builder for quotes, analytics endpoints and
quantiles. The required structure is the mockup's pattern:

```text
Plot
└─ DrawInPlot(ignore_fit=True, no_legend=True, axes=owning_series.axes)
   └─ DrawingClip(scale_min=detail_zoom_threshold, no_global_scaling=True)
      └─ DrawingClip(pmin=anchor, pmax=anchor, clip_rendering=False)
         └─ DrawingScale(origin=anchor,
                         no_parent_scaling=True,
                         no_global_scaling=True)
            ├─ DrawLine(thickness=-leader_thickness)
            ├─ DrawRect(fill=label_background_color)
            └─ DrawText(size=-detail_font_size)
```

The outer native clip evaluates zoom in plot coordinates before the inner scale
switches to pixel offsets. The point-bounds clip skips an entire label when its
anchor is offscreen; leave `clip_rendering=False` so it does not GPU-clip text to
a zero-area rectangle. The plot's clip rectangle handles text crossing the plot
boundary. `DrawingScale` transforms the anchor with the plot but keeps text and
leader offsets in fixed pixels; negative text size and stroke thickness preserve
screen-pixel sizing. The default threshold is 70, with visibility strictly above
that native `scale_min` boundary. Background RGB/alpha remains configurable.

This chain SHALL handle annotation zoom gating, offscreen culling and placement
natively. Ordinary X/Y zoom, pan, linked-axis updates and viewport resize SHALL
NOT trigger label-related Python render/axes-resize callbacks, polling, text
formatting, geometry updates or item reconstruction. Build/cache labels on data,
metric, style, detail-control or projected-anchor changes only. Native projection
transforms during navigation do not count as new source/projected-anchor data.
This constraint is specific to annotations, not unrelated cursor coordination,
existing hover/click callbacks or the separate glyph-density controls.

`ignore_fit` belongs to the annotation `DrawInPlot`, not the data item: keep data
glyphs and finite anchors contributing to normal axis fit. The native API scopes
fit suppression to `DrawInPlot`; do not assume a nested drawing clip can disable
fit or nest a plot element as a drawing child. Treat the annotation layer as a
private sibling owned by the logical series. It uses the same axes, has no
independent legend entry or registration, and is removed/replaced with the
series. Synchronize its effective visibility with the owning series and relevant
component/source visibility on discrete legend, show/hide and lifecycle changes,
not by polling on every frame or zoom. Hidden owners must never leak labels;
updates must preserve the owner's hidden state. This is the explicit exception
to physical child ownership needed to preserve the native non-fitting pattern,
not a second independently toggleable series.

#### Legend ownership and annotation lifecycle

**Hide/show implementation reference:**
[`PlotEconometricSeries`](../../../src/dearcyfi/econometric_series.py), especially
its constructor, `render`, `update_all`, `set_plot_dates` and tooltip lifecycle.
Quote and analytics series must behave like this existing native `DrawInPlot`
series: use the inherited `show` property and native legend identity, expose
`no_legend=False` by default, and do not shadow native `label` or introduce a
parallel visibility state. `show=False` and legend hiding both suppress all
visuals, interaction and fit. Setting `show=True` does not override a still-hidden
legend item, and showing through the legend does not override `show=False`.
Rebuild from validated state without resetting either visibility control; native
label changes retain the item identity and hidden state.

Reuse [`_DrawnHoverCondition`](../../../src/dearcyfi/_series_tooltips.py) for tooltip
conditions and the existing datum dispatcher for hits. Skipped drawing children
can retain stale `hovered=True`; that must not keep a tooltip open or deliver a
hidden-series datum event. Clear active tooltips and old targets on rebuild and
remove tooltips/conditions when the series is removed. Tooltip widgets remain
outside the legend-enabled series, as in the econometric reference. The native
annotation sibling is an additional private owned resource, not a replacement
for these established lifecycle rules. Extend rendered hide/show parity checks
with it rather than copying a separate visibility controller from the mockup.

One logical quote or analytics series has one public legend entry. Its private
annotation layer must not create another entry, another registration or a
separately user-toggleable item. A quote toggle covers bid/ask brackets, both
midpoint diamonds, optional band/steps, labels, hover and datum targets. An
analytics toggle covers its primary glyphs, inline reference decorations,
selected-pair links, guides, violins, quantile spines/ticks, labels and targets.
An independently registered reference trace keeps its own legend identity;
hiding it also suppresses comparison links and reference labels that would
otherwise reveal it, without hiding the estimate or changing stored matches.

Compute annotation visibility from owner visibility, relevant source visibility
and component/detail controls; never treat a label's zoom gate as its owner's
visibility. Hiding closes active tooltips, disables datum delivery and excludes
data from fit. Showing restores only components enabled by their own controls;
annotations still obey native zoom/anchor clips and never affect fit. Rename,
style changes, bulk update and time projection preserve the legend-hidden state.
Removal and chart replacement delete old annotation layers and event bindings;
newly restored series retain the existing visible-on-reopen contract. Legends
must work with details and tooltips on or off, at overview and close-up, including
when an annotation anchor is offscreen. No orphan label or one-frame visible
leak from a hidden owner/source is acceptable. Verify this on the rendered custom
DearCyGui surface, not just by inspecting Python `show` flags or child counts.
Visibility synchronization is discrete lifecycle/legend work; native zoom/pan
label gating must remain callback-free.

#### Detail options and appearance

Both series expose `show_details`, `detail_zoom_threshold` (positive px/source
second), `detail_font_size` (positive px) and explicit annotation colors. The
visual fixture defaults to details enabled, threshold 70 px/second and size
24 px. Labels are hidden at overview scale, visible at sufficient X zoom, and
clipped/cullable at plot boundaries; they are not a corner readout or a tooltip
replacement. Quote labels show bid, ask, eligible midpoint and available weighted
price. Analytics labels show each displayed estimate/reference's own source time
and value with a row/pair identifier; quantile labels identify Q05 through Q95.
Use the host's labeled time/unit formatting, not literal synthetic seconds or
option-premium dollars for every consumer.

Labels use screen-pixel offsets/leader strokes from fixed data anchors. Expose
`quote_label_gap` (nonnegative px, default 6); the fixture control spans 0-30 px.
It changes glyph-edge-to-leader spacing only, with a separate 8 px leader and
3 px leader-to-text gap. Put midpoint labels left and weighted labels right so
equal-size coincidence stays distinguishable. Place estimate text above and
reference text below; earlier reference labels face left, later ones right,
and same-time references use right as a deterministic fallback. Use measured
font widths rather than the mockup's character-count approximations. Details
never alter fit or hit ownership. Cache label content/layout until data, metric,
style, detail controls or projected anchors change; the native clip/scale chain
handles ordinary navigation without Python label updates. Quote glyph-density
changes do not rebuild labels; an explicit analytics weight change can update
quantile-label anchors when it changes their time-coordinate tick widths.

Expose explicit RGBA colors rather than opaque internal primitive kwargs. Each
visual role has independently editable RGB and alpha: bid/ask, arithmetic and
weighted midpoint, optional band, estimate/reference marker fill and outline,
pair link, each chronological guide, violin fill and outline, outer/inner
quantile spines and ticks, contrasting median, and annotation text/leader and
optional background. Alpha is a display setting, not data eligibility; zero
alpha must not delete records or imply unavailable values. Document screen-pixel
stroke, marker and font sizes and the interval-based width controls. The initial
demo palette follows the mockup (teal bid, pink ask, pale-yellow midpoint,
lavender weighted, blue reference, amber estimate, muted links, contrasting
median); its violin fill/outline alpha starts at 45/175 out of 255. Library
series inherit the host background rather than imposing the mockup dark theme.

The demo starts with markers, weighted midpoint, selected pair links, quantiles
and details on where their input data exists, and violins/guides off. Metric
selection exposes at least Delta, IV and Vega fixtures with their signed/unit
labels; the complete workspace retains all six planned metrics. Glyph weights,
component/overlay toggles, label gap, colors and alpha change presentation only:
keep X/Y ranges, source coordinates, current generation and pin unchanged.
Metric changes preserve linked X and price Y and initialize only the newly
selected metric's own Y policy. Explicit Reset view restores the initial linked
X and metric-appropriate independent Y ranges without regenerating records.

### Interactions and workspace ownership

Extend `DatumClickEvent.datum` with immutable
`QuoteDatum(bid: float | None, ask: float | None, midpoint: float | None)`.
Missing is `None`; zero and crossed raw values survive. Analytics reuse
`PointDatum`; candles use `CandleDatum`. Quote decorations can supply several hit
regions, but they resolve to one observation and at most one event. Use the
existing dispatcher and drawn-hover condition, not an independent click router.
A series tooltip formatter receives `(index, source_timestamp, datum)` and
returns plain text; the host binds its series ID at construction. With no
formatter, use the default quote/raw scalar and source-time summary. Do not call
the formatter per frame. On formatter failure, log with series/row context and
show an explicit summary error without leaving stale tooltip UI. Formatters and
resolver maps are runtime-only and must not perform I/O or valuation.

The demo tab owns one coordinator, one fixture adapter and immutable record
store, one collection of linked DearCyFi panes, and an independent inspector.
The coordinator accepts a prepared display batch with a dataset/config identity,
generation, per-series row-ID maps, and frozen comparison records. Normalize,
select, and prepare off the render path. Publish replacement arrays, maps, and
generation together on the owning context before accepting further clicks.
Cancel stale targets and discard older load completions; keep the old generation
on a failed update. Resolve positional hits to immutable identities before
handing them to another context. Only reuse a pin across publication if the same
immutable identities are validated. A profile change labels an old pin; a new
calculation cannot silently take its place.

Use a guarded X-range and cursor coordinator. Do not link Y limits or use cursor
proximity to select calculation inputs. Use explicit cursor readout policy
(latest visible observation on or before the cursor within the displayed
per-stream age limit; otherwise absent, with age when present). This policy is
display-only. Highlight resolved, visible inputs without exposing hidden items
or changing the view. Reveal inputs explicitly zooms the linked X ranges to
resolvable visible inputs; report any hidden, missing-coordinate, or unavailable
inputs rather than substituting. A source observation click pins just that source
record.

### Time, matching, and provenance boundary

The original handoff T1's Native/Matched view requirement is superseded by the
separate `add-record-association-overlay` proposal. Keep observations at their
original declared coordinates and delete the existing demo's Native/Matched
selector, `_change_basis` callback and artificial 12-second remapping in the
pending cutover. There is no requirement to give asynchronous observations a
common timestamp. Preserve receipt/event/interval metadata and explicitly
unknown broker valuation times. Host-supplied calculation times and comparison
boundaries remain distinct metadata, not chart-generated alignment coordinates.
The existing elapsed-time-only workspace policy and selected estimate/reference
pair links remain unchanged; the new generic overlay owns cross-series groups
and its separate opt-in three-axis demo view.

Render POSIX seconds but retain source precision and stable record IDs in the
store. Keep instrument (including effective option terms), source, time basis,
quality/reasons, and sanitized raw reference separate from GUI IDs and labels.
Keep each record's event, receipt and, where applicable, retrieval time distinct.
Quote snapshots can reference separately updated/cached sides. Candle records
retain actual interval bounds/label, completion and revision; a close is the last
included trade, not proof of a trade at the endpoint. Download time is not a
historical receipt. Display civil time with an explicit zone; test DST and early
close with actual instants/bounds instead of assumed session hours.

Publish host-supplied comparison profiles and outcomes, not a generic matching
engine. The fixture's receipt-based causal baseline admits records received in
the inclusive two-second option and five-second underlying windows ending at
the valuation boundary. Choose the latest eligible receipt; break ties by a
documented stable stream/connection key, then sequence within that key (if
available) and record ID. This is deterministic, not an inference about
cross-stream order. For a chosen candle interval, select the latest completed
revision received by the cutoff; record an invalid selected revision as excluded
rather than silently using an older good one. Supply frozen `(option, underlying)`
offsets in seconds for zero `(0, 0)`, independent `(+1, 0)` and `(0, +1)`, joint
`(+1, +1)`, and an empty-window case. Shift the entire relevant selection
window, not valuation time, native timestamps, or candle identities. Zero
offsets reproduce baseline matches and eligibility. Positive offsets are not
measured latency; matches received after a causal cutoff are retrospective
only. These are fixture parameters, not tolerances for actual data or other hosts.

Each calculation record carries exact option and underlying input IDs (including
selected revisions/component sides), effective contract terms, valuation/expiry
and time fraction, model/configuration ID, profile/offsets, IV origin and solver
status/residual/low-vega state, rate/dividend policies and inputs, and price/share
basis evidence. Mark missing inputs explicitly. Broker-reported analytics have
captured metadata and separately labeled comparison matches, not assumed broker
pricing lineage. Raw, split-adjusted, and dividend/total-return bases are distinct
and versioned; expose supplied corporate-action markers/terms but never adjust
prices in a renderer. A split ratio does not establish an option deliverable.

### Snapshot boundary

Add explicit `quote`, `analytics`, and `candle-layer` source kinds to the current
kind-dispatched envelope, leaving the primary `candles` kind and drawing history
unchanged. Persist canonical source columns, order, declared serializable
descriptors, gap policy, and allowlisted display options. Include supplied bid/ask
sizes, paired-reference source timestamps/values and public descriptors, density
profiles with declared support, and quantile summaries as canonical render inputs.
Also persist optional aligned Greek candle inputs (interval, Greek OHLC,
optional Greek midpoint and underlying OHLC/midpoint/basis and public
descriptors) and allowlisted
overlay visibility/styles under the `analytics` kind. Do not persist private
source/calculation IDs, derived geometry or projected coordinates.
Allowlist the component/overlay switches, glyph weights/nominal interval,
screen-pixel sizes, detail threshold/font/gap options and role RGBA colors. Derive
both arithmetic and eligible weighted midpoints on restore; do not store derived
midpoints, normalized violin geometry, projected coordinates, hidden state,
runtime hooks or IDs of private provider records. For analytics, the supplied
render scalar and uncertainty columns are inputs to
DearCyFi: record whether it is a reported observation, calculated artifact, or
difference, with its units and public descriptors, not a computed model result
owned by the chart. The snapshot is independently drawable and cannot replace a
research artifact or demonstrate its lineage. DearCyFi-owned indicators continue
to persist definitions and recompute.

Validate kinds, fields, lengths, reserved IDs and cross-references before
publishing. Preserve old-reader explicit rejection of unknown kinds and current
visible-on-reopen behavior. A real-time-only chart must reject a collapsed
document before replacement. The demo uses `on_chart_restored` to rebuild
row maps only when the expected fixture/artifact identity and canonical series
contents/order match. Until bound, it permits local drawing and raw inspection
but not a provenance pin through stale maps; an unavailable or changed artifact
gets an explicit unresolved state. Pause or invalidate an old producer before it
can mutate restored series. Restore of one chart is not workspace restore.
If a host offers bookmark export later, require dataset/config fingerprints and
stable IDs; do not introduce a workspace-file format here.

## Risks and validation

- Dense samples can overload per-record hit items. Bound UI work to the selected
  contract and render range, cache geometry, and keep full-resolution immutable
  records. If coarser geometry is needed, document retained extrema, quality
  states, and counts; never feed it back to matching or the inspector.
- Profile the dense fixture with at least 10,000 quote observations per price
  pane, two price panes, and IV and delta visible. Record hardware, custom
  DearCyGui build, input and rendered counts, initial publication time, and
  p50/p95 pan/zoom frame time for full range and a 200-observation viewport.
  Use a provisional review target of p95 at or below 50 ms for the narrow view
  on the documented reference workstation; report misses rather than claiming a
  universal FPS guarantee. Verify no per-frame full-store copy/load/valuation
  and exact-ID inspection at full resolution regardless of measured frame time.
- Tests must include rendered custom DearCyGui interactions. Pure fixture/model
  tests cannot prove legend hiding, hit ownership, or coordinate linking.
- New kinds can fail on older readers; that failure is explicit. No document
  migration is needed unless the existing schema's required fields or meaning
  must change. Roll back the demo and library together if the new tab cannot
  launch against the published library.

## Delivery

Land series and the synthetic tab scaffold first, then the linked panes, click
resolution, and playback, followed by persistence and final validation. Release
the parent change with the tested demo submodule revision. Real provider adapters
and empirical approval are follow-up work: verify actual schema capabilities,
coverage, conventions, numeric windows, and IV/Greek tolerances in the consumer,
not in the rendering package.
