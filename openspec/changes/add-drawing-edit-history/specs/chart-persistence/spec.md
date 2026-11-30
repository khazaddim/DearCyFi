## ADDED Requirements

### Requirement: Persist Drawing Edit History
The chart document SHALL be version 2 and SHALL contain a required `history` object with the history limit, current position, and ordered entries. Each entry SHALL include a label, a time, and changes containing each drawing ID, collection index, and before/after drawing records or `null`. Save SHALL store both undo and redo entries. Open SHALL restore the drawings, history, and current position within the existing restore transaction so that undo and redo continue immediately after opening.

#### Scenario: Undo immediately after reopening
- **WHEN** a chart with a moved box and one undone (redoable) resize is saved and reopened
- **THEN** Ctrl+Z undoes the move and Ctrl+Y can redo through the saved resize
- **AND** the history dialog shows the same entries and current position

#### Scenario: Open a version 1 document
- **WHEN** a valid version 1 chart document is opened
- **THEN** it is migrated with explicit validation to an empty history and opens normally
- **AND** a subsequent Save writes version 2

#### Scenario: Open drawings when saved history is invalid or inconsistent
- **WHEN** a document's chart data and drawings are valid but its history is missing or malformed, contains an unknown drawing kind, an invalid embedded record, an out-of-range position, or an ID collision, or is inconsistent with the saved drawings
- **THEN** Open succeeds and restores every saved drawing at its saved geometry with an empty history
- **AND** the user is warned that history was discarded, with the first failing field path and the diagnostic report location

#### Scenario: Write a history diagnostic report
- **WHEN** saved history is discarded during Open
- **THEN** DearCyFi writes a JSON diagnostic report containing the DearCyFi and document versions, source path, every validation failure with its field path, the replay step where consistency failed with expected and actual records, the saved drawings, and the original history object
- **AND** logs the same summary to the `dearcyfi.history` logger
- **AND** a failure to write the report is logged without failing the Open

#### Scenario: Invalid drawings still reject the document
- **WHEN** the document envelope, series, indicators, or saved drawings are invalid
- **THEN** Open reports the problem and leaves the current chart, including its history, unchanged

#### Scenario: Failed open preserves history
- **WHEN** Open fails during staging or publication
- **THEN** the original chart's drawings, selection-independent history, and current position remain usable

#### Scenario: Successful open replaces history
- **WHEN** a snapshot is opened over a chart with existing history
- **THEN** the previous history, selection, and reserved IDs are replaced by those derived from the opened document
