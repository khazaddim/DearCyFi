"""Composite top-of-book observations and bounded steps."""

import math

import dearcygui as dcg
import numpy as np

from ._datum_clicks import QuoteDatum
from ._quote_common import (CompositeSeries, array, color, flag, interval, nonnegative, number,
                            optional_column, positive, time_text, value_text)


QUOTE_COLORS = {
    "bid_color": (67, 206, 195, 255), "ask_color": (243, 139, 168, 255),
    "midpoint_color": (245, 212, 114, 255), "weighted_color": (188, 167, 245, 255),
    "band_color": (140, 155, 177, 65), "annotation_text_color": (226, 232, 243, 255),
    "annotation_leader_color": (140, 155, 177, 255), "annotation_background_color": (19, 24, 34, 0),
}
QUOTE_SIZES = {"bracket_half_width": 9.0, "leg_length": 5.0, "midpoint_radius": 3.0,
               "weighted_radius": 8.0, "stroke_thickness": 2.0, "leader_thickness": 1.0,
               "detail_font_size": 24.0, "detail_zoom_threshold": 70.0}
QUOTE_FLAGS = ("show_bid", "show_ask", "show_midpoint", "show_weighted_midpoint", "show_band",
               "markers", "tooltip", "show_details")


def weighted_midpoint(bid, ask, bid_size, ask_size):
    """Displayed opposite-side size weighting; not traded volume or execution."""
    if not all(value is not None and math.isfinite(value) for value in (bid, ask, bid_size, ask_size)):
        return None
    if bid_size < 0 or ask_size < 0 or bid_size + ask_size <= 0:
        return None
    return (ask * bid_size + bid * ask_size) / (bid_size + ask_size)


