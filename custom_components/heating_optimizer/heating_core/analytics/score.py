"""Measured inputs of the heating score.

The score answers "how well do I heat?" from three measurements, each with
a stated reference, so anyone can check it:

* **Use** (half of the score): gas for heating per degree day in the last 7
  days, against a reference. Hot water and cooking are taken out first
  (the flat base load of the heating-limit fit).

  - With a known house heat loss (W/K) the reference is physics: what the
    house needs, ``UA × 24 h / (gas energy × efficiency)`` m³ per degree day.
  - Otherwise the reference is the house itself: the same ratio over the
    earlier weeks. That catches getting worse, not a house that was always
    wasteful, and is labelled as such.

* **Waste** (30 %): of all hours that rooms ask for heat, the share that is
  measured waste: heating with a window or door open, heating that did not
  warm the room, and a radiator without thermostat head overheating a room.

* **Comfort** (20 %): how far rooms are from their set temperature on
  average. Saving energy by being cold is not smart heating.

A part without enough data is left out and the others are weighed up; with
no part known there is no score.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any

from .heating_limit import learn_heating_limit

GAS_KWH_PER_M3 = 9.769
WEIGHTS = {"use": 50, "waste": 30, "comfort": 20}
MIN_WEEK_DAYS = 4
MIN_DD = 1.0


@dataclass(slots=True)
class ScoreInputs:
    #: actual / reference heating gas per degree day (1.0 = as expected)
    use_ratio: float | None = None
    use_reference: str | None = None  # "physics" or "own_history"
    use_week: float | None = None  # m³ per degree day, last 7 days, heating only
    use_expected: float | None = None
    #: share (0-1) of heat-demand hours that was measured waste
    waste_share: float | None = None
    waste_hours_per_day: float | None = None
    heat_hours_per_day: float | None = None
    #: mean absolute distance from the set temperature (°C)
    comfort_deviation: float | None = None

    def as_dict(self) -> dict[str, Any]:
        return {k: getattr(self, k) for k in self.__slots__}


def heating_per_degree_day(rows: Sequence[tuple[date, float, float]], base_load: float) -> float | None:
    usable = [(g, dd) for _, g, dd in rows if dd >= MIN_DD]
    dd = sum(x[1] for x in usable)
    if len(usable) < MIN_WEEK_DAYS or dd <= 0:
        return None
    return max(0.0, sum(g - base_load for g, _ in usable)) / dd


def use_ratio(
    rows: Sequence[tuple[date, float, float]],
    today: date,
    *,
    ua: float | None,
    efficiency: float,
    base_load: float | None,
    raw_days: Sequence[tuple[date, float, float]] = (),
) -> tuple[float | None, str | None, float | None, float | None]:
    """(ratio, reference kind, week m³/DD, expected m³/DD)."""
    week_start = today - timedelta(days=7)
    week_rows = [r for r in rows if r[0] >= week_start]
    week = heating_per_degree_day(week_rows, base_load or 0.0)
    if week is None:
        return None, None, None, None
    if ua is not None and ua > 0 and efficiency > 0:
        expected = ua * 24 / 1000 / (GAS_KWH_PER_M3 * efficiency)
        return week / expected, "physics", round(week, 3), round(expected, 3)
    earlier = [d for d in raw_days if d[0] < week_start]
    fit = learn_heating_limit(earlier)
    if fit.limit.is_known and fit.m3_per_degree_day:
        expected = fit.m3_per_degree_day
        return week / expected, "own_history", round(week, 3), round(expected, 3)
    return None, None, round(week, 3), None


def part_scores(inputs: ScoreInputs) -> dict[str, int]:
    """0-100 per known part."""
    out: dict[str, int] = {}
    if inputs.use_ratio is not None:
        # 10 % more than expected costs 15 points of this part
        out["use"] = _clamp(100 - 150 * max(0.0, inputs.use_ratio - 1.0))
    if inputs.waste_share is not None:
        # 10 % of the heating hours wasted costs 30 points of this part
        out["waste"] = _clamp(100 - 300 * inputs.waste_share)
    if inputs.comfort_deviation is not None:
        # up to 0.2 °C is measurement noise; each degree beyond costs 40 points
        out["comfort"] = _clamp(100 - 40 * max(0.0, inputs.comfort_deviation - 0.2))
    return out


def _clamp(v: float) -> int:
    return int(round(max(0.0, min(100.0, v))))


def combine(parts: dict[str, int]) -> tuple[int | None, dict[str, int]]:
    """(score, points lost per part). The lost points add up to 100 − score."""
    if not parts:
        return None, {}
    total = sum(WEIGHTS[k] for k in parts)
    lost = {k: round(WEIGHTS[k] / total * (100 - v)) for k, v in parts.items()}
    return 100 - sum(lost.values()), lost
