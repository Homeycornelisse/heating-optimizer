"""Per-room thermal profile."""

from __future__ import annotations

import math
import statistics
from bisect import bisect_right
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

from ..analytics.humidity import analyze_humidity
from ..models.results import Confidence, DataIssue, IssueSeverity, Provenance, Value
from ..models.timeseries import TimeSeries
from ..validation.quality import QualityReport, clean_temperature_series, quality_score
from .segments import CoolingSegment, HeatingSegment, find_cooling_segments, find_heating_segments


@dataclass(slots=True)
class RoomData:
    """Everything the engine may use for one room. Missing series are ``None``."""

    room_id: str
    name: str
    window_start: datetime
    window_end: datetime
    temperature: TimeSeries
    setpoint: TimeSeries | None = None  # None value inside = thermostat off
    heating_active: TimeSeries | None = None  # bool: heating actually requested
    humidity: TimeSeries | None = None
    windows: list[TimeSeries] = field(default_factory=list)  # bool: True = open
    outdoor: TimeSeries | None = None
    hourly_temperature: TimeSeries | None = None  # long-term statistics (mean)
    hourly_outdoor: TimeSeries | None = None
    power: TimeSeries | None = None  # W, electric heater in this room
    ventilation: TimeSeries | None = None  # numeric ventilation level
    ventilation_type: str | None = None
    uncontrolled_radiator: bool = False
    insulation: str | None = None  # building insulation level, for surface temperature
    max_plausible_rate: float = 4.0  # °C/h, see CALCULATIONS.md


@dataclass(slots=True)
class RoomThermalProfile:
    room_id: str
    name: str
    heating_rate: Value
    cooling_rate: Value
    heatup_time: Value
    recovery_minutes_per_degree: Value
    time_constant: Value
    equilibrium_offset: Value
    stability: Value
    setpoint_deviation: Value
    overshoot: Value
    heating_hours_per_day: Value
    window_open_heating_minutes: Value
    indoor_outdoor_slope: Value
    heat_loss_coefficient: Value
    ventilation_effect: Value
    humidity_comfort: Value
    mould_risk_hours: Value
    min_safe_temperature: Value
    humidity_info: dict[str, Any]
    data_quality: float
    quality: QualityReport
    heating_segments: list[HeatingSegment] = field(default_factory=list)
    cooling_segments: list[CoolingSegment] = field(default_factory=list)
    long_term_issues: list[DataIssue] = field(default_factory=list)
    #: Periods of >= 3 h heat request in which the room did not warm up.
    ineffective_heating: list[dict[str, Any]] = field(default_factory=list)
    #: Comfort advice from the long daily log (analytics/comfort_advice.py);
    #: set by the engine, None when not calculated.
    comfort_advice: Any = None

    def as_dict(self) -> dict[str, Any]:
        values = {
            k: getattr(self, k).as_dict()
            for k in (
                "heating_rate",
                "cooling_rate",
                "heatup_time",
                "recovery_minutes_per_degree",
                "time_constant",
                "equilibrium_offset",
                "stability",
                "setpoint_deviation",
                "overshoot",
                "heating_hours_per_day",
                "window_open_heating_minutes",
                "indoor_outdoor_slope",
                "heat_loss_coefficient",
                "ventilation_effect",
                "humidity_comfort",
                "mould_risk_hours",
                "min_safe_temperature",
            )
        }
        return {
            "room_id": self.room_id,
            "name": self.name,
            "values": values,
            "data_quality": self.data_quality,
            "humidity": self.humidity_info,
            "issues": [i.as_dict() for i in self.quality.issues + self.long_term_issues],
            "ineffective_heating": self.ineffective_heating,
            "comfort_advice": self.comfort_advice.as_dict() if self.comfort_advice is not None else None,
            "heating_segments": [
                {
                    "start": s.start.isoformat(),
                    "end": s.end.isoformat(),
                    "setpoint": s.setpoint,
                    "start_temp": s.start_temp,
                    "end_temp": s.end_temp,
                    "rate": _r(s.rate),
                    "reached": s.reached,
                    "interrupted": s.interrupted,
                    "reliable": s.reliable,
                    "overshoot": _r(s.overshoot),
                    "notes": s.notes,
                }
                for s in self.heating_segments
            ],
            "cooling_segments": [
                {
                    "start": s.start.isoformat(),
                    "end": s.end.isoformat(),
                    "start_temp": s.start_temp,
                    "end_temp": s.end_temp,
                    "rate": _r(s.rate),
                    "reliable": s.reliable,
                    "outdoor_mean": _r(s.outdoor_mean),
                    "tau_h": _r(s.fit.tau_h) if s.fit else None,
                    "equilibrium": _r(s.fit.equilibrium) if s.fit else None,
                    "r_squared": _r(s.fit.r_squared, 3) if s.fit else None,
                    "ventilation_level": _r(s.ventilation_level),
                    "notes": s.notes,
                }
                for s in self.cooling_segments
            ],
        }


