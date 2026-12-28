"""Unit-aware scalar analytics and host-supplied paired uncertainty."""

import math

import dearcygui as dcg
import numpy as np

from ._datum_clicks import PointDatum
from ._quote_common import (AnalyticsConvention, AnalyticsTrace, CompositeSeries, GreekCandle, array, color,
                            compatible, descriptor, flag, interval, nonnegative, positive, time_text,
                            value_text)


ANALYTICS_COLORS = {
    "line_color": (245, 183, 99, 255), "estimate_color": (245, 183, 99, 255),
    "estimate_outline_color": (245, 183, 99, 255), "reference_color": (111, 168, 255, 255),
    "reference_outline_color": (111, 168, 255, 255), "pair_link_color": (140, 155, 177, 255),
    "estimate_guide_color": (245, 183, 99, 255), "reference_guide_color": (111, 168, 255, 255),
    "violin_fill_color": (245, 183, 99, 45), "violin_outline_color": (245, 183, 99, 175),
    "outer_spine_color": (245, 183, 99, 255), "inner_spine_color": (245, 183, 99, 255),
    "outer_tick_color": (245, 183, 99, 255), "inner_tick_color": (245, 183, 99, 255),
    "median_color": (226, 232, 243, 255), "annotation_text_color": (226, 232, 243, 255),
    "annotation_leader_color": (140, 155, 177, 255), "annotation_background_color": (19, 24, 34, 0),
    "greek_candle_body_color": (140, 155, 177, 255), "greek_candle_up_color": (67, 206, 195, 255),
    "greek_candle_down_color": (243, 139, 168, 255), "greek_candle_wick_color": (226, 232, 243, 255),
    "greek_candle_midpoint_color": (245, 212, 114, 255), "greek_candle_annotation_color": (226, 232, 243, 255),
    "greek_candle_open_color": (226, 232, 243, 255), "greek_candle_high_color": (226, 232, 243, 255),
    "greek_candle_low_color": (226, 232, 243, 255), "greek_candle_close_color": (226, 232, 243, 255),
}
ANALYTICS_SIZES = {"line_thickness": 1.5, "marker_radius": 3.0, "leader_thickness": 1.0,
                   "detail_font_size": 24.0, "detail_zoom_threshold": 70.0,
                   "guide_dot_size": 2.0, "guide_spacing": 5.0,
                   "greek_candle_midpoint_radius": 6.0, "greek_candle_stroke_thickness": 1.5,
                   "greek_candle_width_fraction": .5}
ANALYTICS_FLAGS = ("markers", "tooltip", "connect", "show_reference", "show_reference_markers", "show_pair_links",
                   "show_violins", "show_quantiles", "show_guides", "show_details", "show_greek_candles")
ANALYTICS_ALIASES = {"greek_candle_width": "greek_candle_width_seconds",
                     "candle_width_seconds": "greek_candle_width_seconds",
                     "greek_candle_body_up_color": "greek_candle_up_color",
                     "greek_candle_body_down_color": "greek_candle_down_color",
                     "greek_candle_endpoint_color": "greek_candle_annotation_color"}


def _rows(value, length, name):
    if value is None:
        return None
    if not isinstance(value, (list, tuple, np.ndarray)) or len(value) != length:
        raise ValueError(f"{name} must be aligned with dates")
    return tuple(value)


def _profiles(value, length):
    rows = _rows(value, length, "profiles")
    if rows is None:
        return None
    output = []
    for i, row in enumerate(rows):
        if row is None:
            output.append(None)
            continue
        try:
            profile = np.asarray(row, dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"profiles[{i}] must contain value/density pairs") from exc
        if (profile.ndim != 2 or profile.shape[1] != 2 or len(profile) < 2
                or not np.all(np.isfinite(profile)) or np.any(np.diff(profile[:, 0]) <= 0)
                or np.any(profile[:, 1] < 0)):
            raise ValueError(f"profiles[{i}] requires ordered finite support and nonnegative finite densities")
        area = float(np.sum(np.diff(profile[:, 0]) * (profile[:-1, 1] + profile[1:, 1]) / 2))
        if not math.isfinite(area) or area <= 0:
            raise ValueError(f"profiles[{i}] requires positive finite density area")
        output.append(tuple((float(x), float(y)) for x, y in profile))
    return tuple(output)


