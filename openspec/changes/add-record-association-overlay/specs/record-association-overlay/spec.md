## ADDED Requirements

### Requirement: Customizable Native Association Curves

Association edges SHALL support independently optional adaptive bend and outward
routing, manual signed bend, bias and straight links per meta-series. Toggling
policies SHALL preserve manual settings. Native drawing SHALL project endpoints
and eligible axis-bound group references in the current frame without Python
connector work on navigation. Style changes SHALL preserve source coordinates,
record bindings, group membership and declared edges.

#### Scenario: Compare all curve policies
- **WHEN** the host switches either adaptive bend or outward routing on or off, including all four combinations
- **THEN** the selected native policy applies without resetting manual bend/bias settings or source identity
- **AND** both off restores manual signed bending, while zero bend renders straight links.

### Requirement: Buffered Non-Fitting Timing Decoration

Timing bands and guides SHALL expose width, opacity and visibility controls and
MAY use finite expansion-only buffered drawing bounds. Covered zoom ranges SHALL
NOT shrink or recenter those bounds. Decoration SHALL NOT contribute to axis
fitting or capture source datum/tool gestures. A sufficiently large jump beyond
coverage MAY expose a decoration edge for one frame; this exception SHALL NOT
apply to native association endpoint attachment or curve shaping.

#### Scenario: Navigate inside and beyond the decoration buffer
- **WHEN** the user zooms back into covered ranges or navigates beyond the accumulated buffer
- **THEN** covered ranges reuse their bounds and uncovered ranges expand them without shrinking existing coverage
- **AND** fitting excludes decoration and native links remain attached in the current frame.

### Requirement: Hollow and Filled Bodies Across Candle Renderers

Every DearCyFi candle renderer, including price/option and analytics Greek candles,
SHALL support hollow and filled bodies regardless of association activation.
Both modes SHALL preserve data, directional outlines/wicks, fitting, bindings and
interactions. Existing callers SHALL retain current defaults. The choice SHALL
be exposed through creation/style APIs, chart factories and supported snapshots.

#### Scenario: Toggle ordinary and Greek candle bodies
- **WHEN** the host switches any candle-rendering series between hollow and filled modes
- **THEN** its bodies change fill while source data, directional outlines/wicks, axis fit and interaction remain unchanged
- **AND** ordinary charts support the same choice without enabling associations.
- **AND** OHLC, source times, axis assignment, record identity and tooltip/datum/legend behavior remain unchanged; doji and missing-value semantics are preserved, and fill-only updates do not invalidate exact-record bindings.

#### Scenario: Retain body styling through updates and restore
- **WHEN** a series is refreshed, its projection changes, or a supported chart snapshot is restored
- **THEN** its selected body-fill style is retained
- **AND** snapshots without the new optional style field retain the existing renderer default.


### Requirement: Chart-Owned Host-Defined Association Meta-Series

DearCyFi SHALL register data-bearing association meta-series for host-defined
lists of dictionaries. Each SHALL have a stable ID, label, style and visibility.
Groups SHALL have stable IDs, named `(series_id, record_id, anchor_role)` members
and optional declared edges. Many groups SHALL display together; optional
inspection SHALL emphasize at most one without gating others. Missing edges
SHALL mean highlight-only; association SHALL mean selected together, not
simultaneous or causal.

#### Scenario: Activate a heterogeneous group
- **WHEN** the host activates a group containing exact option/underlying quotes, candle revisions and an analytic output
- **THEN** its declared members are emphasized and only its declared edges connect them, without hiding other published groups
- **AND** the full surrounding dataset, original coordinates and independently scaled values remain unchanged.

#### Scenario: Select a highlight-only or empty group
- **WHEN** the host supplies no edges or activates an empty group
- **THEN** no connections are fabricated and an empty group draws nothing
- **AND** clearing inspection emphasis is idempotent and preserves group definitions, record bindings and visibility.

#### Scenario: Preserve host responsibility and chart ownership
- **WHEN** a host supplies associations or clears the active group
- **THEN** matching, valuation and input-versus-comparison meaning remain host responsibilities
- **AND** the meta-series has its own chart registration but creates no drawing-history entry and does not change source data or navigation.

### Requirement: Whole Meta-Series Visibility and Own Data

One legend entry and `show` SHALL control the whole meta-series without changing
sources or navigation. Groups MAY carry host-supplied valuation times, marker
axes/values and numeric data with descriptive unit labels. Missing values SHALL
stay missing; malformed data or unsupported axes SHALL fail atomically. Units
SHALL NOT be financially interpreted; broker valuation SHALL NOT be inferred.

