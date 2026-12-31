import math
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from os import PathLike
from pathlib import Path

import dearcygui as dcg
import numpy as np
import weakref

from .PyTimeLocator import locator_time3
from .DCG_Candle_Utils import PlotCandleStick
from ._chart_document import ChartDocument, read_document, validate_document, write_document
from ._datum_clicks import _DatumClickDispatcher, _DatumFrameHandler, DatumClickEvent
from ._quote_common import CompositeSeries
from .candle_utils.gap_utils import GapCollapseManager
from .candle_indicators import CandleIndicatorManager
from .range_box_tools import AnchorTooltipCoordinator, InteractiveTool, RangeBoxDiagnosticSnapshot, RangeBoxGeometry, RangeBoxTool, _box_geometry_from_values
from .streaming import classify_append_spacing, finite_timestamp, infer_cadence, latest_interval_matches
from ._drawing_history import DrawingChange, DrawingHistory


_ACTIVE_CHARTS = {}
_DRAWING_CLIPBOARD = {}
_PASTE_COUNTS = {}
_DIAG_COLORS = {
    "extents": (100, 255, 180, 80),
    "overlaps": (255, 60, 60, 160),
    "date_context": (255, 190, 40, 180),
}
_DIAG_BIT_HEIGHT = 8.0
_DIAG_BIT_GAP = 4.0


class _DiagnosticAxisHandler(dcg.CustomHandler):
    def __init__(self, context, chart):
        super().__init__(context)
        self.chart = chart

    def check_can_bind(self, item):
        return isinstance(item, dcg.PlotAxisConfig)

    def check_status(self, item):
        return self.chart._label_overlap_debug or self.chart._date_context_debug

    def run(self, item):
        self.chart._refresh_diag_display()


def _generate_sample_bar_data(num_bars, y_min, y_max, x_min, x_max):
    positions = np.linspace(y_min, y_max, num_bars)
    lengths = np.random.uniform(x_min, x_max, size=num_bars)
    return lengths, positions


def _horizontal_bar_weight(positions) -> float:
    values = np.sort(np.asarray(positions, dtype=float))
    if values.size > 1:
        spacing = np.diff(values)
        spacing = spacing[np.isfinite(spacing) & (spacing > 0)]
        if spacing.size:
            return float(np.min(spacing) * 0.95)
    return 0.1


@dataclass(frozen=True)
class TimeSeriesRegistration:
    series: object
    in_gap: str = "next"
    mutation_adapter: object | None = None


class _CandleSeriesAdapter:
    def __init__(self, candle: PlotCandleStick, chart: object | None = None, *, supplemental=False) -> None:
        self.candle = candle
        self.chart = chart
        self.supplemental = supplemental

    @property
    def source_dates(self) -> np.ndarray:
        return np.asarray(self.candle.source_dates, dtype=float)

    def set_plot_dates(self, dates: np.ndarray) -> None:
        self.candle.update(dates=np.asarray(dates, dtype=float))

    def set_plot_dates_incremental(self, dates: np.ndarray) -> None:
        self.candle.update(
            dates=np.asarray(dates, dtype=float),
            refresh_formatter=False,
            refresh_volume_weight=False,
        )

    def restore_source_dates(self) -> None:
        self.set_plot_dates(self.source_dates)

    def capture(self) -> dict[str, object]:
        return {
            "dates": np.asarray(self.candle.dates, dtype=float).copy(),
            "source_dates": self.source_dates,
            "opens": np.asarray(self.candle.opens, dtype=float).copy(),
            "highs": np.asarray(self.candle.highs, dtype=float).copy(),
            "lows": np.asarray(self.candle.lows, dtype=float).copy(),
            "closes": np.asarray(self.candle.closes, dtype=float).copy(),
            "volumes": np.asarray(self.candle.volumes, dtype=float).copy(),
            "raw_volumes": self.candle.raw_volumes,
            "time_counts": (
                []
                if self.candle.time_counts is None
                else [
                    [] if counts is None else list(counts)
                    for counts in self.candle.time_counts
                ]
            ),
        }

    def prepare_append(self, timestamp: float, values: dict[str, object]) -> dict[str, object]:
        prepared = self.capture()
        if not len(prepared["volumes"]):
            prepared["volumes"] = np.zeros_like(prepared["source_dates"])
        if not len(prepared["raw_volumes"]):
            prepared["raw_volumes"] = np.full_like(prepared["source_dates"], np.nan)
        prepared["source_dates"] = np.append(prepared["source_dates"], timestamp)
        prepared["dates"] = np.append(prepared["dates"], timestamp)
        for field, value_name in (
            ("opens", "open"),
            ("highs", "high"),
            ("lows", "low"),
            ("closes", "close"),
        ):
            prepared[field] = np.append(prepared[field], float(values[value_name]))
        prepared["volumes"] = np.append(prepared["volumes"], float(values.get("volume", 0.0)))
        prepared["raw_volumes"] = np.append(prepared["raw_volumes"], float(values.get("volume", np.nan)))
        if prepared["time_counts"]:
            prepared["time_counts"].append([])
        return prepared

    def prepare_update(self, values: dict[str, object]) -> dict[str, object]:
        prepared = self.capture()
        if "volume" in values and not len(prepared["volumes"]):
            prepared["volumes"] = np.zeros_like(prepared["source_dates"])
        if "volume" in values and not len(prepared["raw_volumes"]):
            prepared["raw_volumes"] = np.full_like(prepared["source_dates"], np.nan)
        for field, value in values.items():
            array_name = "volumes" if field == "volume" else field + "s"
            prepared[array_name][-1] = float(value)
            if field == "volume":
                prepared["raw_volumes"][-1] = float(value)
        return prepared

    def publish(self, prepared: dict[str, object]) -> None:
        self.candle.update_all(
            dates=prepared["dates"],
            opens=prepared["opens"],
            closes=prepared["closes"],
            lows=prepared["lows"],
            highs=prepared["highs"],
            volumes=prepared["volumes"],
            source_dates=prepared["source_dates"],
            time_counts=prepared["time_counts"],
            refresh_formatter=False,
            refresh_volume_weight=False,
            raw_volumes=prepared["raw_volumes"],
        )


class _EconometricSeriesAdapter:
    def __init__(self, series) -> None:
        self.series = series

    def capture(self) -> dict[str, np.ndarray]:
        return {
            "dates": self.series.plot_dates,
            "source_dates": self.series.source_dates,
            "values": self.series.values,
        }

    def prepare_append(self, timestamp: float, values: dict[str, object]) -> dict[str, np.ndarray]:
        prepared = self.capture()
        prepared["source_dates"] = np.append(prepared["source_dates"], timestamp)
        prepared["dates"] = np.append(prepared["dates"], timestamp)
        prepared["values"] = np.append(prepared["values"], float(values["value"]))
        return prepared

    def prepare_update(self, values: dict[str, object]) -> dict[str, np.ndarray]:
        prepared = self.capture()
        prepared["values"][-1] = float(values["value"])
        return prepared

    def publish(self, prepared: dict[str, np.ndarray]) -> None:
        self.series.update_all(
            dates=prepared["dates"],
            values=prepared["values"],
            source_dates=prepared["source_dates"],
        )


