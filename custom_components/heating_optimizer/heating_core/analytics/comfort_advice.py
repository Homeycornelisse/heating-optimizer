"""Comfort advice per room: the temperature with the best comfort/cost ratio.

"Best" means (chosen by the user, see docs/CALCULATIONS.md, "Comfort advice"):
the lowest temperature that is comfortable for what the room is used for,
higher only when a degree more costs almost nothing.

Two things are measured per room from a daily log (one record per complete
day, kept by the integration because Home Assistant keeps heat demand only
for ~10 days):

1. **Free temperature** ``T_free(T_out)``: what the room reaches without its
   own heating, from heat of the rest of the house. Measured on days without
   heat demand in the room ("free days"): room mean = a + b * outdoor mean.
2. **Heating hours per degree** ``k``: on days with heat demand, the heat a
   room needs is proportional to how far it is held above its free
   temperature, so ``hours = k * (T_room - T_free)``. Converted to money with
   the house's heating gas per room-heating-hour and the gas price.

When a room is (almost) never free, both follow from one regression over the
heated days: ``hours = c0 + c1 * T_room + c2 * T_out``, with ``k = c1`` and
``T_free = -(c0 + c2 * T_out) / c1``.

Decision::

    minimum = comfort minimum of the room type
              (circulation spaces: at least main room comfort - MAX_JUMP)
    ideal   = ideal of the room type (never below minimum)
    if a degree costs < CHEAP_EUR_PER_DEGREE_MONTH: advice = ideal
    elif the room is free at a temperature >= minimum:
        advice = free temperature (rounded down to 0.5), at most ideal
    else: advice = minimum

The advice is only given after ADVICE_DAYS days of measurements; before
that the status is "learning". Without a measured free temperature or cost
it is "insufficient": the advice is never a guess.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, tzinfo
from typing import Any

from ..models.results import Confidence
from ..models.timeseries import TimeSeries

#: Days of measurements before an advice is given (user requirement).
ADVICE_DAYS = 90
#: Days with a mean outdoor temperature at or below this count as heating days.
HEATING_DAY_MAX_OUTDOOR = 15.0
#: Minimum heating days among the measured days.
MIN_HEATING_DAYS = 30
#: Heat demand below this many hours a day: the room was free that day.
FREE_DAY_MAX_HOURS = 0.25
#: Free days needed for a direct free-temperature fit, and their outdoor spread.
MIN_FREE_DAYS = 14
MIN_FREE_SPREAD = 4.0
#: Heated days needed for the cost per degree.
MIN_HEATED_DAYS = 14
#: Heated days needed when free temperature and cost come from one regression.
MIN_REGRESSION_DAYS = 30
#: A day counts when room temperature and heat demand cover this many hours.
MIN_DAY_COVERAGE_H = 20.0
#: Largest comfortable step from the main room into a hall or landing.
MAX_JUMP = 3.0
#: A degree that costs less than this per month is "almost free".
CHEAP_EUR_PER_DEGREE_MONTH = 1.0
DAYS_PER_MONTH = 30.4
#: Days kept in the log.
KEEP_DAYS = 400


@dataclass(frozen=True, slots=True)
class RoomType:
    key: str
    minimum: float  # lowest comfortable temperature for the activity, °C
    ideal: float  # comfortable without compromise, °C
    circulation: bool = False  # walked through: the step from the main room counts


#: Guide values. Living/office/kitchen: seated activity, 20 °C is the design
#: temperature of a living space (ISSO 51) and the lower winter bound of
#: EN 16798-1 category II. Bathroom: 22 °C (ISSO 51). Bedroom: common sleep
#: advice 16-18 °C. Hall/landing/toilet: walking, so cooler is comfortable
#: (ISSO 51 designs them at 15 °C); 16 °C minimum here, plus the step rule.
ROOM_TYPES: dict[str, RoomType] = {
    "living": RoomType("living", 20.0, 21.0),
    "bedroom": RoomType("bedroom", 16.0, 18.0),
    "bathroom": RoomType("bathroom", 22.0, 23.0),
    "circulation": RoomType("circulation", 16.0, 18.0, circulation=True),
}

_KEYWORDS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("bathroom", ("badkamer", "bathroom", "douche", "shower")),
    ("bedroom", ("slaapkamer", "bedroom", "kinderkamer", "logeerkamer", "nursery", "guest")),
    ("circulation", ("gang", "hal", "overloop", "entree", "entrée", "hallway", "hall", "landing",
                     "corridor", "trap", "stairs", "toilet", "wc")),
    ("living", ("woonkamer", "living", "kantoor", "werkkamer", "studeerkamer", "office", "study",
                "keuken", "kitchen", "eetkamer", "dining", "hobby")),
)
MAIN_ROOM_WORDS = ("woonkamer", "living")


def room_type_for(name: str) -> RoomType | None:
    """Room type from the room's name; None when it cannot be told."""
    words = name.lower().replace("-", " ").replace("_", " ").split()
    text = " ".join(words)
    for key, keys in _KEYWORDS:
        for k in keys:
            if k in words or (len(k) > 4 and k in text):
                return ROOM_TYPES[key]
    return None


