"""One way to read a water sensor, for every analysis.

A water sensor in Home Assistant is one of two very different things:

* a **meter reading** (cumulative, m³ or litres): it rises when water is
  used. It says *how much* water was used between two readings, not *when*
  or for how long. Many meters only report after use, sometimes once an
  hour, so the moment and duration of use are **estimated**;
* a **flow rate** (l/min, l/h, m³/h): it says that water flows *now* and
  how fast. Volume follows by integrating the rate over time.

Reading a flow sensor as a meter (or the other way round) gives nonsense:
a flow going 0 → 8.5 l/min looks like a meter rising by 8.5 m³ = 8 500 l.
Before 0.18.0-beta.2 the score did exactly that while the boiler page did
not (audit HO-A-080). Everything now goes through :func:`classify_water_sensor`
and :func:`water_usage`.

A water sensor never tells whether the water was *hot*: a toilet flush, the
garden tap and a shower all register the same way.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import StrEnum
from typing import Any

from .intervals import Period, merge, subtract, total


class WaterKind(StrEnum):
    METER_M3 = "meter_m3"
    METER_L = "meter_l"
    FLOW_L_MIN = "flow_l_min"
    FLOW_L_H = "flow_l_h"
    FLOW_M3_H = "flow_m3_h"
    UNKNOWN = "unknown"

    @property
    def is_meter(self) -> bool:
        return self in (WaterKind.METER_M3, WaterKind.METER_L)

    @property
    def is_flow(self) -> bool:
        return self in (WaterKind.FLOW_L_MIN, WaterKind.FLOW_L_H, WaterKind.FLOW_M3_H)


#: litres per unit of a meter reading
METER_FACTOR = {WaterKind.METER_M3: 1000.0, WaterKind.METER_L: 1.0}
#: l/min per unit of a flow reading
FLOW_FACTOR = {WaterKind.FLOW_L_MIN: 1.0, WaterKind.FLOW_L_H: 1.0 / 60.0, WaterKind.FLOW_M3_H: 1000.0 / 60.0}

#: Below this flow (l/min) a flow sensor shows noise or a dripping tap, not use.
MIN_FLOW_L_MIN = 0.5
#: Above this a household reading is a glitch (a full bath tap gives ~15-20 l/min).
MAX_FLOW_L_MIN = 60.0
#: A non-zero flow held longer than this without a new value is treated as a
#: stuck sensor: only this much of it counts.
MAX_FLOW_HOLD = timedelta(minutes=60)
#: A meter jump above this many litres between two readings is an outlier
#: (meter replaced, unit changed), not use.
MAX_METER_STEP_L = 2000.0
#: A typical tap/shower flow, used to place a meter increase in time.
TYPICAL_FLOW_L_MIN = 6.0
MAX_PLACED = timedelta(minutes=15)
MIN_PLACED = timedelta(seconds=30)


def _unit(unit: str | None) -> str:
    u = str(unit or "").strip().lower().replace("³", "3").replace(" ", "")
    for long, short in (("liters", "l"), ("litres", "l"), ("liter", "l"), ("litre", "l"), ("lpm", "l/min")):
        u = u.replace(long, short)
    return u.replace("/minute", "/min").replace("/hour", "/h")


def classify_water_sensor(
    unit: str | None,
    state_class: str | None = None,
    device_class: str | None = None,
    override: str | None = None,
) -> tuple[WaterKind, str]:
    """(kind, how it was decided): ``user``, ``unit`` or ``unclear``.

    ``override`` is the type the user chose in the boiler settings; "auto"
    or empty means: decide from the sensor's unit (and device/state class).
    """
    if override and override != "auto":
        try:
            return WaterKind(override), "user"
        except ValueError:
            pass
    u = _unit(unit)
    if u in ("l/min",):
        return WaterKind.FLOW_L_MIN, "unit"
    if u in ("l/h",):
        return WaterKind.FLOW_L_H, "unit"
    if u in ("m3/h",):
        return WaterKind.FLOW_M3_H, "unit"
    if u in ("m3",):
        return WaterKind.METER_M3, "unit"
    if u in ("l",):
        return WaterKind.METER_L, "unit"
    # No (known) unit: the classes alone do not say which unit to use.
    return WaterKind.UNKNOWN, "unclear"


@dataclass(slots=True)
class WaterUsage:
    """Water use in a window, from one sensor."""

    kind: WaterKind
    periods: list[Period] = field(default_factory=list)
    liters: float | None = None
    #: True for a meter: when and how long water flowed is placed by estimate.
    estimated_timing: bool = False
    #: time with a valid reading (a meter: from its first reading)
    covered: timedelta = timedelta()
    window: timedelta = timedelta()
    issues: dict[str, int] = field(default_factory=dict)
    #: the parts of the window with a valid reading (water use known there)
    covered_periods: list[Period] = field(default_factory=list)

    @property
    def coverage(self) -> float | None:
        if not self.window:
            return None
        return min(1.0, self.covered / self.window)

    @property
    def known(self) -> bool:
        """Water use is known for at least part of the window."""
        return self.kind != WaterKind.UNKNOWN and self.covered > timedelta()

    def as_dict(self) -> dict[str, Any]:
        return {
            "kind": self.kind.value,
            "liters": round(self.liters, 1) if self.liters is not None else None,
            "minutes": round(total(self.periods).total_seconds() / 60, 1),
            "events": len(self.periods),
            "estimated_timing": self.estimated_timing,
            "coverage": round(self.coverage, 3) if self.coverage is not None else None,
            "issues": dict(self.issues),
        }


def _num(v: Any) -> float | None:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return None
    return float(v)


def water_usage(
    samples: list[tuple[datetime, Any]],
    kind: WaterKind,
    start: datetime,
    end: datetime,
    *,
    min_flow: float = MIN_FLOW_L_MIN,
    max_flow: float = MAX_FLOW_L_MIN,
) -> WaterUsage:
    """Periods with water flowing and litres used in ``[start, end)``.

    Flow sensor: periods with at least ``min_flow`` l/min; litres = rate ×
    time, step-wise (a value holds until the next one). Negative or
    implausibly high values are ignored and counted as issues; a non-zero
    value held longer than :data:`MAX_FLOW_HOLD` is cut there.

    Meter: each rise is placed just before the new reading, as long as that
    volume takes at a typical tap flow (30 s to 15 min, never before the
    previous reading). A fall to below half of the previous value is a
    counter reset (use after it = the new value); a smaller fall is ignored;
    a jump above :data:`MAX_METER_STEP_L` is an outlier.
    """
    out = WaterUsage(kind, window=max(timedelta(), end - start))
    if kind == WaterKind.UNKNOWN:
        return out
    pts = sorted((t, v) for t, v in samples if t < end)
    issues = out.issues

    def issue(code: str) -> None:
        issues[code] = issues.get(code, 0) + 1

    if kind.is_flow:
        factor = FLOW_FACTOR[kind]
        liters = 0.0
        periods: list[Period] = []
        covered = timedelta()
        cov: list[Period] = []
        for (t, v), nxt in zip(pts, [*pts[1:], (end, None)], strict=False):
            a, b = max(t, start), min(nxt[0], end)
            if b <= a:
                continue
            x = _num(v)
            if x is None:
                continue
            rate = x * factor
            if rate < 0:
                issue("negative")
                continue
            if rate > max_flow:
                issue("outlier")
                continue
            covered += b - a
            cov.append((a, b))
            if rate >= min_flow:
                if b - a > MAX_FLOW_HOLD:
                    issue("stale")
                    b = a + MAX_FLOW_HOLD
                periods.append((a, b))
                liters += rate * (b - a).total_seconds() / 60.0
        out.periods, out.liters, out.covered, out.covered_periods = merge(periods), liters, covered, merge(cov)
        return out

    factor = METER_FACTOR[kind]
    out.estimated_timing = True
    prev: tuple[datetime, float] | None = None
    liters = 0.0
    periods = []
    first_valid: datetime | None = None
    unknown = timedelta()
    gaps: list[Period] = []
    gap_from: datetime | None = None
    for t, v in pts:
        x = _num(v)
        if x is None:
            if gap_from is None and prev is not None:
                gap_from = t
            continue
        if gap_from is not None:
            unknown += max(timedelta(), min(t, end) - max(gap_from, start))
            gaps.append((gap_from, t))
            gap_from = None
        if first_valid is None:
            first_valid = t
        if prev is None:
            prev = (t, x)
            continue
        pt, pv = prev
        if x >= pv:
            step = (x - pv) * factor
        elif x < pv * 0.5:
            issue("reset")
            step = x * factor
        else:
            issue("negative")
            continue  # keep the higher reading: no phantom use when it recovers
        prev = (t, x)
        if step <= 0:
            continue
        if step > MAX_METER_STEP_L:
            issue("outlier")
            continue
        if t < start:
            continue
        length = timedelta(minutes=step / TYPICAL_FLOW_L_MIN)
        length = max(MIN_PLACED, min(length, MAX_PLACED))
        a = max(t - length, pt, start)
        periods.append((a, t))
        liters += step
    if gap_from is not None:
        unknown += max(timedelta(), end - max(gap_from, start))
        gaps.append((gap_from, end))
    if first_valid is not None:
        out.covered = max(timedelta(), end - max(first_valid, start) - unknown)
        out.covered_periods = subtract([(max(first_valid, start), end)], gaps)
    out.periods, out.liters = merge(periods), (liters if first_valid is not None else None)
    return out


def hourly_liters(rows: list[tuple[datetime, float | None, float | None]], kind: WaterKind) -> list[tuple[datetime, float | None]]:
    """Litres per hour from recorder statistics rows ``(start, change, mean)``.

    A meter has an hourly ``change``; a flow sensor has an hourly ``mean``
    (rate), which times 60 minutes is the volume of that hour.
    """
    out: list[tuple[datetime, float | None]] = []
    for t, change, mean in rows:
        if kind.is_meter:
            c = _num(change)
            out.append((t, None if c is None or c < 0 else c * METER_FACTOR[kind]))
        elif kind.is_flow:
            m = _num(mean)
            out.append((t, None if m is None or m < 0 else m * FLOW_FACTOR[kind] * 60.0))
        else:
            out.append((t, None))
    return out
