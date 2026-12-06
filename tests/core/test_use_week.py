"""This week's gas against the home's own model. All data SYNTHETIC with a known model."""

from datetime import date, timedelta

import pytest
from heating_core.analytics.use_week import fit_gas_model, week_against_model

TODAY = date(2026, 12, 3)


def house(days=40, base=0.5, slope=0.2, limit=13.0, extra=lambda d: 0.0, noise=0.0):
    out = []
    for i in range(days):
        d = TODAY - timedelta(days=days - i)
        o = 2.0 + (i * 7 % 11)  # 2..12 °C
        g = base + slope * max(0.0, limit - o) + extra(d) + (noise if i % 2 else -noise)
        out.append((d, g, o))
    return out


def test_fit_recovers_the_model():
    m = fit_gas_model(house(), 13.0)
    assert m["base"] == pytest.approx(0.5, abs=1e-6) and m["slope"] == pytest.approx(0.2, abs=1e-6)


def test_week_like_before_is_same_and_mild_days_do_not_look_bad():
    # The old ratio (gas / degree days) punished mild weeks: fixed use over few degree days.
    r = week_against_model(house(), TODAY, limit=13.0)
    assert r["method"] == "before_week" and r["difference_pct"] == 0 and r["within_margin"]


def test_more_gas_since_control_is_measured_against_the_days_before_it():
    start = TODAY - timedelta(days=10)
    data = house(extra=lambda d: 0.6 if d >= start else 0.0, noise=0.05)
    r = week_against_model(data, TODAY, control_activated=start, limit=13.0)
    assert r["method"] == "before_control" and r["model_until"] == (start - timedelta(days=1)).isoformat()
    assert r["difference_m3"] == pytest.approx(7 * 0.6, abs=0.3) and not r["within_margin"]
    assert r["expected_fixed_m3"] == pytest.approx(7 * 0.5, abs=0.2)


def test_frozen_reference_wins():
    ref = {"base": 0.4, "slope": 0.25, "limit": 14.0, "rmse_m3_per_day": 0.1, "period_from": "2026-10-01", "period_until": "2026-10-31"}
    r = week_against_model(house(), TODAY, reference=ref, control_activated=TODAY - timedelta(days=10))
    assert r["method"] == "reference" and r["model"]["slope"] == 0.25 and r["model_from"] == "2026-10-01"


def test_missing_week_or_model():
    assert week_against_model(house(days=3), TODAY)["status"] == "no_week"
    assert week_against_model(house(days=12), TODAY)["status"] == "no_model"  # only 5 days before the week


def test_starts_per_degree_day_week_against_before():
    from heating_core.analytics.use_week import starts_against_before

    uw = {"status": "ok", "model": {"limit": 13.0}, "week_from": "2026-11-26", "week_until": "2026-12-02",
          "model_from": "2026-11-20", "model_until": "2026-11-25", "rows": []}
    log = {}
    for i in range(6):  # before: 3 °C (10 DD), 40 starts a day -> 4 per DD
        log[f"2026-11-{20 + i}"] = {"starts": 40, "outdoor": 3.0}
    for i in range(7):  # week: 3 °C, 60 starts a day -> 6 per DD
        d = date(2026, 11, 26) + timedelta(days=i)
        log[d.isoformat()] = {"starts": 60, "outdoor": 3.0}
    log["2026-11-27"] = {"starts": None, "outdoor": 3.0}  # unreliable count: left out
    r = starts_against_before(log, uw)
    assert r["week_days"] == 6 and r["before_days"] == 6
    assert r["before_per_degree_day"] == 4.0 and r["week_per_degree_day"] == 6.0 and r["difference_pct"] == 50
    assert starts_against_before({"2026-11-26": {"starts": 1, "outdoor": 3.0}}, uw)["status"] == "too_few_days"


# --- the spec "Verbruiksvergelijking" (6 Dec 2026) ---------------------------------------------


def test_uncertainty_uses_the_error_on_unseen_days_when_larger():
    from heating_core.analytics.use_week import uncertainty_m3

    model = {"rmse": 0.1}
    # 7 days, 21 m³ expected, 44.7 % error per day: MAE 1.34 m³/day -> 1.96 × 1.25 × 1.34 × √7
    assert uncertainty_m3(model, 21.0, 7, 44.7) == pytest.approx(1.96 * 1.25 * 0.447 * 3.0 * 7 ** 0.5, rel=1e-6)
    assert uncertainty_m3(model, 21.0, 7, None) == pytest.approx(1.96 * 0.1 * 7 ** 0.5, rel=1e-6)
    assert uncertainty_m3(model, 0.0, 0, 44.7) == 0.0


def test_week_reports_reliability_largest_day_and_extrapolation():
    start = TODAY - timedelta(days=10)
    data = house(extra=lambda d: 0.6 if d >= start else 0.0)
    cold = TODAY - timedelta(days=2)
    data = [(d, g + (0.2 * 3 if d == cold else 0.0), o - 3.0 if d == cold else o) for d, g, o in data]
    r = week_against_model(data, TODAY, control_activated=start, limit=13.0, model_error_pct=44.7)
    assert r["model_error_pct"] == 44.7 and r["margin_pct"] > 0
    assert r["extrapolated_days"] == [cold.isoformat()]  # -1 °C, colder than every model day (2 °C)
    assert r["largest_day"] in {row["day"] for row in r["rows"]} and all("difference" in row for row in r["rows"])
    # a big error on unseen days makes a real difference "within the uncertainty"
    assert r["within_margin"]


def test_since_the_last_change_counts_every_day_from_the_start():
    from heating_core.analytics.use_week import since_against_model

    start = TODAY - timedelta(days=10)
    data = house(extra=lambda d: -0.5 if d >= start else 0.0)
    uw = week_against_model(data, TODAY, control_activated=start, limit=13.0)
    s = since_against_model(data, start, TODAY, uw)
    assert s["status"] == "ok" and s["days"] == 10 and s["start"] == start.isoformat()
    assert s["difference_m3"] == pytest.approx(-5.0, abs=0.05) and not s["overlaps_model"]
    assert since_against_model(data, None, TODAY, uw)["status"] == "no_start"
    assert since_against_model(data, TODAY, TODAY, uw)["status"] == "no_days"
    assert since_against_model(data, start, TODAY, {"status": "no_model"})["status"] == "no_model"
    early = since_against_model(data, start - timedelta(days=5), TODAY, uw)
    assert early["overlaps_model"]


def test_hot_water_off_is_reported_as_a_change_to_the_house():
    from heating_core.analytics.use_week import since_against_model

    start = TODAY - timedelta(days=10)
    data = house()
    changes = [{"kind": "dhw_off", "date": (TODAY - timedelta(days=4)).isoformat()},
               {"kind": "dhw_off", "date": (start - timedelta(days=20)).isoformat()}]  # inside the model period
    uw = week_against_model(data, TODAY, control_activated=start, limit=13.0, house_changes=changes)
    assert [c["date"] for c in uw["house_changes"]] == [changes[0]["date"]]
    s = since_against_model(data, start, TODAY, uw, changes)
    assert [c["kind"] for c in s["house_changes"]] == ["dhw_off"]
