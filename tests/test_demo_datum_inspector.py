import importlib.util
import asyncio
from pathlib import Path
from types import SimpleNamespace

import dearcygui as dcg
import numpy as np

from dearcyfi import CandleDatum, DatumClickEvent, DearCyFi, PlotAnalyticsSeries, PlotQuoteSeries, PointDatum, QuoteDatum
from dearcyfi import AnalyticsConvention, AnalyticsTrace
from examples.DearCyFi_Demo.data_widgets import DataRequest
from examples.DearCyFi_Demo.data_widgets.toy_econometric import PROVIDER_ID


def _demo_module(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    spec = importlib.util.spec_from_file_location("dearcyfi_demo_datum_test", demo_dir / "DearCyFi_Demo.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.loop.close()
    return module


def _widget(context):
    from examples.DearCyFi_Demo.datum_inspector import DatumInspector
    return DatumInspector(context)


def test_inspector_initial_state_values_and_stale_display():
    widget = _widget(dcg.Context())
    assert "Click a candle" in widget.message.value
    assert not widget.identity_separator.show
    event = DatumClickEvent("candles", 2, 20.0, 30.0, CandleDatum(1.0, 4.0, 0.0, 3.0, None))
    widget.show_event(event, {"Symbol": "ABC", "Candle index": "row"})
    assert "Identity" in widget.identity.value and "Values" in widget.values.value
    assert "Record metadata" in widget.metadata.value
    assert widget.identity_separator.show and widget.values_separator.show
    assert "Series: candles" in widget.identity.value
    assert "Input index: 2" in widget.identity.value
    assert "1970-01-01" in widget.identity.value and "20.0" in widget.identity.value
    assert "Rendered X: 30.0" in widget.identity.value
    assert "Volume: absent" in widget.values.value
    assert "Symbol: ABC" in widget.metadata.value
    widget.clear("other", reason="irrelevant")
    assert not widget.stale
    widget.clear("candles", reason="replacement")
    assert widget.stale and "replacement" in widget.message.value
    widget.show_event(DatumClickEvent("point", 0, 20.0, 20.0, PointDatum(0.0)))
    assert not widget.stale and "Value: 0.0" in widget.values.value
    assert "absent" in widget.metadata.value
    widget.clear_all()
    assert widget.event is None and widget.identity.value == ""
    assert not widget.identity_separator.show and not widget.values_separator.show


def test_inspector_escapes_markdown_in_host_metadata():
    widget = _widget(dcg.Context())
    event = DatumClickEvent("quote", 0, 0.0, 0.0, QuoteDatum(2.0, 4.0, 3.0))
    widget.show_event(event, {"Notes": "*not emphasis*\n[not a link](test)"})
    assert r"\*not emphasis\* / \[not a link\](test)" in widget.metadata.value


def test_inspector_formats_quote_sides_and_missing_midpoint():
    widget = _widget(dcg.Context())
    widget.show_event(DatumClickEvent("option", 1, 0.0, 0.0, QuoteDatum(0.0, None, None)))
    assert "Bid: 0.0" in widget.values.value
    assert "Ask: absent" in widget.values.value
    assert "Midpoint: absent" in widget.values.value
    widget.show_event(DatumClickEvent("option", 2, 12.0, 12.0, QuoteDatum(2.0, 4.0, 3.0)))
    assert "Midpoint: 3.0" in widget.values.value


def test_quote_workspace_forwards_exact_fixture_record_to_host_inspector(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    inspector = _widget(context)
    calls = []
    with dcg.Window(context):
        workspace = QuotesWorkspace(context, on_datum_click=lambda event, record: (
            calls.append(record), inspector.show_event(event, {"Record ID": record.id})))
    for series_id, datum in (("option", QuoteDatum(2.1, 2.22, 2.16)),
                             ("estimate", PointDatum(-.183)), ("difference", PointDatum(-.003))):
        event = DatumClickEvent(series_id, 0, 0.0, 0.0, datum)
        workspace._datum(event)
        assert inspector.event is event
        assert workspace.pin == calls[-1].id
        assert f"Record ID: {calls[-1].id}" in inspector.metadata.value
    assert calls[-1].kind == "difference"


def test_quote_and_estimate_click_order_uses_exact_inputs_and_distinct_highlights(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)

    def click(key, index):
        chart = next(chart for chart in workspace.plots.values() if key in chart.time_series_ids)
        series = chart.get_time_series(key)
        target = next(button for button in series.children if isinstance(button, dcg.DrawInvisibleButton)
                      and button.user_data == index)
        event = series._datum_click_event(target, key)
        workspace._datum(event)

    def circles(pane):
        return [item for item in workspace.highlights[pane].children if isinstance(item, dcg.DrawCircle)]

    click("estimate", 2)
    assert workspace.pin.startswith("estimate:")
    assert len(circles("price")) == 1
    assert circles("price")[0].radius == -14
    assert circles("metric")[0].radius == -10
    click("option", 2)
    assert workspace.pin.startswith("option:")
    assert len(circles("price")) == 1
    assert circles("price")[0].radius == -10
    assert circles("price")[0].center[1] == 2.32
    assert circles("metric") == []
    click("estimate", 2)
    assert circles("price")[0].radius == -14
    assert circles("metric")[0].radius == -10


def test_quote_playback_reset_step_and_replay_handle_empty_candles(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)
    assert workspace.playback.boundary == 6 and not workspace.playback.playing
    candle = workspace.plots["underlying"].get_time_series("candle")
    workspace._reset()
    assert workspace.batch.boundary == 0 and not workspace.batch.records
    assert len(candle.source_dates) == 0 and not candle.children
    workspace._step()
    assert workspace.batch.boundary == 1 and len(candle.source_dates) == 1
    workspace._step()
    assert workspace.batch.boundary == 2 and len(candle.source_dates) == 2
    workspace._reset()
    workspace._step()
    assert workspace.batch.row_ids["option"][0] == "option:SPY 15 DTE put:2026:0"
    assert not workspace._building

    async def replay():
        workspace.playback.boundary = 6
        workspace._play()
        assert workspace.playback.playing and workspace.playback.boundary == 0
        assert workspace.batch.boundary == 0
        task = workspace.task
        workspace._play()
        assert not workspace.playback.playing
        workspace._play()
        assert workspace.playback.playing
        assert workspace.task is not task
        workspace.dispose()
        await asyncio.sleep(0)
        workspace.playback.boundary = 5
        workspace._reload()
        workspace._play()
        await asyncio.sleep(.6)
        assert workspace.playback.boundary == 6 and not workspace.playback.playing
        assert workspace.batch.boundary == 6
        workspace.dispose()
    asyncio.run(replay())


def test_quote_cursor_uses_handler_position_without_querying_mouse(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)
    chart = workspace.plots["price"]
    workspace._cursor(None, chart, (0, 0))
    assert all(not tag.show for tag in workspace.cursor_tags.values())


def test_quote_color_edit_callback_decodes_packed_rgba_and_preserves_pin(monkeypatch):
    demo_dir = Path(__file__).parents[1] / "examples" / "DearCyFi_Demo"
    monkeypatch.syspath_prepend(str(demo_dir))
    from data_widgets.quotes import QuotesWorkspace
    context = dcg.Context()
    with dcg.Window(context):
        workspace = QuotesWorkspace(context)
    workspace.pin = workspace.batch.row_ids["option"][2]
    workspace._show_pin()
    generation = workspace.generation
    limits = (workspace.plots["price"].X1.min, workspace.plots["price"].X1.max)
    for key, rgba in ((("quote", "bid_color"), (13, 225, 16, 255)),
                      (("analytics", "violin_fill_color"), (23, 45, 67, 0))):
        control = workspace.color_controls[key]
        packed = dcg.color_as_int(rgba)
        control.value = packed
        control.callback[0](control, control, packed)
        assert workspace.colors[key] == rgba
    assert workspace.series["quote"]._bid_color == (13, 225, 16, 255)
    assert workspace.series["analytics"]._violin_fill_color == (23, 45, 67, 0)
    assert workspace.pin == workspace.batch.row_ids["option"][2]
    assert workspace.generation == generation
    assert (workspace.plots["price"].X1.min, workspace.plots["price"].X1.max) == limits


def test_demo_routes_quote_and_analytics_to_left_inspector(monkeypatch):
    module = _demo_module(monkeypatch)
    demo = module.DearCyFiDemo.__new__(module.DearCyFiDemo)
    demo._datum_records = {}
    demo.datum_inspector = _widget(dcg.Context())
    demo.quotes_workspace = SimpleNamespace(metric="IV")
    quote = SimpleNamespace(id="option:test:0", kind="quote", quality="synthetic", event=0, receipt=1,
                            revision=0, inputs=(), metadata=(("source", "synthetic option"),),
                            values=(2.0, 4.0, 3.0, 1.0))
    demo._on_quote_datum_click(DatumClickEvent("option", 0, 0.0, 0.0, QuoteDatum(2.0, 4.0, 3.0)), quote)
    assert "Record ID: option:test:0" in demo.datum_inspector.metadata.value
    assert "Bid size (displayed): 3.0" in demo.datum_inspector.metadata.value
    assert "Weighted midpoint: 3.5" in demo.datum_inspector.metadata.value
    estimate = SimpleNamespace(id="estimate:test:0", kind="estimate", quality="synthetic", event=0,
                               receipt=3, revision=0, inputs=(), metadata=())
    demo._on_quote_datum_click(DatumClickEvent("estimate", 0, 0.0, 0.0, PointDatum(21.0)), estimate)
    assert "Metric: IV" in demo.datum_inspector.metadata.value
    assert "Units: implied volatility (%)" in demo.datum_inspector.metadata.value


def test_rendered_quote_and_analytics_glyphs_reach_inspector():
    context = dcg.Context()
    context.viewport.initialize(visible=False, width=800, height=650)
    with dcg.Window(context, primary=True):
        chart = DearCyFi(context, width=750, height=550, prewarm=False, collapsed_time_cursor_tag=False)
        inspector = _widget(context)
    chart.on_datum_click = inspector.show_event
    quote = PlotQuoteSeries(context, parent=chart, dates=[10, 20, 30], bids=[2, 3, 4],
                            asks=[4, 5, 6], markers=True, tooltip=False)
    chart.register_time_series("option", quote)
    analytics = PlotAnalyticsSeries(context, parent=chart, dates=[10, 20, 30], values=[20, 30, 40],
                                    convention=AnalyticsConvention("IV", "%"), trace=AnalyticsTrace("synthetic"),
                                    markers=True, tooltip=False)
    chart.register_time_series("estimate", analytics)
    mouse = (400, 220)

    def draw():
        context.inject_mouse_pos(*mouse)
        context.viewport.render_frame()
        context.queue.submit(lambda: None).result(timeout=3)

    def click(target):
        nonlocal mouse
        x, y = target.state.pos_to_viewport
        width, height = target.state.rect_size
        mouse = (x + width / 2, y + height / 2)
        draw(); draw()
        context.inject_mouse_down(dcg.MouseButton.LEFT)
        draw()
        context.inject_mouse_up(dcg.MouseButton.LEFT)
        draw(); draw()

    for _ in range(5):
        draw()
    quote_targets = [item for item in quote.children if isinstance(item, dcg.DrawInvisibleButton)]
    click(quote_targets[3])
    assert inspector.event.series_id == "option"
    assert isinstance(inspector.event.datum, QuoteDatum)
    assert "Bid:" in inspector.values.value
    analytics_targets = [item for item in analytics.children if isinstance(item, dcg.DrawInvisibleButton)]
    click(analytics_targets[1])
    assert inspector.event.series_id == "estimate"
    assert "Value:" in inspector.values.value


def test_demo_candle_toy_metadata_and_duplicate_timestamp_lookup(monkeypatch):
    module = _demo_module(monkeypatch)
    demo = module.DearCyFiDemo.__new__(module.DearCyFiDemo)
    demo.C = dcg.Context()
    demo._datum_records = {}
    demo._legend_test_series = {}
    demo.set_status = lambda text: None
    with dcg.Window(demo.C):
        demo.DCF_plot = DearCyFi(demo.C, prewarm=False)
        demo.datum_inspector = _widget(demo.C)
    demo.DCF_plot.Y3.enabled = True
    demo.DCF_plot.on_datum_click = demo._on_datum_click
    from examples.DearCyFi_Demo.data_widgets.toy_econometric import ToyEconometricDataWidget
    provider = ToyEconometricDataWidget(demo.C)
    request = DataRequest(PROVIDER_ID, "weekly-liquidity", interval="weekly",
                          filters={"periods": 8, "seed": 123})
    demo._on_data_load_requested(provider, request)
    event = DatumClickEvent("toy-econometric", 2, 20.0, 20.0, PointDatum(3.0))
    demo._on_datum_click(event)
    assert "Seed: 123" in demo.datum_inspector.metadata.value
    assert "Dataset: weekly-liquidity" in demo.datum_inspector.metadata.value
    demo._datum_records["toy-econometric"][2]["Seed"] = 444
    demo._datum_records["toy-econometric"][3]["Seed"] = 555
    demo._on_datum_click(event)
    assert "Seed: 444" in demo.datum_inspector.metadata.value
    demo._on_datum_click(DatumClickEvent("toy-econometric", 3, 20.0, 20.0, PointDatum(4.0)))
    assert "Seed: 555" in demo.datum_inspector.metadata.value
    demo._on_data_load_requested(provider, request)
    assert demo.datum_inspector.stale
    demo._datum_records["candles"] = [{"Symbol": "ABC", "Candle index": "row-0"}]
    demo._on_datum_click(DatumClickEvent("candles", 0, 10.0, 10.0,
                                         CandleDatum(1.0, 3.0, 0.0, 2.0, 0.0)))
    assert "Symbol: ABC" in demo.datum_inspector.metadata.value
    assert "Volume: 0.0" in demo.datum_inspector.values.value
    demo._remove_econometric()
    assert not demo.datum_inspector.stale
    assert "toy-econometric" not in demo.DCF_plot.time_series_ids


def test_demo_restore_clears_inspection_and_preserves_listener(monkeypatch):
    module = _demo_module(monkeypatch)
    demo = module.DearCyFiDemo.__new__(module.DearCyFiDemo)
    demo.C = dcg.Context()
    demo._datum_records = {}
    demo._legend_test_series = {}
    demo._indicator_edit_popups = {}
    demo._reload_task = None
    demo._stream_task = None
    demo._stream_shutdown_task = None
    demo.set_status = lambda text: None
    with dcg.Window(demo.C):
        demo.DCF_plot = DearCyFi(demo.C, prewarm=False, on_chart_restored=demo._on_chart_restored,
                                 on_datum_click=demo._on_datum_click)
        demo.datum_inspector = _widget(demo.C)
        demo.stream_gap_checkbox = dcg.Checkbox(demo.C)
        demo.indicator_status = dcg.Text(demo.C)
    from examples.DearCyFi_Demo.data_widgets.toy_econometric import ToyEconometricDataWidget
    provider = ToyEconometricDataWidget(demo.C)
    demo.DCF_plot.Y3.enabled = True
    demo._on_data_load_requested(provider, provider.build_request())
    snapshot = demo.DCF_plot.capture_chart_state()
    demo._on_datum_click(DatumClickEvent("toy-econometric", 0, 10.0, 10.0, PointDatum(2.0)))
    assert demo.datum_inspector.event is not None
    demo.DCF_plot.restore_chart_state(snapshot)
    assert demo.datum_inspector.event is None
    assert "Chart restored" in demo.datum_inspector.message.value
    assert demo.DCF_plot.on_datum_click == demo._on_datum_click
    demo._on_datum_click(DatumClickEvent("toy-econometric", 0, 10.0, 10.0, PointDatum(2.0)))
    assert "absent" in demo.datum_inspector.metadata.value
