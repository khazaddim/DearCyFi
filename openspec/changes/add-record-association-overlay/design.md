## Context

DearCyFi registers time series by stable string IDs. The primary `candles`
registration wraps `PlotCandleStick`; supplemental layers use the same adapter
with independent IDs. Quotes and analytics are `CompositeSeries` instances;
scalar econometric series also expose source and plotted dates. The chart
projects all registered series through its single collapse map.

`DatumClickEvent` contains `series_id`, `index`, `source_timestamp`, `plot_x` and
raw datum values, not record identity. Demo-owned maps currently resolve clicks
and draw exact-record rings. They do not provide a reusable association overlay.
The quote demo's former Native/Matched selector remapped quotes/estimates onto an
artificial 12-second grid; that behavior has been removed and is not used here.

The inspected upstream demo uses `DrawPlotLink(p1=..., p2=...,
p2_axes=(X1, Y2), thickness_px=...)` inside a non-fitting `DrawInPlot`. The
primitive supports separate endpoint axis pairs; unlike a Python screen-space
line it follows independent axis transforms in the native draw pass. The demo
also exposes arrows and missing-endpoint warnings; these are not first-demo
features. Runtime availability, independent-axis projection and explicit
visibility/fit gating were verified in `.venv-dcg`; see the prerequisite notes
below. Production integration and rendered acceptance remain pending.

## Goals and Non-Goals

- Expose exact host-selected associations across different sampling and Y scales
  while preserving every member's actual rendered coordinate and record ID.
- Register data-bearing meta-series as chart-owned, independently toggleable
  logical series. Each holds many associations; visibility applies to the whole
  meta-series, not individual members, edges or groups. Active inspection is
  transient and does not gate visibility.
- Use native endpoint projection for transforms; update only on discrete changes
  in data, projection, axis assignment, visibility or glyph configuration.
- Keep host record stores, matching, valuation and calculation lineage outside
  renderers. Host-supplied valuation markers/numbers are data, not calculated
  results; an edge asserts association, not a calculation dependency.
- No common timestamp, nearest-record lookup, automatic graph edges, cross-plot
  projection, graph layout, provider loading or financial solver.

## Decisions

### 1. Small keyword-oriented chart API

Proposed operations on `DearCyFi` (new API names, not aliases for existing APIs):

| Operation | Contract |
| --- | --- |
| `register_association_meta_series(series_id, *, label, visible=True, ...)` | Register a logical meta-series with stable chart identity, native legend entry and explicit styling/marker options. Ordinary source registrations remain separate. |
| `bind_record_ids(series_id, record_ids, *, dataset_id, generation, resolver=None, persist=False)` | Bind immutable ordered public IDs to current source rows and revision. `persist=True` explicitly permits saving this binding in referencing meta-series; without it, restored definitions remain but require rebind. |
| `set_record_associations(meta_series_id, groups, *, dataset_id, generation)` | Atomically publish a list of dictionaries or equivalent descriptors as rows of that meta-series. Group/member IDs and declared edges are checked before replacement. |
| `activate_record_association(meta_series_id, group_id)` | Optionally emphasize one supplied group for inspection; it does not control which groups are visible. Unknown IDs fail clearly. |
| `clear_record_association(meta_series_id)` | Clear inspection emphasis only; definitions, source bindings, visibility and data are unchanged. |
| `record_associations_for(series_id, record_id)` | Return `(meta_series_id, group_id)` candidates for an exact record in the current dataset. |
| `record_association_status(meta_series_id)` | Read-only diagnostics for group/member resolution and optional inspection, including dataset/generation and reasons. |

Use small immutable group/member/edge descriptors. A group contains `id`,
`members` and optional `edges`; each member has a group-local `id`, `series_id`,
`record_id` and `anchor_role`. Edges name two existing members. Missing or empty
edges draw highlights only; members may occur in multiple groups and a group may
name multiple roles for the same record. Group IDs are unique in a definition
set, and member IDs are unique in a group. Reject malformed IDs, duplicate
record IDs in a row binding, binding-length mismatch, dangling member names in
edges and mismatched dataset/generation before publication. A group may retain
an unresolved record or currently unbound series, which is diagnosed rather
than rejected as a malformed definition. Do not silently drop those members.

Association rows can also carry optional `valuation_time` (finite source-time
coordinate), `marker_axis` (`Y1`/`Y2`/`Y3`), `marker_value` (finite Y value or
absent for a time-only marker), `numeric_values` (named finite values or null)
and `numeric_units` (named strings for supplied values). Reject non-finite
numeric inputs, malformed mappings/unit labels and unsupported axes; missing optional
values are distinct from zero. Unit labels are optional non-empty host-supplied
strings, not an allowlist; unit-map keys must name supplied numeric fields.
Missing units remain unspecified. The overlay uses numerical coordinates and
assigned axes without interpreting labels, converting units, normalizing values
or checking dimensional consistency. The host supplies all meanings; a valuation
marker is not proof of broker valuation or simultaneity. Multiple meta-series
may be registered; each has one native legend entry that hides/shows all of
its groups, edges, highlights and own markers together. No per-group visibility
controls are needed. Displayed meta-series rows default to visible; individual
selection is an inspection emphasis, not a visibility gate.

No automatic inspection activation on datum clicks in the core. The host resolves the
positional click immediately through a current binding, asks for candidate group
IDs, and chooses or presents a choice. Direct group-ID selection resolves
coincident records without needing each to have a distinct mouse hit.

### Overlap-aware source tooltip and datum inspection

The association view's host must make same-interval revisions and coincident
records discoverable, not rely on the frontmost native hit target. A candle
body/wick tooltip identifies the directly hit record and lists same-source
interval candidates with exact IDs, source bounds, receipt/revision metadata and
raw values. Distinct early/late records and identical-payload repeats remain
separate. Geometric overlap is reported separately from interval membership;
neither establishes identity or association membership.

