# demo-data-source-widgets Specification

## Purpose
TBD - created by archiving change add-econometric-series-collapse-source. Update Purpose after archive.

## Requirements

### Requirement: Provider-Neutral Demo Data Contract
The demo SHALL define provider-neutral request and result types that describe data-source identity and plot semantics without giving provider widgets direct access to plot mutation.

#### Scenario: Return a line-series result
- **WHEN** a demo adapter loads toy econometric data
- **THEN** it returns a normalized result containing a line series with timestamps, one value array, label, and source metadata
- **AND** it does not synthesize OHLC fields for the scalar data

### Requirement: Explicit Demo Provider Registry
The demo SHALL use an explicit registry for available data-source widgets rather than dynamic module discovery.

#### Scenario: Resolve the toy econometric provider
- **WHEN** the host requests the registered toy econometric provider ID
- **THEN** the registry returns the corresponding widget or factory
- **AND** an unknown provider ID produces a clear error

### Requirement: Toy Econometric Provider Widget
The demo SHALL provide a toy provider widget that requests deterministic fake econometric data through a host callback and does not mutate chart series directly.

#### Scenario: Load deterministic weekly data
- **WHEN** a user selects a toy econometric dataset and requests a load with the same configuration and seed
- **THEN** the adapter returns identical sorted weekly timestamps and values
- **AND** every value array has the same length as its timestamps

#### Scenario: Widget requests a load
- **WHEN** the user activates the toy widget's load command
- **THEN** the widget builds a provider-neutral request and invokes the host callback
- **AND** the host is responsible for adapting the successful result to a plot series

### Requirement: Demo Collapse Integration
The demo host SHALL provide a reproducible scenario in which hourly candles are the selected collapse source and a weekly toy econometric series is a registered follower.

#### Scenario: Collapse the combined chart
- **WHEN** the demo has loaded hourly candle data with gaps and weekly toy econometric data and the user invokes collapse
- **THEN** the chart reports or displays `"candles"` as the selected collapse source
- **AND** the candle and econometric series synchronize through the candle-derived map
- **AND** the econometric series retains original dates for tooltips

#### Scenario: Reload the econometric follower
- **WHEN** the weekly toy dataset is replaced while the chart is not collapsed
- **THEN** the follower registration updates without changing `collapse_source_id`
- **AND** the candle-derived gap configuration remains authoritative

### Requirement: Self-Contained Synthetic Quotes and Greeks Tab

The existing demo SHALL provide an isolated **Quotes & Greeks (Synthetic)**
sibling tab using actual new series and standard chart APIs. It SHALL function
offline without private data, credentials, external checkouts or model packages.
Simulated sources, analytics, timing and differences SHALL be labeled synthetic.

#### Scenario: Open the normal demo offline
- **WHEN** a user opens the new tab without access to external datasets or services
- **THEN** the actual quote, candle and analytics series display a reproducible example
- **AND** it owns its panes, controls, record maps, inspector and producer without changing the existing tabs' data, callbacks, indicators or playback.

### Requirement: Deterministic Fixture Scenarios and Controls

The tab SHALL provide seed, scenario, contract/session and comparison profile
selection, with explicit original-coordinate timing labels. It SHALL NOT offer
a Native/Matched remapping control. The fixtures SHALL reproduce the same
records, IDs, order and relationships for the same configuration.
Presentation-only controls SHALL NOT regenerate records.

#### Scenario: Exercise fixture cases and display options
- **WHEN** the user selects a fixture scenario
- **THEN** the tab offers baseline, asynchronous receipts/revisions, gaps/quote quality, dense/equal-time events, units/scales, exact-input provenance, and lifecycle/replacement cases
- **AND** source, quote component, marker, tooltip, metric, step and hold-limit controls change display without regenerating data
- **AND** configuration, diagnostic counts and pin/Clear/Reveal controls remain visible.

#### Scenario: Preserve original observation coordinates
- **WHEN** the user inspects asynchronous quote and reference records or changes presentation controls
- **THEN** each observation retains its original coordinate and no uniform-grid remapping is applied
- **AND** the tab reports the coordinate meaning without implying a shared or known broker valuation time.

#### Scenario: Switch to another contract
- **WHEN** the user changes to the second fixture contract after pinning a calculated Greek
- **THEN** all panes present one new contract and the unrelated old pin and GUI targets clear
- **AND** the other demo tabs retain their prior state.

### Requirement: Mockup V2 Visual Fixture and Presentation Controls

The synthetic tab SHALL reproduce `quote_analytics_mockup_v2.py` through actual
reusable series, not an embedded prototype or alternate renderer. It SHALL
expose all mockup presentation controls plus RGB/alpha editing for every visual
role. The fixture SHALL retain its shapes, asynchronous selected pairs,
supplied uncertainty, signed/unit labels and initial visual settings; data and
uncertainty SHALL be labeled synthetic.

