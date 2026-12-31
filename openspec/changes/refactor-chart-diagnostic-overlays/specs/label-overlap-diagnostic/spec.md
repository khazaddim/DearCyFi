## MODIFIED Requirements

### Requirement: Label Extent Diagnostic Overlay

The `DearCyFi` plot SHALL provide an optional diagnostic overlay that renders
the pixel-width extent of level-0 X-axis labels as digital plot series.
Level-1 labels SHALL remain excluded. The flags SHALL share Y1 without fitting,
hits or legend entries and remain anchored to the visible plot bottom. They
SHALL NOT reserve or modify Y2/Y3 or change Y1's price range.

#### Scenario: Overlay disabled by default
- **WHEN** a `DearCyFi` plot is created with default parameters
- **THEN** no diagnostic overlay series are visible on the plot
- **AND** the axes resize callback does not perform overlay computation

#### Scenario: Overlay enabled at runtime
- **WHEN** the developer sets `label_overlap_debug` to `True`
- **THEN** two `dcg.PlotDigital` series appear on Y1 without fitting, legend entries or hits
- **AND** extents show each level-0 label's occupied X range and overlaps show intersecting X regions

#### Scenario: Overlay updates on axes resize
- **WHEN** the overlay is enabled and the user pans or zooms X or changes Y1's visible range
- **THEN** X extents are recomputed from current labels, coordinates and text-width measurements, and Y positions remain bottom-anchored
- **AND** the updated flags reflect the visible range without modifying Y1 or Y2/Y3

#### Scenario: Width measurement consistency
- **WHEN** the overlay computes label extents
- **THEN** it SHALL use the same text-width measurement function (PIL measurer or `char_px` fallback) that the `TimeAxisLocator` uses
- **AND** convert pixel widths to axis-coordinate widths using the current scaling factor from the resize callback

#### Scenario: Overlap regions visually distinct
- **WHEN** two adjacent level-0 labels have overlapping X extents
- **THEN** the overlaps series highlights the intersection region in a distinct color from the extents series
- **AND** the overlap is immediately visible even when rendered on top of the extents series

## ADDED Requirements

### Requirement: Bottom-Anchored Passive Diagnostic Flags

Label-overlap and date-context flags SHALL stay bottom-anchored, compact and
passive. They SHALL keep distinct colors and lanes without changing Y1/Y2/Y3
presentation or fitting. Extents/overlaps use an 8-pixel bit; pulses use 0.65.

#### Scenario: Keep Y2 and Y3 available
- **WHEN** application series occupy Y2 and Y3 and either diagnostic is enabled
- **THEN** Y2/Y3 remain enabled or disabled exactly as configured and keep their labels, ranges, locks, menus and fit
- **AND** the diagnostic flags do not claim either axis or intercept their data

#### Scenario: Keep Y1 price fitting unchanged
- **WHEN** flags are toggled or Y1 is fitted with candles, other price data or no data
- **THEN** flags do not contribute fitting bounds or force Y1 to change
- **AND** if Y1 has no finite visible range, flags are omitted until a range exists

#### Scenario: Follow Y1 range and inversion without moving the anchor
- **WHEN** Y1 pans, zooms, inverts, changes between linear and logarithmic scales, or the viewport resizes
- **THEN** flags stay anchored at the visible bottom and retain their compact pixel heights
- **AND** no price-coordinate movement or Y2/Y3 axis mutation is introduced

#### Scenario: Distinguish signals without covering data
- **WHEN** extents, overlaps and date-context pulses are visible together
- **THEN** each signal occupies a distinct compact bottom lane
- **AND** the middle of the plot stays unobscured by diagnostics

#### Scenario: Keep diagnostics transient and passive
- **WHEN** diagnostics are visible during chart input or snapshot save/open
- **THEN** flags have no legend entry or hit interception and are absent from snapshots
- **AND** ordinary Y2/Y3 axis settings and application series restore unchanged
