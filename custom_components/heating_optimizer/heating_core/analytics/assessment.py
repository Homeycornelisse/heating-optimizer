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
* **Verdict.** A score from 100 down, with a short, explainable deduction
  for each thing that wastes energy or comfort. Data problems lower the
  certainty, not the score: a dead sensor is not bad heating.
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

#: Points deducted per open finding, by recommendation code. Zero means the
#: finding is about data or information, not about how the house is heated.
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
    verdict: str  # good / fair / poor / summer / unknown
    reasons: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {"score": self.score, "verdict": self.verdict, "reasons": self.reasons}


def assess(
    findings: list[Finding],
    *,
    control_mode: str | None,
    rooms_total: int,
    rooms_without_comfort: int,
    week: Value,
    baseline: Value,
    season: str,
) -> Assessment:
    """Score 0-100 with the reasons behind it (each reason is a code + params)."""
    if season == "summer":
        return Assessment(None, "summer", [{"code": "summer", "sign": 0}])
    if rooms_total == 0:
        return Assessment(None, "unknown", [{"code": "no_rooms", "sign": 0}])
    score = 100
    reasons: list[dict[str, Any]] = []

    if control_mode == "active":
        reasons.append({"code": "control_active", "sign": 1})
    elif control_mode == "shadow":
        score -= 8
        reasons.append({"code": "control_shadow", "sign": -1, "points": 8})
    else:
        score -= 15
        reasons.append({"code": "control_off", "sign": -1, "points": 15})

    if rooms_without_comfort:
        pts = min(15, 5 * rooms_without_comfort)
        score -= pts
        reasons.append({"code": "rooms_without_comfort", "sign": -1, "points": pts, "n": rooms_without_comfort})

    if week.is_known and baseline.is_known and baseline.value:
        change = (week.value - baseline.value) / baseline.value * 100
        if change >= 15:
            score -= 10
            reasons.append({"code": "use_up", "sign": -1, "points": 10, "pct": round(change)})
        elif change <= -5:
            reasons.append({"code": "use_down", "sign": 1, "pct": round(-change)})
        else:
            reasons.append({"code": "use_same", "sign": 0})

    seen: set[str] = set()
    for f in findings:
        # Hidden or snoozed advice still counts: hiding a message does not
        # change how the house is heated.
        if f.weight == 0 or f.key in seen:
            continue
        seen.add(f.key)
        score -= f.weight
        reasons.append(
            {"code": "finding", "sign": -1, "points": f.weight, "finding": f.code, "room": f.room, "hidden": f.dismissed}
        )

    score = max(0, min(100, score))
    verdict = "good" if score >= 80 else "fair" if score >= 60 else "poor"
    # Strongest negative reasons first, then the positive ones.
    reasons.sort(key=lambda r: (r["sign"] >= 0, -r.get("points", 0)))
    return Assessment(score, verdict, reasons)
