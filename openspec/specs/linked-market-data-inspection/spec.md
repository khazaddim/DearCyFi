# linked-market-data-inspection Specification

## Purpose

Provide an offline synthetic quote-and-analytics inspection workspace with linked elapsed-time navigation, independent metric scales, exact input inspection, deterministic playback and snapshot support.

## Requirements

### Requirement: Single-Contract Linked Workspace

The workspace SHALL show one underlying and one option contract/session, with
price panes, configurable IV and Greek panes, and an optional zero-referenced
difference pane. It SHALL link X ranges, interval and cursor without recursion,
reloading or linking Y limits. Cursor readouts SHALL show the display policy,
age and absence, not imply model lineage.

#### Scenario: Open gamma and zoom the option pane
- **WHEN** the user opens gamma and zooms into a discrepancy in the option pane
- **THEN** gamma shows the selected contract on its own labeled scale and all participating panes share the new X range
- **AND** the pin and independent Y policies remain intact.

#### Scenario: Choose a metric for inspection
- **WHEN** the user configures the workspace layout
- **THEN** IV, delta, gamma, theta, vega and rho can each have a labeled pane
- **AND** one selected metric can have a separate matched difference pane.

### Requirement: Independently Registered Price and Source Layers

The chart SHALL support supplemental candle layers with independent stable IDs,
fit, clicks and registration lifecycle, without replacing `set_data` candles.
The workspace SHALL distinguish sources beyond color alone and report missing
coverage without substitution. Hiding a source SHALL NOT change matches,
denominators, records or lineage.

#### Scenario: Hide one of two candle providers
- **WHEN** the user hides one candle layer while the other remains visible
- **THEN** both sources keep distinct record identities, and the visible layer remains clickable
- **AND** prior calculations still reference the source IDs actually used.

### Requirement: Preserved Observation Times and Honest Timing Metadata

The workspace SHALL retain original observation coordinates, precision, declared
time bases, real gaps and candle bounds. It SHALL label UTC/display-zone or
synthetic elapsed-time coordinates and report missing times without fabrication
or cross-stream substitution. Host calculation/comparison times SHALL remain
separate metadata; unknown broker valuation times SHALL stay unknown. It SHALL
NOT require Native/Matched views or artificial time alignment.

#### Scenario: Inspect a record without a source event time
- **WHEN** a record has its own receipt time but lacks a source event time
- **THEN** its receipt remains inspectable and may be plotted under an explicitly declared receipt-coordinate policy
- **AND** its missing event time is reported and no fabricated event coordinate is supplied.

#### Scenario: Inspect separate quote and analytics receipts
- **WHEN** quote and broker analytics records are received at different times
- **THEN** receipt-coordinate plotting uses each record's own receipt and preserves both original times
- **AND** a host-supplied comparison boundary does not relabel or move either observation, put it on an artificial uniform grid, imply simultaneity or establish the broker's unknown valuation time.

#### Scenario: Inspect around a DST change and an early close
- **WHEN** records span a local-time offset change or a shortened session
- **THEN** label conversion preserves UTC instants and the candle displays its actual interval bounds
- **AND** retrieval is not presented as historical receipt.

### Requirement: Frozen Comparison Profiles and Eligibility

The workspace SHALL show host-supplied profiles, selected IDs and exclusions.
Profiles SHALL identify time basis, cutoff and inclusion, windows, tie and
sequence scope, quote/source/quality policies, and candle completion, revision
and availability rules. Display operations SHALL NOT match or value records.

#### Scenario: Compare asynchronous receipts and revisions
- **WHEN** the supplied profile excludes an older analytics receipt or delayed candle revision
- **THEN** the view preserves the record timestamps and shows the exclusion
- **AND** neither an invented receipt nor an unreported revision fallback makes the result causal.

#### Scenario: Inspect an assumed rather than measured receipt
- **WHEN** a historical candle lacks receipt evidence or an input arrived after cutoff
- **THEN** it is not presented as known causal evidence
- **AND** retrospective or modeled availability is labeled separately from measured receipt.