def _quantiles(value, length, profiles):
    rows = _rows(value, length, "quantiles")
    if rows is None:
        return None
    result = []
    for i, row in enumerate(rows):
        if row is None:
            result.append(None)
            continue
        try:
            values = np.asarray(row, dtype=float)
        except (TypeError, ValueError) as exc:
            raise ValueError(f"quantiles[{i}] must be Q05/Q25/Q50/Q75/Q95") from exc
        if (values.shape != (5,) or not np.all(np.isfinite(values)) or np.any(np.diff(values) < 0)):
            raise ValueError(f"quantiles[{i}] requires five ordered finite quantiles")
        if profiles is not None and profiles[i] is not None:
            support = profiles[i]
            if values[0] < support[0][0] or values[-1] > support[-1][0]:
                raise ValueError(f"quantiles[{i}] is outside declared profile support")
        result.append(tuple(float(x) for x in values))
    return tuple(result)


def _status(value, length):
    rows = _rows(value, length, "statuses")
    if rows is None:
        return None
    if any(row is not None and not isinstance(row, str) for row in rows):
        raise ValueError("statuses must contain strings or None")
    return rows


def _greek_candles(value, length):
    rows = _rows(value, length, "greek_candles")
    if rows is None:
        return None
    output = []
    for i, row in enumerate(rows):
        if row is None:
            output.append(None)
            continue
        if isinstance(row, GreekCandle):
            output.append(row)
        elif isinstance(row, dict):
            try:
                output.append(GreekCandle(**row))
            except (TypeError, ValueError) as exc:
                raise ValueError(f"greek_candles[{i}]: {exc}") from exc
        else:
            raise ValueError(f"greek_candles[{i}] must be a GreekCandle or mapping")
    return tuple(output)


