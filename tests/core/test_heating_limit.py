"""Learning the heating limit from gas use against outdoor temperature (SYNTHETIC)."""

import random
from datetime import date, timedelta  # noqa: F401

from heating_core.analytics.assessment import season_from_outdoor
from heating_core.analytics.heating_limit import learn_heating_limit


def _days(limit: float, temps: list[float], base=0.8, slope=0.6, noise=0.15, seed=1):
    rnd = random.Random(seed)
    start = date(2026, 9, 1)
    return [
        (start + timedelta(days=i), max(0.0, base + slope * max(0.0, limit - t) + rnd.uniform(-noise, noise)), t)
        for i, t in enumerate(temps)
    ]


def test_learns_a_low_limit_for_a_well_insulated_house():
    temps = [20 - 0.25 * i for i in range(60)]  # September 20 °C down to 5 °C
    fit = learn_heating_limit(_days(13.5, temps))
    assert fit.limit.is_known and abs(fit.limit.value - 13.5) <= 0.5
    assert fit.limit.confidence.value == "medium"
    assert abs(fit.m3_per_degree_day - 0.6) < 0.1 and abs(fit.base_m3_per_day - 0.8) < 0.2


def test_learns_a_high_limit_for_a_draughty_house():
    temps = [22 - 0.3 * i for i in range(50)]
    fit = learn_heating_limit(_days(17.0, temps))
    assert abs(fit.limit.value - 17.0) <= 0.5


def test_unknown_without_warm_days_or_enough_data():
    # only winter days: the flat part is never seen
    winter = learn_heating_limit(_days(14.0, [8 - 0.1 * i for i in range(40)]))
    assert not winter.limit.is_known and "warm days" in winter.limit.note
    assert not learn_heating_limit(_days(14.0, [10.0] * 5)).limit.is_known
    assert not learn_heating_limit(_days(14.0, [10.0] * 20)).limit.is_known  # no spread
    # gas that does not follow the weather at all
    rnd = random.Random(3)
    chaos = [(date(2026, 9, 1) + timedelta(days=i), rnd.uniform(0, 6), 20 - 0.3 * i) for i in range(40)]
    assert not learn_heating_limit(chaos).limit.is_known
    # gas that falls when it gets colder (e.g. away all winter)
    upside = [(d, 5 - g, t) for d, g, t in _days(14.0, [20 - 0.3 * i for i in range(40)], noise=0)]
    assert not learn_heating_limit(upside).limit.is_known


def test_season_band_follows_the_learned_limit():
    assert season_from_outdoor(15.2, None, limit=13.5) == "summer"  # above 14.5
    assert season_from_outdoor(15.2, None) == "heating"  # default band 14.5-16.5: middle, below 15.5
    assert season_from_outdoor(12.4, "summer", limit=13.5) == "heating"
    assert season_from_outdoor(13.6, "summer", limit=13.5) == "summer"  # inside the band: keep


def test_band_behaviour_and_validation():
    temps = [20 - 0.25 * i for i in range(60)]
    days = _days(13.5, temps)
    fit = learn_heating_limit(days)
    assert fit.limit.low <= fit.limit.value <= fit.limit.high and fit.limit.high - fit.limit.low <= 2
    assert fit.validation_error_pct is not None and fit.validation_error_pct < 25
    # use doubles in the last weeks, on warm and cold days alike: validation shows it
    import math

    mixed = [(date(2026, 9, 1) + timedelta(days=i), 0.0, 13 + 7 * math.sin(i / 2.5)) for i in range(60)]
    changed = [(d, (0.8 + 0.6 * max(0.0, 13.5 - t)) * (2 if i >= 45 else 1), t) for i, (d, _, t) in enumerate(mixed)]
    fit_changed = learn_heating_limit(changed)
    assert fit_changed.validation_error_pct is None or fit_changed.validation_error_pct > 25


def test_heating_switched_on_late_is_recognised_from_heat_demand():
    """Mid-October cold days without heat demand (heating not on yet): kind B, left out (SYNTHETIC)."""
    from heating_core.analytics.heating_limit import DayContext

    temps = [20 - 0.25 * i for i in range(60)]
    days = _days(13.5, temps)
    off = {i for i, t in enumerate(temps) if t < 11 and i < 45}
    late = [(d, (0.8 if i in off else g), t) for i, (d, g, t) in enumerate(days)]
    ctx = {d: DayContext(demand_hours=0.0 if i in off else 8.0, known_hours=24.0) for i, (d, _, _) in enumerate(late)}
    fit = learn_heating_limit(late, ctx)
    assert fit.excluded_days == len(off) and fit.kinds["B"] == len(off)
    assert {e["reason"] for e in fit.excluded} == {"no_heat_demand_while_cold"}
    assert abs(fit.limit.value - 13.5) <= 1.0
    # without heat-demand data the same days are kept (low gas alone is no proof), kind D
    plain = learn_heating_limit(late)
    assert plain.excluded_days == 0 and plain.kinds.get("D", 0) > 0


