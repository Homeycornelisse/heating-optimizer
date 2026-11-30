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


def test_score_from_measured_parts_only():
    from heating_core.analytics.score import ScoreInputs

    base = dict(rooms_total=3, rooms_without_comfort=0, season="heating")
    good = ScoreInputs(use_ratio=0.98, use_reference="physics", use_week=0.29, use_expected=0.3,
                       waste_share=0.0, waste_hours_per_day=0.0, heat_hours_per_day=8.0, comfort_deviation=0.15)
    a = assess([], control_mode="active", inputs=good, **base)
    assert a.verdict == "good" and a.score == 100
    assert a.reasons[0]["code"] == "use_physics" and a.reasons[0]["sign"] == 1

    # 20 % more gas than physics says, 10 % waste, rooms 0.7 °C off
    bad = ScoreInputs(use_ratio=1.2, use_reference="physics", use_week=0.36, use_expected=0.3,
                      waste_share=0.1, waste_hours_per_day=0.8, heat_hours_per_day=8.0, comfort_deviation=0.7)
    window = Finding("heating_window_open:r1", "heating_window_open", "Bedroom")
    a = assess([window], control_mode="off", inputs=bad, **base)
    # installation unknown: weights 40/20/25 of 85. use 20 % over physics, of which 15 % is the
    # reference's own uncertainty: 92 -> 4 lost; waste 70 -> 7 lost; comfort 80 -> 6 lost
    assert a.score == 100 - 7 - 6 - 4 and a.verdict == "good"
    assert [r["points"] for r in a.reasons[:3]] == [7, 6, 4]
    # advice and settings explain, but carry no points
    assert all("points" not in r for r in a.reasons if r["code"] in ("finding", "control_off"))
    # the same measurements with other advice give the same score
    assert assess([], control_mode="active", inputs=bad, **base).score == a.score


def test_score_with_missing_parts_and_special_cases():
    from heating_core.analytics.score import ScoreInputs

    base = dict(rooms_total=3, rooms_without_comfort=1, season="heating")
    only_waste = ScoreInputs(waste_share=0.2, waste_hours_per_day=1.0, heat_hours_per_day=5.0)
    a = assess([Finding("x:1", "sensor_flatline")], control_mode="shadow", inputs=only_waste, **base)
    # Audit HO-A-020: without a scored use part there is no total score and
    # no verdict; the waste part stays visible with its own part score.
    assert a.score is None and a.verdict == "learning"
    waste = next(r for r in a.reasons if r["code"] == "waste")
    assert waste["part_score"] == 40 and waste["points"] is None and waste["sign"] == 0
    learning = next(r for r in a.reasons if r["code"] == "learning")
    assert learning["parts"] == ["use", "comfort", "installation"]
    assert not any(r["code"] == "finding" for r in a.reasons)  # data findings are not reasons
    assert any(r["code"] == "rooms_without_comfort" for r in a.reasons)
    none = assess([], control_mode="active", inputs=ScoreInputs(), **base)
    assert none.score is None and none.verdict == "unknown"
    assert assess([], control_mode="active", inputs=None, **base).verdict == "unknown"
    assert assess([], control_mode="active", **{**base, "season": "summer"}).verdict == "summer"
    assert assess([], control_mode="active", **{**base, "rooms_total": 0}).verdict == "unknown"


def test_provisional_use_is_shown_with_band_but_carries_no_verdict():
    """Audit HO-A-001/020, scenario of the owner's house (docs/MODEL_VALIDATION.md §4).

    42 % above a physics reference whose degree-day base is not validated:
    the comparison is shown with its band, the total score and the negative
    verdict are withheld.
    """
    from heating_core.analytics.score import ScoreInputs

    base = dict(rooms_total=5, rooms_without_comfort=0, season="heating")
    inputs = ScoreInputs(
        use_ratio=1.42, use_low=1.19, use_high=1.44, use_tolerance=0.16, use_reference="physics",
        use_week=0.33, use_expected=0.23, use_status="provisional",
        use_status_reason="heating limit (base of the degree days) not validated",
        waste_share=0.26, waste_hours_per_day=4.5, heat_hours_per_day=17.5,
    )
    a = assess([], control_mode="active", inputs=inputs, **base)
    assert a.score is None and a.verdict == "learning"
    use = next(r for r in a.reasons if r["code"] == "use_physics")
    assert use["status"] == "provisional" and use["points"] is None and (use["low_pct"], use["high_pct"]) == (19, 44)
    # validated, the same band: only the excess the band cannot explain costs points
    inputs.use_status = "validated"
    a = assess([], control_mode="active", inputs=inputs, **base)
    use = next(r for r in a.reasons if r["code"] == "use_physics")
    assert use["part_score"] == 96  # 100 - 150 * (1.19 - 1 - 0.16)
    assert a.score is not None and a.verdict in ("fair", "poor", "good")
