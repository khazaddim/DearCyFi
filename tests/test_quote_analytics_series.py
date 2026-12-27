import math
import sys
from copy import deepcopy
from pathlib import Path

import dearcygui as dcg
import numpy as np
import pytest

from dearcyfi import (AnalyticsConvention, AnalyticsTrace, ChartPersistenceError, DearCyFi,
                      PlotAnalyticsSeries, PlotQuoteSeries, QuoteDatum)


def _chart(**kwargs):
    return DearCyFi(dcg.Context(), prewarm=False, collapsed_time_cursor_tag=False, **kwargs)


def _quote(chart, **kwargs):
    item = PlotQuoteSeries(chart.context, parent=chart, dates=[10, 20, 20], bids=[2, 0, 3],
                           asks=[4, np.nan, 2], bid_sizes=[1, 2, 3], ask_sizes=[1, 0, 1], **kwargs)
    chart.register_time_series("quote", item)
    return item


def _analytics(chart, **kwargs):
    convention = AnalyticsConvention("IV", "%")
    item = PlotAnalyticsSeries(chart.context, parent=chart, dates=[10, 20, 30], values=[20, 25, 30],
                               convention=convention, trace=AnalyticsTrace("calculated"),
                               reference_dates=[5, 35, 30], reference_values=[19, 24, 29],
                               reference_convention=convention, reference_trace=AnalyticsTrace("reported"),
                               profiles=[[(18, 1), (20, 3), (22, 1)], None, [(28, 1), (30, 1)]],
                               quantiles=[(18.5, 19, 20, 21, 21.5), None, (28.5, 29, 29.5, 29.8, 29.9)],
                               **kwargs)
    chart.register_time_series("analytics", item)
    return item


def test_quote_weighted_midpoint_quality_and_atomic_replacement():
    chart = _chart()
    quote = _quote(chart, tooltip=False)
    np.testing.assert_equal(quote.midpoints, [3, np.nan, np.nan])
    np.testing.assert_equal(quote.weighted_midpoints, [3, np.nan, np.nan])
    quote.update_all(dates=[1, 2, 3, 4], bids=[2, 2, 2, 2], asks=[4, 4, 4, 4],
                     bid_sizes=[3, 1, 0, 0], ask_sizes=[1, 3, 3, 0])
    np.testing.assert_equal(quote.weighted_midpoints, [3.5, 2.5, 2, np.nan])
    targets = list(quote.children)
    with pytest.raises(ValueError, match="same length"):
        quote.update_all(dates=[1], bids=[2], asks=[4], bid_sizes=[1, 2])
    assert quote.children == targets
    assert quote._datum(0) == QuoteDatum(2, 4, 3)
    quote.update_all(dates=[1], bids=[0], asks=[np.nan])
    assert quote._datum(0) == QuoteDatum(0, None, None)


def test_quote_and_analytics_snapshot_and_elapsed_policy():
    chart = _chart()
    quote = _quote(chart, show_details=True, glyph_weight=.45, quote_label_gap=30)
    analytics = _analytics(chart, show_details=True, show_quantiles=True, show_violins=True)
    chart.set_candle_layer("other", dates=[10, 20], opens=[1, 2], highs=[3, 4], lows=[0, 1],
                           closes=[2, 3], volume=[0, np.nan])
    document = chart.capture_chart_state()
    assert [row["kind"] for row in document["series"]] == ["quote", "analytics", "candle-layer"]
    assert document["series"][1]["data"]["profiles"][0] == [[18.0, 1.0], [20.0, 3.0], [22.0, 1.0]]
    chart.restore_chart_state(document)
    assert chart.get_time_series("quote").weighted_midpoints[0] == 3
    assert chart.get_time_series("analytics")._profiles[0] == ((18, 1), (20, 3), (22, 1))
    assert chart.get_time_series("other").raw_volumes[0] == 0
    assert math.isnan(chart.get_time_series("other").raw_volumes[1])
    with pytest.raises(ValueError, match="collides"):
        chart.set_candle_layer("quote", dates=[], opens=[], highs=[], lows=[], closes=[])
    with pytest.raises(ValueError, match="reserved|cannot"):
        chart.set_candle_layer("candles", dates=[], opens=[], highs=[], lows=[], closes=[])
    elapsed = _chart(allow_time_collapse=False)
    elapsed.set_data(dates=[10, 20, 100], opens=[1, 2, 3], highs=[2, 3, 4], lows=[0, 1, 2], closes=[1, 2, 3])
    elapsed.collapse_time_chart(debug=False)
    assert not elapsed.time_is_collapsed
    assert not elapsed._context_menu_items["collapse"].enabled
    source = _chart()
    source.set_data(dates=[10, 20, 100], opens=[1, 2, 3], highs=[2, 3, 4],
                    lows=[0, 1, 2], closes=[1, 2, 3])
    source.collapse_time_chart(debug=False)
    with pytest.raises(ChartPersistenceError, match="elapsed-time"):
        elapsed.restore_chart_state(source.capture_chart_state())
    invalid = deepcopy(document)
    invalid["series"][0]["data"]["bid_sizes"] = [1]
    with pytest.raises(ChartPersistenceError, match="bid_sizes"):
        chart.restore_chart_state(invalid)
    assert chart.get_time_series("quote").bids[0] == 2


