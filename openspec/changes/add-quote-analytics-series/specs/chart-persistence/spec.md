## ADDED Requirements

### Requirement: Persist Quote, Analytics, and Supplemental Candle Sources

Snapshots SHALL explicitly support `quote`, `analytics` and `candle-layer` kinds
in the existing envelope. Preserve registration IDs, canonical UTC columns,
order, missingness, supported display options and axis/gap policies. Restore
SHALL derive quote midpoint and preserve analytic semantics without asserting
model lineage.

#### Scenario: Round trip the supported kinds
- **WHEN** a chart with a partially missing quote series, percent IV trace and independently registered candle layer is saved and reopened
- **THEN** the layer IDs, axes, source rows, display configuration and analytic semantics are restored with the series visible
- **AND** eligible midpoints are derived from saved bid/ask and the chart requires no provider or model.

#### Scenario: Save a hovered calculation with host bindings
- **WHEN** a chart includes an external analytics result, a selected input, and a custom tooltip
- **THEN** the snapshot stores scalar render values, conventions and public source/difference descriptors, not authoritative research records
- **AND** no projected dates, runtime callbacks or formatters, GUI state, private records or selection are written.

#### Scenario: Reject invalid or unsupported records
- **WHEN** a document has unequal quote columns, unsupported analytic metadata, an unknown kind, or a duplicate/reserved layer ID
- **THEN** restore fails explicitly with record or field context and leaves the existing chart intact
- **AND** invalid replacement does not publish any partial series state.