A click resolves the existing positional `DatumClickEvent` through the current
binding, then presents exact record candidates in the inspector. Do not silently
choose latest/first/nearest. The host may retrieve group candidates for a chosen
record and present a separate group choice. Candidate discovery is host/source
inspection work, not a new hit target on passive relationship edges or a change
to the core datum-click payload. Hiding a source closes its tooltip; disabled
axes and invalidated bindings prevent stale candidate selection. Preserve
normal drawing-tool gesture arbitration and all original coordinates. The owner
expanded the mockup review to functional hover: V4 demonstrates native passive
hit bounds, overlap/interval candidate presentation and hidden/stale cleanup.
Production datum-click integration, exact chart binding/resolution and persistence
remain implementation work. Mockup hover does not certify those contracts.
Notebook integration remains deferred independently.

### Host preparation and deferred notebook adoption

Record bindings extend the existing chart registration layer; they are not a
second source registration system. The host supplies stable series IDs and one
unique record ID per row of each participating source publication. Reuse a
suitable provider ID or assign an ID once during ingestion; UUIDs are an option,
not a mandatory format. Timestamp/value hashes identify content, not distinct
receipts or identical-payload repeats, and must not substitute for record identity.
IDs live in chart bindings, separate from renderer numerical arrays. Participating
renderers/adapters still need exact-anchor and source-mutation hooks.

Recommended host-generated identity convention: assign one UUID to an immutable
source dataset publication and one UUID to each participating source series.
Assign simple sequential row IDs once within each series; exact record identity
is scoped by `(dataset_id, series_id, record_id)`. This does not require a UUID
per row or automatic UUID assignment inside DearCyFi. A trusted provider key
may be reused instead. A collection run alone does not distinguish its records;
a system load timestamp is descriptive metadata, not a uniqueness guarantee.
Carry original row IDs through filtering and reordering, but explicitly rebind
after supported source mutations; do not regenerate IDs from current positions.
A replacement publication gets new identity unless the host establishes continuity.

Content fingerprints are optional integrity checks, not mandatory binding fields.
If used, hash a canonical encoding of preserved source times and data fields;
do not multiply field values. Identical-payload repeats may share a fingerprint
but must retain distinct row identities. No hash establishes lost observation
identity or permits automatic rebinding of an independently reloaded dataset.

A future notebook interface can prepare source arrays, their series IDs and
ordered record IDs, meta-series IDs and association dictionaries together before
launching the viewer. The viewer performs `register sources -> bind record IDs ->
publish associations` internally. The notebook need not first load sources,
retrieve opaque registrations from DearCyFi, then send associations back: all
references are host-known IDs. The same flow applies to an in-process host.

The following future notebook example is preparation pseudocode, not a supported
notebook API or a new transport schema. Create and retain these IDs with the
prepared data, rather than generating them again on every viewer launch:

```python
from uuid import uuid4

dataset_id = str(uuid4())                 # one immutable source publication
candle_series_id = str(uuid4())           # one participating series
quote_series_id = str(uuid4())
candle_ids = list(range(len(candles)))    # assigned once; preserved with rows
quote_ids = list(range(len(quotes)))

# Host-known references can be assembled before any chart exists.
groups = [{
    "group_id": "example-0",
    "members": [
        {"member_id": "c", "series_id": candle_series_id,
         "record_id": candle_ids[0], "anchor_role": "close"},
        {"member_id": "q", "series_id": quote_series_id,
         "record_id": quote_ids[0], "anchor_role": "midpoint"},
    ],
    "edges": [("c", "q")],
}]
# Both sample sources are nonempty. Pass data, IDs, generation and groups
# together through a future notebook integration. In the viewer:
# register sources -> bind_record_ids -> set_record_associations.
# No initial launch to retrieve opaque registrations is needed.
```

A self-contained chart snapshot with opted-in bindings restores saved publication,
series and row IDs together with their original ordered source data after atomic
validation. Independently loading data again is a new publication unless stable
source identities establish continuity; never attach saved row IDs solely because
lengths, timestamps or payload hashes match. A UUID label on replacement arrays
is not proof that the arrays belong to the saved publication.

This is an architectural note for later notebook adoption, not a notebook request
schema or transport implementation. Do not modify the notebook launcher, child
protocol or application format in this change. Interactive updates after launch
may be designed separately; they are not required for initial association loading.
When using chart JSON, preserve opted-in IDs with their source snapshots rather
than regenerating IDs on reopen; the snapshot binding validation contract still
applies.

### 2. Identity and generation are separate from projection

A binding stores the registered object identity, dataset/generation, immutable
ordered record IDs, an ID-to-row map and a data-revision token. Do not copy all
source/value arrays to prove identity. Build the ID lookup once at bind time;
resolve members of visible published groups thereafter, not only the optionally
inspected group. A matching generation integer from a
different dataset is not the same publication.

All supported public data mutations must make an old binding unusable before
it can be used for a new row. Cover chart replacement/streaming paths and direct
`update_all`, partial updates and public data-property setters on participating
built-ins, not just `register_time_series(replace=True)`. Invalidate before a
mutator can change row meaning; validation-only failure can retain the prior
binding when the prior data is demonstrably untouched. A partially applied
failed update must never leave old IDs pointing at changed data. Do not redesign
unrelated mutator behavior in this change. Host-controlled in-place mutation of
borrowed raw arrays without a supported publication operation is not an identity
publication contract.

Successful data replacement or reorder requires explicit binding publication,
even if length, times and values are unchanged. Supplementary layer removal,
registration replacement, chart snapshot restore and chart disposal invalidate
applicable bindings/drawings. When only one registration changes, unrelated
members and edges remain resolvable. An explicit same-ID rebind can restore them;
the overlay never guesses continuity. Keep the active inspection ID inspectable with
stale-member diagnostics until cleared or replaced by the host.

