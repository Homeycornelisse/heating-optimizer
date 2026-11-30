"""Measured inputs of the heating score.

The score answers "how well do I heat?" from three measurements, each with
a stated reference, so anyone can check it:

* **Use** (40 %): gas for heating per degree day in the last 7
  days, against a reference. Hot water and cooking are taken out first
  (the flat base load of the heating-limit fit).

  - With a house heat loss (W/K) the user provided (energy label,
    calculation) the reference is physics: what the house needs,
    ``UA × 24 h / (gas energy × efficiency)`` m³ per degree day. A heat loss
    measured from the gas meter is not used here: that would compare the
    house with itself.
  - Otherwise the reference is the house itself: its gas model from before
    automatic control, frozen once learned, so it does not move along with
    the savings the control makes. Until then the earlier weeks are used
    (that reference moves along, and is labelled so). Both catch getting
    worse, not a house that was always wasteful.

* **Waste** (20 %): of all hours that rooms ask for heat, the share that is
  measured waste: heating with a window or door open, heating that did not
  warm the room, and a radiator without thermostat head overheating a room.

* **Comfort** (25 %): how far rooms are from their set temperature on
  average, and the share of comfort hours (set to at least the minimum
  comfort temperature) in which a room was more than 1 °C too cold; the
  worse of the two counts. Saving gas by being cold is not smart heating,
  and using less than the reference earns no extra points.

* **Installation** (15 %): the boiler in the last 24 hours, from its
  power measurement. Many burner runs shorter than 10 minutes (short
  cycling) cost efficiency and wear; usually the boiler's maximum heating
  power is set too high for the house. Up to a quarter short is normal.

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
#: Comfort weighs more than waste: saving gas by being cold is not smart heating.
WEIGHTS = {"use": 40, "waste": 20, "comfort": 25, "installation": 15}
#: Uncertainty of each kind of reference for gas use (share of the reference).
USE_TOLERANCE = {"physics": 0.15, "reference": 0.05, "own_history": 0.05}
#: Fewer burner starts than this a day is never "short cycling".
MIN_STARTS_FOR_CYCLING = 6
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
    #: share (0-1) of comfort hours (set to at least the minimum comfort
    #: temperature) in which the room was more than 1 °C too cold
    comfort_cold_share: float | None = None
    comfort_hours: float | None = None
    #: boiler in the last 24 h: burner starts and the share shorter than 10 min
    boiler_starts: int | None = None
    boiler_short_share: float | None = None
    boiler_median_minutes: float | None = None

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
    reference: dict | None = None,
) -> tuple[float | None, str | None, float | None, float | None]:
    """(ratio, reference kind, week m³/DD, expected m³/DD).

    Reference, in order: physics (known heat loss), the frozen model of the
    house before automatic control ("reference"), or the earlier weeks
    ("own_history", which moves along and is labelled so).
    """
    week_start = today - timedelta(days=7)
    if ua is not None and ua > 0 and efficiency > 0:
        week = heating_per_degree_day([r for r in rows if r[0] >= week_start], base_load or 0.0)
        if week is None:
            return None, None, None, None
        expected = ua * 24 / 1000 / (GAS_KWH_PER_M3 * efficiency)
        return week / expected, "physics", round(week, 3), round(expected, 3)
    if reference and reference.get("slope"):
        model, kind = (reference["limit"], reference["base"], reference["slope"]), "reference"
    else:
        fit = learn_heating_limit([d for d in raw_days if d[0] < week_start])
        if not fit.limit.is_known or not fit.m3_per_degree_day:
            return None, None, None, None
        model, kind = (fit.limit.value, fit.base_m3_per_day, fit.m3_per_degree_day), "own_history"
    limit, base, slope = model
    week_days = [(g, max(0.0, limit - t)) for d, g, t in raw_days if d >= week_start]
    heating_days = [(g, dd) for g, dd in week_days if dd >= MIN_DD]
    dd = sum(x[1] for x in heating_days)
    if len(heating_days) < MIN_WEEK_DAYS or dd <= 0:
        return None, None, None, None
    # the same model on both sides: daily mean outdoor temperature, its own base load
    actual = max(0.0, sum(g - base for g, _ in heating_days)) / dd
    return actual / slope, kind, round(actual, 3), round(slope, 3)


def part_scores(inputs: ScoreInputs) -> dict[str, int]:
    """0-100 per known part."""
    out: dict[str, int] = {}
    if inputs.use_ratio is not None:
        # Only use above the reference's own uncertainty costs points: a heat
        # loss from a label or calculation is about ±15 % (U-values in
        # practice, ventilation habits), a model of the house itself ±5 %.
        # Beyond that, 10 % more costs 15 points of this part.
        tolerance = USE_TOLERANCE.get(inputs.use_reference or "", 0.05)
        out["use"] = _clamp(100 - 150 * max(0.0, inputs.use_ratio - 1.0 - tolerance))
    if inputs.waste_share is not None:
        # 10 % of the heating hours wasted costs 30 points of this part
        out["waste"] = _clamp(100 - 300 * inputs.waste_share)
    comfort: list[int] = []
    if inputs.comfort_deviation is not None:
        # up to 0.2 °C is measurement noise; each degree beyond costs 40 points
        comfort.append(_clamp(100 - 40 * max(0.0, inputs.comfort_deviation - 0.2)))
    if inputs.comfort_cold_share is not None:
        # 10 % of the comfort hours too cold costs 25 points of this part
        comfort.append(_clamp(100 - 250 * inputs.comfort_cold_share))
    if comfort:
        out["comfort"] = min(comfort)
    if inputs.boiler_starts is not None and inputs.boiler_short_share is not None:
        if inputs.boiler_starts < MIN_STARTS_FOR_CYCLING:
            out["installation"] = 100
        else:
            # up to a quarter of the runs short is normal; all short costs 75 points
            out["installation"] = _clamp(100 - 100 * max(0.0, inputs.boiler_short_share - 0.25))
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
