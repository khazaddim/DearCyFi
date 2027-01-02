# chart-persistence Specification

## Purpose

TBD - created by archiving change add-chart-persistence. Update Purpose after archive.

## Requirements

### Requirement: Versioned Portable Chart Snapshot

DearCyFi SHALL provide programmatic capture and restore of a detached, JSON-compatible chart state and file save and open operations for that state. The UTF-8 document SHALL identify the format and version and represent one chart with ordered, explicitly typed records for source series, indicator definitions, and drawings. A snapshot SHALL open without accessing any provider, querying a database, regenerating source data, or restoring a live subscription.

#### Scenario: Open a snapshot on a fresh chart
- **WHEN** a chart containing candles, econometric observations, an SMA, and a range box is saved and opened in a fresh DearCyFi chart without the original provider
- **THEN** the destination contains the saved data and independently usable indicator and drawing
- **AND** the built-in loaders do not need the demo or a provider connection

#### Scenario: Capture one chart revision
- **WHEN** a snapshot is captured while the chart is streaming and the source is subsequently updated
- **THEN** the detached snapshot retains the captured revision, including the forming candle as of capture
- **AND** its candles, dependent configuration, and presentation describe the same revision

### Requirement: Preserve Built-In Source Data

The snapshot SHALL embed the chart's candle timestamps and OHLC values, supplied index and volume, registered built-in econometric scalar series, and any chart-owned horizontal bar overlay. It SHALL preserve collection order, each time series' source timestamp/value alignment and gap policy, and missing observations in supported columns. Source dates SHALL be UTC Unix seconds; projected sample dates SHALL NOT substitute for source dates.

#### Scenario: Preserve an independent cadence and missing sample
- **WHEN** a registered weekly econometric series includes an observation missing between two finite values on a daily-candle chart
- **THEN** reopening restores the original weekly dates and values with a break at the missing observation
- **AND** the JSON represents the missing value as `null`, without filling, resampling, or dropping it

#### Scenario: Preserve bars without reloading them
- **WHEN** candles with volume and a chart-owned horizontal bar overlay are saved
- **THEN** reopening reproduces the saved volume samples and the actual horizontal bar lengths, price levels, and display mode

### Requirement: Restore Extensible Indicators and Drawings

DearCyFi SHALL restore supported indicators and drawings using stable instance IDs and kind-specific definitions, preserving dependencies, order, axis assignments, and supported per-instance style and options. Version 1 SHALL support SMA and range boxes. It SHALL recompute indicator outputs and reconstruct interactive drawings from canonical geometry, not deserialize GUI objects or cached results. The schema SHALL accommodate future indicator parameters and drawing geometry through explicit kind handlers without imposing SMA or rectangle fields on other kinds.

#### Scenario: Round trip independently configured indicators
- **WHEN** a snapshot contains two SMA instances with different periods, input fields, colors, or axes
- **THEN** both reopen with their original IDs and their own settings and computed values, including warm-up gaps
- **AND** each remains independently editable, removable, and synchronized with later candle changes

#### Scenario: Restore an interactive box on collapsed time
- **WHEN** a range box is saved after it has been moved or resized on a collapsed chart
- **THEN** reopening restores its source anchors, Y axis, configurable constraints, and presentation
- **AND** its handles remain interactive and toggling collapse does not change those source anchors

### Requirement: Restore Chart View and Time State

DearCyFi SHALL restore supported X1 and Y1/Y2/Y3 axis settings and initialized visible ranges, per-series axes, chart and item legend configuration, and supported chart date presentation. Reconstructed plot items SHALL start shown and enabled; the snapshot SHALL NOT store per-item hide/show state. It SHALL restore the selected collapse source, the next-collapse method preference, and the active time state; a collapsed snapshot SHALL recreate the active gap mapping, including incrementally extended gaps, from validated saved gap definitions. An unset range SHALL use normal initialization for that axis rather than overwrite initialized saved ranges.

#### Scenario: Restore a zoomed, collapsed chart after streaming
- **WHEN** the saved chart is zoomed into a collapsed view after a gapped append, with an X1 range edge inside a retained gap
- **THEN** reopening displays the same active gap layout, axis ranges and series placements within chart numeric precision
- **AND** the collapse checkmark and source label reflect the restored state
- **AND** disabling collapse returns series to their original timestamps

