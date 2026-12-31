# Handoff: DearCyFi record association overlay

**Destination:** DearCyFi `DCG-Mod`. Suggested OpenSpec change ID:
`add-record-association-overlay`. This is a design handoff, not an approved
proposal or an implementation. It is separate from the notebook-launch demo.
The current OpenSpec proposal supersedes the original drawing-only/transient
scope below: associations are data-bearing meta-series with whole-series
visibility and snapshot persistence. The original exact-ID, timing and native
projection guidance remains relevant.

## Why

Show which asynchronous observations were selected together without forcing
them onto a common timestamp. A user should be able to highlight the exact
option quote, SPY quote, SPY one-minute candle revision, and optionally a
Greek-valued candle or its midpoint, in context with other observations. The
connections mean "selected together," not "simultaneous." The host can explain
which members were actual calculation inputs and which were comparisons.

The DearCyFi checkout has quote and analytics renderers, primary and
supplemental candle layers, and `on_datum_click`. Existing demo code handles
highlighting itself; there is no reusable association overlay. The existing
`add-notebook-chart-launch-demo` proposal explicitly deferred a generic overlay,
so keep this as a separate change.

## Proposed scope

Add an optional, **chart-owned data-bearing meta-series**. It accepts a list
of host-defined group dictionaries. Each group has an ID, named members that
reference `(series_id, record_id, anchor_role)`, and optional edges that name
those members. An absent edge list means highlight only, not connect every
member. Any supported registered series can participate, and one record can be
in several groups. Groups can carry their own host-supplied valuation-time
markers and named numeric data/units. A meta-series owns one legend entry that
hides/shows all its groups together, independently of sources. Example:

```yaml
groups:
  - id: window-1041
    members:
      - {id: option, series_id: option_quotes, record_id: oq-17, anchor: midpoint}
      - {id: spot, series_id: spy_quotes, record_id: sq-82, anchor: midpoint}
      - {id: bar, series_id: candles, record_id: spy-rev-4, anchor: close}
      - {id: delta, series_id: delta, record_id: d-19, anchor: greek_candle_midpoint}
    edges: [[option, bar], [spot, bar], [bar, delta]]
```

Display all published groups by default and optionally emphasize a single active
inspection group: ring its markers, outline its candle, and draw only each
group's declared edges. Let the host activate and clear inspection by ID. A click uses the existing
`on_datum_click` contract. If a record belongs to several groups, let the demo
offer a choice instead of guessing. The demo should also allow direct selection
by group ID for records that overlap on screen.

Default the demo to **one plot with three independent Y axes**: option premium
on Y1, SPY price on Y2, and one selected Greek or IV on Y3. Do not change the
default layout of all DearCyFi charts. No cross-plot lines, time alignment
modes, automatic matching, or graph layout is needed. Persist meta-series
data and whole-series visibility through an explicit snapshot kind; keep
active inspection transient and retain public bindings only when explicitly
permitted. Ordinary series keep their existing snapshot policy.

## Exact anchors and lifecycle

- Bind host record IDs to the corresponding series rows for a specific
  published dataset generation. Long-lived group membership uses IDs, not row
  indices, timestamps, or pixels. After a replacement or reorder, invalidate
  or explicitly rebind. Same-length data and equal timestamps do not establish
  identity. Check public series updates as well as chart-level replacement
  paths so an old binding cannot survive a direct data change.
- Get coordinates and axis assignments from what the series actually renders.
  Initial anchor roles: quote bid/ask/eligible midpoint; original and
  supplemental candle close, with a candle outline; analytics estimate,
  host-declared actual, reference, Q05/Q25/Q50/Q75/Q95, Greek candle
  open/high/low/close, glyph outline, and separately supplied Greek-at-midpoint
  marker. Do not infer that reference means actual or automatically link these
  roles; the host decides if and how to use them.
  A small opt-in anchor resolver can support other registered series without
  putting broker IDs into series data or teaching the overlay about providers.
- Use the current plotted X from the series after time collapse or restore.
  Do not collapse time again inside the overlay. Coincident plotted X values
  still represent distinct records. Refresh when the displayed anchor,
  visibility, glyph mode, or axis **assignment** changes. Never pick the
  nearest visible observation as a fallback.
- Suppress the highlight and incident edges of hidden, missing, or unrenderable
  members while leaving unrelated edges intact. Report their status to the
  host. Do not silently reveal hidden series or pan the chart.

## Native drawing

