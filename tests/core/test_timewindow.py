from datetime import datetime, time
from zoneinfo import ZoneInfo

import pytest
from heating_core.control.timewindow import comfort_window, parse_time_of_day

AMS = ZoneInfo("Europe/Amsterdam")


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("01:00", time(1, 0)), ("1.30", time(1, 30)), ("23:15:00", time(23, 15)),
     ("2026-12-01T07:45:00+01:00", time(7, 45)), ("unknown", None), ("25:00", None), ("", None)],
)
def test_parse_time_of_day(raw, expected):
    assert parse_time_of_day(raw) == expected


def test_window_after_midnight_like_sleep_coach():
    # bedtime 01:00, wake-up 09:30
    on, nxt = comfort_window(datetime(2026, 12, 1, 22, 0, tzinfo=AMS), time(1, 0), time(9, 30))
    assert on is False and nxt == datetime(2026, 12, 2, 1, 0, tzinfo=AMS)
    on, nxt = comfort_window(datetime(2026, 12, 2, 3, 0, tzinfo=AMS), time(1, 0), time(9, 30))
    assert on is True and nxt == datetime(2026, 12, 2, 9, 30, tzinfo=AMS)


def test_window_crossing_midnight():
    on, nxt = comfort_window(datetime(2026, 12, 1, 23, 30, tzinfo=AMS), time(23, 0), time(7, 0))
    assert on is True and nxt == datetime(2026, 12, 2, 7, 0, tzinfo=AMS)
    on, nxt = comfort_window(datetime(2026, 12, 2, 6, 59, tzinfo=AMS), time(23, 0), time(7, 0))
    assert on is True and nxt == datetime(2026, 12, 2, 7, 0, tzinfo=AMS)
    on, nxt = comfort_window(datetime(2026, 12, 2, 12, 0, tzinfo=AMS), time(23, 0), time(7, 0))
    assert on is False and nxt == datetime(2026, 12, 2, 23, 0, tzinfo=AMS)
