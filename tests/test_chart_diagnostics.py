import dearcygui as dcg
import numpy as np
import pytest

from dearcyfi import DearCyFi
from dearcyfi.PyTimeLocator import locator_time3


def _chart(context=None, **kwargs):
    return DearCyFi(context or dcg.Context(), prewarm=False, collapsed_time_cursor_tag=False, **kwargs)


def _axis_settings(axis):
    return (axis.enabled, axis.label, axis.min, axis.max, axis.scale, axis.invert,
            axis.lock_min, axis.lock_max, axis.constraint_min, axis.constraint_max,
            axis.no_tick_labels, axis.no_tick_marks, axis.no_gridlines, axis.no_label,
            axis.no_side_switch, axis.no_highlight, axis.no_menus)


def _fake_labels(chart, monkeypatch):
    monkeypatch.setattr(locator_time3.TimeAxisLocator, "__call__", lambda *_:
                        [locator_time3.Tick(x, 0, False, True, "AB") for x in (10, 18, 26)])
    chart._time_locator.measure_text_width_px = lambda _label: 200


def _resize(chart, x=(0, 40, 0.05), y=(10, 30, 0.05)):
    chart.axes_resize_callback(None, None, [x, y])


def _digital(chart):
    return chart._diag_extents_series, chart._diag_overlaps_series, chart._diag_date_context_series


def test_diagnostics_are_lazy_passive_y1_and_do_not_reserve_secondary_axes(monkeypatch):
    chart = _chart()
    chart.Y2.enabled = True
    chart.Y2.label = "Greeks"
    chart.Y2.min, chart.Y2.max = -5, 5
    chart.Y2.no_menus = True
    chart.Y3.enabled = False
    chart.Y3.label = "Econometrics"
    chart.Y3.min, chart.Y3.max = 100, 200
    chart.Y3.lock_max = True
    original = [_axis_settings(chart.Y2), _axis_settings(chart.Y3)]
    assert _digital(chart) == (None, None, None)
    _fake_labels(chart, monkeypatch)
    chart.Y1.min, chart.Y1.max = 10, 30
    chart.label_overlap_debug = True
    chart.date_context_debug = True
    _resize(chart)
    for series in _digital(chart):
        assert isinstance(series, dcg.PlotDigital)
        assert series.axes == (dcg.Axis.X1, dcg.Axis.Y1)
        assert series.ignore_fit and series.no_legend
        assert not series.children
        assert series.show
    assert list(chart._diag_extents_series.Y) == [1, 0, 1, 0, 1, 0]
    assert list(chart._diag_overlaps_series.Y) == [1, 0, 1, 0]
    assert list(chart._diag_date_context_series.Y) == [0.65, 0, 0.65, 0]
    assert list(chart._diag_extents_series.X) == [5, 15, 13, 23, 21, 31]
    assert list(chart._diag_overlaps_series.X) == [13, 15, 21, 23]
    assert (chart.Y1.min, chart.Y1.max) == (10, 30)
    assert [_axis_settings(chart.Y2), _axis_settings(chart.Y3)] == original

    chart.label_overlap_debug = chart.date_context_debug = False
    assert all(not series.show and not len(series.X) for series in _digital(chart))
    assert [_axis_settings(chart.Y2), _axis_settings(chart.Y3)] == original


def test_diagnostics_omit_uninitialized_disabled_and_invalid_y1_without_inventing_bounds(monkeypatch):
    chart = _chart()
    _fake_labels(chart, monkeypatch)
    chart.label_overlap_debug = True
    _resize(chart, y=(0, 1, 0))
    assert (chart.Y1.min, chart.Y1.max) == (0, 1)
    assert not len(chart._diag_extents_series.X)
    chart.Y1.min, chart.Y1.max = 10, 30
    _resize(chart)
    assert len(chart._diag_extents_series.X) == 6
    chart.Y1.enabled = False
    _resize(chart)
    assert not len(chart._diag_extents_series.X)
    assert (chart.Y1.min, chart.Y1.max) == (10, 30)
    chart.Y1.enabled = True
    chart.Y1.scale = dcg.AxisScale.LOG10
    chart.Y1.min, chart.Y1.max = -5, 20
    _resize(chart)
    assert not len(chart._diag_extents_series.X)
    chart.Y1.min, chart.Y1.max = 1, 100
    _resize(chart)
    assert len(chart._diag_extents_series.X) == 6
    chart.Y1.min, chart.Y1.max = float("nan"), 20
    _resize(chart)
    assert not len(chart._diag_extents_series.X)


