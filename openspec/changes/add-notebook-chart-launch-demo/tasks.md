## 1. Establish the demo boundary and compatible environment

- [x] 1.1 After proposal approval, inspect the existing demo fixture, inspector and public chart APIs; reuse compatible helpers without coupling the new application to desktop-demo startup.
- [ ] 1.2 Establish a local Windows/CPython 3.11 environment with a compatible DearCyFi/custom DearCyGui pair; record exact versions and reproducible setup commands without changing core dependencies.
- [x] 1.3 Add the standalone application/notebook layout and optional demo-only Jupyter/ipywidgets requirements; keep existing desktop-demo entry points and requirements independent of notebook imports.

## 2. Implement the bounded synthetic handoff

- [x] 2.1 Define the versioned demo JSON document, UTC/time semantics, single-contract/run scope, record store, ordered per-chart series maps, window policy/IDs and optional precomputed analytics/diagnostics; keep it separate from chart persistence.
- [x] 2.2 Enforce the 8 MiB/10,000-record/256-window bounds in exporter and reader, validate structure/references and explicit unresolved IDs, and preserve null versus zero and duplicate-time row order.
- [x] 2.3 Implement deterministic fixture windows for all four close-change combinations, unchanged repeated rows, volume/count-only revisions, same early/late ID, missing early rows, invalid latest rows and eligibility boundary cases; retain all revisions and exclusion reasons.
- [x] 2.4 Supply zero-bid, crossed and one-sided quotes, equal-time distinct IDs, missing provider timestamps and known-unrendered/unresolved inputs; supply separately labeled synthetic broker-style/calculated-style IV and signed delta examples with explicit units and exact input IDs.
- [x] 2.5 Implement unique, exclusive, complete-before-launch exports with visible paths and no overwrite; retain snapshots for replay and never mutate a running viewer's input.

## 3. Implement the notebook launch controller

- [x] 3.1 Launch with `sys.executable`, absolute paths, an argument list and `shell=False`; expose PID, snapshot/log paths, state and exit code without depending on notebook working directory.
- [x] 3.2 Implement token-scoped starting/running/stopping/exited/failed states, rendered-frame readiness, 15-second startup timeout, nonblocking status updates and per-launch file logging.
- [x] 3.3 Prevent duplicate launches and dispose the prior controller on notebook-cell rerun; make repeated Stop safe, terminate asynchronously, escalate after 5 seconds, reap the child and release owned handles/watchers/status artifacts.
- [x] 3.4 Handle missing interpreter/dependencies, malformed snapshots, viewport failure and immediate/nonzero exit with visible diagnostics and relaunch support; ignore delayed old-launch notifications.

## 4. Implement the native DearCyFi application

- [x] 4.1 Add viewport-free chart construction and a child-owned native render loop with normal-close/error cleanup; publish readiness only after the actual viewer renders successfully.
- [x] 4.2 Render separate option/SPY price panes with linked X and independent Y, early primary candles, supplemental late layers and registered quotes using existing public APIs; retain original UTC coordinates and visible early/late labels.
- [x] 4.3 Render precomputed analytics on labeled independent scales with explicit synthetic origins, IV units and signed per-share delta conventions; show available close/error changes and toward/away/tie diagnostics without calculating or inventing missing results.
- [x] 4.4 Add window selection, exact record list/inspector, current-binding click maps and demo-owned visible-input decorations; distinguish missing, unknown, hidden, invalid and unrendered roles without nearest-time fallback.
- [x] 4.5 Clear pins/maps/decorations transactionally on replacement, reject stale callbacks, preserve pins on hover/navigation, and keep hidden sources hidden and axes unchanged during selection. Invalidate provenance after incompatible chart restore.
- [x] 4.6 Document any concrete public-API limitation on exact-record decoration; do not implement optional generic linked-record APIs as part of this demo.

## 5. Deliver the executable notebook and documentation

- [x] 5.1 Add small ordered notebook cells for environment/API diagnostics, deterministic fixture/configuration, snapshot export, viewport-free construction, Launch/Stop/status widgets, exact-input explanation and explicit cleanup.
- [x] 5.2 Provide the same launch path without ipywidgets and standalone viewer replay from an exported JSON; keep the GUI loop out of notebook cells and clear saved execution outputs/process-specific paths before publishing.
- [x] 5.3 Document local Windows setup/kernel selection, tested versions, paths/commands, snapshot limits/location, process close/Stop/recovery, fixture semantics and manual acceptance steps in the demo README; distinguish this new application from the existing Quotes & Greeks tab.

## 6. Verify focused behavior and real surfaces

- [x] 6.1 Run deterministic fixture/snapshot tests for stable payloads and IDs; strict-before versus inclusive receipt cutoffs, exactly-two-second ages and out-of-window cases; exact one-minute intervals; late receipt just below/at/above 15 seconds; positive volume/count, invalid OHLC/quality and no latest-row rescue.
- [x] 6.2 Run fixture/inspection tests for neither/SPY-only/option-only/both close changes, repeated/volume-only revisions, same ID in early/late roles, missing early, invalid latest, equal timestamps, zero/crossed/one-sided quotes, missing event times, unavailable diagnostics and incompatible analytic units.
- [x] 6.3 Run snapshot boundary/error tests for size/count/window limits, unsupported version, malformed data, reference/map mismatch and explicitly unresolved inputs; verify existing-path export never overwrites and failure does not spawn a child.
- [x] 6.4 Run launcher tests using a real small helper child for readiness, startup failure/timeout, duplicate Launch, Stop during startup/running/after exit, escalation/reap, cell-rerun disposal and stale readiness/exit; verify no unread-pipe deadlock and no blocking notebook callback.
- [x] 6.5 Run viewport-free chart/inspector tests covering both charts' `candles` registration, late/quote clicks, exact input order after filtering, Clear, hidden/unrendered IDs, replacement/queued old callbacks and restore invalidation; run tests of any reused helpers whose behavior changes.
- [x] 6.6 In actual local Jupyter on Windows, launch through the widget from a different working directory/path containing spaces, observe a rendered native window, execute another notebook cell while it runs, and inspect live PID/state/log paths.
- [x] 6.7 In the actual viewer, inspect quotes and early/late candles in both panes, choose every fixture case, select coincident records through the ID list, inspect synthetic analytics and missing/invalid reasons, verify pin/Clear/hidden-source behavior, and confirm selection never silently fits/moves axes.
- [x] 6.8 Close normally, relaunch, Stop, rerun the controller cell and execute cleanup; observe process exit/reap and a responsive kernel, retained/replayable snapshot, no duplicate child and a usable existing desktop demo without Jupyter imports.

## 7. Publish the demo and update the parent

- [x] 7.1 Run `openspec validate add-notebook-chart-launch-demo --strict --no-interactive` after implementation documentation changes and record the focused automated/manual verification results in the delivery review.
- [x] 7.2 Commit and publish the tested application/notebook in the demo repository, then advance only the parent `examples/DearCyFi_Demo` submodule reference to that reachable revision; do not introduce core API/dependency changes.
