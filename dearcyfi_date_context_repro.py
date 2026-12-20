"""Standalone DearCyFi x-axis date-context repro; copy this file to DearCyFi."""

import argparse
from datetime import datetime, timezone
from time import sleep

import dearcygui as dcg
from dearcyfi import DearCyFi, PlotEconometricSeries


def utc(value):
    return datetime.fromisoformat(value).replace(tzinfo=timezone.utc).timestamp()


def date_label(timestamp):
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%d")


START = "2025-07-08"
END = "2025-07-31"
AXIS_PIXELS = 1742


def make_chart(context, repair=True, iso8601=False):
    chart = DearCyFi(
        context, label="Date context repro (no candles)", width=-1, height=-100,
        use_local_time=False, use_iso8601=iso8601,
        apply_date_context_labels=repair,
    )
    chart.X1.label = "Publication date (UTC)"
    chart.Y1.label = "Value"
    set_axes_locked(chart, True)
    with chart:
        series = PlotEconometricSeries(
            context, label="Series", dates=[utc("2025-07-09"), utc("2025-07-29")],
            values=[1, 2], markers=True,
        )
    chart.register_time_series("series", series)
    return chart


def snapshot(chart, start=START, end=END, pixels=AXIS_PIXELS):
    start, end = utc(start), utc(end)
    chart.axes_resize_callback(None, None, [(start, end, (end - start) / pixels)])
    return list(zip(chart.X1.labels_coord, chart.X1.labels))


def show_snapshot(labels):
    for timestamp, label in labels:
        print(f"{date_label(timestamp)}  {label!r}")


def toggle_repair(chart, value):
    chart.apply_date_context_labels = value
    axis_info = chart._last_axis_resize_info
    if axis_info is not None:
        chart.axes_resize_callback(None, None, [axis_info])


def set_axes_locked(chart, value):
    for axis in (chart.X1, chart.Y1):
        axis.lock_min = value
        axis.lock_max = value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--headless", action="store_true", help="Print locator output without opening a viewport.")
    parser.add_argument("--repair", choices=("on", "off", "compare"), default="compare",
                        help="Date-context repair mode (default: compare).")
    parser.add_argument("--iso8601", action="store_true", help="Use year-first ISO date labels.")
    parser.add_argument("--start", default=START)
    parser.add_argument("--end", default=END)
    parser.add_argument("--pixels", type=int, default=AXIS_PIXELS, help="Headless axis width in pixels.")
    args = parser.parse_args()
    if args.pixels <= 0 or utc(args.start) >= utc(args.end):
        parser.error("pixels must be positive and start must be earlier than end")

    if args.headless:
        for repair in ((True, False) if args.repair == "compare" else (args.repair == "on",)):
            context = dcg.Context()
            chart = make_chart(context, repair=repair, iso8601=args.iso8601)
            labels = snapshot(chart, args.start, args.end, args.pixels)
            print(f"repair={'on' if repair else 'off'}; axis pixels={args.pixels}")
            show_snapshot(labels)
            print("diagnostic:", chart._last_tick_counts)
        return

    context = dcg.Context()
    context.viewport.initialize(title="DearCyFi date-context repro", width=args.pixels + 58, height=650)
    context.viewport.wait_for_input = False
    try:
        with dcg.Window(context, primary=True):
            dcg.Text(context, value="Screenshot scale: Jul 8-31, 2025; 1,742 axis pixels; no candles.")
            dcg.Text(context, value="Use the checkbox or the chart's Diagnostics menu to compare.")
            chart = make_chart(context, repair=args.repair != "off", iso8601=args.iso8601)
            dcg.Checkbox(
                context, label="Apply date-context labels",
                value=chart.apply_date_context_labels,
                callback=lambda _, target, value: toggle_repair(chart, value),
            )
            dcg.Checkbox(
                context, label="Lock axes (pan/zoom)", value=chart.X1.lock_min,
                callback=lambda _, target, value: set_axes_locked(chart, value),
            )
            dcg.Button(context, label="Reset screenshot range",
                       callback=lambda: set_range(chart, args.start, args.end))
        for _ in range(3):
            context.viewport.render_frame()
            sleep(0.01)
        set_range(chart, args.start, args.end)
        while context.running:
            try:
                context.viewport.render_frame()
            except KeyboardInterrupt:
                if context.running:
                    raise
                break
            sleep(0.01)
    finally:
        context.viewport.destroy()


def set_range(chart, start, end):
    chart.X1.min = utc(start)
    chart.X1.max = utc(end)


if __name__ == "__main__":
    main()
