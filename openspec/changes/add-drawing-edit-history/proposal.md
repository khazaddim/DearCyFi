# Change: Add drawing selection, clipboard, and undo/redo edit history

## Why
Technical drawings (range boxes today; Fibonacci retracements, trend lines, and other tools later) can be added, moved, resized, restyled, and bulk-removed, but a mistaken edit cannot be reverted, drawings cannot be selected, copied, or individually deleted, and the edit trail is lost when a chart is saved. `examples/ctrl_z_probe.py` confirmed DearCyGui can detect the Ctrl shortcuts needed for a standard editing workflow.

## What Changes
- Add a generic **selected state** to interactive tools, a chart-owned selection set, and highlighted selection visuals. A plain click selects one tool, Ctrl+click adds or removes a tool, and clicking empty plot clears the selection. There is no Ctrl+A, Shift+click, or marquee selection.
- Add **group move**: dragging the body of a selected tool moves all selected tools together, as one undoable entry. Resizing still affects only the dragged tool.
- Add an **active chart** concept so keyboard shortcuts route to exactly one chart: the chart the user last clicked.
- Add keyboard commands on the active chart: **Ctrl+Z** undo, **Ctrl+Y** (and Ctrl+Shift+Z) redo, **Ctrl+C** copy, **Ctrl+X** cut, **Ctrl+V** paste, and **Delete** to delete selected tools. Shortcuts are suppressed while a text input has keyboard focus.
- Add an in-process **drawing clipboard** shared by all DearCyFi charts in the application, holding kind-specific drawing records rather than GUI objects.
- Add a per-chart **drawing edit history** with linear undo/redo of drawing add, delete, move, resize, style, cut, paste, and bulk-remove operations. One completed drag produces one entry. The default limit is 1,000 entries; once more than 800 entries are retained, each new entry emits a warning recommending a larger limit.
- Make history kind-agnostic by recording before/after drawing records from the existing chart-persistence capture and restore handlers, so future drawing kinds participate by supplying those handlers and reporting committed edits.
- Add right-click menu items **Undo**, **Redo**, and **Drawing History...**. The dialog has an **Active Tools** list with a per-tool Delete button and a confirmed **Delete All Tools** button, plus a **History** list that marks the current position and jumps to any entry by undoing or redoing to that point.
- Persist the full undo **and** redo history and current position with Save Chart, and restore it on Open. **BREAKING (file format):** the chart document advances to version 2; version 1 files still open with empty history.
- History covers only drawings. Chart series, indicators, collapse state, zoom, and pan are not recorded.

## Impact
- Affected specs:
  - `drawing-edit-history` (new)
  - `drawing-selection-clipboard` (new)
  - `interactive-range-box-tools` (added: selectable tool contract, committed-edit reporting)
  - `chart-persistence` (added: persisted history, document version 2). This depends on `add-chart-persistence`, which should be archived first.
- Affected code: `src/dearcyfi/range_box_tools.py` (selection visuals, commit reporting), `src/dearcyfi/core.py` (selection, active chart, keyboard routing, history wiring, context menu, tool-ID reservation), `src/dearcyfi/_chart_document.py` and `src/dearcyfi/_chart_state.py` (v2 history codec, v1 migration, transactional restore), new `src/dearcyfi/_drawing_history.py` and `src/dearcyfi/_drawing_history_dialog.py`, demo technical-analysis controls, tests, and the `technical-indicator-drag-tools` and `chart-persistence` skills.
