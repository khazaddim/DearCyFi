## Context

DearCyFi registers time series by stable string IDs. The primary `candles`
registration wraps `PlotCandleStick`; supplemental layers use the same adapter
with independent IDs. Quotes and analytics are `CompositeSeries` instances;
scalar econometric series also expose source and plotted dates. The chart
projects all registered series through its single collapse map.

`DatumClickEvent` contains `series_id`, `index`, `source_timestamp`, `plot_x` and
raw datum values, not record identity. Demo-owned maps currently resolve clicks
and draw exact-record rings. They do not provide a reusable association overlay.
The existing quote demo's Native/Matched selector remaps quotes/estimates onto an
artificial 12-second grid and leaves reference coordinates unchanged. That
remapping is not used by this design.

The inspected upstream demo uses `DrawPlotLink(p1=..., p2=...,
p2_axes=(X1, Y2), thickness_px=...)` inside a non-fitting `DrawInPlot`. The
primitive supports separate endpoint axis pairs; unlike a Python screen-space
line it follows independent axis transforms in the native draw pass. The demo
also exposes arrows and missing-endpoint warnings; these are not first-demo
features. Availability and behavior in the DearCyFi runtime remain to be tested.

## Goals and Non-Goals

- Expose exact host-selected associations across different sampling and Y scales
  while preserving every member's actual rendered coordinate and record ID.
- Keep an active group transient, chart-owned, non-fitting, non-interactive and
  independent of data-series legends and the chart's drawing edit history.
- Use native endpoint projection for transforms; update only on discrete changes
  in data, projection, axis assignment, visibility or glyph configuration.
- Keep host record stores, matching, valuation and calculation lineage outside
  renderers. An edge by itself asserts association, not a calculation dependency.
- No common timestamp, nearest-record lookup, automatic graph edges, cross-plot
  projection, graph layout, provider loading, financial solver or snapshot kind.

## Decisions

### 1. Small keyword-oriented chart API

Proposed operations on `DearCyFi` (new API names, not aliases for existing APIs):

| Operation | Contract |
| --- | --- |
| `bind_record_ids(series_id, record_ids, *, dataset_id, generation, resolver=None)` | Bind an immutable ordered ID sequence to current rows of this chart's registration and current data revision. IDs are unique within the series/generation; equal timestamps and values remain legal. A resolver is optional for additional series types. |
| `set_record_associations(groups, *, dataset_id, generation)` | Validate and replace the chart's group definitions atomically for one published dataset. Group/member IDs and declared edges are checked before replacing a valid definition set. |
| `activate_record_association(group_id)` | Resolve and display one supplied group; unknown IDs fail clearly. Stale or unavailable members produce statuses and no fallback. |
| `clear_record_association()` | Clear active drawings/selection without changing definitions, bindings, data or navigation; idempotent. |
| `record_associations_for(series_id, record_id)` | Return all group IDs containing this exact record in the current dataset, for host click-choice UI. |
| `record_association_status` | Read-only active-group/member diagnostics, including dataset/generation and resolution reasons. |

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

No automatic activation on datum clicks in the core. The host resolves the
positional click immediately through a current binding, asks for candidate group
IDs, and chooses or presents a choice. Direct group-ID selection resolves
coincident records without needing each to have a distinct mouse hit.

### 2. Identity and generation are separate from projection

A binding stores the registered object identity, dataset/generation, immutable
ordered record IDs, an ID-to-row map and a data-revision token. Do not copy all
source/value arrays to prove identity. Build the ID lookup once at bind time;
resolve only active members thereafter. A matching generation integer from a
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
the overlay never guesses continuity. Keep the active group ID inspectable with
stale-member diagnostics until cleared or replaced by the host.

Projection-only `set_plot_dates`, collapse and real-time restore must refresh
anchors without invalidating record identity. Distinguish those internal
projection operations from source-data publication in candle adapters, where
both currently use public update machinery. Batch multi-series projection
notifications until the existing chart transaction settles, then refresh once.
On rollback read the final renderer state, not prepared/intermediate dates.
A snapshot data restore is replacement, not a projection-only restore.

Other registered types opt in through a small resolver that supplies row count,
data-revision identity, change notification and exact anchor resolution. If its
publication lifecycle cannot be observed, do not promise safe long-lived bindings
or silently cache anchors. No polling or hashing full series arrays per frame.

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
| Analytics `greek_candle` | Outline the actual Greek candle glyph; the declared connector anchor is its supplied Greek close. Missing close leaves the member unrenderable; do not substitute an endpoint. |
| Analytics `greek_candle_midpoint` | Ring the separately supplied Greek-at-underlying-midpoint marker at the renderer's current plotted X. Missing midpoint and disabled Greek candle mode stay absent. |
| Opt-in other registered series | Resolver-declared exact role, current plotted X, assigned axes and renderability; a scalar econometric point is the first additional consumer. |

