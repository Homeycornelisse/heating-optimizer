"""Whole-house heat loss from daily heating energy versus temperature difference.

For each day ``d``::

    Q_d = UA × ΔT_d × 24 h  (+ residual)

with ``Q_d`` the useful heat (kWh_th) and ``ΔT_d`` the mean indoor-outdoor
difference. A least-squares fit of ``Q_d = a + b·ΔT_d`` gives ``UA = b/24``
(kW/K) and an intercept ``a`` that absorbs solar/internal gains (often
negative). This is the classic energy-signature method. It is reported only
with enough days, enough spread in ΔT and a reasonable fit.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from ..models.results import Confidence, Provenance, Value
from ..models.timeseries import TimeSeries


def degree_hours(outdoor: TimeSeries, base: float = 18.0, *, end=None) -> float:
    """Σ max(0, base - T_out) × hours (K·h), step-wise over the series."""
    total = 0.0
    for s, dur in outdoor.durations(end=end):
        if isinstance(s.value, (int, float)):
            total += max(0.0, base - s.value) * dur.total_seconds() / 3600.0
    return total


@dataclass(slots=True)
class HouseHeatLoss:
    ua: Value  # W/K
    intercept_kwh_per_day: float | None
    r_squared: float | None
    days: int
    slope_kwh_per_kday: float | None


def estimate_house_heat_loss(
    daily: Sequence[tuple[date, float, float]],
    *,
    min_days: int = 10,
    min_spread: float = 4.0,
    min_r2: float = 0.5,
) -> HouseHeatLoss:
    """``daily`` = (day, useful heat kWh_th, mean indoor-outdoor ΔT in K)."""
    pts = [(dt, q) for _, q, dt in daily if q >= 0 and dt > 0]
    n = len(pts)
    if n < min_days:
        return HouseHeatLoss(
            Value.unknown("W/K", f"Needs ≥{min_days} days with heating and temperature data ({n})"),
            None,
            None,
            n,
            None,
        )
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    if max(xs) - min(xs) < min_spread:
        return HouseHeatLoss(
            Value.unknown("W/K", "Outdoor temperature varied too little to separate gains"),
            None,
            None,
            n,
            None,
        )
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    sxy = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True))
    syy = sum((y - my) ** 2 for y in ys)
    slope = sxy / sxx
    intercept = my - slope * mx
    r2 = (sxy * sxy) / (sxx * syy) if syy > 0 else 0.0
    if slope <= 0 or r2 < min_r2:
        return HouseHeatLoss(
            Value.unknown("W/K", f"Energy signature fit too weak (R²={r2:.2f})"),
            intercept,
            r2,
            n,
            slope,
        )
    # standard error of the slope -> band
    resid = [y - (intercept + slope * x) for x, y in zip(xs, ys, strict=True)]
    se = math.sqrt(sum(r * r for r in resid) / max(n - 2, 1) / sxx)
    ua = slope * 1000.0 / 24.0
    band = 1.96 * se * 1000.0 / 24.0
    conf = Confidence.HIGH if n >= 30 and r2 >= 0.8 else Confidence.MEDIUM if r2 >= 0.7 else Confidence.LOW
    return HouseHeatLoss(
        Value(
            round(ua, 1),
            "W/K",
            Provenance.ESTIMATED,
            conf,
            low=round(max(0.0, ua - band), 1),
            high=round(ua + band, 1),
            samples=n,
            note=f"Energy signature over {n} days, R²={r2:.2f}",
        ),
        intercept,
        r2,
        n,
        slope,
    )


def season_estimate(
    loss: HouseHeatLoss,
    *,
    season_degree_days: float,
    heat_cost_per_kwh: float | None,
    indoor_minus_base: float = 0.0,
) -> Value:
    """Rough heating cost for a full season from the energy signature.

    ``season_degree_days`` is the user's/locale's typical number of heating
    degree days (K·day). Gains captured in the intercept are ignored, so the
    value is an upper estimate; the band reflects the UA uncertainty.
    """
    if not loss.ua.is_known or heat_cost_per_kwh is None or loss.ua.value is None:
        return Value.unknown("EUR", "Needs a house heat-loss estimate and prices")
    kwh = loss.ua.value * 24.0 / 1000.0 * (season_degree_days + indoor_minus_base)
    cost = kwh * heat_cost_per_kwh
    low = (loss.ua.low or loss.ua.value) * 24.0 / 1000.0 * season_degree_days * heat_cost_per_kwh
    high = (loss.ua.high or loss.ua.value) * 24.0 / 1000.0 * season_degree_days * heat_cost_per_kwh
    return Value(
        round(cost),
        "EUR",
        Provenance.ESTIMATED,
        Confidence.LOW if loss.ua.confidence != Confidence.HIGH else Confidence.MEDIUM,
        low=round(low),
        high=round(high),
        note="Energy signature × typical degree days; ignores free gains (upper estimate)",
    )