class PlotQuoteSeries(CompositeSeries):
    """Bid/ask brackets, arithmetic and optional displayed-size weighted diamonds.

    Sizes are screen pixels, glyph weight is dimensionless, and the optional
    visual hold limit is in source seconds. No step establishes freshness.
    """

    def __init__(self, context, *, dates, bids, asks, source_dates=None, midpoint_eligible=None,
                 bid_sizes=None, ask_sizes=None, break_before=None, mode="observations",
                 max_hold_seconds=None, glyph_weight=0.25, glyph_interval_seconds=None,
                 quote_label_gap=6.0, tooltip_formatter=None, time_formatter=None,
                 value_formatter=None, units="", label="Quotes", y_axis=dcg.Axis.Y1, no_legend=False,
                 **kwargs):
        options = {name: flag(kwargs.pop(name, name not in ("show_band", "show_details")), name)
                   for name in QUOTE_FLAGS}
        for name, default in QUOTE_COLORS.items():
            options[name] = color(kwargs.pop(name, default), name)
        for name, default in QUOTE_SIZES.items():
            options[name] = positive(kwargs.pop(name, default), name)
        prepared = self._validate(dates, bids, asks, source_dates, midpoint_eligible, bid_sizes,
                                  ask_sizes, break_before, mode, max_hold_seconds)
        glyph_weight = positive(glyph_weight, "glyph_weight")
        quote_label_gap = nonnegative(quote_label_gap, "quote_label_gap")
        if glyph_interval_seconds is not None:
            glyph_interval_seconds = positive(glyph_interval_seconds, "glyph_interval_seconds")
        super().__init__(context, y_axis=y_axis, no_legend=no_legend, label=label, **kwargs)
        self._apply(prepared)
        for name, value in options.items():
            setattr(self, "_" + name, value)
        self._show_details = options["show_details"]
        self._detail_zoom_threshold = options["detail_zoom_threshold"]
        self._detail_font_size = options["detail_font_size"]
        self._glyph_weight = glyph_weight
        self._glyph_interval_seconds = glyph_interval_seconds
        self._interval = interval(self._source_dates, self._glyph_interval_seconds)
        self._quote_label_gap = quote_label_gap
        self._tooltip_formatter = tooltip_formatter
        self._time_formatter = time_formatter or time_text
        self._value_formatter = value_formatter or value_text
        if not isinstance(units, str):
            raise ValueError("units must be a string")
        self._units = units
        self.render()

    @staticmethod
    def _validate(dates, bids, asks, source_dates, midpoint_eligible, bid_sizes, ask_sizes,
                  break_before, mode, max_hold_seconds):
        if mode not in ("observations", "step"):
            raise ValueError("mode must be 'observations' or 'step'")
        if max_hold_seconds is not None:
            max_hold_seconds = positive(max_hold_seconds, "max_hold_seconds")
        if mode == "step" and max_hold_seconds is None:
            raise ValueError("step mode requires a finite positive max_hold_seconds")
        dates = array(dates, "dates")
        bids = array(bids, "bids", len(dates))
        asks = array(asks, "asks", len(dates))
        sources = dates.copy() if source_dates is None else array(source_dates, "source_dates", len(dates))
        if bid_sizes is not None:
            bid_sizes = array(bid_sizes, "bid_sizes", len(dates), optional=True)
        if ask_sizes is not None:
            ask_sizes = array(ask_sizes, "ask_sizes", len(dates), optional=True)
        eligible = optional_column(midpoint_eligible, "midpoint_eligible", len(dates), default=True)
        breaks = optional_column(break_before, "break_before", len(dates))
        return dates, sources, bids, asks, eligible, bid_sizes, ask_sizes, breaks, mode, max_hold_seconds

    def _apply(self, data):
        (self._plot_dates, self._source_dates, self._bids, self._asks, self._eligible,
         self._bid_sizes, self._ask_sizes, self._break_before, self._mode, self._max_hold_seconds) = data
        self._interval = interval(self._source_dates, getattr(self, "_glyph_interval_seconds", None))

    @staticmethod
    def _eligible_price(bid, ask):
        return (math.isfinite(bid) and math.isfinite(ask) and bid >= 0 and ask >= 0 and bid <= ask)

    def _midpoint(self, index):
        bid, ask = self._bids[index], self._asks[index]
        if not self._eligible[index] or not self._eligible_price(bid, ask):
            return None
        return (bid + ask) / 2

    def _weighted(self, index):
        if self._midpoint(index) is None or self._bid_sizes is None or self._ask_sizes is None:
            return None
        return weighted_midpoint(self._bids[index], self._asks[index],
                                 self._bid_sizes[index], self._ask_sizes[index])

    def _datum(self, index):
        return QuoteDatum(number(self._bids[index]), number(self._asks[index]), self._midpoint(index))

    def _default_tooltip(self, index):
        datum = self._datum(index)
        return (f"{self._time_formatter(self._source_dates[index])}\n"
                f"Bid: {self._value_formatter(datum.bid) if datum.bid is not None else '—'}  "
                f"Ask: {self._value_formatter(datum.ask) if datum.ask is not None else '—'}  "
                f"Mid: {self._value_formatter(datum.midpoint) if datum.midpoint is not None else '—'}")

    def _diamond(self, x, y, radius, fill, outline):
        with self._scale((x, y), radius):
            dcg.DrawPolygon(self.context, points=((0, -radius), (radius, 0), (0, radius), (-radius, 0)),
                            color=outline, fill=fill, thickness=-1)

    def _bracket(self, x, y, color, direction):
        if not math.isfinite(y):
            return
        with self._scale((x, y), self._bracket_half_width):
            half, leg = self._bracket_half_width, direction * self._leg_length
            dcg.DrawPolyline(self.context, points=((-half, leg), (-half, 0), (half, 0), (half, leg)),
                             color=color, thickness=-self._stroke_thickness)

    def _step(self, index):
        x = self._source_dates[index]
        if not math.isfinite(x):
            return None
        end = x + self._max_hold_seconds
        if index + 1 < len(self._source_dates):
            following = self._source_dates[index + 1]
            if math.isfinite(following) and following >= x:
                end = min(end, following)
        if index + 1 < len(self._break_before) and self._break_before[index + 1]:
            end = x
        return end if end > x else None

    def render(self):
        self._start_render()
        with self:
            for i, (x, bid, ask) in enumerate(zip(self._plot_dates, self._bids, self._asks)):
                if not math.isfinite(x):
                    continue
                mid, weighted = self._midpoint(i), self._weighted(i)
                end = self._step(i) if self._mode == "step" else None
                if end is not None and hasattr(self, "_project_endpoint"):
                    end = self._project_endpoint(end)
                if end is not None and end > x and self._show_band and mid is not None:
                    dcg.DrawRect(self.context, pmin=(x, bid), pmax=(end, ask),
                                 fill=self._band_color, color=0, thickness=0)
                elif self._show_band and mid is not None and bid != ask:
                    dcg.DrawLine(self.context, p1=(x, bid), p2=(x, ask),
                                 color=self._band_color, thickness=-self._stroke_thickness)
                for name, value, col, direction in (("bid", bid, self._bid_color, -1),
                                                      ("ask", ask, self._ask_color, 1)):
                    if not getattr(self, "_show_" + name) or not math.isfinite(value):
                        continue
                    if end is not None and end > x:
                        dcg.DrawLine(self.context, p1=(x, value), p2=(end, value),
                                     color=col, thickness=-self._stroke_thickness)
                    if self._markers:
                        self._bracket(x, value, col, direction)
                    elif end is None:
                        dcg.DrawCircle(self.context, center=(x, value), radius=0, color=0, fill=0)
                    self._hit(i, (x, value))
                if weighted is not None and self._show_weighted_midpoint:
                    if self._markers:
                        self._diamond(x, weighted, self._weighted_radius, 0, self._weighted_color)
                    else:
                        dcg.DrawCircle(self.context, center=(x, weighted), radius=0, color=0, fill=0)
                    self._hit(i, (x, weighted))
                if mid is not None and self._show_midpoint:
                    if end is not None and end > x and self._mode == "step":
                        dcg.DrawLine(self.context, p1=(x, mid), p2=(end, mid),
                                     color=self._midpoint_color, thickness=-1)
                    if self._markers:
                        self._diamond(x, mid, self._midpoint_radius, self._midpoint_color, self._midpoint_color)
                    elif end is None:
                        dcg.DrawCircle(self.context, center=(x, mid), radius=0, color=0, fill=0)
                    self._hit(i, (x, mid))
        self._annotations.build(self._label_key(), self._labels())
        self._update_glyphs()

    def _label_key(self):
        return (self._show_details, self._show_bid, self._show_ask, self._show_midpoint,
                self._show_weighted_midpoint, self._detail_zoom_threshold, self._detail_font_size,
                self._quote_label_gap, self._units, tuple(None if not math.isfinite(x) else x for x in self._plot_dates),
                tuple(None if not math.isfinite(x) else x for x in self._source_dates),
                tuple(None if not math.isfinite(x) else x for x in self._bids),
                tuple(None if not math.isfinite(x) else x for x in self._asks), tuple(self._eligible),
                None if self._bid_sizes is None else tuple(None if not math.isfinite(x) else x for x in self._bid_sizes),
                None if self._ask_sizes is None else tuple(None if not math.isfinite(x) else x for x in self._ask_sizes),
                self._annotation_text_color, self._annotation_leader_color, self._annotation_background_color,
                self._time_formatter, self._value_formatter)

    def _labels(self):
        if not self._show_details:
            return []
        result = []
        for i, x in enumerate(self._plot_dates):
            if not math.isfinite(x):
                continue
            for name, value, enabled, radius, role in (
                ("Bid", self._bids[i], self._show_bid, self._bracket_half_width, self._bid_color),
                ("Ask", self._asks[i], self._show_ask, self._bracket_half_width, self._ask_color),
                ("Mid", self._midpoint(i), self._show_midpoint, self._midpoint_radius, self._midpoint_color),
                ("Weighted", self._weighted(i), self._show_weighted_midpoint,
                 self._weighted_radius, self._weighted_color),
            ):
                if not enabled or value is None or not math.isfinite(value):
                    continue
                text = f"{name} {self._value_formatter(value)}{(' ' + self._units) if self._units else ''}"
                if self._time_formatter is not time_text:
                    text += f" [{self._time_formatter(self._source_dates[i])}]"
                distance = radius + self._quote_label_gap
                if name == "Mid":
                    offset = lambda width, d=distance: (-width - d - 8 - 3, -self._detail_font_size / 2)
                    start, end = (-distance, 0), (-distance - 8, 0)
                else:
                    offset = (distance + 8 + 3, -self._detail_font_size / 2)
                    start, end = (distance, 0), (distance + 8, 0)
                result.append((text, (x, value), None, offset, start, end))
        return result

    def set_plot_dates(self, dates):
        dates = array(dates, "plot dates", len(self._source_dates))
        self._plot_dates = dates
        self.render()

    def restore_source_dates(self):
        self._project_endpoint = lambda timestamp: timestamp
        self.set_plot_dates(self._source_dates)

    def set_time_projection(self, project):
        self._project_endpoint = project

    def update_all(self, *, dates, bids, asks, source_dates=None, midpoint_eligible=None,
                   bid_sizes=None, ask_sizes=None, break_before=None, label=None):
        prepared = self._validate(dates, bids, asks, source_dates, midpoint_eligible, bid_sizes,
                                  ask_sizes, break_before, self._mode, self._max_hold_seconds)
        self._apply(prepared)
        self._reproject_after_update()
        if label is not None:
            self.label = str(label)
        self.render()

    def configure_display(self, **kwargs):
        prepared = {}
        for name, value in kwargs.items():
            if name in QUOTE_FLAGS:
                prepared[name] = flag(value, name)
            elif name in QUOTE_COLORS:
                prepared[name] = color(value, name)
            elif name in QUOTE_SIZES:
                prepared[name] = positive(value, name)
            elif name == "quote_label_gap":
                prepared[name] = nonnegative(value, name)
            elif name == "glyph_weight":
                prepared[name] = positive(value, name)
            elif name == "glyph_interval_seconds":
                prepared[name] = None if value is None else positive(value, name)
            elif name == "units":
                if not isinstance(value, str):
                    raise ValueError("units must be a string")
                prepared[name] = value
            else:
                raise ValueError(f"unknown quote display option: {name}")
        for name, value in prepared.items():
            setattr(self, "_" + name, value)
        if "glyph_interval_seconds" in prepared:
            self._interval = interval(self._source_dates, self._glyph_interval_seconds)
        if set(prepared) <= {"glyph_weight"}:
            self._update_glyphs()
        else:
            self.render()

    @property
    def bids(self):
        return self._bids.copy()

    @property
    def asks(self):
        return self._asks.copy()

    @property
    def bid_sizes(self):
        return None if self._bid_sizes is None else self._bid_sizes.copy()

    @property
    def ask_sizes(self):
        return None if self._ask_sizes is None else self._ask_sizes.copy()

    @property
    def midpoint_eligible(self):
        return self._eligible.copy()

    @property
    def midpoints(self):
        return np.array([np.nan if (value := self._midpoint(i)) is None else value
                         for i in range(len(self._source_dates))])

    @property
    def weighted_midpoints(self):
        return np.array([np.nan if (value := self._weighted(i)) is None else value
                         for i in range(len(self._source_dates))])
