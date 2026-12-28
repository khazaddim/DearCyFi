"""Shared validation, interaction and native annotation machinery for composites."""

import datetime
import logging
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import dearcygui as dcg
import numpy as np

from ._datum_clicks import _DatumTargetHandler
from ._series_tooltips import _DrawnHoverCondition
from .econometric_series import _validate_screen_size, _validate_y_axis


log = logging.getLogger(__name__)
AXES = (dcg.Axis.Y1, dcg.Axis.Y2, dcg.Axis.Y3)
_MISSING = object()


def array(value, name, length=None, *, optional=False):
    if value is None and optional:
        return None
    result = np.asarray(value, dtype=float)
    if result.ndim != 1:
        raise ValueError(f"{name} must be one-dimensional")
    if length is not None and len(result) != length:
        raise ValueError(f"{name} must be the same length as dates")
    return result.copy()


def flag(value, name):
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def nonnegative(value, name):
    value = float(value)
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative number")
    return value


def positive(value, name):
    return _validate_screen_size(name, value)


def color(value, name):
    try:
        return tuple(int(channel) for channel in dcg.color_as_ints(value))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be an RGBA color") from exc


def optional_column(value, name, length, *, default=False):
    if value is None:
        return np.full(length, default, dtype=bool)
    values = np.asarray(value)
    if values.ndim != 1 or len(values) != length or values.dtype.kind != "b":
        raise ValueError(f"{name} must be a boolean array aligned with dates")
    return values.copy()


def interval(dates, override=None):
    if override is not None:
        return positive(override, "glyph_interval_seconds")
    finite = np.unique(np.asarray(dates, dtype=float))
    finite = finite[np.isfinite(finite)]
    spacing = np.diff(finite)
    spacing = spacing[np.isfinite(spacing) & (spacing > 0)]
    return float(spacing.min()) if spacing.size else 1.0


def number(value):
    return float(value) if value is not None and math.isfinite(value) else None


def time_text(timestamp):
    return datetime.datetime.fromtimestamp(float(timestamp), datetime.timezone.utc).strftime(
        "%Y-%m-%d %H:%M:%S UTC"
    )


def value_text(value):
    return f"{value:.6g}"


@dataclass(frozen=True)
class AnalyticsConvention:
    """Immutable metric, units and host-declared basis; unknown is distinct from N/A."""

    metric: str
    units: str
    normalization: str | None = None
    position: str | None = None
    sign: str | None = None
    basis: str | None = None

    def __post_init__(self):
        if not isinstance(self.metric, str) or not self.metric.strip():
            raise ValueError("convention.metric must be a non-empty string")
        if not isinstance(self.units, str) or not self.units.strip():
            raise ValueError("convention.units must be a non-empty string")
        for name in ("normalization", "position", "sign", "basis"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"convention.{name} must be a string or None")


@dataclass(frozen=True)
class AnalyticsTrace:
    """Immutable origin and optional public comparison path identifiers."""

    origin: str
    source: str | None = None
    model: str | None = None
    configuration: str | None = None
    minuend: str | None = None
    reference: str | None = None

    def __post_init__(self):
        if not isinstance(self.origin, str) or not self.origin.strip():
            raise ValueError("trace.origin must be a non-empty string")
        for name in ("source", "model", "configuration", "minuend", "reference"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"trace.{name} must be a string or None")


@dataclass(frozen=True)
class GreekCandle:
    """Host-supplied Greek values evaluated at underlying candle inputs, not a price candle."""

    interval_start: float
    interval_end: float
    open: float | None = None
    high: float | None = None
    low: float | None = None
    close: float | None = None
    midpoint: float | None = None
    underlying_open: float | None = None
    underlying_high: float | None = None
    underlying_low: float | None = None
    underlying_close: float | None = None
    underlying_midpoint: float | None = None
    midpoint_basis: str | None = None
    source: str | None = None
    calculation: str | None = None

    def __post_init__(self):
        for name in ("interval_start", "interval_end"):
            value = getattr(self, name)
            if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.number)) or not math.isfinite(value):
                raise ValueError(f"greek candle {name} must be finite")
            object.__setattr__(self, name, float(value))
        if self.interval_end < self.interval_start:
            raise ValueError("greek candle interval_end must not precede interval_start")
        for name in ("open", "high", "low", "close", "midpoint", "underlying_open",
                     "underlying_high", "underlying_low", "underlying_close", "underlying_midpoint"):
            value = getattr(self, name)
            if value is not None:
                if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, float, np.number)):
                    raise ValueError(f"greek candle {name} must be numeric or missing")
                if math.isnan(value):
                    value = None
                elif not math.isfinite(value):
                    raise ValueError(f"greek candle {name} must be finite or missing")
                else:
                    value = float(value)
                object.__setattr__(self, name, value)
        for name in ("midpoint_basis", "source", "calculation"):
            value = getattr(self, name)
            if value is not None and not isinstance(value, str):
                raise ValueError(f"greek candle {name} must be a string or None")


