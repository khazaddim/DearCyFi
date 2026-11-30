## ADDED Requirements

### Requirement: Drawing Selection
Each chart SHALL maintain an ordered selection of its interactive drawings. A plain click on a drawing's body or handle SHALL select only that drawing. Ctrl+click SHALL add an unselected drawing to the selection or remove an already selected drawing from it. A click on empty plot area without dragging SHALL clear the selection. DearCyFi SHALL NOT provide select-all, Shift+click, or marquee selection.

#### Scenario: Select and multi-select
- **WHEN** the user clicks box A, then Ctrl+clicks box B
- **THEN** both A and B are selected and highlighted
- **WHEN** the user Ctrl+clicks box A again
- **THEN** only B remains selected
- **WHEN** the user plain-clicks box A
- **THEN** only A is selected

#### Scenario: No select-all or Shift selection
- **WHEN** the user presses Ctrl+A or Shift+clicks a drawing
- **THEN** Ctrl+A does not change the selection
- **AND** Shift+click behaves like a plain click

#### Scenario: Clear by clicking empty space without clearing on pan
- **WHEN** the user clicks empty plot area without dragging
- **THEN** the selection is cleared
- **WHEN** the user instead pans the plot by dragging empty area
- **THEN** the selection is unchanged

#### Scenario: Selected drawing removed
- **WHEN** a selected drawing is deleted, undone away, or removed by an Open
- **THEN** it is no longer in the selection and no stale highlight remains

### Requirement: Group Move of Selected Drawings
Dragging the move region of a selected drawing SHALL move every selected drawing by the same visual delta. Dragging an unselected drawing without Ctrl SHALL first select only that drawing and move it alone. Dragging a resize handle SHALL resize only that drawing. A group move SHALL record one grouped history entry on release.

#### Scenario: Move a selected group
- **WHEN** boxes A and B are selected and the user drags A's body
- **THEN** A and B move together by the same on-screen delta, keeping their relative arrangement
- **AND** on release one entry is recorded, and one undo returns both boxes

#### Scenario: Drag an unselected drawing
- **WHEN** boxes A and B are selected and the user drags unselected box C's body
- **THEN** only C is selected and only C moves

#### Scenario: Resize within a selection
- **WHEN** boxes A and B are selected and the user drags A's corner handle
- **THEN** only A is resized and B is unchanged

#### Scenario: Group move on collapsed time and mixed Y axes
- **WHEN** a selected group containing a Y1 box and a Y2 box is moved on a collapsed chart
- **THEN** each box's source-time anchors are derived from its moved rendered anchors through the active collapse map
- **AND** both boxes move together visually on screen

#### Scenario: Group constraint violation
- **WHEN** a group-move frame would make any selected drawing invalid
- **THEN** that frame is rejected for the whole group and every drawing stays at its last valid geometry

### Requirement: Selection Presentation and Scope
Selected drawings SHALL render with a distinct highlight that does not change their persisted display fields. Selection changes SHALL NOT be recorded in history or saved with the chart.

#### Scenario: Save with a selection
- **WHEN** a chart with two selected drawings is saved and reopened
- **THEN** the drawings keep their saved colors and reopen unselected
- **AND** selecting them did not add history entries

### Requirement: Active Chart Keyboard Routing
DearCyFi SHALL track at most one active chart per DearCyGui context. A chart SHALL become active when the user clicks inside its plot, including clicking or dragging one of its drawings. Drawing keyboard shortcuts SHALL act only on the active chart, once per physical key press, without key-repeat. They SHALL be ignored while a text input or other keyboard-capturing widget has focus or while a DearCyFi modal popup is open.

#### Scenario: Two charts
- **WHEN** the user clicks a drawing on chart A, moves the mouse over chart B, and presses Delete
- **THEN** the selected drawing on chart A is deleted and chart B is unchanged

#### Scenario: Typing in a text field
- **WHEN** a text input such as a dialog field has keyboard focus and the user presses Ctrl+Z, Ctrl+V, or Delete
- **THEN** no drawing command runs and the text widget receives the key

#### Scenario: Held key
- **WHEN** the user holds Ctrl+Z
- **THEN** exactly one undo is performed for that press

### Requirement: Drawing Keyboard Commands
On the active chart, DearCyFi SHALL map **Ctrl+Z** to undo, **Ctrl+Y** and **Ctrl+Shift+Z** to redo, **Ctrl+C** to copy, **Ctrl+X** to cut, **Ctrl+V** to paste, and **Delete** to delete the selected drawings. Ctrl+A SHALL NOT be bound. Each command SHALL also be available programmatically on the chart.

#### Scenario: Delete a multi-selection
- **WHEN** the user Ctrl+clicks three drawings and presses Delete
- **THEN** all three drawings are removed in one history entry
- **AND** candles and other series are unchanged

#### Scenario: Delete with no selection
- **WHEN** Delete is pressed with an empty selection
- **THEN** nothing changes and no history entry is recorded

### Requirement: In-Process Drawing Clipboard
DearCyFi SHALL provide one in-process drawing clipboard per DearCyGui context, shared by all charts. Copy SHALL store detached kind-specific drawing records for the selected drawings in collection order without changing history. Cut SHALL copy and then delete the selection as one history entry. The clipboard SHALL NOT hold GUI objects, SHALL NOT use the operating-system clipboard, and SHALL NOT be saved with the chart.

#### Scenario: Copy is unaffected by later edits
- **WHEN** a box is copied and then moved
- **THEN** pasting creates a box with the geometry the box had when it was copied

#### Scenario: Cut and undo
- **WHEN** two selected drawings are cut and the cut is undone
- **THEN** both drawings are restored with their original IDs
- **AND** the clipboard still contains them

### Requirement: Paste Drawings
Paste SHALL create independent drawings from the clipboard records with newly allocated IDs on the active chart. It SHALL preserve each drawing's kind, options, display fields, and Y-axis assignment and the group's relative arrangement. Pasted drawings SHALL become the selection, and paste SHALL record one grouped history entry.

#### Scenario: Paste preserves drawing definitions
- **WHEN** a Y2-assigned box with custom colors is copied and pasted
- **THEN** the pasted box uses Y2 and the same colors and options under a new ID

### Requirement: Paste Placement
If the clipboard group overlaps the destination chart's visible view, paste SHALL offset it by a small fraction of the visible span for each successive paste. Otherwise, paste SHALL translate the group so its bounds are centered in the visible view.

#### Scenario: Paste on the same chart
- **WHEN** a box is copied and pasted twice on the same chart
- **THEN** two new boxes exist with distinct new IDs, each visibly offset from the previous one
- **AND** one undo removes only the most recent paste

#### Scenario: Paste onto another chart
- **WHEN** drawings copied from chart A are pasted on chart B whose visible time range does not include them
- **THEN** they appear centered in chart B's visible view with their relative arrangement preserved
- **AND** chart A is unchanged

#### Scenario: Paste without candles or with an empty clipboard
- **WHEN** paste is invoked on a chart without candles or with an empty clipboard
- **THEN** no drawings are created, history is unchanged, and a clear status message is reported for the missing-candle case
