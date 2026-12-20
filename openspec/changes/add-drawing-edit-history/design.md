## Context
DearCyFi charts own an ordered collection of `InteractiveTool` drawings (currently `RangeBoxTool`). The `add-chart-persistence` change added kind-dispatched capture and restore handlers (`_DRAWING_CAPTURE`, `DRAWING_VALIDATORS`, restore tables) that convert a drawing to and from a JSON-compatible record holding canonical source-time geometry, options, and display fields. There is no selection, clipboard, keyboard routing, or undo today. `examples/ctrl_z_probe.py` showed that `context.is_key_down` and `context.is_key_pressed(key, repeat=False)` reliably detect Ctrl+Z/Y/C/V/X. Ctrl+A is detectable but deliberately unused.

Future drawing kinds such as Fibonacci retracements must gain undo, copy, and persistence without changes to the history engine.

Terminology: an **interactive tool** is an `InteractiveTool` subclass (`src/dearcyfi/range_box_tools.py`), such as `RangeBoxTool` or a future Fibonacci tool. These specs call one a "drawing" when it is saved, matching the document's `drawings` collection and `DrawingRecord`. Indicator series such as SMA are not interactive tools.

## Goals / Non-Goals
- Goals:
  - Provide linear undo/redo for every committed drawing change on a chart, kind-agnostic, persisted with the chart.
  - Provide click and Ctrl+click multi-selection, group move, copy/cut/paste, and delete for drawings.
  - Route keyboard shortcuts predictably when several charts exist.
  - Provide a history dialog that can jump to any point and lists the chart's active tools with per-tool delete and Delete All Tools.
- Non-Goals:
  - Recording series, indicators, collapse/time state, zoom, pan, or axis changes.
  - Branching (tree) history or merging histories across charts.
  - OS clipboard integration or cross-process paste.
  - Persisting selection or clipboard contents.
  - Selecting, copying, or deleting indicator series such as SMA. Selection, clipboard, and history apply only to `InteractiveTool` drawings (`RangeBoxTool` and future subclasses).
  - Select all (Ctrl+A), Shift+click selection, and rubber-band (marquee) selection. Selection is intentionally minimal because heavier selection behavior has been troublesome in other charting tools.
  - Group resize. Resizing from a handle affects only the tool being dragged.

## Decisions

### Record-based entries, not command objects
- Decision: each history entry stores, per affected drawing, a `before` and `after` drawing record (or `null` for absent) plus the drawing's collection index. Undo applies `before`; redo applies `after`. Applying a record reuses the persistence restore handler for that kind. Applying `null` disposes the drawing.
- Why: the persistence handlers already define a complete, validated, GUI-independent description of a drawing. Reusing them makes history automatically cover new kinds, keeps saved history validatable by the same codec, and avoids per-operation inverse logic.
- Alternatives: per-operation command classes (`MoveCommand`, `ResizeCommand`). These need per-kind inverse code and their own serialization, and they drift from persistence.

### Chart-owned last-committed record cache for "before" state
- Decision: the chart caches each drawing's last committed record. When a tool reports a committed edit, the chart captures the new record, pairs it with the cached record as `before`, records the entry only if they differ, and updates the cache.
- Why: tools only need to emit the existing committed-geometry signal, extended to style and option changes. They do not need to know about history. A zero-delta drag records nothing.

