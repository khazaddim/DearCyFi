## Context

The handoff describes a local Windows/CPython 3.11 notebook host and a separate
native DearCyGui application. DearCyFi already has the required public candle,
quote, analytics and datum-click interfaces. The demo submodule also has a
synthetic quote workspace; this application adds a process/data boundary, not a
second plotting implementation. Review compatible reusable fixture/inspection
helpers before extracting any shared demo-only logic; do not make the notebook
import and construct the entire existing desktop application.

The parent repository owns the OpenSpec request and eventual gitlink. All
application code, notebooks, requirements, fixtures and application tests belong
to `examples/DearCyFi_Demo`. Paths below are relative to that repository:

```text
notebooks/
  linked_quote_candle_smoke.ipynb
notebook_chart_demo/
  __init__.py
  fixtures.py
  snapshot.py
  launcher.py
  child_chart.py
  inspector.py
tests/
  test_notebook_chart_snapshot.py
  test_notebook_chart_launcher.py
  test_notebook_chart_inspection.py
requirements-notebook.txt
README.md
```

This is a proposed organization, not a requirement for a new plugin framework.
Use existing demo conventions where compatible. Registering a new provider in
the desktop demo is not required for this standalone application.

## Goals / Non-Goals

Goals:
- Launch a real native chart from a notebook widget without occupying the kernel
  with rendering or process waits.
- Demonstrate a small, explicit, portable research-data boundary and reproducible
  synthetic comparison cases.
- Inspect exact inputs and revisions without nearest-time substitution or claims
  of market-time synchronization, provider finality, or model correctness.
- Make process failure, cleanup, unavailable data and stale work observable.

Non-goals are the exclusions in `proposal.md`, especially new library APIs,
pricing/acquisition, remote display, live IPC and general workspace persistence.

## Decisions

### 1. Immutable demo application snapshot, not chart persistence

Use a versioned UTF-8 JSON application document with a demo-specific format name,
version and deterministic serialization. It contains only data, not Python
objects, callbacks or executable payloads; do not use pickle. Default limits are
8 MiB per file, 10,000 records and 256 comparison windows, with one synthetic
option contract/run per snapshot and its underlying. Reject a limit violation
before spawning, and bound child reads before JSON parsing. The notebook exports
only the selected fixture/window range, not an entire research store.

Create a unique file exclusively under a user-visible output directory. Complete
and close it before `Popen`; never overwrite an existing export or mutate a file
an active viewer reads. A failed export is not launched. JSON payload content is
reproducible for the same fixture configuration and explicit identity/generation;
unique output paths and process logs are not part of that identity. No credentials
or machine-specific data paths are needed in the payload.

Required document components:

| Component | Contents |
| --- | --- |
| Envelope | Format/version, `dataset_id`, `dataset_generation`, fixture configuration and UTC time policy |
| Scope | Full synthetic option identity/terms, underlying, `run_id`, selected window range |
| Windows | `window_id`, `boundary_utc`, matching policy, exact paired quote IDs/skew, nullable option/SPY early/late revision IDs, eligibility and reasons |
| Records | Stable record ID, logical series/source ID, original input row ID, event time or explicit absence, local receipt time, candle interval if applicable, raw values, quality and reason |
| Series views | Chart role, public registration ID and ordered record IDs aligned to each plotted input array; omitted/unrenderable rows with reasons |
| Analytics | Optional calculation ID, exact `input_ids`, convention, provenance/model/configuration if supplied, result/status and any precomputed comparison diagnostic |

Logical roles such as `option_candles` are not chart registration names. Each
chart has its own `candles` primary registration; late layers and quotes have
explicit per-chart mappings. No timestamp-keyed dictionary may replace record
identity. Preserve stable ordering for equal timestamps and retain source row
order/ID when preparing sorted plot arrays. Null denotes an absent quote side or
unavailable field; zero remains numeric zero. Reject non-standard JSON NaN and
infinity. A quality-invalid record can still have well-formed raw values or nulls
and remain in the record store; structural file invalidity is a separate error.

Validate version, bounds, array/map alignment, unique record IDs, scope and
references before starting the GUI. A deliberately unresolved input is encoded
as such with its ID/reason; do not silently accept accidental dangling references.
Unknown formats/versions and malformed files fail visibly without a partial
workspace. This file is unrelated to the library's Save/Open Chart codec.

