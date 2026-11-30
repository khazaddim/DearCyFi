## ADDED Requirements

### Requirement: Per-Chart Drawing Edit History
Each DearCyFi chart SHALL maintain a linear undo/redo history of committed changes to its interactive drawings. Each entry SHALL record, for every affected drawing, its stable ID, collection index, and kind-specific before and after records, where an absent record represents non-existence. History SHALL NOT record series, indicators, collapse or time state, zoom, pan, axis changes, or selection changes.

#### Scenario: Record a completed move
- **WHEN** the user drags a range box body and releases it at a new position
- **THEN** exactly one history entry labeled as a move of that drawing is recorded
- **AND** no entries are recorded for intermediate drag frames

#### Scenario: Record a resize and a style change
- **WHEN** the user resizes a drawing from a handle, then changes its color
- **THEN** two entries are recorded, one for the resize and one for the style change

#### Scenario: Ignore a no-op drag
- **WHEN** a drag is released with geometry identical to the drag-start geometry
- **THEN** no history entry is recorded

#### Scenario: Ignore non-drawing changes
- **WHEN** the user pans, zooms, collapses time, adds an SMA, or reloads candles
- **THEN** the drawing history is unchanged

### Requirement: Undo and Redo Drawing Changes
The chart SHALL provide undo and redo operations that restore drawings to the before or after state of the current entry, including recreating deleted drawings with their original IDs, kinds, geometry, options, display fields, and collection order. A new recorded entry after one or more undos SHALL discard the redo entries. Undo and redo SHALL NOT themselves record entries.

#### Scenario: Undo and redo a move
- **WHEN** a drawing is moved and the user presses Ctrl+Z
- **THEN** the drawing returns to its prior source-time geometry
- **WHEN** the user then presses Ctrl+Y
- **THEN** the drawing returns to the moved geometry

#### Scenario: Undo a delete
- **WHEN** a selected drawing is deleted and then undone
- **THEN** the drawing reappears with its original ID, kind, geometry, options, display colors, and collection position
- **AND** it remains independently interactive

#### Scenario: New edit discards redo
- **WHEN** the user undoes two entries and then moves a drawing
- **THEN** the two undone entries are no longer available to redo

#### Scenario: Undo across collapse state
- **WHEN** a drawing is moved on a collapsed chart, collapse is toggled off, and the move is undone
- **THEN** the drawing returns to its prior source-time anchors
- **AND** renders correctly for the current collapse state

#### Scenario: Resize while collapsed, then undo after uncollapsing
- **WHEN** time is collapsed, a box is resized, and collapse is then turned off
- **THEN** the box renders at the resized source-time anchors on the uncollapsed chart
- **WHEN** the user presses Ctrl+Z
- **THEN** the box returns to its exact pre-resize source-time anchors and Y values
- **AND** the chart stays uncollapsed
- **WHEN** the user re-collapses time and presses Ctrl+Y
- **THEN** the resized source anchors are reapplied and projected through the current collapse map

#### Scenario: Move across differently gapped regions while collapsed
- **WHEN** time is collapsed and a box spanning weekday bars is moved so it straddles a collapsed weekend gap
- **THEN** its committed source anchors are each expanded through the collapse map, so its source-time width includes the gap
- **AND** after uncollapsing, it covers the same candles it covered in the collapsed view
- **WHEN** the user presses Ctrl+Z, collapsed or not
- **THEN** the box returns to its exact pre-move source anchors and original source width

#### Scenario: Undo or redo while dragging or with empty history
- **WHEN** undo or redo is requested during an active drag on that chart or when no entry is available
- **THEN** the request is ignored without error and drawings are unchanged

### Requirement: Grouped Multi-Drawing Entries
Operations affecting several drawings at once, including a group move, deleting a selection, cut, paste, Remove All Boxes, and the dialog's Delete All Tools, SHALL record a single grouped entry so one undo reverses the entire operation.

#### Scenario: Undo a multi-delete in one step
- **WHEN** three Ctrl+clicked drawings are deleted with the Delete key and the user presses Ctrl+Z once
- **THEN** all three drawings reappear in their original order

#### Scenario: Undo Remove All Boxes
- **WHEN** Remove All Boxes removes four boxes and the user undoes once
- **THEN** all four boxes are restored

### Requirement: Kind-Agnostic History Participation
History SHALL capture and apply drawing state only through each drawing kind's registered snapshot capture and restore handlers. Any drawing kind that has those handlers and reports committed edits to its chart SHALL participate in undo, redo, clipboard, and saved history without changes to the history engine.

