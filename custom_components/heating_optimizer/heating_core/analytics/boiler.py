"""What the boiler did, from a power (or on/off) measurement.

A smart plug in front of a gas boiler measures its electricity: a few watts
on standby, more when the pump runs, and more again when the fan and burner
run. From that series this module finds the periods the boiler ran and
reports, per period (normally the last 24 hours):

* run hours and number of starts;
* short cycles: runs shorter than 10 minutes. Many short runs mean the
  boiler makes more heat than the house can take at that moment (too high
  a setting, too few radiators open). That costs efficiency and wears the
  boiler;
* run time without any room asking for heat: hot water (shower, tap) or
  something heating that should not.

With a flow and return temperature it also tells whether the boiler
condenses: a high-efficiency boiler gains its extra efficiency only when the
return water is below about 55 °C, because only then does the water vapour
in the flue gas condense and give off its heat.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

SHORT_RUN = timedelta(minutes=10)
CONDENSING_RETURN_MAX = 55.0  # °C
#: Short cycling: at least this many starts, most runs short, and many starts per run hour.
SHORT_CYCLING_MIN_STARTS = 6
SHORT_CYCLING_STARTS_PER_RUN_HOUR = 4.0


def running_periods(
    samples: list[tuple[datetime, float | bool | None]], threshold: float, end: datetime
) -> list[tuple[datetime, datetime]]:
    """Periods in which the value was above ``threshold`` (or True)."""
    periods: list[tuple[datetime, datetime]] = []
    start: datetime | None = None
    for t, v in samples:
        on = v is True or (isinstance(v, (int, float)) and not isinstance(v, bool) and v > threshold)
        if on and start is None:
            start = t
        elif not on and start is not None:
            periods.append((start, t))
            start = None
    if start is not None and end > start:
        periods.append((start, end))
    return periods


def _overlap(a: tuple[datetime, datetime], spans: list[tuple[datetime, datetime]]) -> timedelta:
    total = timedelta()
    for s, e in spans:
        lo, hi = max(a[0], s), min(a[1], e)
        if hi > lo:
            total += hi - lo
    return total


@dataclass(slots=True)
class BoilerReport:
    hours: float
    starts: int
    short_runs: int
    median_run_minutes: float | None
    starts_per_run_hour: float | None
    no_demand_minutes: float | None  # None when room demand is unknown
    short_cycling: bool
    hot_water_minutes: float | None = None  # runs while water flows and no room asks heat
    findings: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "hours": self.hours,
            "starts": self.starts,
            "short_runs": self.short_runs,
            "median_run_minutes": self.median_run_minutes,
            "starts_per_run_hour": self.starts_per_run_hour,
            "no_demand_minutes": self.no_demand_minutes,
            "short_cycling": self.short_cycling,
            "hot_water_minutes": self.hot_water_minutes,
            "findings": self.findings,
        }


def analyze_boiler(
    runs: list[tuple[datetime, datetime]],
    demand: list[tuple[datetime, datetime]] | None = None,
    water: list[tuple[datetime, datetime]] | None = None,
) -> BoilerReport:
    """Summarise boiler runs.

    ``demand``: periods in which any room asked for heat. ``water``: periods
    in which a water meter saw water flowing. Boiler time with water flowing
    and no room asking heat is hot water (shower, tap).
    """
    durations = [(e - s) for s, e in runs]
    total = sum(durations, timedelta())
    hours = round(total.total_seconds() / 3600, 1)
    starts = len(runs)
    short = sum(1 for d in durations if d < SHORT_RUN)
    median = round(statistics.median(d.total_seconds() / 60 for d in durations), 1) if durations else None
    per_hour = round(starts / (total.total_seconds() / 3600), 1) if total.total_seconds() >= 600 else None
    no_demand = None
    if demand is not None:
        without = sum(((e - s) - _overlap((s, e), demand) for s, e in runs), timedelta())
        no_demand = round(without.total_seconds() / 60)
    cycling = (
        starts >= SHORT_CYCLING_MIN_STARTS
        and short > starts / 2
        and per_hour is not None
        and per_hour >= SHORT_CYCLING_STARTS_PER_RUN_HOUR
    )
    findings: list[str] = []
    if cycling:
        findings.append("short_cycling")
    if no_demand is not None and no_demand >= 60:
        findings.append("runs_without_demand")
    hot_water = None
    if water is not None:
        dhw = timedelta()
        for s, e in runs:
            for ws, we in water:
                lo, hi = max(s, ws), min(e, we)
                if hi > lo:
                    seg = hi - lo
                    dhw += seg - (_overlap((lo, hi), demand) if demand else timedelta())
        hot_water = round(dhw.total_seconds() / 60)
    return BoilerReport(
        hours, starts, short, median, per_hour, no_demand, cycling, hot_water_minutes=hot_water, findings=findings
    )


def compare_settings(
    rows: list[tuple[date, float, float]], changes: list[tuple[date, float]], min_days: int = 3
) -> list[dict[str, Any]]:
    """Gas per degree day for each maximum flow temperature the user tried.

    ``rows``: (day, gas m³, degree days) of complete days. ``changes``: (date
    from which the setting applied, setting in °C), in any order. Days with
    less than 1 degree day (hot water dominates) are left out. A setting with
    fewer than ``min_days`` usable days has no value yet.
    """
    out: list[dict[str, Any]] = []
    ordered = sorted(changes)
    for i, (start, value) in enumerate(ordered):
        end = ordered[i + 1][0] if i + 1 < len(ordered) else None
        days = [(g, dd) for d, g, dd in rows if d >= start and (end is None or d < end) and dd >= 1.0]
        dd_sum = sum(x[1] for x in days)
        out.append(
            {
                "from": start.isoformat(),
                "until": end.isoformat() if end else None,
                "value": value,
                "days": len(days),
                "gas_per_dd": round(sum(x[0] for x in days) / dd_sum, 3) if len(days) >= min_days and dd_sum else None,
            }
        )
    return out


def condensing(return_temperature: float | None) -> bool | None:
    """True when the return water is cool enough for a high-efficiency boiler to condense."""
    if return_temperature is None:
        return None
    return return_temperature < CONDENSING_RETURN_MAX


#: A tap or shower uses roughly this much water per minute; used to turn a
#: meter-reading increase into the few minutes water actually flowed.
TYPICAL_FLOW_L_PER_MIN = 6.0
MAX_FLOW_WINDOW = timedelta(minutes=15)


def water_periods_from_meter(
    readings: list[tuple[datetime, float | None]], liters_per_unit: float = 1000.0
) -> list[tuple[datetime, datetime]]:
    """Periods with water flowing, from a cumulative meter reading.

    A meter reports a new reading only after water was used, so the time
    between two readings says nothing about how long water flowed. Each
    increase is placed just before the new reading, lasting as long as that
    volume takes at a typical tap flow (at least 30 s, at most 15 min).
    Example: +20 L reported at 12:35 means water flowed about 12:32-12:35,
    not since the previous reading hours earlier.
    """
    out: list[tuple[datetime, datetime]] = []
    prev: float | None = None
    for t, v in readings:
        if not isinstance(v, (int, float)) or isinstance(v, bool):
            continue
        if prev is not None and v > prev:
            liters = (v - prev) * liters_per_unit
            minutes = max(0.5, liters / TYPICAL_FLOW_L_PER_MIN)
            length = min(timedelta(minutes=minutes), MAX_FLOW_WINDOW)
            out.append((t - length, t))
        prev = v
    return out


def energy_kwh(samples: list[tuple[datetime, float | bool | None]], end: datetime) -> float | None:
    """Electricity used (kWh) from a power series in watts, step-wise."""
    total_wh = 0.0
    seen = False
    for (t, v), nxt in zip(samples, [*samples[1:], (end, None)], strict=False):
        if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 and nxt[0] > t:
            total_wh += v * (nxt[0] - t).total_seconds() / 3600.0
            seen = True
    return round(total_wh / 1000.0, 3) if seen else None


# ------------------------------------------------------------ hot water habits

#: An hour counts as "hot water used" from this much water (a hand wash is
#: less, a shower or the kitchen tap for dishes is more).
HOT_WATER_MIN_LITERS = 3.0
#: ... and, when the boiler power is known, with the burner on for part of
#: that hour (mean power above standby plus pump).
HOT_WATER_MIN_MEAN_W = 15.0
#: Keep water warm in an hour (or the hour before it) used on at least this
#: share of those weekdays.
HOT_WATER_NEEDED_SHARE = 0.3
HOT_WATER_MIN_DAYS = 7


@dataclass(slots=True)
class HotWaterProfile:
    """Share of days on which hot water was used, per weekday (0=Mon) and hour."""

    days: int
    share: dict[tuple[int, int], float] = field(default_factory=dict)

    def needed(self, now: datetime, threshold: float = HOT_WATER_NEEDED_SHARE) -> bool | None:
        """Hot water likely needed this hour or the next. None: too little data."""
        if self.days < HOT_WATER_MIN_DAYS:
            return None
        if not any(v >= threshold for v in self.share.values()):
            # No regular moment found at all (use is irregular or rare):
            # that is "no pattern", not "never needed". Keep it warm.
            return None
        nxt = now + timedelta(hours=1)
        return any(
            self.share.get((t.weekday(), t.hour), 0.0) >= threshold for t in (now, nxt)
        )

    def hours(self, threshold: float = HOT_WATER_NEEDED_SHARE) -> dict[int, list[int]]:
        """Per weekday the hours with hot water use, for display."""
        out: dict[int, list[int]] = {d: [] for d in range(7)}
        for (d, h), v in sorted(self.share.items()):
            if v >= threshold:
                out[d].append(h)
        return out

    def as_dict(self) -> dict[str, Any]:
        return {"days": self.days, "hours": self.hours()}


def hot_water_profile(rows: list[tuple[datetime, float | None, float | None]]) -> HotWaterProfile:
    """Learn when hot water is used, from hourly values.

    ``rows``: (local start of hour, litres used in that hour, mean boiler
    power in W or None). An hour counts when enough water flowed and, if the
    power is known, the boiler ran: cold water for the toilet or garden
    does not count. The result is per weekday and hour the share of those
    weekdays on which it happened; habits differ between a Monday and a
    Sunday, so weekdays are kept apart.
    """
    dates: dict[int, set[date]] = {d: set() for d in range(7)}
    used: dict[tuple[int, int], set[date]] = {}
    for t, liters, power in rows:
        if not isinstance(liters, (int, float)) or isinstance(liters, bool):
            continue
        dates[t.weekday()].add(t.date())
        if liters < HOT_WATER_MIN_LITERS:
            continue
        if isinstance(power, (int, float)) and not isinstance(power, bool) and power < HOT_WATER_MIN_MEAN_W:
            continue
        used.setdefault((t.weekday(), t.hour), set()).add(t.date())
    share = {
        key: round(len(ds) / len(dates[key[0]]), 2) for key, ds in used.items() if dates[key[0]]
    }
    return HotWaterProfile(len(set().union(*dates.values())), share)


# ------------------------------------------------------------------ short cycling, in context

#: A burner run shorter than this is "short".
CYCLE_SHORT = timedelta(minutes=10)
#: An hour counts as short cycling with this many short runs that start in it
#: while heat is asked, and a typical pause between them shorter than CYCLE_REST.
CYCLE_MIN_RUNS_PER_HOUR = 3
CYCLE_REST = timedelta(minutes=15)
#: Short cycling in this many hours of a day is "repeated".
CYCLE_REPEATED_HOURS = 3
#: Less than this much measured time: not enough to judge.
CYCLE_MIN_DATA = timedelta(hours=12)


@dataclass(slots=True)
class CycleReport:
    """Burner behaviour of a period, judged in context.

    ``status``: ok / suspected / repeated / insufficient / not_applicable.
    ``method``: direct (a burner on/off signal) or indirect (inferred from
    the power of a smart plug: then a fan modulating below the threshold can
    look like a stop, so the result is less certain).
    """

    status: str
    method: str
    runs: int = 0
    counts: dict[str, int] = field(default_factory=dict)  # per kind of run
    cycling_hours: int = 0
    demand_hours: int = 0
    pump_only_minutes: float | None = None
    median_rest_minutes: float | None = None

    @property
    def share(self) -> float | None:
        if self.status in ("insufficient", "not_applicable") or not self.demand_hours:
            return None
        return round(self.cycling_hours / self.demand_hours, 3)

    def as_dict(self) -> dict[str, Any]:
        return {
            "status": self.status, "method": self.method, "runs": self.runs, "counts": self.counts,
            "cycling_hours": self.cycling_hours, "demand_hours": self.demand_hours, "share": self.share,
            "pump_only_minutes": self.pump_only_minutes, "median_rest_minutes": self.median_rest_minutes,
        }


def _hour(t: datetime) -> datetime:
    return t.replace(minute=0, second=0, microsecond=0)


def assess_cycling(
    burner: list[tuple[datetime, datetime]],
    *,
    start: datetime,
    end: datetime,
    method: str,
    demand: list[tuple[datetime, datetime]] | None = None,
    water: list[tuple[datetime, datetime]] | None = None,
    pump: list[tuple[datetime, datetime]] | None = None,
    applicable: bool = True,
) -> CycleReport:
    """Tell short cycling from normal short runs, hot water and pump time.

    Per clock hour: short cycling when at least three short heating runs
    start in it and the typical pause between runs is under 15 minutes. A
    short run while water flows and no room asks heat is hot water; a short
    run at the end of a heat request, alone in its hour, is a normal short
    cycle. Pump time without the burner is reported apart. Without heat
    demand data every hour with burner activity counts as a demand hour.
    """
    if not applicable:
        return CycleReport("not_applicable", method)
    if end - start < CYCLE_MIN_DATA:
        return CycleReport("insufficient", method)
    counts = {"normal": 0, "short_normal": 0, "short_cycling": 0, "hot_water": 0}
    heating_short: list[tuple[datetime, datetime]] = []
    for s, e in burner:
        in_water = bool(water) and _overlap((s, e), water) > timedelta()
        in_demand = demand is None or _overlap((s, e), demand) > timedelta()
        if in_water and not in_demand:
            counts["hot_water"] += 1
        elif e - s >= CYCLE_SHORT:
            counts["normal"] += 1
        else:
            heating_short.append((s, e))
    rests = [
        (b[0] - a[1]).total_seconds() / 60 for a, b in zip(burner, burner[1:], strict=False) if b[0] > a[1]
    ]
    by_hour: dict[datetime, list[tuple[datetime, datetime]]] = {}
    for run in heating_short:
        by_hour.setdefault(_hour(run[0]), []).append(run)
    cycling_hours = 0
    for runs in by_hour.values():
        gaps = [(b[0] - a[1]) for a, b in zip(runs, runs[1:], strict=False)]
        typical = sorted(gaps)[len(gaps) // 2] if gaps else None
        if len(runs) >= CYCLE_MIN_RUNS_PER_HOUR and typical is not None and typical < CYCLE_REST:
            cycling_hours += 1
            counts["short_cycling"] += len(runs)
        else:
            counts["short_normal"] += len(runs)
    if demand is not None:
        hours = set()
        for s, e in demand:
            h = _hour(max(s, start))
            while h < min(e, end):
                hours.add(h)
                h += timedelta(hours=1)
        demand_hours = len(hours)
    else:
        demand_hours = len({_hour(s) for s, _ in burner})
    pump_only = None
    if pump is not None:
        pump_only = round(sum(((e - s) - _overlap((s, e), burner)).total_seconds() for s, e in pump) / 60)
    status = "ok"
    if cycling_hours >= CYCLE_REPEATED_HOURS:
        status = "repeated"
    elif cycling_hours:
        status = "suspected"
    return CycleReport(
        status, method, len(burner), counts, cycling_hours, demand_hours, pump_only,
        round(statistics.median(rests), 1) if rests else None,
    )
