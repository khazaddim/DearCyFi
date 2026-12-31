**Checklist labels:** **[Implementation gap]** = code or documentation still
missing; **[Acceptance test]** = verification still to add or run. Some
acceptance tests depend on implementation gaps listed below.

## 0. Prerequisites

- [x] 0.1 Archive `add-chart-persistence` so the `chart-persistence` capability exists in `openspec/specs/`, then re-run strict validation for this change.
- [ ] 0.2 **[Implementation gap]** Promote `examples/ctrl_z_probe.py` findings: confirm Delete, Ctrl+Shift+Z, and Ctrl-held-during-click detection, text-input focus detection (for example, `context.is_any_item_active` or the focused-item state), and whether key handlers or per-frame polling work without editing host render loops. Record the chosen mechanism in `design.md`.

## 1. History engine

- [x] 1.1 Add `src/dearcyfi/_drawing_history.py` with entry and change dataclasses, a linear stack with position, grouping, a redo-tail discard, an oldest-entry drop at `max_history_entries` (default 1000), and `DrawingHistoryCapacityWarning` emitted for each new entry while more than `history_warning_threshold` entries (default 800) are retained.
- [x] 1.2 Apply changes through the kind capture and restore handlers, with in-place geometry application when supported and dispose/recreate at the original index and ID otherwise. Suppress recording while applying, and support multi-step jumps.
- [x] 1.3 Wire the chart: last-committed record cache, `undo()`, `redo()`, `jump_to(position)`, `clear_history()`, `suspend_history()`, history-change listeners, and reserved-ID handling in `_next_tool_id` and explicit-ID validation.
- [ ] 1.4 **[Implementation gap]** Record grouped entries for `add_box`, `remove_all_boxes`, and new delete, cut, and paste commands. Block undo, redo, and mutations during an active drag.

## 2. Tool contract

- [ ] 2.1 **[Implementation gap]** Extend `InteractiveTool` with `selected`, a selection-visual hook, selection-request reporting (with Ctrl state), committed-edit notification to the chart, and a group-move hook that applies a shared drag delta from the tool's own backup geometry and validates without committing.
- [x] 2.2 Update `RangeBoxTool`: click versus drag detection on body and handles, selection highlight, body drags routed to the chart's group move when selected, handle drags affecting only itself, one notification per drag release, setter, or style change, and no notifications during history or restore application.

## 3. Selection, keyboard, and clipboard

- [ ] 3.1 **[Implementation gap]** Add chart selection state and rules: plain click selects one, Ctrl+click adds or removes, empty click clears without clearing on pan, an unselected drag selects only that tool, and pruning on delete, undo, or open. Do not add select-all, Shift+click, or marquee selection.
- [ ] 3.2 **[Implementation gap]** Add group move: shared delta across selected tools, X through the collapse map, per-axis Y conversion via pixel delta, whole-group rejection of invalid frames, and one grouped entry on release.
- [ ] 3.3 **[Implementation gap]** Add the per-context active-chart registry (last clicked chart) and keyboard routing for Ctrl+Z, Ctrl+Y, Ctrl+Shift+Z, Ctrl+C, Ctrl+X, Ctrl+V, and Delete, with one action per press and suppression for text focus and modal popups. Leave Ctrl+A unbound.
- [ ] 3.4 **[Implementation gap]** Add the per-context in-process clipboard with copy, cut, and paste (new IDs, offset or centering, preserved Y axes and arrangement, pasted items selected).

## 4. UI

- [x] 4.1 Add **Undo `<label>`**, **Redo `<label>`**, and **Drawing History...** to the right-click menu, with enabled state synced from history.
- [ ] 4.2 **[Implementation gap]** Add `src/dearcyfi/_drawing_history_dialog.py`: a single non-modal chart-owned dialog. Its **Active Tools** section has rows with ID, kind, geometry summary, and selected marker, a per-row Delete button, and a confirmed Delete All Tools button. Its **History** section has an initial-state row, entries, current-position highlight, dimmed redo rows, click-to-jump, Undo, Redo, and a confirmed Clear History clearly distinct from Delete All Tools. Both sections refresh live. Dispose the dialog with the chart and after Open.
- [ ] 4.3 **[Implementation gap]** Add demo technical-analysis hints for selection, group move, Delete, and the history dialog, and keep provider widgets unaffected.

