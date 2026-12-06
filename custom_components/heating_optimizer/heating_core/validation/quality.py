"""Data quality checks.

Principles:

* Missing data stays missing. Nothing in this module interpolates or fills.
* Suspicious data is *labelled*, and callers decide whether to exclude it.
* Every finding is returned as a :class:`DataIssue` with a stable ``code``.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from ..models.results import DataIssue, IssueSeverity
from ..models.timeseries import Sample, TimeSeries

# --------------------------------------------------------------------------- units

_TEMPERATURE_UNITS = {"°C": ("°C", 1.0, 0.0), "C": ("°C", 1.0, 0.0), "K": ("°C", 1.0, -273.15)}
_ENERGY_FACTORS = {"Wh": 0.001, "kWh": 1.0, "MWh": 1000.0, "GJ": 277.7778, "MJ": 0.2777778}
_VOLUME_FACTORS = {"m³": 1.0, "m3": 1.0, "L": 0.001, "ft³": 0.0283168, "CCF": 2.83168}
_POWER_FACTORS = {"W": 1.0, "kW": 1000.0}


def normalize_unit(value: float, unit: str | None) -> tuple[float, str | None]:
    """Convert a value to the canonical unit used by the core.

    Canonical units: °C, kWh, m³, W. Unknown units are returned unchanged so
    the caller can raise a data issue.
    """
    if unit is None:
        return value, None
    if unit in ("°F", "F"):
        return (value - 32.0) * 5.0 / 9.0, "°C"
    if unit in _TEMPERATURE_UNITS:
        canon, factor, offset = _TEMPERATURE_UNITS[unit]
        return value * factor + offset, canon
    if unit in _ENERGY_FACTORS:
        return value * _ENERGY_FACTORS[unit], "kWh"
    if unit in _VOLUME_FACTORS:
        return value * _VOLUME_FACTORS[unit], "m³"
    if unit in _POWER_FACTORS:
        return value * _POWER_FACTORS[unit], "W"
    return value, unit


# --------------------------------------------------------------------------- report


@dataclass(slots=True)
class QualityReport:
    source: str
    issues: list[DataIssue] = field(default_factory=list)
    #: Time ranges flagged as unreliable (start, end).
    excluded: list[tuple[datetime, datetime]] = field(default_factory=list)
    total_samples: int = 0
    valid_samples: int = 0
    coverage: float = 0.0  # fraction of the window with a valid value

    def is_excluded(self, when: datetime) -> bool:
        return any(a <= when <= b for a, b in self.excluded)


def quality_score(report: QualityReport) -> float:
    """0..100 score: coverage weighted, minus penalties for warnings/errors.

    Each *kind* of problem (code and severity) counts once: nine identical
    jumps of a thermostat that measures its own radiator are one problem,
    not nine. Before, they took the score to 0 % although the room had data
    all the time, which read as "no data". The affected periods are still
    excluded from the analysis; this is only the summary number.
    """
    if report.total_samples == 0:
        return 0.0
    score = 100.0 * report.coverage
    kinds = {(issue.code, issue.severity) for issue in report.issues}
    for _code, severity in kinds:
        if severity == IssueSeverity.ERROR:
            score -= 25
        elif severity == IssueSeverity.WARNING:
            score -= 10
    return max(0.0, min(100.0, round(score, 1)))


# --------------------------------------------------------------------------- checks


def detect_gaps(
    series: TimeSeries, max_gap: timedelta, window_start: datetime, window_end: datetime
) -> list[tuple[datetime, datetime]]:
    """Periods where the value was unavailable or no update came for ``max_gap``.

    HA only records *changes*; a stable temperature can legitimately produce no
    new rows. ``max_gap`` should therefore be generous (hours, not minutes).
    """
    gaps: list[tuple[datetime, datetime]] = []
    gap_start: datetime | None = None
    last_valid: datetime | None = None
    for s in series.samples:
        if s.time < window_start or s.time > window_end:
            continue
        valid = isinstance(s.value, (int, float))
        if not valid:
            if gap_start is None:
                gap_start = s.time
            continue
        if gap_start is not None:
            gaps.append((gap_start, s.time))
            gap_start = None
        elif last_valid is not None and s.time - last_valid > max_gap:
            gaps.append((last_valid, s.time))
        last_valid = s.time
    if gap_start is not None:
        gaps.append((gap_start, window_end))
    return gaps


def detect_flatline(
    series: TimeSeries, min_duration: timedelta, *, min_samples: int = 1
) -> list[tuple[datetime, datetime, float]]:
    """Periods where a numeric value stays exactly identical for long.

    Room temperatures that do not change by even 0.01 °C for many hours while
    being re-reported usually indicate a frozen/cached value. Works for raw
    states and for hourly statistic means (each hour is one sample).
    """
    out: list[tuple[datetime, datetime, float]] = []
    run_start: datetime | None = None
    run_value: float | None = None
    run_count = 0
    last_time: datetime | None = None
    for t, v in series.numeric():
        if run_value is not None and v == run_value:
            run_count += 1
            last_time = t
            continue
        if (
            run_start is not None
            and last_time is not None
            and run_value is not None
            and last_time - run_start >= min_duration
            and run_count >= min_samples
        ):
            out.append((run_start, last_time, run_value))
        run_start, run_value, run_count, last_time = t, v, 1, t
    if (
        run_start is not None
        and last_time is not None
        and run_value is not None
        and last_time - run_start >= min_duration
        and run_count >= min_samples
    ):
        out.append((run_start, last_time, run_value))
    return out


@dataclass(slots=True)
class Step:
    time: datetime
    before: float
    after: float
    minutes: float

    @property
    def delta(self) -> float:
        return self.after - self.before


def detect_steps(
    series: TimeSeries,
    max_rate_per_hour: float,
    min_delta: float = 1.0,
    window: timedelta = timedelta(minutes=60),
) -> list[Step]:
    """Changes that are physically implausible for a room.

    A room full of air, walls and furniture cannot warm several degrees in a
    few minutes with a normal heater. Such jumps usually mean the sensor sits
    on or near the heat source (e.g. a radiator thermostat), or a data glitch.

    Every pair of samples at most ``window`` apart is checked (plus each
    consecutive pair), so a jump that arrives in several small updates is
    caught too. Overlapping detections are merged into one step.
    """
    values = series.numeric()
    found: list[tuple[int, int]] = []
    start = 0
    for i, (ti, vi) in enumerate(values):
        while start < i and ti - values[start][0] > window:
            start += 1
        candidates = range(start, i) if start < i else ()
        if i > 0 and (not candidates or candidates[0] > i - 1):
            candidates = range(i - 1, i)
        # newest first: the smallest window that explains the change
        for j in reversed(candidates):
            tj, vj = values[j]
            delta = vi - vj
            if abs(delta) < min_delta:
                continue
            minutes = max((ti - tj).total_seconds() / 60.0, 1.0)
            if abs(delta) / (minutes / 60.0) > max_rate_per_hour:
                found.append((j, i))
                break
    # merge overlapping index ranges
    merged: list[list[int]] = []
    for j, i in sorted(found):
        if merged and j <= merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], i)
        else:
            merged.append([j, i])
    steps: list[Step] = []
    for j, i in merged:
        (tj, vj), (ti, vi) = values[j], values[i]
        steps.append(Step(ti, vj, vi, max((ti - tj).total_seconds() / 60.0, 1.0)))
    return steps


def saturation_vapor_pressure(temp_c: float) -> float:
    """Magnus formula (hPa), valid roughly -45..60 °C."""
    return 6.112 * math.exp((17.62 * temp_c) / (243.12 + temp_c))


def expected_rh_after_warming(rh_before: float, t_before: float, t_after: float) -> float:
    """Relative humidity expected if the same air is warmed (absolute humidity constant)."""
    return rh_before * saturation_vapor_pressure(t_before) / saturation_vapor_pressure(t_after)


def clean_temperature_series(
    series: TimeSeries,
    *,
    window_start: datetime,
    window_end: datetime,
    valid_range: tuple[float, float] = (-10.0, 45.0),
    max_rate_per_hour: float = 4.0,
    flatline_hours: float = 12.0,
    humidity: TimeSeries | None = None,
) -> tuple[TimeSeries, QualityReport]:
    """Validate a room temperature series.

    Returns a series with out-of-range values set to ``None`` (unavailable)
    and a report. Steps and flatlines are reported and their time ranges are
    added to ``report.excluded`` so thermal analysis can skip them.
    """
    report = QualityReport(source=series.name)
    cleaned: list[Sample] = []
    lo, hi = valid_range
    out_of_range = 0
    for s in series.samples:
        report.total_samples += 1
        value = s.value
        if isinstance(value, (int, float)):
            if not lo <= value <= hi:
                out_of_range += 1
                value = None
            else:
                report.valid_samples += 1
        else:
            value = None
        cleaned.append(Sample(s.time, value))
    clean = TimeSeries(series.name, series.unit, cleaned)

    if out_of_range:
        report.issues.append(
            DataIssue(
                "out_of_range",
                series.name,
                IssueSeverity.WARNING,
                f"{out_of_range} values outside {lo}..{hi} °C ignored",
                details={"count": out_of_range},
            )
        )

    # coverage (step-wise): time with a numeric value / window length
    window = (window_end - window_start).total_seconds()
    covered = 0.0
    for s, dur in clean.durations(end=window_end):
        if isinstance(s.value, (int, float)):
            a = max(s.time, window_start)
            b = min(s.time + dur, window_end)
            if b > a:
                covered += (b - a).total_seconds()
    report.coverage = covered / window if window > 0 else 0.0

    # Unavailable blips of a few seconds (integration reloads) are not worth
    # reporting; real outages are.
    unavailable = [
        g
        for g in detect_gaps(clean, timedelta(hours=6), window_start, window_end)
        if g[1] - g[0] >= timedelta(minutes=30)
    ]
    for a, b in unavailable:
        report.issues.append(
            DataIssue(
                "gap",
                series.name,
                IssueSeverity.INFO,
                "No valid data in this period",
                start=a.isoformat(),
                end=b.isoformat(),
                details={"hours": round((b - a).total_seconds() / 3600, 1)},
            )
        )
        report.excluded.append((a, b))

    for a, b, v in detect_flatline(clean, timedelta(hours=flatline_hours), min_samples=3):
        report.issues.append(
            DataIssue(
                "flatline",
                series.name,
                IssueSeverity.WARNING,
                f"Value stuck at {v} for {round((b - a).total_seconds() / 3600, 1)} h",
                start=a.isoformat(),
                end=b.isoformat(),
                details={"value": v},
            )
        )
        report.excluded.append((a, b))

    for step in detect_steps(clean, max_rate_per_hour):
        details: dict[str, object] = {
            "before": step.before,
            "after": step.after,
            "minutes": round(step.minutes, 1),
        }
        if humidity is not None and step.delta > 0:
            rh_before = humidity.value_at(step.time - timedelta(minutes=step.minutes))
            rh_after = humidity.value_at(step.time)
            if isinstance(rh_before, (int, float)) and isinstance(rh_after, (int, float)):
                expected = expected_rh_after_warming(rh_before, step.before, step.after)
                details.update(
                    rh_before=rh_before, rh_after=rh_after, rh_expected=round(expected, 1)
                )
                # If the air had really warmed, RH would have dropped much more.
                details["humidity_inconsistent"] = (rh_after - expected) > 3.0
        report.issues.append(
            DataIssue(
                "implausible_step",
                series.name,
                IssueSeverity.WARNING,
                f"Temperature changed {step.delta:+.1f} °C within {step.minutes:.0f} min",
                start=(step.time - timedelta(minutes=step.minutes)).isoformat(),
                end=step.time.isoformat(),
                details=details,
            )
        )
        report.excluded.append((step.time - timedelta(minutes=step.minutes), step.time))
    return clean, report


def counter_deltas(
    series: TimeSeries, *, reset_ratio: float = 0.5
) -> tuple[list[tuple[datetime, datetime, float]], list[DataIssue]]:
    """Consumption between consecutive readings of a cumulative meter.

    * Unavailable readings are skipped (the next valid reading spans the gap).
    * A drop is treated as a meter reset when the new value is below
      ``reset_ratio`` of the previous one: consumption after the reset equals
      the new value. Smaller drops are reported as anomalies and ignored.
    """
    deltas: list[tuple[datetime, datetime, float]] = []
    issues: list[DataIssue] = []
    prev: tuple[datetime, float] | None = None
    for t, v in series.numeric():
        if prev is None:
            prev = (t, v)
            continue
        pt, pv = prev
        if v >= pv:
            deltas.append((pt, t, v - pv))
        elif v < pv * reset_ratio:
            deltas.append((pt, t, v))
            issues.append(
                DataIssue(
                    "counter_reset",
                    series.name,
                    IssueSeverity.INFO,
                    f"Meter reset detected ({pv} → {v})",
                    start=pt.isoformat(),
                    end=t.isoformat(),
                )
            )
        else:
            issues.append(
                DataIssue(
                    "counter_decrease",
                    series.name,
                    IssueSeverity.WARNING,
                    f"Meter value decreased ({pv} → {v}); reading ignored",
                    start=pt.isoformat(),
                    end=t.isoformat(),
                )
            )
            # Keep the previous (higher) reading as reference so a glitch does
            # not create phantom consumption when the value recovers.
            continue
        prev = (t, v)
    return deltas, issues
