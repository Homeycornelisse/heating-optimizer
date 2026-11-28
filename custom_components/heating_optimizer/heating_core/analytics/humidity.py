"""Humidity: comfort band and mould/condensation risk on cold surfaces.

Physics (see docs/CALCULATIONS.md, section "Luchtvochtigheid"):

* Saturation vapour pressure (Magnus): ``e_s(T) = 6.112·exp(17.62·T/(243.12+T))`` hPa.
* Actual vapour pressure: ``e = RH/100 · e_s(T_air)``. When air cools without
  ventilation, ``e`` stays the same, so the relative humidity rises.
* Coldest inner surface (window frame, outer-wall corner) is estimated with the
  temperature factor ``f``: ``T_s = T_out + f·(T_in − T_out)``.
* Surface humidity ``RH_s = 100·e / e_s(T_s)``. Mould can grow when it stays
  at or above 80 %; at 100 % water condenses.

The surface temperature is an *estimate*: it depends on ``f``, which follows
from the configured insulation level. Results are labelled ESTIMATED.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from ..models.results import Confidence, Provenance, Value
from ..models.timeseries import TimeSeries
from ..validation.quality import saturation_vapor_pressure

COMFORT_LOW = 40.0
COMFORT_HIGH = 60.0
MOULD_RH = 80.0

#: Temperature factor of the coldest surface per insulation level. Dutch
#: building regulations require f >= 0.65 for new homes; older homes with
#: thermal bridges are lower.
SURFACE_FACTOR = {
    "poor": 0.5,
    "moderate": 0.6,
    "good": 0.7,
    "very_good": 0.8,
}
DEFAULT_SURFACE_FACTOR = 0.6


def surface_factor(insulation: str | None) -> float:
    return SURFACE_FACTOR.get(insulation or "", DEFAULT_SURFACE_FACTOR)


def dew_point(temp_c: float, rh: float) -> float:
    """Dew point (°C), inverse Magnus."""
    e = max(rh, 0.1) / 100.0 * saturation_vapor_pressure(temp_c)
    g = math.log(e / 6.112)
    return 243.12 * g / (17.62 - g)


def temp_for_vapour_pressure(e_hpa: float) -> float:
    """Temperature at which ``e_s(T) == e_hpa`` (i.e. the dew point of that vapour)."""
    g = math.log(e_hpa / 6.112)
    return 243.12 * g / (17.62 - g)


def _percentile(values: list[float], q: float) -> float:
    s = sorted(values)
    k = (len(s) - 1) * q
    lo, hi = math.floor(k), math.ceil(k)
    return s[lo] if lo == hi else s[lo] + (s[hi] - s[lo]) * (k - lo)


@dataclass(slots=True)
class HumidityResult:
    comfort_share: Value  # % of time 40-60 %
    below_share: float | None
    above_share: float | None
    mould_risk_hours: Value  # hours per day with estimated surface RH >= 80 %
    condensation_hours: float | None
    min_safe_temperature: Value  # °C
    median_rh: float | None
    surface_factor: float


def analyze_humidity(
    temperature: TimeSeries,
    humidity: TimeSeries | None,
    outdoor: TimeSeries | None,
    start: datetime,
    end: datetime,
    *,
    insulation: str | None = None,
    excluded: list[tuple[datetime, datetime]] | None = None,
) -> HumidityResult:
    f = surface_factor(insulation)
    unknown = HumidityResult(
        Value.unknown("%", "No humidity sensor for this room"),
        None,
        None,
        Value.unknown("h/d", "No humidity sensor for this room"),
        None,
        Value.unknown("°C", "No humidity sensor for this room"),
        None,
        f,
    )
    if humidity is None or not humidity.numeric():
        return unknown
    excluded = excluded or []

    # Step-wise walk over all change times of the involved series.
    times = sorted(
        {s.time for s in humidity.samples}
        | {s.time for s in temperature.samples}
        | ({s.time for s in outdoor.samples} if outdoor is not None else set())
    )
    times = [t for t in times if start <= t <= end]
    hours_total = in_band = below = above = 0.0
    surf_hours = risk_hours = cond_hours = 0.0
    vapour: list[float] = []
    outs: list[float] = []
    rh_values: list[float] = []
    for a, b in zip(times, [*times[1:], end], strict=True):
        if b <= a:
            continue
        rh = humidity.value_at(a)
        t_in = temperature.value_at(a)
        if not isinstance(rh, (int, float)) or not 0 < rh <= 100:
            continue
        h = (b - a).total_seconds() / 3600.0
        hours_total += h
        rh_values.append(float(rh))
        if rh < COMFORT_LOW:
            below += h
        elif rh > COMFORT_HIGH:
            above += h
        else:
            in_band += h
        if not isinstance(t_in, (int, float)) or any(x <= a <= y for x, y in excluded):
            continue
        e = rh / 100.0 * saturation_vapor_pressure(t_in)
        vapour.append(e)
        t_out = outdoor.value_at(a) if outdoor is not None else None
        if not isinstance(t_out, (int, float)) or t_in - t_out < 3:
            continue  # surface estimate only meaningful when it is cold outside
        outs.append(float(t_out))
        t_s = t_out + f * (t_in - t_out)
        rh_s = 100.0 * e / saturation_vapor_pressure(t_s)
        surf_hours += h
        if rh_s >= MOULD_RH:
            risk_hours += h
        if rh_s >= 100.0:
            cond_hours += h

    cold_days = surf_hours / 24.0  # per day *of cold weather with data*
    if hours_total < 24:
        note = f"Needs at least 24 h of humidity data ({hours_total:.0f} h)"
        return HumidityResult(
            Value.unknown("%", note), None, None, Value.unknown("h/d", note), None,
            Value.unknown("°C", note), None, f,
        )
    conf = Confidence.HIGH if hours_total >= 24 * 7 else Confidence.MEDIUM
    comfort = Value(
        round(100.0 * in_band / hours_total, 0),
        "%",
        Provenance.MEASURED,
        conf,
        samples=int(hours_total),
        note=f"Share of time with humidity between {COMFORT_LOW:.0f} and {COMFORT_HIGH:.0f} %",
    )
    if surf_hours >= 24:
        mould = Value(
            round(risk_hours / cold_days, 1),
            "h/d",
            Provenance.ESTIMATED,
            Confidence.MEDIUM if surf_hours >= 24 * 7 else Confidence.LOW,
            samples=int(surf_hours),
            note=(
                f"Hours per day the coldest surface is estimated at ≥{MOULD_RH:.0f} % humidity "
                f"(surface factor f={f:g} from insulation level)"
            ),
        )
    else:
        mould = Value.unknown("h/d", "Needs an outdoor sensor and at least 24 h of cold weather")

    min_safe = Value.unknown("°C", "Needs an outdoor sensor and at least 24 h of cold weather")
    if surf_hours >= 24 and vapour and outs:
        # Conservative: humid moments (75th percentile vapour pressure) on a
        # cold night (10th percentile outdoor temperature).
        e_ref = _percentile(vapour, 0.75)
        t_out_ref = _percentile(outs, 0.10)
        t_surface_needed = temp_for_vapour_pressure(e_ref / (MOULD_RH / 100.0))
        t_min = t_out_ref + (t_surface_needed - t_out_ref) / f
        min_safe = Value(
            round(t_min, 1),
            "°C",
            Provenance.ESTIMATED,
            Confidence.LOW if surf_hours < 24 * 7 else Confidence.MEDIUM,
            note=(
                f"Lowest room temperature that keeps the coldest surface below {MOULD_RH:.0f} % "
                f"humidity on a cold night ({t_out_ref:.1f} °C outside) with typical moisture "
                f"(dew point {temp_for_vapour_pressure(e_ref):.1f} °C), f={f:g}"
                + (
                    ". Above normal comfort temperatures: the air is too humid to solve this by "
                    "heating, so lower the humidity instead"
                    if t_min > 21.0
                    else ""
                )
            ),
        )
    return HumidityResult(
        comfort,
        round(100.0 * below / hours_total, 0),
        round(100.0 * above / hours_total, 0),
        mould,
        round(cond_hours / cold_days, 2) if surf_hours >= 24 else None,
        min_safe,
        round(_percentile(rh_values, 0.5), 0),
        f,
    )
