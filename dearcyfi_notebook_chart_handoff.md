# DearCyFi handoff: notebook-driven linked candle/quote/Greek inspection

**Destination:** DearCyFi, `DCG-Mod`, and its separate demo repository,
`examples/DearCyFi_Demo` (currently checked out at `Test-DCG-Mod`). The generic
chart hook belongs in DearCyFi; the Jupyter launch test belongs in the demo
repository as a **new demo/application**, not in the chart-widget library.
This is a portable implementation and test-notebook handoff from Macro_Ideas;
it does not require private captures, broker credentials, or access to the
Macro_Ideas repository. The fixtures below are synthetic. The runtime/API checks were made against DearCyFi commit
`a8dcb6affbc3212977590dde2368636d573206ca` (package version `0.1.0`), with
DearCyGui `0.1.8+multicontroller.1`, CPython 3.11, Windows x64.

## 1. Why we want this

We are researching SPY short-put entry decisions and eventually intraday
position management. The historical source is Massive: it gives us option and
underlying candle data but **not broker-reported Greeks**. We want to calculate
IV (implied volatility) and Greeks from those candles, but first need to know
whether candle-close inputs are a reasonable substitute for contemporaneous
quotes and how much candle revisions affect those results.

We collected tastytrade SPY and selected-option quotes, candle updates and
broker analytics. This gives us an empirical reference that is not ground
truth: broker Greeks are model-derived, and their units, model, rate/dividend
inputs and time conventions are not necessarily known. The research separates
these comparisons:

1. Our Greeks at broker-reported IV versus broker-reported Greeks.
2. Our IV/Greeks from tastytrade quotes versus broker-reported analytics.
3. Our results from tastytrade candle closes versus nearby tastytrade quotes.
4. Massive candles versus matching tastytrade candles (not yet implemented).
5. Our Massive-derived IV/Greeks versus broker-reported analytics (future).

The chart is for **diagnosis, not approval**. It should let a researcher click
an option/window and see exactly what went into it, including the distinction
between a candle revision that actually changed the close and one that merely
repeated values. We want to measure whether a revision moved IV/delta toward or
away from the quote reference, without pretending the quote is ground truth.

We use Jupyter to prepare and analyze data, but native DearCyGui charting has
its own event/render loop. A notebook button should launch a child Python
process with a bounded data snapshot; the chart must not block the notebook
kernel. The native window is a separate local desktop window, not embedded
Jupyter output. This design is for local Windows/CPython 3.11; a remote kernel
would need a different display strategy.

## 2. Ownership and existing capabilities

| Owner | Responsibility |
| --- | --- |
| Macro_Ideas adapter | Read tastytrade DuckDB/Parquet; discover contract terms; select quote pairs and candle revisions; preserve exact IDs and timing; calculate IV/Greeks; produce a portable chart snapshot. |
| DearCyFi | Provider-neutral quote, candle and analytics renderers; record-index and click resolution. No new API is required for the first demo; generic linked highlighting is an optional follow-up only if the demo exposes a gap. |
| DearCyFi demo repository | Own the new notebook-launch demo/application: widget, child-process viewer, synthetic data, launch/status controls and instructions. It may reuse library hooks but is not part of the chart-widget package. |
| Macro_Ideas notebook / host | Let the user choose contract/window; export a bounded snapshot; launch the child process; optionally implement a record inspector or process status widget. |

DearCyFi core must **not** acquire tastytrade SDKs, broker credentials,
DuckDB paths, Massive lake dependencies, IV solvers, or Jupyter dependencies.
Those belong to the host/adapter. The existing APIs are sufficient for basic
rendering; the first implementation is the standalone demo using those APIs.
The optional linked-record hook below is a future consideration, not a
prerequisite and not a request to implement it now.

Already present in the checked revision:

- `PlotQuoteSeries(context, *, dates, bids, asks, source_dates=None, ...)`
- `PlotAnalyticsSeries(context, *, dates, values, convention, trace, ...)`
- `AnalyticsConvention(metric, units, normalization=None, position=None, sign=None, basis=None)`
- `AnalyticsTrace(origin, source=None, model=None, configuration=None, ...)`
- `DearCyFi.set_data(...)` for primary candles
- `DearCyFi.set_candle_layer(series_id, *, dates, opens, highs, lows, closes, volume=None, label='Candle Layer', y_axis=..., in_gap='next')`
- `DearCyFi.remove_candle_layer(series_id)` and `register_time_series(series_id, series, ...)`
- `on_datum_click`; `DatumClickEvent(series_id, index, source_timestamp, plot_x, datum)`; `QuoteDatum(bid, ask, midpoint)`

Do not use `set_data` twice to fake two candle providers: use `set_candle_layer`
for additional candle sources. The primary candle registration is `candles`.
`source_dates` means original plot coordinates before projection, not proof of
provider event time. Do not silently replace a missing provider time with a
receipt time; a chart may plot receipt time but must label it as such.

