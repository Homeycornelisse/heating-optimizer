"""Comfort periods from two times of day (e.g. bedtime and wake-up time).

Used when the comfort period comes from other systems (a sleep coach, a
Homey variable) instead of a fixed schedule. Times may cross midnight
(23:00 → 07:00). Returns the same information a schedule entity gives: is it
comfort time now, and when does that change next.
"""

from __future__ import annotations

import re
from datetime import datetime, time, timedelta

_TIME_RE = re.compile(r"^\s*(\d{1,2})[:.](\d{2})(?::(\d{2}))?\s*$")


def parse_time_of_day(value: object) -> time | None:
    """Accept '01:00', '1.00', '01:00:00' or an ISO datetime string."""
    if isinstance(value, time):
        return value
    if isinstance(value, datetime):
        return value.timetz().replace(tzinfo=None)
    if not isinstance(value, str) or not value or value in ("unknown", "unavailable"):
        return None
    m = _TIME_RE.match(value)
    if m:
        h, mi = int(m.group(1)), int(m.group(2))
        if 0 <= h <= 23 and 0 <= mi <= 59:
            return time(h, mi)
        return None
    try:
        return datetime.fromisoformat(value).time()
    except ValueError:
        return None


def comfort_window(now_local: datetime, start: time, end: time) -> tuple[bool, datetime]:
    """(in comfort now, next change) for a daily window start → end (local time)."""
    if start == end:
        return False, now_local + timedelta(days=1)
    today = now_local.date()
    tz = now_local.tzinfo

    def at(day, t: time) -> datetime:
        return datetime.combine(day, t, tzinfo=tz)

    candidates = []
    for offset in (-1, 0, 1):
        day = today + timedelta(days=offset)
        s = at(day, start)
        e = at(day, end) if end > start else at(day + timedelta(days=1), end)
        candidates.append((s, e))
    for s, e in candidates:
        if s <= now_local < e:
            return True, e
    upcoming = min(s for s, _ in candidates if s > now_local)
    return False, upcoming


# ------------------------------------------------------------ weekly schedule
#
# A week is a list of 7 days (Monday = 0). Each day is a list of
# [start, end] blocks as "HH:MM". A block whose end is not after its start
# (22:00 → 07:00, or an end of 00:00) runs into the next day. Touching or
# overlapping blocks are merged, also across midnight, so "22:00-00:00" on
# Monday plus "00:00-07:00" on Tuesday is one comfort period.

Week = list[list[list[str]]]
DAY_KEYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
MAX_BLOCKS_PER_DAY = 6


def normalize_week(value: object) -> Week:
    """Validate a week from the panel; raises ValueError with a short reason."""
    if not isinstance(value, list) or len(value) != 7:
        raise ValueError("A week needs exactly 7 days")
    week: Week = []
    for day in value:
        if not isinstance(day, list) or len(day) > MAX_BLOCKS_PER_DAY:
            raise ValueError(f"A day holds at most {MAX_BLOCKS_PER_DAY} blocks")
        blocks: list[list[str]] = []
        for block in day:
            if not isinstance(block, (list, tuple)) or len(block) != 2:
                raise ValueError("A block is [start, end]")
            start, end = parse_time_of_day(block[0]), parse_time_of_day(block[1])
            if start is None or end is None:
                raise ValueError(f"Not a time: {block[0]!r} - {block[1]!r}")
            if start == end:
                raise ValueError("A block cannot start and end at the same time")
            blocks.append([start.strftime("%H:%M"), end.strftime("%H:%M")])
        blocks.sort()
        week.append(blocks)
    return week


def _week_intervals(now_local: datetime, week: Week) -> list[tuple[datetime, datetime]]:
    tz = now_local.tzinfo
    today = now_local.date()
    raw: list[tuple[datetime, datetime]] = []
    for offset in range(-1, 9):
        day = today + timedelta(days=offset)
        for a, b in week[day.weekday()]:
            start, end = parse_time_of_day(a), parse_time_of_day(b)
            if start is None or end is None or start == end:
                continue
            s = datetime.combine(day, start, tzinfo=tz)
            e = datetime.combine(day if end > start else day + timedelta(days=1), end, tzinfo=tz)
            raw.append((s, e))
    raw.sort()
    merged: list[tuple[datetime, datetime]] = []
    for s, e in raw:
        if merged and s <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], e))
        else:
            merged.append((s, e))
    return merged


def weekly_state(now_local: datetime, week: Week) -> tuple[bool, datetime | None]:
    """(in comfort now, next change) for a weekly schedule (local time).

    An empty week is valid: never comfort, no next change.
    """
    intervals = _week_intervals(now_local, week)
    for s, e in intervals:
        if s <= now_local < e:
            return True, e
    upcoming = [s for s, _ in intervals if s > now_local]
    return False, (min(upcoming) if upcoming else None)