def test_major_only_labels_are_excluded_but_merged_minor_labels_keep_their_width(monkeypatch):
    chart = _chart()
    monkeypatch.setattr(locator_time3.TimeAxisLocator, "__call__", lambda *_: [
        locator_time3.Tick(10, 1, True, True, "major only"),
        locator_time3.Tick(18, 1, True, True, "major at merged"),
        locator_time3.Tick(18, 0, False, True, "minor"),
        locator_time3.Tick(26, 0, False, True, "minor"),
    ])
    chart._time_locator.measure_text_width_px = lambda text: len(text) * 10
    chart.Y1.min, chart.Y1.max = 10, 30
    chart.label_overlap_debug = True
    _resize(chart, x=(0, 40, 1))
    assert list(chart._diag_extents_series.X) == [-7, 43, 1, 51]
    assert list(chart._diag_overlaps_series.X) == [1, 43]


class Rendered:
    def __init__(self, monkeypatch):
        self.context = dcg.Context()
        self.context.viewport.initialize(visible=False, width=800, height=650, always_submit_to_gpu=True)
        self.context.viewport.wait_for_input = False
        self.context.viewport.retrieve_framebuffer = True
        with dcg.Window(self.context, primary=True):
            self.chart = _chart(self.context, width=750, height=550, no_mouse_pos=True)
        _fake_labels(self.chart, monkeypatch)
        self.chart._apply_date_context_label_repair = lambda *args, **kwargs: [20]
        self.chart.X1.no_initial_fit = self.chart.Y1.no_initial_fit = True
        self.chart.X1.min, self.chart.X1.max = 0, 40
        self.chart.Y1.min, self.chart.Y1.max = 10, 30
        self.mouse = (790, 640)
        self.draw(5)

    def draw(self, count=1):
        for _ in range(count):
            self.context.inject_mouse_pos(*self.mouse)
            self.context.viewport.wake(full_refresh=True)
            self.context.viewport.render_frame()
            self.context.queue.submit(lambda: None).result(timeout=3)

    def pixels(self):
        self.draw(2)
        return np.asarray(self.context.viewport.framebuffer.read())[::-1].copy()

    def region(self):
        x, y = self.chart.state.content_pos
        width, height = self.chart.state.content_region_avail
        return int(x), int(y), int(width), int(height)


def _flag_box(before, after, ui):
    x, y, width, height = ui.region()
    changed = np.any(before[y + 2:y + height, x + 2:x + width - 2] !=
                     after[y + 2:y + height, x + 2:x + width - 2], axis=2)
    rows, cols = np.nonzero(changed)
    assert len(rows)
    return int(cols.min()) + 2, int(rows.min()) + 2, int(cols.max()) + 2, int(rows.max()) + 2


