# DearCyFi quote and Greek visualization specification

## 1. Status and intended use

This is a transferable design handoff for expansion into a DearCyFi OpenSpec
proposal and implementation. It records the agreed research workflow, recommends
concrete behavior, and identifies integration and acceptance requirements.
It is not an approved OpenSpec change or a claim that the proposed APIs exist.

The intended destination is the DearCyFi repository. No changes to that repository,
its demo submodule, the data collectors, or the lakes are made by this document.

**Primary design:** inspect one underlying and one option contract at a time,
using linked price and analytics panes. Compare multiple data sources and
calculation paths for that same contract. Hover explains an observation; clicking
a calculated Greek pins its provenance and highlights the exact inputs used.

In this document, **SHALL** identifies required observable behavior for the proposed
capability. Class names and capability names are recommendations for the receiving
proposal, not existing public interfaces.

## 2. Research objective and sequence

The immediate objective is to determine whether captured Tastytrade observations
provide a sufficiently useful empirical reference for evaluating IV and Greeks
calculated from Massive option and underlying candles. The longer-term objective
is to use an evaluated Massive-data workflow to study weekly short-put entries
and subsequent intraday position management.

Weekly entry frequency and option time to expiration are separate parameters.
The visualization must not assume that selling once a week means buying or selling
a contract that expires that week.

### 2.1 Available and planned inputs

- Tastytrade captures contain underlying and option quotes, candles, and reported
  analytics. Some market-event or analytics timestamps are missing; local receipt
  times are available. Different streams arrive asynchronously.
- The user has collected additional Tastytrade data beyond the original study.
  The adapters must discover the actual schemas and capabilities rather than
  assume those captures match the old fixture.
- Additional Massive options and underlying data will be acquired to overlap
  the broker captures. Complete overlap is a goal, not an already-established fact.
- Dividend, split, and relevant contract-reference information will support
  explicit input policies and compatible price/share bases.
- Broker-reported Greeks are an empirical reference, not mathematical ground
  truth or a guarantee of matching pricing conventions.

### 2.2 Comparison ladder

Keep these comparisons distinct so discrepancies can be investigated:

| Comparison | Purpose |
| --- | --- |
| Our Greeks at broker-reported IV versus broker-reported Greeks | Examine Greek implementation/convention/input differences without first introducing our independently solved IV |
| Our IV/Greeks from Tastytrade quotes versus broker-reported analytics | Examine price selection, IV solving, timing and model-input differences |
| Our results from Tastytrade candles versus Tastytrade quotes | Measure candle-versus-quote effects within the broker capture |
| Massive candles versus matching Tastytrade candles | Examine cross-provider prices, interval semantics, coverage and revisions |
| Our Massive-derived IV/Greeks versus broker-reported analytics | Evaluate the full historical research-input path |

Using reported IV does not imply that the broker's underlying input, rate,
dividend assumption, valuation time, or exercise model is known. Unknown inputs
remain visible. An unavailable comparison is reported as unavailable, not replaced
with a different comparison under the same label.

The existing broker notebook was a narrower candle/quote measurement study. It
must not be described as having already completed this full validation ladder.

## 3. Agreed design decisions

1. Start with one underlying and one selected option contract. Display multiple
   sources for that contract, not an entire chain of contracts.
2. Use a reusable bid/ask/midpoint series for both underlying and option quotes.
   Option identity is metadata, not a reason for a second quote renderer.
3. Use a unit-aware scalar analytics series for IV and individual Greeks. Reuse
   the existing scalar drawing/interaction machinery rather than creating a
   renderer for each Greek.
4. Display different metrics in separate linked panes with independent Y scales.
   Comparable values from different sources share a Y scale.
5. Use real elapsed time in the validation workspace. Do not collapse data gaps.
6. Preserve each observation's timing and provenance. Matching is an explicit
   research operation, not a side effect of drawing or hovering.
7. Use existing DearCyFi tooltip and datum-click conventions. Add typed quote
   payload support where required, not a parallel callback system.
8. Keep the pinned inspector stable while the user moves the cursor or hovers
   other observations. Another eligible click replaces the pin; Clear removes it.
9. Keep data acquisition, matching, valuation and empirical acceptance outside
   the DearCyFi rendering package.
10. A multi-contract heatmap, full option chain, execution model and strategy
    engine are not prerequisites for this capability.

## 4. Scope and ownership

### 4.1 Required initial scope

- Provider-neutral quote series with bid, ask and derived midpoint.
- Provider-neutral scalar analytics series with metric/unit conventions.
- Multiple independently identified candle/quote sources for one instrument.
- Underlying and selected-option price panes.
- Configurable IV and Greek panes, plus an optional difference view.
- Linked time navigation and an inspection cursor across participating panes.
- Exact-record tooltips, datum-click resolution, a pinned inspector and linked
  input highlighting.
- Explicit native-observation and matched-comparison views.
- A dedicated **Quotes & Greeks (Synthetic)** tab in the existing DearCyFi demo,
  driven by deterministic fixtures and requiring no credentials or private data.
- Integration with series lifecycle, axes, persistence and existing interactions.

### 4.2 Research-host responsibilities

The consuming application or source adapters own:

- DuckDB/Parquet/provider schemas, contract discovery and external file access.
- Tastytrade and Massive normalization and coverage inventories.
- Record stores, stable provider IDs, calculation IDs and provenance graphs.
- Quote/candle matching, availability policies and timing-shift experiments.
- IV solving, Greeks, dividend/rate policies and model validity.
- Corporate-action and option-contract lifecycle interpretation.
- Reproducible research manifests, thresholds, acceptance and model approvals.

DearCyFi core SHALL NOT acquire broker SDK, research-package, credential or lake
path dependencies. Provider widgets should follow the existing demo/adapter
conventions. Reusable series remain usable without those widgets.

### 4.3 Out of initial scope

- Multi-contract overview heatmaps, volatility surfaces and full-chain displays.
- Order-book depth, footprint charts or inferred depth from top-of-book quotes.
- Implementing split adjustments, American pricing, dividend models or IV solvers.
- Rebuilding either lake or expanding data-collection services.
- Automated lag optimization to maximize source agreement.
- Orders, simulated fills, sizing, collateral, settlement or strategy replay.
- A browser/WASM port or a rewrite of DearCyFi/DearCyGui.

Future strategy views may reuse the components without changing their meaning.
The initial inspector must be able to display a held contract outside its entry
eligibility range; entry selection bands are not display filters.

## 5. Existing DearCyFi foundations and integration gaps

These observations describe the repository interfaces inspected for this handoff.
The receiving proposal must reconcile them with the current branch before editing.

