"""Drawing-only DearCyGui point-in-time bid/ask and analytics visual mockup.

Bid/ask brackets and filled midpoint diamonds show six independent observations.
Independent quote and analytics glyph weights follow timestamp spacing.
Optional larger hollow diamonds use synthetic bid/ask sizes, not traded volume.
Analytics show selected estimate/reference pairs at independent timestamps, with
optional solid pair links, dotted chronological guides, calculated-value violins,
and median / middle-50% / middle-90% overlays from synthetic distributions.
All six observations and analytic values are synthetic. No DearCyFi series,
financial model, hover tooltips, datum callbacks or invisible buttons are used.

Run with a Python environment containing dearcygui:
    python quote_analytics_mockup.py
    python quote_analytics_mockup.py --smoke --screenshot mockup.png
"""

import argparse
from dataclasses import dataclass
from functools import cache, cached_property, partial
from math import exp, expm1, log
from pathlib import Path
from time import sleep

import dearcygui as dcg


BID = (67, 206, 195, 255)
ASK = (243, 139, 168, 255)
MID = (245, 212, 114, 255)
WEIGHTED = (188, 167, 245, 255)
REFERENCE = (111, 168, 255, 255)
CALCULATED = (245, 183, 99, 255)
MUTED = (140, 155, 177, 255)
TIMES = (0, 12, 25, 39, 52, 68)
# Selected references are paired by record position, not a nearest-time lookup.
# Earlier, later and same-time cases include references outside the estimate span.
REFERENCE_TIMES = (-3, 16, 25, 34, 63, 72)
QUOTE_INTERVAL = min(right - left for left, right in zip(TIMES, TIMES[1:]))
BIDS = (2.10, 2.16, 2.32, 2.27, 2.18, 2.24)
ASKS = (2.22, 2.29, 2.49, 2.42, 2.30, 2.38)
MIDS = tuple((bid + ask) / 2 for bid, ask in zip(BIDS, ASKS))
# Synthetic displayed quote sizes, not executed volume. The first pair is equal
# so the optional hollow outline surrounds the filled midpoint at the same price.
BID_SIZES = (10, 30, 20, 10, 15, 40)
ASK_SIZES = (10, 10, 40, 30, 30, 20)
# Imposed comparison values, not Greeks calculated from these sample prices.
METRICS = {
    "Delta": {
        "unit": "Signed long-put delta / share",
        "reference": (-0.180, -0.190, -0.224, -0.216, -0.199, -0.207),
        "calculated": (-0.183, -0.187, -0.217, -0.223, -0.203, -0.211),
        "limits": (-0.24, -0.16),
    },
    "IV": {
        "unit": "Implied volatility (%)",
        "reference": (20.4, 20.7, 22.0, 21.5, 20.8, 21.1),
        "calculated": (20.6, 20.5, 21.6, 21.9, 21.0, 21.3),
        "limits": (19.8, 22.5),
    },
    "Vega": {
        "unit": "Vega: premium $ / volatility percentage point / share",
        "reference": (0.074, 0.076, 0.081, 0.080, 0.077, 0.078),
        "calculated": (0.075, 0.075, 0.080, 0.081, 0.078, 0.079),
        "limits": (0.071, 0.084),
    },
}


def weighted_midpoint(bid: float, ask: float, bid_size: float | None,
                      ask_size: float | None) -> float | None:
    """Return the opposite-side size-weighted price, or None without sizes."""
    if bid_size is None or ask_size is None:
        return None
    total = bid_size + ask_size
    if total == 0:
        return None
    return (ask * bid_size + bid * ask_size) / total


@dataclass(frozen=True)
class SyntheticDistribution:
    """Explicit skewed-logistic visual fixture, not candle-derived uncertainty.

    The quantile transform is Q(p) = median + scale * expm1(skew * logit(p))
    / skew; skew=0 is the logistic limit. Its positive derivative defines the
    density. Only the 1st through 99th percentiles are drawn, not hard bounds.
    """

    median: float
    scale: float
    skew: float

    def quantile(self, probability: float) -> float:
        logit = log(probability / (1 - probability))
        offset = logit if self.skew == 0 else expm1(self.skew * logit) / self.skew
        return self.median + self.scale * offset

    @cached_property
    def profile(self) -> tuple[tuple[float, float], ...]:
        points = []
        for index in range(65):
            probability = 0.01 + 0.98 * index / 64
            logit = log(probability / (1 - probability))
            density = probability * (1 - probability) / (self.scale * exp(self.skew * logit))
            points.append((self.quantile(probability), density))
        return tuple(points)

    @cached_property
    def quantiles(self) -> tuple[float, ...]:
        return tuple(self.quantile(probability) for probability in (0.05, 0.25, 0.50, 0.75, 0.95))


