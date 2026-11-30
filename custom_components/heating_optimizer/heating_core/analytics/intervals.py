"""Time intervals: merge, intersect, subtract, measure.

Every boiler and water calculation works with lists of ``(start, end)``
periods. Periods from several sources (rooms, sensors) overlap; adding them
up as they are counts the same minute twice. These helpers always return
sorted, non-overlapping periods, so a duration can never exceed the clock
time it covers and a difference can never be negative.

Terms used in the analysis (docs/CALCULATIONS.md, "Kinds of hours"):

* **clock hours**: wall-clock time of the window (24 h for a day);
* **installation hours**: time in which *any* room asked for heat (the
  union of the room periods); at most the clock hours;
* **room hours**: the sum over rooms of each room's own demand time; two
  rooms asking heat for one hour make 2 room hours, 1 installation hour;
* **burner hours / pump hours**: time the burner (or pump) ran.
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime, timedelta

Period = tuple[datetime, datetime]


def merge(periods: Iterable[Period], gap: timedelta = timedelta()) -> list[Period]:
    """Sorted union of ``periods``; periods closer than ``gap`` are joined."""
    out: list[Period] = []
    for s, e in sorted(p for p in periods if p[1] > p[0]):
        if out and s <= out[-1][1] + gap:
            if e > out[-1][1]:
                out[-1] = (out[-1][0], e)
        else:
            out.append((s, e))
    return out


def total(periods: Iterable[Period]) -> timedelta:
    """Clock time covered by ``periods`` (overlap counted once)."""
    return sum(((e - s) for s, e in merge(periods)), timedelta())


def intersect(a: Iterable[Period], b: Iterable[Period]) -> list[Period]:
    """Time in both ``a`` and ``b``."""
    a, b = merge(a), merge(b)
    out: list[Period] = []
    i = j = 0
    while i < len(a) and j < len(b):
        lo, hi = max(a[i][0], b[j][0]), min(a[i][1], b[j][1])
        if hi > lo:
            out.append((lo, hi))
        if a[i][1] < b[j][1]:
            i += 1
        else:
            j += 1
    return out


def subtract(a: Iterable[Period], b: Iterable[Period]) -> list[Period]:
    """Time in ``a`` that is not in ``b``."""
    out: list[Period] = []
    b = merge(b)
    for s, e in merge(a):
        cur = s
        for bs, be in b:
            if be <= cur:
                continue
            if bs >= e:
                break
            if bs > cur:
                out.append((cur, bs))
            cur = max(cur, be)
            if cur >= e:
                break
        if cur < e:
            out.append((cur, e))
    return out


def clip(periods: Iterable[Period], start: datetime, end: datetime) -> list[Period]:
    """``periods`` cut to the window ``[start, end)``."""
    return intersect(periods, [(start, end)])


def overlap(period: Period, periods: Iterable[Period]) -> timedelta:
    """Time of ``period`` covered by ``periods`` (overlap counted once)."""
    return total(intersect([period], periods))


def minutes(td: timedelta) -> float:
    return td.total_seconds() / 60.0
