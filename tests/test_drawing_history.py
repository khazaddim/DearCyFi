import copy

import dearcygui as dcg
import pytest

from dearcyfi import (
    DearCyFi,
    DrawingChange,
    DrawingHistory,
    RangeBoxGeometry,
)


def chart():
    return DearCyFi(dcg.Context(), prewarm=False, use_local_time=False)


def load_candles(plot):
    plot.set_data(
        dates=[0.0, 10.0, 20.0, 100.0, 110.0],
        opens=[10.0, 8.0, 7.0, 6.0, 9.0],
        highs=[12.0, 9.0, 8.0, 7.0, 10.0],
        lows=[9.0, 5.0, 5.0, 4.0, 8.0],
        closes=[11.0, 6.0, 7.0, 6.0, 8.0],
    )


def test_history_record_redo_discard_and_limit():
    history = DrawingHistory(max_entries=3)
    first = DrawingChange("a", 0, {"x": 1}, {"x": 2})
    second = DrawingChange("b", 1, None, {"x": 3})
    assert history.record("Move a", [first])
    assert history.record("Add b", [second])
    assert history.undo()
    assert not history.redo_available() is False
    assert history.record("New edit", [
        DrawingChange("a", 0, {"x": 2}, {"x": 4})
    ])
    assert history.position == 2
    assert history.entries[-1].label == "New edit"


def test_history_warning_threshold_and_capacity():
    history = DrawingHistory(max_entries=2, warning_threshold=1)
    import warnings
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        history.record("one", [DrawingChange("a", 0, None, {"x": 1})])
        history.record("two", [DrawingChange("a", 0, {"x": 1}, {"x": 2})])
    assert len(caught) == 1
    assert len(history.entries) == 2


def test_range_box_move_undo_redo_and_selection():
    plot = chart()
    load_candles(plot)
    box = plot.add_box(
        left_time=10.0,
        bottom=5.0,
        right_time=20.0,
        top=10.0,
    )
    before = copy.deepcopy(box.source_geometry)
    box.set_geometry(RangeBoxGeometry(15.0, 5.0, 25.0, 10.0))
    assert plot.undo()
    assert box.source_geometry == before
    assert plot.redo()
    assert box.source_geometry == RangeBoxGeometry(15.0, 5.0, 25.0, 10.0)
    plot.select_drawing(box.tool_id)
    assert box.selected
    plot.toggle_drawing_selection(box.tool_id)
    assert not box.selected


def test_cut_paste_and_delete_history():
    plot = chart()
    load_candles(plot)
    box = plot.add_box(
        left_time=10.0,
        bottom=5.0,
        right_time=20.0,
        top=10.0,
    )
    plot.select_drawing(box.tool_id)
    assert plot.cut_drawings()
    assert plot.undo()
    assert plot.redo()
    plot.undo()
    plot.select_drawing(box.tool_id)
    assert box.tool_id in plot._selected_tool_ids
    plot.copy_drawings()
    pasted = plot.paste_drawings()
    assert len(pasted) == 1
    assert pasted[0].tool_id != box.tool_id


@pytest.mark.parametrize("role", ["move", "top_left"])
def test_click_and_ctrl_click_selection_without_drag(role):
    plot = chart()
    load_candles(plot)
    first = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10))
    second = plot.add_box(geometry=RangeBoxGeometry(30, 5, 40, 10))
    first._handle_press(role)
    first._handle_release(role)
    assert first.selected and not second.selected
    second._handle_press(role)
    second._press_ctrl = True
    second._handle_release(role)
    assert first.selected and second.selected
    second._handle_press(role)
    second._press_ctrl = True
    second._handle_release(role)
    assert first.selected and not second.selected


