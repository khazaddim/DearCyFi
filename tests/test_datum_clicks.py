from dataclasses import FrozenInstanceError
from time import monotonic

import dearcygui as dcg
import numpy as np
import pytest

from dearcyfi import CandleDatum, DatumClickEvent, DearCyFi, PlotEconometricSeries, PointDatum


def _chart(context, **kwargs):
    return DearCyFi(context, prewarm=False, collapsed_time_cursor_tag=False, **kwargs)


def _candles(chart, *, volume=None):
    chart.set_data(dates=[10, 20, 30], opens=[2, 3, 4], highs=[4, 5, 6],
                   lows=[1, 2, 3], closes=[3, 4, 5], index=["first", "second", "third"],
                   volume=volume)


def _point(chart, *, dates=(10, 20, 30), values=(2, np.nan, 4), **kwargs):
    series = PlotEconometricSeries(chart.context, parent=chart, dates=dates, values=values, **kwargs)
    chart.register_time_series("point", series)
    return series


def _buttons(series):
    return [child for child in series.children if isinstance(child, dcg.DrawInvisibleButton)]


class ManualQueue:
    def __init__(self):
        self.jobs = []

    def submit(self, callback, *args):
        self.jobs.append((callback, args))

    def drain(self):
        jobs, self.jobs = self.jobs, []
        for callback, args in jobs:
            callback(*args)


def _hit(chart, series, target):
    key, _ = chart._datum_clicks._registration(series)
    return series._datum_click_event(target, key)


def test_payloads_are_frozen_and_keep_original_indices_and_values():
    context = dcg.Context()
    chart = _chart(context)
    series = _point(chart, dates=[10, 20, 20, 30], values=[2, np.nan, 3, 4], tooltip=False)
    chart.on_datum_click = lambda event: None
    targets = _buttons(series)
    assert len(targets) == 3
    assert [_hit(chart, series, target) for target in targets] == [
        DatumClickEvent("point", 0, 10.0, 10.0, PointDatum(2.0)),
        DatumClickEvent("point", 2, 20.0, 20.0, PointDatum(3.0)),
        DatumClickEvent("point", 3, 30.0, 30.0, PointDatum(4.0)),
    ]
    series.set_plot_dates([100, 200, 250, 300])
    assert _hit(chart, series, _buttons(series)[1]) == DatumClickEvent(
        "point", 2, 20.0, 250.0, PointDatum(3.0),
    )
    series.restore_source_dates()
    assert _hit(chart, series, _buttons(series)[1]).plot_x == 20.0
    with pytest.raises(FrozenInstanceError):
        _hit(chart, series, _buttons(series)[1]).index = 8
    with pytest.raises(FrozenInstanceError):
        _hit(chart, series, _buttons(series)[1]).datum.value = 8


def test_alias_uses_first_active_registration_and_unregistered_series_are_ignored():
    chart = _chart(dcg.Context())
    series = _point(chart, tooltip=False)
    chart.on_datum_click = lambda event: None
    chart.register_time_series("alias", series)
    assert _hit(chart, series, _buttons(series)[0]).series_id == "point"
    chart.unregister_time_series("point")
    assert _hit(chart, series, _buttons(series)[0]).series_id == "alias"
    chart.unregister_time_series("alias")
    assert chart._datum_clicks._registration(series) is None
    assert not _buttons(series)


def test_raw_candle_volume_survives_projection_and_stream_defaults():
    chart = _chart(dcg.Context())
    _candles(chart, volume=[0, np.nan, 8])
    series = chart.candlestick_plot
    targets = _buttons(series)
    assert [_hit(chart, series, target).datum.volume for target in targets] == [0.0, None, 8.0]
    series.update(dates=np.array([11, 21, 31]))
    assert _hit(chart, series, _buttons(series)[1]) == DatumClickEvent(
        "candles", 1, 20.0, 21.0, CandleDatum(3.0, 5.0, 2.0, 4.0, None),
    )
    chart.append_candle(timestamp=40, open=5, high=7, low=4, close=6)
    assert _hit(chart, series, _buttons(series)[-1]).datum.volume is None
    assert series.volumes[-1] == 0
    chart.update_last_candle(volume=0)
    assert _hit(chart, series, _buttons(series)[-1]).datum.volume == 0.0
    _candles(chart)
    assert all(_hit(chart, series, button).datum.volume is None for button in _buttons(series))
    assert all(value == 0 for value in series.volumes)