Projection-only `set_plot_dates`, collapse and real-time restore must refresh
anchors without invalidating record identity. Distinguish those internal
projection operations from source-data publication in candle adapters, where
both currently use public update machinery. Batch multi-series projection
notifications until the existing chart transaction settles, then refresh once.
On rollback read the final renderer state, not prepared/intermediate dates.
A snapshot data restore is replacement, not a projection-only restore. The
meta-series can be rebound atomically when the snapshot includes explicitly
persisted public source bindings and the restored source order/identity matches.
Without those bindings, preserve its data/visibility and diagnose unresolved
references until the host explicitly rebinds; never infer continuity.

Other registered types opt in through a small resolver that supplies row count,
data-revision identity, change notification and exact anchor resolution. If its
publication lifecycle cannot be observed, do not promise safe long-lived bindings
or silently cache anchors. No polling or hashing full series arrays per frame.

### Prerequisite verification (2026-12-31)

Task 1.2 was verified in this checkout's `.venv-dcg`: Windows x64, CPython
3.14, `dearcygui 0.1.8+multicontroller.2` (the matching `cp314` wheel).
`dcg.DrawPlotLink` is importable. A headless native framebuffer probe verified
explicit `p1_axes`/`p2_axes`, independent Y2 and Y3 pixel movement with Y1
unchanged, stable data endpoints, and fit exclusion for a non-fitting
`DrawInPlot` owner with extreme link endpoints. Native source `show` and
`enabled` both suppressed its drawn hit-region handler; a plot mouse-click
handler reading `source.legend_state.hovered` toggled `enabled` as in
`CompositeSeries`. The probe explicitly gated the separate link's `show` on
source `show`/`enabled` and axis `enabled`: a standalone native `DrawPlotLink`
does not infer source visibility itself. No upstream blocker was found for
these checks; `DrawInPlot` legend gating is explicit rather than automatic.
The separate `.venv` still has Python 3.11 / `0.1.7` for older-runtime work.

Task 1.3 mutation map (paths relative to `src/dearcyfi/`):

| Path | Data publication / invalidation boundary | Projection-only boundary |
| --- | --- | --- |
| `core.py`: `register_time_series`, `unregister_time_series`, `set_data`, `set_candle_layer`, `remove_candle_layer` | Registration replacement/removal invalidates that registration; primary `set_data` and supplemental `set_candle_layer` replace rows even at equal length/times. An existing supplemental layer calls `candle.update_all` **before** re-registering; future invalidation must precede that call. | `register_time_series(replace=True)` restores collapse before replacement; restoration itself is not a source publication. |
| `core.py`: `append_sample`, `update_last_sample`, `append_candle`, `update_last_candle`, `_publish_stream_mutation` | Mutation adapters publish prepared rows transactionally; latest updates change values, append changes row count. The core currently gives primary candles an explicit adapter and infers one for scalar econometric series, not `CompositeSeries`. Supplemental layers currently have no streaming adapter supplied by `set_candle_layer`; their replacement API is supported, not implicit streaming. | A selected collapse-source gap append can project follower dates; follower `set_plot_dates`/`set_plot_dates_incremental` and rollback must not invalidate unaffected source identities. |
| `DCG_Candle_Utils.py`: `PlotCandleStick.update_all`, `update`, `dates`, `source_dates`, `opens/highs/lows/closes/volumes`, `time_counts` setters | `update_all` defaults source dates to dates; `update` and public setters can mutate then fail validation, so invalidation cannot assume atomic rollback. In-place mutation of borrowed arrays is outside the publication contract. | The chart candle adapter calls `update(dates=..., refresh_formatter=False, refresh_volume_weight=False)` for `set_plot_dates`/incremental projection; `restore_source_dates` calls the same path. Direct `dates` changes alone are plotted coordinates; source replacement must be observed separately. |
| `quote_series.py`, `analytics_series.py`: `update_all`; `econometric_series.py`: `update_all` | Bulk replacement validates first, then applies data and renders; a later render failure can still leave changed data. Analytics also replaces its inline reference/profile/quantile/Greek data here; `set_reference_source` is visibility wiring, not a source publication. Public arrays are copies. | `set_plot_dates`/`restore_source_dates` change projected coordinates only; composite `set_time_projection` and `_reproject_after_update` preserve source identity. |
| `core.py`: `_collapse_registered_series`, `restore_time_chart`; `_chart_state.py`: `_prepare`, `_publish`, `restore_validated_chart` | Snapshot restore replaces managed objects/registrations and invalidates datum targets. Future meta-series cleanup must be included in managed ownership. Failed publication can roll back, but failed mutation followed by partial state changes must not leave stale IDs usable. | Collapse/real-time restore and snapshot **staging** project dates without a source publication; snapshot **publication** replaces rows and must revalidate opted-in bindings. |

The native and mutation prerequisite checks ran 109 focused regressions plus
29 scalar/axis checks and the rendered probe. The broader run found an unrelated date-context label
expectation: `test_collapsed_axis_labels_keep_follower_dates_without_exterior_markers[True]`
expects `--01-01` while the current pure-Python ISO formatter emits `01-01`.
It was reproduced independently; it is not changed in this prerequisite work.

### 3. Render-aware anchor contract

Built-in renderers or their registration adapters expose a focused resolver;
never inspect drawing-child positions from the demo or duplicate renderer
geometry formulas in the overlay. Resolve one `(row, anchor_role)` to its
current coordinate/axis pair, highlight geometry and renderability reason.
Coordinate values remain in data space; actual screen projection belongs to
DearCyGui. The overlay does not convert between Y units.