def test_rendered_flags_are_compact_distinct_bottom_traces(monkeypatch):
    ui = Rendered(monkeypatch)
    chart = ui.chart
    baseline = ui.pixels()
    chart.label_overlap_debug = True
    ui.draw(4)
    extent = ui.pixels()
    _, top, _, bottom = _flag_box(baseline, extent, ui)
    _, _, _, height = ui.region()
    assert height - 28 <= top <= height - 16 and bottom >= height - 5
    style = chart._diag_styles["extents"]
    assert style.digital_bit_height == 8
    assert style.digital_bit_gap == 4
    assert style.line_weight == 1
    chart._diag_overlaps_series.show = False
    ui.draw(4)
    extent_only = ui.pixels()
    chart._diag_extents_series.show = False
    chart._diag_overlaps_series.show = True
    ui.draw(4)
    overlap = ui.pixels()
    chart._diag_extents_series.show = True
    ui.draw(4)
    combined = ui.pixels()
    x, y, width, _ = ui.region()
    overlap_x = x + int(width * 14 / 40)
    overlap_y = y + height - 16
    extent_y = y + height - 4
    assert not np.array_equal(baseline[overlap_y, overlap_x], combined[overlap_y, overlap_x])
    assert not np.array_equal(extent_only[overlap_y, overlap_x], combined[overlap_y, overlap_x])
    assert np.array_equal(baseline[overlap_y, overlap_x], overlap[overlap_y, overlap_x])
    assert not np.array_equal(baseline[extent_y, overlap_x], extent_only[extent_y, overlap_x])
    assert not np.array_equal(baseline[extent_y, overlap_x], overlap[extent_y, overlap_x])
    assert np.array_equal(baseline[y + height // 2, overlap_x], combined[y + height // 2, overlap_x])
    assert dcg.color_as_ints(chart._diag_extents_series.theme.children[0].fill) == (100, 255, 180, 80)
    assert dcg.color_as_ints(chart._diag_overlaps_series.theme.children[0].fill) == (255, 60, 60, 160)
    assert dcg.color_as_ints(chart._diag_date_context_series.theme.children[0].fill) == (255, 190, 40, 180)
    chart.date_context_debug = True
    ui.draw(4)
    all_flags = ui.pixels()
    pulse_x = x + int(width * 20 / 40)
    pulse_y = y + height - 28
    assert not np.array_equal(combined[pulse_y, pulse_x], all_flags[pulse_y, pulse_x])
    assert np.array_equal(baseline[y + height // 2, pulse_x], all_flags[y + height // 2, pulse_x])
    assert chart._diag_styles["date_context"].digital_bit_gap == -32
    chart.date_context_debug = False
    chart.label_overlap_debug = False
    ui.draw(4)
    assert np.array_equal(ui.pixels(), baseline)

    chart.date_context_debug = True
    ui.draw(4)
    pulse = ui.pixels()
    _, top, _, bottom = _flag_box(baseline, pulse, ui)
    assert bottom >= height - 5
    assert 3 <= bottom - top <= 8
    assert chart._diag_styles["date_context"].digital_bit_height == 8
    chart.Y1.min, chart.Y1.max = 100, 200
    ui.draw(4)
    chart.date_context_debug = False
    ui.draw(4)
    moved_baseline = ui.pixels()
    chart.date_context_debug = True
    ui.draw(4)
    _, moved_top, _, moved_bottom = _flag_box(moved_baseline, ui.pixels(), ui)
    assert (moved_top, moved_bottom) == (top, bottom)
    chart.Y1.scale = dcg.AxisScale.LOG10
    chart.Y1.min, chart.Y1.max = 1, 1000
    ui.draw(4)
    chart.Y1.invert = True
    ui.draw(4)
    assert chart._diag_styles["date_context"].digital_bit_height == 0
    assert chart._diag_styles["date_context"].digital_bit_gap == 0
    assert chart._diag_layer.show and chart._diag_layer.ignore_fit and chart._diag_layer.no_legend
    chart.date_context_debug = False
    ui.draw(4)
    inverted_baseline = ui.pixels()
    chart.date_context_debug = True
    ui.draw(4)
    _, top, _, bottom = _flag_box(inverted_baseline, ui.pixels(), ui)
    assert bottom >= height - 5
    assert 3 <= bottom - top <= 8
    chart.width, chart.height = 650, 450
    ui.draw(5)
    _, _, _, resized_height = ui.region()
    assert resized_height < height
    assert chart._diag_styles["date_context"].digital_bit_height == 0
    assert chart._diag_layer.children[0].pmin[1] == 1000
    assert chart._diag_layer.children[0].pmax[1] == pytest.approx(10 ** (3 - (8 * 0.65 / resized_height) * 3))


def test_rendered_fit_exclusion_click_through_and_snapshot_restore(monkeypatch):
    ui = Rendered(monkeypatch)
    chart = ui.chart
    line = dcg.PlotLine(ui.context, parent=chart, X=[10, 18, 26], Y=[12, 15, 20], label="price")
    chart.Y1.fit()
    ui.draw(5)
    fitted = (chart.Y1.min, chart.Y1.max)
    chart.Y2.enabled = chart.Y3.enabled = True
    chart.Y2.label, chart.Y3.label = "Greeks", "Econometrics"
    chart.Y2.min, chart.Y2.max = -10, 10
    chart.Y3.min, chart.Y3.max = 50, 100
    axes = [_axis_settings(chart.Y2), _axis_settings(chart.Y3)]
    chart.label_overlap_debug = chart.date_context_debug = True
    ui.draw(4)
    chart.Y1.fit()
    ui.draw(4)
    assert (chart.Y1.min, chart.Y1.max) == pytest.approx(fitted)
    assert [_axis_settings(chart.Y2), _axis_settings(chart.Y3)] == axes
    assert chart.children.index(chart._diag_date_context_series) < chart.children.index(line)
    clicks = []
    chart.handlers += [dcg.MouseClickHandler(ui.context, button=dcg.MouseButton.LEFT,
                                            callback=lambda *_: clicks.append(True))]
    x, y, width, height = ui.region()
    ui.mouse = (x + width // 2, y + height // 2)
    ui.draw()
    ui.context.inject_mouse_down(dcg.MouseButton.LEFT)
    ui.draw()
    ui.context.inject_mouse_up(dcg.MouseButton.LEFT)
    ui.draw()
    assert clicks
    assert chart.capture_chart_state()["chart"]["axes"]["Y2"]["label"] == "Greeks"
    assert chart.capture_chart_state()["chart"]["axes"]["Y3"]["label"] == "Econometrics"
    assert chart.capture_chart_state()["series"] == []
    chart.label_overlap_debug = chart.date_context_debug = False
    ui.draw(3)
    chart.Y1.fit()
    ui.draw(3)
    assert (chart.Y1.min, chart.Y1.max) == pytest.approx(fitted)
    chart.label_overlap_debug = chart.date_context_debug = True
    ui.draw(3)
    chart.restore_chart_state(chart.capture_chart_state())
    ui.draw(3)
    assert not chart.label_overlap_debug and not chart.date_context_debug
    assert chart._diag_extents_series is None
    assert [_axis_settings(chart.Y2), _axis_settings(chart.Y3)] == axes
    assert line.parent is chart


def test_failed_snapshot_publication_preserves_host_secondary_axes_with_diagnostics(monkeypatch):
    from dearcyfi import _chart_state

    chart = _chart()
    chart.Y2.enabled = True
    chart.Y2.label = "Greeks"
    chart.Y2.min, chart.Y2.max = -10, 10
    chart.Y2.lock_min = True
    chart.Y3.label = "Econometrics"
    chart.Y3.min, chart.Y3.max = 100, 200
    chart.Y3.no_menus = True
    original = [_axis_settings(chart.Y2), _axis_settings(chart.Y3)]
    chart.label_overlap_debug = True
    diagnostic = chart._diag_extents_series
    snapshot = chart.capture_chart_state()
    publish = _chart_state._publish_view

    def fail(target, stage, view):
        publish(target, stage, view)
        target.Y2.label = "failed publication"
        raise RuntimeError("publication failed")

    monkeypatch.setattr(_chart_state, "_publish_view", fail)
    with pytest.raises(RuntimeError, match="publication failed"):
        chart.restore_chart_state(snapshot)
    assert [_axis_settings(chart.Y2), _axis_settings(chart.Y3)] == original
    assert chart._diag_extents_series is diagnostic
    assert diagnostic.parent is chart


def test_rendered_empty_y1_fitting_is_unchanged_by_diagnostics(monkeypatch):
    ui = Rendered(monkeypatch)
    chart = ui.chart
    chart.Y1.no_initial_fit = False
    chart.Y1.fit()
    ui.draw(5)
    fitted = (chart.Y1.min, chart.Y1.max)
    chart.label_overlap_debug = chart.date_context_debug = True
    ui.draw(5)
    chart.Y1.fit()
    ui.draw(5)
    assert (chart.Y1.min, chart.Y1.max) == pytest.approx(fitted)
