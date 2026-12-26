## ADDED Requirements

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

The tab SHALL provide seed, scenario, contract/session, time basis and comparison
profile selection. The fixtures SHALL reproduce the same records, IDs, order and
relationships for the same configuration. Presentation-only controls SHALL NOT
regenerate records.

#### Scenario: Exercise fixture cases and display options
- **WHEN** the user selects a fixture scenario
- **THEN** the tab offers baseline, asynchronous receipts/revisions, gaps/quote quality, dense/equal-time events, units/scales, exact-input provenance, and lifecycle/replacement cases
- **AND** source, quote component, marker, tooltip, metric, step and hold-limit controls change display without regenerating data
- **AND** configuration, diagnostic counts and pin/Clear/Reveal controls remain visible.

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
