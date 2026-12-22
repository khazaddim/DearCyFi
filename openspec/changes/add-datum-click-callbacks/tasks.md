## 1. Verify native input behavior

- [ ] 1.1 Run a rendered probe on the supported DearCyGui build for press/release, release outside, drag out and back, clipped/hidden targets, overlapping targets, and interaction with plot panning and range-box tools. Confirm how to identify a completed click without interfering with navigation or tool ownership.

## 2. Implement the callback and lifecycle

- [ ] 2.1 Export the frozen event and payload types and add the nullable `on_datum_click` constructor option and runtime property.
- [ ] 2.2 Wire point and candle hit regions to a chart-owned dispatcher via current registrations. Preserve tooltip behavior, draw order, assigned axes, and axis fit; distinguish raw, missing, and zero volume without changing chart volume rendering.
- [ ] 2.3 Snapshot completed hits for delivery on the DearCyGui callback queue. Invalidate outdated hits on data/geometry rebuild, registration or listener changes, and successful chart restore. Keep restore transactional and the live listener outside the chart document.

## 3. Verify and document

- [ ] 3.1 Add focused tests for payloads and index alignment with missing/duplicate observations, collapse/restore, raw/zero/missing volume, and queued events across replacement, streaming edits, unregistration, callback changes and snapshot restore.
- [ ] 3.2 Add rendered input coverage for tooltips on/off, overlapping targets, a secondary Y axis, legend-hidden and clipped hits, cancellation and non-primary clicks, and preservation of pan, zoom, context menus and tool gestures. Run the relevant tooltip, series, collapse, streaming, interactive-tool and persistence regression tests.
- [ ] 3.3 Use the `data-source-widgets` skill for demo widget ownership and lifecycle; add a provider-neutral `DatumInspector` widget to the demo's control pane (not a provider registry entry). Wire it to candle and toy weekly liquidity clicks and demo-owned positional metadata; show the event identity and raw values, explicitly distinguish absent volume, and clear or mark stale information on replacement/removal/restore.
- [ ] 3.4 Add focused demo tests for initial state, candle and toy point inspection, duplicate timestamps resolved by index, stale display after data replacement/removal/restore, and preserving the prior valid display on irrelevant gestures. Document the manual demo path and the API, queue, and positional lookup contract in the README.
- [ ] 3.5 Run `openspec validate add-datum-click-callbacks --strict --no-interactive` before marking the change complete.
