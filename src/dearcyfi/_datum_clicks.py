"""Chart-owned input arbitration and immutable datum click payloads."""

import logging
import math
from dataclasses import dataclass

import dearcygui as dcg


log = logging.getLogger(__name__)


@dataclass(frozen=True)
class PointDatum:
    """Raw scalar value for an econometric observation."""

    value: float


@dataclass(frozen=True)
class QuoteDatum:
    """Raw top-of-book sides and eligible arithmetic midpoint; absent is None."""

    bid: float | None
    ask: float | None
    midpoint: float | None


@dataclass(frozen=True)
class CandleDatum:
    """Raw candle values; absent or non-finite volume is ``None``."""

    open: float
    high: float
    low: float
    close: float
    volume: float | None


@dataclass(frozen=True)
class DatumClickEvent:
    """A positional lookup key and the raw values at a completed chart hit."""

    series_id: str
    index: int
    source_timestamp: float
    plot_x: float
    datum: PointDatum | CandleDatum | QuoteDatum


def _number(value):
    value = float(value)
    return value if math.isfinite(value) else None


class _DatumTargetHandler(dcg.CustomHandler):
    """Mark a drawn target and submit its passive hit to the chart frame."""

    def __init__(self, context, series) -> None:
        super().__init__(context)
        self.series = series

    def check_can_bind(self, item) -> bool:
        return isinstance(item, dcg.DrawInvisibleButton)

    def check_status(self, item) -> bool:
        return True

    def run(self, item) -> None:
        if not item.show or not item.state.visible:
            return
        chart = self.series.parent
        if chart is not None and hasattr(chart, "_datum_clicks"):
            chart._datum_clicks.target(self.series, item)


class _DatumFrameHandler(dcg.CustomHandler):
    """Finish gesture arbitration after every plot child has rendered."""

    def __init__(self, context, owner) -> None:
        super().__init__(context)
        self.owner = owner

    def check_can_bind(self, item) -> bool:
        return isinstance(item, dcg.Plot)

    def check_status(self, item) -> bool:
        return True

    def run(self, item) -> None:
        self.owner.frame()


class _DatumClickDispatcher:
    def __init__(self, chart) -> None:
        self.chart = chart
        self.listener = None
        self.listener_generation = 0
        self.generation = 0
        self.frame_number = 0
        self.last_completed_frame = -1
        self.candidate = None
        self.press = None
        self.dragged = False
        self.target_frames = {}

    def set_listener(self, listener) -> None:
        if listener is not None and not callable(listener):
            raise TypeError("on_datum_click must be callable or None")
        if (listener is self.listener or
                (listener is not None and self.listener is not None
                 and getattr(listener, "__self__", None) is not None
                 and getattr(listener, "__self__", None) is getattr(self.listener, "__self__", None)
                 and getattr(listener, "__func__", None) is getattr(self.listener, "__func__", None))):
            return
        self.listener = listener
        self.listener_generation += 1
        self.press = None
        self.dragged = False
        for series in self.chart._time_series.values():
            self._refresh_series(series.series)

    def invalidate(self) -> None:
        self.generation += 1
        self.press = None
        self.dragged = False

    def _refresh_series(self, registration) -> None:
        item = getattr(registration, "candle", registration)
        if callable(getattr(item, "_set_datum_click_enabled", None)):
            item._set_datum_click_enabled(self.listener is not None and self._registration(item) is not None)

    def registration_changed(self, *registrations) -> None:
        for registration in registrations:
            if registration is not None:
                if self.press is not None and self.press[3] is registration:
                    self.press = None
                self._refresh_series(registration.series)

    def target(self, series, target) -> None:
        frame = self.frame_number
        self.target_frames[target] = frame
        if (not target.state.hovered or self.listener is None
                or self._registration(series) is None):
            return
        position = self.chart.state.content_pos
        size = self.chart.state.content_region_avail
        x, y = self.chart.context.get_mouse_position()
        if not (position[0] <= x < position[0] + size[0]
                and position[1] <= y < position[1] + size[1]):
            return
        self.candidate = (series, target)

    def _registration(self, series):
        for key, registration in self.chart._time_series.items():
            item = getattr(registration.series, "candle", registration.series)
            if item is series and callable(getattr(item, "_datum_click_event", None)):
                return key, registration
        return None

    @staticmethod
    def _contains(target) -> bool:
        x, y = target.context.get_mouse_position()
        left, top = target.state.pos_to_viewport
        width, height = target.state.rect_size
        return left <= x <= left + width and top <= y <= top + height

    def _tool_owns(self) -> bool:
        if self.chart._active_drag:
            return True
        for tool in self.chart.tools:
            if getattr(tool, "disposed", False):
                continue
            for target in (getattr(tool, "_body_button", None),
                           *getattr(tool, "_anchor_buttons", {}).values()):
                if (target is not None and target.state.visible
                        and (target.state.active or self._contains(target))):
                    return True
        return False

    def frame(self) -> None:
        frame = self.frame_number
        self.target_frames = {target: last for target, last in self.target_frames.items()
                              if last == frame or last == frame - 1}
        if self.listener is None:
            self.press = None
            self.candidate = None
            self.last_completed_frame = frame
            self.frame_number += 1
            return
        context = self.chart.context
        if context.is_mouse_clicked(dcg.MouseButton.LEFT):
            self.press = None
            self.dragged = False
            if self.candidate is not None and not self._tool_owns():
                series, target = self.candidate
                registration = self._registration(series)
                if registration is not None:
                    key, entry = registration
                    self.press = (series, target, key, entry, self.listener_generation, self.generation)
        if self.press is not None and context.is_mouse_dragging(dcg.MouseButton.LEFT):
            self.dragged = True
        if context.is_mouse_released(dcg.MouseButton.LEFT):
            press = self.press
            self.press = None
            if press is not None and not self.dragged and self.candidate is not None:
                series, target, key, entry, listener_generation, generation = press
                if (self.candidate == (series, target) and self._contains(target)
                        and not self._tool_owns()):
                    event = series._datum_click_event(target, key)
                    if event is not None:
                        context.queue.submit(self._deliver, event, series, target, key, entry,
                                             listener_generation, generation, frame)
            self.dragged = False
        self.candidate = None
        self.last_completed_frame = frame
        self.frame_number += 1

    def _deliver(self, event, series, target, key, entry, listener_generation, generation, frame) -> None:
        with self.chart.mutex:
            if (self.listener is None or self.listener_generation != listener_generation
                    or self.generation != generation or self.chart._time_series.get(key) is not entry):
                return
            if (not self.chart.show or series.parent is not self.chart or not series.show or not series.enabled
                    or self._registration(series) != (key, entry)
                    or target not in series._datum_targets or target.parent is not series
                    or not target.show):
                return
            current_frame = self.last_completed_frame
            if current_frame > frame and self.target_frames.get(target) != current_frame:
                return
            listener = self.listener
        try:
            listener(event)
        except Exception:
            log.exception("Datum click callback failed for series %r at index %s", key, event.index)