## 3. What a linked comparison must preserve

At a scheduled boundary `t` in the current Macro_Ideas capture mode:

- The option quote is the latest receipt strictly before `t`, within two seconds.
- The SPY quote is the latest receipt at or before that option quote, within two
  seconds. This is a **local receipt-time pairing**, not broker-provided
  simultaneity or known market-time synchronization.
- The option and SPY candles must span exactly `[t - 60 seconds, t)`.
- The early candle is the latest revision received by `t`, if any. It may have
  a `not_completed_with_grace` status because it is a forming-minute snapshot.
- The late candle is the latest revision observed retrospectively; the study
  requires its receipt to be at least 15 seconds after the interval end and
  valid OHLC, positive volume/count and clean quality. That is **our rule**,
  not provider-certified finality.
- A later revision can change OHLC, change only volume/count, repeat values
  unchanged, or be flagged/invalid. Keep all records; do not silently rescue an
  invalid latest row by selecting an earlier good one.

For each comparison, the host should supply:

| Field | Meaning |
| --- | --- |
| `dataset_id`, `dataset_generation` | Stable snapshot identity and replacement generation. |
| `window_id`, `boundary_utc`, `matching_policy` | The comparison being inspected and how it was formed. |
| `option_contract`, `run_id` | Contract identity and capture run; never mix separate runs implicitly. |
| `option_quote_id`, `spy_quote_id`, `receipt_skew_seconds` | Exact paired quote IDs and their local arrival difference. |
| `option_early_id`, `option_late_id`, `spy_early_id`, `spy_late_id` | Exact candle revision IDs, nullable if unavailable; the same ID may appear in early and late positions. |
| `records` | Stable record store with series ID, source ID, input row ID, event/receipt times, interval bounds, values and quality. |
| `calculation_id`, `input_ids` | Optional IV/Greek output identity and exact inputs used; distinct from a broker-reported analytic. |

The four combinations are: neither close changed; SPY only changed; option only
changed; both changed. Also show missing early candles separately: a late candle
can exist without an early close to compare. “Changed” means a changed close
value; repeated rows and volume-only changes must remain distinguishable.

## 4. Optional future hook: linked record highlighting

This is a **future idea only**, not an existing API or a prerequisite for the
demo. Build the demo against the current API first. Keep `on_datum_click` as-is;
do not add a separate callback per provider or Greek. Only consider a generic
host-driven mechanism if the demo identifies a concrete limitation in the
existing API. For example:

```python
chart.set_record_links(
    group_id="window-123",
    records=[
        {"series_id": "option_quotes", "record_id": "oq-17", "role": "option_quote"},
        {"series_id": "spy_quotes", "record_id": "sq-82", "role": "spy_quote"},
        {"series_id": "option_candles", "record_id": "oc-early", "role": "early"},
        {"series_id": "option_candles", "record_id": "oc-late", "role": "late"},
        {"series_id": "spy_candles", "record_id": "sc-early", "role": "early"},
        {"series_id": "spy_candles", "record_id": "sc-late", "role": "late"},
    ],
)
chart.clear_record_links()
```

If that follow-up is justified, these are the proposed requirements:

- The host supplies a stable dataset/generation and a series-to-record lookup.
  A chart click currently returns `(series_id, index, source_timestamp, plot_x,
  datum)`; resolve that index against the exact current generation. Do not use
  a nearest timestamp or deduplicate equal-time records.
- Highlight or annotate linked records across registered series and panes.
  Do not silently move axes or select a different candle revision.
- A missing or unrendered ID should be reported as unresolved, not substituted
  with a neighboring record. Repeated identical candle values still have
  distinct revision IDs.
- Replace/clear links transactionally when a dataset generation changes.
  A delayed host response must not highlight stale records under the new data.
- Keep tooltip and pin behavior separate: hover may explain a point; a click
  may pin it; clear removes the pin. The host may use a record list to resolve
  equal-time points that cannot be individually hit on screen.
- If generic chart-wide record registration is preferable, expose a small
  `register_record_ids(series_id, generation, ids)`-style API rather than
  putting private broker IDs into plotting arrays. The exact names are flexible;
  the semantics above are not.

## 5. Notebook test plan (synthetic, credential-free)

Make a **new demo in the DearCyFi demo repository** (not a core-library
notebook), e.g. `examples/DearCyFi_Demo/notebooks/linked_quote_candle_smoke.ipynb`
relative to the DearCyFi parent checkout. The demo should own the notebook,
the native child viewer script, a demo README, and demo-only dependencies such
as `ipywidgets`. The parent DearCyFi repo should only own any generic library
hooks and its demo submodule reference; the application itself belongs in the
demo repo. The suggested cells below are deliberately small. They test what a
notebook host needs; they do not require tastytrade, Massive, BSM, or private
exports.

