## 1. Confirm integration contracts

- [ ] 1.1 After proposal approval, reconcile package exports, registration, datum-click dispatcher, pending OpenSpec dependencies and the current snapshot envelope; confirm the demo submodule landing path.
- [ ] 1.2 Define the normalized fixture record types and APIs from the design, including aligned array/row-ID validation, immutable generations, convention and outcome descriptors, and frozen timing profiles.

## 2. Implement reusable rendering and chart integration

- [ ] 2.1 Implement quote composition, discrete/step gap semantics, collapse projection, atomic replacement and legend/fit/hover lifecycle.
- [ ] 2.2 Reuse scalar rendering and interactions for unit-aware analytics, bounded connections and diagnostics; prevent fixed-cadence streaming from coalescing either new type.
- [ ] 2.3 Add supplemental candle-layer registration/removal, quote datum payload and dispatch integration, and record-aware tooltip formatters.
- [ ] 2.4 Enforce the opt-in elapsed-time policy without changing ordinary chart controls. Update library documentation for APIs, units, defaults, lookup, and compatibility.

## 3. Build the demo workspace

- [ ] 3.1 Add the isolated sibling tab in the existing demo submodule; wire each real series into deterministic local fixtures as it becomes available.
- [ ] 3.2 Link elapsed-time navigation and cursor, add independent metric scales, source controls, native/matched time bases, and frozen profile/variant diagnostics.
- [ ] 3.3 Bind current-generation datum hits to exact record IDs; implement persistent pin, linked input highlighting, Clear, Reveal, and stale work handling.
- [ ] 3.4 Deliver all fixture scenarios, seed/reset and deterministic event playback; ensure tab exit, repeated Play/Pause, and contract changes do not affect the existing tabs. Add the README walkthrough.

## 4. Integrate chart persistence

- [ ] 4.1 Add explicit validators and capture/restore handlers for quote, analytics and supplemental candles, keeping primary candles, drawing history, and visibility semantics unchanged.
- [ ] 4.2 Rebind fixture provenance only after validating exact identity and data/order following successful restore; cover unresolved references and invalid/collapsed-document rollback.

## 5. Verify and deliver

- [ ] 5.1 Add focused automated coverage for fixture, series, chart, and coordinator behavior using the acceptance groups below, preserving existing regression suites.
- [ ] 5.2 Run the actual demo with the supported custom DearCyGui build; verify legend/fit/hover, gesture arbitration, linked panes and pinned highlights, deterministic playback, tab isolation and snapshot behavior. Record dense-workload measurements against the design target.
- [ ] 5.3 Run strict OpenSpec validation, publish the tested demo revision with its parent gitlink, and check off only verified implementation work.

### Acceptance coverage for the source handoff

| Handoff cases | Verify |
| --- | --- |
| F01-F07 | Composition and source overlays; raw quality states; exact hold boundary; empty/isolated fit; legend hide/redraw; duplicate times; failed updates preserve prior targets and maps. |
| F08-F13 | Signs, IV above 100 percent and convention mismatches; named matched differences without fabricated zeroes; Y1/Y2/Y3 and independent linked pane scales; visibility does not change results. |
| F14-F19 | Missing source times and independent receipts; DST/early close; cutoff ties and reconnection; invalid/delayed revisions; zero, independent and joint offsets; empty and retrospective-only paths. |
| F20-F26 | Custom hover and clicks with markers/tooltips off; overlaps/drag/drawing-tool arbitration; stale events after reordering or restore; exact lineage vs. nearest input; unknown broker assumptions; stable pin and explicit reveal/clear; contract/deletion lifecycle. |
| F27-F30 | Canonical chart round trip and atomic rejection of bad/unknown kinds; resolved vs. unmatched artifact bindings; delayed-load rejection; dense detail and hidden fit without analytical data loss. |
| F31-F35 | Run the actual offline tab with labeled fixtures; deterministic reset/seed and playback including equal-time events; existing-tab isolation; use real controls to pin and reveal exact inputs. |

External provider schema, model accuracy, and empirical acceptance are explicitly
not covered by the synthetic fixture or by this change.