| Foundation | Consequence for this design |
| --- | --- |
| `PlotEconometricSeries` draws scalar observations as one composite legend item | Reuse its lifecycle and drawing conventions for analytics |
| Candles and scalar series accept Y1/Y2/Y3 | Use one Y axis per metric pane; three axes per plot do not limit the number of panes |
| Original dates are distinct from plotted/projected dates | Preserve that distinction; an original plotting timestamp is not necessarily a provider market-event timestamp |
| `register_time_series` supports collapse participation | New series should satisfy the registration contract; the validation workspace nevertheless stays uncollapsed |
| `on_datum_click` receives `DatumClickEvent` | Extend this path for quote observations; keep host-owned provenance lookup |
| Click events contain series ID and positional index | Resolve those immediately against the matching dataset generation, then pin stable record IDs |
| The built-in `set_data` path owns a candle series named `candles` | Calling it twice must not be used to fake two overlaid providers; additional candle sources need supported registration/interaction behavior |
| Streaming APIs infer a fixed cadence for existing candle/scalar mutation | Do not route irregular quote events through interval-based coalescing |
| Snapshots use explicit kind validation and transactional restore | New kinds must be supported explicitly or rejected, never silently dropped |
| Custom drawing primitives live under DearCyGui items | Do not assume the article's direct C++/ImGui rendering implementation transfers unchanged |
| The demo already has a TabBar with Collapsed Time Chart and Original Time Chart | Add a sibling synthetic-series tab without replacing those existing demonstrations |

Existing documentation has historical sections that may lag newer implementations.
The current code and applicable OpenSpec requirements take precedence over stale
path names or capability descriptions.

## 6. Proposed architecture

```mermaid
flowchart TD
    TT[Tastytrade capture files] --> TA[Broker adapter]
    ML[Massive lake files] --> MA[Lake adapter]
    CA[Dividend and contract reference data] --> RP[Research input policies]
    TA --> RS[Normalized immutable record store]
    MA --> RS
    RS --> MATCH[Explicit matching and calculation service]
    RP --> MATCH
    MATCH --> CS[Calculation records with exact input references]
    RS --> HOST[Inspection workspace host]
    CS --> HOST
    HOST --> QUOTE[Quote series]
    HOST --> CANDLE[Candle layers]
    HOST --> METRIC[Analytics series]
    QUOTE --> CLICK[Existing datum-click mechanism]
    CANDLE --> CLICK
    METRIC --> CLICK
    CLICK --> PIN[Pinned inspector and exact-input highlights]
    RS --> PIN
    CS --> PIN
```

The workspace coordinates plots; series do not locate one another or query a
provider. A calculation is performed by the research layer, then supplied to the
renderer with a resolvable record identity. Drawing never changes a match policy
or recalculates a financial model.

## 7. Data, identity and provenance contracts

The following are semantic contracts. They need not be implemented as a class
hierarchy or require every optional field to be copied into every plotting array.
Use numeric arrays for rendering and a host-owned record store for rich metadata.

### 7.1 Shared identity and timing

| Field | Meaning |
| --- | --- |
| `dataset_id` and `dataset_generation` | Immutable dataset/configuration identity and current replacement generation |
| `record_id` | Stable identity within the dataset; distinct from array index, GUI UUID or timestamp |
| `instrument_id` | Canonical identity; option identity must distinguish adjusted and standard contracts |
| `source_id` | Feed/provider/capture source, separate from a human-readable legend label |
| `run_id`, `connection_id`, `sequence` | Capture ordering provenance when available; sequence scope must be documented |
| `source_event_time` | Provider event/update time, nullable with a reason; retain original precision and units |
| `received_at` | Local receipt time for this record, not a copied time from a different stream |
| `retrieved_at` | Historical retrieval time where applicable; not proof of historical availability |
| `display_time` and `time_basis` | Original coordinate chosen for this view and an explicit explanation of its meaning |
| `quality_status` and reasons | Structured eligibility/diagnostic state, independent of whether the raw row is retained |
| `raw_reference` | Resolvable sanitized source reference or payload identity |

Retain source timestamps at their original precision in the record store. Use
DearCyFi's supported POSIX-seconds representation for plotting; do not perform
exact research joins using rounded plot coordinates. Distinct records may map to
the same plotted coordinate and must not be deduplicated for that reason.

In the existing series API, `source_dates` means original input coordinates before
chart projection. If a view uses local receipts, those original coordinates are
receipt times. Do not label them as known provider event times merely because the
property is called `source_dates`.

### 7.2 Quote observations

Required render inputs are observation coordinates and bid/ask values with
per-side missingness. Optional sizes and field-level update times remain available
to the inspector. Preserve zero bids, crossed quotes, locked quotes, one-sided
quotes, repeated values and separate receipts as source facts.

The midpoint is derived from two sides eligible under the declared quote policy.
A missing or invalid side does not become zero. Do not reorder bid and ask to
repair a crossed quote. Validity for display and eligibility for an IV solve are
different decisions.

For state snapshots assembled from separate side updates, retain the component
record IDs/times. A new snapshot receipt does not prove that both sides updated.
Repeated cached observations must be distinguishable from actual field updates.

### 7.3 Candle observations

Retain instrument, interval start/end, OHLCV where available, timestamp-label
semantics, revision identity, receipt/retrieval time, completion status and price
basis. Missing volume is not automatically zero.

A Massive interval timestamp and a local download time are not historical receipt
timestamps. A candle close represents the last included trade, not necessarily a
trade at the interval endpoint. The workspace must expose those semantics.

Multiple revisions of an interval remain distinct source records even when one
revision is selected for drawing or a comparison.

### 7.4 Analytics observations and conventions

Each scalar trace identifies:

- Metric: IV, delta, gamma, theta, vega or rho; the rendering contract may also
  support another explicitly described scalar metric.
- Provenance: broker-reported, computed at reported IV, quote-derived,
  broker-candle-derived, Massive-candle-derived, or an explicitly named variant.
- Units and normalization: decimal/percent IV; per-share/per-contract/position
  sensitivity; vega/rho per unit or per percentage point; theta time basis.
- Position convention: long-option sensitivity or short/portfolio exposure.
- Delta convention: signed or absolute, without silently taking absolute values.
- Model/configuration identity and validity status where calculated.
- Its own event/receipt/calculation times where known, not a quote's timestamp
  copied into an analytics record.

Unknown broker units remain unknown until supported by evidence. Raw values may
still be inspected, but incompatible or unverified conventions cannot silently
enter a numerical agreement series.

### 7.5 Calculation lineage

Each calculation record SHALL identify the exact inputs actually used:

- Calculation ID, output metric values/status and reproducible configuration ID.
- Contract identity and effective terms/reference record.
- Option quote/candle IDs, including selected candle revision or quote components.
- Underlying quote/candle IDs.
- Fixed valuation timestamp, expiry/last-trading convention and time fraction.
- Supplied or solved IV and its origin; solver residual/status and low-vega state.
- Rate and dividend inputs/policies and their source references where applicable.
- Matching profile/window and any explicit timing offsets.
- Price/share basis and the scope/status of supporting corporate-action evidence.

The research record may contain multiple outputs; separate plotted metric traces
may reference that same calculation ID. Rendering does not duplicate the model.

### 7.6 Broker analytics versus our calculation lineage

For our calculations, input references describe known lineage. For a broker
analytics record, captured inputs and our selected comparison matches must remain
separate concepts. Label unknown broker internal spot, mark, rate, dividend,
valuation time and model assumptions as unknown rather than inventing lineage.

## 8. Quote series requirements

Recommended public name: `PlotQuoteSeries`. It is one reusable quote renderer for
underlying and option instruments, with explicit styling and axis selection.

### Requirement: Q1 - Composite bid, ask and midpoint display

The series SHALL render bid and ask boundaries, an optional shaded spread band,
and a visually distinct calculated midpoint. Each component may be configured,
but all components and hit regions belong to one series/legend identity.

It SHALL support observation-level display and an explicitly configured stepped
state display. Observation display is the safe initial mode for irregular data.
No presentation may imply a fill price or depth-of-book information.

#### Scenario: Standard two-sided observation

- **WHEN** a quote has two eligible sides
- **THEN** its bid, ask and midpoint can be inspected as one observation
- **AND** hiding its legend item hides the entire composite and its interactions.

### Requirement: Q2 - Missing sides, invalid observations and visual gaps

The series SHALL preserve row identity and show gaps/diagnostics without silently
repairing invalid input. A one-sided quote may show its available side, but cannot
show a normal two-sided band or midpoint. Crossed quotes are flagged rather than
sorted into a valid spread. Zero bids and locked quotes retain their actual values;
calculation eligibility is supplied by the research policy.

Stepped rendering SHALL have an explicit maximum hold duration or explicit valid
intervals supplied by the host. It must end at that limit, a discontinuity, or a
known invalidating event. Carrying a value visually is not a research-data fill
and does not establish source freshness.

#### Scenario: Missing ask and a long capture gap

- **WHEN** an ask is missing or the configured visual hold interval ends
- **THEN** the band and midpoint stop where unsupported
- **AND** the source rows and diagnostic reasons remain inspectable.

### Requirement: Q3 - Axes, fitting and interaction lifecycle

The series SHALL support Y1/Y2/Y3 on X1 and follow the existing composite-series
conventions. A hidden series contributes no visible drawing, hit target, tooltip
or fit extent. Empty/all-missing data contributes no invalid bounds. A finite
isolated observation remains inspectable and participates in fitting appropriately.

Bid/ask/midpoint styling uses explicit options and stable screen-pixel sizes.
Primitives remain implementation details. Changing a label or updating data must
not reset the native legend-hidden state.

#### Scenario: Legend hide and axis fit

- **WHEN** the quote series is hidden after an observation was hovered
- **THEN** its tooltip closes, no datum click is delivered from it, and fitting
  excludes its values.

### Requirement: Q4 - Atomic updates and irregular observations

Validation SHALL occur before mutation. Failed updates leave data, provenance
mapping, children, highlights and current presentation unchanged. Bulk replacement
is required. Preserve duplicate timestamps and deterministic observation identity.

Do not infer a minute cadence or replace an earlier event merely because another
quote arrived in the same interval. Revisions and event appends require explicit
semantics. A frame may consume a batch of normalized events, but the display path
must not destroy captured observations. The first implementation may use atomic
bulk batches without inventing a second public streaming framework.

#### Scenario: Several quotes in one minute

- **WHEN** several distinct quote records share a minute or plotted timestamp
- **THEN** they remain distinct and resolvable after rendering or batch replacement
- **AND** no interval-based upsert silently combines them.

## 9. Analytics series requirements

Recommended public name: `PlotAnalyticsSeries`. This is the Greek/IV series type,
not a separate class for each Greek and not a second alias for the same feature.
Prefer composition/reuse of existing scalar drawing and interaction code.

### Requirement: A1 - Explicit metric and unit semantics

A series SHALL describe one scalar metric and one convention profile. IV is
supported as an analytic even though it is not a Greek. The renderer SHALL NOT
calculate IV, Greeks or unit conversions implicitly.

Greeks SHALL NOT all be mapped to a fixed 0-1 scale. Standard long-option signed
delta typically ranges from -1 to 0 for puts and 0 to 1 for calls; contract/position
scaling changes those bounds. Other Greeks have different units, signs and ranges.
Fixed delta bounds apply only to a compatible declared convention. IV can exceed
100 percent and must not be clipped to that value.

#### Scenario: Signed put delta and per-contract vega

- **WHEN** the host supplies those two metrics
- **THEN** each retains its declared values, signs and units on separate scales
- **AND** neither is normalized to resemble the other.

### Requirement: A2 - Comparable source overlays and difference traces

Compatible instances of the same metric SHALL share the same Y scale. The host
may supply a difference trace with explicit minuend/reference identities and
matched-record IDs. Difference is path minus the named reference; IV difference
units distinguish percentage points from relative percent changes.

Incompatible units, unknown conventions or unmatched records SHALL be labeled
ineligible for numerical comparison. This must not delete the raw observation.
A difference requires the declared matched comparison, not subtraction between
whatever points happen to be nearest on screen.

#### Scenario: Unknown broker theta convention

- **WHEN** broker theta's time basis is unresolved
- **THEN** the raw broker observation remains inspectable
- **AND** no unlabeled broker-versus-model theta error is presented as comparable.

### Requirement: A3 - Missingness, interpolation and display independence

The series SHALL preserve missing/failed/low-vega states and expose their reasons.
Missing values break traces rather than becoming zero. Discrete markers are
available. Connecting observations must respect explicit discontinuities or a
host-configured maximum visual gap; a line segment is not a new calculation.

Smoothing, resampling, normalization and financial-model recalculation SHALL NOT
occur implicitly in the renderer. Optional future transformed traces must remain
separately named, reproducible series rather than replacing raw traces.

#### Scenario: Failed solve between valid observations

- **WHEN** a solve fails or is ineligible between valid calculations
- **THEN** the plot shows a break or diagnostic marker
- **AND** a difference trace cannot turn that missing result into agreement.

## 10. Workspace and axes requirements

### Requirement: W1 - Single-contract linked workspace

