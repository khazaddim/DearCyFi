import asyncio
import math
import sys
from copy import deepcopy
from pathlib import Path

import dearcygui as dcg
import numpy as np
import pytest

from dearcyfi import (AnalyticsConvention, AnalyticsTrace, ChartPersistenceError, DearCyFi,
                      GreekCandle, PlotAnalyticsSeries, PlotQuoteSeries, QuoteDatum)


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


def test_quote_workspace_keeps_original_coordinates_without_a_timing_selector():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quote_fixture import REFERENCE_TIMES, TIMES
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)
    assert not hasattr(workspace, "basis") and not hasattr(workspace, "_change_basis")
    assert "original events" in workspace.status.value
    assert "Selected-pair difference" in workspace.plots["difference"].Y1.label
    for name in ("quote", "spot", "analytics", "difference"):
        np.testing.assert_equal(workspace.series[name].plot_dates, TIMES)
        np.testing.assert_equal(workspace.series[name].source_dates, TIMES)
    np.testing.assert_equal(workspace.series["analytics"].reference_plot_dates, REFERENCE_TIMES)
    np.testing.assert_equal(workspace.series["reference"].plot_dates, REFERENCE_TIMES)
    np.testing.assert_equal(workspace.plots["underlying"].get_time_series("candle").source_dates, TIMES)
    pin = workspace.batch.row_ids["estimate"][2]
    workspace.pin = pin
    workspace._show_pin()
    workspace.metric_control.value = "IV"
    workspace._change_metric()
    for name in ("quote", "spot", "analytics", "difference"):
        np.testing.assert_equal(workspace.series[name].plot_dates, TIMES)
    np.testing.assert_equal(workspace.series["reference"].plot_dates, REFERENCE_TIMES)
    assert workspace.pin == pin
    assert "Broker valuation time: unknown" in workspace.record_text.value
    workspace._restored(workspace.plots["metric"])
    assert workspace.pin == pin
    assert "matching fixture order/identity" in workspace.status.value


def test_quote_workspace_preserves_missing_event_and_separate_estimate_and_reference_times():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)
    workspace.scenario.value = "Asynchronous receipts/revisions"
    workspace._reload()
    for name in ("quote", "spot"):
        assert math.isnan(workspace.series[name].plot_dates[2])
        assert math.isnan(workspace.series[name].source_dates[2])
    for name in ("analytics", "difference"):
        assert workspace.series[name].plot_dates[2] == 25
        assert workspace.series[name].source_dates[2] == 25
    assert workspace.series["reference"].plot_dates[2] == 25
    assert workspace.series["reference"].plot_dates[3] == 44
    assert workspace.series["analytics"].reference_plot_dates[3] == 44
    assert workspace.plots["underlying"].get_time_series("candle").source_dates[2] == 25
    assert math.isnan(workspace.series["analytics"].values[3])
    assert math.isnan(workspace.series["difference"].values[3])
    record = next(row for row in workspace.batch.records if row.id == workspace.batch.row_ids["option"][2])
    assert record.event is None and record.receipt == 27
    workspace.pin = record.id
    workspace._show_pin()
    assert "Event: None | Receipt: 27" in workspace.record_text.value
    assert "event absent; receipt is separate" in workspace.record_text.value
    assert "Broker valuation time: unknown" in workspace.record_text.value
    assert not workspace.highlights["price"].children
    for chart in workspace.plots.values():
        workspace._restored(chart)
    assert workspace.pin == record.id
    assert "matching fixture order/identity" in workspace.status.value
    workspace.profile.value = "empty window"
    workspace._reload()
    assert all(math.isnan(value) for value in workspace.series["difference"].values)
    workspace._restored(workspace.plots["difference"])
    assert "matching fixture order/identity" in workspace.status.value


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


def _greek_rows():
    return [GreekCandle(8, 18, -.18, -.22, -.16, -.19, -.20,
                        450, 451, 449, 450.2, 450.1, "underlying midpoint",
                        "synthetic candle", "hypothetical"),
            GreekCandle(18, 28, -.18, None, -.15, -.18),
            GreekCandle(28, 38, -.17, -.19, -.15, -.17, -.17)]