def is_main_room(name: str) -> bool:
    text = name.lower()
    return any(w in text for w in MAIN_ROOM_WORDS)


# --------------------------------------------------------------- daily records


def _weighted_mean(series: TimeSeries, start: datetime, end: datetime, skip=None) -> tuple[float | None, float]:
    """Time-weighted mean of numeric values in [start, end) and the hours covered."""
    total = weight = 0.0
    for s, dur in series.durations(end=end):
        v = s.value
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            continue
        a, b = max(s.time, start), min(s.time + dur, end)
        if b <= a or (skip is not None and skip(a)):
            continue
        h = (b - a).total_seconds() / 3600.0
        total += float(v) * h
        weight += h
    return (total / weight if weight else None), weight


def _true_hours(series: TimeSeries, start: datetime, end: datetime) -> tuple[float, float]:
    """(hours true, hours known) of a boolean series in [start, end)."""
    true = known = 0.0
    for s, dur in series.durations(end=end):
        if s.value is None:
            continue
        a, b = max(s.time, start), min(s.time + dur, end)
        if b <= a:
            continue
        h = (b - a).total_seconds() / 3600.0
        known += h
        if s.value is True or (isinstance(s.value, (int, float)) and not isinstance(s.value, bool) and s.value > 0):
            true += h
    return true, known


def local_days(start: datetime, end: datetime, tz: tzinfo) -> list[tuple[date, datetime, datetime]]:
    """Complete local days inside [start, end): (day, start, end)."""
    out = []
    day = start.astimezone(tz).date()
    while True:
        a = datetime.combine(day, datetime.min.time(), tz)
        b = datetime.combine(day + timedelta(days=1), datetime.min.time(), tz)
        if a >= end:
            break
        if a >= start and b <= end:
            out.append((day, a, b))
        day += timedelta(days=1)
    return out


def daily_room_records(
    temperature: TimeSeries,
    heating_active: TimeSeries | None,
    outdoor_by_day: dict[date, float],
    days: list[tuple[date, datetime, datetime]],
    excluded=None,
) -> dict[str, dict[str, float]]:
    """One record per complete day: heat demand hours, room and outdoor mean.

    ``temperature`` should be the cleaned series; ``excluded(t)`` tells
    whether a moment was excluded by the quality check (sensor faults).
    A day without enough coverage gets no record (never a guess).
    """
    out: dict[str, dict[str, float]] = {}
    if heating_active is None:
        return out
    for day, a, b in days:
        outdoor = outdoor_by_day.get(day)
        if outdoor is None:
            continue
        mean, cov = _weighted_mean(temperature, a, b, skip=excluded)
        hours, known = _true_hours(heating_active, a, b)
        if mean is None or cov < MIN_DAY_COVERAGE_H or known < MIN_DAY_COVERAGE_H or not 5.0 <= mean <= 30.0:
            continue
        out[day.isoformat()] = {
            "h": round(hours * 24.0 / known, 3),  # scaled to a full day
            "t": round(mean, 2),
            "o": round(outdoor, 2),
        }
    return out