# The distribution medians deliberately differ from the preferred estimates.
# All parameters are imposed visual examples; no financial model is fitted.
DISTRIBUTIONS = {
    name: tuple(
        SyntheticDistribution(
            median=estimate + offset * (metric["limits"][1] - metric["limits"][0]) * 0.03,
            scale=(metric["limits"][1] - metric["limits"][0]) * 0.03 * (0.75 + 0.05 * index),
            skew=skew,
        )
        for index, (estimate, offset, skew) in enumerate(zip(
            metric["calculated"], (-0.2, 0.15, 0, 0.2, -0.1, 0.1), (0, 0.12, -0.12, 0.18, -0.08, 0.1),
        ))
    )
    for name, metric in METRICS.items()
}


@cache
def density_peak(metric: str) -> float:
    """Shared density-to-width normalization for one synthetic metric."""
    return max(density for distribution in DISTRIBUTIONS[metric] for _, density in distribution.profile)


class Mockup:
    """Small visual composition using Draw* primitives in two ordinary plots."""

    def __init__(self, context):
        self.context = context
        self.metric = "Delta"
        self.markers = True
        self.violins = False
        self.quantiles = True
        self.guides = False
        self.guide_pattern = None
        self.pairs = True
        self.pair_connectors = None
        self.weighted = True
        self.glyph_weight = 0.25
        self.analytics_weight = 0.25
        self.glyph_scale = 1.0
        self._x_units_per_pixel = None
        self._quote_view_size = None
        self._analytics_view_size = None
        self._analytics_x_units_per_pixel = None
        self._analytics_half_width = 0.0
        self._analytics_marker_scale = 1.0
        with dcg.Window(context, primary=True, label="Quote / Analytics Design") as window:
            window.theme = dcg.ThemeColorImGui(
                context, window_bg=(19, 24, 34), text=(226, 232, 243),
                border=(55, 66, 84), frame_bg=(31, 40, 56), check_mark=BID,
            )
            dcg.Text(context, value="BID / ASK + ANALYTICS    |    VISUAL DESIGN MOCKUP")
            dcg.Text(context, value="Synthetic SPY put | 15 DTE | six observations | no market data or pricing model", color=MUTED)
            with dcg.HorizontalLayout(context):
                self.metric_control = dcg.Combo(
                    context, label="Metric", items=list(METRICS), value=self.metric,
                    width=115, callback=self.change_metric,
                )
                self.marker_control = dcg.Checkbox(
                    context, label="Analytics markers", value=True,
                    callback=self.change_markers,
                )
                self.pair_control = dcg.Checkbox(
                    context, label="Selected pair links", value=self.pairs,
                    callback=partial(self.change_analytics, "pairs"),
                )
                self.weighted_control = dcg.Checkbox(
                    context, label="Size-weighted midpoint", value=self.weighted,
                    callback=self.change_weighted,
                )
                self.reset_control = dcg.Button(context, label="Reset view", callback=self.reset_view)
                self.weight_control = dcg.Slider(
                    context, label="Quote glyph weight", width=130, value=self.glyph_weight,
                    min_value=0.10, max_value=0.45, print_format="%.2f", no_input=True,
                    callback=self.change_glyph_weight,
                )
            with dcg.HorizontalLayout(context):
                self.violin_control = dcg.Checkbox(
                    context, label="Uncertainty violins", value=False,
                    callback=partial(self.change_analytics, "violins"),
                )
                self.quantile_control = dcg.Checkbox(
                    context, label="Quantiles: 50% / 90% + median", value=self.quantiles,
                    callback=partial(self.change_analytics, "quantiles"),
                )
                self.guide_control = dcg.Checkbox(
                    context, label="Dotted analytics guides", value=False,
                    callback=partial(self.change_analytics, "guides"),
                )
                self.analytics_weight_control = dcg.Slider(
                    context, label="Analytics glyph weight", width=150, value=self.analytics_weight,
                    min_value=0.10, max_value=0.45, print_format="%.2f", no_input=True,
                    callback=self.change_analytics_weight,
                )
            plot_theme = dcg.ThemeColorImPlot(
                context, frame_bg=(19, 24, 34), plot_bg=(23, 30, 43),
                axis_grid=(54, 66, 85, 100), axis_text=(174, 186, 207),
                plot_border=(57, 70, 91),
            )
            with dcg.Plot(context, label="Option premium", width=-1, height=280,
                          theme=plot_theme, no_legend=True) as self.price_plot:
                self.quotes = dcg.DrawInPlot(context)
            self.price_plot.handlers = [dcg.RenderHandler(context, callback=self.resize_quotes)]
            self.price_plot.X1.label = "Elapsed time (seconds, synthetic)"
            self.price_plot.Y1.label = "Option premium ($ / share)"
            with dcg.HorizontalLayout(context):
                dcg.Text(context, value="Lower bracket: bid", color=BID)
                dcg.Text(context, value="Upper bracket: ask", color=ASK)
                dcg.Text(context, value="Filled diamond: midpoint", color=MID)
                dcg.Text(context, value="Hollow diamond: size-weighted (synthetic sizes)", color=WEIGHTED)
            dcg.Text(context, value="Bracket separation = spread at that observation. Short legs are decorative; no duration is implied.", color=MUTED)
            with dcg.Plot(context, label="Analytics comparison", width=-1, height=300,
                          theme=plot_theme, no_legend=True) as self.metric_plot:
                self.analytics = dcg.DrawInPlot(context)
            self.metric_plot.handlers = [dcg.RenderHandler(context, callback=self.resize_analytics)]
            self.metric_plot.X1.label = "Each point uses its own timestamp (seconds, synthetic)"
            self.metric_plot.X1.linked_axis = self.price_plot.X1
            with dcg.HorizontalLayout(context):
                dcg.Text(context, value="Blue dot: paired reference", color=REFERENCE)
                dcg.Text(context, value="Yellow square: our estimate", color=CALCULATED)
                dcg.Text(context, value="| Solid segment: selected pair", color=MUTED)
            dcg.Text(context, value="Uncertainty belongs to yellow; pair displacement mixes time and value differences. Synthetic data; no pricing model.", color=MUTED)
            dcg.Text(context, value="White tick: median | Thick spine: middle 50% | Thin spine: middle 90% | Violin ends: 1st/99th percentiles.", color=MUTED)
            dcg.Text(context, value="Wheel: zoom | Left-drag: pan | Reset view. Violin width follows time scale; Greek values determine height.", color=MUTED)
        self.reset_view()

    def reset_view(self, sender=None, target=None, value=None):
        for axis in (self.price_plot.X1, self.metric_plot.X1):
            axis.configure(min=-5, max=74, no_initial_fit=True)
        self.price_plot.Y1.configure(min=2.02, max=2.57, no_initial_fit=True)
        self.change_metric(None, None, self.metric)

    def change_metric(self, sender, target, value):
        self.metric = value
        metric = METRICS[value]
        self.metric_plot.Y1.label = metric["unit"]
        low, high = metric["limits"]
        self.metric_plot.Y1.configure(min=low, max=high, no_initial_fit=True)
        self.render()

    def change_markers(self, sender, target, value):
        self.markers = value
        self.render()

    def change_weighted(self, sender, target, value):
        self.weighted = value
        self.render()

    def change_glyph_weight(self, sender, target, value):
        self.glyph_weight = value
        self.update_glyph_scale()

    def change_analytics_weight(self, sender, target, value):
        self.analytics_weight = value
        self.update_analytics_width()

    def change_analytics(self, attribute, sender, target, value):
        setattr(self, attribute, value)
        self.render_analytics()

    def resize_analytics(self, sender, target, value):
        span = self.metric_plot.X1.max - self.metric_plot.X1.min
        width = self.metric_plot.state.content_region_avail[0]
        view_size = (span, width)
        if view_size == self._analytics_view_size:
            return
        self._analytics_view_size = view_size
        self._analytics_x_units_per_pixel = span / width
        self.update_analytics_width()

    def update_analytics_width(self):
        if self._analytics_x_units_per_pixel is None:
            return
        # Violin/quantile widths are candle-like time-coordinate widths, not
        # capped screen-pixel markers. Only the point markers retain a pixel cap.
        half_width = QUOTE_INTERVAL * self.analytics_weight
        marker_scale = min(1.0, half_width / (9 * self._analytics_x_units_per_pixel))
        if half_width == self._analytics_half_width and marker_scale == self._analytics_marker_scale:
            return
        self._analytics_half_width = half_width
        self._analytics_marker_scale = marker_scale
        self.render_analytics()

    def resize_quotes(self, sender, target, value):
        # Read the rendered plot area, not the widget rectangle including axes.
        # This also catches programmatic ranges and linked-axis updates.
        span = self.price_plot.X1.max - self.price_plot.X1.min
        width = self.price_plot.state.content_region_avail[0]
        view_size = (span, width)
        if view_size == self._quote_view_size:
            return
        self._quote_view_size = view_size
        self._x_units_per_pixel = span / width
        self.update_glyph_scale()

    def update_glyph_scale(self):
        if self._x_units_per_pixel is None:
            return  # The plot has not rendered its first frame yet.
        # Like candle weight, the fraction controls half-width relative to the
        # timestamp interval. The smallest interval makes denser pairs govern
        # the width budget. Never exceed the original 9px half-width.
        scale = min(1.0, QUOTE_INTERVAL * self.glyph_weight / (9 * self._x_units_per_pixel))
        if scale == self.glyph_scale:
            return
        self.glyph_scale = scale
        for glyph in self.quotes.children:
            glyph.scales = (scale, scale)

    def render(self):
        context = self.context
        self.quotes.children = []
        with self.quotes:
            for x, bid, ask, mid, bid_size, ask_size in zip(TIMES, BIDS, ASKS, MIDS, BID_SIZES, ASK_SIZES):
                for price, color, leg in ((bid, BID, -5), (ask, ASK, 5)):
                    # Anchor prices in plot coordinates and preserve shape proportions.
                    # Screen Y increases downward, so bracket legs face inward.
                    with dcg.DrawingScale(context, origin=(x, price), scales=(self.glyph_scale, self.glyph_scale),
                                          no_parent_scaling=True, no_global_scaling=True):
                        dcg.DrawPolyline(context, points=((-9, leg), (-9, 0), (9, 0), (9, leg)),
                                         color=color, thickness=-2)
                if self.weighted:
                    weighted = weighted_midpoint(bid, ask, bid_size, ask_size)
                    if weighted is not None:
                        with dcg.DrawingScale(context, origin=(x, weighted), scales=(self.glyph_scale, self.glyph_scale),
                                              no_parent_scaling=True, no_global_scaling=True):
                            dcg.DrawPolygon(context, points=((0, -8), (8, 0), (0, 8), (-8, 0)),
                                            color=WEIGHTED, fill=0, thickness=-1)
                # Draw the smaller filled midpoint last so it remains prominent
                # when equal sizes put both derived prices at the same center.
                with dcg.DrawingScale(context, origin=(x, mid), scales=(self.glyph_scale, self.glyph_scale),
                                      no_parent_scaling=True, no_global_scaling=True):
                    dcg.DrawPolygon(context, points=((0, -3), (3, 0), (0, 3), (-3, 0)),
                                    color=MID, fill=MID, thickness=-1)
        self.render_analytics()

    def render_analytics(self):
        context = self.context
        metric = METRICS[self.metric]
        half_width = self._analytics_half_width
        self.analytics.children = []
        self.pair_connectors = None
        if self.guides and self.guide_pattern is None:
            # Pixel-scale textures keep the native dot/gap lengths in pixels.
            self.guide_pattern = dcg.Pattern.dotted(
                context, dot_size=2, spacing=5, upscale_factor=1, screen_space=True,
            )
        with self.analytics:
            if self.guides:
                for times, origin, color in ((REFERENCE_TIMES, "reference", REFERENCE),
                                             (TIMES, "calculated", CALCULATED)):
                    dcg.DrawPolyline(context, points=list(zip(times, metric[origin])),
                                     color=color, thickness=-1.5, pattern=self.guide_pattern)
            if self.violins:
                distributions = DISTRIBUTIONS[self.metric]
                # Unit-probability densities share one horizontal scale per metric;
                # no sample-count encoding or per-violin peak normalization.
                peak = density_peak(self.metric)
                for x, distribution in zip(TIMES, distributions):
                    left = [(x - half_width * density / peak, y) for y, density in distribution.profile]
                    right = [(x + half_width * density / peak, y) for y, density in reversed(distribution.profile)]
                    outline = left + right
                    dcg.DrawPolygon(context, points=outline, color=0, fill=(*CALCULATED[:3], 45), thickness=0)
                    dcg.DrawPolyline(context, points=outline + [outline[0]],
                                     color=(*CALCULATED[:3], 175), thickness=-1)
            if self.pairs:
                with dcg.DrawingList(context) as self.pair_connectors:
                    for estimate_time, reference_time, estimate, reference in zip(
                        TIMES, REFERENCE_TIMES, metric["calculated"], metric["reference"],
                    ):
                        dcg.DrawLine(context, p1=(estimate_time, estimate), p2=(reference_time, reference),
                                     color=MUTED, thickness=-1.25)
            if self.quantiles:
                for x, distribution in zip(TIMES, DISTRIBUTIONS[self.metric]):
                    q05, q25, q50, q75, q95 = distribution.quantiles
                    dcg.DrawLine(context, p1=(x, q05), p2=(x, q95), color=CALCULATED, thickness=-1)
                    dcg.DrawLine(context, p1=(x, q25), p2=(x, q75), color=CALCULATED, thickness=-3)
                    for y, width, color in ((q05, 0.45, CALCULATED), (q25, 0.65, CALCULATED),
                                            (q50, 1.0, (226, 232, 243, 255)),
                                            (q75, 0.65, CALCULATED), (q95, 0.45, CALCULATED)):
                        dcg.DrawLine(context, p1=(x - half_width * width, y), p2=(x + half_width * width, y),
                                     color=color, thickness=-1)
            if self.markers:
                for estimate_time, reference_time, reference, estimate in zip(
                    TIMES, REFERENCE_TIMES, metric["reference"], metric["calculated"],
                ):
                    dcg.DrawCircle(context, center=(reference_time, reference), radius=-3 * self._analytics_marker_scale,
                                   color=REFERENCE, fill=REFERENCE, thickness=-1)
                    with dcg.DrawingScale(context, origin=(estimate_time, estimate),
                                          scales=(self._analytics_marker_scale, self._analytics_marker_scale),
                                          no_parent_scaling=True, no_global_scaling=True):
                        dcg.DrawPolygon(context, points=((-3, -3), (3, -3), (3, 3), (-3, 3)),
                                        color=CALCULATED, fill=CALCULATED, thickness=-1)


