# analytics-series Specification

## Purpose

Render supplied scalar analytics, selected reference pairs, uncertainty summaries and Greek-valued candles with honest timing, independent axes and chart lifecycle integration, without performing financial calculations.

## Requirements

### Requirement: Unit-Aware Scalar Analytics

`PlotAnalyticsSeries` SHALL represent one scalar metric and an explicit convention
profile, including metric, units, normalization, sign/position convention and
applicable sensitivity basis. It SHALL support IV, delta, gamma, theta, vega and
rho without a separate renderer per metric. The series SHALL identify its
reported, calculated or other declared origin and SHALL NOT implicitly solve,
convert, normalize, take absolute values, or clip to a common range.

#### Scenario: Show signed put delta and high IV
- **WHEN** a host supplies signed put delta, per-contract vega, and IV above 100 percent
- **THEN** each retains its supplied units, magnitude, and sign
- **AND** no value is clipped or converted to a common 0-to-1 scale.

### Requirement: Explicit Comparison Eligibility and Difference Values

Compatible traces SHALL share a labeled scale per metric. Incompatible or
unmatched records SHALL remain inspectable but ineligible for comparison.
Difference traces SHALL identify the minuend, reference, matched IDs and units.
The renderer SHALL use supplied differences, not infer matches.

#### Scenario: Compare an unknown theta convention
- **WHEN** the broker's theta time basis is unknown
- **THEN** its raw value remains inspectable with that limitation
- **AND** no comparable theta difference is produced from it.

#### Scenario: Show a matched IV difference
- **WHEN** the host supplies 45 percent path IV and 40 percent reference IV in a matched 5-percentage-point difference record
- **THEN** the view labels the path, reference and percentage-point units
- **AND** a missing or failed comparison does not become a zero difference.

### Requirement: Analytics Missingness, Scale, and Interactions

Analytics rendering SHALL reuse scalar conventions for source/plot dates,
legend visibility, fitting, datum interactions, and validated Y1/Y2/Y3 on X1
(Y1 by default). Tooltips SHALL support host summaries for the original row.
Bulk replacement SHALL validate aligned values and statuses before mutation,
without cadence-based coalescing.

#### Scenario: Hide an analytics item on Y2
- **WHEN** an analytics item is hidden while a custom summary is open
- **THEN** the tooltip and hits no longer remain active and Y2 fitting excludes it
- **AND** changing the source/plot coordinates does not move its drawing to a different axis.

### Requirement: Complete Composite Analytics Legend

Each logical analytics series SHALL have one public legend identity covering its
owned visuals, annotations, tooltip and hits. Private annotation layers SHALL
have no independent entry or registration and SHALL follow owner visibility
without leaks. Hidden series SHALL contribute no fit or interactions; showing
SHALL retain component controls and native label gates. Rename, style, data and
projection updates SHALL preserve legend-hidden state.

#### Scenario: Hide a fully decorated comparison
- **WHEN** the user hides an analytics item with markers, inline references, links, guides, violins, quantiles, labels and an open tooltip at close-up zoom
- **THEN** all owned visuals disappear without an orphan label or visible-frame leak, the tooltip closes, datum delivery stops and fit excludes the item
- **AND** showing it again restores only enabled components, with annotations still non-fitting and natively gated.

#### Scenario: Hide an independently registered reference
- **WHEN** the user hides the native reference trace but leaves the estimate visible
- **THEN** that reference keeps its own legend identity, its data/labels and exposing comparison links disappear, and estimate/uncertainty components stay visible
- **AND** stored pairs and pinned exact input IDs remain unchanged without substitution.

#### Scenario: Update or remove a legend-hidden comparison
- **WHEN** a hidden comparison is renamed, restyled, bulk-updated or time-projected and then removed or replaced by chart restore
- **THEN** updates preserve its hidden state and removal/replacement deletes old private layers and bindings without stale labels or targets
- **AND** newly restored items use the existing visible-on-reopen policy rather than copying old legend state.

#### Scenario: Preserve econometric-style native hide and show
- **WHEN** the host changes inherited `show` or the user toggles the native analytics legend with numerical details enabled
- **THEN** either hidden control suppresses the complete series and private annotations, interactions and fit, and showing one does not override the other
- **AND** rebuilds retain native identity/visibility and behave like `PlotEconometricSeries` rather than resetting custom flags.

#### Scenario: Prevent stale hover after analytics hiding
- **WHEN** a hovered analytics item is hidden and its skipped target retains stale hover state
- **THEN** the shared drawn-hover condition closes the tooltip and the existing datum dispatcher rejects hidden targets
- **AND** removal or rebuild cleans old tooltip conditions and targets, with tooltip widgets outside the legend popup.

