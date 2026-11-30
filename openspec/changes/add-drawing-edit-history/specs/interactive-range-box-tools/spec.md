## ADDED Requirements

### Requirement: Selectable Interactive Tools
The interactive tool contract SHALL expose a `selected` state and a selection-visual update hook. Each concrete tool SHALL report clicks and drag starts on its interaction regions to its chart so the chart can apply selection rules, without exposing invisible-button plumbing.

#### Scenario: Highlight a selected range box
- **WHEN** the chart marks a range box as selected
- **THEN** the box renders a selection highlight and its interaction regions remain usable
- **AND** its persisted display colors are unchanged

#### Scenario: Click a handle
- **WHEN** the user clicks a range-box corner handle without dragging
- **THEN** the chart receives a selection request for that box with whether Ctrl was held

### Requirement: Committed Edit Reporting
Each interactive tool SHALL notify its owning chart exactly once for every committed change to its geometry, options, or display fields, including completed drags, programmatic setters, and style edits. Tools SHALL NOT notify the chart for live drag frames or for changes applied by history or snapshot restore.

#### Scenario: Drag release notifies once
- **WHEN** a range-box drag is released at new geometry
- **THEN** the chart receives exactly one committed-edit notification for that box

#### Scenario: Restore does not notify
- **WHEN** undo applies a prior record to a range box
- **THEN** no committed-edit notification is emitted for that application