#### Scenario: Reopen saved series visible
- **WHEN** one saved item was disabled by clicking its legend entry and a second item was fully hidden
- **THEN** both reopen shown and enabled
- **AND** items with legend entries can still be toggled from the legend

### Requirement: Validate Snapshots Before Replacement

DearCyFi SHALL validate the versioned schema, supported kinds, data shapes and ranges, and cross-references before applying a snapshot. It SHALL reject malformed or ambiguous JSON, numeric inputs that cannot be represented as finite numbers, and documents above the 64 MiB UTF-8 limit. It SHALL NOT execute code or use provider or filesystem references from a document. Unsupported source data or record kinds SHALL be reported rather than silently dropped during capture or open.

#### Scenario: Reject invalid or unsupported content
- **WHEN** a file contains a future document version, an unknown record kind, unequal sample column lengths, invalid geometry, or a dangling collapse source
- **THEN** Open identifies the problem and leaves the current chart unchanged
- **AND** no partial result is displayed

#### Scenario: Reject a chart-owned item without a serializer
- **WHEN** a chart contains a registered series, indicator, or drawing without a supported snapshot representation
- **THEN** Save identifies the unsupported item and does not create an incomplete snapshot

### Requirement: Save and Open Without Partial Changes

An accepted Open SHALL replace the supported contents of the same chart, not merge or create a sibling, and SHALL leave unrelated host-owned UI outside the replacement. Failed Open SHALL leave the previous chart contents, view, registrations, and managed controls usable, including after a failure during publication. A successful Open SHALL prevent stale demo producers from mutating the restored chart and SHALL rebind demo controls to the replacement instances. Save SHALL publish a complete file atomically and SHALL require explicit permission to overwrite an existing destination.

#### Scenario: Replace chart contents, including with an empty snapshot
- **WHEN** an accepted snapshot omits an indicator or drawing present on the current chart, or contains no items
- **THEN** the omitted contents are removed with their owned UI and registrations
- **AND** the chart object and other charts remain in place

#### Scenario: A late open failure preserves the current chart
- **WHEN** chart construction, projection, or publication fails after a valid file has been read
- **THEN** the original chart and its controls remain coherent
- **AND** the original stream, if running, is not replaced or stopped by that failed operation

#### Scenario: A write fails while replacing a snapshot
- **WHEN** the user has authorized an overwrite but writing or publishing the new file fails
- **THEN** the old file remains intact and the operation reports the error

### Requirement: Chart Context Menu Save and Open

DearCyFi SHALL retain **Save Chart...** and **Open Chart...** in its right-click menu and launch native OS file pickers instead of manual path entry. A chart-owned popup SHALL confirm overwrite/replacement and provide progress, Cancel, and actionable retry feedback. File I/O SHALL NOT block rendering; callbacks SHALL use the context queue safely across threads. Duplicate submissions and stale callbacks SHALL NOT update the same chart or popup concurrently.

#### Scenario: Save and reopen from the right-click menu
- **WHEN** the user saves a snapshot from the chart menu, changes the chart, then opens that file and confirms replacement
- **THEN** the chart whose menu the user opened returns to the saved state
- **AND** the native menu and DearCyFi's collapse and diagnostic controls still work

#### Scenario: Cancel or correct an operation
- **WHEN** the user cancels a popup or declines overwrite or replacement
- **THEN** neither the chart nor the destination file changes
- **WHEN** a selected path cannot be read or written
- **THEN** the popup reports the error and lets the user choose another file, retry, or cancel

#### Scenario: Native picker cancellation and stale results
- **WHEN** the native picker returns no selected path
- **THEN** the operation is canceled without changing the chart or destination
- **WHEN** a picker callback arrives after its chart popup was dismissed or replaced
- **THEN** it does not start an operation or update the newer popup

#### Scenario: Native file selection and retry
- **WHEN** the user chooses Save or Open
- **THEN** the native picker permits one file, with JSON snapshot and all-file filters
- **AND** the selected path is shown in the chart-owned popup
- **WHEN** the picker or file operation fails
- **THEN** the popup reports the failure and offers **Choose File...** to retry
- **AND** a previously selected path is used as the retry picker's default location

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
