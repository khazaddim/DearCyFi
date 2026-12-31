## ADDED Requirements

### Requirement: Standalone Demo Repository Ownership

The demo repository SHALL provide a new standalone notebook-launched application
using existing public DearCyFi APIs. It SHALL own the notebook, native child,
controller, fixtures, snapshot data handling, tests and notebook dependencies.
The implementation SHALL NOT introduce core library APIs/dependencies or replace
the existing desktop demo or its Quotes & Greeks tab. Runtime use SHALL require
no credentials, market service, private checkout or pricing engine.

#### Scenario: Install the notebook demo independently
- **WHEN** a user follows the demo-only setup in a compatible local environment
- **THEN** the notebook and child run with synthetic inputs without changing DearCyFi package dependencies
- **AND** the existing desktop demo remains usable without importing Jupyter or ipywidgets.

### Requirement: Local Notebook Launch and Readiness

The notebook SHALL provide Launch, Stop and status widgets and an equivalent
non-widget launch path. Both SHALL launch the same native application in a child
using the kernel's `sys.executable`, absolute script/snapshot paths and an argument
list without a shell. The GUI event loop SHALL run only in the child. Status
SHALL distinguish starting, rendered-and-running, stopping, exited and failed,
and expose PID, snapshot path, log location and exit code when available.

#### Scenario: Launch and continue notebook work
- **WHEN** the user launches a valid snapshot from the widget
- **THEN** a separate native window renders the DearCyFi visualization and readiness is reported only after a successful frame
- **AND** the user can execute another notebook cell while that window remains interactive.

#### Scenario: Launch outside the application directory
- **WHEN** the notebook's working directory differs from the demo directory and the demo path contains spaces
- **THEN** the child receives the intended interpreter, script and snapshot as distinct arguments and starts without relying on the current directory.

#### Scenario: Use a remote or incompatible environment
- **WHEN** the user prepares the notebook without a compatible DearCyFi/custom DearCyGui API or local native display
- **THEN** setup/startup reports actionable environment or display diagnostics
- **AND** the demo does not claim an embedded browser view or a successful running viewer.

### Requirement: Nonblocking Child Lifecycle and Cleanup

Each controller SHALL supervise at most one child without blocking notebook
callbacks. It SHALL time out readiness after 15 seconds, terminate/reap on Stop
or disposal with kill escalation after 5 seconds, and expose failures. Logs SHALL
NOT use unread pipes. Launch tokens SHALL reject stale notifications. Cleanup
SHALL release owned resources while retaining the input snapshot.

#### Scenario: Release resources without losing the handoff
- **WHEN** Stop, startup timeout, controller disposal or cell rerun completes
- **THEN** the child has been stopped/reaped, watchers are canceled, handles are closed and owned temporary status artifacts are removed
- **AND** the input snapshot remains available for replay.

#### Scenario: Launch twice and rerun the controls cell
- **WHEN** Launch is pressed while a child is starting/running/stopping, or the controls cell is rerun
- **THEN** the controller does not leave duplicate active children
- **AND** rerun disposes the previous controller before exposing a replacement.

#### Scenario: Stop or close and launch again
- **WHEN** the user closes the native window normally or requests Stop during startup or running
- **THEN** the controller observes/reaps exit, exposes its status and allows a later launch
- **AND** repeated Stop or Stop after exit is harmless and does not affect the notebook kernel.

#### Scenario: Fail or stall before readiness
- **WHEN** a child fails imports/viewport initialization, exits nonzero, or never renders within the startup deadline
- **THEN** the controller reports failure with its log and available exit information, stops/reaps a stalled child, and permits correction/relaunch
- **AND** an old child's delayed readiness or exit cannot overwrite a newer launch's state.

### Requirement: Bounded Immutable Application Handoff

