# quote-series Specification

## Purpose

Render timestamped bid/ask quotes and supplied displayed sizes with explicit quality, gap, midpoint, annotation and interaction semantics while preserving source coordinates and chart lifecycle behavior.

## Requirements

### Requirement: Composite Top-of-Book Observations

`PlotQuoteSeries` SHALL default to discrete bid/ask observations using inward
brackets and a smaller filled diamond for eligible arithmetic midpoint. The host
SHALL configure bid, ask, midpoint and optional spread band independently for
underlying and option quotes. All visuals, annotations and interactions SHALL
share one legend identity. Neither mode SHALL imply execution prices or depth.

#### Scenario: Inspect two-sided quotes
- **WHEN** a quote has an eligible bid of 1.00 and ask of 1.20
- **THEN** its midpoint is 1.10 and the available quote components identify one input row
- **AND** one legend toggle controls the entire quote item.
- **AND** lower bid legs face up, upper ask legs face down, and each bracket is anchored at its own timestamp/price; separation shows instantaneous spread, not a holding interval.

### Requirement: Optional Displayed-Size-Weighted Midpoint

The series SHALL accept aligned optional displayed sizes and independent
weighted-midpoint visibility. Eligible two-sided prices and finite nonnegative
sizes with positive total SHALL yield
`(ask * bid_size + bid * ask_size) / (bid_size + ask_size)`, drawn at the quote
time as a larger hollow diamond behind the arithmetic midpoint. Sizes and
weighted prices SHALL NOT imply execution or calculation eligibility.

#### Scenario: Equal and unequal displayed sizes
- **WHEN** bid is 2 and ask is 4 with sizes (1, 1), (3, 1), and (1, 3)
- **THEN** weighted values are respectively 3, 3.5, and 2.5 at the quote timestamp
- **AND** equal sizes leave both the hollow outline and smaller filled midpoint distinguishable at the same center.

#### Scenario: Missing and zero sizes
- **WHEN** either size is missing, negative or non-finite, or both sizes are zero
- **THEN** no weighted midpoint is drawn or labeled and valid bid/ask/arithmetic midpoint components remain available
- **AND** one zero size with a positive opposite size remains valid and yields the corresponding bid or ask endpoint.

### Requirement: Density-Aware Quote Glyph Weight

The series SHALL expose independent dimensionless quote glyph weight and positive
screen-pixel glyph/stroke sizes. Glyphs SHALL shrink proportionally to a
half-width budget based on positive native timestamp spacing and weight, without
exceeding their configured pixel footprint. Width changes SHALL NOT alter data,
hold limits, other series' weights or navigation.

#### Scenario: Adjust crowded quote glyphs
- **WHEN** the user zooms out and increases quote glyph weight from 0.10 to 0.45
- **THEN** the brackets and both diamonds grow together within their pixel cap
- **AND** their data anchors, the analytics glyph width and all current axis limits stay unchanged.

#### Scenario: Determine width without positive timestamp spacing
- **WHEN** inputs are empty, isolated or all equal-time
- **THEN** width uses a documented positive nominal interval or explicit interval override rather than a zero interval
- **AND** equal-time rows retain their original order and identity.

### Requirement: Zoom-Gated Quote Numerical Labels

The series SHALL offer optional zoom-gated bid/ask/midpoint/weighted labels with
actual values and units, fixed data anchors, pixel offsets, configurable font
size and nonnegative glyph-edge-to-leader gap separate from leader length and
text spacing. Labels SHALL follow component availability/visibility and
contribute neither axis fit nor independent datum hits; they SHALL NOT be a
corner readout.

#### Scenario: Inspect coincident midpoint labels
- **WHEN** the user zooms into an equal-size quote with detail labels enabled
- **THEN** bid, ask and both derived prices are labeled at their true anchors, with midpoint text left and weighted text right
- **AND** disabling the weighted component removes only its diamond and label.

#### Scenario: Adjust spacing without moving data
- **WHEN** the user sets quote label gap to 0, 30 and 6 pixels
- **THEN** only the glyph-edge-to-leader spacing changes, not leader length, prices, timestamps, analytics labels or axis ranges
- **AND** zooming back to overview hides numerical labels without changing the record or pin.

#### Scenario: Pan and hide numerical quote detail
- **WHEN** the user pans a close-up to the plot boundary and then hides the quote legend item
- **THEN** labels are clipped at the boundary and disappear with the hidden series
- **AND** ordinary pan/zoom changes visibility/transforms without rebuilding unchanged label content or changing fit and hits.

### Requirement: Native Callback-Free Quote Annotations

Quote labels SHALL use the mockup's native non-fitting `DrawInPlot`, zoom
`DrawingClip`, point-bounds `DrawingClip` and fixed-pixel `DrawingScale` chain.
Ordinary zoom, pan, linked-axis updates and resize SHALL NOT invoke Python
callbacks to gate, cull, position, format or rebuild labels. The private annotation
layer SHALL follow the owning series' axes, visibility and lifecycle without an
independent legend entry or registration.

#### Scenario: Navigate across the native detail threshold
- **WHEN** a built quote series is zoomed below, exactly at and above its detail threshold, panned offscreen and resized without changing data or styles
- **THEN** native clipping hides labels at/below the threshold and at offscreen anchors, and native scaling keeps visible text/leader offsets in fixed pixels
- **AND** the same label items/content persist and label-related callback, formatting and rebuild counters remain zero throughout navigation.

