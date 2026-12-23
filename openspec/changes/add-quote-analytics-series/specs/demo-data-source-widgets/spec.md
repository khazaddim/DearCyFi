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