### Cell 1: environment and imports

```python
import importlib.metadata as metadata
import inspect
import sys
import dearcyfi as df
import dearcygui as dcg

print(sys.executable, metadata.version("dearcyfi"), metadata.version("dearcygui"))
for name in ("PlotQuoteSeries", "PlotAnalyticsSeries", "QuoteDatum"):
    print(name, hasattr(df, name))
assert hasattr(df, "PlotQuoteSeries") and hasattr(df, "PlotAnalyticsSeries")
assert hasattr(df.DearCyFi, "set_candle_layer")
```

### Cell 2: deterministic fixture and record identities

These are deliberately synthetic; the decimal values make close changes easy
to see. The timestamp `t` is POSIX seconds (UTC), not a Pandas datetime.

```python
from datetime import datetime, timezone

boundary = datetime(2026, 10, 30, 14, 41, tzinfo=timezone.utc).timestamp()
start = boundary - 60
option_ids = ["oc-early", "oc-late"]
spy_ids = ["sc-early", "sc-late"]
records = {
    "oc-early": {"series": "option_candles", "role": "early",
                 "interval_start": start, "interval_end": boundary,
                 "receipt": boundary - .25, "close": 2.71},
    "oc-late": {"series": "option_candles", "role": "late",
                "interval_start": start, "interval_end": boundary,
                "receipt": boundary + .737, "close": 2.69},
    "sc-early": {"series": "spy_candles", "role": "early",
                 "interval_start": start, "interval_end": boundary,
                 "receipt": boundary - .25, "close": 759.6301},
    "sc-late": {"series": "spy_candles", "role": "late",
                "interval_start": start, "interval_end": boundary,
                "receipt": boundary + .737, "close": 759.66},
    "oq-17": {"series": "option_quotes", "role": "option_quote",
              "receipt": boundary - .8, "bid": 2.68, "ask": 2.70},
    "sq-82": {"series": "spy_quotes", "role": "spy_quote",
              "receipt": boundary - .95, "bid": 759.63, "ask": 759.65},
}
assert records["oq-17"]["receipt"] - records["sq-82"]["receipt"] <= 2
assert records["oc-early"]["close"] != records["oc-late"]["close"]
```

### Cell 3: basic series construction without opening a window

This tests the checked-in API in a separate Python process as well as in the
notebook. It intentionally uses two separate chart objects for option and SPY
price scales. The optional analytics trace uses a separate Y axis or pane.

```python
def build_chart(context, label, early, late, quote):
    chart = df.DearCyFi(context, label=label, width=800, height=420,
                        use_local_time=False, use_iso8601=True)
    chart.set_data(dates=[start], opens=[early["close"]],
                   highs=[max(early["close"], late["close"])],
                   lows=[min(early["close"], late["close"])],
                   closes=[early["close"]], candle_label="Early candle")
    chart.set_candle_layer("late_candles", dates=[start],
                           opens=[early["close"]], highs=[max(early["close"], late["close"])],
                           lows=[min(early["close"], late["close"])],
                           closes=[late["close"]], label="Late revision")
    quote_series = df.PlotQuoteSeries(context, parent=chart, label="Nearby quote",
        dates=[quote["receipt"]], bids=[quote["bid"]], asks=[quote["ask"]],
        units="USD", y_axis=dcg.Axis.Y1)
    chart.register_time_series("quotes", quote_series)
    return chart

context = dcg.Context()
option_chart = build_chart(context, "Option", records["oc-early"], records["oc-late"], records["oq-17"])
spy_chart = build_chart(context, "SPY", records["sc-early"], records["sc-late"], records["sq-82"])
assert "late_candles" in option_chart.time_series_ids
assert "quotes" in option_chart.time_series_ids
print("Constructed option and SPY chart/series objects.")
```

For a real native window, use a child process with `sys.executable` and a small
script; do not run a GUI event loop in the notebook kernel. A minimal script:

```python
# child_chart.py (include fixture and build_chart definitions from cells 2-3)
import dearcygui as dcg
from time import sleep

context = dcg.Context()
context.viewport.initialize(title="Linked quote/candle smoke", width=1050, height=900)
context.viewport.wait_for_input = False
try:
    with dcg.Window(context, primary=True):
        option_chart = build_chart(context, "Option", records["oc-early"],
                                   records["oc-late"], records["oq-17"])
        spy_chart = build_chart(context, "SPY", records["sc-early"],
                                 records["sc-late"], records["sq-82"])
    while context.running:
        context.viewport.render_frame()
        sleep(.01)
finally:
    context.viewport.destroy()
```

Notebook launch cell (no widget dependency required for this smoke test):