#### Scenario: Add a future drawing kind
- **WHEN** a new drawing kind, such as a Fibonacci retracement, registers capture, validation, and restore handlers and emits committed-edit notifications
- **THEN** its moves, resizes, deletes, and pastes are undoable and saved with history
- **AND** no history-specific code for that kind is required

#### Scenario: Reject an unserializable drawing
- **WHEN** a chart-managed drawing kind lacks a capture handler
- **THEN** registering it with a history-enabled chart fails clearly
- **AND** history is unchanged

### Requirement: Reserved Drawing IDs
Tool ID allocation and explicit-ID validation SHALL treat every drawing ID referenced by any retained history entry as reserved, so undoing a delete never collides with a newer drawing.

#### Scenario: New drawing after a delete
- **WHEN** `range-box-3` is deleted and a new box is then added
- **THEN** the new box receives an ID other than `range-box-3`
- **AND** undoing the delete restores `range-box-3` alongside the new box

### Requirement: History Capacity Limit and Warning
Each chart SHALL bound history to a configurable maximum number of entries, defaulting to 1000, by dropping the oldest entries. While more than a configurable warning threshold of entries is retained, defaulting to 800, recording each new entry SHALL emit a warning stating the current count and limit and recommending a larger limit.

#### Scenario: Exceed the warning threshold
- **WHEN** a drawing move records entry number 801 with the default settings
- **THEN** a capacity warning is emitted for that entry
- **AND** another warning is emitted for each subsequent recorded entry while more than 800 entries are retained

#### Scenario: Exceed the maximum
- **WHEN** an entry is recorded while 1000 entries are retained
- **THEN** the oldest entry is discarded and the new entry is retained
- **AND** undo cannot go further back than the oldest retained entry

### Requirement: Undo and Redo Menu Items
The chart's right-click menu SHALL provide **Undo** and **Redo** items that name the operation they will perform and are disabled when unavailable.

#### Scenario: Menu reflects history
- **WHEN** the last entry is a move of `range-box-2` and nothing has been undone
- **THEN** the menu shows an enabled Undo item naming that move and a disabled Redo item

### Requirement: Active Tools List in the History Dialog
The **Drawing History...** dialog SHALL list every interactive tool currently on the chart in collection order, showing its ID, kind, a short geometry summary, and whether it is selected. Each row SHALL provide a Delete action that removes that tool as one undoable entry. A confirmed **Delete All Tools** action SHALL remove every interactive tool as one grouped, undoable entry without affecting series or indicators.

#### Scenario: Delete one tool from the list
- **WHEN** the dialog lists three boxes and the user clicks Delete on `range-box-2`
- **THEN** only `range-box-2` is removed and the list shows the remaining two boxes
- **AND** a history entry is recorded that undo can reverse

#### Scenario: Delete all tools
- **WHEN** the user clicks Delete All Tools and confirms
- **THEN** every interactive tool is removed in one history entry, and candles and indicators are unchanged
- **WHEN** the user cancels the confirmation instead
- **THEN** no tools are removed and no entry is recorded

#### Scenario: List reflects undo and canvas edits
- **WHEN** a tool is added, moved, deleted with the Delete key, or restored by undo while the dialog is open
- **THEN** the Active Tools list updates to match the chart

#### Scenario: Clear History is distinct from Delete All Tools
- **WHEN** the user confirms Clear History
- **THEN** tools remain on the chart and only history entries are removed

### Requirement: Drawing History Dialog
The chart's right-click menu SHALL provide **Drawing History...**, which opens one chart-owned, non-modal dialog. The dialog SHALL list an initial-state row and each retained entry with its label and time, highlight the current position, and distinguish redo entries. Selecting a row SHALL undo or redo to that position without recording a new entry. The dialog SHALL provide Undo, Redo, and a confirmed Clear History action, and SHALL refresh when history changes.

#### Scenario: Jump to an earlier point
- **WHEN** the dialog lists five entries at position 5 and the user selects entry 2
- **THEN** entries 5, 4, and 3 are undone in order
- **AND** entry 2 is highlighted as the current position, with entries 3 through 5 shown as redo entries

#### Scenario: Jump forward again
- **WHEN** the user then selects entry 4
- **THEN** entries 3 and 4 are redone and the current position is entry 4

#### Scenario: Clear history
- **WHEN** the user confirms Clear History
- **THEN** all entries are removed, drawings are unchanged, and previously reserved IDs are released
- **WHEN** the user cancels the confirmation
- **THEN** history is unchanged

#### Scenario: Reopen the dialog
- **WHEN** **Drawing History...** is chosen while that chart's dialog is already open
- **THEN** the existing dialog is focused rather than duplicated
