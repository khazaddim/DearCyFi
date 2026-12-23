## ADDED Requirements

### Requirement: Composite Top-of-Book Observations

`PlotQuoteSeries` SHALL render bid, ask, optional spread band, and a distinguishable
derived midpoint for both underlying and option quotes. The host SHALL be able to
configure those components independently. All enabled visuals and interactions
SHALL share one legend identity. The default SHALL display discrete observations;
neither display mode SHALL imply execution prices or depth.

#### Scenario: Inspect two-sided quotes
- **WHEN** a quote has an eligible bid of 1.00 and ask of 1.20
- **THEN** its midpoint is 1.10 and the available quote components identify one input row
- **AND** one legend toggle controls the entire quote item.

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