def descriptor(value, cls, name):
    if isinstance(value, cls):
        return value
    if isinstance(value, dict):
        try:
            return cls(**value)
        except TypeError as exc:
            raise ValueError(f"{name}: unsupported descriptor fields") from exc
    raise ValueError(f"{name} must be a {cls.__name__}")


def compatible(left, right):
    return left == right


@lru_cache(maxsize=512)
def _text_width(text, size):
    try:
        from PIL import ImageFont
        font = Path(dcg.__file__).resolve().parent / "lmsans17-regular.otf"
        if font.exists():
            return float(ImageFont.truetype(str(font), round(size)).getlength(text))
    except (ImportError, OSError):
        pass
    return len(text) * size * 0.55


class NativeAnnotations:
    """A private non-fitting sibling, rebuilt only for discrete data/style changes."""

    def __init__(self, owner):
        self.owner = owner
        self.layer = None
        self.clip = None
        self.key = _MISSING
        self.items = []

    def clear(self):
        if self.layer is not None:
            self.layer.delete_item()
        self.layer = None
        self.clip = None
        self.key = _MISSING
        self.items = []

    def sync(self):
        if self.layer is not None:
            self.layer.show = self.owner.show and self.owner.enabled and self.owner._show_details
            self.layer.axes = self.owner.axes

    def build(self, key, records):
        owner = self.owner
        if key == self.key and self.layer is not None and self.layer.parent is owner.parent:
            self.sync()
            return
        self.key = key
        if self.layer is not None:
            self.layer.children = []
            self.clip = None
        self.items = []
        if owner.parent is None or not isinstance(owner.parent, dcg.Plot):
            return
        if self.layer is None:
            self.layer = dcg.DrawInPlot(owner.context, parent=owner.parent, axes=owner.axes,
                                        ignore_fit=True, no_legend=True)
        self.sync()
        if not owner._show_details:
            return
        self.clip = dcg.DrawingClip(owner.context, parent=self.layer,
                                    scale_min=owner._detail_zoom_threshold, no_global_scaling=True)
        for text, anchor, color, offset, leader_start, leader_end in records:
            self.add(text, anchor, color, offset, leader_start, leader_end)

    def add(self, text, anchor, color, offset, leader_start, leader_end):
        owner = self.owner
        size = owner._detail_font_size
        width = _text_width(text, size)
        dx, dy = offset(width) if callable(offset) else offset
        if leader_start is None:
            leader_start = (0, 0)
        if leader_end is None:
            leader_end = (max(dx, min(0, dx + width)), max(dy, min(0, dy + size)))
        with dcg.DrawingClip(owner.context, parent=self.clip, pmin=anchor, pmax=anchor,
                             clip_rendering=False):
            with dcg.DrawingScale(owner.context, origin=anchor, no_parent_scaling=True,
                                  no_global_scaling=True):
                dcg.DrawLine(owner.context, p1=leader_start, p2=leader_end,
                             color=owner._annotation_leader_color, thickness=-owner._leader_thickness)
                dcg.DrawRect(owner.context, pmin=(dx - 2, dy - 1),
                             pmax=(dx + width + 2, dy + size + 1), color=0,
                             fill=owner._annotation_background_color, thickness=0)
                item = dcg.DrawText(owner.context, pos=(dx, dy), text=text,
                                    color=owner._annotation_text_color if color is None else color,
                                    size=-size)
        self.items.append(item)