#### Scenario: Hide and show a meta-series with many groups
- **WHEN** a meta-series containing multiple groups is hidden through its legend or `show` and then shown again
- **THEN** all of its associations and own markers disappear and return together
- **AND** source series, selection data, identities and chart navigation remain unchanged.

#### Scenario: Carry independent valuation and numerical data
- **WHEN** a host publishes groups with distinct valuation-time markers and named values/units, including one missing value
- **THEN** each group retains its own supplied time/data and the missing value is not converted to zero
- **AND** the chart neither infers the broker's valuation time nor moves source observations to the marker.

#### Scenario: Preserve descriptive unit labels without interpretation
- **WHEN** a host supplies optional unit labels for its numeric fields
- **THEN** labels are accepted as non-empty strings whose mapping keys name supplied fields, without a unit allowlist or dimensional checks
- **AND** missing units stay unspecified and links use resolved numerical coordinates and assigned axes without unit conversion or normalization.

#### Scenario: Keep meta-series independent
- **WHEN** a chart has multiple meta-series and the host hides one
- **THEN** only that meta-series and its own markers disappear
- **AND** the other meta-series and the source series retain their own visibility and data.

### Requirement: Exact Published Record Bindings

The chart SHALL bind ordered host record IDs to exact current registered-series
rows using dataset/generation, registered-object identity and data revision.
Publication SHALL validate scoped ID uniqueness, lengths, identity and edges
atomically. Unbound references SHALL remain diagnosable. Equal timestamps,
values, array length and screen proximity SHALL NOT establish identity.

#### Scenario: Select an exact record beside a nearer observation
- **WHEN** a group names a quote with a nearby unused quote and a candle revision sharing another revision's timestamp
- **THEN** the named IDs resolve to their bound rows without nearest-time/value/pixel substitution
- **AND** identical coordinates retain distinct inspectable identities.

#### Scenario: Reject malformed publication atomically
- **WHEN** a host publishes duplicate row IDs within one series binding, mismatched binding length, duplicate group IDs, duplicate member IDs within a group, a mismatched dataset/generation or an edge naming an undefined member
- **THEN** the operation fails clearly before replacing the prior valid definition or binding state
- **AND** currently valid data, selection and navigation remain unchanged.

#### Scenario: Retain a missing record in a valid group definition
- **WHEN** a well-formed group references a record that is not in its current series binding
- **THEN** the host can inspect that member and its unresolved status
- **AND** no unrelated record replaces it.

### Requirement: Host-Supplied Identity Bindings Above Series Registration

Record bindings SHALL extend existing chart series registration, not require
record-ID fields in every source renderer. Hosts SHALL supply ordered IDs unique
within each participating source binding before publishing associations that
reference them. Series and record references SHALL use host-known stable IDs,
not opaque handles requiring retrieval from the chart. Unbound ordinary series
SHALL remain usable without association participation.

#### Scenario: Publish sources and associations from one host preparation
- **WHEN** a host prepares source data, series IDs, ordered record IDs and association definitions before constructing the chart
- **THEN** it can register sources, bind their IDs and publish associations without retrieving generated registration handles
- **AND** identical-time or identical-payload records remain distinct through their supplied IDs.

#### Scenario: Supply publication and series UUIDs with sequential row IDs
- **WHEN** a host supplies one UUID for a dataset publication, one UUID per participating series and row IDs assigned once within each series
- **THEN** exact references are scoped by dataset, series and row identity without requiring per-row UUIDs or embedded renderer IDs
- **AND** repeated identical payloads retain distinct IDs; load timestamps and optional content hashes do not substitute for record identity
- **AND** source mutations still require explicit rebinding, and current row positions do not regenerate existing identities.

#### Scenario: Keep identity separate from renderer data
- **WHEN** a source series participates in associations
- **THEN** the chart binding maps its supplied record IDs to source rows while its renderer retains its numerical data contract
- **AND** renderer/adapter anchor and mutation hooks provide resolution and invalidation without requiring embedded record-ID arrays.

### Requirement: Data Mutation Invalidation and Explicit Rebinding

Bindings SHALL be invalidated by changed registered objects or source data,
including public updates/setters, bulk/streaming publication, reorder, removal
and snapshot restore. Replacements SHALL require explicit rebind even at equal
length/times/values. Failed mutations SHALL NOT leave stale IDs addressing
changed data. Projection-only changes SHALL preserve identity; unaffected
members/edges SHALL remain resolvable with stale-member diagnostics.