def _r(v: float | None, nd: int = 2) -> float | None:
    return None if v is None else round(v, nd)


def _count_confidence(n: int) -> Confidence:
    if n >= 5:
        return Confidence.HIGH
    if n >= 2:
        return Confidence.MEDIUM
    if n == 1:
        return Confidence.LOW
    return Confidence.INSUFFICIENT


def _median_value(
    values: list[float], unit: str, provenance: Provenance, note: str, *, nd: int = 2
) -> Value:
    if not values:
        return Value.unknown(unit, note)
    med = statistics.median(values)
    return Value(
        round(med, nd),
        unit,
        provenance,
        _count_confidence(len(values)),
        low=round(min(values), nd),
        high=round(max(values), nd),
        samples=len(values),
    )


def _truthy(v: object) -> bool:
    if isinstance(v, bool):
        return v
    return isinstance(v, (int, float)) and v > 0


def _bool_at(series: TimeSeries | None, t: datetime) -> bool:
    return series is not None and _truthy(series.value_at(t))


def _hours_true(series: TimeSeries, start: datetime, end: datetime) -> float:
    total = 0.0
    for s, dur in series.durations(end=end):
        if _truthy(s.value):
            a, b = max(s.time, start), min(s.time + dur, end)
            if b > a:
                total += (b - a).total_seconds() / 3600.0
    return total


def _stability(
    temperature: TimeSeries,
    setpoint: TimeSeries,
    end: datetime,
    report: QualityReport,
    settle_band: float = 0.3,
) -> tuple[float | None, float | None, float]:
    """Time-weighted std-dev and mean of (T - setpoint) while a setpoint is held.

    Counting starts once the room has come within ``settle_band`` of a new
    setpoint (heat-up and cool-down phases are not "instability").
    """
    effective: list[tuple[datetime, object]] = []
    last_value: object = object()
    for s in setpoint.samples:
        if s.value != last_value:
            effective.append((s.time, s.value))
            last_value = s.value
    eff_times = [e[0] for e in effective]
    weights: list[tuple[float, float]] = []
    settled_for: int | None = None
    for s, dur in temperature.durations(end=end):
        if not isinstance(s.value, (int, float)) or report.is_excluded(s.time):
            continue
        idx = bisect_right(eff_times, s.time) - 1
        if idx < 0:
            continue
        sp = effective[idx][1]
        if not isinstance(sp, (int, float)):
            continue
        if settled_for != idx:
            if abs(s.value - sp) > settle_band:
                continue
            settled_for = idx
        weights.append((s.value - sp, dur.total_seconds() / 3600.0))
    hours = sum(w for _, w in weights)
    if hours < 2.0:
        return None, None, hours
    mean = sum(d * w for d, w in weights) / hours
    var = sum(w * (d - mean) ** 2 for d, w in weights) / hours
    return math.sqrt(var), mean, hours


def _regression(xs: list[float], ys: list[float]) -> tuple[float, float, float] | None:
    n = len(xs)
    if n < 24:
        return None
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx < 1e-9 or syy < 1e-9:
        return None
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    slope = sxy / sxx
    r = sxy / math.sqrt(sxx * syy)
    return slope, my - slope * mx, r