def test_native_annotations_cache_and_visibility_without_polling():
    chart = _chart()
    quote = _quote(chart, show_details=True)
    analytics = _analytics(chart, show_details=True, show_quantiles=True)
    layer = quote.annotation_layer
    items = list(quote._annotations.items)
    assert layer.ignore_fit and layer.no_legend
    assert isinstance(layer.children[0], dcg.DrawingClip)
    point_clip = layer.children[0].children[0]
    assert point_clip.clip_rendering is False
    scale = point_clip.children[0]
    assert scale.no_parent_scaling and scale.no_global_scaling
    assert isinstance(scale.children[-1], dcg.DrawText)
    quote.set_plot_dates([10, 20, 20])
    assert quote._annotations.items == items
    quote.show = False
    assert not layer.show
    quote.show = True
    assert layer.show
    quote._legend_clicked()
    assert not layer.show
    quote.update_all(dates=[10], bids=[2], asks=[4], label="renamed")
    assert quote.annotation_layer is not None and not quote.annotation_layer.show
    assert analytics.annotation_layer.axes == analytics.axes


def test_analytics_references_uncertainty_and_invalid_replacement():
    chart = _chart()
    series = _analytics(chart, show_quantiles=True, show_violins=True)
    assert series.reference_plot_dates.tolist() == [5, 35, 30]
    assert series._can_pair(0) and series._can_pair(1) and series._can_pair(2)
    assert series._normalized_profiles[0][1][1] == .375
    assert series._density_peak == .5
    children = list(series.children)
    with pytest.raises(ValueError, match="ordered"):
        series.update_all(dates=[1], values=[2], quantiles=[(5, 4, 3, 2, 1)])
    assert series.children == children
    series.update_all(dates=[1], values=[2])
    assert series.reference_dates is None
    assert series._profiles is None


def test_fixture_reproducibility_and_row_ids():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quote_fixture import build_fixture, request
    first = build_fixture(request(seed=42, scenario="Dense/equal-time"))
    second = build_fixture(request(seed=42, scenario="Dense/equal-time"))
    assert first == second
    assert len(first.row_ids["option"]) == 6
    assert len({row.id for row in first.records}) == len(first.records)
    assert [row.event for row in first.records if row.kind == "quote"][:2] == [0, 0]


def test_quote_controls_secondary_window_reopens_with_same_state():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=1000, height=750)
    with dcg.Window(context, primary=True):
        workspace = QuotesWorkspace(context, controls_window=True)
    controls = workspace.controls_window
    assert controls.context is not context
    assert not controls.shown and not controls.initialized
    assert workspace.scenario.context is controls.context
    workspace._open_controls()
    controls.render()
    assert controls.shown and controls.initialized
    workspace.metric_control.value = "IV"
    controls.hide()
    controls.render()
    assert not controls.shown and controls.initialized
    workspace._open_controls()
    controls.render()
    assert controls.shown and controls.initialized
    assert workspace.metric_control.value == "IV"
    workspace.close_controls()
    assert not controls.initialized


def test_rendered_quote_legend_hides_native_annotation_layer():
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=800, height=650)
    with dcg.Window(context, primary=True):
        chart = DearCyFi(context, prewarm=False, width=750, height=550, collapsed_time_cursor_tag=False)
    quote = _quote(chart, show_details=True)
    mouse = (400, 220)

    def draw():
        context.inject_mouse_pos(*mouse)
        context.viewport.render_frame()
        context.queue.submit(lambda: None).result(timeout=3)

    def click(position):
        nonlocal mouse
        mouse = position
        draw(); draw()
        context.inject_mouse_down(dcg.MouseButton.LEFT)
        draw()
        context.inject_mouse_up(dcg.MouseButton.LEFT)
        draw(); draw()

    for _ in range(5):
        draw()
    plot_pos = chart.state.content_pos
    position = None
    for y in range(int(plot_pos[1] + 3), int(plot_pos[1] + 65), 8):
        for x in range(int(plot_pos[0] + 3), int(plot_pos[0] + 170), 10):
            mouse = (x, y)
            draw()
            if quote.legend_state.hovered:
                position = (x, y)
                break
        if position:
            break
    assert position is not None
    click(position)
    assert not quote.annotation_layer.show
    click(position)
    assert quote.annotation_layer.show
