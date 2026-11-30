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

* **Installation** (15 %): short cycling of a gas boiler in the last 24
  hours, judged per hour: an hour with heat demand counts when at least
  three short burner runs (< 10 min) start in it with short pauses (< 15
  min). A single short run at the end of a heat request, or for hot water,
  is normal. Measured directly (a burner signal) or indirectly (the power of
  a smart plug, less certain). Not applied to heat pumps or other sources.

A part without enough data is left out and the others are weighed up. Two
numbers next to the score say how much that matters:

* **Coverage**: the share of the original weights that was measured. Use,
  waste and comfort known, installation not: 40 + 20 + 25 = 85 %.
* **Reliability**: coverage times the data quality of each measured part
  (0-1: how many days, how well the reference predicts, direct or indirect
  measurement). A part can be present and still be weak.

Below 40 % coverage there is no total score at all. The class limits
(40/70/90 %) are design choices of Heating Optimizer, not a standard.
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
#: Coverage classes (design choice, not a norm): below the first no score.
COVERAGE_MIN = 40
COVERAGE_CLASSES = ((90, "high"), (70, "mostly"), (40, "provisional"))
#: Data quality of the use part by kind of reference.
USE_REFERENCE_QUALITY = {"physics": 0.8, "reference": 0.9, "own_history": 0.5}
#: Comfort below this part score never gives the verdict "heating smartly".
COMFORT_GATE = 50
#: Uncertainty of each kind of reference for gas use (share of the reference).
USE_TOLERANCE = {"physics": 0.15, "reference": 0.05, "own_history": 0.05}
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
    #: short cycling judged per hour (see analytics/boiler.py assess_cycling)
    cycling_status: str | None = None
    cycling_share: float | None = None  # hours with short cycling / hours with heat demand
    cycling_hours: int | None = None
    cycling_demand_hours: int | None = None
    cycling_method: str | None = None  # direct / indirect
    #: data quality per part (0-1) and, for a part that is missing, why
    quality: dict[str, float] | None = None
    missing: dict[str, str] | None = None

    def set_quality(self, part: str, value: float) -> None:
        self.quality = {**(self.quality or {}), part: round(max(0.0, min(1.0, value)), 2)}

    def set_missing(self, part: str, reason: str) -> None:
        self.missing = {**(self.missing or {}), part: reason}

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
    if inputs.cycling_share is not None:
        # every 10 % of the heating hours with short cycling costs 15 points
        out["installation"] = _clamp(100 - 150 * inputs.cycling_share)
    return out


def coverage(inputs: ScoreInputs | None) -> dict[str, Any]:
    """Coverage and reliability of the score, from the original weights.

    ``coverage``: % of the weights measured. ``reliability``: % after
    weighing each measured part by its data quality. ``cls``: high /
    mostly / provisional / insufficient.
    """
    parts = part_scores(inputs) if inputs is not None else {}
    quality = (inputs.quality or {}) if inputs is not None else {}
    cov = sum(WEIGHTS[k] for k in parts)
    rel = sum(WEIGHTS[k] * quality.get(k, 0.5) for k in parts)
    cls = next((name for limit, name in COVERAGE_CLASSES if cov >= limit), "insufficient")
    rel_cls = "high" if rel >= 70 else "medium" if rel >= 40 else "low"
    missing = (inputs.missing or {}) if inputs is not None else {}
    return {
        "coverage": int(round(cov)),
        "reliability": int(round(rel)),
        "cls": cls,
        "reliability_cls": rel_cls,
        "parts": [
            {
                "part": k,
                "weight": WEIGHTS[k],
                "available": k in parts,
                "score": parts.get(k),
                "quality": quality.get(k) if k in parts else None,
                "reason": None if k in parts else missing.get(k, "no_data"),
            }
            for k in WEIGHTS
        ],
    }


def _clamp(v: float) -> int:
    return int(round(max(0.0, min(100.0, v))))


def combine(parts: dict[str, int]) -> tuple[int | None, dict[str, int]]:
    """(score, points lost per part). The lost points add up to 100 − score."""
    if not parts:
        return None, {}
    total = sum(WEIGHTS[k] for k in parts)
    lost = {k: round(WEIGHTS[k] / total * (100 - v)) for k, v in parts.items()}
    return 100 - sum(lost.values()), lost
