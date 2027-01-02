# datum-click-callbacks Specification

## Purpose

Define opt-in, gesture-safe chart datum clicks that let host applications
identify exact source records and inspect raw values without coupling chart
interaction to application-owned data or selection state.

## Requirements

### Requirement: Opt-In Datum Click Callback

`DearCyFi` SHALL expose an optional `on_datum_click` constructor argument and runtime property, defaulting to `None`. When set, the callback SHALL receive one `DatumClickEvent` per eligible completed click on a registered `PlotEconometricSeries`, `PlotQuoteSeries`, or `PlotAnalyticsSeries` observation, or a primary or registered supplemental `PlotCandleStick` candle. The callback's return value SHALL NOT affect the chart. Datum clicks SHALL be independent of tooltip and marker settings.

#### Scenario: Click an observation with tooltips off
- **GIVEN** a registered econometric series with tooltips and markers disabled and a callback installed
- **WHEN** the user completes a primary click in a finite observation's hit region
- **THEN** the callback receives one event for that observation
- **AND** hovering or clicking does not open a tooltip

#### Scenario: Change the callback at runtime
- **WHEN** the host enables, replaces, or clears the callback on a chart that already has registered series
- **THEN** subsequent eligible clicks go only to the installed callback, if any
- **AND** clearing the callback preserves existing hover, fit, and plot input behavior

#### Scenario: Click unsupported or unregistered items
- **WHEN** the user clicks a visible unregistered series, a volume bar, or an item other than a supported registered series
- **THEN** no datum click is reported for that item

#### Scenario: Click enabled quote components
- **GIVEN** a registered quote series with markers and tooltips disabled
- **WHEN** the user completes an eligible primary click at an observation where bid, ask or midpoint targets overlap
- **THEN** the chart delivers one event for the original row using existing topmost precedence
- **AND** clicking only a carried step segment away from a row hit region does not produce a datum event

### Requirement: Immutable Datum Identity and Values

