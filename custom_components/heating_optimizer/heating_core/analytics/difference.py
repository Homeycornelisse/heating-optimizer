"""Where does this week's difference in gas come from?

Splits the difference of the weekly comparison (analytics/use_week.py) over
causes that are measured per room in the daily log (comfort_advice.py):

* **per room, heat demand**: hours with heat demand this week against the
  same room before (the model period), corrected for the weather with
  hours per degree day. A room that did not ask for heat before and does
  now gets all its hours. The measured difference in *heating* gas (total
  difference minus the hot water item) is divided over the rooms in
  proportion to their extra hours. No meter measures gas per room, and an
  hour of heat demand is not a fixed amount of gas (a valve may be nearly
  closed, a radiator without thermostat head heats along), so a fixed price
  per hour overstated new rooms; a share of the measured difference cannot
  add up to more than there is. When hours and gas point in opposite
  directions, nothing is divided and the rest says so.
* **per room, temperature**: mean room temperature this week against before
  (°C, measured), so "warmer rooms" is visible next to "more hours".
* **hot water and cooking**: gas outside heating per day (the gas split,
  CALCULATIONS § 5) this week against before.
* **rest**: what is not explained by the items above (other rooms, the
  model's spread). Shown, never hidden.

Every item says whether it is measured or estimated. Rooms without enough
days on either side are listed as "not enough data", not left out silently.
"""

from __future__ import annotations

from datetime import date
from typing import Any

MIN_BEFORE_DAYS = 3
MIN_WEEK_DAYS = 4
MIN_BEFORE_DEGREE_DAYS = 10.0


def _days_in(log: dict[str, dict], first: date | None, last: date | None) -> list[dict]:
    out = []
    for iso, rec in log.items():
        d = date.fromisoformat(iso)
        if (first is None or d >= first) and (last is None or d <= last):
            out.append(rec)
    return out


def explain_difference(
    use_week: dict[str, Any],
    rooms_log: dict[str, dict[str, dict[str, float]]],
    house_log: dict[str, dict[str, float]],
    names: dict[str, str],
) -> dict[str, Any]:
    """Items that explain ``use_week["difference_m3"]`` (see module docstring)."""
    if use_week.get("status") != "ok" or not use_week.get("model_from"):
        return {"status": "no_comparison"}
    limit = float(use_week["model"]["limit"])
    week_from, week_until = date.fromisoformat(use_week["week_from"]), date.fromisoformat(use_week["week_until"])
    before_from, before_until = date.fromisoformat(use_week["model_from"]), date.fromisoformat(use_week["model_until"])

    def dd(rec: dict) -> float:
        return max(0.0, limit - rec["o"])

    items: list[dict[str, Any]] = []
    missing: list[str] = []
    for room_id, log in rooms_log.items():
        name = names.get(room_id, room_id)
        before = _days_in(log, before_from, before_until)
        week = _days_in(log, week_from, week_until)
        if len(before) < MIN_BEFORE_DAYS or len(week) < MIN_WEEK_DAYS:
            missing.append(name)
            continue
        dd_before, dd_week = sum(dd(r) for r in before), sum(dd(r) for r in week)
        h_before, h_week = sum(r["h"] for r in before), sum(r["h"] for r in week)
        # weather-corrected expectation for this week's number of days
        if dd_before >= MIN_BEFORE_DEGREE_DAYS:
            expected_h = h_before / dd_before * dd_week
        else:
            expected_h = h_before / len(before) * len(week)
        extra_h = h_week - expected_h
        t_before = sum(r["t"] for r in before) / len(before)
        t_week = sum(r["t"] for r in week) / len(week)
        items.append({
            "kind": "room",
            "room_id": room_id,
            "name": name,
            "hours_week": round(h_week, 1),
            "hours_expected": round(expected_h, 1),
            "hours_per_day_week": round(h_week / len(week), 1),
            "hours_per_day_before": round(h_before / len(before), 1),
            "extra_hours": round(extra_h, 1),
            "temperature_before": round(t_before, 1),
            "temperature_week": round(t_week, 1),
            "temperature_change": round(t_week - t_before, 1),
            "gas_m3": None,  # set below: share of the measured heating difference
            "provenance": "estimated",
        })

    other_before = [r["other"] for r in _days_in(house_log, before_from, before_until) if r.get("other") is not None]
    other_week = [r["other"] for r in _days_in(house_log, week_from, week_until) if r.get("other") is not None]
    if len(other_before) >= MIN_BEFORE_DAYS and len(other_week) >= MIN_WEEK_DAYS:
        per_day_before = sum(other_before) / len(other_before)
        per_day_week = sum(other_week) / len(other_week)
        items.append({
            "kind": "hot_water",
            "per_day_before": round(per_day_before, 2),
            "per_day_week": round(per_day_week, 2),
            "gas_m3": round((per_day_week - per_day_before) * use_week["days"], 2),
            "provenance": "estimated",
        })
    else:
        missing.append("hot_water")

    total = float(use_week["difference_m3"])
    hot = next((i for i in items if i["kind"] == "hot_water"), None)
    heating_diff = total - (hot["gas_m3"] if hot else 0.0)
    rooms = [i for i in items if i["kind"] == "room"]
    net_hours = sum(i["extra_hours"] for i in rooms)
    divided = abs(net_hours) >= 1.0 and abs(heating_diff) >= 0.05 and (net_hours > 0) == (heating_diff > 0)
    for i in rooms:
        i["gas_m3"] = round(heating_diff * i["extra_hours"] / net_hours, 2) if divided else None
    explained = sum(i["gas_m3"] for i in items if i.get("gas_m3") is not None)
    items.sort(key=lambda i: -abs(i.get("gas_m3") or 0.0))
    return {
        "status": "ok" if items else "no_data",
        "difference_m3": round(total, 2),
        "explained_m3": round(explained, 2),
        "rest_m3": round(total - explained, 2),
        "heating_difference_m3": round(heating_diff, 2),
        "divided_by_hours": divided,
        "items": items,
        "missing": missing,
    }