def test_greek_candle_roles_midpoint_missing_and_independent_modes():
    chart = _chart()
    series = _analytics(chart, greek_candles=_greek_rows(), show_greek_candles=True,
                        show_quantiles=True, show_violins=True, show_details=True,
                        greek_candle_width_seconds=4, greek_candle_midpoint_radius=7)
    assert series.greek_candles[0].high < series.greek_candles[0].low
    assert series.greek_candles[1].high is None and series.greek_candles[1].midpoint is None
    def primitives(kind):
        return [child for child in series.children if isinstance(child, kind)]
    def polygons():
        return [child for child in series.children if isinstance(child, dcg.DrawingScale)
                for child in child.children if isinstance(child, dcg.DrawPolygon)]
    assert any(line.p1 == (10, -.22) and line.p2 == (10, -.16) for line in primitives(dcg.DrawLine))
    assert any(rect.pmin == (8, -.18) and rect.pmax == (12, -.19) for rect in primitives(dcg.DrawRect))
    assert any(line.p1 == (28, -.17) and line.p2 == (32, -.17) for line in primitives(dcg.DrawLine))
    assert any([tuple(point) for point in poly.points] == [(0, -7), (7, 0), (0, 7), (-7, 0)]
               for poly in polygons())
    assert len([item for item in series.annotation_layer.children[0].children
                if "Greek at underlying midpoint" in item.children[0].children[-1].text]) == 2
    assert any("underlying midpoint" in item.text and "450.1" in item.text
               for item in series._annotations.items)
    assert any("Greek at underlying high" in item.text and "-0.22" in item.text
               for item in series._annotations.items)
    assert not any("Q50" in item.text and "Greek" in item.text for item in series._annotations.items)
    before = list(series.children)
    with pytest.raises(ValueError, match="interval_end"):
        GreekCandle(20, 10, 1, 2, 0, 1)
    with pytest.raises(ValueError, match="high"):
        GreekCandle(8, 18, 1, float("inf"), 0, 1)
    for bad in ([None], [{"interval_start": 20, "interval_end": 10}, None, None]):
        with pytest.raises(ValueError, match="greek|aligned"):
            series.update_all(dates=[10, 20, 30], values=[-.2, -.2, -.2], greek_candles=bad)
        assert series.children == before
    series.configure_display(show_violins=False, show_quantiles=False)
    assert series._show_greek_candles and any(isinstance(child, dcg.DrawRect) for child in series.children)
    series.configure_display(show_greek_candles=False, show_quantiles=True)
    assert not any(isinstance(child, dcg.DrawRect) for child in series.children)
    assert series._show_quantiles


def test_greek_candles_are_hollow_gold_and_keep_independent_color_roles():
    chart = _chart()
    rows = [GreekCandle(8, 18, -.18, -.22, -.16, -.19),
            GreekCandle(18, 28, -.18, -.22, -.16, -.17),
            GreekCandle(28, 38, -.17, -.19, -.15, -.17)]
    series = _analytics(chart, greek_candles=rows, show_greek_candles=True,
                        show_quantiles=True, show_violins=True, markers=False,
                        greek_candle_width_seconds=10)

    def primitives(kind):
        return [child for child in series.children if isinstance(child, kind)]

    def rgba(value):
        return tuple(dcg.color_as_ints(value))

    gold = (245, 183, 99, 255)
    assert series._outer_spine_color == series._violin_outline_color[:3] + (255,)
    assert series._greek_candle_body_color == series._greek_candle_up_color == gold
    assert series._greek_candle_down_color == series._greek_candle_wick_color == gold
    assert series._greek_candle_midpoint_color == (245, 212, 114, 255)
    assert len(primitives(dcg.DrawRect)) == 2
    for rect in primitives(dcg.DrawRect):
        assert rgba(rect.color) == gold
        assert rgba(rect.fill)[3] == 0
    for line in primitives(dcg.DrawLine):
        if line.p1[0] == line.p2[0] == 10:
            assert rgba(line.color) == gold
    doji = next(line for line in primitives(dcg.DrawLine) if line.p1 == (25, -.17))
    assert doji.p2 == (35, -.17) and rgba(doji.color) == gold

    series.configure_display(greek_candle_up_color=(1, 2, 3, 70),
                             greek_candle_down_color=(4, 5, 6, 80),
                             greek_candle_body_color=(7, 8, 9, 90),
                             greek_candle_wick_color=(10, 11, 12, 100))
    assert [rgba(rect.color) for rect in primitives(dcg.DrawRect)] == [(4, 5, 6, 80), (1, 2, 3, 70)]
    assert all(rgba(rect.fill)[3] == 0 for rect in primitives(dcg.DrawRect))
    wick = next(line for line in primitives(dcg.DrawLine) if line.p1 == (10, -.22))
    assert rgba(wick.color) == (10, 11, 12, 100)
    doji = next(line for line in primitives(dcg.DrawLine) if line.p1 == (25, -.17))
    assert rgba(doji.color) == (7, 8, 9, 90)