def _legend_mouse_click(sender, chart, button):
    if button != dcg.MouseButton.LEFT:
        return
    for series in getattr(chart, "_quote_composites", ()):
        if series.legend_state.hovered and series.show and not series.no_legend:
            series._legend_clicked()


def _glyph_resize(sender, chart, data):
    for series in getattr(chart, "_quote_composites", ()):
        series._update_glyphs()


class CompositeSeries(dcg.DrawInPlot):
    def __init__(self, context, *, y_axis, no_legend, label, **kwargs):
        if "axes" in kwargs:
            raise ValueError("axes cannot be supplied; use y_axis instead")
        super().__init__(context, label=str(label), axes=(dcg.Axis.X1, _validate_y_axis(y_axis)), **kwargs)
        self.no_legend = no_legend
        self._y_axis = y_axis
        self._annotations = NativeAnnotations(self)
        self._datum_targets = {}
        self._last_datum_point = None
        self._datum_click_enabled = False
        self._datum_handler = _DatumTargetHandler(context, self)
        self._active_tooltip = None
        self._active_tooltip_target = None
        self._active_tooltip_condition = None
        self._glyph_scales = []

    @property
    def show(self):
        return dcg.DrawInPlot.show.__get__(self)

    @show.setter
    def show(self, value):
        dcg.DrawInPlot.show.__set__(self, value)
        if hasattr(self, "_annotations"):
            self._annotations.sync()
            if not value:
                self._clear_active_tooltip()
            for item in getattr(self.parent, "_quote_composites", ()):
                if item is not self and getattr(item, "_reference_source", None) is self:
                    item._reference_visibility_changed()

    @property
    def axes(self):
        return dcg.DrawInPlot.axes.__get__(self)

    @axes.setter
    def axes(self, value):
        if value[0] != dcg.Axis.X1 or value[1] not in AXES:
            raise ValueError("axes must use X1 and Y1, Y2, or Y3")
        dcg.DrawInPlot.axes.__set__(self, value)
        if hasattr(self, "_annotations"):
            self._annotations.sync()

    def _attach(self):
        plot = self.parent
        if not isinstance(plot, dcg.Plot):
            return
        if not hasattr(plot, "_quote_composites"):
            plot._quote_composites = []
            plot.handlers = [*plot.handlers, dcg.MouseClickHandler(self.context, button=dcg.MouseButton.LEFT,
                                                                    callback=_legend_mouse_click)]
            if not hasattr(plot, "time_series_ids"):
                plot.handlers = [*plot.handlers, dcg.AxesResizeHandler(self.context, callback=_glyph_resize)]
        if self not in plot._quote_composites:
            plot._quote_composites.append(self)

    def _legend_clicked(self):
        self.enabled = not self.enabled
        self._annotations.sync()
        if not self.enabled:
            self._clear_active_tooltip()
        for item in getattr(self.parent, "_quote_composites", ()):
            if item is not self and getattr(item, "_reference_source", None) is self:
                item._reference_visibility_changed()

    def _set_datum_click_enabled(self, enabled):
        if self._datum_click_enabled != enabled:
            self._datum_click_enabled = enabled
            if not self._tooltip:
                self.render()

    def _hit(self, index, point):
        if not self._tooltip and not self._datum_click_enabled:
            return
        if not all(math.isfinite(value) for value in point):
            return
        button = dcg.DrawInvisibleButton(self.context, button=0, p1=point, p2=point,
                                         min_side=8, user_data=index)
        button.handlers = [dcg.GotHoverHandler(self.context, callback=self._tooltip_handler),
                           dcg.LostHoverHandler(self.context, callback=self._tooltip_lost_handler),
                           self._datum_handler]
        self._datum_targets[button] = index

    def _clear_active_tooltip(self):
        if self._active_tooltip is not None:
            self._active_tooltip.delete_item()
        if self._active_tooltip_target is not None and self._active_tooltip_condition is not None:
            self._active_tooltip_target.handlers = [
                handler for handler in self._active_tooltip_target.handlers
                if handler is not self._active_tooltip_condition
            ]
        self._active_tooltip = self._active_tooltip_target = self._active_tooltip_condition = None

    def _tooltip_handler(self, sender, target):
        if not self._tooltip or (target is self._active_tooltip_target and self._active_tooltip is not None):
            return
        if self.parent is None or self.parent.parent is None:
            return
        index = target.user_data
        if index not in range(len(self._source_dates)):
            return
        self._clear_active_tooltip()
        condition = _DrawnHoverCondition(self.context)
        target.handlers = [*target.handlers, condition]
        try:
            if self._tooltip_formatter is not None:
                text = self._tooltip_formatter(index, float(self._source_dates[index]), self._datum(index))
                if not isinstance(text, str):
                    raise TypeError("tooltip formatter must return text")
            else:
                text = self._default_tooltip(index)
        except Exception:
            log.exception("Tooltip formatter failed for series %r at row %s", self.label, index)
            text = "Tooltip summary unavailable."
        with dcg.Tooltip(self.context, target=target, condition_from_handler=condition,
                         parent=self.parent.parent) as tooltip:
            dcg.Text(self.context, value=self.label)
            dcg.Text(self.context, value=text)
        self._active_tooltip = tooltip
        self._active_tooltip_target = target
        self._active_tooltip_condition = condition

    def _tooltip_lost_handler(self, sender, target):
        if target is self._active_tooltip_target:
            self._clear_active_tooltip()

    def _datum_click_event(self, target, series_id):
        index = self._datum_targets.get(target)
        if index is None:
            return None
        source, plot_x = float(self._source_dates[index]), float(self._plot_dates[index])
        if not math.isfinite(source) or not math.isfinite(plot_x):
            return None
        datum = self._datum(index)
        if datum is None:
            return None
        self._last_datum_point = (index, tuple(target.p1))
        from ._datum_clicks import DatumClickEvent
        return DatumClickEvent(series_id, index, source, plot_x, datum)

    def _start_render(self):
        self._attach()
        self._clear_active_tooltip()
        self._datum_targets = {}
        self._last_datum_point = None
        self._glyph_scales = []
        self.children = [child for child in self.children if isinstance(child, dcg.uiItem)]

    def _reproject_after_update(self):
        chart = self.parent
        if not hasattr(chart, "_gap_manager") or not chart._gap_manager.time_is_collapsed:
            return
        entry = next((entry for entry in chart._time_series.values()
                      if entry.series is self), None)
        if entry is None:
            return
        time_map = chart._gap_manager.time_map
        self._project_endpoint = lambda timestamp: time_map.project(timestamp, in_gap=entry.in_gap)
        self._plot_dates = time_map.project_many(self._source_dates, in_gap=entry.in_gap)
        if hasattr(self, "_reference_dates") and self._reference_dates is not None:
            self._reference_plot_dates = time_map.project_many(self._reference_dates, in_gap=entry.in_gap)

    def _annotation_setup(self, show_details, detail_zoom_threshold, detail_font_size):
        self._show_details = flag(show_details, "show_details")
        self._detail_zoom_threshold = positive(detail_zoom_threshold, "detail_zoom_threshold")
        self._detail_font_size = positive(detail_font_size, "detail_font_size")

    def _scale(self, anchor, size):
        scale = dcg.DrawingScale(self.context, origin=anchor, no_parent_scaling=True,
                                 no_global_scaling=True)
        self._glyph_scales.append((scale, size))
        return scale

    def _update_glyphs(self):
        if self.parent is None or self.parent.state.content_region_avail[0] <= 0:
            return
        span = abs(self.parent.X1.max - self.parent.X1.min)
        units = span / self.parent.state.content_region_avail[0]
        if not math.isfinite(units) or units <= 0:
            return
        for item, size in self._glyph_scales:
            factor = min(1.0, self._interval * self._glyph_weight / (size * units))
            item.scales = (factor, factor)

    def delete_item(self):
        self._clear_active_tooltip()
        self._annotations.clear()
        if hasattr(self.parent, "_quote_composites") and self in self.parent._quote_composites:
            self.parent._quote_composites.remove(self)
        for item in getattr(self.parent, "_quote_composites", ()):
            if getattr(item, "_reference_source", None) is self:
                item._reference_source = None
                item._reference_visible = lambda: False
                item._reference_visibility_changed()
        return super().delete_item()

    @property
    def source_dates(self):
        return self._source_dates.copy()

    @property
    def plot_dates(self):
        return self._plot_dates.copy()

    @property
    def y_axis(self):
        return self.axes[1]

    @property
    def annotation_layer(self):
        return self._annotations.layer
