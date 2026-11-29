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

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

from ..models.results import Confidence, Provenance, Value

CANDIDATES = [10.0 + 0.5 * i for i in range(21)]  # 10.0 .. 20.0 °C
MIN_DAYS = 14
MIN_EACH_SIDE = 3
MIN_R2 = 0.6
DEFAULT_LIMIT = 15.5  # midpoint of the fixed 14.5-16.5 band used without data


@dataclass(slots=True)
class HeatingLimitFit:
    limit: Value
    base_m3_per_day: float | None = None
    m3_per_degree_day: float | None = None
    r_squared: float | None = None
    days: int = 0

    def as_dict(self) -> dict:
        return {
            "limit": self.limit.as_dict(),
            "base_m3_per_day": self.base_m3_per_day,
            "m3_per_degree_day": self.m3_per_degree_day,
            "r_squared": self.r_squared,
            "days": self.days,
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


def learn_heating_limit(days: Sequence[tuple[date, float, float]]) -> HeatingLimitFit:
    """Learn the heating limit from (day, gas m³, mean outdoor °C) of complete days."""
    points = [(t, g) for _, g, t in days if g >= 0]
    n = len(points)
    if n < MIN_DAYS:
        return HeatingLimitFit(Value.unknown("°C", f"Needs {MIN_DAYS} complete days with gas and outdoor data"), days=n)
    best: tuple[float, float, float, float] | None = None
    for limit in CANDIDATES:
        fit = _fit(points, limit)
        if fit is None:
            continue
        if best is None or fit[2] < best[3]:
            best = (limit, *fit)
    if best is None:
        return HeatingLimitFit(Value.unknown("°C", "Outdoor temperature varied too little"), days=n)
    limit, base, slope, sse = best
    my = sum(g for _, g in points) / n
    sst = sum((g - my) ** 2 for _, g in points)
    r2 = 1 - sse / sst if sst > 0 else 0.0
    warm = sum(1 for t, _ in points if t >= limit)
    cold = sum(1 for t, _ in points if t < limit - 2)
    if slope <= 0:
        return HeatingLimitFit(Value.unknown("°C", "Gas use does not rise when it gets colder"), days=n)
    if warm < MIN_EACH_SIDE or cold < MIN_EACH_SIDE or limit in (CANDIDATES[0], CANDIDATES[-1]):
        return HeatingLimitFit(
            Value.unknown("°C", "Needs warm days without heating as well as cold days to see where heating starts"),
            days=n,
        )
    if r2 < MIN_R2:
        return HeatingLimitFit(
            Value.unknown("°C", f"Gas use follows the outdoor temperature too loosely (R² {r2:.2f})"), days=n
        )
    conf = Confidence.MEDIUM if n >= 30 and warm >= 5 and cold >= 5 and r2 >= 0.75 else Confidence.LOW
    value = Value(
        limit, "°C", Provenance.CALCULATED, conf, samples=n,
        note=f"Change point of gas use against outdoor temperature over {n} days (R²={r2:.2f})",
    )
    return HeatingLimitFit(value, round(max(0.0, base), 3), round(slope, 3), round(r2, 3), n)