The primary workspace SHALL select one underlying and one option contract, with
session/date selection. A contract change updates all dependent panes coherently.
Different contracts SHALL NOT be spliced into one unlabeled continuous trace.

Required pane roles are:

| Pane | Content and scale |
| --- | --- |
| Underlying price | Source candles/quotes in underlying-price units |
| Option premium | Selected contract's source candles/quotes in declared premium units |
| IV | Compatible reported/calculated IV paths on a shared IV scale |
| Delta, gamma, theta, vega, rho | One configurable pane per metric, with its own appropriate scale |
| Optional difference pane | One selected metric's matched error, with a zero reference |

All metrics can be opened; an economical initial layout may show IV and delta,
with the other panes collapsed. The fixed inspector may show every available
metric at the selected observation without allocating an axis to each value.

The three-Y-axis limit applies per plot. One Y axis per pane is the recommended
arrangement; multiple sources do not require multiple axes. Pane creation and
axis presentation belong to the host/coordinator rather than the quote renderer.

#### Scenario: Inspecting gamma after selecting a contract

- **WHEN** gamma is opened while other metric panes are visible
- **THEN** it uses its own labeled scale and the same selected contract/time range
- **AND** it does not consume a Y-axis slot from another plot.

### Requirement: W2 - Linked navigation without linked value scaling

Participating panes SHALL coordinate X limits, cursor time and selected interval.
A pan/zoom propagates without recursive feedback or repeated expensive loading.
Y limits remain independent across different metrics. Same-metric source traces
share an axis. The host can unfit/refit Y without changing the research matching.

A synchronized vertical cursor is an inspection aid, not proof that adjacent
source observations happened simultaneously. Readouts identify the observation
chosen under the explicit cursor/matching policy, including absence and age.

#### Scenario: Zooming around a discrepancy

- **WHEN** a user zooms a short interval in the option pane
- **THEN** participating price and analytics panes show that interval
- **AND** their independent Y scales and pinned calculation remain intact.

### Requirement: W3 - Multiple source layers and source controls

Each provider/path SHALL have a stable series ID, unambiguous label and consistent
visual identity across panes. Color plus line/marker style should distinguish
paths; do not rely on color alone. Metric units do not change with source toggles.

The workspace SHALL support more than one candle source for an instrument without
overwriting the built-in candle series. Additional candle layers must participate
in registration, clicking and record resolution, not exist as untracked artwork.

Toggling visibility SHALL NOT change a calculation's candidate universe, matching,
record identity or denominator. Missing source coverage is shown as missing, not
replaced by another provider under the original label.

#### Scenario: Hiding broker candles

- **WHEN** broker candles are hidden while Massive candles remain visible
- **THEN** both datasets retain their independent identities and provenance
- **AND** existing analytics still reference the inputs that actually produced them.

## 11. Timing and comparison requirements

### Requirement: T1 - Native time and matched valuation are separate views

The workspace SHALL offer a native-observation inspection and a matched-comparison
inspection, with their meanings visible. A native broker analytics point may be
positioned at its own receipt time. Our derived result is positioned at its stated
valuation time. A matched comparison uses the explicit comparison boundary and
retains all native timestamps for inspection.

Users can inspect supported time bases without fabricating missing timestamps.
A source-event-time view leaves records without source times unplottable on that
basis and reports their count; it must not silently mix receipts into that axis.
Candle intervals keep their actual labels/bounds rather than being shifted to
make traces look aligned. Use UTC internally with an explicitly labeled display
time zone, including intraday precision sufficient for the selected zoom.

The validation workspace SHALL disable time collapse, including context-menu
activation, or isolate itself from controls that could enable it. General-purpose
series can still implement the existing collapse contract for other consumers.

#### Scenario: Quote receipt with unknown source time

- **WHEN** the user inspects receipt-time observations
- **THEN** the record is available at its actual receipt coordinate
- **AND** switching to source-event time reports its missing timestamp without
  placing it at a fabricated event time.

### Requirement: T2 - Explicit temporal matching and eligibility

The host SHALL freeze and identify a match profile before calculating a comparison.
It records time basis, decision boundary, maximum ages/window widths, boundary
inclusion, tie-breaking, stream/connection policy, quote side policy, candle
revision/completion policy and quality exclusions. Individual profiles distinguish
source-time eligibility from receipt-time diagnostics.

Every match retains selected record IDs and failures. Duplicate timestamps do not
create ambiguous identity: use declared receipt/sequence/ID tie-breaking, with
sequence scoped to its actual stream/connection. Deterministic tie-breaking is
not a claim about cross-stream market-event order.

Causal paths SHALL NOT use records received after their cutoff, borrow future
quotes, or treat a retrospective final candle as a live-available observation.
Historical Massive observations without receipt history may support labeled
retrospective analysis; a modeled availability assumption is not measured receipt
evidence. Rendering, hovering and panning do not choose new calculation matches.

#### Scenario: Fresh quote and older analytics receipt

- **WHEN** the latest quote and broker analytics have different recorded times
- **THEN** the comparison retains both records/times and applies the declared limits
- **AND** the analytics is not silently assigned the quote's receipt time.

### Requirement: T3 - Revisions and controlled timing sensitivity

The host SHALL be able to supply separately labeled baseline and timing-shifted
comparison results. Shifts affect configured quote-selection windows, not candle
intervals, stored timestamps or valuation time. Option and underlying window
offsets can vary independently or together. Preserve baseline and shifted IDs,
empty windows, invalid solves and exclusions.

Zero offset reproduces the baseline under the same profile. Offsets and window
widths are explicit experiment parameters, not measured latency estimates. Do not
search for the lag that gives the best agreement. Later-receipt results are
retrospective stress results and never enter a causal decision path.

The rendering capability accepts these result paths; implementing the research
shift engine remains outside DearCyFi. Changing a timing profile makes old
calculation results distinguishable until a new result set is published atomically.

#### Scenario: Independent underlying-window shift

- **WHEN** only the underlying quote-selection window is shifted
- **THEN** the inspector exposes the new underlying record and unchanged valuation
  boundary/candle identity
- **AND** an empty shifted window is missing evidence, not a zero error.

## 12. Tooltips, callbacks and pinned inspection

### Requirement: I1 - Custom tooltip summaries

Quote and analytics series SHALL support the existing tooltip conventions and a
host customization path for record-aware summaries. Quote summaries include bid,
ask, midpoint when eligible, source, contract and labeled timing. Analytics
summaries include metric, units, origin, status and calculation/observation ID.

Rich provenance remains host-owned. A tooltip formatter/resolver must not issue
provider requests or recompute a model. Tooltip GUI objects, callbacks and
formatters are runtime state, not serialized content. Hiding or rebuilding a
series closes stale tooltips using the shared drawn-hover lifetime behavior.