| Series / role | Anchor and highlight |
| --- | --- |
| Quote `bid`, `ask` | Exact current plotted X and requested raw side, gated by the component's rendering/availability; ring the anchor. |
| Quote `midpoint` | Exact eligible arithmetic midpoint and plotted X; never synthesize a midpoint for missing/crossed/ineligible sides. |
| Primary or supplemental candle `close` | Current plotted X and close, plus the actual rendered body's bounds for an outline, including the renderer's doji geometry. |
| Analytics `estimate` | Current plotted X and supplied scalar estimate at its assigned axis; do not use a reference or a quantile median instead. |
| Analytics `actual` | Explicit host-declared actual scalar; the role must not be inferred from a legend label, timestamp or reference. It may be on a separately registered trace. |
| Analytics `reference` | Exact paired reference at its own plotted X and supplied Y; distinct from `actual` unless the host explicitly declares that meaning. |
| Analytics `quantile_q05`, `quantile_q25`, `quantile_q50`, `quantile_q75`, `quantile_q95` | Exact supplied quantile Y at the owning row's plotted X; Q50 is distinct from estimate and Greek midpoint. |
| Analytics `greek_candle_open`, `greek_candle_high`, `greek_candle_low`, `greek_candle_close` | Requested supplied Greek endpoint at the owning row's plotted X and assigned axis; roles remain literal, never sorted or substituted. |
| Analytics `greek_candle` | Outline the actual Greek candle glyph; the declared connector anchor is its supplied Greek close. Missing close leaves this outline role unrenderable; do not substitute another endpoint. |
| Analytics `greek_candle_midpoint` | Ring the separately supplied Greek-at-underlying-midpoint marker at the renderer's current plotted X. Missing midpoint and disabled Greek candle mode stay absent. |
| Opt-in other registered series | Resolver-declared exact role, current plotted X, assigned axes and renderability; a scalar econometric point is the first additional consumer. |

A renderer's current component mode determines availability; a finite but hidden
component is not revealed by an association. Account for `show`, native legend
hiding, enabled axes, missing/non-finite data and specific glyph toggles. A
component represented by a rendered line/anchor with markers off may still have
an exact anchor; do not fabricate a marker or a missing value to make it work.
Zero alpha does not change record identity or analytic eligibility.

The quote/analytics series' existing estimate/reference pair link remains an
optional same-metric presentation feature. Meta-series do not automatically
convert it to a cross-series edge, infer a comparison or prescribe which roles
the host should connect. The host may use just the anchors it needs and disable
the existing pair link independently. Exact endpoint availability is a separate
contract from the meaning or usefulness of any particular linkage.

The Greek candle close-anchor convention is explicit because "the candle" has
no unique scalar point. Endpoint roles remain literal even for put delta whose
Greek-at-underlying-high is lower than Greek-at-underlying-low; outlining the
actual renderer geometry must not reinterpret those values as quantiles.

### 4. Native meta-series ownership and refresh

Each meta-series owns its native legend entry and lazily created drawing layer.
Relationship edges/highlights default to non-fitting; own markers can explicitly
opt into fit on their declared axis. No implicit Y normalization is performed.
Axis-bound highlight containers use each member's resolved axes. Each active
edge has one `DrawPlotLink` with explicit `p1_axes` and `p2_axes`, plain color
and `thickness_px`; arrows and `warn_on_missing_endpoint` are off. No invisible
buttons or mouse handlers belong to relationship edges. Own markers may have
separate opt-in hit/tooltip targets; normal datum and drawing-tool ownership
must not be intercepted. Meta-series are registered as logical series, not
drawing-history entries.

Ordinary pan/zoom/resize and independent Y-axis gestures alter transforms, not
stored endpoints. They must not call Python to reposition or rebuild links,
compute pixels or copy record stores. Native clipping keeps drawings inside the
plot. Preserve offscreen data-space endpoints for normal clipping; an offscreen
member is not a missing record and must not trigger a nearest-visible substitute.
Axis assignment changes and final plotted-anchor changes are discrete updates,
so refresh endpoint axis pairs/coordinates then. Own valuation markers project
through the chart's existing collapse map (never a second collapse); if a
marker time equals a member's source time, it projects to that same plotted X.
Fit results with and without association edges must be identical; opt-in own
markers may explicitly contribute to fit when visible.

When a member becomes hidden, stale, missing, mode-disabled or axis-disabled,
suppress its highlight and all incident edges, leaving independent edges intact.
Provide a per-member reason to the host. Native legend hiding must not leak
skipped-series highlights. Integrate source visibility at the draw/lifecycle
boundary, not through an assumption that a later Python click callback proves
what was drawn. During approved implementation verify the native visibility
mechanism against the actual build before claiming this acceptance; if an
upstream limitation prevents it, expose the limitation for an explicit proposal
amendment rather than adding per-frame connector-reposition callbacks or showing
hidden data. Capability discovery is not permission to narrow hidden-source
behavior silently.

### 5. Optional runtime capability and snapshot kind

Do not reference `dcg.DrawPlotLink` at import/class-definition time or require it
for ordinary chart construction. Check for the native type only on opt-in
activation. If absent, raise/report a clear capability error, retain ordinary
chart behavior and expose the demo view as unavailable with an explanation.
Do not substitute a same-axis `DrawLine` or a callback-based screen-space link.
An ordinary chart without meta-series remains usable; an older reader rejects
the explicit `record-association-meta-series` snapshot kind rather than opening
a partial chart. The existing envelope can carry this kind without changing its
format version for an additive kind.

Capture canonical meta-series ID/label, rows, own source times/numeric values/
units, styles, explicit visibility and permitted public bindings. Save no
projected coordinates, GUI IDs, active inspection, callbacks, private host
records or calculated values. The stored visibility is an explicit data setting
for this new kind, not serialization of ordinary native `show`/`enabled` state.
Restore native ordinary series shown/enabled as today; restore meta-series
visibility as supplied and synchronize its legend so all its decorations follow.
Validate field shapes, ID uniqueness, row/member/edge references, source binding
lengths/order and numeric/axis values atomically. Missing or unpersisted source
bindings are diagnosed rather than guessed. Validate source binding identity
before allowing stale IDs to resolve to restored rows.

