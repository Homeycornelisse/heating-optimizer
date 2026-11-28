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