#### Scenario: Hovering a quote midpoint

- **WHEN** the midpoint is hovered
- **THEN** the summary identifies the same underlying quote row as its bid/ask
- **AND** a custom host summary can expose timing/quality without accessing private
  drawing primitives.

### Requirement: I2 - Reuse the chart datum-click mechanism

New series SHALL participate in `on_datum_click` and existing input arbitration.
A proposed immutable `QuoteDatum` may extend the payload union for bid/ask and
midpoint; analytics can reuse `PointDatum` with metric context resolved by series
ID. No distinct click callback API per provider or per Greek is needed.

Clicks operate with markers/tooltips disabled. Preserve completed-click versus
drag discrimination, drawing-tool priority, hidden-item exclusion and topmost-hit
selection. One quote observation produces one delivered datum event, not separate
callbacks from its bid, ask and midpoint decorations.

The host SHALL immediately resolve `(series_id, index)` against the matching
dataset generation to stable record/calculation identities. The positional index
is not durable after replacement, sorting, filtering, restore or time-basis change.
When dispatching to another context, pass the resolved immutable selection rather
than an index that will be looked up later.

#### Scenario: Click delivery during a source replacement

- **WHEN** pending click targets belong to a superseded generation
- **THEN** they cannot resolve against new rows at the same indices
- **AND** the existing cancellation/generation mechanism prevents a wrong pin.

### Requirement: I3 - Exact lineage and persistent cross-pane selection

Clicking our calculated analytic SHALL pin that calculation and highlight its
exact option/underlying inputs across panes. Resolve stored record IDs; never
reconstruct lineage by finding nearby timestamps after the click.

The inspector SHALL show the calculation inputs in Section 7.5, native timing,
quality, units and model assumptions, with absent fields explicitly absent. For
broker analytics, show captured metadata and separately labeled comparison
matches, not invented broker internal lineage.

Hover and cursor motion do not replace the pin. Another eligible click replaces
it; Clear removes it. A quote/candle click pins that source record without
pretending it uniquely identifies a derived calculation. Highlight known records
when visible; if outside the viewport, offer an explicit Reveal inputs action
rather than silently moving the user's charts. Missing/unloaded input references
produce an inspector diagnostic, never a nearest-record substitution.

#### Scenario: Adjacent quote is closer to the calculation timestamp

- **WHEN** another quote lies closer on screen than the quote actually used
- **THEN** clicking the calculation highlights the stored input record
- **AND** does not change the calculation or select the closer quote instead.

### Requirement: I4 - Selection lifecycle

Pan, zoom and cosmetic visibility changes SHALL preserve a valid pin. Legend-hidden
inputs may still be described in the inspector but must not reappear merely
because another series was selected. Source/contract replacement clears the pin
unless the host can explicitly rebind the same immutable identities. A change to
the matching profile labels a pinned old calculation with its original profile;
it must not present it as a new calculation.

Detached tooltips, highlights and queued events must not retain deleted GUI items.
Host record maps, rendered arrays and dataset generation publish on the same
mutation boundary. Failed updates leave the previous valid generation usable.

#### Scenario: Selected contract changes

- **WHEN** the user chooses another contract
- **THEN** all dependent panes switch coherently and an unrelated old pin clears
- **AND** no highlight is rebound by reusing the old positional index.

## 13. Persistence and reproducibility

### Requirement: P1 - Explicit chart-kind behavior

The receiving proposal SHALL define capture/restore behavior for quote and analytics
series using the existing kind-dispatched codec and transactional restore. New
series must not silently disappear from a saved chart or be restored as a generic
line that loses required semantics. Follow the chart-persistence skill before
adding a kind or changing an existing kind's interpretation.

Store permitted canonical source inputs and explicit display options, never
projected coordinates, GUI children, callbacks or transient highlights. Midpoint
is derived from bid/ask; do not make a stored midpoint an independent authority.
For DearCyFi-managed calculations such as indicators, store dependencies and
parameters and recompute rather than persisting calculated results as truth.

Externally supplied broker analytics and research result artifacts must have an
explicit ownership policy: input observations and units can be captured where
supported; a chart snapshot alone must not claim to contain their full research
lineage. Do not flatten a calculated research trace into a source observation
without retaining its meaning in the host's reproducible artifact/reference layer.

Unknown kinds/versions and invalid records fail before replacing the current
chart. Do not serialize arbitrary objects or import executable code from documents.
Preserve existing behavior for hidden-series restoration unless a separate,
explicitly approved persistence change modifies it.

#### Scenario: Invalid quote record during restore

- **WHEN** a document contains inconsistent quote arrays or unsupported metadata
- **THEN** restore fails explicitly and leaves the existing chart intact
- **AND** no partial quote/analytics workspace is published.

### Requirement: P2 - Host workspace and provenance state

A multi-pane research workspace is distinct from a single-chart snapshot. The host
SHALL own its selected contract/session, source/calculation artifact identities,
matching profile, metric layout and optional stable bookmark references. Keep
private raw payloads and paths out of portable documents unless intentionally
included and permitted to be shared.

The first implementation need not add a new universal workspace-file format. If
workspace/bookmark export is offered, references must include dataset/configuration
fingerprints and be validated on reload. Unavailable or changed artifacts produce
an explicit unresolved-reference state; never silently relink by time or label.
Restoring charts requires rebuilding host row maps before new clicks are enabled.

#### Scenario: Bookmark reopened against changed data

- **WHEN** a saved calculation reference does not match the loaded artifact identity
- **THEN** the host reports it as unresolved rather than selecting a nearby result.

## 14. Performance and update model

### Requirement: R1 - Separate loading, calculations and drawing

External loading and model calculations SHALL run outside the rendering hot path.
Normalize records off the GUI path and publish coherent render/record-map batches
on the owning context's mutation boundary. Do not perform per-frame SQL, network
requests, IV solves or complete dataset copies. Recompute cached research results
only when their dependencies/configuration change.

Bound GUI work to the selected contract/range; do not load an entire option chain
as a side effect of constructing a control. The record store retains captured
observations even when the display consumes a newer batch. A bounded display
buffer is not permission to discard research evidence.

#### Scenario: Slow adapter request

- **WHEN** a new session is loading
- **THEN** existing panes remain interactive with visible loading/error state
- **AND** stale completion cannot replace a newer contract/session selection.

### Requirement: R2 - Visible-range detail without analytical data loss

The design SHALL distinguish render detail from analytical data. Cull off-screen
geometry and unnecessary labels/hit regions where supported. Cache derived drawing
inputs rather than constructing one permanent widget per captured tick. Zoomed-out
simplification must not change calculation inputs or erase the provenance of a
selected point. Inspecting full-resolution records remains possible.