The handoff SHALL be versioned demo-specific UTF-8 JSON, bounded to 8 MiB,
10,000 records and 256 windows for one option contract/run and its underlying.
It SHALL contain data only, not secrets or executable objects. Export SHALL be
exclusive and complete before spawning. The child SHALL bound reads and validate
input before GUI publication. Running inputs SHALL be immutable and distinct
from DearCyFi chart persistence.

#### Scenario: Reproduce and replay an export
- **WHEN** the same fixture configuration and explicit dataset identity/generation are exported to two new paths
- **THEN** both payloads contain the same ordered records, values, policies and IDs
- **AND** either file can launch the standalone viewer after the original child exits.

#### Scenario: Reject an invalid or oversized handoff
- **WHEN** export/load encounters a limit violation, unsupported version, malformed JSON, accidental dangling reference or mismatched plot/map lengths
- **THEN** it reports the specific failure without opening a partial workspace
- **AND** a failed export does not spawn a child or replace an existing file.

### Requirement: Exact Research Identity and Timing

The handoff SHALL preserve dataset/window/contract/run identity, exact input IDs,
record timing/quality and supplied calculation lineage. Per-chart index maps
SHALL match actual plotted input order. Equal-time or identical-value records
SHALL NOT be deduplicated. Provider event time SHALL NOT be fabricated from
receipt time or `source_dates`.

#### Scenario: Export a fully identified comparison
- **WHEN** a selected comparison is exported
- **THEN** its document retains `dataset_id`, `dataset_generation`, `window_id`, `boundary_utc`, `matching_policy`, full `option_contract`, `run_id`, exact option/SPY quote IDs, receipt skew and nullable option/SPY early/late revision IDs
- **AND** the stable record store retains logical series/source/input row IDs, event time or absence, local receipt time, applicable interval bounds, raw values and quality/reason
- **AND** supplied analytics retain calculation IDs and exact `input_ids` separately from broker-style observations.

#### Scenario: Inspect equal-time revisions and missing event time
- **WHEN** two records share a plot timestamp, or a quote has only a local receipt time
- **THEN** distinct row/record IDs and their original timing evidence remain inspectable
- **AND** the chart labels receipt coordinates as receipt time instead of implying provider simultaneity.

#### Scenario: Preserve an unavailable or shared revision role
- **WHEN** an early role has no record, or early and late refer to the same revision ID
- **THEN** absence remains explicit or the shared identity remains unchanged, respectively
- **AND** the host does not create an invented revision or nearest-time substitute.

### Requirement: Explicit Local Receipt Pairing

The fixture SHALL supply selected IDs and policy without viewer rematching.
Option quotes SHALL be latest receipts strictly before `t` aged at most two
seconds; SPY quotes SHALL be latest receipts at or before that option receipt
aged at most two seconds. Same-run ties SHALL have stable explicit order. The
display SHALL identify local receipt pairing, not provider simultaneity.

#### Scenario: Respect exact quote cutoffs
- **WHEN** fixtures include an option at `t`, SPY at the option receipt, and quote ages exactly or more than two seconds
- **THEN** option-at-`t` and over-age quotes are excluded, while SPY-at-option and exactly-two-second ages are eligible
- **AND** selected IDs, skew and eligibility reasons remain visible without chart-side rematching.

### Requirement: Explicit Candle Revision Eligibility

Candle intervals SHALL equal `[t-60, t)`. Early SHALL mean latest received by `t`,
possibly forming/incomplete. Late SHALL mean latest observed retrospectively,
with study eligibility requiring receipt at least 15 seconds after `t`, valid
OHLC, positive volume/count and clean quality. Ineligible latest rows SHALL remain
inspectable without fallback. These SHALL be labeled study rules, not
provider-certified finality.

#### Scenario: Respect the late-receipt threshold
- **WHEN** fixtures include latest revisions received just below, at or above `t+15`
- **THEN** only the at/above-15-second rows meet the receipt threshold
- **AND** earlier received revisions are retained with their ineligible reason rather than presented as study-eligible late candles.

