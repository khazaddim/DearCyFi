# Change: Add a notebook-launched quote and candle inspection demo

## Why

Jupyter is useful for preparing research inputs, but running a native DearCyGui
event loop inside the notebook kernel prevents a clean notebook workflow. A
notebook widget should launch a separate local DearCyFi application from a
bounded, reproducible data snapshot, keep the kernel responsive, and expose the
child's status and shutdown controls.

The first application will diagnose synthetic option/underlying quote and candle
revision comparisons, with precomputed IV/delta examples and exact-record
inspection. It demonstrates how a research notebook can hand off data without
requiring broker credentials, private captures, a pricing engine, or a connection
to the original research repository. The quote reference and broker-style
analytics are comparison inputs, not ground truth or trading approval.

## What Changes

- Add a **new standalone demo/application** in the separate
  `examples/DearCyFi_Demo` repository, not a new tab in the existing desktop demo
  and not a notebook inside the DearCyFi package.
- Provide a Jupyter notebook with environment diagnostics, deterministic fixture
  selection, snapshot export, an `ipywidgets` Launch/Stop/status panel, and a
  documented non-widget launch path.
- Launch a native viewer using the kernel's `sys.executable`, an absolute script
  path, and an immutable snapshot path. The notebook never owns the GUI loop.
- Show separate option and SPY price panes with early candles, supplemental late
  revision layers, quote bid/ask/midpoints, and separately scaled, explicitly
  labeled synthetic analytics using existing public DearCyFi APIs.
- Provide a demo-owned exact-ID record inspector, comparison-window selector,
  linked input decorations where renderable, and explicit unavailable/unresolved
  states. Preserve duplicate timestamps, revisions, quality, timing, lineage and
  dataset generations instead of reconstructing them from chart coordinates.
- Cover all four close-change combinations, volume/count-only and unchanged
  revisions, missing early candles, invalid latest rows, equal-time records,
  quote-quality cases, and stale selection/process notifications.
- Own Jupyter dependencies, process supervision, fixtures, application data
  format, tests and instructions in the demo repository. After implementation,
  publish the demo revision and advance the parent submodule reference.

## Scope and Non-Goals

This change proposes the demo, not its implementation. All implementation tasks
remain pending until approval.

No new DearCyFi core APIs, generic linked-record coordinator, plotting series,
chart persistence kinds, v1 codec changes, or core dependencies are included.
In particular, the handoff's hypothetical `set_record_links`,
`clear_record_links` and `register_record_ids` APIs are **not** implementation
tasks. A proven public-API limitation must be documented and proposed separately,
not worked around with private drawing-item access.

Also excluded: live feeds, trading, IV/Greek solvers, broker SDKs, DuckDB/Parquet
adapters, private research imports, automatic quote matching, Massive/tastytrade
validation, remote-kernel display, browser-embedded native rendering, and hot
reloading data into an already running child. The fixture supplies selected
records, eligibility decisions and precomputed illustrative analytics.

## Relationship to Existing Work

`add-quote-analytics-series` already defines reusable quote/analytics series,
supplemental candle layers, and an in-app synthetic workspace. Its demo README
already describes exact-input inspection. This proposal adds the distinct
**notebook-to-child-process workflow**, reusing those public APIs and compatible
demo helpers rather than duplicating that workspace or broadening its core
requirements. `add-datum-click-callbacks` defines the click/index contract used
for resolution. Neither pending change is modified by this request.

The implementation must establish a compatible DearCyFi/custom DearCyGui pair
and document it. The handoff's CPython 3.11/Windows checks are historical evidence,
not a claim that the demo's current `dearcygui==0.1.7` requirement supplies these
APIs. Jupyter dependencies must remain optional for the existing desktop demo.

## Impact

- New capability: `notebook-chart-demo`.
- Parent-owned files: this proposal, design, tasks and delta; the demo gitlink
  update belongs to the later implementation, not proposal authoring.
- Demo-owned additions: notebook, launcher, child viewer, deterministic fixture
  and snapshot handling, focused tests, demo-only notebook requirements and
  README walkthrough. See the design for the proposed layout.
- No breaking package changes; existing desktop demo behavior stays unchanged.
- Validation of this request: `openspec validate add-notebook-chart-launch-demo
  --strict --no-interactive`. Implementation acceptance additionally requires
  actual Jupyter interaction and a rendered native window on local Windows.

## Source and Clarifications

Source: [notebook chart handoff](../../../dearcyfi_notebook_chart_handoff.md).
This request makes the following choices explicit:

- A study-eligible synthetic late candle arrives at least 15 seconds after its
  interval end. Use, for example, `boundary + 15.737`, not the handoff smoke
  fixture's `boundary + .737`. An earlier revision can remain as a separately
  labeled ineligible record; receipt alone never proves provider finality.
- Synthetic analytics carry a synthetic/demo provenance label; a hard-coded
  number is not presented as an actual BSM solve or broker output.
- The application handoff file contains research identity and records. It is not
  a DearCyFi Save Chart document and does not change chart persistence.
- Exactly overlapping records remain selectable in an exact-ID record list;
  the demo does not promise that every coincident point can be mouse-hit.
