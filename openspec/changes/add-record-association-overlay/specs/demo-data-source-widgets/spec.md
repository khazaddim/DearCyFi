## ADDED Requirements

### Requirement: Reviewed Association Controls and Styling

The view SHALL have a chart button opening a separate controls/information window.
Controls SHALL expose independent curve policies, manual bend/bias and straight
links, timing settings and hollow/filled bodies, preserving settings/navigation
on reopen. Source candles SHALL use configurable green/up and red/down colors,
independent of group colors. Point sizes SHALL be small, configurable and
screen-space.

#### Scenario: Customize and reopen the controls window
- **WHEN** the user changes either adaptive bend or outward routing, manual signed bend/bias, body fill or timing width/opacity/band/guide visibility and closes/reopens the window
- **THEN** the selected settings remain available and the chart reflects them without resetting navigation or changing source records
- **AND** both curve policies off restores manual bending; hollow/filled switching retains directional candle outlines and wicks.

#### Scenario: Inspect realistic minute timing windows
- **WHEN** the synthetic receipt-coordinate example is displayed
- **THEN** it shows minute-aligned host centers with configurable outer bands exemplified by +/-5 seconds and lighter +/-2-second policy references, with short dashed guides
- **AND** selected receipts may lie outside the inner policy window; these decorations do not move records or infer matching, broker valuation or eligibility.

### Requirement: Source-Aligned Greek Candle Comparison

The fixture SHALL demonstrate supplied projected delta OHLC alongside its source
option candle and underlying candle, with explicitly declared association edges.
The host SHALL supply the derived candle's source-aligned X and interval and
retain later calculation time as metadata. Broker-reported scalar analytics SHALL
remain distinct at their own supplied coordinates. No pricing model or analytics
renderer pair link SHALL be required to display these associations.

#### Scenario: Compare price candles, calculated delta and broker delta
- **WHEN** the view renders the supplied delta candle scenario
- **THEN** it shares its option candle's X and source interval while the underlying candle and broker delta retain their original supplied coordinates
- **AND** metadata distinguishes the supplied calculated scenario from broker-reported analytics; only declared association edges connect them, with internal analytics pair links independently disabled.


### Requirement: Opt-In Three-Axis Record Association View

The desktop demo SHALL offer a portable offline synthetic association view using
the actual chart overlay and existing series: one plot with option premium on
Y1, SPY on Y2 and selected Greek/IV on Y3, independently labeled and scaled.
It SHALL preserve original sampling/coordinates and existing chart, pane and
notebook defaults, and explain missing capability without blocking other charts.

#### Scenario: Open the association view offline
- **WHEN** the user opens the view on a compatible native build without external data, private captures, providers, credentials or a pricing model
- **THEN** actual quote, candle and analytics series show surrounding observations and a visible meta-series containing multiple groups on three independently scaled Y axes
- **AND** no Native/Matched remapping, Y normalization or default-layout change is introduced elsewhere.

#### Scenario: Open the demo on an older build
- **WHEN** the native link capability is unavailable
- **THEN** the association view explains why its overlay cannot be enabled
- **AND** ordinary demo charts and datum clicks remain usable without a substitute connector.

### Requirement: Exact Group Selection and Ambiguous Membership

The view SHALL display all groups in a visible meta-series, with optional
single-group inspection, direct group-ID selection and Clear using
`on_datum_click` and current bindings. Multiple membership SHALL offer a choice;
coincident records SHALL be exact-ID selectable without offsets. The inspector
SHALL expose identity, roles, timing, revisions, status and host meaning.
Links SHALL mean selected together, not simultaneity, broker valuation or finality.

#### Scenario: Click a member of two groups
- **WHEN** the clicked exact record belongs to both a quote/candle and a revision group
- **THEN** the view offers both group IDs and waits for the user's group choice
- **AND** direct selection can activate either group without changing data or navigation.

#### Scenario: Select coincident revision records and clear
- **WHEN** early and late candle records share a rendered point or the user clears the active group
- **THEN** each revision remains inspectable by its exact ID and Clear removes only inspection emphasis, not published associations
- **AND** neither coincidence nor Clear moves glyphs, drops records or hides unrelated observations.

#### Scenario: Hide all associations without hiding their sources
- **WHEN** a visible meta-series contains several groups and the user hides it via its legend
- **THEN** all its edges, highlights and own markers disappear together while surrounding quote/candle/analytics sources remain visible
- **AND** showing it again restores all its published groups without changing their exact identities or data.

### Requirement: Overlap-Aware Tooltip and Datum Inspection

The association view SHALL expose overlapping source records through hover and
click inspection, including same-interval candle revisions with distinct or
identical payloads. Tooltips SHALL disclose multiplicity; clicks SHALL offer
exact record-ID choices with values, receipt/revision metadata and group
candidates. Candidate discovery SHALL preserve current bindings, source
visibility and normal datum/tool ownership without offsets or inferred identity.

