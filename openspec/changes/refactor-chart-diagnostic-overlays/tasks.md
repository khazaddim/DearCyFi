## 1. Implementation

- [x] 1.1 Map current diagnostic creation, Y1 range/scale changes, chart-state diagnostic cleanup and existing tests; preserve the three digital items and their X/color semantics.
- [x] 1.2 Move diagnostics to Y1, map their bottom-anchored display fractions through the current Y1 range/scale/inversion, and exclude them from fit, legends and hits. Do not modify Y2/Y3 or invent Y1 bounds.
- [x] 1.3 Remove Y2 diagnostic reservation and snapshot rollback handling; preserve host-owned Y2/Y3 presentation and ordinary chart behavior.

## 2. Verification and documentation

- [x] 2.1 Add focused tests for Y2/Y3 coexistence, Y1 fit exclusion, disabled/uninitialized Y1, range/scale/inversion/resize refresh and bottom anchoring.
- [x] 2.2 Run rendered diagnostics checks for X extents, overlap/pulse colors, click-through and snapshot/restore; run existing chart diagnostics and series-axis regressions.
- [x] 2.3 Update README from proposed to implemented behavior after verification, and run strict OpenSpec validation.

Verification note: the existing collapse-coordination suite has one unrelated
baseline failure (`--01-01` expected versus `01-01` produced); its diagnostics
menu test passes.
