## Context

The chart creates three transient `dcg.PlotDigital` items for label extents,
overlaps and date-context pulses. They previously used Y2 with a fixed 0-1 range
and hidden/locked axis controls. Their Y values are display fractions, not
application data: `1 -> 0` for extents/overlaps and `0.65 -> 0` for pulses.
The chart-state adapter previously also saved/restored Y2 diagnostic controls.

## Decisions

- Keep the three digital items, colors and X calculations. Assign them to Y1
  and explicitly exclude them from fitting and legends; do not add hit targets.
- Native `PlotDigital` treats Y values as screen-pixel multipliers, not Y-axis
  data coordinates. Preserve the existing fractions and use the native 8-pixel
  bit height and 4-pixel gap, so flags remain compact bottom traces. Use a
  1-pixel native line weight to retain the baseline between intervals. Stack
  visible diagnostics in distinct lanes and cancel the final stack offset so
  application digital series stay unaffected. Inverted Y1 moves native digital
  anchoring to the top; suppress native pixels and use a passive `DrawInPlot`
  fallback for that direction. Project fixed pixel heights and lane offsets
  through Y1's linear, logarithmic or symmetric logarithmic scale from the
  visible bottom, without inventing or mutating price bounds.
- If Y1 has no finite visible range, omit flags until one exists; do not invent
  bounds or force Y1 enabled. Update flags on Y1 range/scale/inversion and
  viewport changes as well as X-axis refresh/toggle events.
- Never set Y2/Y3 axis controls or reserve those axes for diagnostics. Remove
  diagnostic Y2 state from chart-state rollback/restore handling; ordinary Y2
  and Y3 settings must remain host-owned and round trip normally.
- Keep diagnostics transient and lazy. They must not create registrations,
  snapshot records, legend entries, hits, fitting bounds or price data.
- Insert diagnostics before application plot items so native digital stacking
  from an application series cannot move flags away from the bottom; cancel
  the final flag's stack offset so following application digital items are unaffected.
- Full-height translucent X regions were observed when using a plot-height
  digital bit height. Preserve that idea separately as a future
  [vertical shaded regions feature](../../../dearcyfi_vertical_shaded_regions.md),
  not as diagnostic behavior.

## Verification

- With Y2/Y3 assigned to application series, enable/disable both diagnostics
  and verify that their enablement, labels, ranges, locks and fit remain intact.
- Compare Y1 fit bounds before/after diagnostics with price data present and
  with no price data; verify flags contribute no fit.
- Render bottom anchoring and fixed compact pixel heights at different Y1
  ranges, inverted and logarithmic Y1, and viewport sizes. Verify no diagonal
  movement or price-coordinate anchoring when Y1 pans/zooms and no full-height
  shading obscures application data.
- Verify X extents, overlap colors, date pulses, toggles, click-through and
  snapshot/restore behavior. Ordinary charts with diagnostics off stay unchanged.
