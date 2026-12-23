## ADDED Requirements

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

### Requirement: Analytics Display Gaps and Diagnostics

Analytics series SHALL support disconnected observations and connections bounded
by explicit discontinuities or a maximum gap. Missing, failed, ineligible and
low-vega states SHALL remain distinguishable in inspection. Unavailable values
SHALL break lines, not become zero.

#### Scenario: Preserve a failed solve between valid results
- **WHEN** a failed solve lies between valid values and the host enables connections
- **THEN** the trace breaks and the failure remains inspectable
- **AND** connecting the valid points on either side is not used to imply a calculation.