### Requirement: Native-Time Paired Analytics Visuals

Paired presentation SHALL distinguish reference circles from preferred estimate
squares using shape, labels and configurable colors at each endpoint's own time
and value. Optional solid links SHALL connect only host-selected eligible pairs,
not nearest-time records or successive estimates. Reference display, markers,
links and chronological guides SHALL be independently controllable.

#### Scenario: Preserve a non-nearest selected pair
- **WHEN** the host pairs an estimate at time 52 with a reference at 63 despite another estimate at 68 being closer to that reference
- **THEN** a solid link connects the selected (52, estimate) and (63, reference) coordinates
- **AND** earlier, later and same-time references are neither snapped to the estimate time nor rematched by the renderer.

#### Scenario: Disable only pair links
- **WHEN** the user disables selected-pair links while markers and uncertainty are enabled
- **THEN** reference circles, estimate squares and supplied uncertainty remain unchanged
- **AND** no link is interpreted as a simultaneous residual, execution or causal guarantee.

#### Scenario: Fit external references without fabricating datum identity
- **WHEN** a selected reference lies outside the estimate span
- **THEN** its visible data contributes its own coordinate extent to fit without clamping
- **AND** inline reference decorations do not masquerade as primary-scalar hits; independently registered reference traces and exact-ID inspection preserve source identity.

### Requirement: Supplied Analytics Uncertainty Overlays

The series SHALL accept optional host-supplied density profiles with declared
support and Q05/Q25/Q50/Q75/Q95 summaries in the metric's units. It SHALL offer
independent translucent symmetric violins at estimate times and quantile overlays
with thin 90-percent and thick 50-percent spines, five ticks and a contrasting
widest median tick. Preferred estimates SHALL remain distinct from medians;
the renderer SHALL NOT infer uncertainty.

#### Scenario: Show a skewed distribution with a different estimate
- **WHEN** the host supplies an asymmetric profile over Q01-Q99 and a preferred estimate different from Q50
- **THEN** the violin shows that supplied shape, the quantile spine/ticks show the supplied percentiles, and the estimate square remains at its own value
- **AND** the plotted support is not labeled as hard bounds or candle-derived uncertainty.

#### Scenario: Show optional uncertainty independently
- **WHEN** a row supplies only a density profile, only quantiles, or no uncertainty
- **THEN** the available overlay can render independently and missing uncertainty remains absent
- **AND** no distribution is calculated from candles, spread or a financial model.

### Requirement: Greek-Valued Candle Input Overlay

`PlotAnalyticsSeries` SHALL offer an optional, independently controllable
Greek-valued candle overlay from aligned host-supplied records. It SHALL draw
Greek values at underlying candle open, high, low and close as a literal candle
in the primary Greek metric's units. It SHALL NOT calculate Greeks or relabel
values as quantiles. The overlay SHALL default off and share the owning legend.

#### Scenario: Compare a midpoint-based Greek to underlying candle inputs
- **WHEN** a host supplies the Greek at underlying open, high, low and close and separately supplies the preferred estimate calculated at a candle midpoint
- **THEN** the body connects Greek-at-open and Greek-at-close, the wick connects Greek-at-high and Greek-at-low, and the preferred estimate remains a distinct marker
- **AND** the host's midpoint basis is not inferred by DearCyFi, and the overlay is not labeled as uncertainty or as a price candle.
- **AND** no model inputs, midpoint substitute or candle-derived uncertainty are inferred.

#### Scenario: Distinguish the candle midpoint from the preferred estimate and Q50
- **WHEN** the candle mode is enabled and a host supplies a Greek midpoint equal to the preferred primary estimate, while quantiles are also enabled
- **THEN** the candle midpoint is a filled diamond, using the quote-series pattern, and the preferred estimate retains its square; coincident values remain distinguishable and the diamond is drawn behind the square
- **AND** the midpoint label identifies `Greek at underlying midpoint`, its Greek value/unit and any supplied basis; it is not labeled Q50 or inferred from Greek OHLC values.
- **AND** the candle midpoint is optional and host-supplied, while the preferred estimate remains a separate marker.

#### Scenario: Keep an unavailable midpoint absent
- **WHEN** Greek candle OHLC is supplied but the host supplies no Greek midpoint
- **THEN** the candle still draws, but no midpoint diamond or midpoint label is fabricated from Greek OHLC or silently copied from the primary estimate
- **AND** the primary estimate marker and independently enabled quantile/violin modes retain their own meanings.