### 2. Notebook controller supervises one child per widget

Use `subprocess.Popen` with an argument list, `shell=False`, the current
`sys.executable`, and absolute child/snapshot paths. Do not execute arbitrary
commands from payload data or depend on notebook working directory. Imports must
work from the documented checkout setup; do not modify `sys.path` to load a
private sibling repository.

The controller owns the process handle and a launch token. A second Launch while
starting/running/stopping reports or focuses the existing session rather than
spawning another child. Re-executing the controller cell disposes the prior
controller before replacing it. Display PID, lifecycle state, snapshot path,
exit code and log location. Redirect child output to a per-launch log file, not
an unread `PIPE` that can fill and deadlock.

Readiness is a small per-launch status artifact written only after input
validation, chart construction and a successful rendered frame. Include the
launch token and snapshot identity; the notebook distinguishes `starting` from
`running`. Detect immediate import/viewport failures and a bounded 15-second
startup timeout. On timeout, stop/reap the child and retain diagnostics. Polling
uses the notebook's event-loop/task mechanism, not a blocking callback or tight
loop; marshal widget updates through the notebook's supported UI mechanism.

Stop requests `terminate`, waits asynchronously up to 5 seconds, then uses
`kill` and asynchronously reaps if necessary. On Windows this is a forceful
process stop, not a promise that GUI `finally` blocks run; normal window close
performs viewer cleanup. Repeated Stop and Stop-after-exit are harmless. Closing
the controller/disposal cancels watchers and stops/reaps its child. Offer an
explicit cleanup cell/context even though kernel death cannot guarantee cleanup;
show the PID and document recovery for an orphaned window. Preserve the input
JSON after exit; remove controller-owned transient readiness artifacts and close
log handles. A failed launch permits correction and relaunch.

Process notifications carry the launch token. Late readiness/exit notifications
from an old child cannot overwrite a newer session's state. No live data or
selection transport between notebook and child is required: selecting another
fixture produces a new immutable export for the next launch, not an update to
the running viewer.

### 3. Fixture policies are explicit, not chart matching logic

The deterministic fixture supplies selected IDs and eligibility. For a boundary
`t`, the illustrative policy selects an option receipt strictly before `t` with
age at most two seconds, then a SPY receipt at or before that option receipt with
age at most two seconds. Ties use a documented stable receipt sequence within the
same run. This is local receipt-time pairing, not known provider simultaneity.
The viewer displays that policy and does not rematch by timestamp.

Candle intervals are exactly `[t - 60, t)`. Early means the latest revision
received by `t`, if present; a forming-minute row can be marked
`not_completed_with_grace`. Late means the latest retrospectively observed row,
whose study eligibility additionally requires receipt at least 15 seconds after
`t`, valid OHLC, positive volume/count and clean quality. Keep an invalid or too
early latest row and the exclusion reason; never rescue it with an older valid
row. These are demo study rules, not provider-certified completion.

The canonical changed-close example retains option `2.71 -> 2.69` and
SPY `759.6301 -> 759.66`, with a valid late receipt such as `t + 15.737`.
Additional windows isolate neither/SPY-only/option-only/both close changes,
volume/count-only changes, identical repeated rows with distinct IDs, missing
early rows, same early/late ID, invalid latest rows, and out-of-policy timing.

Show signed close deltas only when both inputs are eligible for that comparison.
Show supplied IV/delta differences to the quote reference, and toward/away/tie
based on change in absolute discrepancy, only for compatible units and available
precomputed results. Missing, invalid or incompatible inputs give an explicit
unavailable reason. Do not solve IV/Greeks or suggest synthetic diagnostics
establish empirical accuracy. Broker-style and calculated-style traces are both
labeled synthetic and retain distinct provenance; do not label hard-coded
values as actual BSM output.

### 4. Native viewer uses existing public chart interfaces

Construct a DearCyGui context only in the child GUI path, initialize a native
viewport, render its loop there, and destroy the viewport on normal close/error.
Use two DearCyFi charts for option and SPY prices, with linked X navigation and
independent Y scales; put optional analytics on an enabled, labeled separate Y
axis or pane. Display UTC/ISO labels, receipt-time quote coordinates and actual
candle intervals. Retain original event times and missing event-time evidence in
the inspector. Keep real elapsed time and gaps; no automatic collapse or
resampling is required.

