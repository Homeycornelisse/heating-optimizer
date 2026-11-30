"""The heating limit of this house, learned from its own gas use.

Every house has an outdoor temperature above which it keeps itself warm with
sun, people and appliances: the heating limit (stookgrens). Tables use about
16-18 °C, but a well insulated apartment may need no heating from 13 °C, and
an old draughty house still heats at 17 °C.

Gas per day plotted against the mean outdoor temperature shows it: below the
limit use rises in a straight line as it gets colder, above it use is flat
(hot water and cooking only). This is a change-point model::

    gas = base + slope · max(0, limit − T_out)

For each candidate limit (10-20 °C in steps of 0.5) the best ``base`` and
``slope`` follow from ordinary least squares; the candidate with the smallest
error wins. The knee can only be seen with days on both sides of it, so the
result stays unknown until there are enough warm and cold days. Then the
season switch, degree days and the savings baseline use this house's own
limit instead of a table value.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from ..models.results import Confidence, Provenance, Value
from ..models.status import ModelStatus

CANDIDATES = [10.0 + 0.5 * i for i in range(21)]  # 10.0 .. 20.0 °C
MIN_DAYS = 14
MIN_EACH_SIDE = 3
MIN_R2 = 0.6
DEFAULT_LIMIT = 15.5
#: "Heating evidently off": a day below OFF_COLD_BELOW with gas at the level of
#: days from OFF_WARM_FROM (hot water and cooking only).
OFF_WARM_FROM = 16.0
OFF_COLD_BELOW = 12.0  # midpoint of the fixed 14.5-16.5 band used without data
#: A fit counts as validated only when it predicts unseen days within this
#: error (MAE as % of their mean use) and its band is at most VALIDATED_BAND
#: wide. Own design choices, see docs/MODEL_VALIDATION.md.
VALIDATED_ERROR_PCT = 25.0
VALIDATED_BAND = 2.0
PROVISIONAL_ERROR_PCT = 35.0


@dataclass(slots=True)
class HeatingLimitFit:
    limit: Value
    base_m3_per_day: float | None = None
    m3_per_degree_day: float | None = None
    r_squared: float | None = None
    days: int = 0
    #: cold days left out because the heating was evidently off (behaviour, not the house)
    excluded_days: int = 0
    #: out-of-sample check: model fitted on the first 75 % of the days,
    #: error on predicting the last 25 % (m³ per day, and % of their use)
    validation_mae: float | None = None
    validation_error_pct: float | None = None
    #: life-cycle stage of this model and why (see models/status.py)
    status: ModelStatus = ModelStatus.COLLECTING
    status_reason: str | None = None
    #: the same out-of-sample check in the metrics ASHRAE Guideline 14 uses
    #: (CV(RMSE) and NMBE, % of the mean of the unseen days)
    validation_cv_rmse_pct: float | None = None
    validation_nmbe_pct: float | None = None
    #: the unseen days were colder than any training day: the check tested
    #: extrapolation, not only prediction
    validation_extrapolates: bool | None = None

    def as_dict(self) -> dict:
        return {
            "status": self.status.value,
            "status_reason": self.status_reason,
            "validation_cv_rmse_pct": self.validation_cv_rmse_pct,
            "validation_nmbe_pct": self.validation_nmbe_pct,
            "validation_extrapolates": self.validation_extrapolates,
            "limit": self.limit.as_dict(),
            "base_m3_per_day": self.base_m3_per_day,
            "m3_per_degree_day": self.m3_per_degree_day,
            "r_squared": self.r_squared,
            "days": self.days,
            "excluded_days": self.excluded_days,
            "validation_mae": self.validation_mae,
            "validation_error_pct": self.validation_error_pct,
        }


def _fit(points: Sequence[tuple[float, float]], limit: float) -> tuple[float, float, float] | None:
    """(base, slope, sse) of gas = base + slope·max(0, limit − T)."""
    xs = [max(0.0, limit - t) for t, _ in points]
    ys = [g for _, g in points]
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx == 0:
        return None
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx
    base = my - slope * mx
    sse = sum((y - base - slope * x) ** 2 for x, y in zip(xs, ys, strict=True))
    return base, slope, sse


def _grid(points: Sequence[tuple[float, float]]) -> list[tuple[float, float, float, float]]:
    """(limit, base, slope, sse) for every candidate limit that can be fitted."""
    out = []
    for limit in CANDIDATES:
        fit = _fit(points, limit)
        if fit is not None:
            out.append((limit, *fit))
    return out


def _hot_water_level(points: Sequence[tuple[float, float]]) -> float | None:
    warm = sorted(g for t, g in points if t >= OFF_WARM_FROM)
    return warm[len(warm) // 2] if len(warm) >= MIN_EACH_SIDE else None


def _heating_off_days(points: Sequence[tuple[float, float]], hot_water: float | None = None) -> set[int]:
    """Cold days with gas at hot-water level: the heating was off by choice.

    Example: mid October at 10 °C, but the heating was not switched on yet.
    Such a day says something about behaviour, not about the house, and
    would pull the limit down. Hot-water level is taken from warm days
    (≥ 16 °C), independent of the model, so the check is not circular.
    """
    if hot_water is None:
        hot_water = _hot_water_level(points)
    if hot_water is None:
        return set()
    return {i for i, (t, g) in enumerate(points) if t < OFF_COLD_BELOW and g <= hot_water * 1.5 + 0.05}


@dataclass(slots=True)
class _Validation:
    mae: float
    error_pct: float
    cv_rmse_pct: float
    nmbe_pct: float
    extrapolates: bool


def _validate(days: Sequence[tuple[date, float, float]]) -> _Validation | None:
    """Fit on the first 75 % of the days, predict the last 25 %.

    A good fit on the same days says little; predicting days the model has
    not seen is the honest test. With autumn data this is also a test of
    extrapolating to colder weather, which is reported separately.

    Nothing from the last 25 % is used to fit: the "heating evidently off"
    filter uses the hot-water level of the training days only.
    """
    ordered = sorted(d for d in days if d[1] >= 0)
    cut = int(len(ordered) * 0.75)
    train = [(t, g) for _, g, t in ordered[:cut]]
    test = [(t, g) for _, g, t in ordered[cut:]]
    hot_water = _hot_water_level(train)
    off = _heating_off_days(train, hot_water)
    if off and len(train) - len(off) >= MIN_DAYS:
        train = [p for i, p in enumerate(train) if i not in off]
    if hot_water is not None:
        off_test = _heating_off_days(test, hot_water)
        test = [p for i, p in enumerate(test) if i not in off_test]
    if len(train) < MIN_DAYS or len(test) < 7:
        return None
    grid = _grid(train)
    if not grid:
        return None
    limit, base, slope, _ = min(grid, key=lambda x: x[3])
    resid = [g - (base + slope * max(0.0, limit - t)) for t, g in test]
    mae = sum(abs(r) for r in resid) / len(resid)
    mean = sum(g for _, g in test) / len(test)
    if mean <= 0:
        return None
    rmse = math.sqrt(sum(r * r for r in resid) / len(resid))
    return _Validation(
        round(mae, 3),
        round(100 * mae / mean, 1),
        round(100 * rmse / mean, 1),
        round(100 * sum(resid) / len(resid) / mean, 1),
        min(t for t, _ in test) < min(t for t, _ in train) - 2.0,
    )


def learn_heating_limit(days: Sequence[tuple[date, float, float]]) -> HeatingLimitFit:
    """Learn the heating limit from (day, gas m³, mean outdoor °C) of complete days."""
    points = [(t, g) for _, g, t in days if g >= 0]
    n = len(points)
    if n < MIN_DAYS:
        return HeatingLimitFit(
            Value.unknown("°C", f"Needs {MIN_DAYS} complete days with gas and outdoor data"), days=n,
            status=ModelStatus.INSUFFICIENT_DATA if n == 0 else ModelStatus.COLLECTING,
            status_reason=f"{n} of {MIN_DAYS} days",
        )
    excluded = 0
    off = _heating_off_days(points)
    if off and n - len(off) >= MIN_DAYS:
        points = [p for i, p in enumerate(points) if i not in off]
        excluded = len(off)
    n = len(points)
    grid = _grid(points)
    if not grid:
        return HeatingLimitFit(
            Value.unknown("°C", "Outdoor temperature varied too little"), days=n,
            status=ModelStatus.LEARNING, status_reason="outdoor temperature varied too little",
        )
    limit, base, slope, _ = min(grid, key=lambda x: x[3])
    sse = min(x[3] for x in grid)
    my = sum(g for _, g in points) / n
    sst = sum((g - my) ** 2 for _, g in points)
    r2 = 1 - sse / sst if sst > 0 else 0.0
    warm = sum(1 for t, _ in points if t >= limit)
    cold = sum(1 for t, _ in points if t < limit - 2)
    if slope <= 0:
        return HeatingLimitFit(
            Value.unknown("°C", "Gas use does not rise when it gets colder"), days=n,
            status=ModelStatus.INVALID, status_reason="gas use does not rise when it gets colder",
        )
    if warm < MIN_EACH_SIDE or cold < MIN_EACH_SIDE or limit in (CANDIDATES[0], CANDIDATES[-1]):
        return HeatingLimitFit(
            Value.unknown("°C", "Needs warm days without heating as well as cold days to see where heating starts"),
            days=n, status=ModelStatus.LEARNING, status_reason="needs warm and cold days",
        )
    if r2 < MIN_R2:
        return HeatingLimitFit(
            Value.unknown("°C", f"Gas use follows the outdoor temperature too loosely (R² {r2:.2f})"), days=n,
            status=ModelStatus.LEARNING, status_reason=f"R² {r2:.2f} below {MIN_R2}",
        )
    # Band: every candidate limit that fits almost as well (profile
    # likelihood, about 95 %: n·ln(SSE/SSEmin) ≤ 3.84).
    near = [x[0] for x in grid if x[3] <= sse * math.exp(3.84 / n)] if sse > 0 else [limit]
    low, high = min(near), max(near)
    validation = _validate(days)
    conf = Confidence.MEDIUM if n >= 30 and warm >= 5 and cold >= 5 and r2 >= 0.75 else Confidence.LOW
    if validation is not None and validation.error_pct > PROVISIONAL_ERROR_PCT:
        conf = Confidence.LOW
    if high - low > 3:
        conf = Confidence.LOW
    note = f"Change point of gas use against outdoor temperature over {n} days (R²={r2:.2f})"
    if excluded:
        note += f"; {excluded} cold days without heating left out"
    if validation is not None:
        note += f"; predicting the last 25 % of the days: off by {validation.error_pct} % on average"
    # Life cycle: a value is only "validated" when it predicts unseen days
    # well and its band is narrow; otherwise it is shown as provisional and
    # nothing firm may be concluded from it.
    if validation is None:
        status, reason = ModelStatus.PROVISIONAL, "not yet validated on unseen days"
    elif validation.error_pct > VALIDATED_ERROR_PCT:
        status, reason = ModelStatus.PROVISIONAL, f"prediction error on unseen days {validation.error_pct} %"
    elif high - low > VALIDATED_BAND:
        status, reason = ModelStatus.PROVISIONAL, f"band {low:g}-{high:g} °C wider than {VALIDATED_BAND:g} K"
    elif conf != Confidence.MEDIUM:
        status, reason = ModelStatus.PROVISIONAL, "too few days on either side of the limit"
    else:
        status, reason = ModelStatus.VALIDATED, None
    value = Value(limit, "°C", Provenance.CALCULATED, conf, low=low, high=high, samples=n, note=note)
    return HeatingLimitFit(
        value, round(max(0.0, base), 3), round(slope, 3), round(r2, 3), n, excluded,
        validation.mae if validation else None, validation.error_pct if validation else None,
        status, reason,
        validation.cv_rmse_pct if validation else None,
        validation.nmbe_pct if validation else None,
        validation.extrapolates if validation else None,
    )