#### Scenario: Directly replace or reorder a series
- **WHEN** a participating series is updated through a supported public data API, without chart re-registration
- **THEN** its old record binding cannot resolve new rows, even when length, timestamps and values match
- **AND** explicit binding of the new publication is required before its highlights or incident edges can return.

#### Scenario: Reject a stale dataset or queued selection
- **WHEN** a selection or binding refers to an older generation or another dataset with the same generation number
- **THEN** it cannot resolve against the current publication
- **AND** the stale condition is reported without guessing continuity.

#### Scenario: Invalidate one member without clearing unrelated links
- **WHEN** one registration is removed or replaced in a participating group
- **THEN** its highlights and incident edges disappear while independently resolvable members and edges remain
- **AND** reusing the series ID alone does not restore the old binding.

#### Scenario: Restore public bindings without guessing identity
- **WHEN** a snapshot restores public bindings explicitly saved with a meta-series and the referenced source data/order matches
- **THEN** the meta-series definitions and visibility are restored and those bindings are revalidated atomically
- **AND** absent or incompatible bindings remain explicitly unresolved until the host rebinds; no timestamp or value equality substitutes.

#### Scenario: Handle failure after a mutation began
- **WHEN** a public mutation or chart restore fails after altering a participating renderer's data
- **THEN** old record IDs cannot address the altered contents
- **AND** a completed rollback or explicit new binding must establish usable state before related drawings return.

#### Scenario: Dispose a chart with custom resolver bindings
- **WHEN** an opted-in custom series changes its published data or the chart is disposed
- **THEN** its observable publication lifecycle invalidates old bindings and chart disposal releases overlay drawings/listeners
- **AND** no cached stale anchor survives a direct custom-series publication.

### Requirement: Render-Aware Built-In and Extensible Anchors

Renderers SHALL provide exact coordinates, axes, highlights and availability
without scraping children. Built-ins SHALL retain Y/units without substitution.
Other series MAY opt into an exact resolver with diagnostics. Analytics roles
SHALL include estimate, host-declared actual, reference, Q05/Q25/Q50/Q75/Q95,
Greek candle open/high/low/close/midpoint and outline anchored at close.
Reference SHALL NOT imply actual.

#### Scenario: Resolve quote and candle roles on different axes
- **WHEN** a group names an eligible quote midpoint on Y1 and a supplemental candle close on Y2
- **THEN** the highlight/link anchors use those exact rendered values and assigned axes
- **AND** the candle outline matches its actual rendered body, including doji geometry.

#### Scenario: Resolve the full quote and candle role set
- **WHEN** a group requests quote bid, ask or eligible arithmetic midpoint and primary or supplemental candle close
- **THEN** each resolves its exact requested value and the candle includes its actual rendered-body outline
- **AND** missing or ineligible requested prices stay unavailable without another role replacing them.

#### Scenario: Keep Greek candle and midpoint distinct
- **WHEN** a group includes an analytics estimate, a Greek candle glyph and its supplied midpoint on Y3
- **THEN** the estimate and midpoint remain separate roles and the glyph edge anchors at its supplied Greek close
- **AND** missing close or midpoint is reported for that role without substituting the estimate, another endpoint or a quantile median.

#### Scenario: Resolve analytics values without prescribing links
- **WHEN** a host explicitly requests actual, estimate, reference, quantile or Greek candle endpoint roles
- **THEN** each resolves only its own supplied value and coordinate; reference uses its own time, quantiles use the row time, and Greek endpoints keep their literal roles
- **AND** missing components stay absent, Q50 is distinct from estimate and Greek midpoint, and no link is generated from mere availability.

#### Scenario: Keep existing analytics pair links optional
- **WHEN** a host disables the existing same-metric estimate/reference pair link and publishes meta-series edges
- **THEN** only the explicitly declared meta-series edges appear and the analytics values remain available as anchors
- **AND** no pair link is required, recreated automatically or inferred to be a cross-series calculation dependency.

#### Scenario: Opt in another registered series
- **WHEN** a scalar econometric series supplies a supported exact resolver and publication lifecycle
- **THEN** its named record can participate without provider-specific IDs in renderer arrays
- **AND** an unsupported role produces a diagnostic rather than a guessed point.

### Requirement: Current Plot Coordinates and Native Cross-Axis Projection

Visible edges SHALL use native `dcg.DrawPlotLink` with independent endpoint
axes and current data-space coordinates; highlights SHALL be axis-bound.
Transform-only navigation SHALL require no Python repositioning, pixel conversion
or rebuilding, with first-frame attachment. Discrete changes SHALL refresh from
final renderer state. Own markers SHALL retain source times and use the chart's
existing collapse map without a second collapse or source movement.