For each price chart call `set_data` once for the early primary candles and
`set_candle_layer` for late candles, with `PlotQuoteSeries` registered using
`register_time_series`. A missing early series is empty/unavailable, not filled
from the late layer. Use `PlotAnalyticsSeries`, `AnalyticsConvention` and
`AnalyticsTrace` for supplied analytics. Check actual API availability during
setup and before readiness; never implement substitute renderers or core shims.

Different labels and non-color-only styling distinguish early/late, option/SPY
and analytic origins. Zero bids and crossed/one-sided raw quotes are not repaired;
midpoints follow the public series' eligibility rules. Unrenderable invalid
candles/quotes remain in the record list with their reason, not coerced into
valid glyphs. `source_dates` is an original plot coordinate, not evidence that a
provider supplied an event timestamp.

### 5. Exact-ID inspection is demo-owned

Resolve `on_datum_click` using the captured current binding
`(dataset_id, dataset_generation, view_token, chart_role, series_id, index)`.
The chart role distinguishes the two `candles` registrations. Store ordered
record-ID arrays next to the exact plotted arrays, including any explicit
filtering map; do not deduplicate equal times or infer lineage from a raw value.
Publish arrays, maps and bindings together. A failed view preparation leaves the
prior valid view intact; obsolete callbacks cannot resolve against new arrays.

Clicking a source pins that source; choosing a comparison window pins its exact
quote/revision roles and optional calculation inputs. A record list can select
any ID, including coincident, invalid and unrendered records. Show values,
interval/event/receipt times, quality, identity, matching/eligibility and
analytics conventions/provenance or explicit absence. Distinguish an unavailable
role from an unknown record ID and from a known but hidden/unrendered record.

Highlight visible exact inputs using existing public demo/plot composition
patterns. Decorations must not affect fits or consume clicks, force hidden
series visible, pan/fit axes, or substitute neighboring records. Where a record
cannot be decorated, the pinned exact-ID inspector and visible reason remain
mandatory; document the concrete public-API limitation for a separate follow-up.
Hover/navigation preserve the pin; another selection replaces it and Clear
removes it. Window/dataset replacement clears old pins/decorations and advances
the binding token before enabling new interaction. A delayed result for the old
binding is ignored. No generic library record-registration API is introduced.

### 6. Demo-only setup and reproducible verification

Add optional notebook requirements including `ipywidgets` and a documented local
Jupyter frontend/kernel setup. Establish and document a compatible custom
DearCyGui/DearCyFi pair rather than blindly inheriting the desktop demo's old
pin. Do not change `pyproject.toml` or require Jupyter to import DearCyFi or run
the existing desktop demo. Notebook cells print executable and package versions,
check public API availability, and give actionable setup/display errors.

A small construction path accepts a context without initializing a viewport for
focused headless tests. Snapshot, fixture, identity and lifecycle tests run
without a notebook server or market services. Test the launcher with a small
real helper child for readiness, failure and termination, plus deterministic
state tests for stale notifications; the helper is not a substitute for the
native viewer acceptance check. Verify the actual widget in Jupyter and the
actual rendered native viewer on local Windows before marking implementation
complete. Run from a non-demo working directory and a path containing spaces.

## Risks / Trade-offs

- GUI compatibility is build-specific: record the tested pair and fail with setup
  guidance; do not promise stock DearCyGui compatibility or add library shims.
- Process isolation precludes shared Python objects and automatic notebook/GUI
  selection synchronization: immutable JSON and relaunch make ownership explicit.
- Some duplicate-time or invalid records cannot be individually hit/rendered:
  the exact-ID list preserves access without falsifying plotted data.
- Kernel shutdown/crash can orphan a child: explicit disposal and visible PID
  provide recovery; guaranteed crash cleanup is outside this local demo.
- Single-chart Save/Open does not round-trip research lineage: keep it separate
  from the handoff document; if exposed by chart menus, invalidate bindings on
  restore unless the exact mapping is revalidated by public APIs.

## Delivery / Rollback

After approval, implement and verify in the demo repository, commit/publish the
self-contained demo there, then update the parent gitlink. No core migration is
required. Reverting that gitlink removes the delivered demo from the parent
checkout without changing DearCyFi's public APIs or existing chart documents.
Keep all implementation tasks unchecked until their corresponding evidence exists.
