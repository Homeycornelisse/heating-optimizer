"""Season, weather-corrected use, cost of heat and the verdict. All data SYNTHETIC."""

from datetime import UTC, date, datetime, timedelta

import pytest
from heating_core.analytics.assessment import (
    Finding,
    annual_heating_gas,
    assess,
    gas_per_degree_day,
    heat_cost_now,
    outdoor_mean,
    season_from_outdoor,
)
from heating_core.models.results import Value

NOW = datetime(2026, 11, 30, 12, tzinfo=UTC)


def test_outdoor_mean_needs_enough_hours():
    hours = [(NOW - timedelta(hours=h), 5.0 + (h % 2)) for h in range(72)]
    assert outdoor_mean(hours, NOW).value == 5.5
    assert outdoor_mean(hours[:20], NOW).value is None


@pytest.mark.parametrize(
    ("mean", "previous", "expected"),
    [
        (None, None, "heating"),
        (None, "summer", "summer"),
        (18.0, "heating", "summer"),
        (12.0, "summer", "heating"),
        (15.5, "heating", "heating"),  # inside the band: keep
        (15.5, "summer", "summer"),
        (16.0, None, "summer"),
        (15.0, None, "heating"),
    ],
)
def test_season_hysteresis(mean, previous, expected):
    assert season_from_outdoor(mean, previous) == expected


def test_gas_per_degree_day_week_against_baseline():
    today = date(2026, 11, 30)
    rows = []
    for i in range(1, 40):
        d = today - timedelta(days=i)
        dd = 12.0
        gas = dd * (0.25 if i <= 7 else 0.20)
        rows.append((d, gas, dd))
    rows.append((today - timedelta(days=2), 1.5, 0.5))  # warm day: left out
    week, base = gas_per_degree_day(rows, today)
    assert week.value == pytest.approx(0.25) and base.value == pytest.approx(0.20)
    week, base = gas_per_degree_day(rows[:3], today)
    assert week.value is None and base.value is None


def test_cost_now_and_annual_gas():
    # 68.5 W/K, 5 °C outside, 0.144 €/kWh heat: ~1.03 kW, ~0.15 €/h
    c = heat_cost_now(68.5, 5.0, 0.144)
    assert c["kw"] == pytest.approx(1.03, abs=0.01)
    assert c["per_hour"] == pytest.approx(0.148, abs=0.002)
    assert c["per_day"] == pytest.approx(3.55, abs=0.02)
    assert c["per_degree_month"] == pytest.approx(7.10, abs=0.02)
    assert heat_cost_now(68.5, 22.0, 0.144)["per_hour"] == 0.0  # warmer outside than inside
    assert heat_cost_now(None, 5.0, 0.144)["per_hour"] is None
    assert annual_heating_gas(68.5, 2900, 0.9, 9.769).value == pytest.approx(542, abs=2)


def known(v):
    return Value(v, "m³/DD", "calculated", "high")


def test_verdict_good_fair_poor_and_summer():
    base = dict(rooms_total=3, rooms_without_comfort=0, week=known(0.19), baseline=known(0.20), season="heating")
    a = assess([], control_mode="active", **base)
    assert a.verdict == "good" and a.score == 100
    assert a.reasons[0]["code"] in ("control_active", "use_same")

    window = Finding("heating_window_open:r1", "heating_window_open", "Bedroom")
    a = assess([window, Finding("overshoot:r2", "overshoot", "Living")], control_mode="off", **base)
    assert a.score == 100 - 15 - 15 - 8 and a.verdict == "fair"
    assert a.reasons[0]["points"] == 15  # biggest problem first

    # data findings do not count; duplicates count once; hidden advice still counts
    a = assess(
        [Finding("x:1", "sensor_flatline"), Finding("w:1", "heating_window_open", dismissed=True),
         Finding("o:1", "overshoot"), Finding("o:1", "overshoot")],
        control_mode="active", **base,
    )
    assert a.score == 100 - 15 - 8 and a.verdict == "fair"
    assert any(r.get("hidden") for r in a.reasons)

    a = assess([], control_mode="active", **{**base, "week": known(0.25)})
    assert a.score == 90 and any(r["code"] == "use_up" for r in a.reasons)

    assert assess([], control_mode="active", **{**base, "season": "summer"}).verdict == "summer"
    assert assess([], control_mode="active", **{**base, "rooms_total": 0}).verdict == "unknown"