def analyze_room(data: RoomData) -> RoomThermalProfile:
    clean, report = clean_temperature_series(
        data.temperature,
        window_start=data.window_start,
        window_end=data.window_end,
        max_rate_per_hour=data.max_plausible_rate,
        humidity=data.humidity,
    )
    long_term_issues: list[DataIssue] = []
    if data.hourly_temperature is not None:
        _, lt_report = clean_temperature_series(
            data.hourly_temperature,
            window_start=data.hourly_temperature.start or data.window_start,
            window_end=data.window_end,
            max_rate_per_hour=1e9,  # hourly means hide steps; only check flatlines
            flatline_hours=12.0,
        )
        long_term_issues = [
            DataIssue(
                i.code,
                f"{i.source} (statistics)",
                i.severity,
                i.message,
                i.start,
                i.end,
                i.details,
            )
            for i in lt_report.issues
            if i.code == "flatline"
        ]

    heating: list[HeatingSegment] = []
    cooling: list[CoolingSegment] = []
    if data.setpoint is not None:
        heating = find_heating_segments(clean, data.setpoint, excluded=report.excluded)
        cooling = find_cooling_segments(
            clean,
            data.setpoint,
            heating_active=data.heating_active,
            outdoor=data.outdoor,
            excluded=report.excluded,
        )

    # Safety net: a heat-up faster than physically plausible for a room is a
    # measurement artefact (sensor at the radiator), even if no single step
    # was detected. It is excluded and reported, never published as a rate.
    for seg in heating:
        if seg.reliable and seg.rate is not None and seg.rate > data.max_plausible_rate:
            seg.reliable = False
            seg.notes.append("implausible_rate")
            report.issues.append(
                DataIssue(
                    "implausible_heating_rate",
                    data.temperature.name,
                    IssueSeverity.WARNING,
                    f"Heat-up of {seg.rate:.1f} °C/h is faster than plausible for a room",
                    start=seg.start.isoformat(),
                    end=seg.end.isoformat(),
                    details={"before": seg.start_temp, "after": seg.end_temp, "rate": round(seg.rate, 2)},
                )
            )

    reliable_heat = [s for s in heating if s.reliable and s.rate is not None and s.hours > 0.15]
    reached = [s for s in reliable_heat if s.reached]
    no_setpoint = "No thermostat/setpoint history configured" if data.setpoint is None else None

    heating_rate = _median_value(
        [s.rate for s in reliable_heat if s.rate and s.rate > 0],
        "°C/h",
        Provenance.CALCULATED,
        no_setpoint or "No reliable heating periods found",
    )
    heatup_time = _median_value(
        [s.hours * 60 for s in reached],
        "min",
        Provenance.CALCULATED,
        no_setpoint or "No completed heat-up periods found",
        nd=0,
    )
    recovery = _median_value(
        [s.hours * 60 / s.lift for s in reached if s.lift > 0],
        "min/°C",
        Provenance.CALCULATED,
        no_setpoint or "No completed heat-up periods found",
        nd=0,
    )
    overshoot = _median_value(
        [s.overshoot for s in reached if s.overshoot is not None],
        "°C",
        Provenance.CALCULATED,
        no_setpoint or "No completed heat-up periods found",
    )

    reliable_cool = [s for s in cooling if s.reliable or s.hours >= 2]
    cooling_rate = _median_value(
        [s.rate for s in reliable_cool if s.rate is not None],
        "°C/h",
        Provenance.CALCULATED,
        no_setpoint or "No free-cooling periods found",
    )
    good_fits = [s for s in reliable_cool if s.fit and s.fit.r_squared >= 0.8 and not s.fit.at_bound]
    tau_vals = [s.fit.tau_h for s in good_fits if s.fit]
    time_constant = _median_value(
        tau_vals, "h", Provenance.ESTIMATED, "No cooling period fits the RC model well enough"
    )
    if time_constant.is_known and good_fits:
        avg_r2 = sum(s.fit.r_squared for s in good_fits if s.fit) / len(good_fits)
        if avg_r2 < 0.9 and time_constant.confidence == Confidence.HIGH:
            time_constant.confidence = Confidence.MEDIUM
        time_constant.note = f"1R1C model, mean R² {avg_r2:.2f}"
    offsets = [
        s.fit.equilibrium - s.outdoor_mean
        for s in good_fits
        if s.fit and not s.fit.fixed_equilibrium and s.outdoor_mean is not None
    ]
    equilibrium_offset = _median_value(
        offsets,
        "°C",
        Provenance.ESTIMATED,
        "Needs cooling periods with a fitted equilibrium and an outdoor sensor",
    )
    if equilibrium_offset.is_known:
        equilibrium_offset.note = (
            "Equilibrium temperature without own heating minus outdoor temperature; "
            "a large value means heat from neighbouring rooms or internal gains"
        )

    if data.setpoint is not None:
        std, mean_dev, hold_hours = _stability(clean, data.setpoint, data.window_end, report)
    else:
        std, mean_dev, hold_hours = None, None, 0.0
    conf = (
        Confidence.HIGH
        if hold_hours >= 48
        else Confidence.MEDIUM
        if hold_hours >= 12
        else Confidence.LOW
    )
    stability = (
        Value(round(std, 2), "°C", Provenance.CALCULATED, conf, samples=int(hold_hours))
        if std is not None
        else Value.unknown("°C", no_setpoint or "Less than 2 h with a held setpoint")
    )
    setpoint_dev = (
        Value(round(mean_dev, 2), "°C", Provenance.CALCULATED, conf, samples=int(hold_hours))
        if mean_dev is not None
        else Value.unknown("°C", no_setpoint or "Less than 2 h with a held setpoint")
    )

    window_days = (data.window_end - data.window_start).total_seconds() / 86400.0
    if data.heating_active is not None and window_days > 0:
        hrs = _hours_true(data.heating_active, data.window_start, data.window_end)
        heating_hours = Value(
            round(hrs / window_days, 2),
            "h/d",
            Provenance.MEASURED,
            Confidence.HIGH if window_days >= 3 else Confidence.MEDIUM,
            note="Time with active heat request; not equal to energy",
        )
    else:
        heating_hours = Value.unknown("h/d", "No heat-demand or hvac_action data")

    if data.windows and data.heating_active is not None:
        minutes = 0.0
        times = sorted(
            {s.time for w in data.windows for s in w.samples}
            | {s.time for s in data.heating_active.samples}
        )
        times = [t for t in times if data.window_start <= t <= data.window_end]
        for a, b in zip(times, [*times[1:], data.window_end], strict=True):
            if any(_bool_at(w, a) for w in data.windows) and _bool_at(data.heating_active, a):
                minutes += (b - a).total_seconds() / 60.0
        window_heat = Value(round(minutes), "min", Provenance.MEASURED, Confidence.HIGH)
    else:
        window_heat = Value.unknown("min", "Needs window sensors and heat-demand data")

    slope_val = Value.unknown("K/K", "Needs ≥24 h of hourly indoor and outdoor statistics")
    if data.hourly_temperature is not None and data.hourly_outdoor is not None:
        out_map = {t: v for t, v in data.hourly_outdoor.numeric()}
        excluded_lt = [
            (datetime.fromisoformat(i.start), datetime.fromisoformat(i.end))
            for i in long_term_issues
            if i.start and i.end
        ]
        pairs = [
            (out_map[t], v)
            for t, v in data.hourly_temperature.numeric()
            if t in out_map and not any(a <= t <= b for a, b in excluded_lt)
        ]
        reg = _regression([p[0] for p in pairs], [p[1] for p in pairs])
        if reg is not None:
            slope, _, r = reg
            slope_val = Value(
                round(slope, 3),
                "K/K",
                Provenance.CALCULATED,
                Confidence.MEDIUM if abs(r) >= 0.5 and len(pairs) >= 168 else Confidence.LOW,
                samples=len(pairs),
                note=f"Indoor change per 1 K outdoor change, r={r:.2f}; includes thermostat effect",
            )

    heat_loss = _electric_heat_loss(data, report)
    ventilation_effect = _ventilation_effect(data, cooling)
    hum = analyze_humidity(
        clean,
        data.humidity,
        data.outdoor,
        data.window_start,
        data.window_end,
        insulation=data.insulation,
        excluded=report.excluded,
    )
    # Lowest *measured* room temperature (2nd percentile, so one glitch does not
    # count). Setpoints are not used: a frost-protection setpoint of 5 °C says
    # nothing about how cold the room actually got.
    measured = sorted(
        float(s.value)
        for s in clean.samples
        if isinstance(s.value, (int, float)) and not isinstance(s.value, bool) and not report.is_excluded(s.time)
    )
    lowest = [measured[int(len(measured) * 0.02)]] if measured else []

    return RoomThermalProfile(
        room_id=data.room_id,
        name=data.name,
        heating_rate=heating_rate,
        cooling_rate=cooling_rate,
        heatup_time=heatup_time,
        recovery_minutes_per_degree=recovery,
        time_constant=time_constant,
        equilibrium_offset=equilibrium_offset,
        stability=stability,
        setpoint_deviation=setpoint_dev,
        overshoot=overshoot,
        heating_hours_per_day=heating_hours,
        window_open_heating_minutes=window_heat,
        indoor_outdoor_slope=slope_val,
        heat_loss_coefficient=heat_loss,
        ventilation_effect=ventilation_effect,
        humidity_comfort=hum.comfort_share,
        mould_risk_hours=hum.mould_risk_hours,
        min_safe_temperature=hum.min_safe_temperature,
        humidity_info={
            "below_share": hum.below_share,
            "above_share": hum.above_share,
            "median_rh": hum.median_rh,
            "condensation_hours_per_day": hum.condensation_hours,
            "surface_factor": hum.surface_factor,
            "lowest_room_temperature": round(min(lowest), 1) if lowest else None,
        },
        data_quality=quality_score(report),
        quality=report,
        heating_segments=heating,
        cooling_segments=cooling,
        long_term_issues=long_term_issues,
        ineffective_heating=ineffective_heating_periods(
            clean, data.setpoint, data.heating_active, report, end=data.window_end
        ),
    )