#### Scenario: Preserve signed endpoint meaning
- **WHEN** an underlying high produces a numerically lower signed put delta than the underlying low
- **THEN** each endpoint retains its `at underlying high` or `at underlying low` identity and the candle is ordered geometrically without swapping the supplied roles
- **AND** body direction/color, when shown, is based on Greek-at-close versus Greek-at-open, not on underlying price direction.

#### Scenario: Show only supplied Greek candle components
- **WHEN** one Greek endpoint is unavailable or open and close produce equal Greek values
- **THEN** unavailable values remain absent without fabricating extrema or a path, and equal open/close values produce a doji rather than an invented body
- **AND** an invalid aligned replacement fails before publication and leaves the prior overlay and interaction targets unchanged.

### Requirement: Greek Candle Overlay Detail and Independence

The Greek candle overlay SHALL reuse native zoom-gated non-fitting numerical
annotations and preserve the owning series' axis and projected time anchors.
It SHALL identify each Greek endpoint by its underlying input role and expose
independent RGBA roles for body, wick and detail. It SHALL NOT affect or
replace quantile/violin display.

#### Scenario: Inspect hypothetical Greek values at close-up
- **WHEN** a user zooms into an overlay with supplied Greek values and optional underlying input prices
- **THEN** labels identify `Greek at underlying open/high/low/close`, each Greek value and unit, and any supplied input price and candle interval
- **AND** the primary preferred estimate stays distinct and labels never call these values Q05/Q25/Q50/Q75/Q95.
- **AND** if a Greek midpoint is supplied, its diamond and label identify it at its own anchor without replacing the primary square or quantile median.

#### Scenario: Toggle or hide the Greek candle independently
- **WHEN** a user disables quantiles or violins, changes Greek candle visibility, or hides the analytics legend
- **THEN** the Greek candle remains independently controllable while enabled and disappears with its owning legend; quantiles/violins keep their own switches
- **AND** ordinary zoom, pan and resize preserve cached labels without label-related Python callbacks or fit/hit leakage.

#### Scenario: Project candle width without moving data
- **WHEN** a registered analytics item is collapsed and restored with a Greek candle overlay
- **THEN** candle width uses native time coordinates and an explicit interval or documented interval fallback
- **AND** source-time widths are not added directly to collapsed coordinates; data and endpoint roles remain unchanged.

#### Scenario: Select named analytics modes independently
- **WHEN** a host selects violin, quantile or Greek candle inputs, visibility and styles by named mode
- **THEN** the modes are independently selectable and combinable; existing `show_violins` and `show_quantiles` remain supported
- **AND** the Greek candle mode has its own switch and midpoint RGBA role; the midpoint belongs to that mode and enabling it does not enable or disable another mode.

### Requirement: Shared Uncertainty Density Scale

Profiles SHALL use unit-probability normalization over declared support and one
shared density-to-width scale per metric/convention group. The renderer SHALL
NOT use per-violin peak or sample-count scaling. Aligned support, densities and
quantile summaries SHALL validate before publication.

#### Scenario: Compare distributions without peak normalization
- **WHEN** two unit-probability profiles of different concentration share one metric and convention
- **THEN** their widths reflect one common density scale and are not independently stretched to equal maximum width
- **AND** hiding a component or panning does not change that normalization.

#### Scenario: Reject invalid uncertainty replacement atomically
- **WHEN** a replacement supplies misaligned profiles, unordered quantiles, invalid support or negative/non-finite densities
- **THEN** validation fails before publication and prior series data, children and interaction targets remain unchanged
- **AND** absent profiles or summaries do not fabricate zero uncertainty.

### Requirement: Independent Analytics Glyph Width

Analytics SHALL expose glyph weight independent of quotes. Violin/tick
half-widths SHALL use positive native interval-based time-coordinate widths,
with a documented nominal/explicit interval when needed and no pixel cap.
Point markers SHALL be pixel-capped and shrink when crowded. Width changes SHALL
NOT move quantile Y values or estimate/reference anchors.

#### Scenario: Widen uncertainty without moving values
- **WHEN** analytics glyph weight changes from 0.10 to 0.45 and X is subsequently zoomed in
- **THEN** violin bodies and quantile ticks widen in time coordinates and grow on screen with zoom while point markers retain their cap
- **AND** quote weight, Y values, pair endpoints and existing axis limits do not change as a side effect of the weight adjustment.

### Requirement: Dotted Chronological Analytics Guides

Optional chronological guides SHALL default off, use screen-pixel dotted
patterns and respect each trace's own order, missingness, discontinuities and
maximum gap. Guides SHALL be independently controllable and visually distinct
from solid selected-pair links.