def test_other_heat_source_and_cap_on_left_out_days():
    from heating_core.analytics.heating_limit import DayContext

    temps = [20 - 0.25 * i for i in range(60)]
    days = _days(13.5, temps)
    stove = {50, 51, 52}  # heat asked, but no gas: a wood stove, or the neighbours
    with_stove = [(d, (0.8 if i in stove else g), t) for i, (d, g, t) in enumerate(days)]
    ctx = {d: DayContext(demand_hours=8.0, known_hours=24.0) for d, _, _ in with_stove}
    fit = learn_heating_limit(with_stove, ctx)
    assert fit.kinds["C"] == 3 and all(e["reason"] == "heat_demand_without_gas" for e in fit.excluded)
    # more than a quarter of the days "off by choice": nothing is left out, confidence low
    cold = [i for i, t in enumerate(temps) if t < 11.5]
    ctx_off = {d: DayContext(demand_hours=0.0 if i in cold else 8.0, known_hours=24.0)
               for i, (d, _, _) in enumerate(days)}
    unclear = learn_heating_limit(days, ctx_off)
    assert unclear.excluded_days == 0


def test_robust_to_outliers_and_base_never_negative():
    temps = [20 - 0.25 * i for i in range(60)]
    days = _days(13.5, temps, noise=0.05)
    spikes = [(d, g + (6.0 if i in (10, 30, 50) else 0.0), t) for i, (d, g, t) in enumerate(days)]
    fit = learn_heating_limit(spikes)
    assert abs(fit.limit.value - 13.5) <= 0.5 and abs(fit.m3_per_degree_day - 0.6) < 0.08
    # a house without hot water on gas: base would come out slightly negative with plain least squares
    no_base = _days(14.0, temps, base=0.0, noise=0.05)
    fit0 = learn_heating_limit(no_base)
    assert fit0.base_m3_per_day >= 0.0


# ------------------------------------------------------------------ structural change (SYNTHETIC)


def _mixed_days(n=70, change_at=None, factor=2.0, seed=4):
    import math

    rnd = random.Random(seed)
    out = []
    for i in range(n):
        t = 12 + 7 * math.sin(i / 2.5)
        g = 0.3 + 0.3 * max(0.0, 14.0 - t)
        if change_at is not None and i >= change_at:
            g = 0.3 + 0.3 * factor * max(0.0, 14.0 - t)
        out.append((date(2026, 9, 1) + timedelta(days=i), g + rnd.uniform(-0.05, 0.05), t))
    return out


def test_no_change_on_stable_use_and_model_fit_for_control():
    fit = learn_heating_limit(_mixed_days())
    assert fit.change is None and fit.fitness == "control" and not fit.relearn


def test_change_detected_on_the_right_day_and_not_fit_for_control():
    days = _mixed_days(change_at=50)
    fit = learn_heating_limit(days)
    assert fit.change is not None
    # a change in heating can only be seen on heating days: the date is the first heating day after it
    first_heating_after = next(d for i, (d, _, t) in enumerate(days) if i >= 50 and 14.0 - t >= 1.0)
    assert fit.change.on == first_heating_after and fit.change.change_pct >= 70
    assert fit.change.kind == "unexplained" and fit.fitness == "informative"
    assert fit.change.days_after < 21 and not fit.relearn
    assert learn_heating_limit(_mixed_days(n=80, change_at=50)).relearn  # 30 days after: learn again


def test_change_explained_by_more_heating_hours():
    from heating_core.analytics.heating_limit import DayContext

    days = _mixed_days(change_at=40)
    ctx = {d: DayContext(demand_hours=4.0 if i < 40 else 9.0, known_hours=24.0) for i, (d, _, _) in enumerate(days)}
    fit = learn_heating_limit(days, ctx)
    assert fit.change.kind == "heating_hours" and fit.change.demand_hours_after == 9.0


def test_small_or_noisy_differences_are_not_a_change():
    assert learn_heating_limit(_mixed_days(change_at=40, factor=1.1)).change is None