def _electric_heat_loss(data: RoomData, report: QualityReport) -> Value:
    """Room heat loss coefficient (W/K) - only for rooms with a metered electric heater.

    UA = mean heater power / mean (T_in - T_out) over the window. This holds
    only if (a) the metered heater is the only heat source of the room and (b)
    the period is long enough that stored heat averages out. With a
    hydronic system the room's heat input is unknown, so no value is given.
    """
    note = "Only available for rooms with a metered electric heater"
    if data.power is None or data.outdoor is None:
        return Value.unknown("W/K", note)
    days = (data.window_end - data.window_start).total_seconds() / 86400.0
    if days < 3:
        return Value.unknown("W/K", "Needs at least 3 days of data")
    energy_wh = 0.0
    hours = 0.0
    for s, dur in data.power.durations(end=data.window_end):
        if isinstance(s.value, (int, float)) and s.value >= 0:
            h = dur.total_seconds() / 3600.0
            energy_wh += s.value * h
            hours += h
    if hours < days * 24 * 0.8:
        return Value.unknown("W/K", "Power data covers less than 80 % of the window")
    diffs: list[tuple[float, float]] = []
    for s, dur in data.temperature.durations(end=data.window_end):
        if isinstance(s.value, (int, float)) and not report.is_excluded(s.time):
            out = data.outdoor.value_at(s.time)
            if isinstance(out, (int, float)):
                diffs.append((s.value - out, dur.total_seconds() / 3600.0))
    w = sum(d[1] for d in diffs)
    if w < days * 24 * 0.8:
        return Value.unknown("W/K", "Temperature data covers less than 80 % of the window")
    mean_dt = sum(d * h for d, h in diffs) / w
    if mean_dt < 8.0:
        return Value.unknown("W/K", "Indoor-outdoor difference too small (< 8 K) for a reliable value")
    mean_power = energy_wh / hours
    if mean_power < 5.0:
        # A heater that (almost) never ran gives 0 W/K, which would mean a
        # perfectly insulated room. That is not a measurement, it is no data.
        return Value.unknown("W/K", "The heater hardly ran in this period, so its power says nothing about heat loss")
    ua = mean_power / mean_dt
    return Value(
        round(ua, 1),
        "W/K",
        Provenance.ESTIMATED,
        Confidence.MEDIUM if days >= 7 else Confidence.LOW,
        low=round(ua * 0.75, 1),
        high=round(ua * 1.25, 1),
        note="Assumes the metered heater is the only heat source; ignores sun, people, neighbours",
    )