#### Scenario: Retain an invalid latest revision
- **WHEN** an older valid candle is followed by a latest row with invalid OHLC, nonpositive volume/count or unclean quality
- **THEN** the latest ID and exclusion reason remain inspectable
- **AND** no eligible late result is fabricated from the older row.

### Requirement: Deterministic Revision Comparison Cases

The demo SHALL reproduce neither/SPY-only/option-only/both close-change classes
and missing early candles. Volume/count-only revisions and repeated unchanged
rows SHALL retain separate IDs without counting as close changes. Signed
close-change diagnostics SHALL require comparable inputs; absence SHALL have an
explicit reason.

#### Scenario: Open the canonical changed-close example
- **WHEN** the user selects the canonical both-changed fixture
- **THEN** option early/late closes are 2.71/2.69 and SPY early/late closes are 759.6301/759.66
- **AND** the late receipt meets the study eligibility rule rather than copying the handoff's sub-one-second smoke value.

#### Scenario: Compare all four close-change classes
- **WHEN** the user selects each deterministic comparison window
- **THEN** the displayed class matches which close values changed, independently for option and SPY
- **AND** a volume-only or unchanged repeated row is not counted as a close change.

#### Scenario: Show a late candle without an early candle
- **WHEN** a window has a late revision but no early record
- **THEN** the late layer remains available and the early role is explicitly unavailable
- **AND** no early-to-late close/IV/delta change is invented.

### Requirement: Public-API Native Visualization

The child SHALL use existing public DearCyFi candle, quote and analytics APIs.
Separate option/SPY price charts SHALL link X, retain independent Y scales and
original UTC elapsed time/gaps, and distinguish roles beyond color alone.
Analytics SHALL use labeled independent scales. Invalid/unrenderable records
SHALL remain inspectable without repair.

#### Scenario: Construct registered chart layers
- **WHEN** the viewer builds its price and optional analytics panes
- **THEN** it uses `set_data` for early primary candles, `set_candle_layer` for late candles, registered `PlotQuoteSeries` for quotes and `PlotAnalyticsSeries` for supplied analytics
- **AND** analytics conventions/provenance and independent axes/panes are labeled.

#### Scenario: Inspect early, late and quote inputs
- **WHEN** the user opens a window containing both candle roles and quotes
- **THEN** both instruments show distinct early/late layers and bid/ask/eligible midpoint glyphs on their own price scales
- **AND** clicking late data does not resolve to or replace the primary early candle.

#### Scenario: Preserve quote quality
- **WHEN** a fixture includes a zero bid, crossed market or absent quote side
- **THEN** raw values and quality remain unchanged in the inspector and midpoint availability follows the public quote-series rules
- **AND** the demo neither fills the missing side nor turns a zero into a missing value.

### Requirement: Synthetic Analytics and Diagnostic Honesty

Analytics SHALL carry distinct synthetic origins, explicit units/sign conventions
and honest model attribution. The viewer SHALL NOT calculate IV/Greeks or label
quote/broker-style references ground truth. Precomputed discrepancy and
toward/away/tie diagnostics SHALL require available compatible inputs; otherwise
the comparison SHALL remain explicitly unavailable.

#### Scenario: Identify illustrative analytics correctly
- **WHEN** broker-style and calculated-style IV/delta traces are displayed
- **THEN** their labels distinguish the two synthetic origins and show IV units and delta sign/normalization
- **AND** a hard-coded illustrative model/configuration is not represented as an actual host-computed BSM solve or broker output.

#### Scenario: Compare a revision against a quote reference
- **WHEN** compatible precomputed early/late IV or delta results and a quote-reference result are supplied
- **THEN** the inspector identifies every calculation/input ID and reports the supplied discrepancy change with its units and toward/away/tie meaning
- **AND** the display states that this is a synthetic diagnostic, not empirical model validation or trading approval.

#### Scenario: Encounter incompatible or absent analytics
- **WHEN** an IV trace uses percent while another uses decimal units without an explicit normalized result, or a required solve/result is missing
- **THEN** the viewer exposes conventions and the unavailable comparison reason
- **AND** it does not silently convert, interpolate or invent a result.