def test_queue_rejects_rebuild_listener_registration_and_restore_changes():
    context = dcg.Context()
    queue = ManualQueue()
    context.queue = queue
    events = []
    chart = _chart(context, on_datum_click=events.append)
    series = _point(chart, tooltip=False)
    dispatcher = chart._datum_clicks

    def complete():
        target = _buttons(series)[0]
        event = _hit(chart, series, target)
        key, registration = dispatcher._registration(series)
        dispatcher._deliver(event, series, target, key, registration,
                            dispatcher.listener_generation, dispatcher.generation,
                            dispatcher.frame_number)

    def queue_hit():
        target = _buttons(series)[0]
        event = _hit(chart, series, target)
        key, registration = dispatcher._registration(series)
        queue.submit(dispatcher._deliver, event, series, target, key, registration,
                     dispatcher.listener_generation, dispatcher.generation, dispatcher.frame_number)

    complete()
    assert len(events) == 1
    queue_hit()
    series.update_all(dates=[10, 20, 30], values=[7, 8, 9])
    queue.drain()
    assert len(events) == 1
    queue_hit()
    chart.on_datum_click = None
    chart.on_datum_click = events.append
    queue.drain()
    assert len(events) == 1
    queue_hit()
    chart.unregister_time_series("point")
    chart.register_time_series("point", series)
    queue.drain()
    assert len(events) == 1
    queue_hit()
    chart.register_time_series("unrelated", PlotEconometricSeries(context, dates=[1], values=[2]))
    queue.drain()
    assert len(events) == 2
    snapshot = chart.capture_chart_state()
    queue_hit()
    chart.restore_chart_state(snapshot)
    queue.drain()
    assert len(events) == 2
    assert chart.on_datum_click == events.append
    restored = chart.get_time_series("point")
    target = _buttons(restored)[0]
    assert _hit(chart, restored, target).datum.value == 7


def test_listener_reassignment_same_bound_method_and_hidden_delivery():
    context = dcg.Context()
    events = []
    chart = _chart(context, on_datum_click=events.append)
    series = _point(chart, tooltip=False)
    dispatcher = chart._datum_clicks
    target = _buttons(series)[0]
    key, registration = dispatcher._registration(series)
    event = _hit(chart, series, target)
    token = dispatcher.listener_generation
    chart.on_datum_click = events.append
    assert dispatcher.listener_generation == token
    series.show = False
    dispatcher._deliver(event, series, target, key, registration, token, dispatcher.generation, 0)
    assert not events
    series.show = True
    dispatcher._deliver(event, series, target, key, registration, token, dispatcher.generation, 0)
    assert events == [event]


def test_collapse_and_stream_rebuilds_reject_pending_hits():
    chart = _chart(dcg.Context())
    chart.set_data(dates=[100, 200, 86_500], opens=[1, 2, 3], highs=[3, 4, 5],
                   lows=[0, 1, 2], closes=[2, 3, 4])
    series = _point(chart, dates=[100, 200, 86_500], values=[2, 3, 4], tooltip=False)
    chart.on_datum_click = lambda event: None
    chart.collapse_time_chart(debug=False)
    target = _buttons(series)[-1]
    assert _hit(chart, series, target).source_timestamp == 86_500
    assert _hit(chart, series, target).plot_x != 86_500
    chart.restore_time_chart()
    assert _hit(chart, series, _buttons(series)[-1]).plot_x == 86_500
    dispatcher = chart._datum_clicks
    target = _buttons(series)[-1]
    key, registration = dispatcher._registration(series)
    event = _hit(chart, series, target)
    chart.update_last_sample("point", value=5)
    dispatcher._deliver(event, series, target, key, registration,
                        dispatcher.listener_generation, dispatcher.generation, 0)
    assert target not in series._datum_targets
    chart.append_sample("point", timestamp=130_000, value=6)
    assert _hit(chart, series, _buttons(series)[-1]).index == 3


class Rendered:
    def __init__(self, *, tooltip=False):
        self.context = dcg.Context()
        self.context.viewport.initialize(visible=False, width=800, height=650)
        self.events = []
        with dcg.Window(self.context, primary=True):
            self.chart = _chart(self.context, width=750, height=550, on_datum_click=self.events.append)
        self.series = _point(self.chart, dates=[10, 20, 30], values=[2, 3, 4],
                             markers=False, tooltip=tooltip)
        self.mouse = (400, 220)
        for _ in range(5):
            self.draw()

    def draw(self):
        self.context.inject_mouse_pos(*self.mouse)
        self.context.viewport.render_frame()
        self.context.queue.submit(lambda: None).result(timeout=3)

    def position(self, target):
        x, y = target.state.pos_to_viewport
        width, height = target.state.rect_size
        return x + width / 2, y + height / 2

    def move(self, position):
        self.mouse = position
        self.draw()
        self.draw()

    def click(self, position, button=dcg.MouseButton.LEFT):
        self.move(position)
        self.context.inject_mouse_down(button)
        self.draw()
        self.context.inject_mouse_up(button)
        self.draw()
        self.draw()


