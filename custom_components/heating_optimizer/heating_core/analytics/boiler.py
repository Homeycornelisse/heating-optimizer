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
from datetime import datetime, timedelta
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
            "findings": self.findings,
        }


def analyze_boiler(
    runs: list[tuple[datetime, datetime]],
    demand: list[tuple[datetime, datetime]] | None = None,
) -> BoilerReport:
    """Summarise boiler runs; ``demand`` = periods in which any room asked for heat."""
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
    return BoilerReport(hours, starts, short, median, per_hour, no_demand, cycling, findings)


def condensing(return_temperature: float | None) -> bool | None:
    """True when the return water is cool enough for a high-efficiency boiler to condense."""
    if return_temperature is None:
        return None
    return return_temperature < CONDENSING_RETURN_MAX
