## Context

The chart creates three transient `dcg.PlotDigital` items for label extents,
overlaps and date-context pulses. They currently use Y2 with a fixed 0-1 range
and hidden/locked axis controls. Their Y values are display fractions, not
application data: `1 -> 0` for extents/overlaps and `0.65 -> 0` for pulses.
The chart-state adapter currently also saves/restores Y2 diagnostic controls.

## Decisions

- Keep the three digital items, colors and X calculations. Assign them to Y1
  and explicitly exclude them from fitting and legends; do not add hit targets.
- Convert the existing bottom-anchored display fractions into Y1 data
  coordinates from its current visible range. Preserve the bottom anchor even
  when Y1 is inverted; for a logarithmic range use its visible scale rather
  than a linear interpolation in price.
- If Y1 has no finite visible range, omit flags until one exists; do not invent
  bounds or force Y1 enabled. Update flags on Y1 range/scale/inversion and
  viewport changes as well as X-axis refresh/toggle events.
- Never set Y2/Y3 axis controls or reserve those axes for diagnostics. Remove
  diagnostic Y2 state from chart-state rollback/restore handling; ordinary Y2
  and Y3 settings must remain host-owned and round trip normally.
- Keep diagnostics transient and lazy. They must not create registrations,
  snapshot records, legend entries, hits, fitting bounds or price data.

## Verification

- With Y2/Y3 assigned to application series, enable/disable both diagnostics
  and verify that their enablement, labels, ranges, locks and fit remain intact.
- Compare Y1 fit bounds before/after diagnostics with price data present and
  with no price data; verify flags contribute no fit.
- Render bottom anchoring and relative heights at different Y1 ranges,
  inverted and logarithmic Y1, and viewport sizes. Verify no diagonal
  movement or price-coordinate anchoring when Y1 pans/zooms.
- Verify X extents, overlap colors, date pulses, toggles, click-through and
  snapshot/restore behavior. Ordinary charts with diagnostics off stay unchanged.