@pytest.mark.parametrize("tooltip", [False, True])
def test_rendered_completed_click_and_passive_tooltip(tooltip):
    ui = Rendered(tooltip=tooltip)
    target = _buttons(ui.series)[1]
    position = ui.position(target)
    ui.move(position)
    assert target.state.hovered
    assert (ui.series._active_tooltip is not None) is tooltip
    ui.click(position)
    assert ui.events == [DatumClickEvent("point", 1, 20.0, 20.0, PointDatum(3.0))]
    ui.click(position, dcg.MouseButton.RIGHT)
    assert len(ui.events) == 1
    assert ui.chart._context_menu_items["collapse"].state.visible


def test_rendered_release_outside_drag_out_and_back_and_overlap():
    ui = Rendered()
    target = _buttons(ui.series)[1]
    position = ui.position(target)
    ui.move(position)
    ui.context.inject_mouse_down(dcg.MouseButton.LEFT)
    ui.draw()
    ui.move((position[0] + 100, position[1] + 100))
    ui.context.inject_mouse_up(dcg.MouseButton.LEFT)
    ui.draw()
    assert not ui.events
    ui.move(position)
    ui.context.inject_mouse_down(dcg.MouseButton.LEFT)
    ui.draw()
    ui.move((position[0] + 30, position[1] + 30))
    ui.move(position)
    ui.context.inject_mouse_up(dcg.MouseButton.LEFT)
    ui.draw()
    assert not ui.events
    with ui.chart:
        overlap = PlotEconometricSeries(ui.context, dates=[20], values=[3], tooltip=False)
    ui.chart.register_time_series("overlap", overlap)
    for _ in range(4):
        ui.draw()
    ui.click(ui.position(_buttons(overlap)[0]))
    assert ui.events == [DatumClickEvent("overlap", 0, 20.0, 20.0, PointDatum(3.0))]


def test_rendered_secondary_axis_clipped_hidden_and_pan_zoom():
    ui = Rendered()
    ui.chart.Y3.enabled = True
    ui.chart.unregister_time_series("point")
    ui.series.delete_item()
    ui.series = _point(ui.chart, dates=[10, 20, 30], values=[20, 30, 40],
                       tooltip=False, y_axis=dcg.Axis.Y3)
    ui.chart.Y3.fit()
    for _ in range(5):
        ui.draw()
    target = _buttons(ui.series)[1]
    ui.click(ui.position(target))
    assert ui.events[-1] == DatumClickEvent("point", 1, 20.0, 20.0, PointDatum(30.0))

    ui.series.show = False
    ui.draw()
    ui.click(ui.position(target))
    assert len(ui.events) == 1
    ui.series.show = True
    ui.draw()
    ui.chart.X1.min, ui.chart.X1.max = 18, 22
    for _ in range(4):
        ui.draw()
    position = ui.chart.state.content_pos
    ui.click((position[0] + 8, position[1] + 100))
    assert len(ui.events) == 1
    ui.chart.X1.fit()
    for _ in range(4):
        ui.draw()
    position = ui.position(_buttons(ui.series)[1])
    before_pan = ui.chart.X1.min
    ui.move((position[0], position[1] + 100))
    ui.context.inject_mouse_down(dcg.MouseButton.LEFT)
    ui.draw()
    ui.move((position[0] + 80, position[1] + 100))
    ui.context.inject_mouse_up(dcg.MouseButton.LEFT)
    ui.draw()
    assert len(ui.events) == 1
    assert ui.chart.pan_button == dcg.MouseButton.LEFT
    assert not ui.chart.no_inputs
    assert ui.chart.X1.min < before_pan
    before = ui.chart.X1.max - ui.chart.X1.min
    ui.move((400, 300))
    ui.context.inject_mouse_wheel(0, 1)
    ui.draw()
    assert ui.chart.X1.max - ui.chart.X1.min != before


def test_rendered_legend_hidden_target_and_tool_ownership():
    ui = Rendered()
    target = _buttons(ui.series)[1]
    position = ui.position(target)
    plot_pos = ui.chart.state.content_pos
    found = False
    legend_position = None
    for y in range(int(plot_pos[1] + 3), int(plot_pos[1] + 65), 8):
        for x in range(int(plot_pos[0] + 3), int(plot_pos[0] + 170), 10):
            ui.move((x, y))
            if ui.series.legend_state.hovered:
                legend_position = (x, y)
                ui.click((x, y))
                found = True
                break
        if found:
            break
    assert found
    ui.draw()
    ui.click(position)
    assert not ui.events
    ui.click(legend_position)
    ui.draw()
    ui.click(position)
    assert ui.events == [DatumClickEvent("point", 1, 20.0, 20.0, PointDatum(3.0))]


def test_rendered_tool_gesture_over_candle_does_not_report_a_datum():
    ui = Rendered()
    _candles(ui.chart)
    box = ui.chart.add_box()
    ui.chart.X1.fit()
    ui.chart.Y1.fit()
    for _ in range(5):
        ui.draw()
    target = box._body_button
    position = ui.position(target)
    ui.click(position)
    assert not ui.events