The handoff's initial wheel is Windows x64 / CPython 3.11,
`dearcygui-0.1.8+multicontroller.2-cp311-cp311-win_amd64.whl`, in
`C:\Chris\DCG 1,8 Mulitcontroller Wheels Backup\12-29-2026\`.
Check interpreter ABI and runtime `DrawPlotLink` presence during implementation,
then use the supported environment for visual acceptance. A bundled stub alone
is not runtime proof; proposal authoring does not install this wheel.

### Visual mockup before renderer implementation

Explore a vertical tick for each group as part of the association's visual design,
including a supplied valuation time without a Y value. Use an elongated vertical
segment spanning a range of Y values rather than a single-value mark. Provide an
interactive tick-length control in the mockup to try short and long extents.
Settle placement, axis ownership, default extent and styling during review; its extent
is visual decoration, not a numerical interval. Do not imply a measured Y
value where none was supplied. Do not anchor ticks to the plot bottom: this
proposal does not introduce pan/zoom repositioning callbacks or a new DearCyGui
capability to maintain that attachment. The group-tick design must preserve
native transform-only navigation without Python connector work.

Create a standalone DearCyGui mockup, proposed as `record_association_mockup.py`,
using synthetic data and no production series or provider dependencies. Follow
the runnable visual-prototype workflow of `quote_analytics_mockup_v2.py` and
the sibling Howell review-app mockups; do not import either project.

Review overview and close-up states for several simultaneous groups, a
whole-meta-series legend toggle, exact-ID emphasis, quote/candle/analytics
anchors, own valuation markers, and missing/hidden/stale sources. Explore link
style, highlight/outline distinction, marker/label legibility and independent
Y axes; include a real-gap fixture for native projection. Keep source
coordinates unchanged and avoid implying that an association is simultaneity
or broker valuation evidence. Document the command and reviewed visual choices
before wiring the production renderer; compare the rendered demo to the mockup.

### First-pass standalone mockup

`record_association_mockup.py` uses only DearCyGui and synthetic records; no
production renderer, provider or notebook changes. Run from the checkout:

```powershell
.\.venv-dcg\Scripts\python.exe record_association_mockup.py
.\.venv-dcg\Scripts\python.exe record_association_mockup.py --smoke --screenshot record-association-first-pass.png
.\.venv-dcg\Scripts\python.exe record_association_mockup.py --smoke --close-up --screenshot record-association-close-up.png
```

First-pass styling uses plain group-colored cross-axis links, hollow member rings,
candle-body outlines and elongated valuation segments centered at a decorative
Y1 coordinate. Tick length is adjustable in Y1 data units; it is not bottom-bound
or a numerical interval. All groups display; exact group selection only emphasizes
one. Controls expose missing/stale/hidden members, Greek midpoint availability,
whole-meta-series visibility, ID labels and a removable 120-second real gap.
Native legend visibility is explicitly gated for separate axis-bound highlight
layers; the frame handler changes visibility only, not connector coordinates.
This prototype does not establish production binding/persistence acceptance.
The owner accepted the final V4 visual baseline; task 1.4 is complete.
The chart now has a **Controls and information** button opening a separate native
viewport, as in the desktop quote demo. All controls and record diagnostics live
there; closing/hiding it preserves settings for reopening. The chart fills the
remaining main-window space. Use `--controls-screenshot <path.png>` with `--smoke`
to capture the secondary window alongside `--screenshot` for the chart.

### V2 timing-region experiment

`record_association_mockup_v2.py` preserves V1 and reuses its synthetic records,
delta candle and separate controls window. It replaces finite ticks with
translucent full-height timing windows behind the sources and dotted center
lines. Width (source seconds), opacity, band visibility and guide visibility are
interactive. Windows are explicit symmetric fixture inputs around group times,
not inferred uncertainty or measured broker valuation. Both endpoints follow
the same mockup gap projection as the center; source records do not move.

```powershell
.\.venv-dcg\Scripts\python.exe record_association_mockup_v2.py --close-up
.\.venv-dcg\Scripts\python.exe record_association_mockup_v2.py --smoke --close-up --screenshot record-association-v2.png --controls-screenshot record-association-v2-controls.png
```

Unlike the earlier digital-trace experiment, this uses `DrawRect`/`DrawLine`
inside a non-fitting, non-legend background `DrawInPlot`, with a native dotted
pattern in screen space. Whole-meta-series hiding gates bands and guides.
No native full-height rectangle mode exists in the inspected drawing API: this
prototype uses a synchronous plot handler to refresh only band/guide Y extents
when Y1 limits change. They can lag a Y gesture by one frame. Association
connectors retain native projection and unchanged item identities. No infinities,
huge-coordinate approximations or DearCyGui modifications are used. Callback-free,
first-frame full-height shading would need a separate native capability decision;
this was an earlier experiment. The owner subsequently accepted expansion-only
buffered decoration as the production baseline, including its finite-range limit.

### V3 clustered receipt-coordinate experiment

`record_association_mockup_v3.py` uses minute-aligned host valuation centers at
60, 120 and 300 synthetic seconds, default outer bands of +/-5 seconds and
lighter dotted boundaries at +/-2 seconds. Synthetic quote receipts, candle
revision receipts and analytics receipts/calculation times cluster around each
center without being shifted to it. The delta example is retained near minute
120. Some selected records intentionally lie outside +/-2 but inside +/-5;
references visualize policy, not automatic eligibility or matching.

This is explicitly a receipt-coordinate inspection view. The collector retains
candle source interval timestamps and, when present, quote bid/ask source times;
it is not correct to say all tastytrade records lack timestamps. Unknown broker
valuation time is separate. V3 keeps candle interval bounds in inspection metadata
while plotting received revisions at their receipt coordinates, including a
changed revision and identical-payload repeat received at different times.
These synthetic receipt offsets are illustrative, not measured capture latency.
The V3 projected delta candle and supplied midpoint now share the source option
candle's plotted X (120.8s) and the candle's interval `[60, 120)`. Their later
synthetic calculation time (122.4s) remains inspection metadata. The independently
received broker analytics point stays at 121.2s. This host-declared derived-candle
coordinate choice is not automatic time remapping by the association overlay.
V2/V3 buffer timing decoration vertically by eight visible Y1 spans on each
side, expanding only when the view loses a one-span safety margin. Expansion
unions the required range with the accumulated bounds: never shrink or recenter
on zoom-in, and retain those bounds through decoration rebuilds. Center lines
and V3 policy-reference lines share the same buffer. The background retains
`ignore_fit=True`. Returning to previously covered ranges avoids geometry
updates; sufficiently large jumps beyond the buffer can still expose an edge
for one frame or shift dotted-pattern phase when an endpoint expands.
This is a finite-range mockup experiment, not native infinite-height acceptance.
V2/V3 timing lines now use screen-space short dashes (4-pixel dash, 6-pixel gap),
with 2-pixel strokes and 2.5-pixel emphasized centers, instead of fine dots.
This styling experiment targets readability and sampling artifacts; it does not
claim to eliminate native zoom shimmer. V1 retains its original finite ticks.
V3 candle bodies are now hollow by default, with a **Hollow candle bodies**
checkbox in the separate controls window for comparison with filled bodies.
Wicks, raw candle values, close anchors and group-colored association outlines
are unchanged; this is mockup styling, not a new ordinary-series API.
Standalone analytics points now use a 3-pixel radius inside a screen-space
`DrawingScale`, anchored at their data coordinates. V1/V2/V3 share this correction;
zoom no longer magnifies the filled point markers.
The existing interval-coordinate V1/V2 examples remain available for comparison.

```powershell
.\.venv-dcg\Scripts\python.exe record_association_mockup_v3.py
.\.venv-dcg\Scripts\python.exe record_association_mockup_v3.py --close-up
.\.venv-dcg\Scripts\python.exe record_association_mockup_v3.py --smoke --close-up --screenshot record-association-v3-close-up.png
```

V3 inherits V2's drawing bands, dotted patterns, separate controls and one-frame
Y-shading limitation. It uses instance/class-owned fixtures without mutating
V1/V2 module data. Its gap control remains a fixed mockup projection, not core
primary-series collapse. No production adapter or notebook integration is added.

### Accepted production visual baseline

On 2027-01-01 the owner accepted the mockup's visual representation, tooltips,
customizable timing decoration and curve controls. Tasks 1.4-1.6 are complete as
visual prerequisites only. The arbitrary Greek midpoint label is not a blocker.
The historical prototype notes below are not additional approval gates;
production implementation and acceptance checks remain pending.

Use the expansion-only buffered timing bands/guides in production, retaining
width/opacity/visibility customization and fit exclusion. The owner reports smooth
animation; this is not a guarantee for unbounded navigation. Extremely large
jumps may expose a finite decoration edge for one frame. Connectors retain native
first-frame projection and shaping without Python navigation callbacks.

Keep distance-adaptive bending and outward routing independently available,
including manual fixed signed bends, straight links and ratio/bias controls.
Neither automatic policy is a mandatory replacement for the other or for manual
styling; all four policy combinations remain supported.

Extend candle body styling across all candle-rendering DearCyFi series, not just
the association view. The current renderers are `PlotCandleStick` (filled bodies)
and `PlotAnalyticsSeries` Greek candle mode (hollow bodies). Each needs both modes,
with current defaults preserved for existing callers and a consistent host-facing
choice carried through creation, style updates, chart/demo factories and supported
snapshot kinds. The association view may default to hollow. Future candle
renderers inherit this requirement. Candle-derived scalar indicator series and
non-candle bars are not candle renderers. Fill-only changes preserve OHLC, source
times, directional outlines/wicks, fit, interactions and exact-record bindings;
do not manufacture a data revision for a presentation-only toggle.

### Native curved-link visual experiment (V4)

`record_association_mockup_v4.py` reuses V3's synthetic records, aligned option
and delta candles, hollow bodies, separate controls and buffered timing bands.
It uses the installed native `DrawPlotLink` API with signed `bend_px`,
`curve_bias` in `[0, 1]`, `bend_ratio` and atomic `curve_references=(points, axes)`;
no Python endpoint projection or straight-link fallback is introduced. Bend is
the maximum perpendicular displacement in screen pixels; bias shapes the curve
without moving record anchors and is not an exact apex position. Adaptive bend
and outward routing start enabled, with a 0.15 ratio, 60-pixel maximum bend and
symmetric bias 0.5. Separate checkboxes and a ratio slider allow comparison with
manual fixed bends. Flip bow is disabled while outward routing is active.

V4 starts on the aligned delta close-up. Shape controls update existing native
links without rebuilding source data. Other fixture controls retain the chosen
shape when links are rebuilt. Independent endpoint axes, exact member anchors,
visibility gating and non-fitting overlay ownership remain unchanged. V1-V3
remain available as straight-link comparisons. This is a standalone visual
experiment, not completion of production renderer or inspection tasks; adoption
of both independent curve policies in the production contract is now approved.

```powershell
.\.venv-dcg\Scripts\python.exe record_association_mockup_v4.py
.\.venv-dcg\Scripts\python.exe record_association_mockup_v4.py --overview
.\.venv-dcg\Scripts\python.exe record_association_mockup_v4.py --smoke --screenshot record-association-v4-curved.png
```

### Native distance-aware outward curves (V4)

The fixed 60-pixel V4 bend can make short links loop tightly. The owner selected
native DearCyGui shaping rather than Python-assisted curve updates. The
supporting build is now installed in `.venv-dcg`, and V4 uses its actual API:

- `bend_ratio: float | None = None`: optional finite nonnegative maximum bow as
  a fraction of the projected endpoint distance. `None` preserves fixed bend.
- `curve_references=(points, axes)`: atomically paired ordered data-space points
  representing eligible group-member anchors and explicit `(X, Y)` axis pairs.
  Empty sequences preserve manual bow direction. The host supplies exact
  membership, not GUI identity, timestamps or nearest-record discovery.

V4 refreshes references on fixture rebuilds, style changes and discrete source
visibility/legend changes. Transform-only navigation leaves those inputs and
link objects unchanged; native drawing handles disabled reference axes and the
current projected centroid. Owner visual acceptance is complete; production
renderer work remains separate from this standalone experiment.

Native drawing first projects each endpoint through its assigned axes. For
screen-space endpoint distance `d`, use maximum perpendicular displacement
`min(abs(bend_px), bend_ratio * d)` when a ratio is supplied; otherwise retain
`abs(bend_px)`. A zero ratio, zero bend or coincident projected endpoints gives
an unbowed link. V4 starts at `bend_ratio=0.15` with a 60-pixel cap:
short links become gentle rather than retaining a large fixed bow. This is a
maximum-displacement rule, not a circular-arc radius or exact-apex parameter.
The existing bias still shapes the curve without moving either record anchor.

Both automatic policies are independently optional. V4 provides
an **Adaptive bend** checkbox, initially on, which supplies the stored ratio
when enabled and `bend_ratio=None` when disabled. Disabling it restores fixed
bend magnitude while preserving the manual bend and bias slider values; turning
it back on reapplies the stored ratio. A separate **Bow away from group**
checkbox, initially on, supplies group reference anchors when enabled and empty
reference sequences when disabled. With outward routing off, the signed manual
bend and flip-bow control determine the side. With both policies off, behavior
is the original V4 manual fixed-bend/bias mode. Native API defaults keep both
policies off for existing callers. These are style-only transitions: never
move records, rebuild bindings, reset inspection or change source visibility.

For outward routing, project the supplied eligible reference points using their
own axes and calculate their screen-space centroid `C`; skip disabled axes and
non-finite source/projected points. Do not average raw premium, SPY and delta
values or normalize their units. Let `M` be the projected link midpoint and `N`
the directed chord's unit perpendicular. Choose the bow sign so
`dot(sign * N, M - C) >= 0`: the bow points away from the group's projected
center, not merely away from its valuation-time guide. For a zero dot product,
choose a rightward perpendicular when possible, otherwise upward, to make the
tie deterministic. With no eligible references, preserve the signed `bend_px`
direction. Outward routing overrides manual sign when references are available;
V4 disables flip-bow in outward mode and allows a separate manual comparison
mode.

The host supplies reference anchors from the same exact group membership and
refreshes them on discrete source/binding/mode/visibility changes. Native drawing
computes their projected centroid and curve shape in the current frame; no
Python pan/zoom/resize callback, endpoint pixel conversion or delayed shape update
is acceptable. Reuse the existing native clipping and adaptive tessellation;
arrowheads, if enabled, must use the effective curve's endpoint tangents. Neither
reference points nor the bowed path contribute to axis fitting or interaction.
Native iteration can accumulate the centroid without allocating a projected
point array each frame.

The V4 native smoke checks exercise short/long/coincident endpoints, both bow directions,
bias 0/0.5/1, zero-ratio and fixed-bend compatibility, opposite sides of a group,
center ties, missing/disabled references and independent Y-axis navigation, X
zoom/pan and resize. Exercise all four adaptive/outward toggle combinations,
re-enable each policy and verify retained manual bend/bias and fixed-bend
compatibility. Check first-frame attachment and shaping, no fitting or
hit-target changes, unchanged source coordinates/IDs and no Python connector
updates. The owner accepted this curve presentation and requested both independent
policies remain available in production.

### Functional overlap-aware hover review (V4)

The owner expanded the standalone review to functional record tooltips. V4 now
provides a **Record tooltips** checkbox and passive native hit regions for quote
strokes, scalar/midpoint dots, hollow or filled candle bodies and wicks. Hover
identifies exact synthetic record IDs, source series and Y axis, raw values/OHLC,
receipt or source-aligned/calculation coordinates, source intervals, revision
labels, group membership and declared neighboring records. Links remain passive;
hover their endpoint glyphs to identify the relationship.

One tooltip lists all geometrically overlapping records under the pointer and
separately labels other visible same-series/interval revisions. Identical-payload
repeats remain separate entries. Cross-axis overlap is not conflated with a
same-source interval, and no first/latest/nearest record is selected. Native
buttons use `no_input=True`, no activation buttons, no mouse capture and no fitting
children. A zero activation-button mask alone still takes native hover ownership;
`no_input=True` is required to leave chart panning available over the hit regions.
The coordinator follows the existing drawn-hover lifetime rule: aggregate only
this frame's drawn native hit bounds after the plot, rather than trusting the
single native hover winner or legend-hidden children's stale state. No endpoint
projection or connector updates are added to hover handling.

Tooltip ownership is outside the source drawing layers. Leaving a glyph,
disabling tooltips, hiding/disabling a source or its axis, stale bindings and
fixture rebuilds clear candidate state. Source inspection remains independent of
association meta-series visibility. The native smoke check includes hollow/filled
cross-axis overlap, wick-only revision hover, an explicit alternate input with
exactly coincident identical repeats, cleanup and collapse/mode rebuilds. It
captures `record-association-v4-overlap-tooltip.png` and
`record-association-v4-revision-tooltip.png` for presentation review.

This uses fixture-owned IDs and intervals only. Production datum-click handling,
chart record-ID binding/resolution and persisted identity remain implementation
work under sections 2-4; the mockup does not implement or certify those contracts.
Owner visual acceptance of the tooltip presentation is complete.

### 6. Portable desktop fixture, not a notebook or provider loader

The notebook-launched viewer is an intended later consumer of these chart-owned
APIs. Its integration is deferred, not excluded from the architecture. Keep the
association machinery independent of desktop fixture/UI state so that later
notebook adoption reuses it rather than creating a second implementation.

Add an opt-in **Record Associations (Synthetic)** desktop view reusing standard
DearCyFi series and the new chart API. Default that view to one plot with option
quotes/candles on Y1, SPY quotes/candles on Y2 and a selected IV or Greek on Y3.
Enable and label the independent axes with actual units; do not normalize the
values. Preserve ordinary desktop tabs, their layouts and the separate
notebook-launch application. Surrounding unrelated observations remain visible.

Expose the reviewed controls and information in a separate window opened by a
chart button, retaining settings/navigation on close/reopen. Include independent
adaptive/outward choices, bend/ratio/bias and straight comparison, timing
width/opacity/band/guide settings, and hollow/filled bodies. Use conventional
configurable green/up and red/down source candles, group colors only for
association styling, and small screen-space point markers. Hover inspection must
identify quote/scalar/midpoint glyphs as well as candle bodies/wicks, including
unassociated surrounding records, exact IDs, timing, groups and declared links.

The supplied delta candle scenario shares its option candle's plotted X and
source interval, with later calculation time kept as metadata. The underlying
candle and broker-reported scalar retain independently supplied coordinates.
This demonstrates host-supplied data, not a broker Greek-candle feed or a pricing
calculation in the renderer. Explicit association edges work with analytics
estimate/reference pair links disabled; no internal link is required.

The host fixture supplies exact record IDs and groups. Display all published
groups by default; show one optional active inspection group,
a direct group selector, Clear, existing datum-click selection and a candidate
choice when a record belongs to multiple groups. The inspector lists every
member ID, role, series, source/receipt time, interval/revision information,
status, own valuation marker/numerical data and host-declared input-versus-comparison
meaning. No edge itself proves
calculation lineage, simultaneity, broker valuation time or provider finality.

Use synthetic tastytrade-shaped data modeled on the handoff, not a copied private
database. Include quote/candle comparison, early/late revisions at the same
interval, a changed revision followed by an identical-payload repeat with a new
ID, a missing early revision, coincident records, nearby unused observations
and supplied Greek candle/midpoint members. Do not introduce X offsets to
separate revisions or infer payload change from new receipt/record identity.

For fixture explanations, keep the handoff study's selection policy separate
from the older quote demo's synthetic profile policy: latest option receipt in
`[t - 2s, t)`, then latest SPY receipt in
`[option_receipt - 2s, option_receipt]` in the same run; candles use the exact
preceding minute `[t - 60s, t)`. These are two different reference times, not
joint two-second windows ending at `t`. Early is latest received by the boundary
and may still be forming; the study-eligible retrospective revision is latest
captured with usable inputs and receipt at least 15 seconds after the boundary,
with no earlier-good fallback. A grace rule is not provider finality. The core
neither applies nor mandates these rules; groups arrive preselected.

Do not present the handoff's 1,312 paired-valid calculation windows as its 8,632
quote pairs, or unchanged close as unchanged payload. Local study/database
locators and statistics are source context, not runtime requirements or new
empirical claims. If optional research inspection is later requested, use the
capture read-only and resolve revisions from `candles`, not `latest_candles`.

Use a real-gap fixture on a separate collapse-enabled association chart to test
collapse/restore; do not relax the old workspace's elapsed-time-only policy.

## Migration and Proposal Coordination

Removal of Native/Matched functionality from the quote proposal is complete;
approval of this overlay proposal does not reopen that decision. Notebook
adoption remains a separate deferred step.

The concurrently amended `add-quote-analytics-series` proposal replaces its
Native/Matched view requirement with original timing preservation. Its completed
task deleted the selector, `_change_basis` and the 12-second
coordinate remapping, plus updating status/docs/assertions. This proposal does
not remove host-supplied matching profiles, valuation metadata or exact
estimate/reference pair links in `PlotAnalyticsSeries`.

The new association overlay adds cross-series group semantics; existing
same-metric pair links remain optional and independent, not prerequisites or
automatically generated meta-series edges. It neither adds research
IDs to canonical source series arrays nor stores private host records. The new
snapshot kind explicitly persists meta-series definitions, own data/visibility
and opted-in public bindings; it excludes active inspection and private drawings.
Successful chart restore revalidates or invalidates bindings before new rows can
be addressed; failed restore cannot make stale old IDs address replaced contents.

After approval, publish implementation in the library and demo repositories
with focused tests and a tested gitlink. No changes to the upstream demo or
vendored dependencies are implementation targets. Capability-gated overlay
rollback leaves ordinary charts usable.

## Risks and Verification

- Direct candle/scalar mutations and adapter projection share paths today;
  distinguish data revision from projection explicitly and exercise both. Never
  fix identity by timestamp equality or only detecting same-length replacement.
- Native link projection does not itself establish source legend visibility or
  exact rendered body bounds. Verify both native hiding and resolver geometry,
  including independent `show`/legend controls and partial Greek inputs.
- Keep preparation proportional to definitions/bindings at publication and to
  active members/edges at activation; no full-store copies or Python per-frame
  full-membership scans. Native projection of prepared curve references is allowed.
- Unit tests cover malformed definitions, duplicate row IDs, empty/highlight-only
  groups, ambiguous membership, exact roles, partial availability, stale/rebound
  generations and different datasets, public mutation paths, rollback,
  projection-only refresh, axis reassignment, removal, own data/marker projection
  and snapshot round trips for hidden/shown meta-series and public bindings.
- Native tests must exercise Y2 and Y3 independently, X pan/zoom, viewport resize,
  collapse/restore of a real gap and source times, visibility/mode/axis changes,
  fit and datum/drawing-tool gestures. Check attachment in the first frame with
  new axis transforms and zero overlay reposition/rebuild callback counts during
  transform-only navigation. Static child inspection is not visual proof.
- Run focused ordinary-chart/click checks against a runtime without the native
  type as well as explicit overlay activation failure. Instrumented capability
  absence can cover unit branches, but the older-runtime acceptance remains real.
- Strict OpenSpec validation checks proposal structure only. The installed native
  mockup runtime and owner visual review are verified separately; production
  integration, compatibility and rendered acceptance remain pending.
