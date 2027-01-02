## ADDED Requirements

### Requirement: Persist Quote, Analytics, and Supplemental Candle Sources

Snapshots SHALL support `quote`, `analytics` and `candle-layer` kinds in the
existing envelope, preserving IDs, canonical UTC inputs, order, missingness,
axis/gap policies and supported visual settings. Supplied sizes, reference
endpoints/descriptors, density profiles/support and quantile summaries SHALL be
canonical render inputs. Restore SHALL derive arithmetic/weighted midpoints and
preserve analytic semantics without asserting model lineage.

#### Scenario: Round trip the supported kinds
- **WHEN** a chart with a partially missing quote series, percent IV trace and independently registered candle layer is saved and reopened
- **THEN** the layer IDs, axes, source rows, display configuration and analytic semantics are restored with the series visible
- **AND** eligible midpoints are derived from saved bid/ask and the chart requires no provider or model.

#### Scenario: Round trip the mockup visual configuration
- **WHEN** a chart with displayed quote sizes, asynchronous paired references, supplied skewed profiles/quantiles and customized weights, labels and role alpha is saved and reopened
- **THEN** the same canonical inputs and visual configuration reproduce brackets, both midpoint diamonds, pair links, uncertainty and close-up labels without a provider or model
- **AND** weighted prices are re-derived from saved sizes/sides, no projected coordinates or private pair IDs are saved, and reconstructed legend items start visible.
- **AND** eligibility, component/overlay switches, glyph weights/interval policy, pixel sizes, zoom label/gap settings and role RGBA colors are preserved; profiles/quantiles are host render inputs, not saved DearCyFi financial-model results.

#### Scenario: Reject invalid visual inputs before replacement
- **WHEN** a document contains misaligned size/reference/uncertainty columns, invalid density support or quantile order, or invalid visual settings
- **THEN** restore reports the offending field and leaves the existing chart, view, records and registrations unchanged.

#### Scenario: Save a hovered calculation with host bindings
- **WHEN** a chart includes an external analytics result, a selected input, and a custom tooltip
- **THEN** the snapshot stores scalar render values, conventions and public source/difference descriptors, not authoritative research records
- **AND** no projected dates, runtime callbacks or formatters, GUI state, private records or selection are written.

#### Scenario: Reject invalid or unsupported records
- **WHEN** a document has unequal quote columns, unsupported analytic metadata, an unknown kind, or a duplicate/reserved layer ID
- **THEN** restore fails explicitly with record or field context and leaves the existing chart intact
- **AND** invalid replacement does not publish any partial series state.

### Requirement: Persist Greek Candle Overlay Inputs

The existing `analytics` kind SHALL optionally persist aligned Greek candle
records, public descriptors and allowlisted Greek candle presentation settings.
Canonical interval and host-supplied Greek/optional underlying input values
SHALL round trip without computing a model result or persisting private IDs.

#### Scenario: Restore a Greek candle without a model
- **WHEN** an analytics snapshot contains a Greek candle overlay, supplied underlying OHLC and midpoint basis, and customized visibility/colors
- **THEN** the reopened analytics item reproduces the same supplied Greek values and endpoint roles with the existing visible-on-reopen policy
- **AND** it requires no provider, model or private record ID and does not invent a midpoint estimate.
- **AND** a supplied midpoint restores as a distinct diamond/label without copying the primary estimate or deriving a midpoint from Greek OHLC.
- **AND** optional midpoint and basis persist independently of the primary estimate and quantiles; allowlisted midpoint display settings round trip without projected geometry.

#### Scenario: Reject invalid Greek candle data atomically
- **WHEN** a snapshot supplies misaligned Greek candle rows, invalid interval bounds or invalid Greek candle visual settings
- **THEN** restore reports the offending field and leaves existing chart data, view and registrations unchanged
- **AND** missing optional Greek values stay absent rather than becoming zeros.