#### Scenario: Draw chronological guides independently
- **WHEN** dotted guides are enabled while selected-pair links are disabled
- **THEN** guides connect only valid consecutive observations within each trace and never bridge a declared failure or gap
- **AND** enabling links later adds only the supplied selected-pair segments.

### Requirement: Shared Projection of Comparison Anchors

Registered projection SHALL apply the same time map to primary and secondary
reference/uncertainty anchors and restore all original source coordinates.
References SHALL NOT be clamped to the primary span, and source-time widths
SHALL NOT be added directly to collapsed coordinates.

#### Scenario: Project an asynchronous paired comparison
- **WHEN** a registered comparison is collapsed and restored with references outside its primary span
- **THEN** both endpoints and uncertainty source anchors use the shared time map during collapse and return to their own source coordinates on restore
- **AND** source-time widths are not added directly to collapsed coordinates.

### Requirement: Zoom-Gated Analytics Numerical Labels

Analytics SHALL offer configurable zoom-gated labels for displayed endpoint
identities, source times/values and Q05/Q25/Q50/Q75/Q95 values, using host
units/time formatting, fixed data anchors and pixel font/offset/leader sizes.
Labels SHALL track component/legend visibility, be clipped at plot boundaries,
and affect neither fit nor hit ownership. Pan/zoom alone SHALL NOT reformat or
rebuild unchanged labels.

#### Scenario: Inspect earlier and same-time references
- **WHEN** the user enables details and zooms into an earlier pair and a same-time pair
- **THEN** each label shows its actual endpoint time/value, with estimate text above, reference text below, earlier references facing left, and later/same-time references facing right
- **AND** quantile labels identify the correct pair and percentile independently of the preferred estimate.

#### Scenario: Return to overview with a pin
- **WHEN** the user pans, zooms Y, and returns below the X detail threshold
- **THEN** labels transform or become hidden without moving data, changing the pin, or changing fitted extents
- **AND** tooltips and existing datum interactions remain independent of detail-label visibility.

### Requirement: Native Callback-Free Analytics Annotations

Endpoint and quantile labels SHALL reuse the native annotation builder used by
quotes: non-fitting `DrawInPlot`, zoom and point-bounds `DrawingClip` layers,
then fixed-pixel `DrawingScale`. Ordinary zoom, pan, linked-axis updates and
resize SHALL NOT invoke label-related Python callbacks or rebuild labels. The
private layer SHALL follow the owning series' axes, visibility and lifecycle,
with no independent legend entry or registration.

#### Scenario: Navigate endpoint and quantile detail natively
- **WHEN** the user crosses the detail threshold, pans anchors offscreen, zooms Y, changes the linked X range and resizes the plot without changing inputs or styles
- **THEN** native clips gate/cull labels before pixel scaling, preserving endpoint/quantile anchors and fixed-pixel text/leader offsets
- **AND** label item identities/content remain unchanged and label-related callback, formatting and rebuild counters remain zero.

#### Scenario: Preserve fit and hidden-source ownership
- **WHEN** the user fits an annotated comparison, hides its owner or reference source, and replaces or removes the series
- **THEN** annotations contribute no fit, data retains normal fit, and hidden-owner/source labels never leak
- **AND** lifecycle changes synchronize or delete the private layer without per-frame visibility polling or stale children.

### Requirement: Explicit Analytics Color and Transparency Controls

Analytics SHALL expose independent role RGBA settings and explicit pixel
stroke/marker/annotation sizes without requiring private primitives. Styling
SHALL NOT change values, conventions, matching, density normalization, row
identity, navigation or pin. The initial fixture SHALL retain blue references,
amber estimates and translucent violins without imposing a library background.

#### Scenario: Configure every visual color role
- **WHEN** the host configures analytics colors
- **THEN** estimate/reference fill and outline, pair links, each guide, violin fill and outline, outer/inner quantile spines and ticks, median, annotation text/leader and optional background each expose independent RGBA settings.

#### Scenario: Change uncertainty opacity independently
- **WHEN** the user changes violin fill alpha, outline color and median color
- **THEN** each selected role changes without changing pair links, point colors, supplied quantiles or axis limits
- **AND** alpha zero does not classify the underlying result or uncertainty as absent.

### Requirement: Analytics Display Gaps and Diagnostics

Analytics series SHALL support disconnected observations and connections bounded
by explicit discontinuities or a maximum gap. Missing, failed, ineligible and
low-vega states SHALL remain distinguishable in inspection. Unavailable values
SHALL break lines, not become zero.

#### Scenario: Preserve a failed solve between valid results
- **WHEN** a failed solve lies between valid values and the host enables connections
- **THEN** the trace breaks and the failure remains inspectable
- **AND** connecting the valid points on either side is not used to imply a calculation.