class DearCyFi(dcg.Plot):
    """Reusable DearCyGui plot subclass with class-owned time-collapse behavior."""

    def __init__(
        self,
        context: dcg.Context,
        *,
        on_status=None,
        on_chart_restored: Callable[["DearCyFi"], None] | None = None,
        on_datum_click: Callable[[DatumClickEvent], None] | None = None,
        collapsed_time_cursor_tag: bool = True,
        allow_time_collapse: bool = True,
        cursor_tag_formatter: locator_time3.DateTimeSpec | Callable[[float], str] | None = None,
        cursor_tag_bullish_color=(0, 255, 0, 255),
        cursor_tag_bearish_color=(255, 0, 0, 255),
        cursor_tag_no_candle_color=(0, 0, 255, 255),
        use_local_time: bool = True,
        use_24_hour: bool = False,
        use_iso8601: bool = False,
        max_density: float = 0.5,
        char_px: float = 7.0,
        font_path: str | None = None,
        font_size_px: int = 17,
        prewarm: bool = True,
        apply_date_context_labels: bool = True,
        inject_boundary_ticks: bool | None = None,
        _snapshot_staging: bool = False,
        **plot_kwargs,
    ) -> None:
        super().__init__(context, **plot_kwargs)
        # use the plot kwargs to pass theme and other config from the DearCyFiDemo viewport initialization down to the plot
        # since the plot needs to know the theme for its time locator font loading logic.

        self._on_status = on_status
        self.allow_time_collapse = bool(allow_time_collapse)
        self.on_chart_restored = on_chart_restored

        if not _snapshot_staging:
            print('loaded version with date context labels')

        self._time_locator_use_local_time = use_local_time
        self._time_locator_use_24_hour = use_24_hour
        self._time_locator_use_iso8601 = use_iso8601
        self._time_locator_max_density = max_density
        self._time_locator_char_px = char_px
        self._time_locator_font_size_px = font_size_px
        if inject_boundary_ticks is not None:
            apply_date_context_labels = bool(inject_boundary_ticks)

        if font_path is None:
            try:
                _dcg_font = Path(getattr(dcg, "__file__", "")).resolve().parent / "lmsans17-regular.otf"
                self._time_locator_font_path = str(_dcg_font) if _dcg_font.exists() else None
            except Exception:
                self._time_locator_font_path = None
        else:
            self._time_locator_font_path = font_path

        _measure = None
        if self._time_locator_font_path is not None:
            try:
                _measure = locator_time3.make_pil_text_width_measurer(
                    self._time_locator_font_path,
                    self._time_locator_font_size_px,
                )
                if not _snapshot_staging:
                    print(f"[DearCyFi] PIL text measurer enabled: {self._time_locator_font_path}")
            except Exception as exc:
                print(f"[DearCyFi] PIL measurer unavailable, falling back to char_px (reason: {exc})")

        self._time_locator = locator_time3.TimeAxisLocator(
            use_local_time=self._time_locator_use_local_time,
            use_24_hour=self._time_locator_use_24_hour,
            use_iso8601=self._time_locator_use_iso8601,
            max_density=self._time_locator_max_density,
            char_px=self._time_locator_char_px,
            measure_text_width_px=_measure,
            prewarm=prewarm,
        )

        self._gap_manager = GapCollapseManager()
        self._time_series: dict[str, TimeSeriesRegistration] = {}
        self._datum_clicks = _DatumClickDispatcher(self)
        self.on_datum_click = on_datum_click
        self._plot_dates_by_id: dict[str, np.ndarray] = {}
        self._time_series_sorted: dict[str, bool] = {}
        self._stream_cadences: dict[str, float] = {}
        self._collapse_source_id: str | None = None
        self._tools: list[InteractiveTool] = []
        self._tool_ids: set[str] = set()
        self._next_tool_number = 1
        self._drawing_history = DrawingHistory()
        self._drawing_history_listeners: list[Callable[[], None]] = []
        self._committed_record_cache: dict[str, dict[str, object]] = {}
        self._selected_tool_ids: list[str] = []
        self._history_suspended = False
        self._suspend_changed = False
        self._applying_history = False
        self._active_drag = False
        self._group_drag_backups: dict[str, tuple[object, object]] = {}
        self._group_edit_changes: list[DrawingChange] | None = None
        self._drawing_history_dialog = None
        self._indicator_manager = CandleIndicatorManager(self)
        self._anchor_tooltips_enabled = True
        self._anchor_tooltip_coordinator = AnchorTooltipCoordinator(self)
        self._last_resize_time_format_info: dict[str, object] = {}
        self._last_axis_resize_info: tuple[float, ...] | None = None
        self._cursor_tag_formatter = self._coerce_cursor_tag_formatter(cursor_tag_formatter)
        self._cursor_tag_bullish_color = dcg.color_as_int(cursor_tag_bullish_color)
        self._cursor_tag_bearish_color = dcg.color_as_int(cursor_tag_bearish_color)
        self._cursor_tag_no_candle_color = dcg.color_as_int(cursor_tag_no_candle_color)
        self._cursor_tag_enabled = False
        self._cursor_tag_handlers_installed = False
        self._cursor_tag_prior_no_mouse_pos = None
        self.cursor_tag = None

        self.time_format_level0: tuple = tuple(locator_time3.TIME_FORMAT_LEVEL0)
        self.time_format_level1: tuple = tuple(locator_time3.TIME_FORMAT_LEVEL1)
        self.time_format_level1_first: tuple = tuple(locator_time3.TIME_FORMAT_LEVEL1_FIRST)
        self.time_unit_range_cutoffs: tuple[float, ...] = (
            0.001,
            1.0,
            60.0,
            3600.0,
            86400.0,
            2629800.0,
            31557600.0,
            float(locator_time3.IMPLOT_MAX_TIME),
        )

        self.dates = np.array([])
        self.opens = np.array([])
        self.highs = np.array([])
        self.lows = np.array([])
        self.closes = np.array([])
        self.index = np.array([])
        self.volume = np.array([])
        self._index_is_default = True

        self.candlestick_plot = None
        self.horizontal_bars = None
        self._horizontal_bars_id = "horizontal-bars"

        self.debug_text = dcg.SharedStr(context, value="")
        self._last_tick_counts: dict[str, int] = {}

        self._label_overlap_debug: bool = False
        self._apply_date_context_labels: bool = bool(apply_date_context_labels)
        self._date_context_debug: bool = False
        self._diag_extents_series = None
        self._diag_overlaps_series = None
        self._diag_date_context_series = None
        self._diag_layer = None
        self._diag_styles = {}
        self._diag_x = {}
        self._diag_rects = {}
        self._diag_display_key = None
        self.date_context_max_gap_px: float = 280.0
        self.date_context_min_spacing_px: float = 160.0
        self._vectorized_collapse: bool = True
        self._context_menu_items: dict[str, object] = {}
        self._context_menu_syncing: bool = False
        if not _snapshot_staging:
            self._install_context_menu()

        self.X1.label = "Date"
        self.X1.scale = dcg.AxisScale.TIME
        self.Y1.label = "Price ($)"
        self.Y1.handlers += [_DiagnosticAxisHandler(context, self)]

        if not _snapshot_staging:
            self.handlers += [
                dcg.AxesResizeHandler(context, callback=self.axes_resize_callback),
                _DatumFrameHandler(context, self._datum_clicks),
            ]
            self.cursor_tag_enabled = collapsed_time_cursor_tag

    @staticmethod
    def _default_cursor_tag_formatter() -> locator_time3.DateTimeSpec:
        return locator_time3.DateTimeSpec(locator_time3.DATE_DAY_MO_YR, locator_time3.TIMEFMT_HR_MIN)

    def _coerce_cursor_tag_formatter(
        self,
        formatter: locator_time3.DateTimeSpec | Callable[[float], str] | None,
    ) -> locator_time3.DateTimeSpec | Callable[[float], str]:
        if formatter is None:
            return self._default_cursor_tag_formatter()
        if isinstance(formatter, locator_time3.DateTimeSpec):
            return formatter
        if callable(formatter):
            return formatter
        raise TypeError("cursor_tag_formatter must be a DateTimeSpec, callable, or None")

    @property
    def vectorized_collapse(self) -> bool:
        return self._vectorized_collapse

    @vectorized_collapse.setter
    def vectorized_collapse(self, value: bool) -> None:
        self._vectorized_collapse = bool(value)
        self._sync_context_menu_state()

    @property
    def time_is_collapsed(self) -> bool:
        return bool(
            self._gap_manager.time_is_collapsed
            and self._gap_manager.time_map is not None
        )

    def _install_context_menu(self) -> None:
        if not hasattr(dcg, "Menu") or not hasattr(dcg, "MenuItem"):
            raise RuntimeError(
                "DearCyFi requires a custom DearCyGui build with plot context-menu "
                "support. Update DearCyGui to a build that allows Menu/MenuItem "
                "widgets to be attached to Plot."
            )
        probe = None  # tests for DearCyGui Menu/MenuItem support
        try:
            probe = dcg.Menu(self.context, parent=self, label="DearCyFi compatibility")
            probe.delete_item()

            collapse_item = dcg.MenuItem(
                self.context,
                parent=self,
                label="Collapse Time",
                check=True,
                value=False,
                callback=self._on_collapse_menu_action,
            )
            vectorized_item = dcg.MenuItem(
                self.context,
                parent=self,
                label="Vectorized Collapse",
                check=True,
                value=True,
                callback=self._on_vectorized_menu_action,
            )
            gaps_item = dcg.MenuItem(
                self.context,
                parent=self,
                label="Gaps n' Chunks",
                callback=self.add_gaps_chunks_GUI,
            )
            source_text = dcg.Text(
                self.context,
                parent=self,
                value="Collapse source: not selected",
            )
            with dcg.Menu(self.context, parent=self, label="Diagnostics"):
                date_labels_item = dcg.MenuItem(
                    self.context,
                    label="Date Context Labels",
                    check=True,
                    value=bool(self.apply_date_context_labels),
                    callback=self._on_date_labels_menu_action,
                )
                date_debug_item = dcg.MenuItem(
                    self.context,
                    label="Date Context Diagnostic",
                    check=True,
                    value=bool(self.date_context_debug),
                    callback=self._on_date_debug_menu_action,
                )
                overlap_item = dcg.MenuItem(
                    self.context,
                    label="Label Overlap Diagnostic",
                    check=True,
                    value=bool(self.label_overlap_debug),
                    callback=self._on_overlap_debug_menu_action,
                )
        except (AttributeError, TypeError, RuntimeError) as exc:
            raise RuntimeError(
                "DearCyFi requires a custom DearCyGui build with plot context-menu "
                "support. Update DearCyGui to a build that allows Menu/MenuItem "
                "widgets to be attached to Plot."
            ) from exc

        self._context_menu_items = {
            "collapse": collapse_item,
            "vectorized": vectorized_item,
            "gaps": gaps_item,
            "source": source_text,
            "diagnostics": date_debug_item.parent,
            "date_labels": date_labels_item,
            "date_debug": date_debug_item,
            "overlap": overlap_item,
        }
        from ._chart_menu import ChartFileMenu

        self._chart_file_menu = ChartFileMenu(self)
        self._context_menu_items["save_chart"] = dcg.MenuItem(
            self.context, parent=self, label="Save Chart...",
            callback=lambda: self._chart_file_menu.show(save=True),
        )
        self._context_menu_items["open_chart"] = dcg.MenuItem(
            self.context, parent=self, label="Open Chart...",
            callback=lambda: self._chart_file_menu.show(save=False),
        )
        self._context_menu_items["undo"] = dcg.MenuItem(
            self.context, parent=self, label="Undo",
            callback=lambda: self.undo(),
        )
        self._context_menu_items["redo"] = dcg.MenuItem(
            self.context, parent=self, label="Redo",
            callback=lambda: self.redo(),
        )
        self._context_menu_items["history"] = dcg.MenuItem(
            self.context, parent=self, label="Drawing History...",
            callback=lambda: self.show_drawing_history(),
        )
        self._context_menu_tooltips = {}
        self._add_context_menu_tooltip(
            "collapse",
            "Remove large time gaps from the chart. Uncheck to restore the original time coordinates.",
        )
        self._add_context_menu_tooltip(
            "vectorized",
            "Choose the faster vectorized or scalar method for the next collapse. This does not change an active collapse.",
        )
        self._add_context_menu_tooltip(
            "gaps",
            "Report gaps and contiguous chunks in the selected collapse source.",
        )
        self._add_context_menu_tooltip(
            "source",
            "The registered time series currently used to detect gaps for time collapse.",
        )
        self._add_context_menu_tooltip(
            "diagnostics",
            "Open settings for date-context labels and chart-label diagnostics.",
        )
        self._add_context_menu_tooltip(
            "date_labels",
            "Adds missing date context to existing X-axis labels when there are large gaps between date labels.\n"
            "It does not add ticks or mark candles; it may do nothing if the dates are already clear.",
        )
        self._add_context_menu_tooltip(
            "date_debug",
            "Shows yellow bottom pulses where Date Context Labels added date context.\n"
            "No pulses means no labels were repaired at the current zoom.",
        )
        self._add_context_menu_tooltip(
            "overlap",
            "Shows green bottom traces for the horizontal space occupied by minor X-axis labels.\n"
            "Red marks where adjacent labels overlap; none means no overlap was detected.",
        )
        self._sync_context_menu_state()

    def _add_context_menu_tooltip(self, item_name: str, message: str) -> None:
        target = self._context_menu_items[item_name]
        with dcg.Tooltip(
            self.context,
            target=target,
            parent=self.parent,
        ) as tooltip:
            dcg.Text(self.context, value=message, wrap=340)
        self._context_menu_tooltips[item_name] = tooltip

    # DearCyGui only forwards required positional callback arguments.
    def _on_collapse_menu_action(self, _sender, _target, checked: bool) -> None:
        if self._context_menu_syncing:
            return
        if checked:
            if self._vectorized_collapse:
                self.collapse_time_chart_vec(debug=True)
            else:
                self.collapse_time_chart(debug=True)
        else:
            self.restore_time_chart()
        self._sync_context_menu_state()

    def _on_vectorized_menu_action(self, _sender, _target, checked: bool) -> None:
        if self._context_menu_syncing:
            return
        self.vectorized_collapse = checked

    def _on_date_labels_menu_action(self, _sender, _target, checked: bool) -> None:
        if not self._context_menu_syncing:
            self.apply_date_context_labels = checked

    def _on_date_debug_menu_action(self, _sender, _target, checked: bool) -> None:
        if not self._context_menu_syncing:
            self.date_context_debug = checked

    def _on_overlap_debug_menu_action(self, _sender, _target, checked: bool) -> None:
        if not self._context_menu_syncing:
            self.label_overlap_debug = checked

    def _sync_context_menu_state(self) -> None:
        if not getattr(self, "_context_menu_items", None):
            return
        self._context_menu_syncing = True
        try:
            self._context_menu_items["collapse"].value = self.time_is_collapsed
            self._context_menu_items["collapse"].enabled = self.allow_time_collapse
            self._context_menu_items["vectorized"].enabled = self.allow_time_collapse
            self._context_menu_items["vectorized"].value = self._vectorized_collapse
            self._context_menu_items["source"].value = (
                f"Collapse source: {self._collapse_source_id or 'not selected'}"
            )
            self._context_menu_items["date_labels"].value = bool(
                self.apply_date_context_labels
            )
            self._context_menu_items["date_debug"].value = bool(
                self.date_context_debug
            )
            self._context_menu_items["overlap"].value = bool(
                self.label_overlap_debug
            )
            undo_label = self._drawing_history.undo_label()
            redo_label = self._drawing_history.redo_label()
            self._context_menu_items["undo"].label = (
                f"Undo {undo_label}" if undo_label else "Undo"
            )
            self._context_menu_items["undo"].enabled = undo_label is not None
            self._context_menu_items["redo"].label = (
                f"Redo {redo_label}" if redo_label else "Redo"
            )
            self._context_menu_items["redo"].enabled = redo_label is not None
        finally:
            self._context_menu_syncing = False

    def _install_cursor_tag_handlers(self) -> None:
        if self._cursor_tag_handlers_installed:
            return
        self.handlers += [
            dcg.MouseMoveHandler(self.context, callback=self._handle_cursor_tag_mouse_move),
        ]
        self._cursor_tag_handlers_installed = True

    def _ensure_cursor_tag(self) -> None:
        if self.cursor_tag is not None:
            return
        with self.X1:
            self.cursor_tag = dcg.AxisTag(
                self.context,
                coord=0.0,
                text="",
                bg_color=self._cursor_tag_no_candle_color,
            )
        self.cursor_tag.show = False

    def _set_cursor_tag_visible(self, visible: bool) -> None:
        if self.cursor_tag is not None:
            self.cursor_tag.show = bool(visible)

    @property
    def cursor_tag_enabled(self) -> bool:
        return self._cursor_tag_enabled

    @cursor_tag_enabled.setter
    def cursor_tag_enabled(self, value: bool) -> None:
        enabled = bool(value)
        if enabled == self._cursor_tag_enabled:
            return
        self._cursor_tag_enabled = enabled
        if enabled:
            self._install_cursor_tag_handlers()
            self._ensure_cursor_tag()
            self._cursor_tag_prior_no_mouse_pos = bool(getattr(self, "no_mouse_pos", False))
            self.no_mouse_pos = True
        else:
            self._set_cursor_tag_visible(False)
            if self._cursor_tag_prior_no_mouse_pos is not None:
                self.no_mouse_pos = bool(self._cursor_tag_prior_no_mouse_pos)
                self._cursor_tag_prior_no_mouse_pos = None

    @property
    def cursor_tag_formatter(self) -> locator_time3.DateTimeSpec | Callable[[float], str]:
        return self._cursor_tag_formatter

    @cursor_tag_formatter.setter
    def cursor_tag_formatter(self, value: locator_time3.DateTimeSpec | Callable[[float], str] | None) -> None:
        self._cursor_tag_formatter = self._coerce_cursor_tag_formatter(value)

    @property
    def cursor_tag_bullish_color(self):
        return self._cursor_tag_bullish_color

    @cursor_tag_bullish_color.setter
    def cursor_tag_bullish_color(self, value) -> None:
        self._cursor_tag_bullish_color = dcg.color_as_int(value)

    @property
    def cursor_tag_bearish_color(self):
        return self._cursor_tag_bearish_color

    @cursor_tag_bearish_color.setter
    def cursor_tag_bearish_color(self, value) -> None:
        self._cursor_tag_bearish_color = dcg.color_as_int(value)

    @property
    def cursor_tag_no_candle_color(self):
        return self._cursor_tag_no_candle_color

    @cursor_tag_no_candle_color.setter
    def cursor_tag_no_candle_color(self, value) -> None:
        self._cursor_tag_no_candle_color = dcg.color_as_int(value)
        if self.cursor_tag is not None and not self.cursor_tag.show:
            self.cursor_tag.bg_color = self._cursor_tag_no_candle_color

    def _set_status(self, message: str) -> None:
        if callable(self._on_status):
            self._on_status(str(message))

    def expand_cursor_plot_x_to_real_time(self, x_coord: float) -> float:
        """Expand a plot coordinate with the boundary clamps used by drawing tools."""
        x_value = float(x_coord)
        if not np.isfinite(x_value):
            raise ValueError("cursor x coordinate must be finite")
        if self._gap_manager.time_is_collapsed and self._gap_manager.time_map is not None:
            return float(self._gap_manager.time_map.expand(x_value))
        return x_value

    def format_cursor_timestamp(self, real_timestamp: float) -> str:
        timestamp = float(real_timestamp)
        if not np.isfinite(timestamp):
            raise ValueError("cursor timestamp must be finite")
        formatter = self._cursor_tag_formatter
        if isinstance(formatter, locator_time3.DateTimeSpec):
            use_24_hour = bool(self._time_locator_use_24_hour or getattr(formatter, "use_24_hour", False))
            use_iso8601 = bool(self._time_locator_use_iso8601 or getattr(formatter, "use_iso8601", False))
            return locator_time3.format_datetime(
                locator_time3.ImPlotTime.from_double(timestamp),
                formatter,
                use_local_time=self._time_locator_use_local_time,
                use_24_hour=use_24_hour,
                use_iso8601=use_iso8601,
            )
        text = formatter(timestamp)
        if not isinstance(text, str):
            raise TypeError("cursor_tag_formatter callable must return a string")
        return text

    def _cursor_tag_timestamp_and_text(self, x: float) -> tuple[float, str]:
        if not math.isfinite(x):
            raise ValueError("cursor x coordinate must be finite")
        timestamp = self._expand_x_axis_time(x)
        return timestamp, self.format_cursor_timestamp(timestamp)

    def format_cursor_tag_text_for_plot_x(self, x_coord: float) -> str:
        return self._cursor_tag_timestamp_and_text(float(x_coord))[1]

    def get_cursor_tag_state_for_plot_x(self, x_coord: float) -> dict[str, object]:
        x_value = float(x_coord)
        timestamp, text = self._cursor_tag_timestamp_and_text(x_value)
        bg_color = self._cursor_tag_no_candle_color
        if self.candlestick_plot is not None:
            direction = self.candlestick_plot.get_candle_direction_for_x(x_value)
            if direction == "bullish":
                bg_color = self._cursor_tag_bullish_color
            elif direction == "bearish":
                bg_color = self._cursor_tag_bearish_color
        return {
            "coord": x_value,
            "real_timestamp": timestamp,
            "text": text,
            "bg_color": bg_color,
        }

    def _update_cursor_tag_from_plot_x(self, x_coord: float) -> None:
        if not self._cursor_tag_enabled:
            return
        x_value = float(x_coord)
        if not np.isfinite(x_value):
            self._set_cursor_tag_visible(False)
            return
        self._ensure_cursor_tag()
        state = self.get_cursor_tag_state_for_plot_x(x_value)
        self.cursor_tag.coord = state["coord"]
        self.cursor_tag.text = state["text"]
        self.cursor_tag.bg_color = state["bg_color"]
        self._set_cursor_tag_visible(True)

    def _cursor_is_inside_plot(self, x_coord: float, y_coord: float) -> bool:
        x_value = float(x_coord)
        y_value = float(y_coord)
        if not np.isfinite(x_value) or not np.isfinite(y_value):
            return False
        x_min, x_max = sorted((float(self.X1.min), float(self.X1.max)))
        y_min, y_max = sorted((float(self.Y1.min), float(self.Y1.max)))
        return x_min <= x_value <= x_max and y_min <= y_value <= y_max

    def _handle_cursor_tag_mouse_move(self, *_args) -> None:
        x_coord = float(self.X1.mouse_coord)
        y_coord = float(self.Y1.mouse_coord)
        if not self._cursor_is_inside_plot(x_coord, y_coord):
            self._set_cursor_tag_visible(False)
            self.context.viewport.wake(full_refresh=True)
            return
        self._update_cursor_tag_from_plot_x(x_coord)
        self.context.viewport.wake(full_refresh=True)

    @property
    def time_series_ids(self) -> tuple[str, ...]:
        return tuple(self._time_series)

    @property
    def on_datum_click(self) -> Callable[[DatumClickEvent], None] | None:
        """Optional callback receiving one immutable event per completed datum click."""
        return self._datum_clicks.listener

    @on_datum_click.setter
    def on_datum_click(self, listener: Callable[[DatumClickEvent], None] | None) -> None:
        self._datum_clicks.set_listener(listener)

    def get_time_series(self, series_id: str):
        """Return the registered series for an ID (the candle plot for 'candles')."""
        series = self._time_series[series_id].series
        return series.candle if isinstance(series, _CandleSeriesAdapter) else series

    def capture_chart_state(self) -> ChartDocument:
        """Return a detached v1 snapshot on the chart's mutation boundary."""
        from ._chart_state import capture_chart

        return capture_chart(self)

    def restore_chart_state(self, document: ChartDocument) -> None:
        """Validate and replace the managed contents of this chart in place."""
        from ._chart_state import restore_validated_chart

        restore_validated_chart(self, validate_document(document))

    def save_chart(self, path: str | PathLike[str], *, overwrite: bool = False) -> None:
        """Save a complete local snapshot; refuse to overwrite by default."""
        from ._chart_state import capture_chart

        write_document(path, capture_chart(self, validate=False), overwrite=overwrite)

    def open_chart(self, path: str | PathLike[str]) -> None:
        """Read a local snapshot and replace this chart without contacting a provider."""
        from ._chart_state import restore_validated_chart

        restore_validated_chart(self, read_document(path))

    @property
    def tools(self) -> tuple[InteractiveTool, ...]:
        return tuple(self._tools)

    @property
    def boxes(self) -> tuple[RangeBoxTool, ...]:
        return tuple(tool for tool in self._tools if isinstance(tool, RangeBoxTool))

    @property
    def anchor_tooltips_enabled(self) -> bool:
        return self._anchor_tooltips_enabled

    @anchor_tooltips_enabled.setter
    def anchor_tooltips_enabled(self, value: bool) -> None:
        self._anchor_tooltips_enabled = bool(value)
        if not self._anchor_tooltips_enabled:
            self._anchor_tooltip_coordinator.clear()

    @property
    def collapse_source_id(self) -> str | None:
        return self._collapse_source_id

    @collapse_source_id.setter
    def collapse_source_id(self, series_id: str | None) -> None:
        if series_id is not None and series_id not in self._time_series:
            raise ValueError(f"Unknown collapse source ID: {series_id!r}")
        if series_id == self._collapse_source_id:
            return
        self.restore_time_chart()
        self._collapse_source_id = series_id
        self._sync_context_menu_state()

    def register_time_series(
        self,
        series_id: str,
        series,
        *,
        in_gap: str = "next",
        replace: bool = False,
        mutation_adapter: object | None = None,
    ) -> None:
        """Register a source-date projection and, optionally, mutation support.

        Mutation adapters implement ``capture()``, ``prepare_append(timestamp,
        values)``, ``prepare_update(values)``, and ``publish(prepared)``. A
        registration without that capability remains a valid collapse follower.
        """
        if not isinstance(series_id, str) or not series_id:
            raise ValueError("series_id must be a non-empty string")
        if in_gap not in {"next", "previous"}:
            raise ValueError("in_gap must be 'next' or 'previous'")
        if series_id in self._time_series and not replace:
            raise ValueError(f"Time series ID is already registered: {series_id!r}")
        if not hasattr(series, "source_dates"):
            raise TypeError("registered series must expose source_dates")
        if not callable(getattr(series, "set_plot_dates", None)):
            raise TypeError("registered series must implement set_plot_dates(dates)")
        if not callable(getattr(series, "restore_source_dates", None)):
            raise TypeError("registered series must implement restore_source_dates()")
        if mutation_adapter is not None and not all(
            callable(getattr(mutation_adapter, method, None))
            for method in ("capture", "prepare_append", "prepare_update", "publish")
        ):
            raise TypeError(
                "mutation_adapter must implement capture, prepare_append, prepare_update, and publish"
            )
        if (
            mutation_adapter is None
            and not isinstance(series, CompositeSeries)
            and hasattr(series, "values")
            and hasattr(series, "plot_dates")
            and callable(getattr(series, "update_all", None))
        ):
            mutation_adapter = _EconometricSeriesAdapter(series)

        if replace and series_id in self._time_series:
            self.restore_time_chart()
            self._stream_cadences.pop(series_id, None)
        previous = self._time_series.get(series_id)
        source_dates = np.asarray(series.source_dates, dtype=float)
        self._time_series[series_id] = TimeSeriesRegistration(series, in_gap, mutation_adapter)
        self._datum_clicks.registration_changed(previous, self._time_series[series_id])
        self._plot_dates_by_id[series_id] = source_dates.copy()
        self._time_series_sorted[series_id] = bool(
            source_dates.size < 2 or np.all(np.diff(source_dates) >= 0)
        )
        self._sync_context_menu_state()

    def set_candle_layer(self, series_id, *, dates, opens, highs, lows, closes, volume=None,
                         label="Candle Layer", y_axis=dcg.Axis.Y1, in_gap="next"):
        """Create/update an independently registered supplemental candle source."""
        if not isinstance(series_id, str) or not series_id or series_id == "candles":
            raise ValueError("candle layer ID must be nonempty and cannot be 'candles'")
        if in_gap not in ("next", "previous"):
            raise ValueError("in_gap must be 'next' or 'previous'")
        existing = self._time_series.get(series_id)
        if existing is not None and not (isinstance(existing.series, _CandleSeriesAdapter)
                                         and existing.series.supplemental):
            raise ValueError(f"Time series ID collides with a non-layer series: {series_id!r}")
        dates = np.asarray(dates, dtype=float)
        columns = [np.asarray(column, dtype=float) for column in (opens, highs, lows, closes)]
        if dates.ndim != 1 or any(column.ndim != 1 or len(column) != len(dates) for column in columns):
            raise ValueError("candle layer dates and OHLC must be aligned one-dimensional arrays")
        raw = np.full(len(dates), np.nan) if volume is None else np.asarray(volume, dtype=float)
        if raw.ndim != 1 or len(raw) != len(dates):
            raise ValueError("candle layer volume must be aligned with dates")
        if existing is not None:
            item = existing.series.candle
            item.y_axis = y_axis
            item.update_all(dates=dates, opens=columns[0], highs=columns[1], lows=columns[2],
                            closes=columns[3], volumes=np.where(np.isfinite(raw), raw, 0),
                            raw_volumes=raw, source_dates=dates)
            item.label = str(label)
            self.register_time_series(series_id, existing.series, in_gap=in_gap, replace=True)
            return item
        item = PlotCandleStick(self.context, parent=self, dates=dates, opens=columns[0], highs=columns[1],
                               lows=columns[2], closes=columns[3], volumes=np.where(np.isfinite(raw), raw, 0),
                               raw_volumes=raw, label=str(label), y_axis=y_axis, volume_kwargs={"show": False},
                               _allow_empty=True)
        adapter = _CandleSeriesAdapter(item, self, supplemental=True)
        self.register_time_series(series_id, adapter, in_gap=in_gap)
        return item

    def remove_candle_layer(self, series_id):
        """Remove a supplemental candle layer without touching primary candles."""
        entry = self._time_series.get(series_id)
        if entry is None or not isinstance(entry.series, _CandleSeriesAdapter) or not entry.series.supplemental:
            raise ValueError(f"Unknown supplemental candle layer: {series_id!r}")
        self.unregister_time_series(series_id)
        entry.series.candle._clear_active_tooltip()
        entry.series.candle._volume_bar_series.delete_item()
        entry.series.candle.delete_item()

    @property
    def indicator_manager(self):
        return self._indicator_manager

    @property
    def indicator_instances(self) -> dict[str, object]:
        return self._indicator_manager.instances

    @property
    def indicator_ids(self) -> tuple[str, ...]:
        return self._indicator_manager.indicator_ids

    def create_indicator(
        self,
        *,
        type: str = "SMA",
        period: object = 20,
        field: str = "close",
        y_axis: dcg.Axis = dcg.Axis.Y1,
        **kwargs,
    ):
        return self._indicator_manager.create(
            type=type,
            period=period,
            field=field,
            y_axis=y_axis,
            **kwargs,
        )

    add_indicator = create_indicator

    def edit_indicator(
        self,
        instance_id: str,
        *,
        period: object | None = None,
        field: str | None = None,
        line_color: object | None = None,
    ):
        return self._indicator_manager.edit(
            instance_id,
            period=period,
            field=field,
            line_color=line_color,
        )

    def remove_indicator(self, instance_id: str) -> None:
        self._indicator_manager.remove(instance_id)

    def _stream_interval(self, series_id: str, *, cache: bool = True) -> float:
        if series_id in self._stream_cadences:
            return self._stream_cadences[series_id]
        registration = self._time_series[series_id]
        cadence = infer_cadence(registration.series.source_dates)
        if cache:
            self._stream_cadences[series_id] = cadence
        return cadence

    def check_last_sample(self, series_id: str, timestamp: float) -> tuple[bool, float | None]:
        if series_id not in self._time_series:
            raise ValueError(f"Unknown time series ID: {series_id!r}")
        candidate = finite_timestamp(timestamp)
        dates = np.asarray(self._time_series[series_id].series.source_dates, dtype=float)
        if dates.size == 0:
            return False, None
        cadence = self._stream_interval(series_id)
        latest = float(dates[-1])
        return latest_interval_matches(latest, candidate, cadence), latest

    @staticmethod
    def _normalize_sample_values(series_id: str, values: dict[str, object], *, append: bool) -> dict[str, float]:
        if series_id == "candles":
            allowed = {"open", "high", "low", "close", "volume"}
            unknown = set(values) - allowed
            if unknown:
                raise ValueError(f"Unsupported candle field(s): {', '.join(sorted(unknown))}")
            if append:
                missing = {"open", "high", "low", "close"} - set(values)
                if missing:
                    raise ValueError(f"Missing candle field(s): {', '.join(sorted(missing))}")
            if not append and not values:
                raise ValueError("Latest update requires at least one field")
            normalized = {}
            for name, value in values.items():
                if value is None:
                    raise ValueError(f"{name} must be a finite number")
                try:
                    number = float(value)
                except (TypeError, ValueError, OverflowError) as exc:
                    raise ValueError(f"{name} must be a finite number") from exc
                if not np.isfinite(number):
                    raise ValueError(f"{name} must be a finite number")
                normalized[name] = number
            return normalized
        if set(values) != {"value"} or values["value"] is None:
            raise ValueError("Scalar econometric samples require exactly one numeric 'value' field")
        try:
            return {"value": float(values["value"])}
        except (TypeError, ValueError, OverflowError) as exc:
            raise ValueError("value must be numeric") from exc

    @staticmethod
    def _validate_candle_arrays(prepared: dict[str, object]) -> None:
        values = [float(prepared[name][-1]) for name in ("opens", "highs", "lows", "closes")]
        open_value, high_value, low_value, close_value = values
        volume = prepared["volumes"]
        volume_value = float(volume[-1]) if len(volume) else np.nan
        if not all(np.isfinite(value) for value in values) or np.isinf(volume_value):
            raise ValueError("Candle OHLC values must be finite and volume cannot be infinite")
        if volume_value < 0:
            raise ValueError("Candle volume must be non-negative")
        if not (low_value <= open_value <= high_value and low_value <= close_value <= high_value):
            raise ValueError("Candle values must satisfy low <= open/close <= high")

    def _publish_stream_mutation(
        self,
        series_id: str,
        adapter,
        prepared: dict[str, object],
        *,
        new_timestamp: float | None,
        spacing: str | None,
        cadence: float,
    ) -> None:
        registration = self._time_series[series_id]
        source_id = self._collapse_source_id
        selected_source_append = new_timestamp is not None and series_id == source_id
        old_manager = (
            self._gap_manager.dates_real,
            self._gap_manager.time_is_collapsed,
            self._gap_manager.time_map,
            self._gap_manager.stream_source_id,
            self._gap_manager.stream_interval,
        )
        old_cadences = dict(self._stream_cadences)
        old_plot_dates = {
            key: value.copy() for key, value in self._plot_dates_by_id.items()
        }
        old_sorted = dict(self._time_series_sorted)
        old_chart_state = {
            "dates": self.dates.copy(),
            "opens": self.opens.copy(),
            "highs": self.highs.copy(),
            "lows": self.lows.copy(),
            "closes": self.closes.copy(),
            "volume": self.volume.copy(),
            "index": self.index.copy(),
        }
        old_axis_labels = (
            list(self.X1.labels),
            list(self.X1.labels_coord),
            list(self.X1.labels_major),
            self.X1.keep_default_ticks,
            self.X1.no_gridlines,
        )
        old_adapter_data = adapter.capture()
        candidate_dates: dict[str, np.ndarray] = {}
        previous_source_timestamp = None
        candidate_map = self._gap_manager.time_map
        map_snapshot = None

        if new_timestamp is not None:
            current_source_dates = np.asarray(registration.series.source_dates, dtype=float)
            if current_source_dates.size == 0:
                raise ValueError("Cannot append to an empty series")
            current_plot_dates = self._plot_dates_by_id.get(
                series_id,
                np.asarray(registration.series.source_dates, dtype=float),
            )
            if selected_source_append:
                previous_source_timestamp = float(current_source_dates[-1])
                if self._gap_manager.time_is_collapsed:
                    if self._gap_manager.time_map is None:
                        raise RuntimeError("Collapsed chart has no time map")
                    plotted_timestamp = self._gap_manager.time_map.project_tail_append(
                        timestamp=new_timestamp,
                        interval=cadence,
                        spacing=spacing,
                        query=new_timestamp,
                        in_gap="next",
                    )
                else:
                    plotted_timestamp = new_timestamp
                candidate_dates[series_id] = np.append(current_plot_dates, plotted_timestamp)
                if self._gap_manager.time_is_collapsed and spacing == "gap":
                    rebuilt_indicators = (
                        {instance.registration_id for instance in self.indicator_instances.values()}
                        if series_id == "candles" else set()
                    )
                    for follower_id, follower in self._time_series.items():
                        if follower_id == series_id or follower_id in rebuilt_indicators:
                            continue
                        source_dates = np.asarray(follower.series.source_dates, dtype=float)
                        old_dates = old_plot_dates.get(follower_id, source_dates)
                        if self._time_series_sorted.get(follower_id, False):
                            suffix_start = int(
                                np.searchsorted(source_dates, previous_source_timestamp, side="right")
                            )
                            affected = slice(suffix_start, None)
                            affected_sources = source_dates[suffix_start:]
                        else:
                            affected = source_dates > previous_source_timestamp
                            affected_sources = source_dates[affected]
                        projected = candidate_map.project_tail_append_many(
                            timestamp=new_timestamp,
                            interval=cadence,
                            spacing=spacing,
                            queries=affected_sources,
                            in_gap=follower.in_gap,
                        )
                        next_dates = old_dates.copy()
                        next_dates[affected] = projected
                        candidate_dates[follower_id] = next_dates
            else:
                plotted_timestamp = new_timestamp
                if self._gap_manager.time_is_collapsed and self._gap_manager.time_map is not None:
                    plotted_timestamp = float(self._gap_manager.time_map.project(
                        new_timestamp,
                        in_gap=registration.in_gap,
                    ))
                candidate_dates[series_id] = np.append(current_plot_dates, plotted_timestamp)
            prepared["dates"] = candidate_dates[series_id]
            if series_id == "candles":
                prepared["source_dates"] = np.append(current_source_dates, new_timestamp)
        else:
            candidate_dates[series_id] = np.asarray(prepared["dates"], dtype=float).copy()

        prepared_indicator_states = None
        if series_id == "candles" and self._indicator_manager.indicator_ids:
            prepared_indicator_states = self._indicator_manager.prepare_candle_state(prepared)

        manager_dates = old_manager[0]
        if selected_source_append and (
            self._gap_manager.stream_source_id not in (None, series_id)
            or manager_dates is None
            or manager_dates.size == 0
            or float(manager_dates[-1]) != previous_source_timestamp
        ):
            manager_dates = np.asarray(registration.series.source_dates, dtype=float).copy()

        rollback_errors: list[Exception] = []
        try:
            if selected_source_append:
                self._gap_manager.dates_real = manager_dates
                self._gap_manager.stream_source_id = series_id
                self._gap_manager.stream_interval = cadence
                map_snapshot = self._gap_manager.append_source_timestamp(
                    new_timestamp,
                    source_id=series_id,
                    interval=cadence,
                    spacing=spacing,
                    use_local_time=self._time_locator_use_local_time,
                )
            adapter.publish(prepared)
            if series_id == "candles" and prepared_indicator_states is not None:
                self._indicator_manager.publish_candle_state(
                    prepared,
                    prepared_results=prepared_indicator_states,
                )
            for follower_id, projected in candidate_dates.items():
                if follower_id == series_id:
                    self._plot_dates_by_id[follower_id] = projected.copy()
                    continue
                follower_registration = self._time_series[follower_id]
                incremental_setter = getattr(
                    follower_registration.mutation_adapter,
                    "set_plot_dates_incremental",
                    None,
                )
                if (
                    selected_source_append
                    and self._gap_manager.time_is_collapsed
                    and spacing == "gap"
                    and callable(incremental_setter)
                ):
                    incremental_setter(projected)
                else:
                    follower_registration.series.set_plot_dates(projected)
                self._plot_dates_by_id[follower_id] = projected.copy()
            if selected_source_append and self._gap_manager.time_is_collapsed and spacing == "gap":
                self._refresh_registered_tools()
            if "candles" in candidate_dates:
                self.dates = candidate_dates["candles"].copy()
            if series_id == "candles":
                self.opens = np.asarray(prepared["opens"], dtype=float).copy()
                self.highs = np.asarray(prepared["highs"], dtype=float).copy()
                self.lows = np.asarray(prepared["lows"], dtype=float).copy()
                self.closes = np.asarray(prepared["closes"], dtype=float).copy()
                self.volume = np.asarray(prepared["volumes"], dtype=float).copy()
                if new_timestamp is not None:
                    next_index = len(self.index) if self._index_is_default else new_timestamp
                    if not self._index_is_default and all(isinstance(value, str) for value in self.index):
                        next_index = str(new_timestamp)
                    self.index = np.append(self.index, next_index)
            if (
                selected_source_append
                and self._gap_manager.time_is_collapsed
                and self._last_axis_resize_info is not None
            ):
                self.axes_resize_callback(None, None, [self._last_axis_resize_info])
            self.context.viewport.wake(full_refresh=True)
        except Exception as original_error:
            if map_snapshot is not None and old_manager[2] is not None:
                try:
                    old_manager[2].rollback_source_append(map_snapshot)
                except Exception as exc:
                    rollback_errors.append(exc)
            try:
                adapter.publish(old_adapter_data)
            except Exception as exc:
                rollback_errors.append(exc)
            if series_id == "candles" and prepared_indicator_states is not None:
                try:
                    self._indicator_manager.publish_candle_state(old_adapter_data)
                except Exception as exc:
                    rollback_errors.append(exc)
            for follower_id in candidate_dates:
                if follower_id == series_id:
                    continue
                original_dates = old_plot_dates[follower_id]
                try:
                    follower_registration = self._time_series[follower_id]
                    incremental_setter = getattr(
                        follower_registration.mutation_adapter,
                        "set_plot_dates_incremental",
                        None,
                    )
                    if callable(incremental_setter):
                        incremental_setter(original_dates)
                    else:
                        follower_registration.series.set_plot_dates(original_dates)
                except Exception as exc:
                    rollback_errors.append(exc)
            (
                self._gap_manager.dates_real,
                self._gap_manager.time_is_collapsed,
                self._gap_manager.time_map,
                self._gap_manager.stream_source_id,
                self._gap_manager.stream_interval,
            ) = old_manager
            self._stream_cadences = old_cadences
            self._plot_dates_by_id = old_plot_dates
            self._time_series_sorted = old_sorted
            self.dates = old_chart_state["dates"]
            self.opens = old_chart_state["opens"]
            self.highs = old_chart_state["highs"]
            self.lows = old_chart_state["lows"]
            self.closes = old_chart_state["closes"]
            self.volume = old_chart_state["volume"]
            self.index = old_chart_state["index"]
            try:
                (
                    self.X1.labels,
                    self.X1.labels_coord,
                    self.X1.labels_major,
                    self.X1.keep_default_ticks,
                    self.X1.no_gridlines,
                ) = old_axis_labels
            except Exception as exc:
                rollback_errors.append(exc)
            if self._gap_manager.time_is_collapsed:
                try:
                    self._refresh_registered_tools()
                except Exception as exc:
                    rollback_errors.append(exc)
            if rollback_errors:
                raise RuntimeError(
                    "Streaming mutation failed and one or more rollback steps also failed: "
                    + "; ".join(str(error) for error in rollback_errors)
                ) from original_error
            raise

        self._stream_cadences[series_id] = cadence
        if new_timestamp is not None:
            self._time_series_sorted[series_id] = True

    def append_sample(self, series_id: str, *, timestamp: float, **values) -> None:
        if series_id not in self._time_series:
            raise ValueError(f"Unknown time series ID: {series_id!r}")
        registration = self._time_series[series_id]
        adapter = registration.mutation_adapter
        if adapter is None:
            raise TypeError(f"Time series {series_id!r} does not support mutation")
        candidate = finite_timestamp(timestamp)
        cadence = self._stream_interval(series_id, cache=False)
        source_dates = np.asarray(registration.series.source_dates, dtype=float)
        if source_dates.size == 0:
            raise ValueError("Cannot append to an empty series")
        spacing = classify_append_spacing(float(source_dates[-1]), candidate, cadence)
        if spacing == "short":
            raise ValueError("Appended timestamp must be at least one cached interval after the latest sample")
        normalized = self._normalize_sample_values(series_id, values, append=True)
        prepared = adapter.prepare_append(candidate, normalized)
        if series_id == "candles":
            self._validate_candle_arrays(prepared)
        self._publish_stream_mutation(
            series_id,
            adapter,
            prepared,
            new_timestamp=candidate,
            spacing=spacing,
            cadence=cadence,
        )

    def update_last_sample(self, series_id: str, **values) -> None:
        if series_id not in self._time_series:
            raise ValueError(f"Unknown time series ID: {series_id!r}")
        registration = self._time_series[series_id]
        adapter = registration.mutation_adapter
        if adapter is None:
            raise TypeError(f"Time series {series_id!r} does not support mutation")
        cadence = self._stream_interval(series_id, cache=False)
        if np.asarray(registration.series.source_dates, dtype=float).size == 0:
            raise ValueError("Cannot update the latest value of an empty series")
        normalized = self._normalize_sample_values(series_id, values, append=False)
        prepared = adapter.prepare_update(normalized)
        if series_id == "candles":
            self._validate_candle_arrays(prepared)
        self._publish_stream_mutation(
            series_id,
            adapter,
            prepared,
            new_timestamp=None,
            spacing=None,
            cadence=cadence,
        )

    def check_last_candle(self, timestamp: float) -> tuple[bool, float | None]:
        return self.check_last_sample("candles", timestamp)

    def append_candle(
        self,
        *,
        timestamp: float,
        open: float,
        high: float,
        low: float,
        close: float,
        volume: float | None = None,
    ) -> None:
        values = {"open": open, "high": high, "low": low, "close": close}
        if volume is not None:
            values["volume"] = volume
        self.append_sample("candles", timestamp=timestamp, **values)

    def update_last_candle(
        self,
        *,
        open: float | None = None,
        high: float | None = None,
        low: float | None = None,
        close: float | None = None,
        volume: float | None = None,
    ) -> None:
        values = {
            name: value
            for name, value in (
                ("open", open),
                ("high", high),
                ("low", low),
                ("close", close),
                ("volume", volume),
            )
            if value is not None
        }
        self.update_last_sample("candles", **values)

    def add_history_listener(self, listener: Callable[[], None]) -> None:
        if callable(listener) and listener not in self._drawing_history_listeners:
            self._drawing_history_listeners.append(listener)

    def remove_history_listener(self, listener: Callable[[], None]) -> None:
        if listener in self._drawing_history_listeners:
            self._drawing_history_listeners.remove(listener)

    def _notify_history_changed(self) -> None:
        self._sync_context_menu_state()
        for listener in tuple(self._drawing_history_listeners):
            try:
                listener()
            except Exception:
                pass

    def _reserved_drawing_ids(self) -> set[str]:
        reserved = set()
        for entry in self._drawing_history.entries:
            for change in entry.changes:
                reserved.add(change.id)
        return reserved

    def clear_history(self) -> None:
        self._drawing_history.clear()
        self._notify_history_changed()

    def show_drawing_history(self) -> object:
        if self._drawing_history_dialog is not None:
            try:
                self._drawing_history_dialog._open()
            except Exception:
                pass
            return self._drawing_history_dialog
        from ._drawing_history_dialog import DrawingHistoryDialog
        self._drawing_history_dialog = DrawingHistoryDialog(self)
        self.add_history_listener(self._refresh_drawing_history_dialog)
        return self._drawing_history_dialog

    def _refresh_drawing_history_dialog(self) -> None:
        if self._drawing_history_dialog is not None:
            self._drawing_history_dialog.refresh()

    def dispose_drawing_history_dialog(self) -> None:
        if self._drawing_history_dialog is not None:
            self._drawing_history_dialog.dispose()
            self._drawing_history_dialog = None

    def suspend_history(self):
        from contextlib import contextmanager

        @contextmanager
        def suspended():
            if self._history_suspended:
                yield self
                return
            self._history_suspended = True
            self._suspend_changed = False
            try:
                yield self
            finally:
                self._history_suspended = False
                if self._suspend_changed:
                    self._drawing_history.clear()
                    self._notify_history_changed()
                self._suspend_changed = False

        return suspended()

    def _record_drawing_changes(self, label: str, changes: list[DrawingChange]) -> bool:
        if self._history_suspended:
            self._suspend_changed |= any(change.before != change.after for change in changes)
            return False
        if self._applying_history:
            return False
        changed = self._drawing_history.record(label, changes)
        if changed:
            self._notify_history_changed()
        return changed

    def _notify_drawing_committed(self, tool: InteractiveTool) -> None:
        if self._applying_history:
            return
        from ._chart_state import capture_drawing
        after = capture_drawing(tool)
        before = self._committed_record_cache.get(tool.tool_id)
        index = self._tools.index(tool)
        if before is not None:
            if self._history_suspended and before != after:
                self._suspend_changed = True
            change = DrawingChange(tool.tool_id, index, before, after)
            if self._group_edit_changes is not None:
                if before != after:
                    self._group_edit_changes.append(change)
            else:
                self._record_drawing_changes(f"Edit {tool.tool_id}", [change])
            self._committed_record_cache[tool.tool_id] = after

    def _select_clicked_drawing(self, tool: InteractiveTool, *, ctrl: bool) -> None:
        _ACTIVE_CHARTS[self.context] = self
        if ctrl:
            self.toggle_drawing_selection(tool.tool_id)
        else:
            self.select_drawing(tool.tool_id)

    def _begin_drawing_drag(self, tool: InteractiveTool, is_handle: bool, ctrl: bool) -> None:
        self._active_drag = True
        _ACTIVE_CHARTS[self.context] = self
        self._group_drag_backups = {}
        if tool.tool_id not in self._selected_tool_ids:
            if ctrl:
                self.toggle_drawing_selection(tool.tool_id)
            else:
                self.select_drawing(tool.tool_id)
        if not is_handle:
            for selected in self._tools:
                if selected.tool_id in self._selected_tool_ids:
                    self._group_drag_backups[selected.tool_id] = (
                        selected.plot_geometry,
                        selected.source_geometry,
                    )

    def apply_group_move_delta(self, dx: float, dy: float) -> bool:
        if len(self._selected_tool_ids) < 2:
            return False
        proposed = {}
        try:
            for tool in self._tools:
                if tool.tool_id not in self._selected_tool_ids:
                    continue
                if not isinstance(tool, RangeBoxTool):
                    continue
                start_plot, start_source = self._group_drag_backups.get(
                    tool.tool_id,
                    (tool.plot_geometry, tool.source_geometry),
                )
                if dx == 0 and dy == 0:
                    source = start_source
                else:
                    proposed_plot = _box_geometry_from_values(
                        start_plot.left_time + dx,
                        start_plot.bottom + dy,
                        start_plot.right_time + dx,
                        start_plot.top + dy,
                    )
                    source = tool._source_geometry_from_plot(proposed_plot)
                tool._validate_geometry(source)
                proposed[tool.tool_id] = (source, tool._project_geometry(source))
        except (TypeError, ValueError, OverflowError):
            return False
        for tool_id, (source, plot) in proposed.items():
            tool = next(item for item in self._tools if item.tool_id == tool_id)
            tool._source_geometry = source
            tool._plot_geometry = plot
            tool._sync_draw_items()
        return True

    def commit_group_move(self) -> None:
        if len(self._selected_tool_ids) < 2:
            return
        from ._chart_state import capture_drawing
        self._group_edit_changes = changes = []
        try:
            for tool in self._tools:
                if tool.tool_id not in self._group_drag_backups:
                    continue
                if self._committed_record_cache.get(tool.tool_id) != capture_drawing(tool):
                    tool._emit_geometry_committed(tool.source_geometry)
        finally:
            self._group_edit_changes = None
        self._record_drawing_changes(
            f"Move {len(changes)} drawings",
            changes,
        )

    def select_drawing(self, tool_id: str) -> None:
        self._selected_tool_ids = [tool_id]
        self._sync_selection_visuals()

    def toggle_drawing_selection(self, tool_id: str) -> None:
        if tool_id in self._selected_tool_ids:
            self._selected_tool_ids.remove(tool_id)
        else:
            self._selected_tool_ids.append(tool_id)
        self._sync_selection_visuals()

    def clear_drawing_selection(self) -> None:
        self._selected_tool_ids = []
        self._sync_selection_visuals()

    def _sync_selection_visuals(self) -> None:
        selected = set(self._selected_tool_ids)
        for tool in self._tools:
            tool.selected = tool.tool_id in selected

    def _prune_selection(self) -> None:
        live = {tool.tool_id for tool in self._tools}
        self._selected_tool_ids = [tool_id for tool_id in self._selected_tool_ids if tool_id in live]
        self._sync_selection_visuals()

    def _apply_drawing_record(self, record: dict[str, object] | None, index: int) -> None:
        from ._chart_state import restore_drawing
        if record is None:
            for tool in tuple(self._tools):
                if tool.tool_id in {change.id for entry in () for change in ()}:
                    pass
            return
        restore_drawing(self, record, index)

    def undo(self) -> bool:
        if self._active_drag or not self._drawing_history.undo_available():
            return False
        entry = self._drawing_history.entries[self._drawing_history.position - 1]
        self._applying_history = True
        try:
            self._apply_history_entry(entry.changes, backwards=True)
            self._drawing_history.position -= 1
        finally:
            self._applying_history = False
            self._prune_selection()
            self._notify_history_changed()
        return True

    def redo(self) -> bool:
        if self._active_drag or not self._drawing_history.redo_available():
            return False
        entry = self._drawing_history.entries[self._drawing_history.position]
        self._applying_history = True
        try:
            self._apply_history_entry(entry.changes, backwards=False)
            self._drawing_history.position += 1
        finally:
            self._applying_history = False
            self._prune_selection()
            self._notify_history_changed()
        return True

    def _apply_history_entry(self, changes, *, backwards: bool) -> None:
        target = lambda change: change.before if backwards else change.after
        removals = [change for change in changes if target(change) is None]
        restorations = [change for change in changes if target(change) is not None]
        for change in removals:
            self._apply_history_change(change, None)
        for change in sorted(restorations, key=lambda item: item.index):
            self._apply_history_change(change, target(change))

    def _apply_history_change(self, change: DrawingChange, record: dict[str, object] | None) -> None:
        existing = next((tool for tool in self._tools if tool.tool_id == change.id), None)
        if existing is not None and record is not None and record["kind"] == existing.tool_kind:
            if (isinstance(existing, RangeBoxTool)
                    and existing.y_axis.name == record["display"]["y_axis"]):
                display = record["display"]
                existing._y_axis = getattr(dcg.Axis, display["y_axis"])
                existing._anchor_tooltips_enabled = bool(record["options"]["anchor_tooltips_enabled"])
                existing._hit_size = float(record["options"]["hit_size"])
                existing._min_source_width = float(record["options"]["min_source_width"])
                existing._min_source_height = float(record["options"]["min_source_height"])
                existing._source_geometry = existing._validate_geometry(
                    RangeBoxGeometry(**record["geometry"])
                )
                for name in ("line_color", "hover_line_color", "active_line_color",
                             "fill_color", "hover_fill_color", "active_fill_color"):
                    setattr(existing, f"_{name}", dcg.color_as_int(tuple(record["display"][name])))
                existing.refresh_projection()
                existing._selection_visual_changed()
                from ._chart_state import capture_drawing
                self._committed_record_cache[existing.tool_id] = capture_drawing(existing)
                return
        if existing is not None:
            existing.dispose()
            self._tools.remove(existing)
            self._tool_ids.remove(existing.tool_id)
            self._committed_record_cache.pop(existing.tool_id, None)
        if record is not None:
            from ._chart_state import restore_drawing
            restore_drawing(self, record, change.index)
        self._prune_selection()

    def jump_to(self, position: int) -> bool:
        if self._active_drag:
            return False
        if position == self._drawing_history.position:
            return True
        if position < 0 or position > len(self._drawing_history.entries):
            return False
        while self._drawing_history.position > position:
            self.undo()
        while self._drawing_history.position < position:
            self.redo()
        return True

    def delete_drawing(self, tool_id: str) -> bool:
        tool = next((item for item in self._tools if item.tool_id == tool_id), None)
        if tool is None:
            return False
        from ._chart_state import capture_drawing
        index = self._tools.index(tool)
        change = DrawingChange(tool_id, index, capture_drawing(tool), None)
        tool.dispose()
        self._tools.remove(tool)
        self._tool_ids.remove(tool_id)
        self._committed_record_cache.pop(tool_id, None)
        self._selected_tool_ids = [item for item in self._selected_tool_ids if item != tool_id]
        self._sync_selection_visuals()
        return self._record_drawing_changes(f"Delete {tool_id}", [change])

    def delete_selected_drawings(self) -> bool:
        if self._active_drag or not self._selected_tool_ids:
            return False
        from ._chart_state import capture_drawing
        changes = []
        for index, tool in enumerate(list(self._tools)):
            if tool.tool_id in self._selected_tool_ids:
                changes.append(DrawingChange(tool.tool_id, index, capture_drawing(tool), None))
        for change in changes:
            tool = next((item for item in self._tools if item.tool_id == change.id), None)
            if tool is not None:
                tool.dispose()
                self._tools.remove(tool)
                self._tool_ids.remove(tool.tool_id)
                self._committed_record_cache.pop(tool.tool_id, None)
        self.clear_drawing_selection()
        if changes:
            self._record_drawing_changes(
                f"Delete {len(changes)} drawing{'s' if len(changes) != 1 else ''}",
                changes,
            )
        return bool(changes)

    def copy_selected_drawings(self) -> tuple[dict[str, object], ...]:
        from ._chart_state import capture_drawing
        return tuple(
            capture_drawing(tool)
            for tool in self._tools
            if tool.tool_id in self._selected_tool_ids
        )

    def copy_drawings(self) -> tuple[dict[str, object], ...]:
        records = self.copy_selected_drawings()
        if records:
            _DRAWING_CLIPBOARD[self.context] = tuple(
                {**record, "geometry": dict(record["geometry"]),
                 "options": dict(record["options"]), "display": dict(record["display"])}
                for record in records
            )
        return records

    def cut_drawings(self) -> bool:
        records = self.copy_drawings()
        return bool(records) and self.delete_selected_drawings()

    def paste_drawings(self) -> tuple[InteractiveTool, ...]:
        if self.candlestick_plot is None:
            self._status("Cannot paste drawings: no candles are loaded")
            return ()
        records = _DRAWING_CLIPBOARD.get(self.context)
        if not records:
            return ()
        from copy import deepcopy
        from ._chart_state import restore_drawing

        geometries = [record["geometry"] for record in records]
        left = min(float(g["left_time"]) for g in geometries)
        right = max(float(g["right_time"]) for g in geometries)
        bottom = min(float(g["bottom"]) for g in geometries)
        top = max(float(g["top"]) for g in geometries)
        x_min, x_max = float(self.X1.min), float(self.X1.max)
        y_min, y_max = float(self.Y1.min), float(self.Y1.max)
        inside = x_min <= left <= x_max or x_min <= right <= x_max
        count = _PASTE_COUNTS.get((id(self.context), tuple(r["id"] for r in records)), 0)

        if inside:
            dx = (x_max - x_min) * 0.02 * (count + 1)
            dy = (y_max - y_min) * 0.02 * (count + 1)
        else:
            dx = (x_min + (x_max - x_min) * 0.5) - (left + (right - left) * 0.5)
            dy = (y_min + (y_max - y_min) * 0.5) - (bottom + (top - bottom) * 0.5)

        changes = []
        pasted = []
        self.clear_drawing_selection()
        for record in records:
            clone = deepcopy(record)
            tool_id = self._next_tool_id(clone["kind"])
            clone["id"] = tool_id
            geometry = clone["geometry"]
            geometry["left_time"] = float(geometry["left_time"]) + dx
            geometry["right_time"] = float(geometry["right_time"]) + dx
            geometry["bottom"] = float(geometry["bottom"]) + dy
            geometry["top"] = float(geometry["top"]) + dy
            index = len(self._tools)
            tool = restore_drawing(self, clone, index)
            pasted.append(tool)
            after = clone
            changes.append(DrawingChange(tool_id, index, None, after))
            self._selected_tool_ids.append(tool_id)
        self._sync_selection_visuals()
        _PASTE_COUNTS[(id(self.context), tuple(r["id"] for r in records))] = count + 1
        self._record_drawing_changes(
            f"Paste {len(pasted)} drawing{'s' if len(pasted) != 1 else ''}",
            changes,
        )
        return tuple(pasted)

    def _status(self, message: str) -> None:
        if callable(getattr(self, "_on_status", None)):
            try:
                self._on_status(message)
            except Exception:
                pass

    def route_keyboard_shortcuts(
        self,
        *,
        ctrl_z: bool = False,
        ctrl_y: bool = False,
        ctrl_shift_z: bool = False,
        ctrl_c: bool = False,
        ctrl_x: bool = False,
        ctrl_v: bool = False,
        delete: bool = False,
    ) -> bool:
        if self._active_drag:
            return False
        try:
            if getattr(self.context, "is_any_item_active", lambda: False)():
                return False
        except Exception:
            pass
        if ctrl_z:
            return self.undo()
        if ctrl_y or ctrl_shift_z:
            return self.redo()
        if ctrl_c:
            self.copy_drawings()
            return True
        if ctrl_x:
            return self.cut_drawings()
        if ctrl_v:
            return bool(self.paste_drawings())
        if delete:
            return self.delete_selected_drawings()
        return False

    def process_context_keyboard(self) -> bool:
        active = _ACTIVE_CHARTS.get(self.context)
        if active is not self:
            return False
        ctrl = (
            self.context.is_key_down(dcg.Key.LEFTCTRL)
            or self.context.is_key_down(dcg.Key.RIGHTCTRL)
        )
        try:
            if getattr(self.context, "is_any_item_active", lambda: False)():
                return False
        except Exception:
            pass
        if ctrl and self.context.is_key_pressed(dcg.Key.Z, repeat=False):
            shift = (
                self.context.is_key_down(dcg.Key.LEFTSHIFT)
                or self.context.is_key_down(dcg.Key.RIGHTSHIFT)
            )
            return self.redo() if shift else self.undo()
        if ctrl and self.context.is_key_pressed(dcg.Key.Y, repeat=False):
            return self.redo()
        if ctrl and self.context.is_key_pressed(dcg.Key.C, repeat=False):
            self.copy_drawings()
            return True
        if ctrl and self.context.is_key_pressed(dcg.Key.X, repeat=False):
            return self.cut_drawings()
        if ctrl and self.context.is_key_pressed(dcg.Key.V, repeat=False):
            return bool(self.paste_drawings())
        delete_key = getattr(dcg.Key, "DELETE", getattr(dcg.Key, "DEL", None))
        if delete_key is not None and self.context.is_key_pressed(delete_key, repeat=False):
            return self.delete_selected_drawings()
        return False

    def register_tool(self, tool: InteractiveTool) -> InteractiveTool:
        if not isinstance(tool, InteractiveTool):
            raise TypeError("tool must implement InteractiveTool")
        if tool.tool_id in self._tool_ids:
            raise ValueError(f"Tool ID is already registered: {tool.tool_id!r}")
        self._tools.append(tool)
        self._tool_ids.add(tool.tool_id)
        if not getattr(tool, "disposed", False):
            try:
                from ._chart_state import capture_drawing
                self._committed_record_cache[tool.tool_id] = capture_drawing(tool)
            except Exception:
                # Generic tools remain usable until a persistence operation
                # requires a registered capture handler.
                pass
        return tool

    def _refresh_registered_tools(self) -> None:
        for tool in self._tools:
            tool.refresh_projection()

    def _next_tool_id(self, tool_kind: str) -> str:
        while True:
            candidate = f"{tool_kind}-{self._next_tool_number}"
            self._next_tool_number += 1
            reserved = self._reserved_drawing_ids()
            if candidate not in self._tool_ids and candidate not in reserved:
                return candidate

    def _require_candles_loaded(self) -> PlotCandleStick:
        if self.candlestick_plot is None:
            raise RuntimeError("Cannot add a range box before candles are loaded")
        return self.candlestick_plot

    def _default_box_geometry(self) -> RangeBoxGeometry:
        candle_plot = self._require_candles_loaded()
        source_dates = np.asarray(candle_plot.source_dates, dtype=float)
        if source_dates.size == 0:
            raise RuntimeError("Cannot add a range box before candles are loaded")
        data_x_min = float(np.min(source_dates))
        data_x_max = float(np.max(source_dates))

        x_min_plot = float(self.X1.min)
        x_max_plot = float(self.X1.max)
        view_x_usable = np.isfinite(x_min_plot) and np.isfinite(x_max_plot) and x_min_plot != x_max_plot
        if view_x_usable:
            x_min_source = self.expand_cursor_plot_x_to_real_time(min(x_min_plot, x_max_plot))
            x_max_source = self.expand_cursor_plot_x_to_real_time(max(x_min_plot, x_max_plot))
        else:
            x_min_source = data_x_min
            x_max_source = data_x_max

        if x_min_source == x_max_source:
            cadence = 60.0
            if source_dates.size > 1:
                spacing = np.diff(source_dates)
                spacing = spacing[np.isfinite(spacing) & (spacing > 0)]
                if spacing.size:
                    cadence = float(np.median(spacing))
            center_time = float(source_dates[source_dates.size // 2])
            x_min_source = center_time - cadence * 2.0
            x_max_source = center_time + cadence * 2.0

        y_axis = candle_plot.y_axis
        y_axis_obj = getattr(self, y_axis.name)
        y_min_axis = float(y_axis_obj.min)
        y_max_axis = float(y_axis_obj.max)
        view_y_usable = np.isfinite(y_min_axis) and np.isfinite(y_max_axis) and y_min_axis != y_max_axis
        if view_y_usable:
            y_min = min(y_min_axis, y_max_axis)
            y_max = max(y_min_axis, y_max_axis)
        else:
            y_min = float(np.min(self.lows))
            y_max = float(np.max(self.highs))
        if y_min == y_max:
            y_min -= 1.0
            y_max += 1.0

        x_span = x_max_source - x_min_source
        y_span = y_max - y_min
        default_x_span = max(x_span * 0.2, 1.0)
        default_y_span = max(y_span * 0.2, 0.01)
        x_center = x_min_source + x_span * 0.5
        y_center = y_min + y_span * 0.5
        return RangeBoxGeometry(
            left_time=x_center - default_x_span * 0.5,
            bottom=y_center - default_y_span * 0.5,
            right_time=x_center + default_x_span * 0.5,
            top=y_center + default_y_span * 0.5,
        )

    def add_box(
        self,
        sender=None,
        app_data=None,
        user_data=None,
        *,
        tool_id: str | None = None,
        left_time: float | None = None,
        bottom: float | None = None,
        right_time: float | None = None,
        top: float | None = None,
        geometry: RangeBoxGeometry | None = None,
        y_axis: dcg.Axis | None = None,
        on_geometry_changing=None,
        on_geometry_committed=None,
        anchor_tooltips_enabled: bool | None = None,
        hit_size: float = 18.0,
        min_source_width: float = 1.0,
        min_source_height: float = 0.01,
    ) -> RangeBoxTool:
        candle_plot = self._require_candles_loaded()
        if geometry is not None and any(value is not None for value in (left_time, bottom, right_time, top)):
            raise ValueError("Specify either geometry or explicit box coordinates, not both")
        if geometry is None:
            explicit_values = (left_time, bottom, right_time, top)
            if all(value is None for value in explicit_values):
                geometry = self._default_box_geometry()
            elif any(value is None for value in explicit_values):
                raise ValueError("Explicit box creation requires left_time, bottom, right_time, and top")
            else:
                geometry = RangeBoxGeometry(
                    left_time=float(left_time),
                    bottom=float(bottom),
                    right_time=float(right_time),
                    top=float(top),
                )

        resolved_tool_id = self._next_tool_id("range-box") if tool_id is None else tool_id
        if tool_id is not None and resolved_tool_id in self._reserved_drawing_ids():
            raise ValueError(f"Tool ID is reserved by drawing history: {resolved_tool_id!r}")
        resolved_y_axis = candle_plot.y_axis if y_axis is None else y_axis
        resolved_anchor_tooltips = self.anchor_tooltips_enabled if anchor_tooltips_enabled is None else anchor_tooltips_enabled

        box = RangeBoxTool(
            self,
            tool_id=resolved_tool_id,
            geometry=geometry,
            y_axis=resolved_y_axis,
            on_geometry_changing=on_geometry_changing,
            on_geometry_committed=on_geometry_committed,
            anchor_tooltips_enabled=resolved_anchor_tooltips,
            hit_size=hit_size,
            min_source_width=min_source_width,
            min_source_height=min_source_height,
        )
        try:
            self.register_tool(box)
        except Exception:
            box.dispose()
            raise
        from ._chart_state import capture_drawing
        after = capture_drawing(box)
        self._record_drawing_changes("Add " + box.tool_id, [
            DrawingChange(box.tool_id, len(self._tools) - 1, None, after)
        ])
        return box

    def remove_all_boxes(self) -> None:
        if not self._tools:
            return
        from ._chart_state import capture_drawing
        changes = []
        before_tools = list(self._tools)
        for index, tool in enumerate(before_tools):
            if isinstance(tool, RangeBoxTool):
                changes.append(DrawingChange(
                    tool.tool_id, index, capture_drawing(tool), None
                ))
        if not changes:
            return
        remaining_tools: list[InteractiveTool] = []
        remaining_ids: set[str] = set()
        for tool in self._tools:
            if isinstance(tool, RangeBoxTool):
                tool.dispose()
                self._committed_record_cache.pop(tool.tool_id, None)
                continue
            remaining_tools.append(tool)
            remaining_ids.add(tool.tool_id)
        self._tools = remaining_tools
        self._tool_ids = remaining_ids
        self._prune_selection()
        self._record_drawing_changes(
            f"Delete {len(changes)} drawing{'s' if len(changes) != 1 else ''}",
            changes,
        )

    def get_box_snapshots(self) -> tuple[RangeBoxDiagnosticSnapshot, ...]:
        return tuple(box.diagnostic_snapshot() for box in self.boxes)

    @staticmethod
    def _format_box_snapshot(snapshot: RangeBoxDiagnosticSnapshot) -> str:
        source = snapshot.source_geometry
        plot = snapshot.plot_geometry
        return (
            f"{snapshot.tool_id} ({snapshot.tool_kind})\n"
            f"  source: left={source.left_time:.3f} right={source.right_time:.3f} bottom={source.bottom:.4f} top={source.top:.4f}\n"
            f"  plot:   left={plot.left_time:.3f} right={plot.right_time:.3f} bottom={plot.bottom:.4f} top={plot.top:.4f}"
        )

    def print_boxes(self) -> str:
        snapshots = self.get_box_snapshots()
        if not snapshots:
            text = "No range boxes."
            print(text)
            self._set_status(text)
            return text
        text = "\n".join(self._format_box_snapshot(snapshot) for snapshot in snapshots)
        print(text)
        self._set_status(text)
        return text

    def unregister_time_series(self, series_id: str) -> None:
        if series_id not in self._time_series:
            raise ValueError(f"Unknown time series ID: {series_id!r}")
        was_source = series_id == self._collapse_source_id
        if was_source:
            self.restore_time_chart()
        previous = self._time_series[series_id]
        del self._time_series[series_id]
        self._datum_clicks.registration_changed(previous)
        self._plot_dates_by_id.pop(series_id, None)
        self._time_series_sorted.pop(series_id, None)
        self._stream_cadences.pop(series_id, None)
        if was_source:
            self._collapse_source_id = None
        self._sync_context_menu_state()

    def restore_time_chart(self) -> None:
        for registration in self._time_series.values():
            registration.series.restore_source_dates()
        source_dates = None
        if self._collapse_source_id in self._time_series:
            source_dates = np.asarray(
                self._time_series[self._collapse_source_id].series.source_dates,
                dtype=float,
            )
        self._gap_manager.reset(source_dates)
        if (
            self._collapse_source_id is not None
            and self._collapse_source_id in self._stream_cadences
        ):
            self._gap_manager.stream_source_id = self._collapse_source_id
            self._gap_manager.stream_interval = self._stream_cadences[self._collapse_source_id]
        self._plot_dates_by_id = {
            series_id: np.asarray(registration.series.source_dates, dtype=float).copy()
            for series_id, registration in self._time_series.items()
        }
        candle_registration = self._time_series.get("candles")
        if candle_registration is not None:
            self.dates = np.asarray(candle_registration.series.source_dates, dtype=float).copy()
        self._refresh_registered_tools()
        if self._last_axis_resize_info is not None:
            self.axes_resize_callback(None, None, [self._last_axis_resize_info])
        self.context.viewport.wake(full_refresh=True)
        self._sync_context_menu_state()

    @staticmethod
    def _format_spec_to_dict(spec) -> dict[str, object]:
        return {
            "date_fmt": int(spec.date_fmt),
            "time_fmt": int(spec.time_fmt),
            "use_24_hour": bool(spec.use_24_hour),
            "use_iso8601": bool(spec.use_iso8601),
        }

    def _get_unit_for_range(self, span_seconds: float) -> int:
        cutoffs = self.time_unit_range_cutoffs
        for i in range(min(len(cutoffs), locator_time3.TIME_COUNT)):
            if span_seconds <= cutoffs[i]:
                return i
        return locator_time3.TIME_YR

    _UNIT_NAMES: tuple[str, ...] = ("US", "MS", "S", "MIN", "HR", "DAY", "MO", "YR")

    def get_last_resize_time_format_info(self) -> dict[str, object]:
        return dict(self._last_resize_time_format_info)

    @property
    def inject_boundary_ticks(self) -> bool:
        """Compatibility alias for date-context label repair."""
        return self._apply_date_context_labels

    @inject_boundary_ticks.setter
    def inject_boundary_ticks(self, value: bool) -> None:
        self.apply_date_context_labels = value

    @property
    def apply_date_context_labels(self) -> bool:
        """Whether sparse date context should be added to existing x labels."""
        return self._apply_date_context_labels

    @apply_date_context_labels.setter
    def apply_date_context_labels(self, value: bool) -> None:
        self._apply_date_context_labels = bool(value)
        self.X1.fit()
        self._sync_context_menu_state()

    @property
    def label_overlap_debug(self) -> bool:
        """Whether the label-overlap diagnostic overlay is enabled."""
        return self._label_overlap_debug

    @label_overlap_debug.setter
    def label_overlap_debug(self, value: bool) -> None:
        value = bool(value)
        if value == self._label_overlap_debug:
            return
        self._label_overlap_debug = value
        if value:
            self._ensure_diag_series()
        if self._diag_extents_series is not None:
            self._diag_extents_series.show = value
            self._publish_diag("extents", rebuild=True)
        if self._diag_overlaps_series is not None:
            self._diag_overlaps_series.show = value
            self._publish_diag("overlaps", rebuild=True)
        self._refresh_diag_x()
        self._sync_context_menu_state()

    @property
    def boundary_tick_debug(self) -> bool:
        """Compatibility alias for the date-context diagnostic overlay."""
        return self._date_context_debug

    @boundary_tick_debug.setter
    def boundary_tick_debug(self, value: bool) -> None:
        self.date_context_debug = value

    @property
    def date_context_debug(self) -> bool:
        """Whether the date-context label diagnostic overlay is enabled."""
        return self._date_context_debug

    @date_context_debug.setter
    def date_context_debug(self, value: bool) -> None:
        value = bool(value)
        if value == self._date_context_debug:
            return
        self._date_context_debug = value
        if value:
            self._ensure_diag_series()
        if self._diag_date_context_series is not None:
            self._diag_date_context_series.show = value
            self._publish_diag("date_context", rebuild=True)
        self._refresh_diag_x()
        self._sync_context_menu_state()

    def _format_debug_text(self) -> str:
        """Build a compact multiline debug string from the last resize info and tick counts."""
        info = self._last_resize_time_format_info
        if not info:
            return ""
        u0 = int(info.get("unit0", -1))
        u1 = int(info.get("unit1", -1))
        u0_name = self._UNIT_NAMES[u0] if 0 <= u0 < len(self._UNIT_NAMES) else str(u0)
        u1_name = self._UNIT_NAMES[u1] if 0 <= u1 < len(self._UNIT_NAMES) else str(u1)
        fmt0 = info.get("fmt0", {})
        fmt1 = info.get("fmt1", {})
        fmtf = info.get("fmtf", {})
        tc = self._last_tick_counts
        lines = [
            f"unit0={u0_name}  unit1={u1_name}  collapsed={info.get('collapsed', False)}",
            f"span={info.get('span_seconds', 0):.1f}s  px={info.get('pixels', 0):.0f}  span/100px={info.get('span_per_100px', 0):.2f}",
            f"fmt0: date={fmt0.get('date_fmt')} time={fmt0.get('time_fmt')}",
            f"fmt1: date={fmt1.get('date_fmt')} time={fmt1.get('time_fmt')}",
            f"fmtf: date={fmtf.get('date_fmt')} time={fmtf.get('time_fmt')}",
            f"ticks: L0={tc.get('level0', 0)} L1={tc.get('level1', 0)} total={tc.get('total', 0)}",
            f"labels_rendered={tc.get('labels_rendered', 0)}",
        ]
        if tc.get("date_context_labels", 0) > 0:
            lines.append(f"date_context_labels={tc['date_context_labels']}")
        if tc.get("overlap_count", 0) > 0:
            lines.append(
                f"overlaps: {tc['overlap_count']}  total_width={tc.get('overlap_total_width', 0):.2f}"
            )
        return "\n".join(lines)

    def _compute_label_extents(
        self,
        labels: list[str],
        coords: list[float],
        is_major_flags: list[bool],
        scaling_factor: float,
    ) -> list[tuple[float, float, bool]]:
        """Return (x_start, x_end, is_major) for each label using text-width measurement."""
        measure = getattr(self._time_locator, "measure_text_width_px", None)
        char_px = self._time_locator_char_px
        extents: list[tuple[float, float, bool]] = []
        for label, coord, is_major in zip(labels, coords, is_major_flags):
            if measure is not None:
                width_px = measure(label)
            else:
                width_px = len(label) * char_px
            half_w = (width_px * scaling_factor) / 2.0
            extents.append((coord - half_w, coord + half_w, is_major))
        return extents

    @staticmethod
    def _detect_label_overlaps(
        extents: list[tuple[float, float, bool]],
    ) -> list[tuple[float, float, int, int]]:
        """Scan sorted extents for adjacent overlaps.

        Returns (overlap_start, overlap_end, index_a, index_b) for each collision.
        """
        sorted_entries = sorted(
            [(i, xs, xe) for i, (xs, xe, _) in enumerate(extents)],
            key=lambda t: t[1],
        )
        overlaps: list[tuple[float, float, int, int]] = []
        for k in range(len(sorted_entries) - 1):
            i, _, xe_a = sorted_entries[k]
            j, xs_b, xe_b = sorted_entries[k + 1]
            if xe_a > xs_b:
                overlaps.append((xs_b, min(xe_a, xe_b), i, j))
        return overlaps

    def _ensure_diag_series(self) -> None:
        """Lazily create passive digital flags ahead of application plot items."""
        axes = (dcg.Axis.X1, dcg.Axis.Y1)
        empty_x = np.array([], dtype=np.float64)
        empty_y = np.array([], dtype=np.float64)
        first_plot_item = next((child for child in self.children if isinstance(child, dcg.plotElement)), None)
        for name, label, enabled in (
            ("extents", "##diag_extents", self._label_overlap_debug),
            ("overlaps", "##diag_overlaps", self._label_overlap_debug),
            ("date_context", "##diag_date_context_labels", self._date_context_debug),
        ):
            attr = f"_diag_{name}_series"
            if getattr(self, attr) is not None:
                continue
            style = dcg.ThemeStyleImPlot(self.context, line_weight=1, digital_bit_height=0,
                                         digital_bit_gap=0, no_scaling=True, no_rounding=True)
            theme = dcg.ThemeList(self.context)
            dcg.ThemeColorImPlot(self.context, parent=theme, fill=_DIAG_COLORS[name])
            style.parent = theme
            series = dcg.PlotDigital(self.context, parent=self, X=empty_x, Y=empty_y, label=label,
                                     axes=axes, no_legend=True, ignore_fit=True, theme=theme, show=enabled)
            if first_plot_item is not None:
                series.attach_before(first_plot_item)
            setattr(self, attr, series)
            self._diag_styles[name] = style
            self._diag_x[name] = ()
        if self._diag_layer is None:
            self._diag_layer = dcg.DrawInPlot(self.context, parent=self, axes=axes,
                                              no_legend=True, ignore_fit=True, show=False)
            if first_plot_item is not None:
                self._diag_layer.attach_before(first_plot_item)
        self._refresh_diag_display()

    def _diag_y_range(self, info=None):
        axis = self.Y1
        if not axis.enabled:
            return None
        bounds = (float(axis.min), float(axis.max))
        if not axis.state.visible and not axis.no_initial_fit and bounds == (0.0, 1.0) and info is not None:
            bounds = (float(info[0]), float(info[1]))
        if not all(math.isfinite(value) for value in bounds) or bounds[0] >= bounds[1]:
            return None
        if not axis.state.visible and not axis.no_initial_fit and bounds == (0.0, 1.0):
            return None
        if axis.scale == dcg.AxisScale.LOG10 and bounds[0] <= 0:
            return None
        return bounds

    def _refresh_diag_display(self, y_info=None) -> None:
        if not self._diag_styles:
            return
        bounds = self._diag_y_range(y_info)
        height = float(self.state.content_region_avail[1])
        if not math.isfinite(height) or height <= 0:
            height = 0.0
        key = (bounds, self.Y1.scale, self.Y1.invert, height)
        if key == self._diag_display_key:
            return
        self._diag_display_key = key
        offsets = self._diag_offsets()
        for name, style in self._diag_styles.items():
            # PlotDigital interprets Y as a multiplier of this pixel height, not
            # as price data. Stack diagnostics in compact lanes and cancel the
            # final offset so application digital series stay unaffected.
            style.digital_bit_height = 0.0 if self.Y1.invert else _DIAG_BIT_HEIGHT
            style.digital_bit_gap = 0.0 if self.Y1.invert else (
                -offsets[name] - _DIAG_BIT_HEIGHT if name == next(reversed(offsets), None) else _DIAG_BIT_GAP
            )
            self._publish_diag(name)
        self._position_diag_layer()

    def _diag_offsets(self):
        offsets = {}
        offset = 0.0
        for name in _DIAG_COLORS:
            enabled = self._date_context_debug if name == "date_context" else self._label_overlap_debug
            if enabled and len(self._diag_x.get(name, ())) > 1:
                offsets[name] = offset
                offset += _DIAG_BIT_HEIGHT + _DIAG_BIT_GAP
        return offsets

    def _publish_diag(self, name, *, rebuild=False) -> None:
        series = getattr(self, f"_diag_{name}_series")
        enabled = self._date_context_debug if name == "date_context" else self._label_overlap_debug
        x = self._diag_x.get(name, ()) if enabled and self._diag_display_key is not None and self._diag_display_key[0] is not None else ()
        series.X = np.asarray(x, dtype=np.float64)
        fraction = 0.65 if name == "date_context" else 1.0
        series.Y = np.tile((fraction, 0.0), len(x) // 2)
        if rebuild and self._diag_layer is not None:
            for rect in self._diag_rects.get(name, ()):
                rect.delete_item()
            self._diag_rects[name] = [
                dcg.DrawRect(self.context, parent=self._diag_layer, pmin=(x[i], 0), pmax=(x[i + 1], 1),
                             color=0, fill=_DIAG_COLORS[name], thickness=0)
                for i in range(0, len(x), 2)
            ]
            if self._diag_layer.children:
                ordered = [rect for key in _DIAG_COLORS for rect in self._diag_rects.get(key, ())]
                self._diag_layer.children = ordered
            self._diag_display_key = None
            self._refresh_diag_display()
            self._position_diag_layer()

    def _position_diag_layer(self) -> None:
        if self._diag_layer is None:
            return
        key = self._diag_display_key
        self._diag_layer.show = bool(key is not None and key[0] is not None and key[2] and key[3] > 0
                                     and (self._label_overlap_debug or self._date_context_debug))
        if not self._diag_layer.show:
            return
        bounds = key[0]
        offsets = self._diag_offsets()
        for name, rects in self._diag_rects.items():
            if name not in offsets:
                continue
            pixels = _DIAG_BIT_HEIGHT * (0.65 if name == "date_context" else 1.0)
            bottom = self._diag_y_fraction(bounds, offsets[name] / key[3])
            top = self._diag_y_fraction(bounds, (offsets[name] + pixels) / key[3])
            for rect in rects:
                rect.pmin = (rect.pmin[0], bottom)
                rect.pmax = (rect.pmax[0], top)

    def _diag_y_fraction(self, bounds, fraction):
        lo, hi = bounds
        if self.Y1.scale == dcg.AxisScale.LOG10:
            return 10.0 ** (math.log10(hi) - fraction * (math.log10(hi) - math.log10(lo)))
        if self.Y1.scale == dcg.AxisScale.SYMLOG:
            lo_scale, hi_scale = 2 * math.asinh(lo / 2), 2 * math.asinh(hi / 2)
            return 2 * math.sinh((hi_scale - fraction * (hi_scale - lo_scale)) / 2)
        return hi - fraction * (hi - lo)

    def _refresh_diag_x(self) -> None:
        if self._last_axis_resize_info is not None:
            self.axes_resize_callback(None, None, [self._last_axis_resize_info])

    def get_time_format_config(self) -> dict[str, object]:
        return {
            "unit_range_cutoffs": tuple(self.time_unit_range_cutoffs),
            "level0": [self._format_spec_to_dict(spec) for spec in self.time_format_level0],
            "level1": [self._format_spec_to_dict(spec) for spec in self.time_format_level1],
            "level1_first": [self._format_spec_to_dict(spec) for spec in self.time_format_level1_first],
        }

    def _apply_custom_x_labels(self, labels, coords, *, majors=None, no_gridlines=False) -> None:
        self.X1.keep_default_ticks = False
        self.X1.labels = labels
        self.X1.labels_coord = coords
        if majors is not None:
            self.X1.labels_major = majors
        self.X1.no_gridlines = no_gridlines

    def set_data(
        self,
        *,
        dates,
        opens,
        highs,
        lows,
        closes,
        index=None,
        volume=None,
        volume_kwargs: dict | None = None,
        candle_label: str = "Stock Price",
        candle_weight: float = 0.1,
        time_formatter=None,
        candle_y_axis: dcg.Axis = dcg.Axis.Y1,
    ) -> None:
        old_present = self.candlestick_plot is not None
        old_candle_state = None
        if old_present:
            old_candle_state = {
                "dates": np.asarray(self.candlestick_plot.dates, dtype=float).copy(),
                "source_dates": np.asarray(self.candlestick_plot.source_dates, dtype=float).copy(),
                "opens": np.asarray(self.candlestick_plot.opens, dtype=float).copy(),
                "highs": np.asarray(self.candlestick_plot.highs, dtype=float).copy(),
                "lows": np.asarray(self.candlestick_plot.lows, dtype=float).copy(),
                "closes": np.asarray(self.candlestick_plot.closes, dtype=float).copy(),
                "volumes": np.asarray(self.candlestick_plot.volumes, dtype=float).copy(),
                "raw_volumes": self.candlestick_plot.raw_volumes,
                "y_axis": getattr(self.candlestick_plot, "y_axis", dcg.Axis.Y1),
                "index": np.asarray(self.index).copy(),
                "index_is_default": bool(self._index_is_default),
            }

        new_dates = np.asarray(dates, dtype=float)
        new_opens = np.asarray(opens, dtype=float)
        new_highs = np.asarray(highs, dtype=float)
        new_lows = np.asarray(lows, dtype=float)
        new_closes = np.asarray(closes, dtype=float)
        new_volume = np.zeros_like(new_dates, dtype=float) if volume is None else np.asarray(volume, dtype=float)
        raw_volume = np.full_like(new_dates, np.nan) if volume is None else new_volume
        prepared_indicator_states = None
        if self._indicator_manager.indicator_ids:
            prepared = {
                "dates": new_dates.copy(),
                "source_dates": new_dates.copy(),
                "opens": new_opens.copy(),
                "highs": new_highs.copy(),
                "lows": new_lows.copy(),
                "closes": new_closes.copy(),
                "volumes": new_volume.copy(),
            }
            prepared_indicator_states = self._indicator_manager.prepare_candle_state(prepared)

        if self._gap_manager.time_is_collapsed:
            self.restore_time_chart()
        self._stream_cadences.clear()
        self.dates = new_dates
        self.opens = new_opens
        self.highs = new_highs
        self.lows = new_lows
        self.closes = new_closes
        self.index = np.asarray(index, dtype=object) if index is not None else np.arange(self.dates.shape[0])
        self._index_is_default = index is None
        self.volume = new_volume

        if time_formatter is None:
            time_formatter = "auto"

        try:
            if self.candlestick_plot is None:
                with self:
                    self.candlestick_plot = PlotCandleStick(
                        self.context,
                        dates=self.dates,
                        source_dates=self.dates,
                        opens=self.opens,
                        closes=self.closes,
                        lows=self.lows,
                        highs=self.highs,
                        volumes=self.volume,
                        raw_volumes=raw_volume,
                        volume_kwargs=(volume_kwargs or {}),
                        label=candle_label,
                        weight=candle_weight,
                        time_formatter=time_formatter,
                        y_axis=candle_y_axis,
                    )
            else:
                self.candlestick_plot.y_axis = candle_y_axis
                self.candlestick_plot.update_all(
                    dates=self.dates,
                    source_dates=self.dates,
                    opens=self.opens,
                    closes=self.closes,
                    lows=self.lows,
                    highs=self.highs,
                    volumes=self.volume,
                    raw_volumes=raw_volume,
                )
            if prepared_indicator_states is not None:
                prepared = {
                    "dates": new_dates.copy(),
                    "source_dates": new_dates.copy(),
                    "opens": new_opens.copy(),
                    "highs": new_highs.copy(),
                    "lows": new_lows.copy(),
                    "closes": new_closes.copy(),
                    "volumes": new_volume.copy(),
                }
                self._indicator_manager.publish_candle_state(
                    prepared,
                    prepared_results=prepared_indicator_states,
                )
        except Exception as original_error:
            rollback_errors = []
            if old_present and old_candle_state is not None:
                try:
                    self.dates = old_candle_state["dates"]
                    self.opens = old_candle_state["opens"]
                    self.highs = old_candle_state["highs"]
                    self.lows = old_candle_state["lows"]
                    self.closes = old_candle_state["closes"]
                    self.volume = old_candle_state["volumes"]
                    self.index = old_candle_state["index"]
                    self._index_is_default = old_candle_state["index_is_default"]
                    self.candlestick_plot.y_axis = old_candle_state["y_axis"]
                    self.candlestick_plot.update_all(
                        dates=old_candle_state["dates"],
                        source_dates=old_candle_state["source_dates"],
                        opens=old_candle_state["opens"],
                        closes=old_candle_state["closes"],
                        lows=old_candle_state["lows"],
                        highs=old_candle_state["highs"],
                        volumes=old_candle_state["volumes"],
                        raw_volumes=old_candle_state["raw_volumes"],
                    )
                    self._indicator_manager.publish_candle_state(old_candle_state)
                    self._gap_manager.reset(old_candle_state["source_dates"])
                except Exception as exc:
                    rollback_errors.append(exc)
            if rollback_errors:
                raise RuntimeError(
                    "Candle replacement failed and rollback also failed: "
                    + "; ".join(str(error) for error in rollback_errors)
                ) from original_error
            raise

        candle_adapter = _CandleSeriesAdapter(self.candlestick_plot, self)
        self.register_time_series(
            "candles",
            candle_adapter,
            replace="candles" in self._time_series,
            mutation_adapter=candle_adapter,
        )
        if self._collapse_source_id is None:
            self._collapse_source_id = "candles"
        self._gap_manager.reset(self.dates)
        self._refresh_registered_tools()
        self._sync_context_menu_state()

        self._apply_custom_x_labels(
            [str(i) for i in self.index],
            self.dates,
            no_gridlines=[False] * len(self.index),
        )

    def add_gaps_chunks_GUI(self, sender=None, app_data=None, user_data=None) -> None:
        if self._collapse_source_id is None:
            self._set_status("Select a collapse source before inspecting gaps.")
            return
        source_dates = self._time_series[self._collapse_source_id].series.source_dates
        report = self._gap_manager.build_gaps_report(np.asarray(source_dates, dtype=float))
        if not report.gaps:
            self._set_status("No gaps or chunks found.")
            return
        print(report.gaps)
        self._set_status(report.text)

    def collapse_time_chart(self, sender=None, app_data=None, user_data=None, *, debug: bool = True) -> None:
        self._collapse_registered_series(debug=debug, vectorized=False)

    def _collapse_registered_series(self, *, debug: bool, vectorized: bool) -> None:
        if not self.allow_time_collapse:
            self._set_status("Time collapse is unavailable for this elapsed-time chart.")
            self._sync_context_menu_state()
            return
        if self._gap_manager.time_is_collapsed:
            self._set_status("Time is already collapsed. Reload data to collapse again.")
            self._sync_context_menu_state()
            return
        if self._collapse_source_id is None:
            self._set_status("Select a collapse source before collapsing time.")
            self._sync_context_menu_state()
            return

        start_time = time.time()
        source = self._time_series[self._collapse_source_id]
        source_dates = np.asarray(source.series.source_dates, dtype=float)
        collapse_method = (
            self._gap_manager.collapse_dates_vectorized
            if vectorized
            else self._gap_manager.collapse_dates
        )
        base_step = self._stream_cadences.get(self._collapse_source_id)
        try:
            collapse_method(
                source_dates,
                use_local_time=self._time_locator_use_local_time,
                debug=debug,
                base_step=base_step,
            )
        except Exception as exc:
            self.restore_time_chart()
            self._set_status(f"Time collapse failed: {exc}")
            self._sync_context_menu_state()
            raise
        if self._gap_manager.time_map is None:
            self.restore_time_chart()
            self._set_status("Could not build a time-collapse map from the selected source.")
            self._sync_context_menu_state()
            return

        projections = {
            series_id: self._gap_manager.time_map.project_many(
                np.asarray(registration.series.source_dates, dtype=float),
                in_gap=registration.in_gap,
            )
            for series_id, registration in self._time_series.items()
        }
        for registration in self._time_series.values():
            if callable(getattr(registration.series, "set_time_projection", None)):
                registration.series.set_time_projection(
                    lambda timestamp, entry=registration: self._gap_manager.time_map.project(
                        timestamp, in_gap=entry.in_gap)
                )
        try:
            for series_id, dates in projections.items():
                self._time_series[series_id].series.set_plot_dates(dates)
                self._plot_dates_by_id[series_id] = np.asarray(dates, dtype=float).copy()
            self._refresh_registered_tools()
            if self._last_axis_resize_info is not None:
                self.axes_resize_callback(None, None, [self._last_axis_resize_info])
        except Exception:
            self.restore_time_chart()
            raise

        if "candles" in projections:
            self.dates = projections["candles"].copy()

        elapsed = time.time() - start_time
        status_msg = f"Time collapse took {elapsed:.4f} seconds."
        if debug and self._gap_manager.time_map is not None:
            dump_text = self._gap_manager.time_map.debug_dump(limit=16)
            status_msg = f"{status_msg}\n\n{dump_text}"
        self._set_status(status_msg)
        self.context.viewport.wake(full_refresh=True)
        self._sync_context_menu_state()

    def collapse_time_chart_vec(self, sender=None, app_data=None, user_data=None, *, debug: bool = True) -> None:
        self._collapse_registered_series(debug=debug, vectorized=True)

    def load_horizontal_bars(
        self,
        sender=None,
        app_data=None,
        user_data=None,
        *,
        num_bars: int = 200,
        x_min: float = 0.5 * 100000,
        x_max: float = 3.0 * 100000,
        value_space: str = "data",
        normalized_max_fraction: float = 0.35,
    ) -> None:
        if not hasattr(dcg, "PlotColorBars"):
            raise RuntimeError(
                "Horizontal bar rendering requires a DearCyGui build that "
                "provides dcg.PlotColorBars"
            )
        if value_space not in ("data", "normalized"):
            raise ValueError("value_space must be 'data' or 'normalized'")

        if len(self.lows) > 0 and len(self.highs) > 0:
            y_min = float(np.min(self.lows))
            y_max = float(np.max(self.highs))
        else:
            y_min = 0.0
            y_max = 100.0

        X, Y = _generate_sample_bar_data(
            num_bars=num_bars,
            y_min=y_min,
            y_max=y_max,
            x_min=x_min,
            x_max=x_max,
        )
        if value_space == "normalized" and len(X):
            X = np.maximum(np.asarray(X, dtype=float), 0.0)
            maximum = float(np.max(X))
            X = X / maximum if maximum > 0.0 else np.zeros_like(X)

        if self.horizontal_bars is None:
            bar_id = "horizontal-bars"
            number = 2
            while bar_id in self._time_series:
                bar_id = f"horizontal-bars-{number}"
                number += 1
            with self:
                self.horizontal_bars = dcg.PlotColorBars(
                    self.context,
                    X=X,
                    Y=Y,
                    colors=(180, 0, 220, 120),
                    label="Horizontal Bars",
                    horizontal=True,
                    anchor="axis_max",
                    value_space=value_space,
                    normalized_max_fraction=normalized_max_fraction,
                    weight=_horizontal_bar_weight(Y),
                    ignore_fit=True,
                    axes=(dcg.Axis.X1, dcg.Axis.Y1),
                )
            self._horizontal_bars_id = bar_id
            self._set_status(f"Loaded {num_bars} horizontal bars")
        else:
            self.horizontal_bars.X = []
            self.horizontal_bars.Y = []
            self.horizontal_bars.value_space = value_space
            self.horizontal_bars.normalized_max_fraction = normalized_max_fraction
            self.horizontal_bars.weight = _horizontal_bar_weight(Y)
            self.horizontal_bars.X = X
            self.horizontal_bars.Y = Y
            self._set_status(f"Updated {num_bars} horizontal bars")

    def _date_context_spec_for_unit(self, unit0: int):
        if unit0 <= locator_time3.TIME_HR:
            return locator_time3.DateTimeSpec(locator_time3.DATE_DAY_MO, locator_time3.TIMEFMT_NONE)
        if unit0 == locator_time3.TIME_DAY:
            return locator_time3.DateTimeSpec(locator_time3.DATE_MO_YR, locator_time3.TIMEFMT_NONE)
        if unit0 == locator_time3.TIME_MO:
            return locator_time3.DateTimeSpec(locator_time3.DATE_YR, locator_time3.TIMEFMT_NONE)
        return None

    def _expand_x_axis_time(self, x: float) -> float:
        time_map = self._gap_manager.time_map
        if self._gap_manager.time_is_collapsed and time_map is not None:
            return time_map._expand_for_axis(x)
        return x

    def _format_date_context_label(
        self,
        x: float,
        spec,
        *,
        use_local_time: bool,
        use_24_hour: bool,
        use_iso8601: bool,
    ) -> str:
        t_real = self._expand_x_axis_time(x)
        return locator_time3.format_datetime(
            locator_time3.ImPlotTime.from_double(t_real),
            spec,
            use_local_time=use_local_time,
            use_24_hour=use_24_hour,
            use_iso8601=use_iso8601,
        )

    def _apply_date_context_label_repair(
        self,
        by_pos: dict[int, dict[str, object]],
        *,
        min_time: float,
        max_time: float,
        scaling_factor: float | None,
        unit0: int,
        use_local_time: bool,
        use_24_hour: bool,
        use_iso8601: bool,
    ) -> list[float]:
        """Add sparse date context to already-rendered x-label positions."""
        if not by_pos or scaling_factor is None or scaling_factor <= 0:
            return []

        spec = self._date_context_spec_for_unit(unit0)
        if spec is None:
            return []

        entries = sorted(by_pos.values(), key=lambda entry: float(entry["pos"]))
        candidate_entries = [
            entry for entry in entries
            if entry.get("major") is None and entry.get("minor") is not None
        ]
        if not candidate_entries:
            return []

        max_gap = max(float(self.date_context_max_gap_px) * scaling_factor, 1.0)
        min_spacing = max(float(self.date_context_min_spacing_px) * scaling_factor, 0.0)
        major_positions = [float(entry["pos"]) for entry in entries if entry.get("major") is not None]
        anchors = [float(min_time), *major_positions, float(max_time)]
        anchors = sorted(dict.fromkeys(int(round(pos)) for pos in anchors))

        repaired_positions: list[float] = []
        used_keys: set[int] = set()

        for left_key, right_key in zip(anchors, anchors[1:]):
            left = float(left_key)
            right = float(right_key)
            gap = right - left
            if gap <= max_gap:
                continue

            repair_count = max(1, int(gap // max_gap))
            for i in range(repair_count):
                target = left + gap * float(i + 1) / float(repair_count + 1)
                choices = [
                    entry for entry in candidate_entries
                    if left < float(entry["pos"]) < right
                    and int(round(float(entry["pos"]))) not in used_keys
                    and all(abs(float(entry["pos"]) - pos) >= min_spacing for pos in repaired_positions)
                    and all(abs(float(entry["pos"]) - pos) >= min_spacing for pos in major_positions)
                ]
                if not choices:
                    continue

                chosen = min(choices, key=lambda entry: abs(float(entry["pos"]) - target))
                pos = float(chosen["pos"])
                chosen["major"] = self._format_date_context_label(
                    pos,
                    spec,
                    use_local_time=use_local_time,
                    use_24_hour=use_24_hour,
                    use_iso8601=use_iso8601,
                )
                used_keys.add(int(round(pos)))
                repaired_positions.append(pos)

        return repaired_positions

    def axes_resize_callback(self, sender, target, data) -> None:
        for series in getattr(self, "_quote_composites", ()):
            series._update_glyphs()
        x_axis_info = data[0]
        y_axis_info = data[1] if len(data) > 1 else None
        min_time = float(x_axis_info[0])
        max_time = float(x_axis_info[1])
        scaling_factor = float(x_axis_info[2]) if len(x_axis_info) >= 3 else None
        self._last_axis_resize_info = (min_time, max_time)
        if scaling_factor is not None:
            self._last_axis_resize_info += (scaling_factor,)

        span = abs(max_time - min_time)
        if scaling_factor is not None and np.isfinite(scaling_factor) and scaling_factor > 0:
            pixels = span / scaling_factor
        else:
            pixels = 800.0
        if not np.isfinite(pixels) or pixels <= 0:
            pixels = 800.0

        span_per_100px = span / (pixels / 100.0) if pixels > 0 else span
        unit0 = self._get_unit_for_range(span_per_100px)
        unit1 = min(unit0 + 1, locator_time3.TIME_COUNT - 1)
        fmt0 = self.time_format_level0[unit0]
        fmt1 = self.time_format_level1[unit1]
        fmtf = self.time_format_level1_first[unit1]

        self._last_resize_time_format_info = {
            "min_time": min_time,
            "max_time": max_time,
            "span_seconds": span,
            "pixels": pixels,
            "span_per_100px": span_per_100px,
            "unit0": int(unit0),
            "unit1": int(unit1),
            "fmt0": self._format_spec_to_dict(fmt0),
            "fmt1": self._format_spec_to_dict(fmt1),
            "fmtf": self._format_spec_to_dict(fmtf),
            "collapsed": bool(self._gap_manager.time_is_collapsed and self._gap_manager.time_map is not None),
        }

        ticks = self._time_locator(min_time, max_time, pixels)

        date_context_positions: list[float] = []
        use_local_time = bool(getattr(self._time_locator, "use_local_time", True))
        use_24_hour = bool(getattr(self._time_locator, "use_24_hour", False))
        use_iso8601 = bool(getattr(self._time_locator, "use_iso8601", False))

        if self._gap_manager.time_is_collapsed and self._gap_manager.time_map is not None:
            relabeled: list[locator_time3.Tick] = []
            last_major_label: str | None = None
            # Reformat each generated tick from collapsed coordinates back to real-time labels.
            # Level-0 ticks are minor labels; level-1 ticks are major labels with de-dup logic.
            for tk in sorted(ticks, key=lambda t: float(t.pos)):
                pos = float(tk.pos)
                tp = locator_time3.ImPlotTime.from_double(self._expand_x_axis_time(pos))

                if tk.level == 0:
                    label = locator_time3.format_datetime(
                        tp,
                        fmt0,
                        use_local_time=use_local_time,
                        use_24_hour=use_24_hour,
                        use_iso8601=use_iso8601,
                    )
                    relabeled.append(
                        locator_time3.Tick(
                            pos=float(tk.pos),
                            level=0,
                            major=bool(tk.major),
                            show_label=bool(tk.show_label),
                            label=(label if tk.show_label else None),
                        )
                    )
                else:
                    spec = fmtf if last_major_label is None else fmt1
                    label = locator_time3.format_datetime(
                        tp,
                        spec,
                        use_local_time=use_local_time,
                        use_24_hour=use_24_hour,
                        use_iso8601=use_iso8601,
                    )
                    show1 = bool(tk.show_label)
                    if (
                        show1
                        and last_major_label is not None
                        and locator_time3.time_label_same_suffix(last_major_label, label)
                    ):
                        show1 = False
                    relabeled.append(
                        locator_time3.Tick(
                            pos=float(tk.pos),
                            level=1,
                            major=bool(tk.major),
                            show_label=show1,
                            label=(label if show1 else None),
                        )
                    )
                    if show1:
                        last_major_label = label

            ticks = relabeled

        # Group labels by (rounded) x-position so overlapping major/minor ticks can be
        # merged into a single rendered label entry at that coordinate.
        by_pos: dict[int, dict[str, object]] = {}
        # Build major/minor buckets per position from the locator output.
        for t in ticks:
            if not t.show_label or t.label is None:
                continue
            key = int(round(float(t.pos)))
            entry = by_pos.get(key)
            if entry is None:
                entry = {"pos": float(t.pos), "major": None, "minor": None}
                by_pos[key] = entry
            # Old code:
            # is_major = bool(getattr(t, "major", False) or getattr(t, "level", 0) == 1)
            # Use tick level, not tick.major, to choose the label row.
            # In DearCyFi, level-1 is the upper major row and level-0 is the
            # lower minor row. A boundary tick can still be major=True while
            # living on level-0, so tick.major alone is not enough to pick the
            # rendered row.
            is_major = bool(getattr(t, "level", 0) == 1)
            if is_major:
                entry["major"] = t.label
            else:
                entry["minor"] = t.label

        if self._apply_date_context_labels:
            date_context_positions = self._apply_date_context_label_repair(
                by_pos,
                min_time=min_time,
                max_time=max_time,
                scaling_factor=scaling_factor,
                unit0=unit0,
                use_local_time=use_local_time,
                use_24_hour=use_24_hour,
                use_iso8601=use_iso8601,
            )

        labels = []
        coords = []
        majors = []
        extent_labels = []
        extent_coords = []
        # Convert grouped per-position labels into the final axis arrays.
        # A single x-position may carry both rows: upper major row first, then
        # lower minor row on the next line.
        for key in sorted(by_pos, key=lambda k: float(by_pos[k]["pos"])):
            entry = by_pos[key]
            major_label = entry["major"]
            minor_label = entry["minor"]
            if major_label is not None and minor_label is not None:
                if str(major_label) == str(minor_label):
                    label = f"{major_label}"
                else:
                    label = f"{major_label}\n{minor_label}"
            elif major_label is not None:
                label = f"{major_label}"
            elif minor_label is not None:
                label = f"{minor_label}"
            else:
                continue

            labels.append(label)
            coords.append(float(entry["pos"]))
            majors.append(bool(major_label is not None))
            if minor_label is not None:
                extent_labels.append(str(minor_label))
                extent_coords.append(float(entry["pos"]))

        self._apply_custom_x_labels(labels, coords, majors=majors, no_gridlines=False)

        # --- Label overlap diagnostic overlay ---
        overlap_count = 0
        overlap_total_width = 0.0
        if self._label_overlap_debug and scaling_factor is not None and scaling_factor > 0:
            self._ensure_diag_series()
            extents = self._compute_label_extents(extent_labels, extent_coords, [False] * len(extent_labels),
                                                  scaling_factor)
            overlaps = self._detect_label_overlaps(extents)
            overlap_count = len(overlaps)
            overlap_total_width = sum(oe - os for os, oe, _, _ in overlaps)

            # Build extents step-function arrays for all labels
            ext_x_parts: list[float] = []
            for xs, xe, _is_major in extents:
                ext_x_parts.extend([xs, xe])
            self._diag_x["extents"] = tuple(ext_x_parts)

            # Build overlaps step-function arrays
            ovl_x_parts: list[float] = []
            for os, oe, _, _ in overlaps:
                ovl_x_parts.extend([os, oe])
            self._diag_x["overlaps"] = tuple(ovl_x_parts)
            self._publish_diag("extents", rebuild=True)
            self._publish_diag("overlaps", rebuild=True)

        if self._date_context_debug and scaling_factor is not None and scaling_factor > 0:
            self._ensure_diag_series()
            pulse_half_width = scaling_factor * 2.0
            tick_x_parts: list[float] = []
            for x in date_context_positions:
                tick_x_parts.extend([x - pulse_half_width, x + pulse_half_width])
            self._diag_x["date_context"] = tuple(tick_x_parts)
            self._publish_diag("date_context", rebuild=True)

        if self._label_overlap_debug or self._date_context_debug:
            self._refresh_diag_display(y_axis_info)

        # Update tick counts for debug overlay
        n_l0 = sum(1 for t in ticks if t.level == 0)
        n_l1 = sum(1 for t in ticks if t.level == 1)
        self._last_tick_counts = {
            "level0": n_l0,
            "level1": n_l1,
            "total": len(ticks),
            "labels_rendered": len(labels),
            "overlap_count": overlap_count,
            "overlap_total_width": overlap_total_width,
            "date_context_labels": len(date_context_positions),
        }
        self.debug_text.value = self._format_debug_text()