def _weighted_mean(series: TimeSeries, start: datetime, end: datetime) -> float | None:
    total = weight = 0.0
    for s, dur in series.durations(end=end):
        if not isinstance(s.value, (int, float)) or isinstance(s.value, bool):
            continue
        a, b = max(s.time, start), min(s.time + dur, end)
        if b > a:
            w = (b - a).total_seconds()
            total += s.value * w
            weight += w
    return total / weight if weight else None


def _ventilation_effect(data: RoomData, cooling: list[CoolingSegment]) -> Value:
    """How much faster the room loses heat with high ventilation (%).

    Per free-cooling period the heat-loss rate is normalised for the
    indoor-outdoor difference: k = cooling rate / (T_start - T_outdoor) [1/h].
    Periods are split at the midpoint between the lowest and highest
    ventilation level seen. Effect = mean k(high) / mean k(low) - 1.

    Doors, sun and neighbouring rooms also change k, so confidence is never
    "high" and a single period per group gives "low".
    """
    if data.ventilation is None:
        note = (
            "Choose a ventilation entity for this room to measure its effect"
            if data.ventilation_type in ("mechanical_supply", "mechanical_exhaust", "balanced_hr", "hybrid")
            else "No ventilation entity configured"
        )
        return Value.unknown("%", note)
    levels = [v for _, v in data.ventilation.numeric()]
    if not levels or max(levels) - min(levels) <= 0:
        return Value.unknown("%", "Ventilation level did not change in the analysed period")
    mid = (min(levels) + max(levels)) / 2.0
    high: list[float] = []
    low: list[float] = []
    for seg in cooling:
        seg.ventilation_level = _weighted_mean(data.ventilation, seg.start, seg.end)
        if seg.ventilation_level is None or seg.outdoor_mean is None or seg.rate is None:
            continue
        dt = seg.start_temp - seg.outdoor_mean
        if dt < 3.0 or seg.rate <= 0:
            continue
        k = seg.rate / dt
        (high if seg.ventilation_level > mid else low).append(k)
    if not high or not low:
        return Value.unknown(
            "%", "Needs cooling periods with both low and high ventilation (found "
            f"{len(low)} low, {len(high)} high)"
        )
    ratio = (sum(high) / len(high)) / (sum(low) / len(low))
    conf = Confidence.MEDIUM if len(high) >= 3 and len(low) >= 3 else Confidence.LOW
    return Value(
        round((ratio - 1.0) * 100.0, 0),
        "%",
        Provenance.CALCULATED,
        conf,
        samples=len(high) + len(low),
        note=(
            f"Heat-loss rate with high vs low ventilation, corrected for outdoor temperature "
            f"({len(high)} high, {len(low)} low periods)"
        ),
    )