def save_screenshot(context, path):
    import numpy as np
    from PIL import Image

    pixels = np.asarray(context.viewport.framebuffer.read())
    # OpenGL framebuffer rows start at the bottom; PNG rows start at the top.
    Image.fromarray(pixels[::-1]).save(path)
    print(f"Screenshot: {path}", flush=True)


def smoke(context, app):
    def frames():
        for _ in range(6):
            context.inject_mouse_pos(-10, -10)
            context.viewport.render_frame()
            sleep(0.01)

    def check_quotes():
        glyphs = app.quotes.children
        count = 4 if app.weighted else 3
        assert len(glyphs) == count * len(TIMES)
        for index, (x, bid, ask, mid) in enumerate(zip(TIMES, BIDS, ASKS, MIDS)):
            observation = glyphs[count * index:count * index + count]
            bid_glyph, ask_glyph = observation[:2]
            mid_glyph = observation[-1]
            if app.weighted:
                weighted_glyph = observation[2]
                assert tuple(weighted_glyph.origin) == (x, weighted_midpoint(bid, ask, BID_SIZES[index], ASK_SIZES[index]))
                assert weighted_glyph.no_parent_scaling and weighted_glyph.no_global_scaling
                outline, = weighted_glyph.children
                assert [tuple(point) for point in outline.points] == [(0, -8), (8, 0), (0, 8), (-8, 0)]
                assert dcg.color_as_int(outline.fill) == 0
                assert outline.pattern is None and outline.thickness == -1
            for glyph, price in ((bid_glyph, bid), (ask_glyph, ask), (mid_glyph, mid)):
                assert tuple(glyph.origin) == (x, price)
                assert glyph.no_parent_scaling and glyph.no_global_scaling
                assert tuple(glyph.scales) == (app.glyph_scale, app.glyph_scale)
            if app.weighted:
                assert tuple(weighted_glyph.scales) == (app.glyph_scale, app.glyph_scale)
            for glyph, color, leg in ((bid_glyph, BID, -5), (ask_glyph, ASK, 5)):
                bracket, = glyph.children
                assert isinstance(bracket, dcg.DrawPolyline)
                assert [tuple(point) for point in bracket.points] == [(-9, leg), (-9, 0), (9, 0), (9, leg)]
                assert dcg.color_as_int(bracket.color) == dcg.color_as_int(color)
            diamond, = mid_glyph.children
            assert isinstance(diamond, dcg.DrawPolygon)
            assert [tuple(point) for point in diamond.points] == [(0, -3), (3, 0), (0, 3), (-3, 0)]
            assert dcg.color_as_int(diamond.fill) == dcg.color_as_int(MID)

    def check_pairs():
        metric = METRICS[app.metric]
        if app.markers:
            references = [child for child in app.analytics.children if isinstance(child, dcg.DrawCircle)]
            estimates = [child for child in app.analytics.children if isinstance(child, dcg.DrawingScale)]
            assert [tuple(child.center) for child in references] == list(zip(REFERENCE_TIMES, metric["reference"]))
            assert [tuple(child.origin) for child in estimates] == list(zip(TIMES, metric["calculated"]))
        if app.pairs:
            assert len(app.pair_connectors.children) == len(TIMES)
            for index, link in enumerate(app.pair_connectors.children):
                assert tuple(link.p1) == (TIMES[index], metric["calculated"][index])
                assert tuple(link.p2) == (REFERENCE_TIMES[index], metric["reference"][index])
            earlier, later, simultaneous = app.pair_connectors.children[:3]
            assert earlier.p2[0] < earlier.p1[0]
            assert later.p2[0] > later.p1[0]
            assert simultaneous.p2[0] == simultaneous.p1[0]
            # The fifth selected reference is closer to the sixth estimate;
            # selection must not be silently replaced by a nearest-time join.
            selected = app.pair_connectors.children[4]
            assert abs(selected.p2[0] - TIMES[5]) < abs(selected.p2[0] - selected.p1[0])
        else:
            assert app.pair_connectors is None

    assert weighted_midpoint(2, 4, 1, 1) == 3
    assert weighted_midpoint(2, 4, 3, 1) == 3.5
    assert weighted_midpoint(2, 4, 1, 3) == 2.5
    assert weighted_midpoint(2, 4, 0, 1) == 2
    assert weighted_midpoint(2, 4, 1, 0) == 4
    assert weighted_midpoint(2, 4, 0, 0) is None
    assert weighted_midpoint(2, 4, None, 1) is None
    assert weighted_midpoint(2, 4, 1, None) is None
    frames()
    assert app.weighted and app.weighted_control.value
    check_quotes()
    assert app.price_plot.X1.min == -5 and app.price_plot.X1.max == 74
    assert app.price_plot.Y1.min == 2.02 and app.price_plot.Y1.max == 2.57
    assert app.metric_plot.X1.min == app.price_plot.X1.min
    assert app.metric_plot.X1.max == app.price_plot.X1.max
    assert sum(isinstance(child, dcg.DrawCircle) for child in app.analytics.children) == 6
    assert sum(isinstance(child, dcg.DrawingScale) for child in app.analytics.children) == 6
    assert sum(isinstance(child, dcg.DrawLine) for child in app.analytics.children) == 42
    assert all(not isinstance(child, (dcg.DrawPolyline, dcg.DrawPolygon))
               for child in app.analytics.children)
    assert app.quantiles and app.quantile_control.value
    assert app.pairs and app.pair_control.value
    assert not app.violins and not app.guides
    assert app.guide_pattern is None
    assert app.price_plot.X1.min < min(REFERENCE_TIMES)
    assert app.price_plot.X1.max > max(REFERENCE_TIMES)
    check_pairs()
    app.change_weighted(None, None, False)
    app.change_analytics("quantiles", None, None, False)
    app.change_analytics("pairs", None, None, False)
    frames()
    check_quotes()
    check_pairs()
    assert len(app.analytics.children) == 12
    logistic = SyntheticDistribution(0, 1, 0)
    assert logistic.quantile(0.5) == 0
    assert abs(logistic.quantile(0.25) + log(3)) < 1e-12
    assert abs(logistic.quantile(0.75) - log(3)) < 1e-12
    assert abs(logistic.quantile(0.05) + log(19)) < 1e-12
    assert abs(logistic.quantile(0.95) - log(19)) < 1e-12
    for name, metric in METRICS.items():
        app.change_metric(None, None, name)
        frames()
        assert app.metric_plot.Y1.label == metric["unit"]
        assert (app.metric_plot.Y1.min, app.metric_plot.Y1.max) == metric["limits"]
        assert len(app.analytics.children) == 12
        for attribute in ("violins", "quantiles", "guides", "pairs"):
            app.change_analytics(attribute, None, None, True)
        frames()
        check_pairs()
        guides = [child for child in app.analytics.children if isinstance(child, dcg.DrawPolyline) and child.pattern is not None]
        assert [tuple(point) for point in guides[0].points] == list(zip(REFERENCE_TIMES, metric["reference"]))
        assert [tuple(point) for point in guides[1].points] == list(zip(TIMES, metric["calculated"]))
        fills = [child for child in app.analytics.children if isinstance(child, dcg.DrawPolygon)]
        lines = [child for child in app.analytics.children if isinstance(child, dcg.DrawLine)]
        assert len(fills) == 6 and len(lines) == 42
        for index, distribution in enumerate(DISTRIBUTIONS[name]):
            q05, q25, q50, q75, q95 = distribution.quantiles
            assert q05 < q25 < q50 < q75 < q95
            assert q50 == distribution.median
            assert min(point[1] for point in fills[index].points) == distribution.quantile(0.01)
            assert abs(max(point[1] for point in fills[index].points) - distribution.quantile(0.99)) < 1e-12
            assert abs((min(point[0] for point in fills[index].points) + max(point[0] for point in fills[index].points)) / 2 - TIMES[index]) < 1e-12
            segments = lines[index * 7:index * 7 + 7]
            assert tuple(segments[0].p1) == (TIMES[index], q05)
            assert tuple(segments[0].p2) == (TIMES[index], q95)
            assert tuple(segments[1].p1) == (TIMES[index], q25)
            assert tuple(segments[1].p2) == (TIMES[index], q75)
            for segment, quantile in zip(segments[2:], distribution.quantiles):
                assert segment.p1[1] == segment.p2[1] == quantile
        for attribute in ("violins", "quantiles", "guides", "pairs"):
            app.change_analytics(attribute, None, None, False)
        frames()
        check_pairs()
    axes = (app.price_plot.X1, app.metric_plot.X1, app.price_plot.Y1, app.metric_plot.Y1)
    assert all(not axis.lock_min and not axis.lock_max for axis in axes)
    app.price_plot.X1.configure(min=10, max=60)
    app.metric_plot.X1.configure(min=10, max=60)
    app.price_plot.Y1.configure(min=2.1, max=2.5)
    app.metric_plot.Y1.configure(min=0.074, max=0.082)
    frames()
    zoomed = [(axis.min, axis.max) for axis in axes]
    app.change_weighted(None, None, True)
    frames()
    check_quotes()
    assert [(axis.min, axis.max) for axis in axes] == zoomed
    assert tuple(app.quotes.children[2].origin) == tuple(app.quotes.children[3].origin)
    app.change_markers(None, None, False)
    frames()
    check_quotes()
    assert len(app.analytics.children) == 0
    assert [(axis.min, axis.max) for axis in axes] == zoomed
    app.change_markers(None, None, True)
    app.change_weighted(None, None, False)
    app.change_metric(None, None, "Delta")
    app.metric_control.value = "Delta"
    frames()
    assert [(axis.min, axis.max) for axis in axes[:3]] == zoomed[:3]
    assert (app.metric_plot.Y1.min, app.metric_plot.Y1.max) == METRICS["Delta"]["limits"]
    app.reset_view()
    frames()
    assert [(axis.min, axis.max) for axis in axes] == [(-5, 74), (-5, 74), (2.02, 2.57), METRICS["Delta"]["limits"]]
    check_quotes()
    assert app.glyph_scale == 1
    app.price_plot.X1.configure(min=-200, max=1000)
    app.metric_plot.X1.configure(min=-200, max=1000)
    frames()
    crowded = [(axis.min, axis.max) for axis in axes]
    assert 0 < app.glyph_scale < 1
    analytics_width_before_quote_change = app._analytics_half_width
    app.change_glyph_weight(None, None, 0.10)
    frames()
    narrow = app.glyph_scale
    app.change_glyph_weight(None, None, 0.45)
    frames()
    assert app.glyph_scale > narrow
    assert app._analytics_half_width == analytics_width_before_quote_change
    assert [(axis.min, axis.max) for axis in axes] == crowded
    app.change_weighted(None, None, True)
    frames()
    check_quotes()
    app.change_markers(None, None, False)
    frames()
    check_quotes()
    assert [(axis.min, axis.max) for axis in axes] == crowded
    app.change_markers(None, None, True)
    app.change_weighted(None, None, False)
    app.change_glyph_weight(None, None, 0.25)
    app.reset_view()
    frames()
    assert app.glyph_scale == 1
    check_quotes()
    app.change_analytics("violins", None, None, True)
    app.change_analytics("quantiles", None, None, True)
    frames()
    quote_scale = app.glyph_scale
    ranges = [(axis.min, axis.max) for axis in axes]
    app.change_analytics_weight(None, None, 0.10)
    frames()
    fills = [child for child in app.analytics.children if isinstance(child, dcg.DrawPolygon)]
    lines = [child for child in app.analytics.children if isinstance(child, dcg.DrawLine)]
    narrow_widths = [max(point[0] for point in child.points) - min(point[0] for point in child.points)
                     for child in fills]
    vertical_fills = [[point[1] for point in child.points] for child in fills]
    vertical_lines = [(child.p1[1], child.p2[1]) for child in lines]
    narrow_tick = lines[4].p2[0] - lines[4].p1[0]
    app.change_analytics_weight(None, None, 0.45)
    frames()
    fills = [child for child in app.analytics.children if isinstance(child, dcg.DrawPolygon)]
    lines = [child for child in app.analytics.children if isinstance(child, dcg.DrawLine)]
    assert all(max(point[0] for point in child.points) - min(point[0] for point in child.points) > width
               for child, width in zip(fills, narrow_widths))
    assert lines[4].p2[0] - lines[4].p1[0] > narrow_tick
    assert [[point[1] for point in child.points] for child in fills] == vertical_fills
    assert [(child.p1[1], child.p2[1]) for child in lines] == vertical_lines
    assert app.glyph_scale == quote_scale and app.glyph_weight == 0.25
    assert [(axis.min, axis.max) for axis in axes] == ranges
    app.change_analytics_weight(None, None, 0.25)
    app.change_analytics("violins", None, None, False)
    app.change_analytics("quantiles", None, None, True)
    app.change_analytics("pairs", None, None, True)
    app.change_weighted(None, None, True)
    frames()
    check_quotes()
    assert all(not isinstance(child, dcg.DrawInvisibleButton)
               for layer in (app.quotes, app.analytics) for child in layer.children)
    check_pairs()
    print("PASS: actual viewport rendering, pair links/size-weighted midpoints/quantiles enabled on startup with matching checkbox states, independent reference timestamps, optional chronological guides and estimate-anchored violins, Delta/IV/Vega, independent weights, linked zoom/reset.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--smoke", action="store_true", help="Render hidden, exercise visual controls and exit.")
    parser.add_argument("--screenshot", type=Path, help="Save a rendered PNG; requires Pillow and NumPy.")
    args = parser.parse_args()
    context = dcg.Context()
    app = Mockup(context)
    context.viewport.initialize(title="Synthetic Bid / Ask + Analytics", width=1120, height=900,
                                visible=not args.smoke)
    context.viewport.wait_for_input = False
    context.viewport.retrieve_framebuffer = args.screenshot is not None
    try:
        if args.smoke:
            smoke(context, app)
        else:
            for _ in range(8):
                context.viewport.render_frame()
        if args.screenshot is not None:
            save_screenshot(context, args.screenshot)
            context.viewport.retrieve_framebuffer = False
        if not args.smoke:
            print("Quote / analytics mockup ready", flush=True)
            while context.running:
                context.viewport.render_frame()
                sleep(0.01)
    finally:
        context.viewport.destroy()


if __name__ == "__main__":
    main()
