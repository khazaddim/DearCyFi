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
- Keep native time, comparison valuation, and exact-record provenance distinct.
- Do not add provider/lake/credential dependencies, calculate a financial model,
  infer latency, normalize corporate actions, rebuild the data lake, or certify
  market-data quality or model accuracy.

## Decisions

### Series and chart API

The proposed public API is keyword-oriented and follows the current renderer
conventions. Keep styles explicit; sizes below are positive screen pixels.
Input columns are one-dimensional and copied before publication; missing numeric
values use `None` at the payload/JSON boundary and NaN in render arrays.

| Surface | Proposed shape |
| --- | --- |
| `PlotQuoteSeries(context, *, dates, bids, asks, ...)` | Optional `source_dates`, `midpoint_eligible`, `break_before`; `mode="observations"` or `"step"` with a finite positive `max_hold_seconds`; `show_bid`, `show_ask`, `show_midpoint`, `show_band`, `markers`, `tooltip`; explicit `bid_color`, `ask_color`, `midpoint_color`, `band_color`, `line_thickness`, `marker_radius`. |
| `PlotAnalyticsSeries(context, *, dates, values, convention, trace, ...)` | Optional `source_dates`, `break_before`, `max_visual_gap_seconds`, aligned `statuses`; existing scalar line/marker controls and `connect` (default off); one immutable `AnalyticsConvention` and one immutable `AnalyticsTrace` descriptor. |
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
resolvable visible inputs; report any hidden, out-of-time-basis, or unavailable
inputs rather than substituting. A source observation click pins just that source
record.

### Time, matching, and provenance boundary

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
descriptors, gap policy, and allowlisted display options. Do not store derived
midpoint, projected coordinates, hidden state, runtime hooks or IDs of private
provider records. For analytics, the supplied render scalar is an input to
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
