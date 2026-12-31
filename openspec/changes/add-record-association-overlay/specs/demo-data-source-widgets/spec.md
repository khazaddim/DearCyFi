## ADDED Requirements

### Requirement: Opt-In Three-Axis Record Association View

The desktop demo SHALL offer a portable offline synthetic association view using
the actual chart overlay and existing series: one plot with option premium on
Y1, SPY on Y2 and selected Greek/IV on Y3, independently labeled and scaled.
It SHALL preserve original sampling/coordinates and existing chart, pane and
notebook defaults, and explain missing capability without blocking other charts.

#### Scenario: Open the association view offline
- **WHEN** the user opens the view on a compatible native build without external data, private captures, providers, credentials or a pricing model
- **THEN** actual quote, candle and analytics series show surrounding observations with one selected group on three independently scaled Y axes
- **AND** no Native/Matched remapping, Y normalization or default-layout change is introduced elsewhere.

#### Scenario: Open the demo on an older build
- **WHEN** the native link capability is unavailable
- **THEN** the association view explains why its overlay cannot be enabled
- **AND** ordinary demo charts and datum clicks remain usable without a substitute connector.

### Requirement: Exact Group Selection and Ambiguous Membership

The view SHALL show one active group, direct group-ID selection and Clear, using
`on_datum_click` with current bindings. Multiple membership SHALL offer a choice,
not guess; coincident records SHALL remain exact-ID selectable without offsets.
The inspector SHALL expose member identity, roles, timing, revisions, status and
host-declared meaning. Links SHALL mean selected together, not simultaneity,
broker valuation evidence or finality.

#### Scenario: Click a member of two groups
- **WHEN** the clicked exact record belongs to both a quote/candle and a revision group
- **THEN** the view offers both group IDs and waits for the user's group choice
- **AND** direct selection can activate either group without changing data or navigation.

#### Scenario: Select coincident revision records and clear
- **WHEN** early and late candle records share a rendered point or the user clears the active group
- **THEN** each revision remains inspectable by its exact ID and Clear removes only association decorations
- **AND** neither coincidence nor Clear moves glyphs, drops records or hides unrelated observations.

### Requirement: Synthetic Asynchronous and Revision Association Cases

The fixture SHALL supply preselected quote/candle and revision groups, nearby
unused records, same-interval early/late revisions, changed-then-repeat records,
missing early records and Greek glyph/midpoint members. Quote receipts and candle
interval coordinates SHALL remain distinct. Close/payload changes, IDs and new
receipts SHALL NOT be conflated; study rules SHALL remain host examples, not
automatic matching or broker valuation evidence.

#### Scenario: Switch quote/candle and revision groups
- **WHEN** the user switches groups for the same minute
- **THEN** the exact supplied quotes/revisions and declared edges are highlighted while other records remain visible
- **AND** an identical-payload repeat has a distinct inspectable ID, a missing early record stays missing, and no glyph is offset to separate revisions.

#### Scenario: Explain the study-shaped timing policy
- **WHEN** the user inspects the fixture's supplied selection metadata
- **THEN** it distinguishes the option window ending at `t` from the SPY window ending at the selected option receipt, and identifies the exact preceding candle interval
- **AND** early candles may still be forming, retrospective grace is labeled a study rule rather than finality, and unknown broker valuation times remain unknown.

### Requirement: Native Association Interaction Walkthrough

The demo SHALL provide a rendered walkthrough of exact selection, independent
Y2/Y3 gestures, X navigation/resize, source/mode/axis availability and stale
bindings. A separate collapse-enabled fixture SHALL contain a real gap for
collapse/restore verification without relaxing the existing elapsed-time-only
workspace policy. The walkthrough SHALL verify first-frame native attachment,
unchanged fit/source times and passive datum/tool interactions.

#### Scenario: Exercise transforms and availability
- **WHEN** the user independently pans/zooms Y2 and Y3, navigates X, resizes and hides a source or disables a requested Greek candle component
- **THEN** link endpoints remain attached under transforms and only unavailable members/incident edges disappear
- **AND** chart fit, source times, normal datum clicks and drawing-tool gestures remain unaffected.

#### Scenario: Collapse a real gap and replace records
- **WHEN** the separate gap fixture collapses/restores time and a participating dataset is then replaced or reordered
- **THEN** links follow final plotted coordinates through projection without changing source times
- **AND** old bindings cannot attach to replacement rows until explicitly rebound, even at identical timestamps.
