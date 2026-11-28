"""Measured savings against a weather-normalised baseline.

Before automatic control was switched on, daily gas use is fitted against
heating degree days (energy signature)::

    gas_d = a + b · DD_d          (baseline period)

For every day after activation the baseline predicts what the house would
have used *with that day's weather*. The saving is the predicted minus the
actual gas use. This is a measured saving relative to a modelled baseline:
it is labelled CALCULATED, with a band from the baseline's residual spread.

Conditions: ≥ 10 baseline days with heating (DD > 2), ≥ 7 days after
activation, R² of the baseline ≥ 0.5. Other changes (a new boiler, more people
at home, a different schedule) also end up in the result; the note says so.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from ..models.results import Confidence, Provenance, Value


@dataclass(slots=True)
class SavingsResult:
    gas: Value  # m³ saved over the period after activation
    percent: Value
    days_before: int
    days_after: int
    r_squared: float | None


def degree_days(hourly_outdoor_means: Sequence[float], base: float = 18.0) -> float:
    """Heating degree days of one day from its hourly outdoor means."""
    if not hourly_outdoor_means:
        return 0.0
    return sum(max(0.0, base - t) for t in hourly_outdoor_means) / 24.0


def measured_savings(
    daily: Sequence[tuple[date, float, float]],
    activated: date,
    *,
    min_before: int = 10,
    min_after: int = 7,
    min_r2: float = 0.5,
) -> SavingsResult:
    """``daily`` = (day, gas m³, degree days); days before ``activated`` form the baseline."""
    before = [(dd, g) for d, g, dd in daily if d < activated and dd > 2]
    after = [(dd, g) for d, g, dd in daily if d >= activated]
    unknown = lambda note: SavingsResult(  # noqa: E731
        Value.unknown("m³", note), Value.unknown("%", note), len(before), len(after), None
    )
    if len(before) < min_before:
        return unknown(f"Needs ≥{min_before} heating days before control was activated ({len(before)})")
    if len(after) < min_after:
        return unknown(f"Needs ≥{min_after} days with control active ({len(after)})")
    n = len(before)
    xs, ys = [x for x, _ in before], [y for _, y in before]
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx < 1e-9:
        return unknown("Outdoor temperature varied too little in the baseline period")
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys, strict=True)) / sxx
    a = my - b * mx
    sst = sum((y - my) ** 2 for y in ys)
    resid = [y - (a + b * x) for x, y in zip(xs, ys, strict=True)]
    sse = sum(r * r for r in resid)
    r2 = 1 - sse / sst if sst > 0 else 0.0
    if b <= 0 or r2 < min_r2:
        return unknown(f"Baseline does not follow the weather well enough (R²={r2:.2f})")
    sd = math.sqrt(sse / max(n - 2, 1))
    predicted = sum(max(0.0, a + b * x) for x, _ in after)
    actual = sum(y for _, y in after)
    saved = predicted - actual
    band = 1.96 * sd * math.sqrt(len(after))
    conf = Confidence.MEDIUM if n >= 20 and len(after) >= 14 and r2 >= 0.7 else Confidence.LOW
    note = (
        f"{len(after)} days with control vs. weather-normalised baseline of {n} days (R²={r2:.2f}); "
        "other changes in the home also affect this"
    )
    gas = Value(round(saved, 1), "m³", Provenance.CALCULATED, conf,
                low=round(saved - band, 1), high=round(saved + band, 1), samples=len(after), note=note)
    pct = Value(
        round(100.0 * saved / predicted, 0) if predicted > 0 else None,
        "%", Provenance.CALCULATED, conf,
        low=round(100.0 * (saved - band) / predicted, 0) if predicted > 0 else None,
        high=round(100.0 * (saved + band) / predicted, 0) if predicted > 0 else None,
        samples=len(after), note=note,
    )
    return SavingsResult(gas, pct, n, len(after), r2)
