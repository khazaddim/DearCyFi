# Change: Keep Y2 and Y3 available when chart diagnostics are enabled

## Why

Label-overlap and date-context diagnostics are X-axis flags, not price or
indicator observations. They previously reserved Y2, locked it to 0-1 and hid its
controls, making it unavailable for application data such as econometrics and
Greeks. Y2 and Y3 should remain host-owned even when diagnostics are active.

## What Changes

- Move the existing label-overlap and date-context digital flags to Y1 as
  non-fitting, passive decorations. Keep them anchored to the visible bottom of
  the plot, not to a fixed price or to Y2/Y3.
- Keep flags compact at the bottom: extents/overlaps use an 8-pixel native bit
  height and date-context pulses use 0.65 of that height. Keep visible signals
  in distinct bottom lanes; preserve colors, X extents, toggles and off-by-default
  behavior.
- Do not modify Y2/Y3 enablement, labels, ranges, locks, menus or fitting. Do
  not lock, fit or otherwise change Y1's price range because flags are shown.
- Keep flags click-through and out of legends and snapshots; refresh them on
  Y1 range/inversion/viewport changes and when diagnostics are toggled.
- Preserve ordinary chart behavior when diagnostics are off; do not add a new
  series kind or a provider dependency.

## Impact

- Modified capability: `label-overlap-diagnostic`.
- Affected code: `src/dearcyfi/core.py`, chart-state diagnostic
  cleanup, focused tests and README.
- The runtime now shares Y1 for passive flags and leaves Y2/Y3 host-owned.