### Requirement: Explicit Timing Variants

The workspace SHALL distinguish host-supplied baseline and shifted quote-window
variants with result IDs and independent option/underlying offsets. Variants
SHALL keep valuation, native times and candle IDs fixed. Zero offset SHALL
reproduce baseline; missing matches and invalid solves SHALL stay excluded.

#### Scenario: Switch to an underlying-only window shift
- **WHEN** the user selects the supplied shifted variant
- **THEN** the inspector exposes its actual selected underlying ID or missing match and unchanged valuation boundary and candle IDs
- **AND** a later-receipt stress match is explicitly labeled retrospective.

### Requirement: Exact-Record Inspection

The host SHALL resolve clicks against the current generation's row map into
immutable IDs. The inspector SHALL pin exact calculation lineage or an
individual source observation, and distinguish comparison matches from unknown
broker inputs. It SHALL highlight visible exact inputs and diagnose unresolved
IDs without nearest-time fallback.

#### Scenario: Pin a calculation with a closer unused observation
- **WHEN** a user clicks a calculation whose stored input is not the nearest plotted quote
- **THEN** only the stored input is selected for highlighting and lineage
- **AND** the inspector exposes actual option/spot and component/revision IDs, native times, quality, units, terms, valuation inputs, profile, model configuration and basis evidence or explicit absence.

### Requirement: Pinned Selection Lifecycle

Hover, navigation and visibility SHALL preserve the pin without forcing hidden
items shown. **Reveal inputs** SHALL explicitly navigate to offscreen visible
inputs; another eligible click or **Clear** changes the pin. Replacement SHALL
clear unless identities revalidate. Arrays, row maps and generation SHALL publish
together, retaining the prior valid state on failure.

#### Scenario: Inspect after a profile change
- **WHEN** a profile changes while a calculation is pinned
- **THEN** its original profile remains visible rather than relabeling it as a new calculation.

#### Scenario: Resolve a stale target or artifact
- **WHEN** queued work references a replaced contract, series projection, or restored chart
- **THEN** old indices cannot address new records and replaced items do not keep stale tooltips or highlights
- **AND** incompatible artifact identity or contents leave provenance explicitly unresolved.

### Requirement: Presentation-Only Comparison Detail

Presentation controls SHALL preserve source coordinates, selected pairs,
records, results, pin and navigation. Numerical labels SHALL augment cursor
readouts, tooltips and the inspector. Hiding a source SHALL suppress revealing
links/decorations without rematching. Metric selection SHALL preserve linked X
and price Y, changing only its own labeled Y policy; Reset view SHALL navigate
explicitly without resetting the fixture.

#### Scenario: Restyle and hide an asynchronous source
- **WHEN** a calculation is pinned, the user changes its violin transparency and then hides its reference source
- **THEN** the pin and exact stored input IDs remain intact, and no link or annotation reveals the hidden reference
- **AND** no nearest visible reference substitutes for it and no implicit fit or zoom occurs.

### Requirement: Bounded Publication and Render-Only Detail

The host SHALL prepare selected-contract batches outside rendering and publish
using the owning GUI context. During a pending load the current workspace SHALL
remain interactive, expose load status/errors, and ignore obsolete completions.
The render path SHALL NOT query providers, price contracts, or copy the full
record store per frame. Display detail or hit-region culling SHALL NOT change
the source store, matching or pinned identity; full-resolution inspection
SHALL remain possible.

#### Scenario: Finish an earlier load late
- **WHEN** a delayed result completes after a newer contract/session is selected
- **THEN** it cannot replace the newer generation and the charts remain interactive.

#### Scenario: Inspect dense data at different zoom levels
- **WHEN** the renderer reduces visible detail for dense data
- **THEN** the analytical inputs and exact-record pin stay unchanged
- **AND** zooming or revealing the input can access the original record.