`dcg.DrawPlotLink` is now implemented in the custom DearCyGui
`0.1.8+multicontroller.2` build. Its endpoints have separate axis pairs and are
projected in the native render pass. Use one link per active edge and ordinary
axis-bound drawings for highlights. Relationship edges don't affect autofit or
hit-testing; own meta-series markers may explicitly opt into fit/inspection. Panning,
zooming, resizing, and independently dragging an axis change its **transform**;
they do not require a Python callback to reposition connectors. For the first
demo use plain, undirected lines without warning crosses. Gate the opt-in
overlay on the presence of `DrawPlotLink` and leave ordinary charts usable
on older builds.

The initial Windows x64/CPython 3.11 test wheel is
`dearcygui-0.1.8+multicontroller.2-cp311-cp311-win_amd64.whl` in
`C:\Chris\DCG 1,8 Mulitcontroller Wheels Backup\12-29-2026\`. Its bundled
stub declares `DrawPlotLink`; runtime verification in the DearCyFi test
environment is still needed. No install was performed for this handoff.

## Real tastytrade examples to guide the overlay

### What the study selected

The saved live-capture study had **21,941 option/run/minute windows**, of
which **8,632 had both selected quotes** and **1,312 passed both the
retrospective candle-close (`bar_close`) and quote-midpoint (`quote_mid`)
calculations**. The 1,312 are not the quote-pair count, and they are not all
changed revisions.

At boundary `t`, the study selects the latest option quote received in
`[t - 2s, t)`, then the latest SPY quote received in
`[option_receipt - 2s, option_receipt]`, in the same capture run. The two-second
rule is applied twice with **different reference times**. In this saved run,
257 of the 8,632 pairs had a SPY receipt more than two seconds before `t`.
This is local receipt pairing, not market-time synchronization. Candles match
the exact preceding minute `[t - 60s, t)` for the same run and symbol, not a
two-second receipt window.

The **early** candle is the last exact-interval record received by `t`; it can
still be forming. The **retrospective** calculation uses the latest captured
revision and requires usable OHLC, positive volume/count, clean quality, and
receipt at least 15 seconds after `t`. That grace is a study rule, not provider
finality; the study does not fall back to an earlier good revision if the
latest is invalid. Within the 1,312 paired-valid windows, the close changed
on SPY only in **657**, the option only in **7**, and both in **20**. Neither
close changed in **596**, and **32** lacked an early option candle but had a
usable later one. An unchanged *close* alone does not prove an unchanged
payload.

### What to group in DearCyFi

- **Quote/candle comparison:** group the exact option and SPY quotes and the
  selected option and SPY candle revisions for one `window_id`. The host can
  include a Greek or IV output and label which records actually produced it.
  Keep quote receipt coordinates and candle interval coordinates distinct.
- **Revision comparison:** reuse the same two quotes as reference; link the
  early and later candle IDs for each instrument at the *same* interval.
  The demo can use separate labeled early and late layers, plus an inspector
  showing receipt times, values, and revision IDs. If two glyphs coincide,
  keep both IDs selectable in the inspector; do not introduce an X offset
  just to separate them. Missing early records stay missing.
- **Refresh repeat:** distinguish a changed candle received after the boundary
  from a later recorded row with identical OHLC, volume, and count. If the
  host chooses to expose the repeat, it can be a distinct member or group even
  if the two records look identical. Do not infer a change from a new receipt.

### Where to find exact rows

Read the capture database in **read-only** mode:
`C:\Chris\Tasty_Dearcyfi_Tests\Tastyware_Demo_Scripts\exports\spy_validation.duckdb`.
Resolve quotes through `quotes.record_id` and revisions through
`candles.record_id`, scoped by `run_id`. Use `candles`, not `latest_candles`,
to retrieve early and late records together. The nearby refresh activity is
in `requests` with `operation = 'candle_overlap'`.

In Macro_Ideas, the saved study is
`data/short_put_replay_validation/broker_bar_quote/7f1d792a4c614d7a83730fe5a8e9c45e/`.
Filter `paired_differences.parquet` to `path = 'bar_close' AND paired_valid`
for the 1,312 window IDs. Join on `window_id` to `revision_windows.parquet`
for `revision_case`, the option/SPY `*_observation_id` quote IDs, and
`*_at_boundary_record_id` / `*_retrospective_record_id` candle IDs.
`matched_observations.parquet` has fuller match and timing metadata.
In `SPY_Broker_Bar_Quote_Validation.ipynb`, see **Matching and revision policy**
and the five revision-case examples near the end.

**A paired-valid window where both closes changed.** Verified against the raw
database. Saved `window_id`:
`73c47ea5ee194dd2981efa25f9e94800:.SPY261113P758:2026-10-30T16:40:00Z`.
The interval is **2026-10-30 16:39:00-16:40:00 UTC** (12:39-12:40 ET).

| Member | Receipt (UTC) | Bid/ask or candle close | `record_id` |
| --- | --- | --- | --- |
| `.SPY261113P758` quote | 16:39:59.185836 | 9.27 / 9.33 | `50309484a739444b9eb86eff614f2688` |
| SPY quote | 16:39:58.438616 | 757.64 / 757.65 | `277d1c5ea91b4cceb2cea656f6c001c5` |
| Option early candle | 16:39:06.804728 | 9.40 | `ca5bda5f90584d8fb8d99ae87146b577` |
| Option retrospective candle | 16:43:05.996326 | 9.27 | `ba4541edc665414e83223bc2bad0b03d` |
| SPY early candle | 16:39:59.802650 | 757.69 | `1b89ccded3d045cab545d072e31a4ece` |
| SPY retrospective candle | 16:43:05.851128 | 757.70 | `bffbdb3d8dd945cd837dba2cbcd6eeec` |

**A change followed by a refresh repeat.** This is the walkthrough in
`SPY_Broker_Capture_Explained.ipynb`, not a claim that the contract is in the
1,312. Verified in the same capture run, `73c47ea5ee194dd2981efa25f9e94800`,
for `.SPY261030C758` and SPY at **2026-10-30 10:40:00-10:41:00 ET**
(14:40-14:41 UTC). The selected option quote was received at 10:40:59.001779 ET
(`bbca1ca704bb4607965b3f2af72330f3`); the selected SPY quote arrived at
10:40:58.550404 ET (`3b0e7e3c0c41469588f073b2b2e3ad23`).

| Candle snapshot | SPY close / `record_id` | Option close / `record_id` |
| --- | --- | --- |
| Latest by 10:41:00 ET | 759.6301 / `2aa9fde6c90742aeb98e7cd0572eb7bd` | 2.71 / `0d60bde8756749f3b12385b411c0b373` |
| First after close, 10:41:00.736559 ET | 759.66 / `1eab4db9934348df93063581dba48c43` | 2.69 / `694f9bec78fa4287a07714d780bfb206` |
| Late rows, around 10:42:47 ET | 759.66 / `cb7df42bf2cd46b28622444e02c2b1be` | 2.69 / `5975b0f122804691be65263dc5688e72` |

The first post-boundary rows already contain the changed closes. The late
rows near the overlap requests repeat their OHLC, volume, and count; the
refresh did not introduce the price changes in this example. The
`candle_overlap` requests near 10:42:47 ET document the re-request, not
provider finality or proof that every requested symbol returned a row.

## First fixture and acceptance checks

Use synthetic tastytrade-shaped records modeled on the cases above for a
portable demo, with unrelated observations still visible. The local capture
locators are for optional inspection, not required fixtures. DearCyFi
receives the associations already selected; capture access and matching stay
with the host.

1. Select the group and verify that only the exact quote and candle records
   are highlighted, including when a nearby quote or same-interval candle
   revision is also visible. Extend the group to the Greek candle and its
   supplied midpoint.
2. Pan Y2 and then Y3 independently. The affected ends stay attached in the
   first frame showing the new axis range. Pan or zoom X, then collapse and
   restore a real fixture gap. Links still attach; fit and source times do not
   change because of the overlay.
3. Hide a series, disable the Greek candle mode, or make a requested midpoint
   unavailable. Only the affected highlights and edges disappear. Replace
   or reorder the data and verify that stale record bindings cannot attach
   to the new rows, even at identical timestamps.
4. Verify that regular chart rendering and datum clicks still work on a
   DearCyGui build without `DrawPlotLink`, and that deliberately enabling
   the overlay there reports the missing capability.
5. Switch between the quote/candle group and the revision group for the same
   minute. Verify that a changed revision, a repeat with a different ID, and
   a missing early revision are distinguishable without moving any glyph.

## Starting points in DearCyFi

- `openspec/changes/add-notebook-chart-launch-demo/proposal.md`: existing demo
  scope and explicit deferral of core link APIs.
- `src/dearcyfi/core.py`: chart series registration, primary `candles`,
  supplemental layers, collapse/restore, and update lifecycle.
- `src/dearcyfi/_datum_clicks.py`: existing click and positional index contract.
- `src/dearcyfi/quote_series.py`, `analytics_series.py`, and `DCG_Candle_Utils.py`:
  anchor values and glyph visibility rules.
- `examples/DearCyFi_Demo/data_widgets/quotes.py`: demo-owned exact-record rings.

In the DearCyFi worktree, check active OpenSpec changes, expand this into a
proposal, design, tasks, and spec delta, then run strict OpenSpec validation.
Get approval before implementing the overlay or changing any dependencies.
