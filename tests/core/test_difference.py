"""Where this week's difference comes from. All data SYNTHETIC with known causes."""

from datetime import date, timedelta

import pytest
from heating_core.analytics.comfort_advice import merge_records
from heating_core.analytics.difference import explain_difference

BEFORE = [date(2026, 11, 20) + timedelta(days=i) for i in range(6)]
WEEK = [date(2026, 11, 26) + timedelta(days=i) for i in range(7)]
USE_WEEK = {
    "status": "ok", "days": 7, "difference_m3": 6.0,
    "week_from": WEEK[0].isoformat(), "week_until": WEEK[-1].isoformat(),
    "model_from": "2026-10-31", "model_until": BEFORE[-1].isoformat(),
    "model": {"base": 0.5, "slope": 0.2, "limit": 13.0},
}


def log(days, h, t, o=3.0):
    return {d.isoformat(): {"h": h, "t": t, "o": o} for d in days}


def test_new_room_warmer_room_and_hot_water_are_separated():
    rooms = {
        "living": {**log(BEFORE, 5.0, 19.8), **log(WEEK, 5.0, 20.6)},  # same hours, warmer
        "office": {**log(BEFORE, 0.0, 15.5), **log(WEEK, 6.0, 17.0)},  # off before, now 6 h/day
        "hall": {**log(BEFORE, 1.0, 17.0, o=8.0), **log(WEEK, 1.0, 17.0, o=3.0)},  # colder week: more hours expected
    }
    house = {**{d.isoformat(): {"gas": 1.0, "other": 0.5} for d in BEFORE},
             **{d.isoformat(): {"gas": 1.0, "other": 0.7} for d in WEEK}}
    r = explain_difference(USE_WEEK, rooms, house, {"living": "Woonkamer", "office": "Kantoor", "hall": "Gang"})
    by = {i.get("name", i["kind"]): i for i in r["items"]}
    assert by["hot_water"]["gas_m3"] == pytest.approx(1.4)
    assert by["Kantoor"]["extra_hours"] == pytest.approx(42.0)
    assert by["Woonkamer"]["temperature_change"] == pytest.approx(0.8) and by["Woonkamer"]["extra_hours"] == pytest.approx(0.0)
    # hall: 1 h/day at 5 DD before -> at 10 DD this week 2 h/day expected; it used 1: fewer hours than expected
    assert by["Gang"]["extra_hours"] == pytest.approx(-7.0)
    # measured heating difference 6.0 - 1.4 = 4.6 m³, divided by extra hours (net 35 h)
    assert r["heating_difference_m3"] == pytest.approx(4.6) and r["divided_by_hours"]
    assert by["Kantoor"]["gas_m3"] == pytest.approx(4.6 * 42 / 35, abs=0.01)
    assert by["Gang"]["gas_m3"] == pytest.approx(4.6 * -7 / 35, abs=0.01)
    assert r["items"][0]["name"] == "Kantoor"  # largest first
    assert abs(r["rest_m3"]) < 0.02  # never more explained than measured


def test_hours_pointing_the_other_way_are_not_divided():
    rooms = {"office": {**log(BEFORE, 6.0, 18.0), **log(WEEK, 2.0, 18.0)}}  # fewer hours, yet more gas
    r = explain_difference(USE_WEEK, rooms, {}, {"office": "Kantoor"})
    assert not r["divided_by_hours"] and r["items"][0]["gas_m3"] is None and r["rest_m3"] == pytest.approx(6.0)


def test_rooms_without_enough_days_are_named_not_dropped():
    rooms = {"bed": log(WEEK, 1.0, 16.0)}
    r = explain_difference(USE_WEEK, rooms, {}, {"bed": "Slaapkamer"})
    assert "Slaapkamer" in r["missing"] and "hot_water" in r["missing"]


def test_no_comparison_no_breakdown():
    assert explain_difference({"status": "no_model"}, {}, {}, {})["status"] == "no_comparison"


def test_merge_fills_a_new_field_without_overwriting():
    old = {"2026-11-26": {"gas": 1.0}}
    merged = merge_records(old, {"2026-11-26": {"gas": 9.0, "other": 0.4}}, date(2026, 12, 3))
    assert merged["2026-11-26"] == {"gas": 1.0, "other": 0.4}
