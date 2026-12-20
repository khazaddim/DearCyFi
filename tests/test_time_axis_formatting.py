from datetime import datetime, timezone

import dearcygui as dcg
import pytest

from dearcyfi import DearCyFi
from dearcyfi.PyTimeLocator import locator_time3 as locator


def timestamp(day):
    return datetime(2025, 7, day, tzinfo=timezone.utc).timestamp()


@pytest.mark.parametrize(
    ("date_format", "iso_label", "default_label"),
    [
        (locator.DATE_DAY_MO_YR, "2025-07-09", "7/9/25"),
        (locator.DATE_MO_YR, "2025-07", "Jul 2025"),
        (locator.DATE_DAY_MO, "07-09", "7/9"),
        (locator.DATE_MO, "07", "Jul"),
        (locator.DATE_YR, "2025", "2025"),
    ],
)
def test_date_formats_keep_year_first_without_abbreviation_dashes(date_format, iso_label, default_label):
    time = locator.ImPlotTime.from_double(timestamp(9))
    assert locator.format_date_part(time, date_format, use_local_time=False, use_iso8601=True) == iso_label
    assert locator.format_date_part(time, date_format, use_local_time=False, use_iso8601=False) == default_label


@pytest.mark.parametrize("repair", [False, True])
def test_iso_axis_labels_do_not_use_abbreviation_dashes(repair):
    chart = DearCyFi(
        dcg.Context(), prewarm=False, use_local_time=False, use_iso8601=True,
        apply_date_context_labels=repair,
    )
    start, end = timestamp(8), timestamp(31)
    chart.axes_resize_callback(None, None, [(start, end, (end - start) / 1742)])
    labels = dict(zip(chart.X1.labels_coord, chart.X1.labels))

    assert labels[timestamp(8)] == "2025\n07-08"
    assert labels[timestamp(9)] == "07-09"
    assert labels[timestamp(11)].splitlines()[-1] == "07-11"
    assert all("--" not in label for label in labels.values())