def merge_records(old: dict[str, dict], new: dict[str, dict], today: date) -> dict[str, dict]:
    """Add new days, keep the stored ones, drop days older than KEEP_DAYS.

    A stored value is never overwritten; a field a stored day does not have
    yet (added in a later version) is filled in from the new record.
    """
    merged = dict(old)
    for k, v in new.items():
        if k in merged:
            missing = {f: x for f, x in v.items() if f not in merged[k]}
            if missing:
                merged[k] = {**merged[k], **missing}
        else:
            merged[k] = v
    oldest = (today - timedelta(days=KEEP_DAYS)).isoformat()
    return {k: merged[k] for k in sorted(merged) if k >= oldest}


def gas_per_room_hour(rooms: dict[str, dict[str, dict]], house: dict[str, dict]) -> float | None:
    """Heating gas (m³) per hour of room heat demand, over days known for both.

    Attribution by demand hours: a room that asks heat twice as long is
    charged twice as much gas. Days are only used when every room has a
    record, so no room's hours are missing from the denominator.
    """
    gas = hours = 0.0
    for day, rec in house.items():
        g = rec.get("gas")
        per_room = [r.get(day) for r in rooms.values()]
        if g is None or not per_room or any(p is None for p in per_room):
            continue
        h = sum(p["h"] for p in per_room)
        gas += g
        hours += h
    if hours < 50 or gas <= 0:
        return None
    return gas / hours


# --------------------------------------------------------------------- advice


@dataclass(slots=True)
class ComfortAdvice:
    status: str  # learning / ready / insufficient / no_type
    days: int  # days with a usable record
    days_needed: int = ADVICE_DAYS
    advice: float | None = None
    reason: str | None = None  # cheap / free / minimum, or why insufficient
    minimum: float | None = None
    ideal: float | None = None
    room_type: str | None = None
    free_temperature: float | None = None  # at the typical heating-day outdoor temperature
    typical_outdoor: float | None = None
    cost_per_degree_month: float | None = None  # EUR
    hours_per_degree: float | None = None  # heat-demand hours per day per °C
    method: str | None = None  # free_days / regression
    confidence: Confidence = Confidence.INSUFFICIENT
    details: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        def r(v, nd=2):
            return None if v is None else round(v, nd)

        return {
            "status": self.status,
            "days": self.days,
            "days_needed": self.days_needed,
            "advice": self.advice,
            "reason": self.reason,
            "minimum": self.minimum,
            "ideal": self.ideal,
            "room_type": self.room_type,
            "free_temperature": r(self.free_temperature, 1),
            "typical_outdoor": r(self.typical_outdoor, 1),
            "cost_per_degree_month": r(self.cost_per_degree_month),
            "hours_per_degree": r(self.hours_per_degree),
            "method": self.method,
            "confidence": self.confidence.value,
            "details": self.details,
        }