## 5. Persistence

- [ ] 5.1 **[Implementation gap]** Bump `VERSION` to 2, add the `history` validator using existing drawing validators, add consistency checks, and add an explicit v1-to-v2 migration. Validate history separately after the drawings so that a history problem only discards history.
- [x] 5.2 Capture history in `_chart_state.py` and restore it, including position and reserved IDs, in the staging transaction. Roll back on failure.
- [ ] 5.3 **[Implementation gap]** On a discarded history, emit `DrawingHistoryDiscardedWarning` and status feedback, and atomically write the JSON diagnostic report (all failures, replay trace, saved drawings, raw history) to the configurable diagnostics directory. Log through `dearcyfi.history`. Report-writing failures must not fail the open.
- [x] 5.4 Make `suspend_history()` clear history on exit if any drawing changed while suspended.

## 6. Documentation and skills

- [ ] 6.1 **[Implementation gap]** Document shortcuts, selection, clipboard scope, the history dialog, limits and warnings, and the v2 format in the user docs or README.
- [x] 6.2 Update `.github/skills/technical-indicator-drag-tools/SKILL.md` and `.github/skills/chart-persistence/SKILL.md`: new drawing kinds must implement selection visuals, report committed edits once, avoid notifying during restore, and use capture and restore handlers. Explain how this gives undo, redo, clipboard, and saved history.

## 7. Verification

- [ ] 7.1 **[Acceptance test]** Unit-test the history engine: recording, grouping, redo discard, limits, the warning beginning at entry 801, and jumps.
- [ ] 7.2 **[Acceptance test]** Test range-box move, resize, and style undo/redo on standard and collapsed time, including undo after toggling collapse, candle replacement, a collapsed move that crosses a gap (source width changes and exact undo), a drop on a gap boundary, and redo after the map was extended by streaming.
- [ ] 7.3 **[Acceptance test]** Test selection rules (plain click, Ctrl+click add and remove, Ctrl+A and Shift+click inert), pan-does-not-clear, multi-chart last-clicked routing, text-focus suppression, no key repeat, and no-op Delete.
- [ ] 7.4 **[Acceptance test]** Test group move: selected group moves together with one undo entry, unselected drag moves alone, handle resize affects one tool, collapsed time with mixed Y axes, and whole-group rejection of invalid frames.
- [ ] 7.5 **[Acceptance test]** Test copy-then-edit, cut and undo, same-chart cascading paste, cross-chart centered paste, and paste without candles.
- [ ] 7.6 **[Acceptance test]** Test reserved IDs after delete, add, and undo, and release of reserved IDs after Clear History.
- [ ] 7.7 **[Acceptance test]** Test v2 round trips with undo and redo tails, v1 migration, and failed-open history preservation. For each kind of malformed or inconsistent history, verify drawings open at saved geometry with empty history, a warning, and a complete diagnostic report; also test a report-write failure. Verify that invalid drawings still reject the open with no partial change.
- [ ] 7.8 **[Acceptance test]** Test the dialog: Active Tools rows, per-row Delete and its undo, Delete All Tools with confirm and cancel (series unaffected), live refresh after canvas edits and undo, history jump backward and forward, Clear History with confirm and cancel, and a single instance. Run the targeted range-box, persistence, and demo suites and a manual walkthrough.

Checklist reconciliation (2026-12-31): the history engine, range-box edits,
snapshot history transaction, and both skills are implemented. The remaining
unchecked work includes missing behavior as well as unverified acceptance:
keyboard integration/focus and empty-plot selection; generic tool/group hooks
and mixed-axis group movement; drag guards on direct mutations; dialog
confirmation and lifecycle; demo/dialog documentation; and history diagnostics
for all failures, replay traces and chart status. Verification tasks remain
unchecked where their complete listed coverage has not been demonstrated.
Acceptance dependencies: 7.3 follows 3.1/3.3; 7.4 follows 2.1/3.2; 7.5
follows 3.4; 7.7 follows 5.1/5.3; 7.8 follows 4.2 and includes the manual
demo walkthrough. The other acceptance items are primarily coverage gaps.