#### Scenario: Hover early, late and repeated candle revisions
- **WHEN** the user hovers a visible candle body or wick in an interval containing multiple published revisions
- **THEN** the tooltip reports the interval's record count and lists their exact IDs, source interval, receipt times, revision metadata and raw values
- **AND** the directly hit record is distinguished from other same-interval candidates; an identical-payload repeat remains a separate record rather than being deduplicated.

#### Scenario: Identify quote and analytics glyphs and cross-axis overlap
- **WHEN** the user hovers a quote stroke, scalar/midpoint point or candle body/wick, including geometrically overlapping records from different Y axes
- **THEN** the tooltip identifies all directly hit records with exact IDs, type, source series/axis, raw values, source/receipt/calculation metadata, group membership and declared neighbors
- **AND** other same-source interval revisions are labeled separately; unassociated surrounding records remain inspectable and geometry alone neither establishes identity nor chooses a group.

#### Scenario: Click an exactly coincident candle
- **WHEN** a datum click hits one of two coincident candle revisions with distinct record IDs
- **THEN** the host resolves the existing positional datum-click payload against the current binding and offers the interval's exact record candidates in the inspector
- **AND** it does not silently choose the first, latest or nearest revision; choosing a record shows its own data and group candidates, with a separate group choice when membership is ambiguous.

#### Scenario: Distinguish interval revisions from geometric overlap
- **WHEN** records share a rendered location or interval time
- **THEN** candidate entries retain their series IDs and record IDs and distinguish same-source interval revisions from other geometrically overlapping records
- **AND** shared timestamps, projected coordinates or equal values do not establish identity or association membership, and glyphs remain at their original coordinates.

#### Scenario: Hide, replace or reorder hovered and inspected data
- **WHEN** the source is legend-hidden, its axis is disabled, or its binding is invalidated by replacement or reorder
- **THEN** its tooltip is closed and pending candidate choices cannot select replacement rows through old IDs
- **AND** inspection reports unavailable or stale records without revealing hidden data, changing navigation or intercepting drawing-tool gestures.

### Requirement: Synthetic Asynchronous and Revision Association Cases

The fixture SHALL supply quote/candle and revision groups, nearby unused records,
same-interval early/late revisions, changed-then-repeat records, missing early
records and Greek glyph/midpoint members. Quote receipts and candle intervals
SHALL remain distinct. Close/payload changes, IDs and receipts SHALL NOT be
conflated; study rules are host examples, not matching or broker valuation.
Separate groups SHALL include host valuation markers and named values/units,
including missing data.

#### Scenario: Switch quote/candle and revision groups
- **WHEN** the user switches groups for the same minute
- **THEN** the exact supplied quotes/revisions and declared edges are highlighted while other records remain visible
- **AND** an identical-payload repeat has a distinct inspectable ID, a missing early record stays missing, and no glyph is offset to separate revisions.

#### Scenario: Inspect own timing and values
- **WHEN** the user inspects two groups with distinct host-supplied valuation times and own numerical data
- **THEN** the inspector shows their separate timing and data, without treating either as broker valuation evidence or moving the sources
- **AND** missing own values are distinguished from zero.

#### Scenario: Explain the study-shaped timing policy
- **WHEN** the user inspects the fixture's supplied selection metadata
- **THEN** it distinguishes the option window ending at `t` from the SPY window ending at the selected option receipt, and identifies the exact preceding candle interval
- **AND** early candles may still be forming, retrospective grace is labeled a study rule rather than finality, and unknown broker valuation times remain unknown.

### Requirement: Native Association Interaction Walkthrough

The demo SHALL demonstrate exact selection, independent Y2/Y3, X/resize,
source/mode/axis availability and stale bindings. A separate collapse-enabled
fixture SHALL contain a real gap without relaxing elapsed-time-only policy.
It SHALL verify native first-frame attachment, unchanged fit/source times and
passive datum/tool interaction; save/open SHALL preserve own data and whole-series
visibility without restoring active inspection.

#### Scenario: Exercise transforms and availability
- **WHEN** the user independently pans/zooms Y2 and Y3, navigates X, resizes and hides a source or disables a requested Greek candle component
- **THEN** link endpoints remain attached under transforms and only unavailable members/incident edges disappear
- **AND** chart fit, source times, normal datum clicks and drawing-tool gestures remain unaffected.

#### Scenario: Collapse a real gap and replace records
- **WHEN** the separate gap fixture collapses/restores time and a participating dataset is then replaced or reordered
- **THEN** links follow final plotted coordinates through projection without changing source times
- **AND** old bindings cannot attach to replacement rows until explicitly rebound, even at identical timestamps.

#### Scenario: Reopen a hidden or shown meta-series
- **WHEN** the user saves a chart with a hidden or shown meta-series and reopens it
- **THEN** its data, public references and explicit visibility are restored without restoring inspection emphasis
- **AND** public bindings are revalidated or diagnosed; ordinary source series retain their existing visible-on-reopen behavior.