def test_drag_group_and_handle_commit_once():
    plot = chart()
    load_candles(plot)
    commits = []
    first = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10),
                         on_geometry_committed=lambda tool, geometry: commits.append(tool.tool_id))
    second = plot.add_box(geometry=RangeBoxGeometry(30, 5, 40, 10),
                          on_geometry_committed=lambda tool, geometry: commits.append(tool.tool_id))
    plot.select_drawing(first.tool_id)
    plot.toggle_drawing_selection(second.tool_id)
    plot.clear_history()
    first._handle_press("move")
    first._handle_dragging("move", (2, 1))
    first._handle_dragging("move", (3, 2))
    assert not plot._drawing_history.entries
    first._handle_dragged("move", (3, 2))
    first._handle_release("move")
    assert first.source_geometry == RangeBoxGeometry(13, 7, 23, 12)
    assert second.source_geometry == RangeBoxGeometry(33, 7, 43, 12)
    assert len(plot._drawing_history.entries) == 1
    assert len(plot._drawing_history.entries[0].changes) == 2
    assert commits == [first.tool_id, second.tool_id]
    first._handle_press("top_right")
    first._handle_dragging("top_right", (2, 1))
    first._handle_dragged("top_right", (2, 1))
    first._handle_release("top_right")
    assert second.source_geometry == RangeBoxGeometry(33, 7, 43, 12)
    assert len(plot._drawing_history.entries) == 2
    assert len(plot._drawing_history.entries[1].changes) == 1
    assert commits == [first.tool_id, second.tool_id, first.tool_id]


def test_zero_delta_drag_is_not_committed():
    plot = chart()
    load_candles(plot)
    commits = []
    box = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10),
                       on_geometry_committed=lambda tool, geometry: commits.append(geometry))
    plot.clear_history()
    box._handle_press("move")
    box._handle_dragging("move", (0, 0))
    box._handle_dragged("move", (0, 0))
    box._handle_release("move")
    assert not commits and not plot._drawing_history.entries


def test_invalid_group_frame_does_not_move_any_drawing(monkeypatch):
    plot = chart()
    load_candles(plot)
    first = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10))
    second = plot.add_box(geometry=RangeBoxGeometry(30, 5, 40, 10))
    plot.select_drawing(first.tool_id)
    plot.toggle_drawing_selection(second.tool_id)
    plot.clear_history()

    def reject(_geometry):
        raise ValueError("invalid group member")

    monkeypatch.setattr(second, "_source_geometry_from_plot", reject)
    first._handle_dragging("move", (3, 2))
    first._handle_dragged("move", (3, 2))
    assert first.source_geometry == RangeBoxGeometry(10, 5, 20, 10)
    assert second.source_geometry == RangeBoxGeometry(30, 5, 40, 10)
    assert not plot._drawing_history.entries


def test_undo_bulk_remove_restores_original_order():
    plot = chart()
    load_candles(plot)
    boxes = [
        plot.add_box(geometry=RangeBoxGeometry(left, 5, left + 10, 10))
        for left in (10, 30, 50)
    ]
    plot.remove_all_boxes()
    assert plot.undo()
    assert [tool.tool_id for tool in plot.tools] == [tool.tool_id for tool in boxes]
    assert plot.redo() and not plot.tools


def test_setters_and_restore_do_not_notify_during_replay():
    plot = chart()
    load_candles(plot)
    callbacks = []
    box = plot.add_box(
        geometry=RangeBoxGeometry(10, 5, 20, 10),
        on_geometry_committed=lambda tool, geometry: callbacks.append(geometry),
    )
    plot.clear_history()
    box.set_geometry(RangeBoxGeometry(11, 5, 21, 10))
    box.set_style(line_color=(3, 4, 5, 255))
    assert len(callbacks) == 2
    assert len(plot._drawing_history.entries) == 2
    assert plot.undo()
    assert plot.undo()
    assert len(callbacks) == 2
    assert box.source_geometry == RangeBoxGeometry(10, 5, 20, 10)


@pytest.mark.parametrize("undo_count", [0, 1, 2])
def test_saved_history_valid_at_each_position(tmp_path, undo_count):
    plot = chart()
    load_candles(plot)
    box = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10))
    box.set_geometry(RangeBoxGeometry(11, 5, 21, 10))
    for _ in range(undo_count):
        assert plot.undo()
    path = tmp_path / "chart.json"
    plot.save_chart(path)
    restored = chart()
    restored.open_chart(path)
    assert restored.capture_chart_state()["history"] == plot.capture_chart_state()["history"]
    while restored.redo():
        pass
    assert restored.boxes[0].source_geometry == RangeBoxGeometry(11, 5, 21, 10)


def test_suspended_changes_clear_stale_history_and_update_cache():
    plot = chart()
    load_candles(plot)
    box = plot.add_box(geometry=RangeBoxGeometry(10, 5, 20, 10))
    with plot.suspend_history():
        box.set_geometry(RangeBoxGeometry(12, 5, 22, 10))
    assert not plot._drawing_history.entries
    box.set_geometry(RangeBoxGeometry(13, 5, 23, 10))
    assert plot.undo()
    assert box.source_geometry == RangeBoxGeometry(12, 5, 22, 10)


