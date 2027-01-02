## MODIFIED Requirements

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