### Requirement: Exact-ID Selection and Linked Inspection

Clicks SHALL resolve through current per-chart `(series_id, index)` maps bound
to dataset identity/generation and view token, not timestamps/values. Exact-ID
inspection and supported public-API decorations SHALL preserve input identity.
Selection SHALL NOT move axes, affect fits, consume datum gestures or reveal
hidden series. Hover/navigation SHALL preserve the pin; Clear SHALL remove it.

#### Scenario: Pin and clear exact inputs
- **WHEN** the user clicks a source or selects a comparison window
- **THEN** the source is pinned or its exact quote/revision/calculation roles are exposed, respectively
- **AND** a record list makes coincident, invalid and unrendered IDs selectable, with visible exact inputs decorated where public composition supports it
- **AND** unsupported decoration is explicitly diagnosed/documented without substitution or a new core hook, and Clear removes the pin/decorations.

#### Scenario: Resolve the same registration name in two charts
- **WHEN** the user clicks `candles` in the option chart and then `candles` in the SPY chart
- **THEN** the inspector resolves each through that chart's own ordered map to the exact current record ID
- **AND** supplemental/quote selections likewise retain the actual plotted input index.

#### Scenario: Inspect a coincident or unresolved target
- **WHEN** multiple records share coordinates, or a comparison names a known hidden/unrendered record or an explicitly unknown ID
- **THEN** the exact-ID list preserves access to coincident records and separately reports hidden, unrendered and unresolved states
- **AND** no neighboring record is substituted, hidden source revealed or axis range silently changed.

### Requirement: Generation-Safe Publication and Selection Lifecycle

The viewer SHALL prepare and publish chart data, row maps and binding tokens as
one coherent view. Window/dataset replacement SHALL invalidate previous pins,
decorations and queued work before enabling new interactions. A failed preparation
SHALL retain the prior valid view. Chart restore SHALL clear/invalidate research
bindings unless the exact identity/order is revalidated. Changing notebook
fixture controls SHALL NOT mutate an already running child's immutable snapshot.

#### Scenario: Deliver an old callback after replacement
- **WHEN** a callback or inspection result captured under an old dataset generation or view token completes after a new view is published
- **THEN** it cannot resolve old indices into new records or decorate the new view
- **AND** new clicks resolve only against the new binding.

#### Scenario: Change notebook inputs or restore a chart
- **WHEN** the notebook prepares another fixture while a viewer is running
- **THEN** the current child keeps its original snapshot and the new export applies only to a later launch
- **WHEN** the child opens an incompatible single-chart restore
- **THEN** old research lineage is explicitly invalidated rather than inferred from timestamps.

### Requirement: Reproducible Setup and Real-Surface Acceptance

The README/notebook SHALL provide reproducible local setup, environment
diagnostics, launch/replay and cleanup guidance. Focused tests SHALL cover
fixtures, handoff validation, lifecycle and identity edges. Acceptance SHALL
include actual Jupyter widget interaction and a rendered native viewer, not only
headless/helper-child checks. Published outputs SHALL omit credentials, active
PIDs and machine-specific execution artifacts.

#### Scenario: Prepare a supported local environment
- **WHEN** a user follows the Windows/CPython 3.11 setup instructions
- **THEN** they can install the documented tested DearCyFi/custom DearCyGui pair, select the Jupyter kernel and run cells reporting interpreter/package versions and required public APIs
- **AND** the README/notebook identify launch/replay commands, snapshot limits/paths, cleanup and orphan-process recovery.

#### Scenario: Follow the complete local walkthrough
- **WHEN** a user follows setup, runs the notebook in order, launches, inspects the documented fixture cases, closes/relaunches and executes cleanup
- **THEN** they observe the native visualization and responsive kernel, correct exact-ID inspection and exited/reaped child state
- **AND** the retained snapshot can be replayed and the existing desktop demo still works independently.