def _ols(xs: list[list[float]], ys: list[float]) -> list[float] | None:
    """Least squares for y = X·β (X includes a column of ones if wanted)."""
    n, m = len(xs), len(xs[0]) if xs else 0
    if n <= m:
        return None
    a = [[sum(xs[k][i] * xs[k][j] for k in range(n)) for j in range(m)] for i in range(m)]
    b = [sum(xs[k][i] * ys[k] for k in range(n)) for i in range(m)]
    # Gauss-Jordan with partial pivoting
    for col in range(m):
        piv = max(range(col, m), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-9:
            return None
        a[col], a[piv] = a[piv], a[col]
        b[col], b[piv] = b[piv], b[col]
        for r in range(m):
            if r != col:
                f = a[r][col] / a[col][col]
                a[r] = [x - f * y for x, y in zip(a[r], a[col], strict=True)]
                b[r] -= f * b[col]
    return [b[i] / a[i][i] for i in range(m)]


def _floor_half(v: float) -> float:
    return math.floor(v * 2 + 1e-9) / 2


def comfort_advice(
    records: dict[str, dict[str, float]],
    room_type: RoomType | None,
    *,
    main_comfort: float | None = None,
    gas_m3_per_room_hour: float | None = None,
    gas_price: float | None = None,
) -> ComfortAdvice:
    """Advice for one room from its daily records (see module docstring)."""
    days = [r for r in records.values() if all(k in r for k in ("h", "t", "o"))]
    n = len(days)
    if room_type is None:
        return ComfortAdvice("no_type", n, reason="room_type_unknown")
    minimum = room_type.minimum
    if room_type.circulation and main_comfort is not None:
        minimum = max(minimum, main_comfort - MAX_JUMP)
    ideal = max(room_type.ideal, minimum)
    adv = ComfortAdvice("learning", n, minimum=minimum, ideal=ideal, room_type=room_type.key)
    if minimum > room_type.minimum:
        adv.details["step_rule"] = True  # the step from the main room sets the minimum
    if n < ADVICE_DAYS:
        return adv
    season = [d for d in days if d["o"] <= HEATING_DAY_MAX_OUTDOOR]
    adv.details["heating_days"] = len(season)
    if len(season) < MIN_HEATING_DAYS:
        adv.status, adv.reason = "insufficient", "too_few_heating_days"
        return adv
    typical = statistics.median(d["o"] for d in season)
    adv.typical_outdoor = typical
    free = [d for d in season if d["h"] <= FREE_DAY_MAX_HOURS]
    heated = [d for d in season if d["h"] > FREE_DAY_MAX_HOURS]
    adv.details.update(free_days=len(free), heated_days=len(heated))

    t_free = None  # function of outdoor temperature
    k = None
    spread = (max(d["o"] for d in free) - min(d["o"] for d in free)) if free else 0.0
    if len(free) >= MIN_FREE_DAYS and spread >= MIN_FREE_SPREAD:
        fit = _ols([[1.0, d["o"]] for d in free], [d["t"] for d in free])
        if fit is not None and 0.0 <= fit[1] <= 1.0:
            a, b = fit

            def t_free(o: float, a=a, b=b) -> float:
                return a + b * o

            adv.method = "free_days"
    if t_free is None and len(free) >= MIN_FREE_DAYS:
        # Free days at one kind of weather only: valid near that weather.
        mid = statistics.median(d["o"] for d in free)
        if abs(mid - typical) <= 3.0:
            level = statistics.median(d["t"] for d in free)

            def t_free(o: float, level=level) -> float:
                return level

            adv.method = "free_days"
    if t_free is not None:
        pairs = [(d["t"] - t_free(d["o"]), d["h"]) for d in heated]
        pairs = [(x, h) for x, h in pairs if x > 0.3]
        if len(pairs) >= MIN_HEATED_DAYS:
            k = sum(x * h for x, h in pairs) / sum(x * x for x, _ in pairs)
    elif len(heated) >= MIN_REGRESSION_DAYS:
        fit = _ols([[1.0, d["t"], d["o"]] for d in heated], [d["h"] for d in heated])
        if fit is not None and fit[1] > 0.1 and fit[2] < 0:
            c0, c1, c2 = fit

            def t_free(o: float, c0=c0, c1=c1, c2=c2) -> float:
                return -(c0 + c2 * o) / c1

            k = c1
            adv.method = "regression"

    if t_free is not None:
        tf = t_free(typical)
        if typical - 1.0 <= tf <= 26.0:
            adv.free_temperature = tf
        else:
            adv.details["rejected_free_temperature"] = round(tf, 1)
    if k is not None and 0 < k < 24:
        adv.hours_per_degree = k
        if gas_m3_per_room_hour is not None and gas_price is not None:
            adv.cost_per_degree_month = k * gas_m3_per_room_hour * gas_price * DAYS_PER_MONTH

    if adv.free_temperature is None and adv.cost_per_degree_month is None:
        adv.status, adv.reason = "insufficient", "nothing_measured"
        return adv

    if adv.cost_per_degree_month is not None and adv.cost_per_degree_month < CHEAP_EUR_PER_DEGREE_MONTH:
        advice, reason = ideal, "cheap"
    elif adv.free_temperature is not None and adv.free_temperature >= minimum:
        advice, reason = min(max(_floor_half(adv.free_temperature), minimum), ideal), "free"
    else:
        advice, reason = minimum, "minimum"
    adv.status, adv.advice, adv.reason = "ready", advice, reason

    # Confidence: enough of the evidence the choice rests on.
    evidence = len(free) if adv.method == "free_days" else len(heated)
    if adv.method == "regression":
        adv.confidence = Confidence.LOW if evidence < 60 else Confidence.MEDIUM
    else:
        adv.confidence = Confidence.HIGH if evidence >= 45 else Confidence.MEDIUM
    return adv
