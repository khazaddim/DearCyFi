# Design: Datum Click Callbacks

## Context

Both custom series draw `DrawInvisibleButton` children under their `DrawInPlot` item. Candles use a body/wick bounding rectangle; econometric series use screen-space observation targets, currently built only when tooltips are on. Both use `button=0` for passive hover. `DearCyFi` already owns the time-series registry and wraps built-in candles in `_CandleSeriesAdapter` under `"candles"`.

## Public Contract

```python
from dearcyfi import CandleDatum, DatumClickEvent, DearCyFi, PointDatum


def handle_datum_click(event: DatumClickEvent) -> None:
    record = records_by_series[event.series_id][event.index]
    show_details(record, event.datum)


chart = DearCyFi(context, on_datum_click=handle_datum_click)
```

`records_by_series` is owned by the host and aligned with each series' input arrays, including any rows that do not produce a target. `chart.on_datum_click = None` disables delivery; assigning a new callable enables it for subsequent gestures. The callback takes one argument; its return value is ignored.

| `DatumClickEvent` field | Meaning |
| --- | --- |
| `series_id: str` | Current registration key, not the legend label. Built-in candles use `"candles"`. |
| `index: int` | Zero-based row of the current input arrays at the hit, before filtering, clipping, or time projection. For candles this is not the optional `set_data(index=...)` label. |
| `source_timestamp: float` | Original POSIX seconds from `source_dates` (which defaults to the input dates). |
| `plot_x: float` | Actual rendered X at the datum, after any applicable projection; not the pointer X. |
| `datum: PointDatum \| CandleDatum` | `PointDatum(value: float)` or `CandleDatum(open: float, high: float, low: float, close: float, volume: float \| None)`. |

Use frozen dataclasses with Python scalar values. Keep raw volume distinct from rendering and stream defaults: for example, `set_data(volume=None)` currently fills a zero array. Preserve enough information for live click events to distinguish omitted or non-finite volume from supplied `0.0` without changing the existing render or stream APIs. On restore the saved series values are the input; a stored zero cannot reveal whether it originally came from a default. Do not persist click bookkeeping.

## Hit Ownership and Delivery

1. Reuse the series-owned hit geometry and existing tooltip lifecycle. Create a point target when tooltips or a registered click listener need it. Keep click identity separate from tooltip formatting, and share handler plumbing instead of creating a callback closure per datum. Use the registry to resolve the rendered owner, including the candle adapter, and never deliver more than one event when several targets overlap. If the same supported item has multiple active registration keys on the chart, use the first active key in registration order without changing registration behavior.
2. Verify press, release, clipping, overlap and gesture ownership on the supported DearCyGui build before choosing handlers. A `ClickedHandler` notification alone does not establish a completed click; activation can also retain hover after the pointer leaves. Require press and release on the same live target with no drag, and honor plot navigation and interactive-tool ownership. Use current-frame hit/visibility information rather than a hidden item's cached hover state. Prefer preserving passive targets if native events suffice; do not unconditionally turn on mouse capture, which can suppress panning.
3. Snapshot the payload and capture the target, registration and listener identity at gesture completion. On the callback queue, validate those identities against the live chart before invoking host code. Replacement, rebuild, unregistration, successful restore, or listener changes must not turn a pending hit into an event for a different row or handler. A failed transactional update must not leave the live chart wired to staged or removed targets. Call host code outside render and internal locks; report host exceptions through the existing callback error reporting path.
4. Keep listener state on the host chart, not in staging charts or saved documents. After a successful restore, the live callback applies to the newly published series. Hosts should resolve `(series_id, index)` during the callback, maintain the mapping on the same serialized update boundary as the series, and rebuild it after restore (for example via `on_chart_restored`). Dispatch the resolved record, not a row index to be looked up later, when crossing into another UI context.

## Alternatives

- **Per-series callbacks or public drawing children:** expose the render lifecycle to hosts and make it harder to arbitrate overlapping series and tool gestures in one place.
- **Lookup by timestamp, pointer X, or tooltip text:** ambiguous for duplicate timestamps, collapsed coordinates, formatted values, and disabled tooltips.
- **Persistent row IDs or custom payloads in DearCyFi:** unnecessary for positional lookup and would couple the library to host data and persistence. Hosts own durable IDs.

## Demo: Datum Inspector

Add a `DatumInspector` demo widget in `examples/DearCyFi_Demo/` and a visible-by-default **Datum Inspector** section in the demo's control pane. Keep it provider-neutral: the host supplies an event and an optional resolved record; the widget only presents them. Install the chart's click callback in the demo, alongside its existing restore callback, and wire both the built-in candles and registered toy weekly liquidity series to it. The demo should not depend on the Howell project or on private drawing children.

Use the [data-source-widgets skill](../../../.github/skills/data-source-widgets/SKILL.md) for demo widget ownership and lifecycle. The inspector is a read-only consumer, not a new data provider: it does not belong in the provider registry and does not implement the provider request/load contract. Keep the demo host responsible for chart wiring and positional metadata; reuse the existing toy provider rather than adding a loader.

- Initially show a prompt to click a candle or toy liquidity point. Show `series_id`, input index, source time (UTC and raw POSIX seconds), rendered X, and a labeled value or OHLCV payload. Distinguish omitted volume from zero; do not report the normalized volume bar height as raw volume.
- For a candle, resolve demo-owned metadata aligned to the current input arrays (for example, the selected toy symbol and candle index label when available). For a toy liquidity point, resolve the dataset identity and weekly row metadata (for example, dataset, seed, and UTC observation date); do not use the chart's tooltip or timestamp as a record key.
- The latest valid click replaces the panel contents. An empty-space click, hover, drag, or failed lookup must not present a different datum as if it were the clicked record. Clear or explicitly mark a previous inspection stale when its series is replaced, removed, or restored; a restore may show a new record only after another click. The demo should make absent metadata explicit without hiding an otherwise valid event.
- Keep the panel separate from the provider controls and from persistent chart selection. The toy econometric series can be loaded through the existing provider widget; include a short manual test path showing both candle and toy liquidity clicks, plus reload/restore behavior. No external data dependency or new provider API is needed.

## Howell Follow-up (Separate Repository)

The diagnostic chart already registers `"full"` and `"flash"` and formats tooltips with a publication-date lookup. For navigation, build per-series arrays aligned with the plotted inputs that retain `source_id`, `attempt_id`, `row_id`, and `column_ordinal`. The plotted publication date is not the observation date, and neither is a unique report key.

Resolve the exact record on click and hand it to the main review window. Preserve the unsaved-draft guard, open the recorded attempt even if there is a newer one, and highlight the matching weekly cell when present. If the original report is missing or navigation is blocked, report the reason rather than substituting a same-date source or newer attempt. If only the cell is missing, open the exact table with a warning. A click must not run OCR, change review status, or approve a report. Downstream acceptance cases include two sources sharing a publication date, a newer attempt created after plotting, and navigation blocked by an unsaved draft.