Any future visual aggregation must document its treatment of extrema, invalid
states and counts. Do not infer low error from a downsampled average. Measure the
chosen renderer with a representative selected-contract fixture, not an
unsupported frame-rate claim borrowed from another application.

#### Scenario: Dense quote interval

- **WHEN** display detail is reduced while zoomed out
- **THEN** research calculations and stored observation identities stay unchanged
- **AND** zooming or revealing a selected input accesses the original observation.

## 15. Corporate-action and basis boundaries

The visualization must support explicit basis/contract metadata without attempting
to solve corporate-action normalization inside a series.

- Preserve raw lake prices. Unadjusted observations are not inherently erroneous.
- Identify whether a displayed view is raw, split-adjusted, or a separately defined
  dividend/total-return transformation, including adjustment reference/version.
- Historical option valuation requires compatible contemporaneous spot, strike,
  premium units and effective contract terms. Do not independently adjust the
  underlying and leave the contract on a different basis.
- Strike, premium multiplier, deliverable and contract quantity can change
  differently. A stock split ratio alone is not full option-adjustment evidence.
- Dividend cash and the selected valuation policy are separate from a
  dividend-adjusted stock-price view.
- Expose corporate-action markers and effective reference records when supplied.
  Missing evidence is a diagnostic state, not a trigger to modify prices.
- A raw-price research view and an adjusted moving-average/signal view may coexist,
  but must be named separately. The price selected for valuation remains explicit.

Correcting data and implementing adjusted-contract pricing/accounting remain
separate upstream/research tasks. Missing full-universe corporate-action support
must not prevent rendering a documented bounded dataset, nor be silently treated
as solved by rendering it.

## 16. Required fixture and acceptance matrix

The receiving proposal SHALL include a self-contained, deterministic fixture and
an executable demo path. No credentials, purchased datasets, absolute workstation
paths or source-repository imports are required for its acceptance checks.

The fixture should contain one underlying and one selected contract at a time,
with several source/path variants. It should include exact reference IDs and
known example calculations or externally supplied analytic values. Label
synthetic values as synthetic; do not claim a fixture demonstrates market agreement.
A second selectable contract tests replacement without requiring multi-contract
plotting.

### Requirement: D1 - Dedicated synthetic-series development tab

The existing DearCyFi demo SHALL expose a new **Quotes & Greeks (Synthetic)** tab
alongside its existing chart tabs. This tab is the first executable consumer and
visual acceptance surface for the new series, not a second application and not a
provider integration. It must load without broker credentials, network requests,
purchased market data, a research checkout, or optional financial-model packages.

The tab SHALL use the actual new series implementations and normal chart APIs.
Do not substitute ordinary lines/candles and describe them as the new quote or
analytics types. During development, integrate each real capability into the tab
as it becomes available; completion still requires the complete acceptance path.
The broader broker/Massive workbench need not be implemented to exercise a series.

The tab SHALL own its datasets, charts, controls, record maps, pinned selection and
synthetic-playback state. Reset, contract selection and source toggles affect only
this tab. They must not replace data, callbacks or indicators in the existing
Collapsed Time Chart or Original Time Chart demonstrations. Reuse an existing
provider-neutral Datum Inspector widget where suitable, with separate instance
state and data resolution rather than provider branches in DearCyFi core.

The display SHALL identify every simulated source and analytic as synthetic.
Labels such as Synthetic broker-like and Synthetic candle-like describe fixture
roles, not observations acquired from Tastytrade or Massive. Imposed delays,
known errors and precomputed analytic values demonstrate rendering/provenance;
they do not establish numerical model accuracy or real feed synchronization.

#### Scenario: Opening the demo without market-data access

- **WHEN** a user opens Quotes & Greeks (Synthetic) in the normal demo application
- **THEN** a reproducible underlying/option example and the implemented series
  controls are available without external data or services
- **AND** interactions in that tab do not mutate the existing demo charts.

### 16.1 Synthetic scenarios

Provide a small scenario selector rather than requiring users to edit source code
to reach important states. The generator produces immutable records and expected
relationships from a recorded seed and scenario configuration. Reset with the same
configuration recreates the same observations, IDs, revisions and imposed timing.

| Scenario | What the user can inspect |
| --- | --- |
| Baseline | One underlying, one option contract, a well-formed quote band and explicitly related synthetic analytic paths |
| Asynchronous arrivals | Known independent quote/underlying/analytics receipt delays, missing event times, and candle revisions; inspecting a point exposes the imposed relationships |
| Gaps and quote quality | Missing sides, crossed/locked/zero-bid states, an invalid analytic and a visual hold cutoff; no unsupported continuous band |
| Dense and equal-time events | Multiple irregular updates in one minute and distinct records with equal plot coordinates; clicks still resolve to exact IDs |
| Units and scales | Signed put delta, IV above 100 percent, differently scaled Greeks and an intentionally incompatible convention that cannot enter an agreement trace |
| Exact-input provenance | A calculation whose actual input is not the nearest quote on screen; a click highlights the stored input rather than the nearest candidate |
| Lifecycle and replacement | A second selectable contract, reset and snapshot/rebind operations that demonstrate coherent clearing or preservation of selection |

Generate or store coherent OHLC intervals from explicitly synthetic observations;
do not present a quote midpoint as a real trade. Precomputed analytic records with
known provenance are sufficient for this tab. The fixture must not introduce a
new pricing implementation merely to make the charts move. A scenario may
intentionally impose an analytic difference; label that difference as constructed.

### 16.2 Controls and development walkthrough

The tab SHALL provide:

- Scenario and seed selection, plus an explicit deterministic Reset action.
- A contract selector that shows only one selected option at a time.
- Source visibility controls; bid/ask/midpoint/band and marker/tooltip controls.
- A selected metric and optional additional metric panes with explicit units.
- Quote observation/step rendering selection and the explicit visual hold limit.
- A pinned inspector with Clear and Reveal inputs actions.
- A paused-by-default event timeline with Play, Pause, Step and Reset. Step
  publishes the next event or explicitly described batch in the deterministic
  receipt ordering, preserving event identity rather than using minute upserts.
- Visible fixture configuration, current playback boundary, synthetic-data status
  and diagnostic counts. A rendering change does not regenerate the dataset.

Playback publishes coherent chart/record-map generations using normal mutation
boundaries. It must not depend on wall-clock timing for deterministic tests.
Navigating away pauses this tab's synthetic producer without changing another
tab's producer. Repeated Play/Pause does not create duplicate tasks/subscriptions.
All series and inspection controls remain useful when playback is paused.

