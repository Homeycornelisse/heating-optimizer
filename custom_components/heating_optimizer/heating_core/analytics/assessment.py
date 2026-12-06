"""The answer to "am I heating smartly?", and what heat costs right now.

Three things, each simple enough to explain on screen:

* **Season.** Above a mean outdoor temperature of about 16 °C a typical
  house keeps itself warm with sun, people and appliances; that is also the
  base of heating degree days. The 72-hour mean is used, with a band
  between 14.5 and 16.5 °C so one warm autumn day does not switch the
  heating off (hysteresis).
* **Cost of heat now.** Heat loss is proportional to the indoor-outdoor
  difference: ``P = UA × (T_in − T_out)``. With the house heat loss (W/K)
  and the price of useful heat this gives an honest "a warm house costs you
  € x per hour right now", and what one degree lower saves.
* **Verdict.** A score from measurements only: gas use against a stated
  reference, measured waste hours and comfort (see ``score.py``). Advice
  and settings explain the score but carry no points of their own. Data
  problems lower the certainty, not the score: a dead sensor is not bad
  heating.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

from ..models.results import Confidence, Provenance, Value

SUMMER_ABOVE = 16.5  # °C, 72 h mean outdoor temperature
HEATING_BELOW = 14.5
SEASON_HOURS = 72

#: Indicative total gas use of an average Dutch household (heating, hot water
#: and cooking), m³ per year. Only used as a rough frame of reference on screen.
REFERENCE_HOUSEHOLD_GAS = 1100.0

#: Importance of an open finding, by recommendation code: used to order the
#: advice. Zero means the finding is about data or information, not about how
#: the house is heated, and it is not listed as a reason for the score.
WEIGHTS: dict[str, int] = {
    "heating_window_open": 15,
    "heating_no_effect": 12,
    "uncontrolled_overheating": 6,
    "overshoot": 8,
    "mould_risk_setback": 8,
    "setpoint_not_reached": 4,
    "humidity_high": 3,
    "humidity_low": 2,
    "sensor_flatline": 0,
    "sensor_near_heat_source": 0,
    "heat_from_neighbours": 0,
}
#: What kind of finding a code is (for grouping on screen).
KINDS: dict[str, str] = {
    "heating_window_open": "energy",
    "heating_no_effect": "energy",
    "uncontrolled_overheating": "energy",
    "overshoot": "energy",
    "mould_risk_setback": "health",
    "setpoint_not_reached": "comfort",
    "humidity_high": "health",
    "humidity_low": "comfort",
    "sensor_flatline": "data",
    "sensor_near_heat_source": "data",
    "heat_from_neighbours": "info",
}


# ------------------------------------------------------------------ season


def outdoor_mean(series: list[tuple[datetime, float]], now: datetime, hours: int = SEASON_HOURS) -> Value:
    """Mean outdoor temperature over the last ``hours`` (hourly values)."""
    start = now - timedelta(hours=hours)
    values = [v for t, v in series if start <= t <= now]
    if len(values) < hours * 0.6:
        return Value.unknown("°C", f"Needs at least {int(hours * 0.6)} hourly outdoor values")
    return Value(
        round(sum(values) / len(values), 1), "°C", Provenance.CALCULATED, Confidence.HIGH, samples=len(values)
    )


def season_from_outdoor(mean: float | None, previous: str | None, limit: float | None = None) -> str:
    """'heating' or 'summer', with hysteresis. Unknown temperature: keep heating.

    ``limit``: this house's learned heating limit. The band is then one
    degree on either side of it instead of the fixed 14.5-16.5 °C.
    """
    if mean is None:
        return previous or "heating"
    summer_above, heating_below = (
        (limit + 1.0, limit - 1.0) if limit is not None else (SUMMER_ABOVE, HEATING_BELOW)
    )
    if mean >= summer_above:
        return "summer"
    if mean <= heating_below:
        return "heating"
    if previous in ("heating", "summer"):
        return previous
    return "summer" if mean >= (summer_above + heating_below) / 2 else "heating"


# ------------------------------------------------------- weather-corrected use


def gas_per_degree_day(rows: list[tuple[date, float, float]], today: date) -> tuple[Value, Value]:
    """(last 7 days, earlier baseline) in m³ per degree day.

    Dividing by degree days corrects for the weather: a cold week is not a
    bad week. Days with almost no heating demand (< 1 degree day) are left
    out, because hot water then dominates the ratio.
    """
    usable = [(d, g, dd) for d, g, dd in rows if dd >= 1.0]
    week_start = today - timedelta(days=7)
    week = [(g, dd) for d, g, dd in usable if d >= week_start]
    before = [(g, dd) for d, g, dd in usable if d < week_start]

    def ratio(pairs: list[tuple[float, float]], min_days: int, label: str) -> Value:
        dd = sum(p[1] for p in pairs)
        if len(pairs) < min_days or dd < 10:
            return Value.unknown("m³/DD", f"Needs {min_days} days with heating weather ({label})")
        conf = Confidence.HIGH if len(pairs) >= min_days * 2 else Confidence.MEDIUM
        return Value(
            round(sum(p[0] for p in pairs) / dd, 3), "m³/DD", Provenance.CALCULATED, conf, samples=len(pairs)
        )

    return ratio(week, 4, "last week"), ratio(before, 10, "baseline")


def annual_heating_gas(ua: float | None, degree_days: float, efficiency: float, gas_kwh_per_m3: float) -> Value:
    """Gas a normal heating season takes for this house, from its heat loss."""
    if ua is None or ua <= 0 or efficiency <= 0:
        return Value.unknown("m³", "Needs the house heat loss")
    m3 = ua * 24 / 1000 * degree_days / (gas_kwh_per_m3 * efficiency)
    return Value(round(m3), "m³", Provenance.ESTIMATED, Confidence.LOW, note="House heat loss × typical degree days")


# ---------------------------------------------------------------- cost now


def heat_cost_now(
    ua: float | None, outdoor: float | None, cost_per_kwh: float | None, indoor: float = 20.0
) -> dict[str, float | None]:
    """What keeping the whole house at ``indoor`` costs right now.

    Returns per hour, per day, and the monthly saving of one degree lower at
    this outdoor temperature. Values are None when an input is missing.
    """
    out: dict[str, float | None] = {"per_hour": None, "per_day": None, "per_degree_month": None, "kw": None}
    if ua is None or outdoor is None or cost_per_kwh is None or ua <= 0:
        return out
    dt = max(0.0, indoor - outdoor)
    kw = ua * dt / 1000.0
    out["kw"] = round(kw, 2)
    out["per_hour"] = round(kw * cost_per_kwh, 3)
    out["per_day"] = round(kw * 24 * cost_per_kwh, 2)
    out["per_degree_month"] = round(ua / 1000.0 * 24 * 30 * cost_per_kwh, 2) if dt > 0 else 0.0
    return out


# ----------------------------------------------------------------- verdict


@dataclass(slots=True)
class Finding:
    key: str  # stable: "<code>:<room id or ->"
    code: str
    room: str | None = None
    dismissed: bool = False

    @property
    def weight(self) -> int:
        return WEIGHTS.get(self.code, 3)

    @property
    def kind(self) -> str:
        return KINDS.get(self.code, "comfort")


@dataclass(slots=True)
class Assessment:
    score: int | None
    verdict: str  # good / fair / poor / learning / insufficient / summer / unknown
    reasons: list[dict[str, Any]] = field(default_factory=list)
    #: coverage and reliability (see analytics/score.py ``coverage``)
    coverage: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        return {"score": self.score, "verdict": self.verdict, "reasons": self.reasons, "coverage": self.coverage}


def assess(
    findings: list[Finding],
    *,
    control_mode: str | None,
    rooms_total: int,
    rooms_without_comfort: int,
    season: str,
    inputs: Any = None,
) -> Assessment:
    """Score 0-100 from measurements, with the reasons behind it.

    The points come only from the measured parts in ``inputs`` (use, waste,
    comfort; see analytics/score.py), so the score can be checked. Control
    mode, rooms without a comfort time and open advice are listed as
    explanations, without points of their own: they matter only through
    what they do to the measurements.
    """
    from .score import COMFORT_GATE, COVERAGE_MIN, combine, coverage, part_scores

    cov = coverage(inputs)
    if season == "summer":
        return Assessment(None, "summer", [{"code": "summer", "sign": 0}], cov)
    if rooms_total == 0:
        return Assessment(None, "unknown", [{"code": "no_rooms", "sign": 0}], cov)
    parts = part_scores(inputs) if inputs is not None else {}
    # Without a scored use part there is no total (audit HO-A-020): whether
    # the house uses more than it needs is the core of the question and the
    # other parts cannot answer it. They stay listed with their part score.
    total_allowed = "use" in parts
    score, lost = combine(parts) if total_allowed else (None, {k: 0 for k in parts})
    reasons: list[dict[str, Any]] = []

    def pct_of(x: float | None) -> int | None:
        return round((x - 1.0) * 100) if x is not None else None

    def sign(part: str) -> int:
        return (-1 if lost[part] else 1) if total_allowed else 0

    if inputs is not None and inputs.use_ratio is not None:
        scored = "use" in parts
        reasons.append({
            "code": f"use_{inputs.use_reference}", "sign": sign("use") if scored else 0,
            "points": lost.get("use") if scored and total_allowed else None, "part_score": parts.get("use"),
            "pct": pct_of(inputs.use_ratio), "low_pct": pct_of(inputs.use_low), "high_pct": pct_of(inputs.use_high),
            "tolerance_pct": round(100 * inputs.use_tolerance) if inputs.use_tolerance is not None else None,
            "week": inputs.use_week, "expected": inputs.use_expected, "base": inputs.use_base_temperature,
            "status": inputs.use_status, "status_reason": inputs.use_status_reason,
        })
    if "waste" in parts:
        reasons.append({
            "code": "waste", "sign": sign("waste"), "points": lost["waste"] if total_allowed else None,
            "part_score": parts["waste"], "pct": round(inputs.waste_share * 100),
            "hours": inputs.waste_hours_per_day, "heat_hours": inputs.heat_hours_per_day,
        })
    if inputs is not None and getattr(inputs, "bypass_hours_per_day", None):
        reasons.append({"code": "bypass", "sign": 0, "hours": inputs.bypass_hours_per_day})
    if "comfort" in parts:
        reasons.append({
            "code": "comfort", "sign": sign("comfort"), "points": lost["comfort"] if total_allowed else None,
            "part_score": parts["comfort"],
            "dev": inputs.comfort_deviation,
            "cold_pct": round(inputs.comfort_cold_share * 100) if inputs.comfort_cold_share is not None else None,
        })
    if "installation" in parts:
        reasons.append({
            "code": "installation", "sign": sign("installation"),
            "points": lost["installation"] if total_allowed else None, "part_score": parts["installation"],
            "starts": inputs.boiler_starts, "median": inputs.boiler_median_minutes,
            "hours": inputs.cycling_hours, "demand_hours": inputs.cycling_demand_hours,
            "status": inputs.cycling_status, "method": inputs.cycling_method,
            "reliability": inputs.boiler_reliability,
        })
    missing = [k for k in ("use", "waste", "comfort", "installation") if k not in parts]
    if missing:
        reasons.append({"code": "learning", "sign": 0, "parts": missing})

    if control_mode == "active":
        reasons.append({"code": "control_active", "sign": 1})
    elif control_mode == "shadow":
        reasons.append({"code": "control_shadow", "sign": -1})
    else:
        reasons.append({"code": "control_off", "sign": -1})
    if rooms_without_comfort:
        reasons.append({"code": "rooms_without_comfort", "sign": -1, "n": rooms_without_comfort})

    seen: set[str] = set()
    for f in findings:
        # Hidden advice is still listed: hiding a message does not change
        # how the house is heated.
        if f.weight == 0 or f.key in seen:
            continue
        seen.add(f.key)
        reasons.append({"code": "finding", "sign": -1, "finding": f.code, "room": f.room, "hidden": f.dismissed})

    if score is None:
        # Measured parts exist, but not the one the verdict rests on: the
        # system is still learning; no verdict instead of a guess.
        reasons.sort(key=lambda r: r["sign"] >= 0)
        if parts and cov["coverage"] < COVERAGE_MIN:
            reasons.insert(0, {"code": "insufficient_coverage", "sign": 0, "pct": cov["coverage"]})
            return Assessment(None, "insufficient", reasons, cov)
        learning = bool(parts) or (inputs is not None and inputs.use_ratio is not None)
        return Assessment(None, "learning" if learning else "unknown", reasons, cov)
    if cov["coverage"] < COVERAGE_MIN:
        # Too little measured: a total score would suggest more than is known.
        reasons.insert(0, {"code": "insufficient_coverage", "sign": 0, "pct": cov["coverage"]})
        return Assessment(None, "insufficient", reasons, cov)
    verdict = "good" if score >= 80 else "fair" if score >= 60 else "poor"
    if verdict == "good" and parts.get("comfort", 100) < COMFORT_GATE:
        # Saving energy by being cold is not heating smartly.
        verdict = "fair"
        reasons.append({"code": "comfort_gate", "sign": -1})
    # Measured parts first (biggest loss first), then the explanations.
    reasons.sort(key=lambda r: (r.get("points") is None, -(r.get("points") or 0), r["sign"] >= 0))
    return Assessment(score, verdict, reasons, cov)