#### Scenario: Expose the complete visual control set
- **WHEN** the user opens the synthetic tab
- **THEN** metric selection, markers, weighted midpoint, pair links, violins, quantiles, dotted guides, independent quote/analytics weights, zoom details, quote label gap and Reset view are available alongside source/step/tooltip/inspection controls
- **AND** every role exposes RGB/alpha editing, including separate violin fill/outline and median/annotation settings
- **AND** the walkthrough explains shapes, asynchronous links, probability support, units, numerical detail and transparency.

#### Scenario: Initialize the V2 fixture
- **WHEN** the user chooses the V2 visual fixture
- **THEN** markers, weighted midpoint where available, pair links, quantiles and details start on, while violins/guides start off; weights are 0.25, quote label gap 6 px, and detail threshold/font size 70 px/second and 24 px
- **AND** controls cover weights 0.10-0.45 and quote label gaps 0-30 px
- **AND** the fixture includes earlier/later/same-time, out-of-span and deliberately non-nearest pairs, asymmetric uncertainty with distinct estimate/median, and Delta/IV/Vega signed-unit examples while all six workspace metrics remain available
- **AND** displayed sizes are not labeled executed volume and uncertainty is not labeled fitted model output.

#### Scenario: Open the visual fixture and inspect a pair
- **WHEN** the user opens the synthetic visual fixture, enables violins and zooms into a selected pair
- **THEN** the actual series show the mockup's brackets/diamonds, reference circles/estimate squares, solid selected link, translucent violin and median/50-percent/90-percent overlay
- **AND** overview numerical labels are hidden while close-up quote values, endpoint coordinates and quantiles appear at their own anchors.

#### Scenario: Exercise visual knobs without regeneration
- **WHEN** the user changes weights, toggles overlays/details, sets label gap to 0 and 30 px, or edits role RGB/alpha while a record is pinned
- **THEN** only the selected presentation changes and records, IDs, generation, selected profile, pin and current X/Y limits remain unchanged
- **AND** quote and analytics weight/gap controls do not change one another's geometry.

#### Scenario: Change metric and explicitly reset navigation
- **WHEN** the user switches between Delta, IV and Vega after zooming price and linked X
- **THEN** the selected metric's units and own Y policy update while linked X, price Y and record identity remain intact
- **WHEN** the user activates Reset view
- **THEN** the initial linked X and metric-appropriate independent Y ranges are restored without regenerating records or silently clearing the pin.

### Requirement: Synthetic Greek Candle Sensitivity Fixture

The demo SHALL offer an independently toggleable Greek candle overlay and
labeled synthetic inputs for comparing a candle-midpoint Greek with Greek
values evaluated at underlying candle open, high, low and close. It SHALL
explain that these are hypothetical host-supplied calculations.

#### Scenario: Compare a midpoint put delta with candle input sensitivity
- **WHEN** a user enables the Greek candle overlay in the synthetic fixture and zooms into a put-delta candle
- **THEN** the preferred midpoint estimate remains distinct and the literal candle shows the Greek at each underlying OHLC input with labeled units and endpoint roles
- **AND** a numerically lower Greek-at-underlying-high than Greek-at-underlying-low remains correctly labeled and is not sorted as if it were a probability range.
- **AND** the candle midpoint is shown as the quote-style filled diamond with its own label; when equal to the preferred estimate, the square and diamond remain distinguishable.

#### Scenario: Keep overlay presentation separate from fixture data
- **WHEN** a user toggles Greek candles or edits their RGBA settings while a record is pinned
- **THEN** fixture data, generation, selected profile, pin and navigation remain unchanged
- **AND** Greek candles, quantiles and violins are independently selectable modes; disabling one does not disable the others, and the walkthrough distinguishes the three displays.
- **AND** the controls window groups them under **Violin**, **Quantiles**, and **Greek candle**, each with its own toggle and style controls; shared analytics controls stay outside these groups.

### Requirement: Deterministic Fixture Playback and Walkthrough

Playback SHALL start paused, expose its boundary, and provide Play/Pause/Step/Reset.
Events or documented batches SHALL publish in reproducible receipt order. Leaving
the tab SHALL pause playback; repeated Play/Pause SHALL NOT duplicate producers.
The demo README SHALL document controls, exact-input inspection, tab isolation,
and single-chart save/rebind.

#### Scenario: Replay an asynchronous fixture
- **WHEN** a user steps through equal-time receipts, pauses, and resets with the same scenario and seed
- **THEN** the same event order, IDs, revisions and diagnostics are reproduced without minute coalescing
- **AND** tests can reproduce the sequence without wall-clock timing
- **AND** returning from another tab does not leave a duplicate or still-running synthetic producer.