#### Scenario: Independently stretch secondary axes
- **WHEN** the user pans or zooms Y2 and then Y3 independently in a chart with links among Y1, Y2 and Y3
- **THEN** the affected link ends stay attached in the first rendered frame with the new transforms
- **AND** transform-only navigation causes no Python overlay connector-reposition or rebuild callbacks.

#### Scenario: Pan X and resize
- **WHEN** the user pans/zooms X or resizes the plot without changing data or axis assignments
- **THEN** native projection/clipping updates links and highlights without changing endpoint data coordinates or item identities
- **AND** offscreen endpoints are not replaced by nearby visible observations.

#### Scenario: Collapse and restore a real gap
- **WHEN** a collapse-enabled chart projects and then restores a fixture containing a real time gap
- **THEN** association anchors use the owning series' final plotted X coordinates and original source times remain unchanged
- **AND** coincident projected X values keep distinct record IDs without a second overlay collapse operation, resampling, Y normalization or glyph shifts for separation.
- **AND** a meta-series valuation marker at a member's source time projects to that same plotted X.

#### Scenario: Reassign an axis or roll back projection
- **WHEN** a participating renderer changes Y-axis assignment or a multi-series projection rolls back
- **THEN** the overlay refreshes from the final renderer coordinates/axes before drawing
- **AND** no prepared/intermediate anchors or mixed coordinate systems remain attached.

### Requirement: Partial Availability and Passive Relationship Drawing

Hidden/unrenderable members SHALL suppress only their highlights and incident
edges, with reasons and no source revealing. Edges SHALL affect neither fit nor
hits, gestures or navigation. Own markers MAY opt into fit/inspection without
stealing datum/tool gestures. Offscreen clipping SHALL NOT imply missing records.
First-demo edges SHALL be undirected native links, straight or curved, without
warning crosses.

#### Scenario: Hide a series and disable Greek candle mode
- **WHEN** a participating source is hidden via either native legend or `show`, or its requested Greek candle mode is disabled
- **THEN** its highlights and incident edges disappear without a hidden-source leak, while unrelated members and edges remain
- **AND** the source is not forced visible and the host can inspect the reason.

#### Scenario: Remove midpoint availability or disable an axis
- **WHEN** a requested midpoint becomes unavailable or its assigned axis is disabled
- **THEN** the affected member and edges are suppressed and diagnosed
- **AND** no alternative value, endpoint, axis or warning cross is substituted.

#### Scenario: Fit and click through active decorations
- **WHEN** a user fits the chart and clicks a datum or uses an existing drawing tool with a group active
- **THEN** relationship edges leave fit bounds and normal datum/tool gesture ownership unchanged from the overlay-inactive chart
- **AND** selection neither pans the chart nor modifies series registrations or drawing history.

#### Scenario: Preserve render-only work
- **WHEN** a frame draws active association decorations
- **THEN** it performs no provider queries, matching, valuation, Python full-membership scans or full-record-store copies; native projection of prepared group references for outward routing remains permitted
- **AND** offscreen clipping retains exact data-space endpoints without nearest-visible substitution.

### Requirement: Optional Native Capability and Transient Inspection

Ordinary charts SHALL remain usable without `DrawPlotLink`; opt-in activation
SHALL report missing capability without fallback or partial activation.
Meta-series definitions and own data SHALL be persistable; active inspection,
callbacks and private drawings SHALL remain runtime-only. Successful snapshot
restoration SHALL revalidate or invalidate bindings before replacement rows can
be addressed.

#### Scenario: Use an older DearCyGui runtime
- **WHEN** an ordinary chart runs on a build without `DrawPlotLink`
- **THEN** normal rendering and datum clicks work without import-time failure
- **AND** an explicit overlay activation reports the required missing native capability and leaves the ordinary chart usable.

#### Scenario: Reject an unavailable requested curve capability
- **WHEN** a runtime exposes `DrawPlotLink` but lacks a requested adaptive or outward-routing feature
- **THEN** activation or the style update reports the missing capability before altering valid state
- **AND** ordinary charts remain usable; the requested policy is not silently disabled or replaced by Python shaping.

#### Scenario: Save and restore an associated chart
- **WHEN** an active associated chart is saved and its data snapshot restored
- **THEN** meta-series data and visibility persist, but active inspection and private overlay drawings do not enter the chart document or edit history
- **AND** restored rows require validated persisted public bindings or explicit new bindings before association anchors can resolve.