A short README walkthrough SHALL demonstrate: opening the tab; changing a quote
style; hiding a legend item; opening another metric; clicking a synthetic analytic;
revealing its exact inputs; stepping through an asynchronous scenario; and
resetting or switching contract without stale tooltips/highlights. Include the
existing-tab isolation check and persistence behavior once those are implemented.

For incremental development, use the same tab first for quote composition and
fitting, then analytic scales, then click/provenance coordination and playback.
Do not make the entire external-data validation application a prerequisite for
seeing and testing the first new series.

### 16.3 Acceptance matrix

The implementation tests must cover the following observable cases:

| Case | Requirements | Required result |
| --- | --- | --- |
| F01: Two-sided quote, midpoint and independent source candle layers | Q1, W3 | Correct values, one quote legend item, no provider overwrite |
| F02: Missing side, crossed quote, locked quote and zero bid | Q2 | Raw states retained; no fabricated normal band/midpoint or IV eligibility |
| F03: Gap and maximum visual hold boundary | Q2, A3 | No silent continuation past the declared support interval |
| F04: Empty/all-missing and isolated finite observations | Q3, A3 | Safe fitting, correct visibility and inspectable isolated data |
| F05: Legend hide while hovered; label change and redraw | Q3, I1 | Entire series hides, tooltip closes, hidden state survives redraw |
| F06: Irregular arrivals and identical plot timestamps | Q4, I2 | Distinct IDs retained, deterministic hits, no interval coalescing |
| F07: Failed update | Q4, I4 | Previous render data, row map and valid selection remain coherent |
| F08: Delta signs, position scaling, IV above 100 percent | A1 | No erroneous clipping, absolute-value conversion or unit normalization |
| F09: Unknown/different theta, vega or rho conventions | A2 | Explicit ineligibility until normalized by the research host |
| F10: Matched differences and unmatched/low-vega/failed solves | A2, A3 | Correct named difference and units; missing cases do not become zero |
| F11: Multiple metric panes and all supported Y-axis assignments | Q3, W1, W2 | Independent metric scales and shared same-metric source scale |
| F12: Linked pan, zoom and cursor | W2 | No feedback loop; pin and Y scales remain stable |
| F13: Visibility toggle | W3 | No recalculation, source substitution or denominator change |
| F14: Missing source timestamps and own analytics receipts | T1, T2 | Clearly separated time bases; no copied/fabricated timestamp |
| F15: UTC/local conversion, DST and early-close examples | T1, T2 | Original instants/intervals retained; no fixed-session-time assumption |
| F16: Exact cutoff boundaries, ties and stream reconnection | T2 | Frozen inclusion/tie rules, connection-scoped sequence and selected IDs |
| F17: Latest invalid candle revision and delayed revision | T2, T3 | Declared revision policy honored; no silent earlier-good fallback |
| F18: Zero offset, independent and common offsets | T3 | Baseline reproduced; valuation/candles unchanged; selected IDs inspectable |
| F19: Empty shifted window or future-receipt stress match | T2, T3 | Missing evidence retained; retrospective-only results never causal |
| F20: Custom hover summary and clicks with tooltips/markers disabled | I1, I2 | Same raw record and one eligible click event |
| F21: Overlapping targets, dragging and active drawing tools | I2 | Existing topmost/gesture arbitration preserved |
| F22: Click after sorting, replacement, time-basis switch or restore | I2, I4 | No stale index-to-record resolution |
| F23: Pin a calculation with a closer unused quote nearby | I3 | Exact stored option/spot IDs highlighted, not nearest timestamps |
| F24: Broker analytics with unknown internal pricing inputs | I3 | Comparison matches distinguished from unknown broker lineage |
| F25: Hover/pan/zoom, hidden input, offscreen input and Clear | I3, I4 | Stable pin; no forced visibility/pan; explicit reveal and clear |
| F26: Contract switch or deletion with a queued callback | W1, I4 | Coherent replacement; stale selections cannot target new rows |
| F27: Chart round trip and invalid/unknown kind restore | P1 | Supported semantics retained; invalid restore leaves chart intact |
| F28: Host provenance rebind and mismatched bookmark/artifact | P2 | Stable identity verified; unresolved references never guessed |
| F29: Delayed load completes after a newer selection | R1 | Old work cannot replace new selection; UI stays responsive |
| F30: Dense range, zoom detail and hidden-series fitting | R2, Q3 | Render simplification preserves analytical inputs and selection identity |
| F31: Open the synthetic tab with external data/services unavailable | D1, W1 | Actual new series render from local deterministic fixtures; all simulated sources are labeled |
| F32: Reset the same seed/scenario, then choose another seed | D1, Q4, I4 | Same configuration reproduces records/IDs; replacement publishes coherent new state and invalidates unrelated pins |
| F33: Pause/Step/Play through asynchronous and equal-time events | D1, T1, T2, R1 | Declared event order and exact IDs retained; pausing and replay are deterministic, with no duplicate producers |
| F34: Change tab, reset and switch contracts | D1, I4 | Synthetic producer pauses on departure; existing chart data, indicators, callbacks and producer state are unchanged |
| F35: Exercise style, legend, tooltip, metric and pinned-input controls | D1, Q3, A1, I3 | Real series respond through normal APIs; expected synthetic lineage highlights correctly and stale GUI state clears |

Run focused automated tests for the changed series/coordinator and affected
callers. Rendered validation must exercise the actual custom DearCyGui surface:
legend toggles, fitting, tooltips, click arbitration, linked panes and input
highlighting. Unit tests alone are insufficient proof of interactive behavior.

Numerical model accuracy is tested by the research package's existing independent
benchmarks, not by screenshot resemblance or a plotting fixture.

## 17. Recommended OpenSpec expansion and implementation order

### 17.1 Proposal organization

Suggested primary change ID: `add-quote-analytics-series`. Check uniqueness and
current work before adopting it. Suggested capabilities are `quote-series`,
`analytics-series` and `linked-market-data-inspection`, with deltas to existing
axis, datum-click, persistence and demo contracts as needed.

The receiving maintainer may split the library capability and host workbench into
separate proposals when they have separate ownership. Do not let that split omit
the runnable single-contract inspection path or exact-provenance interactions.

The proposal must identify the actual owner of cross-pane coordination and the
executable demonstration host. Existing demo integrations live in a submodule;
changes there require deliberate ownership, not incidental edits treated as part
of the library repository.

### 17.2 Dependency-aware delivery

1. Reconcile current series, callbacks, snapshots and pending changes. Define the
   concrete metric profile, quote payload, identity lookup and public ownership
   contracts. Use LSP references before changing exported symbols.