#: A heat request this long without the room warming means no heat arrives.
INEFFECTIVE_MIN = timedelta(hours=3)
INEFFECTIVE_MAX_RISE = 0.3  # °C
INEFFECTIVE_MIN_GAP = 0.5  # °C below the setpoint during the whole period


def ineffective_heating_periods(
    temperature: TimeSeries,
    setpoint: TimeSeries | None,
    heating_active: TimeSeries | None,
    report: QualityReport,
    end: datetime | None = None,
) -> list[dict[str, Any]]:
    """Periods where heat was requested for hours but the room did not warm up.

    A working radiator warms a room that is clearly below its setpoint within
    an hour or so. When the thermostat keeps asking for heat for 3 hours or
    more, the room stays at least 0.5 °C below the setpoint, and the
    temperature rises less than 0.3 °C, no hot water reaches the radiator:
    a stuck valve pin, air in the radiator, or a closed hand valve. Meanwhile
    the boiler runs for nothing (and warms rooms with an open radiator).
    """
    if heating_active is None or setpoint is None:
        return []
    periods: list[tuple[datetime, datetime]] = []
    start: datetime | None = None
    last_end: datetime | None = None
    for smp, dur in heating_active.durations(end=end):
        on = smp.value is True or (
            isinstance(smp.value, (int, float)) and not isinstance(smp.value, bool) and smp.value > 0
        )
        if on and start is None:
            start = smp.time
        if not on and start is not None:
            periods.append((start, smp.time))
            start = None
        last_end = smp.time + dur
    if start is not None and last_end is not None:
        periods.append((start, last_end))
    out: list[dict[str, Any]] = []
    for a, b in periods:
        if b - a < INEFFECTIVE_MIN:
            continue
        temps = [
            float(x.value)
            for x in temperature.samples
            if a <= x.time <= b and isinstance(x.value, (int, float)) and not report.is_excluded(x.time)
        ]
        t0 = temperature.value_at(a)
        if not isinstance(t0, (int, float)) or len(temps) < 3:
            continue
        sps = [
            float(x.value)
            for x in setpoint.samples
            if a <= x.time <= b and isinstance(x.value, (int, float))
        ]
        sp0 = setpoint.value_at(a)
        if isinstance(sp0, (int, float)):
            sps.append(float(sp0))
        if not sps:
            continue
        sp = min(sps)
        if max(temps) - t0 >= INEFFECTIVE_MAX_RISE or sp - max(temps) < INEFFECTIVE_MIN_GAP:
            continue
        out.append(
            {
                "start": a.isoformat(),
                "end": b.isoformat(),
                "hours": round((b - a).total_seconds() / 3600, 1),
                "start_temp": round(float(t0), 1),
                "max_temp": round(max(temps), 1),
                "setpoint": sp,
            }
        )
    return out
