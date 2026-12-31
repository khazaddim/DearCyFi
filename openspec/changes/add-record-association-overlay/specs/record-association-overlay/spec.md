## ADDED Requirements

### Requirement: Chart-Owned Host-Defined Association Groups

DearCyFi SHALL provide an optional chart-owned drawing overlay for host-defined
groups with stable IDs, named `(series_id, record_id, anchor_role)` members and
optional declared edges. It SHALL support one active group, records in multiple
groups/roles and idempotent clear. Missing edges SHALL mean highlight-only.
Association SHALL mean selected together, not simultaneous or causal.

#### Scenario: Activate a heterogeneous group
- **WHEN** the host activates a group containing exact option/underlying quotes, candle revisions and an analytic output
- **THEN** only its declared members are highlighted and only its declared edges connect them
- **AND** the full surrounding dataset, original coordinates and independently scaled values remain unchanged.

#### Scenario: Select a highlight-only or empty group
- **WHEN** the host supplies no edges or activates an empty group
- **THEN** no connections are fabricated and an empty group draws nothing
- **AND** clearing active selection is idempotent and preserves group definitions and record bindings.

#### Scenario: Preserve host responsibility and chart ownership
- **WHEN** a host supplies associations or clears the active group
- **THEN** matching, valuation and input-versus-comparison meaning remain host responsibilities
- **AND** the overlay creates no data-series registration or drawing-history entry and does not change data or navigation.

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
- **WHEN** one registration is removed or replaced in an active group
- **THEN** its highlights and incident edges disappear while independently resolvable members and edges remain
- **AND** reusing the series ID alone does not restore the old binding.

#### Scenario: Handle failure after a mutation began
- **WHEN** a public mutation or chart restore fails after altering a participating renderer's data
- **THEN** old record IDs cannot address the altered contents
- **AND** a completed rollback or explicit new binding must establish usable state before related drawings return.

#### Scenario: Dispose a chart with custom resolver bindings
- **WHEN** an opted-in custom series changes its published data or the chart is disposed
- **THEN** its observable publication lifecycle invalidates old bindings and chart disposal releases overlay drawings/listeners
- **AND** no cached stale anchor survives a direct custom-series publication.

### Requirement: Render-Aware Built-In and Extensible Anchors

Renderers/adapters SHALL supply exact coordinates, axes, highlight geometry and
renderability, without duplicated formulas or private-child scraping. Built-in
quote, candle and analytics roles SHALL retain original Y values/units and never
substitute missing values or roles. Other registered series SHALL be able to
opt in through an exact anchor/publication resolver with unsupported-role and
lifecycle diagnostics.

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

#### Scenario: Opt in another registered series
- **WHEN** a scalar econometric series supplies a supported exact resolver and publication lifecycle
- **THEN** its named record can participate without provider-specific IDs in renderer arrays
- **AND** an unsupported role produces a diagnostic rather than a guessed point.

### Requirement: Current Plot Coordinates and Native Cross-Axis Projection

Each active edge SHALL use one native `dcg.DrawPlotLink` with independent endpoint
axes and current data-space plotted coordinates; highlights SHALL be axis-bound.
Transform-only navigation SHALL require no Python connector repositioning,
pixel conversion or rebuilding, with first-frame attachment. Discrete anchor or
axis-assignment changes SHALL refresh endpoints from final renderer state.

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

#### Scenario: Reassign an axis or roll back projection
- **WHEN** a participating renderer changes Y-axis assignment or a multi-series projection rolls back
- **THEN** the overlay refreshes from the final renderer coordinates/axes before drawing
- **AND** no prepared/intermediate anchors or mixed coordinate systems remain attached.

### Requirement: Partial Availability and Passive Drawing

Hidden or unrenderable members SHALL suppress only their highlights and incident
edges, with per-member reasons and no source revealing. The passive overlay
SHALL contribute no fit, hits, gesture interception, legend or navigation.
Offscreen clipping SHALL NOT imply missing records. First-demo edges SHALL be
plain undirected lines without warning crosses.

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
- **THEN** fit bounds and normal datum/tool gesture ownership are unchanged from the overlay-inactive chart
- **AND** selection neither pans the chart nor modifies series registrations or drawing history.

#### Scenario: Preserve render-only work
- **WHEN** a frame draws active association decorations
- **THEN** it performs no provider queries, matching, valuation, full-membership scans or full-record-store copies
- **AND** offscreen clipping retains exact data-space endpoints without nearest-visible substitution.

### Requirement: Optional Native Capability and Transient Persistence Boundary

Ordinary charts SHALL remain usable without `DrawPlotLink`; opt-in activation
SHALL report missing capability without fallback or partial activation.
Associations and drawings SHALL remain runtime-only without snapshot-schema
changes. Successful snapshot restoration SHALL invalidate bindings and clear
active drawings before replacement rows can be addressed.

#### Scenario: Use an older DearCyGui runtime
- **WHEN** an ordinary chart runs on a build without `DrawPlotLink`
- **THEN** normal rendering and datum clicks work without import-time failure
- **AND** an explicit overlay activation reports the required missing native capability and leaves the ordinary chart usable.

#### Scenario: Save and restore an associated chart
- **WHEN** an active associated chart is saved and its data snapshot restored
- **THEN** no association IDs, bindings, selection or private overlay drawings enter the chart document or edit history
- **AND** restored rows require explicit new bindings before associations can be activated.