2. Implement quote composition, quality/gap behavior, atomic updates, axis fitting
   and lifecycle using deterministic arrays.
3. Implement/reuse scalar analytics rendering with explicit conventions, missing
   states, source labels and supplied comparison results.
4. Extend registration, quote datum payloads, custom summaries and existing click
   dispatch. Support additional candle-source layers without overwriting the
   built-in candle source.
5. Build the linked single-contract fixture workspace in the existing demo's new
   Quotes & Greeks (Synthetic) tab, not a separate launch-only example. Add the
   exact-ID pinned inspector, deterministic scenarios/playback, tab isolation and
   coherent source/contract changes. Integrate the tab incrementally as real series
   become available rather than waiting for broker/lake adapters.
6. Integrate persistence behavior and host provenance rebind. Keep codec kinds
   explicit and transactional; document the single-chart/workspace distinction.
7. Add actual broker/lake adapters in the appropriate consumer/demo layer. Discover
   capabilities, report coverage and preserve provenance; do not embed private
   paths or research imports in the library.
8. Run the focused acceptance cases and rendered interactions after final edits.
   Validate the resulting OpenSpec change with strict validation. Update tasks
   only for implemented and verified behavior.

The research host can initially supply frozen comparison records. Adding a live
feed or timing-shift engine is not necessary to prove correct series interaction.
Those producers must later conform to the same identity and provenance contract.

### 17.3 Decisions the receiving proposal must make explicit

The recommended architecture is fixed above; these are concrete integration
parameters to bind, not permission for silent implementation defaults:

- Final public constructor/update signatures and quote datum payload fields.
- The host and coordinator entry points, dataset-generation publication and
  source replacement semantics.
- Tooltip customization and formatter lifetime/error behavior under existing APIs.
- Serialization kinds/options and how external research artifacts are rebound.
- Actual capture field mappings and any evidenced unit conversions.
- The match profiles supplied by the research host, including numeric windows,
  boundary/tie rules, candle availability and revision selection.
- Measured workload and interaction-performance targets for the supported dataset
  sizes; no universal FPS claim or unbounded event-object allocation.
- For empirical research acceptance, separately predeclared IV/Greek/decision
  tolerances and coverage requirements. These do not belong in rendering code.

Do not start library implementation under the assumption that this handoff is an
approved proposal. Follow the destination repository's proposal/approval process.

## 18. Inspiration and deliberate non-adoptions

The Cryexc terminal demonstrates useful patterns: coordinated resizable panes,
a numerical inspector beside charts, detail that increases with zoom, independent
loading/rendering, and caches invalidated by data/configuration changes.

Adapt the ladder concept into a comparison table, not a simulated order book.
A later contract-by-time discrepancy heatmap may provide overview-to-detail
navigation, but it is optional and must distinguish missing/failed comparisons
from agreement. It must not delay the single-contract workflow.

Do not copy the full C++/WASM/Svelte stack, assume identical performance through
DearCyGui, introduce GPU shaders before measurement, or move research-model
calculations into the rendering loop.

## 19. Reference map for the receiving repository

### 19.1 DearCyFi-local references

These paths are relative to the DearCyFi repository, not this document's original
repository. Inspect current versions when preparing the proposal:

- `README.md`: axes, datum clicks, registration, snapshots and streaming semantics.
- `.github/skills/custom-plot-series/SKILL.md`: composite legend/fit/tooltip rules.
- `.github/skills/data-source-widgets/SKILL.md`: provider adapters and ownership.
- `.github/skills/chart-persistence/SKILL.md`: codec and transactional restore.
- `src/dearcyfi/econometric_series.py`: scalar composite reference implementation.
- `src/dearcyfi/DCG_Candle_Utils.py`: candles and source observation interaction.
- `src/dearcyfi/core.py`: chart registration, mutation and host callbacks.
- `src/dearcyfi/_datum_clicks.py`: event payloads and click arbitration.
- `src/dearcyfi/_series_tooltips.py`: drawn-hover lifetime handling.
- `src/dearcyfi/_chart_document.py` and `_chart_state.py`: persistence integration.
- `openspec/specs/`: applicable series, axes, collapse and persistence contracts.
- `openspec/changes/`: pending datum-click, indicator, streaming, drawing-history
  and display-shift work to reconcile without undoing unrelated changes.
- `examples/DearCyFi_Demo/`: demo submodule and its existing provider/inspector UI.

### 19.2 Research-origin references

These are context paths in Macro_Ideas. They are not dependencies that the
DearCyFi package or fixture demo should import or require:

- `SPY_Broker_Bar_Quote_Validation.ipynb`.
- `short_put_replay/broker_bar_quote_study.py`.
- `short_put_replay/quote_collector_requirements.md`.
- `docs/short_put_replay_approval_guide.md`.
- `docs/short_put_replay_validation.md`.
- `openspec/changes/add-short-put-replay-backtester/`.

The source handoff is `docs/dearcyfi_quote_greek_validation_spec.md` in
Macro_Ideas. Its content is self-contained for copying; origin paths above are
provided for optional follow-up research only.

### 19.3 External references

- [Cryexc architecture article](https://josedonato.com/blog/dear-imgui-emscripten-trading-terminal-architecture/).
- [Corresponding X article](https://x.com/josedonato__/article/2063699907563729258?lang=en).
- [Massive stock flat-file semantics](https://massive.com/docs/flat-files/stocks/overview).
- [Massive split/dividend adjustment guidance](https://massive.com/knowledge-base/article/is-massives-stock-data-adjusted-for-splits-or-dividends).
- [Options Industry Council: contract adjustments and OCC memo references](https://www.optionseducation.org/referencelibrary/faq/splits-mergers-spinoffs-bankruptcies).

## 20. Definition of done for the proposed capability

The feature includes a runnable Quotes & Greeks (Synthetic) tab in the existing
demo, with deterministic scenarios, visible synthetic labels and the walkthrough
specified in Section 16. This is the development and acceptance surface; external
broker/lake access is not a prerequisite.

The feature is complete when a user can select one fixture or supported external
contract, inspect its underlying and option sources on a real-time timeline,
compare compatible reported/calculated analytics on appropriate scales, and click
one of our calculated Greeks to pin and highlight the exact records that produced
it. Switching time bases, visibility, contract, layout or dataset must preserve or
invalidate that selection deliberately rather than silently changing its meaning.

The implementation must meet the applicable acceptance matrix, preserve existing
chart interactions, provide explicit persistence behavior, and pass focused static,
automated and rendered checks required by the receiving repository.

This completes a visualization and inspection capability. It does not by itself
certify the empirical data, issue model/input approval, or implement the subsequent
short-put strategy engine.
