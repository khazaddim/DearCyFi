# Future feature: vertical shaded chart regions

Status: idea recorded; no production feature implemented or approved. A standalone
association mockup experiment is available in `record_association_mockup_v2.py`.

The chart diagnostic experiment accidentally made native `PlotDigital` flags
span the full plot height. The user observed that this could be useful as a
separate feature: translucent vertical X-time regions that span the chart
height, for example to mark sessions, events or other intervals without
covering the data.

This is intentionally separate from chart diagnostics. Diagnostics should stay
as compact, distinct traces at the visible bottom, not as full-height shading.

Possible future behavior:

- Opt-in explicit X intervals or event windows, with host-provided colors and
  opacity; consider optional partial height if a future use case needs it.
- Draw behind application series and preserve candle/indicator visibility.
- Keep regions passive and non-fitting by default; Y2/Y3 stay host-owned.
- Follow X pan/zoom and time-collapse projection; do not treat a region as
  price data or silently derive it from diagnostics.
- Consider a dedicated `DrawInPlot` layer with `DrawRect` primitives for
  deliberate sizing and layering instead of misusing native `PlotDigital`
  bit height. Native digital items are screen-pixel traces, not a general
  full-height shading API.

## Standalone association experiment

Run `.\.venv-dcg\Scripts\python.exe record_association_mockup_v2.py --close-up`.
The experiment uses drawing rectangles for timing bands and native dotted line
patterns for their centers, with adjustable width/opacity in a separate controls
window. It retains V1 for comparison. A synchronous plot handler updates band
and guide Y extents after drawing for the next frame, so Y gestures can show
one-frame shading lag. It does not use `PlotDigital`, modify DearCyGui or claim
callback-free native full-height drawing. Association connector projection stays
native; the experiment is not production implementation or acceptance.
