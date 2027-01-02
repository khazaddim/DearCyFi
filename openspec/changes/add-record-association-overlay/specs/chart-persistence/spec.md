## MODIFIED Requirements

### Requirement: Restore Chart View and Time State

DearCyFi SHALL restore X1/Y1/Y2/Y3 settings and initialized ranges, per-series
axes, chart/item legend configuration and date presentation. Ordinary items
SHALL reopen shown/enabled; their hide/show state SHALL NOT be stored. The
opt-in association meta-series MAY persist its explicit canonical visibility.
Restore collapse source, next method and active state from validated gap
definitions, including streamed gaps. Unset ranges SHALL use normal initialization.

#### Scenario: Restore a zoomed, collapsed chart after streaming
- **WHEN** the saved chart is zoomed into a collapsed view after a gapped append, with an X1 range edge inside a retained gap
- **THEN** reopening displays the same active gap layout, axis ranges and series placements within chart numeric precision
- **AND** the collapse checkmark and source label reflect the restored state
- **AND** disabling collapse returns series to their original timestamps

#### Scenario: Reopen saved series visible
- **WHEN** one saved item was disabled by clicking its legend entry and a second item was fully hidden
- **THEN** both reopen shown and enabled
- **AND** items with legend entries can still be toggled from the legend

## ADDED Requirements

### Requirement: Persist Association Meta-Series Data and Visibility

Snapshots SHALL support `record-association-meta-series`: stable identity/label,
ordered groups, member/edge references, own source times/values/units, styles
and whole-series visibility. Public source row-ID bindings SHALL persist only
when permitted. Private host records, callbacks, projected coordinates, active
inspection and private drawings SHALL NOT persist. Source data SHALL stay in
its own kinds. Older readers SHALL reject the unknown kind explicitly.

#### Scenario: Reopen hidden and shown meta-series
- **WHEN** the host saves several meta-series with different whole-series visibility and reopens the chart
- **THEN** each meta-series retains its data, exact public references and own visibility with its legend synchronized
- **AND** ordinary source series retain their existing visible-on-reopen policy and active inspection is not restored.

#### Scenario: Restore public bindings or diagnose missing bindings
- **WHEN** saved meta-series reference source rows whose public bindings were explicitly permitted for persistence, or reference source rows without saved bindings
- **THEN** permitted bindings are validated against restored source row count/order and generation before use; missing or incompatible bindings stay diagnosed and require explicit rebind
- **AND** the definitions and visibility still round trip without nearest-time/value/pixel fallback.

#### Scenario: Restore the original publication rather than an independent reload
- **WHEN** opted-in source bindings are restored
- **THEN** their saved publication/series/row IDs accompany their original ordered source rows from the same validated snapshot
- **AND** independently reloaded rows cannot inherit saved identity solely from equal lengths, timestamps, values or content hashes.

#### Scenario: Preserve curve and timing choices
- **WHEN** a chart with customized association curves and timing decoration is saved and reopened
- **THEN** independent policy flags, manual bend/bias/ratio and canonical timing/style settings are restored
- **AND** projected reference points, effective pixel bends and buffered drawing bounds are regenerated, not serialized as source identity or canonical geometry.

#### Scenario: Reject invalid meta-series snapshot fields atomically
- **WHEN** a document has duplicate IDs, invalid member/edge references, misaligned saved bindings, invalid axes, malformed own numeric fields or unsupported visual data
- **THEN** restore reports the offending kind/record/field and leaves the current chart, bindings and view unchanged
- **AND** no partial meta-series or stale source identities are published.