def test_greek_candle_snapshot_projection_and_visibility():
    chart = _chart()
    series = _analytics(chart, greek_candles=_greek_rows(), show_greek_candles=True, show_details=True,
                        greek_candle_width_seconds=4, greek_candle_midpoint_color=(1, 2, 3, 0))
    chart.set_candle_layer("candle", dates=[0, 100], opens=[1, 2], highs=[3, 4], lows=[0, 1], closes=[2, 3])
    series.set_time_projection(lambda t: t * 2)
    series.set_plot_dates([20, 40, 60])
    assert series._greek_widths(20, 10, series.greek_candles[0]) == (16, 24)
    assert any(rect.pmin == (16, -.18) and rect.pmax == (24, -.19)
               for rect in series.children if isinstance(rect, dcg.DrawRect))
    series.show = False
    assert not series.annotation_layer.show
    document = chart.capture_chart_state()
    stored = document["series"][0]["data"]["greek_candles"]
    assert stored[0]["midpoint"] == -.2 and stored[1]["midpoint"] is None
    assert "source_id" not in stored[0] and "calculation_id" not in stored[0]
    chart.restore_chart_state(document)
    restored = chart.get_time_series("analytics")
    assert restored.greek_candles == tuple(_greek_rows())
    assert restored._greek_candle_width_seconds == 4 and restored._greek_candle_midpoint_color == (1, 2, 3, 0)
    assert restored.show and restored.annotation_layer.show
    assert restored._show_greek_candles
    for bad, field in (([None], "greek_candles"), ([dict(stored[0], interval_end=7), None, None], "interval_end"),
                       ([dict(stored[0], source_id="private"), None, None], "source_id")):
        invalid = deepcopy(document)
        invalid["series"][0]["data"]["greek_candles"] = bad
        with pytest.raises(ChartPersistenceError, match=field):
            chart.restore_chart_state(invalid)
        assert chart.get_time_series("analytics") is restored
    restored.restore_source_dates()
    assert restored.plot_dates.tolist() == [10, 20, 30]
    assert restored._greek_widths(10, 10, restored.greek_candles[0]) == (8, 12)


def test_greek_fixture_controls_and_playback_are_isolated():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quote_fixture import build_fixture, columns, request
    from data_widgets.quotes import QuotesWorkspace
    fixture = build_fixture(request(seed=42, scenario="Greek candle sensitivity"))
    assert fixture == build_fixture(request(seed=42, scenario="Greek candle sensitivity"))
    data = columns(fixture, "Delta")
    assert data["greek_candles"][0].midpoint == data["values"][0]
    assert data["greek_candles"][0].high < data["greek_candles"][0].low
    assert data["greek_candles"][1].high is None and data["greek_candles"][3].midpoint is None
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=1000, height=750)
    with dcg.Window(context, primary=True):
        workspace = QuotesWorkspace(context, controls_window=True)
    workspace._open_controls()
    workspace.controls_window.render()
    workspace.scenario.value = "Greek candle sensitivity"
    workspace._reload()
    old = workspace.batch
    pin = old.row_ids["estimate"][0]
    workspace.pin = pin
    limits = (workspace.plots["price"].X1.min, workspace.plots["price"].X1.max)
    for name in ("violins", "quantiles", "greek candles"):
        control = workspace.component_controls[name]
        control.value = not control.value
        workspace._component(control, None, control.value)
    assert workspace.batch is old and workspace.pin == pin
    assert (workspace.plots["price"].X1.min, workspace.plots["price"].X1.max) == limits
    assert workspace.series["analytics"]._show_greek_candles
    assert workspace.series["analytics"]._show_violins
    assert not workspace.series["analytics"]._show_quantiles
    assert workspace.series["difference"]._show_greek_candles is False
    workspace._reset()
    assert workspace.playback.boundary == 0
    workspace._step()
    assert workspace.playback.boundary == 1
    assert len(workspace.batch.row_ids["option"]) == 1
    workspace.dispose()


