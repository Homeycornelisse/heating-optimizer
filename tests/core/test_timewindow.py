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


# --------------------------------------------------------------- weekly (SYNTHETIC)

from heating_core.control.timewindow import normalize_week, weekly_state  # noqa: E402

WORKDAY = [["06:30", "08:30"], ["17:00", "22:30"]]
WEEK = [WORKDAY] * 5 + [[["08:00", "23:30"]], [["08:00", "22:00"]]]


def test_weekly_inside_and_between_blocks():
    mon_7 = datetime(2026, 11, 30, 7, 0, tzinfo=AMS)  # Monday
    assert weekly_state(mon_7, WEEK) == (True, datetime(2026, 11, 30, 8, 30, tzinfo=AMS))
    mon_12 = datetime(2026, 11, 30, 12, 0, tzinfo=AMS)
    assert weekly_state(mon_12, WEEK) == (False, datetime(2026, 11, 30, 17, 0, tzinfo=AMS))
    fri_23 = datetime(2026, 12, 4, 23, 0, tzinfo=AMS)  # Friday night -> Saturday 08:00
    assert weekly_state(fri_23, WEEK) == (False, datetime(2026, 12, 5, 8, 0, tzinfo=AMS))


def test_weekly_block_crossing_midnight_and_merging():
    week = [[] for _ in range(7)]
    week[5] = [["21:00", "00:00"]]  # Saturday until midnight
    week[6] = [["00:00", "02:00"], ["23:00", "01:00"]]  # Sunday continues, and again late
    sat_23 = datetime(2026, 12, 5, 23, 0, tzinfo=AMS)
    # merged with Sunday 00:00-02:00: one period until Sunday 02:00
    assert weekly_state(sat_23, week) == (True, datetime(2026, 12, 6, 2, 0, tzinfo=AMS))
    mon_0030 = datetime(2026, 12, 7, 0, 30, tzinfo=AMS)  # Sunday 23:00 block runs into Monday
    assert weekly_state(mon_0030, week) == (True, datetime(2026, 12, 7, 1, 0, tzinfo=AMS))


def test_weekly_empty_and_dst():
    assert weekly_state(datetime(2026, 11, 30, 12, 0, tzinfo=AMS), [[] for _ in range(7)]) == (False, None)
    # last Sunday of March 2027: 02:00 -> 03:00. A 01:00-09:00 block still ends at 09:00 local
    week = [[["01:00", "09:00"]] for _ in range(7)]
    on, nxt = weekly_state(datetime(2027, 3, 28, 4, 0, tzinfo=AMS), week)
    assert on and nxt == datetime(2027, 3, 28, 9, 0, tzinfo=AMS)


def test_normalize_week():
    assert normalize_week([[["7.00", "9:30"], ["06:00", "06:30"]]] + [[]] * 6)[0] == [["06:00", "06:30"], ["07:00", "09:30"]]
    for bad in ([[]] * 6, [[["07:00", "07:00"]]] + [[]] * 6, [[["x", "09:00"]]] + [[]] * 6, [[["07:00"]]] + [[]] * 6):
        with pytest.raises(ValueError):
            normalize_week(bad)
