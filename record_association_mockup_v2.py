"""V2: full-height valuation timing bands and dotted centers, using drawing API.

Run: .venv-dcg/Scripts/python.exe record_association_mockup_v2.py
Smoke: same command with --smoke --screenshot record-association-v2.png

Reuses V1's synthetic records, delta candle and separate controls window; no
production renderer/provider imports. Bands are explicit decorative host timing
windows, not inferred uncertainty or measured broker valuation. In this fixture
all windows are symmetric about the supplied group time.

DrawRect/DrawLine have no native infinite-height mode. A synchronous plot handler
updates their Y bounds after the plot draws (only when bounds change), for the
next frame. Shading can therefore lag a Y gesture by one frame in this prototype.
No huge coordinates or mathematical infinities are passed to drawing primitives.
This handler is Python shading work, not a claim of callback-free native bands;
DrawPlotLink connectors retain native projection and are never repositioned here.
"""
import argparse
from pathlib import Path
from time import sleep

import dearcygui as dcg

from record_association_mockup import COLORS, Mockup as BaseMockup


class BandBounds(dcg.CustomHandler):
    """Updates shading for the next frame without queued callback races."""

    def __init__(self, context, app):
        super().__init__(context)
        self.app = app

    def check_can_bind(self, item):
        return isinstance(item, dcg.Plot)

    def run(self, item):
        self.app.update_band_bounds()


class Mockup(BaseMockup):
    default_window_width = 6.0

    def __init__(self, context):
        self.window_width = self.default_window_width
        self.opacity = 28
        self.show_bands = True
        self.show_guides = True
        self.band_updates = 0
        self.band_bounds = None
        super().__init__(context)
        self.plot.handlers = [*self.plot.handlers, self.bounds_handler]

    def build_controls(self):
        super().build_controls()
        context = self.controls.context
        self.length_control.show = False
        for item in self.controls.window.children:
            if isinstance(item, dcg.Text) and item.value.startswith("Tick length"):
                item.show = False
        with self.controls.window:
            dcg.Slider(context, before=self.group_control, label="Timing window width (source seconds)", min_value=.5, max_value=30.,
                       value=self.window_width, callback=lambda s, t, v: self.change("window_width", v))
            dcg.Slider(context, before=self.group_control, label="Band opacity (0..100%)", min_value=0., max_value=100., value=100*self.opacity/255,
                       callback=lambda s, t, v: self.change("opacity", round(v*255/100)))
            dcg.Checkbox(context, before=self.group_control, label="Timing bands", value=True,
                         callback=lambda s, t, v: self.change("show_bands", v))
            dcg.Checkbox(context, before=self.group_control, label="Dashed centers", value=True,
                         callback=lambda s, t, v: self.change("show_guides", v))
            dcg.Text(context, value="V2 replaces finite ticks with full-height drawing bands and short dashed centers.")
            dcg.Text(context, value="Width is a supplied timing window, not a price or confidence interval.")
            dcg.Text(context, value="Python plot-handler Y updates for shading only; Y gestures can lag one frame.")

    def rebuild(self):
        super().rebuild()
        # Remove V1's finite ticks; leave its exact-record highlights and links.
        for tick in self.ticks:
            tick.delete_item()
        self.ticks = []
        if not hasattr(self, "background"):
            self.background = dcg.DrawInPlot(self.context, parent=self.plot, before=self.sources[0], ignore_fit=True)
            self.dashed = dcg.Pattern.dashed(self.context, dash_length=4, gap_length=6,
                                             screen_space=True, x_mode="length", scale_factor=1/10)
            self.bounds_handler = BandBounds(self.context, self)
        self.background.children = []
        self.bands = []
        self.guides = []
        self.windows = []
        # Rebuilt decorations inherit the accumulated buffer instead of
        # resetting to the current view and shifting the dotted pattern.
        lo, hi = self.band_bounds if self.band_bounds is not None else (0, 1)
        with self.background:
            for index, (gid, (_, _, source_time)) in enumerate(self.groups.items()):
                color = COLORS[index % len(COLORS)]
                left = source_time - self.window_width/2
                right = source_time + self.window_width/2
                self.windows.append((left, source_time, right))
                emphasized = gid == self.inspected
                self.bands.append(dcg.DrawRect(self.context,
                    pmin=(self.x(left), lo), pmax=(self.x(right), hi), color=0,
                    fill=(*color[:3], min(255, self.opacity+(15 if emphasized else 0)))))
                self.guides.append(dcg.DrawLine(self.context,
                    p1=(self.x(source_time), lo), p2=(self.x(source_time), hi),
                    color=color, thickness=-(2.5 if emphasized else 2.0), pattern=self.dashed))
        self.update_band_bounds()
        self.gate()

    def update_band_bounds(self):
        lo, hi = sorted((self.plot.Y1.min, self.plot.Y1.max))
        span = hi - lo
        if span <= 0:
            return
        # Expand only: zooming back in must not shrink or recenter geometry.
        # ignore_fit=True on the owner excludes this padding from auto-fit.
        if self.band_bounds is not None:
            bottom, top = self.band_bounds
            if bottom <= lo - span and hi + span <= top:
                return
            lo, hi = min(bottom, lo - 8 * span), max(top, hi + 8 * span)
        else:
            lo, hi = lo - 8 * span, hi + 8 * span
        self.band_bounds = (lo, hi)
        self.band_updates += 1
        for band, guide in zip(self.bands, self.guides):
            band.pmin = (band.pmin[0], lo)
            band.pmax = (band.pmax[0], hi)
            guide.p1 = (guide.p1[0], lo)
            guide.p2 = (guide.p2[0], hi)

    def gate(self, *_):
        super().gate()
        if not hasattr(self, "background"):
            return
        self.background.show = self.meta.show and self.meta.enabled
        for band in self.bands:
            band.show = self.show_bands
        for guide in self.guides:
            guide.show = self.show_guides