A renderer's current component mode determines availability; a finite but hidden
component is not revealed by an association. Account for `show`, native legend
hiding, enabled axes, missing/non-finite data and specific glyph toggles. A
component represented by a rendered line/anchor with markers off may still have
an exact anchor; do not fabricate a marker or a missing value to make it work.
Zero alpha does not change record identity or analytic eligibility.

The Greek candle close-anchor convention is explicit because "the candle" has
no unique scalar point. Endpoint roles remain literal even for put delta whose
Greek-at-underlying-high is lower than Greek-at-underlying-low; outlining the
actual renderer geometry must not reinterpret those values as quantiles.

### 4. Native overlay ownership and refresh

Own a lazily created, non-legend, `ignore_fit=True` drawing layer on the chart.
Axis-bound highlight containers use each member's resolved axes. Each active
edge has one `DrawPlotLink` with explicit `p1_axes` and `p2_axes`, plain color
and `thickness_px`; arrows and `warn_on_missing_endpoint` are off. No invisible
buttons, mouse handlers, legend items, time-series registration or drawing
history entries belong to the overlay.

Ordinary pan/zoom/resize and independent Y-axis gestures alter transforms, not
stored endpoints. They must not call Python to reposition or rebuild links,
compute pixels or copy record stores. Native clipping keeps drawings inside the
plot. Preserve offscreen data-space endpoints for normal clipping; an offscreen
member is not a missing record and must not trigger a nearest-visible substitute.
Axis assignment changes and final plotted-anchor changes are discrete updates,
so refresh endpoint axis pairs/coordinates then. Fit results with and without
active groups must be identical.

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

### 5. Optional runtime capability

Do not reference `dcg.DrawPlotLink` at import/class-definition time or require it
for ordinary chart construction. Check for the native type only on opt-in
activation. If absent, raise/report a clear capability error, retain ordinary
chart behavior and expose the demo view as unavailable with an explanation.
Do not substitute a same-axis `DrawLine` or a callback-based screen-space link.

The handoff's initial wheel is Windows x64 / CPython 3.11,
`dearcygui-0.1.8+multicontroller.2-cp311-cp311-win_amd64.whl`, in
`C:\Chris\DCG 1,8 Mulitcontroller Wheels Backup\12-29-2026\`.
Check interpreter ABI and runtime `DrawPlotLink` presence during implementation,
then use the supported environment for visual acceptance. A bundled stub alone
is not runtime proof; proposal authoring does not install this wheel.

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

The host fixture supplies exact record IDs and groups. Show one active group,
a direct group selector, Clear, existing datum-click selection and a candidate
choice when a record belongs to multiple groups. The inspector lists every
member ID, role, series, source/receipt time, interval/revision information,
status and host-declared input-versus-comparison meaning. No edge itself proves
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

Removal of Native/Matched functionality from the quote proposal is decided.
Only its implementation remains pending; approval of this overlay proposal does
not reopen that decision. Notebook adoption remains a separate deferred step.

The concurrently amended `add-quote-analytics-series` proposal replaces its
Native/Matched view requirement with original timing preservation. Its pending
task owns deleting the existing selector, `_change_basis` and the 12-second
coordinate remapping, plus updating status/docs/assertions. This proposal does
not remove host-supplied matching profiles, valuation metadata or exact
estimate/reference pair links in `PlotAnalyticsSeries`.

The new association overlay adds cross-series group semantics; existing
same-metric pair links remain valid and independent. It neither adds research
IDs to canonical series arrays nor changes chart documents. Saving excludes
the transient group, definitions, bindings and private drawings. Successful
chart restore clears/invalidate associations before new rows can be addressed;
failed restore cannot make stale old IDs address partially replaced contents.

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
  active members/edges at activation; no full-store copies or per-frame scans.
- Unit tests cover malformed definitions, duplicate row IDs, empty/highlight-only
  groups, ambiguous membership, exact roles, partial availability, stale/rebound
  generations and different datasets, public mutation paths, rollback,
  projection-only refresh, axis reassignment, removal and snapshot exclusion.
- Native tests must exercise Y2 and Y3 independently, X pan/zoom, viewport resize,
  collapse/restore of a real gap and source times, visibility/mode/axis changes,
  fit and datum/drawing-tool gestures. Check attachment in the first frame with
  new axis transforms and zero overlay reposition/rebuild callback counts during
  transform-only navigation. Static child inspection is not visual proof.
- Run focused ordinary-chart/click checks against a runtime without the native
  type as well as explicit overlay activation failure. Instrumented capability
  absence can cover unit branches, but the older-runtime acceptance remains real.
- Strict OpenSpec validation checks proposal structure only. This authoring step
  does not claim runtime compatibility, installed wheel or completed acceptance.