class PlotAnalyticsSeries(CompositeSeries):
    """One scalar trace plus optional exact paired references and supplied uncertainty.

    Units and sign are supplied by an immutable convention. Violin/quantile
    widths are source-time coordinates; marker sizes are screen pixels.
    """

    def __init__(self, context, *, dates, values, convention, trace, source_dates=None, break_before=None,
                 max_visual_gap_seconds=None, statuses=None, reference_dates=None, reference_values=None,
                 reference_convention=None, reference_trace=None, pair_eligible=None, profiles=None,
                 quantiles=None, greek_candles=None, glyph_weight=0.25, glyph_interval_seconds=None,
                 greek_candle_width_seconds=None, marker_shape="square", tooltip_formatter=None,
                 time_formatter=None, value_formatter=None, label="Analytics", y_axis=dcg.Axis.Y1,
                 no_legend=False, **kwargs):
        for name, canonical in ANALYTICS_ALIASES.items():
            if name in kwargs:
                if canonical in kwargs or (canonical == "greek_candle_width_seconds" and
                                            greek_candle_width_seconds is not None):
                    raise ValueError(f"{name} duplicates {canonical}")
                value = kwargs.pop(name)
                if canonical == "greek_candle_width_seconds":
                    greek_candle_width_seconds = value
                else:
                    kwargs[canonical] = value
        options = {name: flag(kwargs.pop(name, name in ("markers", "tooltip", "show_reference", "show_reference_markers",
                                                        "show_pair_links")), name)
                   for name in ANALYTICS_FLAGS}
        if "marker_color" in kwargs:
            marker_color = color(kwargs.pop("marker_color"), "marker_color")
            kwargs.setdefault("estimate_color", marker_color)
            kwargs.setdefault("estimate_outline_color", marker_color)
        for name, default in ANALYTICS_COLORS.items():
            options[name] = color(kwargs.pop(name, default), name)
        for name, default in ANALYTICS_SIZES.items():
            options[name] = positive(kwargs.pop(name, default), name)
        if options["greek_candle_width_fraction"] > 1:
            raise ValueError("greek_candle_width_fraction must not exceed 1")
        data = self._validate(dates, values, convention, trace, source_dates, break_before,
                              max_visual_gap_seconds, statuses, reference_dates, reference_values,
                              reference_convention, reference_trace, pair_eligible, profiles, quantiles, greek_candles)
        glyph_weight = positive(glyph_weight, "glyph_weight")
        if glyph_interval_seconds is not None:
            glyph_interval_seconds = positive(glyph_interval_seconds, "glyph_interval_seconds")
        if greek_candle_width_seconds is not None:
            greek_candle_width_seconds = positive(greek_candle_width_seconds, "greek_candle_width_seconds")
        if marker_shape not in ("square", "circle"):
            raise ValueError("marker_shape must be square or circle")
        super().__init__(context, y_axis=y_axis, no_legend=no_legend, label=label, **kwargs)
        for name, value in options.items():
            setattr(self, "_" + name, value)
        self._glyph_weight = glyph_weight
        self._glyph_interval_seconds = glyph_interval_seconds
        self._greek_candle_width_seconds = greek_candle_width_seconds
        self._marker_shape = marker_shape
        self._tooltip_formatter = tooltip_formatter
        self._time_formatter = time_formatter or time_text
        self._value_formatter = value_formatter or value_text
        self._reference_visible = lambda: True
        self._reference_source = None
        self._apply(data)
        self._guide_pattern = None
        self.render()

    @staticmethod
    def _validate(dates, values, convention, trace, source_dates, break_before, gap, statuses,
                  reference_dates, reference_values, reference_convention, reference_trace,
                  pair_eligible, profiles, quantiles, greek_candles):
        dates = array(dates, "dates")
        values = array(values, "values", len(dates))
        sources = dates.copy() if source_dates is None else array(source_dates, "source_dates", len(dates))
        convention = descriptor(convention, AnalyticsConvention, "convention")
        trace = descriptor(trace, AnalyticsTrace, "trace")
        if gap is not None:
            gap = positive(gap, "max_visual_gap_seconds")
        if reference_convention is not None:
            reference_convention = descriptor(reference_convention, AnalyticsConvention, "reference_convention")
        if reference_trace is not None:
            reference_trace = descriptor(reference_trace, AnalyticsTrace, "reference_trace")
        if (reference_dates is None) != (reference_values is None):
            raise ValueError("reference_dates and reference_values must be supplied together")
        if reference_dates is not None:
            reference_dates = array(reference_dates, "reference_dates", len(dates))
            reference_values = array(reference_values, "reference_values", len(dates))
        from ._quote_common import optional_column
        breaks = optional_column(break_before, "break_before", len(dates))
        eligible = optional_column(pair_eligible, "pair_eligible", len(dates), default=True)
        if reference_dates is None and (reference_convention is not None or reference_trace is not None):
            raise ValueError("reference descriptors require reference dates and values")
        profiles = _profiles(profiles, len(dates))
        quantiles = _quantiles(quantiles, len(dates), profiles)
        greek_candles = _greek_candles(greek_candles, len(dates))
        return (dates, sources, values, convention, trace, breaks, gap, _status(statuses, len(dates)),
                reference_dates, reference_values, reference_convention, reference_trace, eligible,
                profiles, quantiles, greek_candles)

    def _apply(self, data):
        (self._plot_dates, self._source_dates, self._values, self._convention, self._trace,
         self._break_before, self._max_visual_gap_seconds, self._statuses, self._reference_dates,
         self._reference_values, self._reference_convention, self._reference_trace, self._pair_eligible,
         self._profiles, self._quantiles, self._greek_candles) = data
        self._reference_plot_dates = None if self._reference_dates is None else self._reference_dates.copy()
        self._interval = interval(self._source_dates, self._glyph_interval_seconds)
        self._normalized_profiles = None if self._profiles is None else tuple(
            None if row is None else tuple((x, y / sum((row[j + 1][0] - row[j][0]) *
                (row[j][1] + row[j + 1][1]) / 2 for j in range(len(row) - 1)))
                for x, y in row) for row in self._profiles)
        self._density_peak = max((density for row in (self._normalized_profiles or ()) if row
                                  for _, density in row), default=1.0)

    def _datum(self, index):
        value = self._values[index]
        return PointDatum(float(value)) if math.isfinite(value) else None

    def _default_tooltip(self, index):
        value = self._values[index]
        status = self._statuses[index] if self._statuses is not None else None
        return (f"{self._time_formatter(self._source_dates[index])}\n"
                f"{self._convention.metric}: {self._value_formatter(value)} {self._convention.units}"
                + (f"\n{status}" if status else ""))

    def _can_pair(self, index):
        return (self._reference_dates is not None and self._pair_eligible[index]
                and self._reference_convention is not None
                and compatible(self._convention, self._reference_convention)
                and math.isfinite(self._values[index]) and math.isfinite(self._reference_values[index])
                and math.isfinite(self._plot_dates[index]) and math.isfinite(self._reference_plot_dates[index]))

    def _runs(self, dates, values, breaks, sources=None, statuses=None):
        runs, current = [], []
        for i, (x, y) in enumerate(zip(dates, values)):
            failed = statuses is not None and statuses[i] is not None and (
                "fail" in statuses[i].lower() or "missing" in statuses[i].lower())
            if not math.isfinite(x) or not math.isfinite(y) or breaks[i] or failed:
                if current:
                    runs.append(current)
                current = []
            if not math.isfinite(x) or not math.isfinite(y) or failed:
                continue
            if current and self._max_visual_gap_seconds is not None:
                times = dates if sources is None else sources
                if times[i] - times[current[-1]] > self._max_visual_gap_seconds:
                    runs.append(current)
                    current = []
            current.append(i)
        if current:
            runs.append(current)
        return runs

    def _widths(self, x, source=None):
        half = self._interval * self._glyph_weight
        if not hasattr(self, "_project_endpoint") or source is None:
            return x - half, x + half
        return self._project_endpoint(source - half), self._project_endpoint(source + half)

    def _greek_widths(self, x, source, candle):
        width = self._greek_candle_width_seconds
        if width is None:
            span = candle.interval_end - candle.interval_start
            width = span * self._greek_candle_width_fraction if span > 0 else self._interval
        if not math.isfinite(width) or width <= 0:
            return x, x
        if source is None or not math.isfinite(source):
            return x - width / 2, x + width / 2
        project = getattr(self, "_project_endpoint", lambda timestamp: timestamp)
        return project(source - width / 2), project(source + width / 2)

    def _render_greek_candle(self, index, x):
        candle = self._greek_candles[index]
        if candle is None:
            return
        left, right = self._greek_widths(x, self._source_dates[index], candle)
        if candle.high is not None and candle.low is not None:
            dcg.DrawLine(self.context, p1=(x, candle.high), p2=(x, candle.low),
                         color=self._greek_candle_wick_color, thickness=-self._greek_candle_stroke_thickness)
        elif candle.high is not None or candle.low is not None:
            value = candle.high if candle.high is not None else candle.low
            dcg.DrawCircle(self.context, center=(x, value), radius=0, color=0, fill=0)
        if candle.open is not None and candle.close is not None:
            body_color = (self._greek_candle_up_color if candle.close > candle.open else
                          self._greek_candle_down_color if candle.close < candle.open else
                          self._greek_candle_body_color)
            if candle.open == candle.close:
                dcg.DrawLine(self.context, p1=(left, candle.open), p2=(right, candle.close),
                             color=body_color, thickness=-self._greek_candle_stroke_thickness)
            else:
                dcg.DrawRect(self.context, pmin=(left, candle.open), pmax=(right, candle.close),
                             color=body_color, fill=body_color, thickness=-self._greek_candle_stroke_thickness)
        elif candle.open is not None or candle.close is not None:
            value = candle.open if candle.open is not None else candle.close
            dcg.DrawCircle(self.context, center=(x, value), radius=0, color=0, fill=0)
        if candle.midpoint is not None and self._markers:
            radius = self._greek_candle_midpoint_radius
            with self._scale((x, candle.midpoint), radius):
                dcg.DrawPolygon(self.context, points=((0, -radius), (radius, 0), (0, radius), (-radius, 0)),
                                color=self._greek_candle_midpoint_color, fill=self._greek_candle_midpoint_color,
                                thickness=-self._greek_candle_stroke_thickness)
        elif candle.midpoint is not None:
            dcg.DrawCircle(self.context, center=(x, candle.midpoint), radius=0, color=0, fill=0)

    def _render_line(self, dates, values, breaks, color, pattern=None, sources=None, statuses=None):
        for run in self._runs(dates, values, breaks, sources, statuses):
            if len(run) > 1:
                dcg.DrawPolyline(self.context, points=[(dates[i], values[i]) for i in run],
                                 color=color, thickness=-self._line_thickness, pattern=pattern)

    def render(self):
        self._start_render()
        if self._show_guides and self._guide_pattern is None:
            self._guide_pattern = dcg.Pattern.dotted(self.context, dot_size=self._guide_dot_size,
                                                     spacing=self._guide_spacing, upscale_factor=1,
                                                     screen_space=True)
        with self:
            if self._connect:
                self._render_line(self._plot_dates, self._values, self._break_before, self._line_color,
                                  sources=self._source_dates, statuses=self._statuses)
            if self._show_guides:
                self._render_line(self._plot_dates, self._values, self._break_before, self._estimate_guide_color,
                                  self._guide_pattern, self._source_dates, self._statuses)
                if self._show_reference and self._reference_visible() and self._reference_dates is not None:
                    order = sorted(range(len(self._reference_dates)), key=lambda i: self._reference_dates[i])
                    dates = [self._reference_plot_dates[i] for i in order]
                    values = [self._reference_values[i] for i in order]
                    breaks = [self._break_before[i] for i in order]
                    sources = [self._reference_dates[i] for i in order]
                    self._render_line(dates, values, breaks, self._reference_guide_color, self._guide_pattern, sources)
            for i, (x, value) in enumerate(zip(self._plot_dates, self._values)):
                if not math.isfinite(x):
                    continue
                if self._show_greek_candles and self._greek_candles is not None:
                    self._render_greek_candle(i, x)
                if math.isfinite(value):
                    if self._show_violins and self._profiles is not None and self._profiles[i] is not None:
                        profile = self._normalized_profiles[i]
                        left, right = [], []
                        for y, density in profile:
                            lo, hi = self._widths(x, self._source_dates[i])
                            width = density / self._density_peak
                            left.append((x - (x - lo) * width, y))
                            right.append((x + (hi - x) * width, y))
                        outline = left + list(reversed(right))
                        dcg.DrawPolygon(self.context, points=outline, color=0, fill=self._violin_fill_color, thickness=0)
                        dcg.DrawPolyline(self.context, points=outline + [outline[0]],
                                         color=self._violin_outline_color, thickness=-1)
                    if self._show_quantiles and self._quantiles is not None and self._quantiles[i] is not None:
                        q05, q25, q50, q75, q95 = self._quantiles[i]
                        dcg.DrawLine(self.context, p1=(x, q05), p2=(x, q95),
                                     color=self._outer_spine_color, thickness=-1)
                        dcg.DrawLine(self.context, p1=(x, q25), p2=(x, q75),
                                     color=self._inner_spine_color, thickness=-3)
                        for y, fraction, col in ((q05, .45, self._outer_tick_color),
                                                 (q25, .65, self._inner_tick_color), (q50, 1, self._median_color),
                                                 (q75, .65, self._inner_tick_color), (q95, .45, self._outer_tick_color)):
                            lo, hi = self._widths(x, self._source_dates[i])
                            dcg.DrawLine(self.context, p1=(x - (x - lo) * fraction, y),
                                         p2=(x + (hi - x) * fraction, y), color=col, thickness=-1)
                    if self._show_pair_links and self._show_reference and self._reference_visible() and self._can_pair(i):
                        dcg.DrawLine(self.context, p1=(x, value),
                                     p2=(self._reference_plot_dates[i], self._reference_values[i]),
                                     color=self._pair_link_color, thickness=-1.25)
                    if self._markers:
                        with self._scale((x, value), self._marker_radius):
                            r = self._marker_radius
                            if self._marker_shape == "circle":
                                dcg.DrawCircle(self.context, center=(0, 0), radius=-r,
                                               color=self._estimate_outline_color, fill=self._estimate_color, thickness=-1)
                            else:
                                dcg.DrawPolygon(self.context, points=((-r, -r), (r, -r), (r, r), (-r, r)),
                                                color=self._estimate_outline_color, fill=self._estimate_color, thickness=-1)
                    elif not self._connect:
                        dcg.DrawCircle(self.context, center=(x, value), radius=0, color=0, fill=0)
                    self._hit(i, (x, value))
                if (self._show_reference and self._show_reference_markers and self._reference_visible() and self._reference_dates is not None
                        and math.isfinite(self._reference_plot_dates[i]) and math.isfinite(self._reference_values[i])):
                    ref = (self._reference_plot_dates[i], self._reference_values[i])
                    if self._markers:
                        with self._scale(ref, self._marker_radius):
                            dcg.DrawCircle(self.context, center=(0, 0), radius=-self._marker_radius,
                                           color=self._reference_outline_color, fill=self._reference_color, thickness=-1)
                    else:
                        dcg.DrawCircle(self.context, center=ref, radius=0, color=0, fill=0)
        self._annotations.build(self._label_key(), self._labels())
        self._update_glyphs()

    def _reference_visibility_changed(self):
        self.render()

    def set_reference_source(self, series):
        """Gate comparison links/labels on an independently registered reference trace."""
        if series is not None and not isinstance(series, PlotAnalyticsSeries):
            raise ValueError("reference source must be a PlotAnalyticsSeries")
        self._reference_source = series
        self._reference_visible = (lambda: True) if series is None else (lambda: series.show and series.enabled)
        self._reference_visibility_changed()

    def _label_key(self):
        return (self._show_details, self._markers, self._show_reference, self._show_reference_markers, self._show_quantiles,
                self._show_greek_candles, self._greek_candles, self._greek_candle_annotation_color,
                self._greek_candle_open_color, self._greek_candle_high_color, self._greek_candle_low_color,
                self._greek_candle_close_color, self._greek_candle_midpoint_color, self._greek_candle_width_seconds,
                self._greek_candle_width_fraction, self._marker_shape,
                self._reference_visible(), self._detail_zoom_threshold, self._detail_font_size,
                self._glyph_weight, self._interval, tuple(self._plot_dates), tuple(self._source_dates),
                tuple(None if not math.isfinite(x) else x for x in self._values), self._convention,
                None if self._reference_dates is None else tuple(None if not math.isfinite(x) else x for x in self._reference_dates),
                None if self._reference_values is None else tuple(None if not math.isfinite(x) else x for x in self._reference_values),
                None if self._reference_plot_dates is None else tuple(None if not math.isfinite(x) else x for x in self._reference_plot_dates),
                self._quantiles, self._median_color, self._annotation_text_color, self._annotation_leader_color,
                self._annotation_background_color, self._time_formatter, self._value_formatter)

    def _labels(self):
        if not self._show_details:
            return []
        labels = []
        for i, (x, value) in enumerate(zip(self._plot_dates, self._values)):
            if self._markers and math.isfinite(x) and math.isfinite(value):
                text = f"E{i + 1} ({self._time_formatter(self._source_dates[i])}, {self._value_formatter(value)} {self._convention.units})"
                labels.append((text, (x, value), None, (8, -self._detail_font_size - 8), None, None))
            if (self._markers and self._show_reference and self._show_reference_markers and self._reference_visible() and self._reference_dates is not None
                    and math.isfinite(self._reference_plot_dates[i]) and math.isfinite(self._reference_values[i])):
                rx, value = self._reference_plot_dates[i], self._reference_values[i]
                text = f"R{i + 1} ({self._time_formatter(self._reference_dates[i])}, {self._value_formatter(value)} {(self._reference_convention or self._convention).units})"
                if self._reference_dates[i] < self._source_dates[i]:
                    offset = lambda width: (-width - 8, 8)
                else:
                    offset = (8, 8)
                labels.append((text, (rx, value), None, offset, None, None))
            if self._show_quantiles and self._quantiles is not None and self._quantiles[i] is not None:
                lo, hi = self._widths(x, self._source_dates[i])
                for name, value, fraction in zip(("Q05", "Q25", "Q50", "Q75", "Q95"),
                                                  self._quantiles[i], (.45, .65, 1, .65, .45)):
                    labels.append((f"P{i + 1} {name}={self._value_formatter(value)}",
                                   (x + (hi - x) * fraction, value),
                                   self._median_color if name == "Q50" else None,
                                   (6, -self._detail_font_size / 2), None, None))
            if self._show_greek_candles and self._greek_candles is not None and self._greek_candles[i] is not None:
                candle = self._greek_candles[i]
                for name in ("open", "high", "low", "close", "midpoint"):
                    value = getattr(candle, name)
                    if value is None:
                        continue
                    text = f"Greek at underlying {name}: {self._value_formatter(value)} {self._convention.units}"
                    underlying = getattr(candle, "underlying_" + name)
                    if underlying is not None:
                        text += f" | underlying {self._value_formatter(underlying)}"
                    text += f" | {self._time_formatter(candle.interval_start)} - {self._time_formatter(candle.interval_end)}"
                    if name == "midpoint" and candle.midpoint_basis is not None:
                        text += f" | {candle.midpoint_basis}"
                    col = (self._greek_candle_midpoint_color if name == "midpoint" else
                           getattr(self, "_greek_candle_" + name + "_color"))
                    if name != "midpoint" and col == ANALYTICS_COLORS["greek_candle_" + name + "_color"]:
                        col = self._greek_candle_annotation_color
                    if name == "open":
                        offset = lambda width: (-width - 8, -self._detail_font_size / 2)
                    elif name == "high":
                        offset = (8, -self._detail_font_size - 8)
                    elif name == "low":
                        offset = (8, 8)
                    else:
                        offset = (8, -self._detail_font_size / 2)
                    labels.append((text, (x, value), col, offset, None, None))
        return labels

    def set_plot_dates(self, dates):
        dates = array(dates, "plot dates", len(self._source_dates))
        self._plot_dates = dates
        if self._reference_dates is not None:
            project = getattr(self, "_project_endpoint", lambda timestamp: timestamp)
            self._reference_plot_dates = np.asarray([project(t) if math.isfinite(t) else np.nan
                                                     for t in self._reference_dates])
        self.render()

    def restore_source_dates(self):
        self._project_endpoint = lambda timestamp: timestamp
        self.set_plot_dates(self._source_dates)

    def set_time_projection(self, project):
        self._project_endpoint = project

    def update_all(self, *, dates, values, source_dates=None, break_before=None, statuses=None,
                   reference_dates=None, reference_values=None, reference_convention=None,
                   reference_trace=None, pair_eligible=None, profiles=None, quantiles=None,
                   greek_candles=None, label=None):
        data = self._validate(dates, values, self._convention, self._trace, source_dates, break_before,
                              self._max_visual_gap_seconds, statuses, reference_dates, reference_values,
                              reference_convention, reference_trace, pair_eligible, profiles, quantiles, greek_candles)
        self._apply(data)
        self._reproject_after_update()
        if label is not None:
            self.label = str(label)
        self.render()

    def configure_display(self, **kwargs):
        prepared = {}
        for name, value in kwargs.items():
            name = ANALYTICS_ALIASES.get(name, name)
            if name in prepared:
                raise ValueError(f"duplicate analytics display option: {name}")
            if name in ANALYTICS_FLAGS:
                prepared[name] = flag(value, name)
            elif name in ANALYTICS_COLORS:
                prepared[name] = color(value, name)
            elif name in ANALYTICS_SIZES:
                prepared[name] = positive(value, name)
                if name == "greek_candle_width_fraction" and value > 1:
                    raise ValueError("greek_candle_width_fraction must not exceed 1")
            elif name == "glyph_weight":
                prepared[name] = positive(value, name)
            elif name == "glyph_interval_seconds":
                prepared[name] = None if value is None else positive(value, name)
            elif name == "greek_candle_width_seconds":
                prepared[name] = None if value is None else positive(value, name)
            elif name == "marker_shape":
                if value not in ("square", "circle"):
                    raise ValueError("marker_shape must be square or circle")
                prepared[name] = value
            else:
                raise ValueError(f"unknown analytics display option: {name}")
        for name, value in prepared.items():
            setattr(self, "_" + name, value)
        if "guide_dot_size" in prepared or "guide_spacing" in prepared:
            self._guide_pattern = None
        if "glyph_interval_seconds" in prepared:
            self._interval = interval(self._source_dates, self._glyph_interval_seconds)
        if set(prepared) <= {"glyph_weight"}:
            self._update_glyphs()
        self.render()

    @property
    def values(self):
        return self._values.copy()

    @property
    def convention(self):
        return self._convention

    @property
    def trace(self):
        return self._trace

    @property
    def reference_dates(self):
        return None if self._reference_dates is None else self._reference_dates.copy()

    @property
    def reference_values(self):
        return None if self._reference_values is None else self._reference_values.copy()

    @property
    def reference_plot_dates(self):
        return None if self._reference_plot_dates is None else self._reference_plot_dates.copy()

    @property
    def greek_candles(self):
        return self._greek_candles