#### Scenario: Fit and hide a natively annotated quote
- **WHEN** the user fits the chart, hides the quote legend item and then updates or removes the series
- **THEN** only data glyphs/finite anchors affect fit, the private annotation layer never leaks labels from a hidden owner, and hidden state survives update
- **AND** removal deletes the private layer and its children without leaving an independent plot registration.

#### Scenario: Cull an anchor without clipping its text to a point
- **WHEN** the native point-bounds clip uses `pmin=anchor` and `pmax=anchor`
- **THEN** `clip_rendering=False` culls the offscreen label group without defining a zero-area GPU text clip
- **AND** the outer clip precedes `DrawingScale(origin=anchor, no_parent_scaling=True, no_global_scaling=True)` and text/leader sizes use negative pixel values.

### Requirement: Explicit Quote Color and Transparency Controls

The series SHALL expose explicit RGBA colors for bid, ask, arithmetic midpoint,
weighted midpoint, optional spread band, and annotation text, leaders and optional
background. Stroke and fill roles SHALL be configurable without reaching into
private primitives. RGB and alpha changes SHALL be presentation-only and SHALL
NOT alter data, eligibility, row identity, navigation or the pin. Shape and
labels SHALL distinguish quote roles beyond color alone.

#### Scenario: Restyle a pinned quote
- **WHEN** the user changes bid color, weighted outline alpha and band transparency while a quote is pinned
- **THEN** the relevant visuals change independently and the pin, data and axis limits remain unchanged
- **AND** zero alpha does not delete the observation or turn it into missing data.

### Requirement: Quote Quality and Bounded State Display

The series SHALL preserve raw sides, receipts and quality distinctions, even
when no normal spread can be drawn. It SHALL NOT fill or reorder sides or infer
calculation eligibility from visual eligibility.

#### Scenario: Observe a missing ask and a crossed quote
- **WHEN** an observation has no ask or has an ask below the bid
- **THEN** no normal two-sided band or midpoint is presented for it
- **AND** its original sides and quality reason remain available to inspection.

#### Scenario: Observe locked and zero-bid quotes
- **WHEN** a quote is locked or has a zero bid
- **THEN** the raw values remain unchanged
- **AND** a displayable value does not by itself qualify the row for an IV solve.

### Requirement: Bounded Quote Steps

Stepped display SHALL require a finite positive source-time hold limit and stop
at the earliest of the next event, a break, an invalidating update, or that
limit. A carried step does not imply fresh data.

#### Scenario: Hold expires during a capture gap
- **WHEN** the next event occurs later than the configured visual hold limit
- **THEN** the step stops at the limit and the unsupported interval remains blank
- **AND** the drawing does not create a new record or establish freshness.

### Requirement: Quote Axes, Fitting, and Tooltip Lifecycle

Quote drawing and interaction SHALL use X1 and a validated Y1/Y2/Y3 assignment
(Y1 by default), with explicit pixel styles. Legend hiding SHALL suppress
drawing, fitting and interaction, including hover. Tooltip customization SHALL
use original rows without private primitives or serialized formatters.

#### Scenario: Hide a hovered series and update it
- **WHEN** a hovered quote item is hidden via the legend, renamed, and updated
- **THEN** its tooltip closes, no datum hits are delivered, and fitting excludes it
- **AND** the item remains hidden after the update.

#### Scenario: Draw an isolated value on a secondary axis
- **WHEN** a finite observation is isolated by missing values on Y3
- **THEN** its enabled components, hits and fit extent use Y3
- **AND** empty and all-missing series contribute no extent.

#### Scenario: Toggle every quote component as one legend item
- **WHEN** a quote has bid/ask, both midpoint diamonds, band/steps, detail labels and an active tooltip and its legend entry is hidden
- **THEN** every enabled visual including the private annotation layer disappears, the tooltip closes, hits stop and fit excludes the quote
- **AND** the private annotation layer has no separate legend entry or registration and leaks no visible frame after hiding.
- **WHEN** the user shows the item again
- **THEN** only components enabled by their own controls return and labels still obey native zoom/anchor clipping without contributing fit.

#### Scenario: Preserve econometric-style native hide and show
- **WHEN** the host changes inherited `show` or the user toggles the native legend while quote details are enabled
- **THEN** the quote behaves like `PlotEconometricSeries`: either hidden control suppresses all drawing, labels, hits and fit, and showing one does not override the other
- **AND** rename, validated rebuild, style and projected-date updates preserve both visibility controls without a parallel custom visibility state.

#### Scenario: Close stale hidden quote hover
- **WHEN** a hovered quote is hidden while its skipped hit region retains stale hover state
- **THEN** the shared drawn-hover tooltip condition closes the tooltip and the existing datum dispatcher delivers no hidden-row event
- **AND** showing the series restores eligible interaction without stale tooltip/target bindings.

#### Scenario: Reject conflicting axis assignments
- **WHEN** a caller supplies an invalid Y axis or a conflicting `axes` option
- **THEN** validation fails before construction or mutation.

### Requirement: Atomic Irregular Quote Replacement

Quote series SHALL validate aligned inputs before publication and retain every
event and original row index in deterministic order at equal coordinates. They
SHALL NOT coalesce events by cadence. Chart projection SHALL leave source rows
intact and use the same map for any drawn step endpoints.

#### Scenario: Replace same-minute events
- **WHEN** a valid bulk update supplies multiple records in one minute, including two identical plotted X coordinates
- **THEN** no row is coalesced and each original identity can be resolved
- **AND** a subsequent invalid update leaves data, presentation, and current interaction targets unchanged.

#### Scenario: Project a bounded quote step
- **WHEN** a registered quote series is projected into collapsed time
- **THEN** the same time map projects its observations and step endpoints without changing its source rows.