The package SHALL export frozen `DatumClickEvent`, `PointDatum`, `CandleDatum`, and `QuoteDatum` types. The event SHALL report `series_id: str` (registration key), `index: int` (zero-based input row before filtering, clipping or projection), `source_timestamp: float` (original POSIX seconds), `plot_x: float` (datum's rendered X, not pointer X), and `datum: PointDatum | CandleDatum | QuoteDatum`.

#### Scenario: Identify a point after a missing row
- **GIVEN** a registered series containing a missing row and two separately hittable observations with the same source timestamp
- **WHEN** the user clicks each of those observations
- **THEN** the two events contain the same registration ID and source timestamp but distinct input indices and their respective raw values
- **AND** neither index is renumbered to account for the missing row

#### Scenario: Resolve multiple keys for the same series
- **GIVEN** one rendered series is registered under multiple active keys
- **WHEN** the user clicks one of its observations
- **THEN** the event uses the first active key in registration order, not the legend label

#### Scenario: Click a candle after time collapse
- **GIVEN** a candle with raw volume that differs from its rendered bar height and an app-supplied candle index label
- **WHEN** the user clicks the candle after time collapse
- **THEN** the event reports `"candles"`, the input row position rather than the label, and the original source timestamp and projected X
- **AND** the payload reports the raw OHLCV values

### Requirement: Raw Datum Payloads

`PointDatum` SHALL provide raw `value: float`. `CandleDatum` SHALL provide raw `open`, `high`, `low`, and `close` floats and `volume: float | None`. `QuoteDatum` SHALL provide original `bid` and `ask` and the derived eligible `midpoint`, each `float | None`. Restored series SHALL use saved data as their current input and derive each midpoint from the restored sides and eligibility.

#### Scenario: Distinguish missing and zero candle volume
- **WHEN** the user clicks candles loaded with omitted volume, non-finite volume, and explicitly supplied zero volume
- **THEN** the corresponding payloads report `None`, `None`, and `0.0`, respectively

#### Scenario: Distinguish a zero bid from a missing ask
- **WHEN** a quote with a zero bid and missing ask is clicked
- **THEN** the payload reports `bid=0.0`, `ask=None`, and `midpoint=None`

### Requirement: Datum Click Gesture Ownership

The chart SHALL report only completed primary-button clicks that start and end on the same eligible target without a drag or consumption by the chart or a tool. Hits SHALL use the point's screen-space region or candle's body/wick region on the assigned axes, respecting clipping and legend/item visibility. Overlaps SHALL follow DearCyGui's topmost hit precedence and yield at most one event. Existing navigation, menus, and tool gestures SHALL remain available.

#### Scenario: Click overlapping targets on the plot
- **WHEN** the user clicks where visible point or candle hit regions overlap
- **THEN** only the topmost eligible target reports a click
- **AND** exactly coincident targets are not individually selectable

#### Scenario: Miss an eligible datum
- **WHEN** the user only hovers, clicks empty chart space, clicks a line segment away from observation regions, or clicks where a missing, hidden, or fully clipped datum would otherwise be drawn
- **THEN** no click is reported for a datum at that location

#### Scenario: Release outside or drag before releasing
- **WHEN** a primary press starts on a datum but releases outside it, or crosses the drag threshold even if it returns before release
- **THEN** no datum event is reported
- **AND** normal pan or selection behavior remains available

#### Scenario: Preserve context menu and interactive-tool gestures
- **WHEN** the user right-clicks over a datum or an interactive tool consumes a gesture over a datum
- **THEN** the existing menu or tool behavior applies
- **AND** no datum event is reported for that gesture

### Requirement: Queued Delivery and Current Targets

The chart SHALL snapshot the completed hit and deliver it on the DearCyGui context's callback queue, outside rendering and chart locks, without re-reading mutable arrays. It SHALL discard pending hits if the target or registration is no longer current, the target is hidden at delivery, or the callback has changed.

#### Scenario: Reject a stale queued click
- **GIVEN** a valid click is queued but has not reached the host callback
- **WHEN** the hit target is replaced by a rebuild or data update, hidden, unregistered, or replaced under the same registration ID, or the host clears or replaces the callback
- **THEN** the pending hit is not delivered to either the old or the new handler
- **AND** a later eligible click uses the current target and callback

### Requirement: Runtime-Only Click State

In-place restore SHALL retain the live callback, invalidate old targets, and enable clicks on newly published series. Chart documents SHALL NOT contain the callback, events, or app-owned records.

#### Scenario: Restore a chart in place
- **GIVEN** a chart with an installed callback and a pending hit
- **WHEN** a chart document is successfully restored into that chart
- **THEN** the old hit is discarded even if the restored series reuses its registration ID
- **AND** a new click on the restored series reaches the same live callback with the restored series' data
- **AND** the chart document contains no click handler or host records

### Requirement: Host Datum Lookup Documentation

Documentation SHALL show how to use `(series_id, index)` to look up app-owned records aligned with the input arrays, explain that the index is not durable across data replacement or reordering, and describe updating the mapping after restore and dispatching to the host's UI context when necessary. The demo SHALL provide a dedicated, provider-neutral Datum Inspector widget that shows clicked candle and toy weekly liquidity point details without reading private hit targets.

#### Scenario: Resolve an app record from a clicked observation
- **WHEN** a host follows the documented pattern for two records with the same timestamp
- **THEN** the callback can resolve the exact input record for each separately hittable observation
- **AND** lookup does not depend on formatted text, a timestamp key, or access to a drawing child

#### Scenario: Inspect a candle and a toy liquidity point
- **WHEN** the user clicks a candle and then a point of the toy weekly liquidity series in the demo
- **THEN** the inspector shows the latest event's registration ID, input index, source time, rendered X, and raw OHLCV or scalar value
- **AND** it resolves and shows demo-owned candle or toy series metadata using the registration ID and index
- **AND** missing volume is distinguishable from an explicitly supplied zero

#### Scenario: Keep inspection aligned with current demo data
- **WHEN** the user hovers or performs an ineligible gesture, or the inspected series is replaced, removed, or restored
- **THEN** an ineligible gesture does not overwrite the latest valid inspection
- **AND** replacement, removal, or restore clears or explicitly marks the old inspection stale rather than presenting it as current
- **AND** the demo does not require an external provider or private drawing-item access