def test_fixture_scenarios_provenance_and_repeated_playback():
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples" / "DearCyFi_Demo"))
    from data_widgets.quote_fixture import SCENARIOS, build_fixture, columns, request
    from data_widgets.quotes import QuotesWorkspace
    for scenario in SCENARIOS:
        first = build_fixture(request(seed=42, scenario=scenario))
        assert first == build_fixture(request(seed=42, scenario=scenario))
        assert len(first.row_ids["option"]) == 6
    visual = columns(build_fixture(request(scenario="V2 visual")))
    assert visual["bid_sizes"][0] == visual["ask_sizes"][0]
    assert visual["bid_sizes"][1] != visual["ask_sizes"][1]
    assert visual["bid_sizes"][3] is None and visual["bid_sizes"][4] == 0
    assert visual["bid_sizes"][5] == visual["ask_sizes"][5] == 0
    assert visual["reference_dates"][0] < visual["times"][0] and visual["reference_dates"][-1] > visual["times"][-1]
    assert abs(visual["reference_dates"][4] - visual["times"][5]) < abs(visual["reference_dates"][4] - visual["times"][4])
    assert visual["values"][0] != visual["quantiles"][0][2]
    exact = build_fixture(request(scenario="Exact-input provenance"))
    assert any(row.id.endswith("closer-unused") for row in exact.records)
    async_fixture = build_fixture(request(scenario="Asynchronous receipts/revisions"))
    assert next(row for row in async_fixture.records if row.id == async_fixture.row_ids["candle"][3]).revision == 2
    assert any(row.id.endswith("revision:0") for row in async_fixture.records)
    assert columns(async_fixture)["values"][3] is None
    assert columns(build_fixture(request(profile="empty window")))["values"] == [None] * 6
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=1000, height=750)
    with dcg.Window(context, primary=True):
        workspace = QuotesWorkspace(context)
    async def playback():
        workspace._reset()
        workspace._play()
        first = workspace.task
        workspace._play()
        workspace._play()
        assert workspace.task is not first and workspace.playback.playing
        workspace._play()
        assert not workspace.playback.playing and workspace.task is None
        await asyncio.sleep(0)
    asyncio.run(playback())
    workspace.dispose()


def test_greek_annotation_navigation_does_not_reformat_or_rebuild(monkeypatch):
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=800, height=650)
    with dcg.Window(context, primary=True):
        chart = DearCyFi(context, prewarm=False, width=750, height=550, collapsed_time_cursor_tag=False)
    calls = {"format": 0, "labels": 0}
    def format_time(value):
        calls["format"] += 1
        return f"{value:g}s"
    series = _analytics(chart, greek_candles=_greek_rows(), show_greek_candles=True, show_details=True,
                        time_formatter=format_time)
    old_labels = series._labels
    def labels():
        calls["labels"] += 1
        return old_labels()
    monkeypatch.setattr(series, "_labels", labels)
    layer, items = series.annotation_layer, list(series._annotations.items)
    calls.update(format=0, labels=0)
    def frame():
        context.inject_mouse_pos(400, 220)
        context.viewport.render_frame()
    for _ in range(3):
        frame()
    for limits in ((8, 12), (0, 80), (18, 22)):
        chart.X1.configure(min=limits[0], max=limits[1], no_initial_fit=True)
        for _ in range(3):
            frame()
    assert calls == {"format": 0, "labels": 0}
    assert series.annotation_layer is layer and series._annotations.items == items
    series.configure_display(show_greek_candles=False)
    assert not series._annotations.items or not any("Greek at" in item.text for item in series._annotations.items)
    assert series.annotation_layer is layer


def test_greek_analytics_hover_and_native_legend_share_lifecycle():
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=800, height=650)
    with dcg.Window(context, primary=True):
        chart = DearCyFi(context, prewarm=False, width=750, height=550, collapsed_time_cursor_tag=False)
    series = _analytics(chart, greek_candles=_greek_rows(), show_greek_candles=True, show_details=True)
    chart.X1.configure(min=5, max=15, no_initial_fit=True)
    chart.Y1.configure(min=18, max=22, no_initial_fit=True)
    def frame(mouse=None):
        if mouse is not None:
            context.inject_mouse_pos(*mouse)
        context.viewport.render_frame()
        context.queue.submit(lambda: None).result(timeout=3)
    for _ in range(5):
        frame()
    target = next(button for button, index in series._datum_targets.items() if index == 0)
    pos, size = target.state.pos_to_viewport, target.state.rect_size
    mouse = (pos[0] + size[0] / 2, pos[1] + size[1] / 2)
    for _ in range(3):
        frame(mouse)
    assert series._active_tooltip is not None
    series._legend_clicked()
    assert not series.annotation_layer.show and series._active_tooltip is None
    series.show = False
    series._legend_clicked()
    assert not series.annotation_layer.show
    series.show = True
    assert series.annotation_layer.show