def smoke(context, app):
    # V1's finite-tick assertions do not apply to V2; exercise equivalent source
    # states below plus actual framebuffer checks for full-height timing bands.
    import numpy as np

    def frames():
        for _ in range(6):
            context.inject_mouse_pos(-10, -10)
            context.viewport.render_frame()
            app.controls.render()
            sleep(.01)

    frames()
    assert len(app.links) == 9
    assert app.plot.children[0] is app.background
    for lo, hi in [(1.65, 2.85), (-10, 10), (2.10, 2.20)]:
        links, refreshes = list(app.links), app.refreshes
        app.plot.Y1.configure(min=lo, max=hi)
        frames()
        assert app.band_bounds[0] <= lo and app.band_bounds[1] >= hi
        assert all(band.pmin[1] <= lo and band.pmax[1] >= hi for band in app.bands)
        assert all(guide.p1[1] <= lo and guide.p2[1] >= hi for guide in app.guides)
        assert app.links == links and app.refreshes == refreshes
    app.plot.Y2.configure(min=499, max=505)
    app.plot.Y3.configure(min=.3, max=.8)
    frames()
    updates = app.band_updates
    frames()
    assert app.band_updates == updates
    app.change("window_width", 12.)
    assert app.windows[0] == (14, 20, 26)
    app.change("collapsed", True)
    frames()
    assert app.guides[2].p1[0] == 85
    assert app.bands[2].pmin[0] == 79 and app.bands[2].pmax[0] == 91
    app.change("collapsed", False)
    app.change("hidden_source", True)
    frames()
    assert len(app.links) == 3
    app.change("hidden_source", False)
    app.change("stale", True)
    frames()
    assert len(app.links) == 4
    app.change("stale", False)
    app.change("midpoint", False)
    frames()
    assert len(app.links) == 8
    app.change("midpoint", True)
    app.select(None, None, "delta candle")
    frames()
    assert len(app.links) == 9
    app.select(None, None, "None")
    app.meta.enabled = False
    frames()
    assert not app.background.show
    app.meta.enabled = True
    app.meta.show = False
    frames()
    assert not app.background.show
    app.meta.show = True
    app.change("window_width", 6.)
    app.view(True)
    # Visual proof: compare a band-only frame with hidden shading. Changes must
    # span the interior chart vertically, not just a bottom digital trace.
    app.change("show_guides", False)
    frames()
    shaded = np.asarray(context.viewport.framebuffer.read()).copy()
    app.change("show_guides", True)
    frames()
    dotted = np.asarray(context.viewport.framebuffer.read()).copy()
    guide_pixels = np.any(dotted != shaded, axis=2)
    transitions = np.count_nonzero(guide_pixels[1:] != guide_pixels[:-1], axis=0)
    assert transitions.max() > 20, "Center guide did not render repeated dotted gaps"
    app.change("show_guides", False)
    app.change("show_bands", False)
    frames()
    plain = np.asarray(context.viewport.framebuffer.read()).copy()
    changed = np.any(shaded != plain, axis=2)
    rows = np.flatnonzero(changed.any(axis=1))
    assert rows.size > shaded.shape[0]*.65, "Band did not shade the full plot height"
    app.change("show_bands", True)
    app.change("show_guides", True)
    app.controls.open(visible=False)
    frames()
    app.controls.hide()
    app.controls.open(visible=False)
    frames()
    assert app.controls.shown
    app.controls.hide()
    print("PASS V2: full-height framebuffer shading, dotted native patterns, Y1/Y2/Y3 transforms, unchanged connector items, window width, gap projection, hidden/stale/missing members, whole-series gating and controls reopen.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--screenshot", type=Path)
    parser.add_argument("--controls-screenshot", type=Path)
    parser.add_argument("--close-up", action="store_true")
    parser.add_argument("--delta-candle", action="store_true")
    args = parser.parse_args()
    context = dcg.Context()
    app = Mockup(context)
    context.viewport.initialize(title="Association mockup V2 / timing regions", width=1250, height=980,
                                visible=not args.smoke, always_submit_to_gpu=True)
    context.viewport.wait_for_input = False
    context.viewport.retrieve_framebuffer = bool(args.screenshot or args.smoke)
    try:
        if args.smoke:
            smoke(context, app)
        if args.close_up or args.delta_candle:
            app.select(None, None, "delta candle" if args.delta_candle else "revision/repeat")
            app.view(True)
        elif args.smoke:
            app.view(False)
        for _ in range(6):
            context.viewport.render_frame()
            app.controls.render()
        if args.screenshot:
            import numpy as np
            from PIL import Image
            Image.fromarray(np.asarray(context.viewport.framebuffer.read())[::-1]).save(args.screenshot)
        if args.controls_screenshot:
            import numpy as np
            from PIL import Image
            app.controls.open(visible=not args.smoke)
            app.controls.context.viewport.retrieve_framebuffer = True
            for _ in range(6):
                app.controls.render()
            Image.fromarray(np.asarray(app.controls.context.viewport.framebuffer.read())[::-1]).save(args.controls_screenshot)
        if not args.smoke:
            while context.running:
                context.viewport.render_frame()
                app.controls.render()
                sleep(.01)
    finally:
        app.controls.destroy()
        context.viewport.destroy()


if __name__ == "__main__":
    main()