### Entry granularity and grouping
- One completed interactive drag produces exactly one entry, recorded on release. Live dragging frames are never recorded.
- Multi-drawing operations (group move, delete selection, cut, paste, Remove All Boxes, and the dialog's Delete All Tools) produce one grouped entry, so one undo reverts the whole operation.
- Selection changes are not history entries.
- Programmatic chart commands (`add_box`, `remove_all_boxes`, geometry/style setters) record entries. Snapshot restore and history application do not record entries. A chart-level `suspend_history()` context manager lets host code perform unrecorded bulk setup. If any drawing changed while it was active, history is cleared on exit.
- A new entry after one or more undos discards the redo tail (linear history).

### Time collapse
- Decision: history stores only canonical records, meaning source-time X anchors and axis-space Y values. Rendered or collapsed plot X never appears in an entry.
- A drag on a collapsed chart already expands its rendered X through the active map before committing source geometry. The entry is captured after that commit, so it holds real timestamps.
- Undo and redo apply the stored source record directly. They never re-derive source time from plot X. The tool then calls `refresh_projection()` for whatever collapse state is current, so an entry recorded while collapsed replays correctly when uncollapsed, and the reverse.
- Collapse toggles, gap-map changes from streaming, and candle replacement are not history entries and do not invalidate entries. Undo does not change the collapse state.
- No-op detection and saved-history consistency checks compare source records, not rendered coordinates, so map rounding cannot create false entries or false mismatches.
- The dialog's geometry summaries and entry labels show source dates.
- A move while collapsed shifts every rendered anchor by the same plot-X delta, then expands each anchor independently through the map. If the box crosses into a region with different gaps, such as across a weekend or holiday, its source-time width can change: it keeps the same number of visible bars, not the same wall-clock span. This is intended, and the entry records the actual resulting source geometry. Undo restores the exact prior source anchors regardless of how the map treats either region.
- Group moves while collapsed follow the same rule per tool. Tools keep their visual arrangement in the collapsed view, but their relative source-time offsets can change if they cross different gaps.
- An anchor dropped exactly on a collapsed gap boundary expands using the existing map's boundary rule. The committed source value is what history stores, so replay is deterministic.
- If the map changes between recording and redo, for example because streaming extended it, redo still applies the stored source anchors. The rendered position may then differ from what was seen at drag time, but the source geometry is identical.

### Limit and warning
- Default `max_history_entries = 1000`, configurable per chart. When the limit is exceeded, the oldest entries are dropped. While more than 800 entries are retained (`history_warning_threshold`, default 800), each newly recorded entry emits a `DrawingHistoryCapacityWarning` through `warnings.warn` and the chart status/log path. The warning gives the count and limit and suggests raising `max_history_entries`.

### Tool ID reservation
- Decision: ID allocation (`_next_tool_id`) and explicit-ID validation treat every ID referenced by any retained history entry as reserved, even if that drawing is currently deleted.
- Why: undoing a delete must recreate the drawing with its original ID without colliding with a newer drawing.

### Selection model
- `InteractiveTool` gains a `selected` property and a selection-visual hook. The chart owns an ordered selection set of tool IDs.
- A plain click on a drawing's body or handle selects only that drawing. Ctrl+click adds the drawing to the selection, or removes it if it is already selected. Shift+click has no selection meaning. A press-release on empty plot area without dragging clears the selection, so panning does not clear it. There is no select-all command.
- Starting a drag on an unselected drawing (without Ctrl) selects only that drawing. Starting a drag on an already selected drawing keeps the current selection.
- Selected drawings render a distinct highlight, such as a thicker outline and visible handles, without changing persisted display colors.
- Deleting, undoing, or restoring away a selected drawing removes it from the selection.

### Group move
- Decision: dragging the body (move region) of a selected drawing moves every selected drawing by the same on-screen delta. Dragging a resize handle resizes only that drawing, even if others are selected.
- Each selected tool stores its own drag-start backup geometry when the group drag begins. Every frame applies the cumulative delta to each backup, following the existing backup-plus-cumulative-delta rule.
- X: the rendered plot-X delta is applied to each tool's rendered anchors and then expanded through the active collapse map into source time, exactly like a single-tool move.
- Y: tools on the dragged tool's Y axis receive the same plot-Y delta. Tools on other Y axes receive the equivalent pixel delta converted into their own axis, so the group moves together visually.
- If any tool in the group would violate its own constraints, such as minimum size or valid finite geometry, that frame's group geometry is rejected and every tool stays at the last valid frame.
- Release records one grouped history entry containing every tool that actually moved.

### Active chart and keyboard routing
- Decision: an application-level registry (per `dcg.Context`) tracks one active DearCyFi chart. A chart becomes active when the user clicks inside its plot, including clicking or dragging one of its drawings. Shortcuts act only on the active chart, even after the mouse leaves it.
- Shortcuts: Ctrl+Z undo; Ctrl+Y and Ctrl+Shift+Z redo; Ctrl+C copy; Ctrl+X cut; Ctrl+V paste; Delete deletes the selected drawings. Ctrl+A is deliberately not bound.
- Detection: use DearCyGui key-press handlers bound once per context, or the `is_key_pressed(repeat=False)` polling pattern from `ctrl_z_probe.py`. Implementation chooses whichever works reliably with the custom DearCyGui build and does not require editing the host render loop. Each physical press acts once; key repeat does not repeat undo.
- Suppression: shortcuts are ignored while any text input or other keyboard-capturing widget has focus, such as the Gaps n' Chunks dialog, a color picker text field, or a file popup, and while a modal DearCyFi popup is open.
- An in-progress drag blocks undo, redo, delete, cut, and paste on that chart.

### Clipboard
- An in-process clipboard (module-level, per `dcg.Context`) holds a tuple of drawing records plus the source chart identity. Copy does not change history. Cut is copy plus one grouped delete entry.
- Paste creates new drawings with freshly allocated IDs. The pasted group keeps its relative arrangement. If the group's source bounds overlap the destination's visible view, it is offset by 2% of the visible X and Y span for each successive paste of the same clipboard contents. Otherwise, it is translated so its bounds are centered in the visible view. Y offsets apply in each record's own Y-axis space. Pasted drawings become the new selection.
- Paste into a chart without candles fails clearly without changing history.

### History dialog
- A right-click menu item, **Drawing History...**, opens a chart-owned, non-modal popup. It is reused if it is already open. It has two sections: **Active Tools** and **History**.
- **Active Tools** lists every interactive tool currently on the chart in collection order. Each row shows the tool ID, kind, and a short geometry summary, such as source start and end date/time and price range, and has a **Delete** button. Deleting a row removes that one tool and records one undoable entry. A **Delete All Tools** button below the list asks for confirmation, then removes every interactive tool on the chart as one grouped, undoable entry. Series and indicators are unaffected. Selected tools are marked in the list, but the list does not change the selection.
- **History** rows show sequence number, label (for example, `Move range-box-3`, `Resize range-box-3`, `Move 3 drawings`, `Delete 2 drawings`, `Paste 3 drawings`, `Delete all tools`), and local time. A sentinel row, `Initial state`, represents position 0.
- The current position is highlighted. Redo entries after the current position are dimmed. Clicking a row undoes or redoes to that point as one jump, without creating a new entry.
- History buttons: **Undo**, **Redo**, and **Clear History**. Clear History requires confirmation, does not change drawings, and releases reserved IDs. Its label and confirmation text make clear that it differs from Delete All Tools.
- Both sections refresh whenever tools or history change.
- The context menu also gets **Undo `<label>`** and **Redo `<label>`** items. They are disabled when unavailable.

### Persistence (document v2)
- The chart document advances to `version: 2` with a required top-level `history` object: `{ "limit": int, "position": int, "entries": [ { "label": str, "time": float, "changes": [ { "id": str, "index": int, "before": DrawingRecord|null, "after": DrawingRecord|null } ] } ] }`.
- Validation uses the existing drawing validators for every embedded record. It checks that `position` is within range, each change actually differs, and the history is consistent with saved drawings: replaying `before` from the current drawings backward to position 0, and `after` forward to the end, must be well-formed with no ID collisions.
- Version 1 documents open through an explicit validating migration that adds empty history. Save always writes version 2.
- History restores inside the existing staging transaction. A failed open leaves the current chart's history unchanged.

### Recovering from a bad saved history
- Decision: drawing positions take priority over history. The document envelope, series, indicators, and `drawings` are validated first, exactly as in version 1. A problem there still rejects the whole open. History is validated separately afterward. Any history problem, whether it is malformed (bad shape, unknown kind, invalid embedded record, out-of-range position) or inconsistent with the saved drawings (state mismatch, missing tool, ID collision), discards the entire history. The chart then opens with its saved drawings and an empty history.
- Why: losing undo is inconvenient, but losing interactive-tool positions is worse. Partial history recovery adds complexity for little value.
- A missing `history` key or a `history` value of the wrong type in a v2 document counts as a history problem. Bytes that cannot be parsed as JSON at all still reject the open, because no drawings can be read.
- User feedback: the open succeeds, and the chart status path and a `DrawingHistoryDiscardedWarning` report that history was discarded. The message includes the first failing field path and the diagnostic file location.
- Diagnostic dump: on discard, DearCyFi writes a UTF-8 JSON report atomically to a diagnostics directory. The default is `<platform user log dir>/DearCyFi/history-diagnostics/`, and it can be configured per chart or application. File names use a timestamp plus the source file's base name. The report contains:
  - DearCyFi version, document format and version, source path, and open time
  - every validation failure found (field path, entry index, change index, tool ID, kind, and message), not only the first one
  - the consistency-replay trace: the step at which replay diverged, plus the expected and actual drawing records at that step
  - the saved drawings and the original raw `history` object, byte-for-byte as parsed, so it can be replayed later
  The report is also logged through `logging.getLogger("dearcyfi.history")` at WARNING with the same summary. A failure to write the report is logged but never fails the open.
- The discarded history is not kept in memory. Saving the reopened chart writes the new, empty-based history. The diagnostic report is the only remaining copy of the old history, and the warning says so.
- `suspend_history()` must not create this mismatch. Leaving the context manager clears history if any drawing changed while suspended, so DearCyFi never saves history that is out of step with its drawings.

## Risks / Trade-offs
- File growth: 1,000 entries × small records is well under the 64 MiB limit, but drawings with large option payloads could grow. Mitigation: the limit plus warnings, and records store definitions only, not computed results.
- Keyboard capture conflicts with host widgets. Mitigation: focus-based suppression, active-chart routing, and tests with text inputs.
- Applying records through restore handlers may rebuild a drawing's GUI children on each undo. Mitigation: kinds may optionally apply a record in place, such as `set_geometry` for geometry-only diffs. Otherwise, dispose and recreate at the same index and ID.
- Version bump: older DearCyFi builds cannot open v2 files. This is acceptable under the existing version policy, which rejects unknown versions without a partial open.

## Migration Plan
1. Archive `add-chart-persistence` so `chart-persistence` exists in `openspec/specs/`.
2. Ship the v2 reader with the v1-to-v2 migration before any writer emits v2.
3. Rollback: reverting the change leaves v2 files unreadable by v1 readers, which reject them clearly. v1 files remain readable.

## Keyboard Mechanism Status

`examples/ctrl_z_probe.py` demonstrates context polling for several Ctrl
shortcuts in a host render loop. The prototype `process_context_keyboard()`
is not installed as a per-context handler and has not established reliable
text-focus or modal suppression. Delete, Ctrl+Shift+Z, Ctrl during clicks,
and integration without host render-loop changes remain to be verified.

## Open Questions
- None at this time.
