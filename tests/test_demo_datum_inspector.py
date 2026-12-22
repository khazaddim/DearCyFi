import importlib.util
from pathlib import Path

import dearcygui as dcg
import numpy as np

from dearcyfi import CandleDatum, DatumClickEvent, DearCyFi, PointDatum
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
    event = DatumClickEvent("candles", 2, 20.0, 30.0, CandleDatum(1.0, 4.0, 0.0, 3.0, None))
    widget.show_event(event, {"Symbol": "ABC", "Candle index": "row"})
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