```python
import subprocess, sys
from pathlib import Path

process = subprocess.Popen([sys.executable, str(Path("child_chart.py").resolve())])
print("Chart PID:", process.pid)
# To stop: process.terminate(); process.wait(timeout=10)
```

For an actual Jupyter button, add `ipywidgets` to the **demo environment** (not
the DearCyFi core package), then wrap the same `Popen` call in
`ipywidgets.Button(on_click=...)`. Keep the child process handle and status
visible, and do not overwrite an existing output snapshot. The demo should also
document its setup command and how to close/terminate a chart process.

### Cell 4: analytics and exact record resolution

```python
convention = df.AnalyticsConvention(metric="delta", units="per_share",
                                    position="long", sign="signed")
trace = df.AnalyticsTrace(origin="calculated", source="synthetic",
                          model="BSM", configuration="smoke")
delta = df.PlotAnalyticsSeries(context, parent=option_chart, label="Synthetic delta",
    dates=[boundary, boundary + 60], values=[-.2, -.21],
    convention=convention, trace=trace, y_axis=dcg.Axis.Y2)
option_chart.register_time_series("delta", delta)
assert "delta" in option_chart.time_series_ids

ids = {"quotes": ["oq-17"], "late_candles": ["oc-late"]}
def on_click(event):
    ids_for_series = ids.get(event.series_id, [])
    print("exact record:", ids_for_series[event.index]
          if 0 <= event.index < len(ids_for_series) else "unresolved")
option_chart.on_datum_click = on_click
```

This test deliberately uses exact record IDs, not a nearest-time search.
For `on_datum_click`, check that a click on the quote and a click on the
supplemental candle resolve to the IDs above; repeated timestamp coordinates
must not collapse distinct records.

### Notebook acceptance checklist

| Test | Expected result |
| --- | --- |
| Basic launch | Child process starts; native viewport renders; notebook remains responsive. |
| Option and SPY quote plotting | Both display bid/ask and midpoint, with distinct symbols/series and receipt-time labels. |
| Early versus late candle | Two visibly distinguishable layers; `2.71` versus `2.69` remains inspectable; the later row is not silently substituted for the early row. |
| Identical late revision | Keep distinct IDs even when the close repeats; show it as a separate received revision. |
| Four combinations | Neither close changed; SPY only; option only; both. Synthetic values can be reused for each case. |
| Missing early candle | The later candle can plot; early state remains explicitly unavailable. No early-to-late delta is fabricated. |
| Invalid latest candle | Preserve the invalid row and its reason; do not fall back to an older good revision silently. |
| Equal-time records | Two rows at the same timestamp must remain separate in the host record store and exact-ID inspector. |
| Quote quality | A zero bid remains zero; crossed/one-sided quotes must not be silently repaired. |
| Analytics conventions | Broker-reported and calculated traces have separate labels; delta sign and IV units remain explicit. |
| Linked highlighting | The demo should highlight exact quote and early/late candle IDs across panes using existing APIs where feasible; missing IDs are unresolved, never nearest-match substitutions. Record any concrete limitation that would justify the optional future hook. |
| Stale generation | Clearing/replacing a dataset invalidates old links and ignores delayed old callbacks. |
| Snapshot and cleanup | Child process exits cleanly; output file remains reproducible; notebook kernel survives. |

The two chart instances in the smoke example are intentionally separate for
option and SPY price scales. The demo owns the linked multi-pane layout and
selection behavior for this first pass; a generic DearCyFi coordinator is not
a prerequisite.

## 6. Suggested implementation order

**Decision:** build the new standalone demo in the DearCyFi demo repository
using the existing DearCyFi API. Do not implement new DearCyFi core APIs as part
of that first pass. The linked-record idea above is only a note for a later
decision if the demo encounters a concrete issue.

1. Verify current quote/analytics/candle APIs with the notebook cells above.
2. Build the standalone Jupyter launch demo in `examples/DearCyFi_Demo`,
   including the native child viewer, synthetic notebook, button and README;
   keep Jupyter dependencies out of the DearCyFi core package. The demo can
   resolve exact IDs and manage its own pinned/linked inspector.
3. Publish a tested demo revision and advance the parent DearCyFi submodule
   reference as appropriate. No core library change or Macro_Ideas reinstall
   is required for this demo-only work unless a separately justified issue is
   discovered.
4. Only if the demo exposes a real gap, revisit the optional generic
   exact-record/linked-highlight hook and test it with equal timestamps,
   missing IDs, stale generations and clear/replace behavior. This remains
   a future proposal, not an implementation task for the first demo.

Related background in Macro_Ideas: `docs/dearcyfi_quote_greek_validation_spec.md`
has the broader visualization specification, including linked panes,
provenance and empirical comparison ladder. This handoff narrows it to the
notebook/child-process workflow and the exact-record hook.
